"""Import CSV e XLSX in una ModelView: mappatura colonne → campi, prova a secco, tutto o niente."""
import csv
import datetime
import io
import logging
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path
from types import SimpleNamespace

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction

from core.models import Azienda

VERI = {"sì", "si", "s", "yes", "y", "true", "vero", "1", "x"}
logger = logging.getLogger(__name__)


class ImportNonValido(ValueError):
    pass


def cartella():
    percorso = Path(settings.PRIVATE_MEDIA_ROOT) / "import"
    percorso.mkdir(parents=True, exist_ok=True)
    return percorso


def salva_caricato(file):
    estensione = Path(file.name).suffix.lower()
    if estensione not in (".csv", ".xlsx"):
        raise ImportNonValido("Formato non supportato: carica un file .csv o .xlsx")
    nome = f"{uuid.uuid4().hex}{estensione}"
    with open(cartella() / nome, "wb") as destinazione:
        for blocco in file.chunks():
            destinazione.write(blocco)
    return nome


def percorso(nome):
    p = (cartella() / nome).resolve()
    if p.parent != cartella().resolve():
        raise ImportNonValido("file non valido")
    return p


def leggi(nome):
    """(intestazioni, righe) dal file salvato; righe vuote saltate."""
    p = percorso(nome)
    if p.suffix == ".xlsx":
        from openpyxl import load_workbook
        foglio = load_workbook(p, read_only=True, data_only=True).active
        righe = [list(r) for r in foglio.iter_rows(values_only=True)]
    else:
        grezzo = p.read_bytes()
        try:
            testo = grezzo.decode("utf-8-sig")
        except UnicodeDecodeError:
            testo = grezzo.decode("latin-1")
        separatore = ";" if testo.split("\n", 1)[0].count(";") >= testo.split("\n", 1)[0].count(",") else ","
        righe = list(csv.reader(io.StringIO(testo), delimiter=separatore))
    righe = [r for r in righe if any(c not in (None, "") for c in r)]
    if not righe:
        raise ImportNonValido("Il file è vuoto")
    intestazioni = [str(c).strip() if c is not None else "" for c in righe[0]]
    return intestazioni, [r + [None] * (len(intestazioni) - len(r)) for r in righe[1:]]


RIGA = "riga."
PROP = "prop_"


def chiavi(vista):
    """I campi con cui l'import riconosce i record da aggiornare: `import_key` è un campo («numero») o una tupla di
    campi, per i nomi che si ripetono da un gruppo all'altro (`("progetto", "titolo")`: lo stesso titolo in un altro
    progetto è un altro record)."""
    chiave = vista.import_key
    return [chiave] if isinstance(chiave, str) else list(chiave or ())


def campi(vista, request=None):
    """[(nome, etichetta)] dei campi importabili: quelli del form più i campi della chiave di aggiornamento, con la
    richiesta i campi personalizzati validi per la sua azienda («prop_<nome>», con la loro etichetta) e, per i
    documenti con righe, i campi della prima tabella di righe come «riga.<campo>»."""
    nomi = vista.campi_form()
    nomi = [k for k in chiavi(vista) if k not in nomi] + nomi
    risultato = [(n, vista.etichetta(n)) for n in nomi]
    if request is not None:
        from core import proprieta
        definizioni = getattr(vista.get_form_class(request), "definizioni_proprieta", [])
        risultato += [(proprieta.nome_campo(d), d.label) for d in definizioni]
    if vista.inlines:
        inline = vista.inlines[0]
        meta = inline.model._meta
        risultato += [(f"{RIGA}{c}", etichetta_riga(meta.get_field(c).verbose_name)) for c in inline.fields]
    return risultato


def etichetta_riga(nome):
    """Il nome di un campo delle righe nella mappatura e negli errori: «Riga · Quantità»."""
    nome = str(nome)
    return f"Riga · {nome[:1].upper()}{nome[1:]}"


def _gruppi(righe, colonne_testata):
    """Le righe consecutive con gli stessi valori di testata formano un documento: [(numero della prima, [righe])]."""
    gruppi, chiave_prima = [], object()
    for n, riga in enumerate(righe, start=2):
        chiave = tuple(_testo(riga[i]) for i, _ in colonne_testata)
        if gruppi and chiave == chiave_prima:
            gruppi[-1][1].append((n, riga))
        else:
            gruppi.append((n, [(n, riga)]))
            chiave_prima = chiave
    return gruppi


