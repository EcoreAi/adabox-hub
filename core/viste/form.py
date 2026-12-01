from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import redirect, render

from .lista import VistaBase, urls_di


def _vincoli_con_azienda(vista, request, form):
    """I vincoli del modello che comprendono l'azienda (es. una scheda per persona e azienda). L'azienda non è nel form,
    quindi Django li salta e il salvataggio finiva in IntegrityError, un errore 500: qui si controllano con l'azienda
    in cui si lavora, la stessa che save_model assegna, e l'errore va nel form."""
    campo = vista.company_field
    if not campo or not form.instance._meta.constraints:
        return
    obj = form.instance
    if getattr(obj, f"{campo}_id", None) is None:
        setattr(obj, campo, getattr(request, "azienda", None))
    fuori = {f.name for f in obj._meta.concrete_fields if f.name not in form.fields} - {campo}
    try:
        obj.validate_constraints(exclude=fuori)
    except ValidationError as e:
        form.add_error(None, e)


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
        if form.is_valid():
            _vincoli_con_azienda(vista, request, form)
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
