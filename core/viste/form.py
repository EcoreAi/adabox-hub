from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import router, transaction
from django.forms.models import BaseModelForm
from django.shortcuts import redirect, render

from .lista import VistaBase, urls_di


def vincoli_con_azienda(modello, campo):
    """[(classe, vincolo)] dei vincoli unici del modello (e dei suoi genitori) che comprendono il campo dell'azienda."""
    if not campo:
        return []
    return [(classe, c) for classe in [modello, *modello._meta.get_parent_list()] for c in classe._meta.constraints
            if campo in (getattr(c, "fields", None) or ())]


def _controlla_vincoli(form, campo, vincoli, azienda):
    """Controlla i vincoli che comprendono l'azienda con l'azienda del record o, per un record nuovo, con quella in cui
    si lavora, che gli si assegna già qui come farebbe save_model (l'importazione la usa per i doppioni nel file). Si
    saltano i campi che non sono nel form e quelli che hanno già un errore, come fa Django; un errore già presente (una
    vista che lo controlla da sé) non si ripete."""
    obj = form.instance
    if campo in form.fields:                         # l'azienda è nel form: la controlla già Django
        return
    if getattr(obj, f"{campo}_id", None) is None:
        if azienda is None:
            return
        setattr(obj, f"{campo}_id", azienda.pk)
    fuori = {f.name for f in obj._meta.concrete_fields if f.name not in form.fields or f.name in form.errors} - {campo}
    using = router.db_for_write(type(obj), instance=obj)
    gia, nuovi = set(form.errors.get("__all__", [])), []
    for classe, vincolo in vincoli:
        try:
            vincolo.validate(classe, obj, exclude=fuori, using=using)
        except ValidationError as e:
            if not set(e.messages) <= gia:
                nuovi.append(e)
                gia |= set(e.messages)
    if nuovi:
        form.add_error(None, nuovi)


def con_vincoli_azienda(form_class, vista, request):
    """Il form della vista che controlla anche i vincoli unici con l'azienda (es. una targa per azienda, una scheda per
    persona e azienda). L'azienda non è nel form, quindi Django li salta e il salvataggio finiva in IntegrityError, un
    errore 500: così la pagina, la API, Ada e l'importazione, che usano tutte questo form, danno lo stesso errore di
    validazione e non salvano nulla. Il controllo viene dopo quelli del form e delle sottoclassi che le viste ne fanno."""
    if not (isinstance(form_class, type) and issubclass(form_class, BaseModelForm)):
        return form_class
    campo = vista.company_field
    vincoli = vincoli_con_azienda(form_class._meta.model or vista.model, campo)
    if not vincoli:
        return form_class
    azienda = getattr(request, "azienda", None)

    def _post_clean(self):
        form_class._post_clean(self)
        _controlla_vincoli(self, campo, vincoli, azienda)

    classe = type(form_class)(form_class.__name__, (form_class,),
                              {"_post_clean": _post_clean, "__module__": form_class.__module__})
    classe.base_fields = form_class.base_fields      # come scelte.limita: i campi già adattati dalla vista
    return classe


def sezioni_form(vista, form):
    """[(titolo, [[BoundField, ...], ...])] dal layout, senza i campi in sola lettura. I campi personalizzati
    vanno dove il layout dice "@proprieta", altrimenti in una sezione "Altre informazioni" in fondo."""
    collocati_singoli = {c for _, righe in vista.layout() for riga in righe for c in riga}
    proprieta = [n for n in form.fields if n.startswith("prop_") and n not in collocati_singoli]
    sezioni, collocati = [], False
    for titolo, righe in vista.layout():
        righe_form = []
        for riga in righe:
            if riga == ["@proprieta"]:
                righe_form.extend([form[n]] for n in proprieta)
                collocati = True
            else:
                righe_form.append([form[c] for c in riga if c in form.fields])
        sezioni.append((titolo, [r for r in righe_form if r]))
    if proprieta and not collocati:
        sezioni.append(("Altre informazioni", [[form[n]] for n in proprieta]))
    return sezioni


class FormView(VistaBase):
    """Nuovo (senza pk) e modifica (con pk)."""

    def _oggetto(self, request, pk):
        vista = self.vista
        if pk is None:
            if not vista.has_add_permission(request):
                raise PermissionDenied
            return None
        obj = vista.get_object(request, pk)
        if not vista.has_change_permission(request, obj):
            raise PermissionDenied
        return obj

    def _rendi(self, request, form, obj, formsets=None):
        vista = self.vista
        formsets = vista.formsets(request, obj) if formsets is None else formsets
        return render(request, vista.template_form, {
            "vista": vista, "urls": urls_di(vista), "form": form, "obj": obj,
            "sezioni": sezioni_form(vista, form),
            "formsets": formsets,
            "formsets_multipart": any(fs.is_multipart() for _, fs in formsets),
            "annulla": vista.url("dettaglio", pk=obj.pk) if obj else vista.url("lista"),
        })

    def get(self, request, pk=None):
        obj = self._oggetto(request, pk)
        form_class = self.vista.get_form_class(request)
        # nuovo record: valori iniziali dalla query string (es. ?scadenza=2026-11-03 dal calendario)
        iniziali = {k: v for k, v in request.GET.items() if k in form_class.base_fields} if obj is None else {}
        return self._rendi(request, form_class(instance=obj, initial=iniziali), obj)

    def post(self, request, pk=None):
        vista = self.vista
        obj = self._oggetto(request, pk)
        form = vista.get_form_class(request)(request.POST, request.FILES, instance=obj)
        formsets = vista.formsets(request, obj, request.POST, request.FILES)
        if not form.is_valid() or not all(fs.is_valid() for _, fs in formsets):
            return self._rendi(request, form, obj, formsets)
        with transaction.atomic():
            nuovo = form.save(commit=False)
            vista.save_model(request, nuovo, form, change=obj is not None)
            for _, fs in formsets:
                fs.instance = nuovo
                fs.save()
            if formsets:
                vista.dopo_righe(request, nuovo)
        if obj is None:
            messages.success(request, f"Creazione completata: {vista.verbose_name} «{nuovo}».")
        else:
            messages.success(request, f"Modifiche salvate: {vista.verbose_name} «{nuovo}».")
        return redirect(vista.url("dettaglio", pk=nuovo.pk))