def proponi(vista, intestazioni, request=None):
    """Per ogni colonna il campo con lo stesso nome o la stessa etichetta (senza maiuscole), o ''. Un campo
    personalizzato si riconosce dal nome tecnico o dall'etichetta, ma non prende il posto di un campo dell'app che si
    chiama allo stesso modo."""
    noti = {}
    for nome, etichetta in campi(vista, request):
        if nome.startswith(PROP):
            for chiave in (nome[len(PROP):], str(etichetta)):
                noti.setdefault(chiave.lower(), nome)
        else:
            noti[nome.lower()] = nome
            noti[str(etichetta).lower()] = nome
    return [noti.get(i.strip().lower(), "") for i in intestazioni]


def _testo(v):
    return "" if v is None else str(v).strip()


class Convertitore:
    """Valori leggibili del foglio → dati per la ModelForm (con cache dei record correlati)."""

    def __init__(self, form_class):
        self.form_class = form_class
        self.cache = {}

    def _correlati(self, nome, campo):
        if nome not in self.cache:
            self.cache[nome] = {str(o).strip().lower(): o.pk for o in campo.queryset[:5000]}
        return self.cache[nome]

    def _pk(self, nome, campo, testo):
        if testo.isdigit() and campo.queryset.filter(pk=int(testo)).exists():
            return testo
        return str(self._correlati(nome, campo).get(testo.lower(), testo))

    def __call__(self, nome, valore):
        campo = self.form_class.base_fields.get(nome)
        testo = _testo(valore)
        if campo is None:
            return testo
        if isinstance(campo, forms.ModelMultipleChoiceField):
            return [self._pk(nome, campo, t.strip()) for t in testo.split(",") if t.strip()]
        if isinstance(campo, forms.ModelChoiceField):
            return self._pk(nome, campo, testo) if testo else ""
        if isinstance(campo, forms.BooleanField):
            return "on" if testo.lower() in VERI else ""
        if isinstance(campo, forms.ChoiceField):
            scelte = {str(k).lower(): k for k, _ in campo.choices}
            scelte.update({str(e).lower(): k for k, e in campo.choices})
            return scelte.get(testo.lower(), testo)
        if isinstance(campo, (forms.DateField, forms.DateTimeField)):
            if isinstance(valore, datetime.datetime):
                return valore.date().isoformat() if isinstance(campo, forms.DateField) else valore.isoformat()
            if isinstance(valore, datetime.date):
                return valore.isoformat()
            for formato in ("%d/%m/%Y", "%d/%m/%y", "%d-%m-%Y"):
                try:
                    return datetime.datetime.strptime(testo, formato).date().isoformat()
                except ValueError:
                    pass
            return testo
        if isinstance(campo, (forms.DecimalField, forms.FloatField, forms.IntegerField)) and isinstance(valore, str):
            if "," in testo:
                testo = testo.replace(".", "").replace(",", ".")
            try:
                Decimal(testo)
            except InvalidOperation:
                pass
            return testo
        return testo


