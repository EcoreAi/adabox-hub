"""Ricerca (?q=), filtri (?f_<campo>=), ordinamento (?o=) della lista; usati anche dall'API."""
import operator
from functools import reduce

from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.db import models
from django.db.models import Case, Q, Value, When

LIMITE_OPZIONI = 200


def _campo(vista, nome):
    """Il campo, anche attraverso le relazioni (fattura__cliente); None se il percorso non esiste."""
    opts, campo = vista.opts, None
    for parte in nome.split("__"):
        if opts is None:
            return None
        try:
            campo = opts.get_field(parte)
        except FieldDoesNotExist:
            return None
        opts = campo.related_model._meta if campo.is_relation and campo.related_model else None
    return campo


def _etichetta(f):
    # le relazioni inverse (es. i segmenti di un contatto) non hanno verbose_name: si usa il plurale del modello
    nome = str(getattr(f, "verbose_name", None) or f.related_model._meta.verbose_name_plural)
    return nome[:1].upper() + nome[1:]


def specifiche(vista, request):
    """Per ogni campo di list_filter: {campo, label, tipo, opzioni, valore} (tipo 'scelta' o 'data').

    Le opzioni di un filtro su una relazione sono i record collegati alle righe che chi guarda vede nella lista (come i
    valori dei campi semplici): mai i nomi di record che non vede, di un'altra azienda, o che nessuna riga usa. Quelle
    di un campo personalizzato «utente» sono gli utenti dell'azienda (core.viste.scelte.utenti_azienda)."""
    risultato = []
    for nome in vista.list_filter:
        f = _campo(vista, nome)
        if f is None:
            continue
        etichette = getattr(vista, "etichette", None) or {}          # i nomi dati con Studio, come nelle colonne
        spec = {"campo": nome, "label": etichette.get(nome) or _etichetta(f), "tipo": "scelta", "opzioni": [],
                "valore": request.GET.get(f"f_{nome}", "")}
        if isinstance(f, models.BooleanField):
            spec["opzioni"] = [("1", "Sì"), ("0", "No")]
        elif getattr(f, "choices", None):          # le relazioni inverse non hanno choices
            spec["opzioni"] = [(str(k), v) for k, v in f.flatchoices]
        elif f.is_relation:
            qs = f.related_model._default_manager.all()
            azienda_id = getattr(getattr(request, "azienda", None), "pk", None)
            if any(c.name == "azienda" for c in f.related_model._meta.get_fields()):
                qs = qs.none() if azienda_id is None else qs.filter(azienda_id=azienda_id)
            usati = vista.get_queryset(request).order_by().values(nome)      # solo quelli delle righe che vede
            chiave = f.target_field.name if f.many_to_one and f.concrete else "pk"
            spec["opzioni"] = [(str(o.pk), str(o)) for o in qs.filter(**{f"{chiave}__in": usati})[:LIMITE_OPZIONI]]
        elif isinstance(f, (models.DateField, models.DateTimeField)):
            spec.update(tipo="data", valore=None, da=request.GET.get(f"f_{nome}_da", ""),
                        a=request.GET.get(f"f_{nome}_a", ""))
        else:
            valori = (vista.get_queryset(request).order_by(nome).values_list(nome, flat=True)
                      .distinct()[:LIMITE_OPZIONI])
            spec["opzioni"] = [(str(v), str(v)) for v in valori if v not in (None, "")]
        risultato.append(spec)
    for d in _proprieta_filtrabili(vista, request):
        if d.tipo == "booleano":
            opzioni = [("1", "Sì"), ("0", "No")]
        elif d.tipo == "scelta":
            opzioni = d.elenco_scelte()
        else:
            from .scelte import utenti_azienda
            opzioni = [(str(u.pk), u.get_full_name() or u.username)
                       for u in utenti_azienda(getattr(request, "azienda", None))[:LIMITE_OPZIONI]]
        risultato.append({"campo": f"prop_{d.nome}", "label": d.label, "tipo": "scelta", "opzioni": opzioni,
                          "valore": request.GET.get(f"f_prop_{d.nome}", "")})
    return risultato


def _proprieta_filtrabili(vista, request):
    if not hasattr(vista, "proprieta"):
        return []
    return [d for d in vista.proprieta(request) if d.filtrabile]


def ordinabili(vista):
    return [c for c in vista.list_display
            if (f := _campo(vista, c)) is not None and f.concrete and not f.many_to_many]


def _puo_essere_vuoto(vista, nome):
    """La colonna può non avere un valore (NULL): il campo lo ammette, o ci si arriva da un collegamento che può
    mancare. Un campo mai vuoto (un testo senza null, un numero obbligatorio) no."""
    opts = vista.opts
    for parte in nome.split("__"):
        campo = opts.get_field(parte)
        if campo.null:
            return True
        opts = campo.related_model._meta if campo.is_relation and campo.related_model else None
    return False


def _filtra(qs, **lookup):
    try:
        return qs.filter(**lookup)
    except (ValueError, ValidationError):      # valore non valido nell'URL: filtro ignorato
        return qs


def applica(vista, request, qs, parametri=None):
    """Applica q, f_* e o al queryset. `parametri` default request.GET."""
    p = request.GET if parametri is None else parametri
    q = p.get("q", "").strip()
    if q and vista.search_fields:
        qs = qs.filter(reduce(operator.or_, (Q(**{f"{c}__icontains": q}) for c in vista.search_fields)))
    distinti = False
    for nome in vista.list_filter:
        f = _campo(vista, nome)
        if f is None:
            continue
        if isinstance(f, (models.DateField, models.DateTimeField)):
            lookup = f"{nome}__date" if isinstance(f, models.DateTimeField) else nome
            if da := p.get(f"f_{nome}_da"):
                qs = _filtra(qs, **{f"{lookup}__gte": da})
            if a := p.get(f"f_{nome}_a"):
                qs = _filtra(qs, **{f"{lookup}__lte": a})
            continue
        valore = p.get(f"f_{nome}", "")
        if valore == "":
            continue
        if isinstance(f, models.BooleanField):
            if valore in ("1", "0"):
                qs = qs.filter(**{nome: valore == "1"})
            continue
        qs = _filtra(qs, **{nome: valore})
        distinti = distinti or f.many_to_many
    for d in _proprieta_filtrabili(vista, request):
        valore = p.get(f"f_prop_{d.nome}", "")
        if valore == "":
            continue
        if d.tipo == "booleano":
            if valore in ("1", "0"):
                qs = qs.filter(**{f"proprieta__{d.nome}": valore == "1"})
        elif d.tipo == "utente":
            if valore.isdigit():
                qs = qs.filter(**{f"proprieta__{d.nome}": int(valore)})
        else:
            qs = qs.filter(**{f"proprieta__{d.nome}": valore})
    o = p.get("o", "")
    nome = o.lstrip("-")
    if o and nome in ordinabili(vista):
        # i vuoti in fondo, in ordine crescente e decrescente, su ogni database (Postgres e SQLite da soli li mettono
        # in punti diversi); l'ordine resta per nome del campo, così un campo collegato segue l'ordine del suo modello
        vuoti = ([Case(When(**{f"{nome}__isnull": True}, then=Value(1)), default=Value(0))]
                 if _puo_essere_vuoto(vista, nome) else [])
        qs = qs.order_by(*vuoti, o, "pk")
    return qs.distinct() if distinti else qs