def valida(vista, request, intestazioni, righe, mappa, aggiorna):
    """(operazioni, errori): operazioni = [(form, nuovo)], errori = [{riga, campo, messaggio}]. Con colonne «riga.»
    ogni form porta in `_righe` le form delle sue righe. Un record nuovo parte dai valori predefiniti del modello per
    ciò che il file non dice, come il form. Si controllano anche i vincoli unici con l'azienda e i doppioni tra le
    righe del file, che altrimenti fermerebbero «Importa» dopo una prova a secco riuscita."""
    if vista.inlines and any(m.startswith(RIGA) for m in mappa if m):
        return _valida_con_righe(vista, request, righe, mappa, aggiorna)
    form_class = vista.get_form_class(request)
    converti = Convertitore(form_class)
    predefiniti = _predefiniti(form_class)
    colonne = [(i, nome) for i, nome in enumerate(mappa) if nome]
    chiave = _chiave_del_file(vista, mappa, aggiorna)
    esistenti = vista.get_queryset(request)
    puo_aggiungere, puo_modificare = vista.has_add_permission(request), vista.has_change_permission(request)
    operazioni, errori, unici = [], [], {}
    for n, riga in enumerate(righe, start=2):            # riga 1 = intestazioni, come in Excel
        dal_file = {nome: converti(nome, riga[i]) for i, nome in colonne if nome in form_class.base_fields}
        istanza = None
        if chiave:
            istanza = _esistente(esistenti, form_class, _valori_chiave(chiave, riga, mappa, dal_file, form_class),
                                 {**predefiniti, **dal_file})
        if istanza is None and not puo_aggiungere:
            errori.append({"riga": n, "campo": "", "messaggio": "non hai il permesso di creare record"})
            continue
        if istanza is not None and not puo_modificare:
            errori.append({"riga": n, "campo": "", "messaggio": "non hai il permesso di modificare record"})
            continue
        form = _form(form_class, istanza, predefiniti, dal_file, mappa)
        if form.is_valid():
            _vincoli(vista, request, form, n, unici)
        if form.is_valid():
            form._riga = n
            operazioni.append((form, istanza is None))
        else:
            for campo, messaggi in form.errors.items():
                etichetta = _etichetta(vista, form, campo)
                errori.extend({"riga": n, "campo": etichetta, "messaggio": str(m)} for m in messaggi)
    return operazioni, errori


def _form(form_class, istanza, predefiniti, dal_file, mappa):
    """Il form di una riga del file. Aggiornando un record, i campi personalizzati senza una colonna nel file escono
    dal form: non si controllano e restano come sono (applica_proprieta scrive solo quelli del form)."""
    form = form_class(data=_dati(istanza, form_class, predefiniti, dal_file), instance=istanza)
    if istanza is not None:
        for nome in [n for n in form.fields if n.startswith(PROP) and n not in mappa]:
            del form.fields[nome]
    return form


def _etichetta(vista, form, campo):
    """Il nome del campo negli errori: l'etichetta della vista o, per un campo personalizzato, la sua («Zona»)."""
    if campo == "__all__":
        return ""
    if campo.startswith(PROP) and campo in form.fields:
        return str(form.fields[campo].label)
    return vista.etichetta(campo)


def _dati(istanza, form_class, predefiniti, dal_file):
    """I dati del form: aggiornando, i campi non mappati restano com'erano (quelli personalizzati li toglie _form); un
    record nuovo parte dai predefiniti."""
    if istanza is None:
        return {**predefiniti, **dal_file}
    from django.forms.models import model_to_dict
    return {**model_to_dict(istanza, fields=list(form_class.base_fields)), **dal_file}


def _chiave_del_file(vista, mappa, aggiorna):
    """I campi della chiave di aggiornamento, se si aggiorna e il file ha una colonna per ognuno; altrimenti []."""
    campi_chiave = chiavi(vista)
    return campi_chiave if aggiorna and campi_chiave and all(k in mappa for k in campi_chiave) else []


def _valori_chiave(chiave, riga, mappa, dal_file, form_class):
    """{campo: valore del file} della chiave. Un campo collegato prende il valore convertito (il progetto scritto per
    nome diventa il suo id), gli altri il testo della cella."""
    valori = {}
    for k in chiave:
        campo = form_class.base_fields.get(k)
        valori[k] = dal_file.get(k, "") if isinstance(campo, forms.ModelChoiceField) else _testo(riga[mappa.index(k)])
    return valori


def _cerca(esistenti, valori):
    try:
        return esistenti.filter(**valori).first()
    except (ValueError, TypeError, ValidationError):         # un nome che non è diventato un id: nessun record
        return None


def _esistente(esistenti, form_class, valori, dati):
    """Il record con la stessa chiave di aggiornamento (tutti i campi uguali). Si cercano i valori del file e, se non
    c'è, i valori come li salverebbe il form (es. la targa «ab 123 cd», che il clean del modello fa diventare
    «AB123CD»)."""
    if not all(v not in (None, "") for v in valori.values()):
        return None
    istanza = _cerca(esistenti, valori)
    if istanza is None and any(k in form_class.base_fields for k in valori):
        form = form_class(data=dati)
        form.is_valid()                                     # il clean del modello normalizza form.instance
        if any(k in form.errors for k in valori):
            return None
        modello = form_class._meta.model
        normali = {modello._meta.get_field(k).attname: getattr(form.instance, modello._meta.get_field(k).attname, None)
                   for k in valori}
        if all(v not in (None, "") for v in normali.values()) and list(normali.values()) != list(valori.values()):
            istanza = _cerca(esistenti, normali)
    return istanza


def _insiemi_unici(modello):
    """I gruppi di campi che il database vuole unici: vincoli senza condizione, unique_together, campi unique."""
    meta = modello._meta
    insiemi = [tuple(c.fields) for c in meta.total_unique_constraints]
    insiemi += [tuple(u) for u in meta.unique_together]
    insiemi += [(f.name,) for f in meta.concrete_fields if f.unique and not f.primary_key]
    return insiemi


def _vincoli(vista, request, form, n, unici):
    """Su un form valido (che ha già controllato i vincoli unici con l'azienda: core.viste.form.con_vincoli_azienda):
    i doppioni tra le righe del file, che i controlli sul database non vedono perché nessuna riga è ancora salvata.
    `unici` ricorda i valori delle righe già valide: {(campi, valori): riga}. Gli errori vanno nel form."""
    obj = form.instance                                       # con l'azienda già assegnata da quel controllo
    trovati = []
    for campi in _insiemi_unici(type(obj)):
        valori = tuple(getattr(obj, obj._meta.get_field(c).attname) for c in campi)
        if any(v is None or v == "" for v in valori):         # vuoti: nulli distinti, o assegnati al salvataggio
            continue
        prima = unici.get((campi, valori))
        if prima is not None:
            nel_form = [c for c in campi if c in form.fields]
            if len(nel_form) == 1:
                form.add_error(nel_form[0], f"lo stesso valore è già nella riga {prima} del file")
            else:
                nomi = ", ".join(vista.etichetta(c) for c in campi if c != vista.company_field)
                form.add_error(None, f"{nomi}: gli stessi valori sono già nella riga {prima} del file")
            return
        trovati.append((campi, valori))
    for voce in trovati:
        unici[voce] = n


def esegui(vista, request, intestazioni, righe, mappa, aggiorna):
    """Tutto o niente: se una riga non è valida non si salva nulla. Restituisce (nuovi, aggiornati, errori)."""
    operazioni, errori = valida(vista, request, intestazioni, righe, mappa, aggiorna)
    if errori:
        return 0, 0, errori
    nuovi = aggiornati = 0
    numero = None
    try:
        with transaction.atomic():
            for form, nuovo in operazioni:
                numero = getattr(form, "_riga", None)
                obj = form.save(commit=False)
                vista.save_model(request, obj, form, change=not nuovo)
                righe_form = getattr(form, "_righe", None)
                if righe_form is not None:
                    inline = vista.inlines[0]
                    if not nuovo:                          # aggiornando un documento, le righe del file sostituiscono le sue
                        inline.model._default_manager.filter(**{inline.fk: obj}).delete()
                    for rf in righe_form:
                        riga = rf.save(commit=False)
                        setattr(riga, inline.fk, obj)
                        riga.save()
                    vista.dopo_righe(request, obj)
                nuovi, aggiornati = nuovi + nuovo, aggiornati + (not nuovo)
    except IntegrityError:
        # la prova controlla i vincoli, ma il database resta l'ultima parola (un record salvato nel frattempo, un vincolo
        # che la prova non conosce): tutto annullato, come per gli altri errori, e non un errore 500
        logger.warning("Import %s annullato alla riga %s", vista.verbose_name_plural, numero, exc_info=True)
        return 0, 0, [{"riga": numero, "campo": "", "messaggio": "il database non accetta la riga: un valore che deve essere "
                       "unico è già usato o manca un dato obbligatorio. Nessuna riga salvata"}]
    return nuovi, aggiornati, []


def _predefiniti(form_class):
    """I valori predefiniti del modello per i campi del form (sconto 0, data di oggi…): li usano i record nuovi per ciò
    che il file non dice."""
    from django.db.models.fields import NOT_PROVIDED
    modello = form_class._meta.model
    valori = {}
    for nome, campo in form_class.base_fields.items():
        try:
            f = modello._meta.get_field(nome)
        except Exception:                                   # noqa: BLE001 (campi solo del form)
            continue
        if getattr(f, "default", NOT_PROVIDED) is not NOT_PROVIDED:
            valore = f.default() if callable(f.default) else f.default
            if isinstance(campo, forms.BooleanField):
                valori[nome] = "on" if valore else ""
            elif hasattr(valore, "isoformat"):
                valori[nome] = valore.isoformat()
            elif valore is not None:
                valori[nome] = str(valore)
    return valori


def _valida_con_righe(vista, request, righe, mappa, aggiorna):
    form_class = vista.get_form_class(request)
    inline = vista.inlines[0]
    from core.viste import scelte                   # le righe scelgono come nel form: azienda e ciò che si vede
    riga_class = scelte.limita(inline.form_class(getattr(getattr(request, "azienda", None), "pk", None)), request, vista)
    converti, converti_riga = Convertitore(form_class), Convertitore(riga_class)
    predefiniti_riga = _predefiniti(riga_class)
    testata = [(i, nome) for i, nome in enumerate(mappa) if nome and not nome.startswith(RIGA)]
    di_riga = [(i, nome[len(RIGA):]) for i, nome in enumerate(mappa) if nome and nome.startswith(RIGA)]
    chiave = _chiave_del_file(vista, mappa, aggiorna)
    esistenti = vista.get_queryset(request)
    puo_aggiungere, puo_modificare = vista.has_add_permission(request), vista.has_change_permission(request)
    predefiniti = _predefiniti(form_class)
    operazioni, errori, unici = [], [], {}
    for n, gruppo in _gruppi(righe, testata):
        prima = gruppo[0][1]
        dal_file = {nome: converti(nome, prima[i]) for i, nome in testata if nome in form_class.base_fields}
        istanza = None
        if chiave:
            istanza = _esistente(esistenti, form_class, _valori_chiave(chiave, prima, mappa, dal_file, form_class),
                                 {**predefiniti, **dal_file})
        if (istanza is None and not puo_aggiungere) or (istanza is not None and not puo_modificare):
            errori.append({"riga": n, "campo": "", "messaggio": "non hai il permesso di creare o modificare questo documento"})
            continue
        form = _form(form_class, istanza, predefiniti, dal_file, mappa)
        if form.is_valid():
            _vincoli(vista, request, form, n, unici)
        righe_form, ok = [], form.is_valid()
        if not ok:
            for campo, messaggi in form.errors.items():
                etichetta = _etichetta(vista, form, campo)
                errori.extend({"riga": n, "campo": etichetta, "messaggio": str(m)} for m in messaggi)
        for nr, riga in gruppo:
            dati_riga = {nome: converti_riga(nome, riga[i]) for i, nome in di_riga if nome in riga_class.base_fields}
            if not any(v not in ("", None, []) for v in dati_riga.values()):
                continue
            rf = riga_class(data={**predefiniti_riga, **dati_riga})
            if rf.is_valid():
                righe_form.append(rf)
            else:
                for campo, messaggi in rf.errors.items():
                    nome = etichetta_riga(rf.fields[campo].label or campo) if campo in rf.fields else "Riga"
                    errori.extend({"riga": nr, "campo": nome, "messaggio": str(m)} for m in messaggi)
        if ok:
            form._righe, form._riga = righe_form, n
            operazioni.append((form, istanza is None))
    return operazioni, errori


def in_background(modulo, slug, utente_id, azienda_id, file, mappa, aggiorna):
    """Lavoro: import grande; l'esito arriva per email. Il file si cancella comunque."""
    from core.viste import registry
    vista = next(v for v in registry.viste_di(modulo) if v.slug == slug)
    utente = get_user_model().objects.get(pk=utente_id)
    richiesta = SimpleNamespace(user=utente, azienda=Azienda.objects.filter(pk=azienda_id).first())
    try:
        intestazioni, righe = leggi(file)
        nuovi, aggiornati, errori = esegui(vista, richiesta, intestazioni, righe, mappa, aggiorna)
    finally:
        percorso(file).unlink(missing_ok=True)
    if errori:
        testo = "Import annullato, nessuna riga salvata. Errori:\n" + "\n".join(
            f"riga {e['riga']} {e['campo']}: {e['messaggio']}" for e in errori[:200])
    else:
        testo = f"Import completato: {nuovi} nuovi, {aggiornati} aggiornati."
    if utente.email:
        send_mail(f"[{settings.THEME.get('brand', '')}] Import {vista.verbose_name_plural}", testo, None, [utente.email])
    return testo
