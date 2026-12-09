"""Raggruppamenti della lista (?g=campo o campo:giorno|mese|anno) e totali dei campi numerici (list_sum)."""
import datetime
from types import SimpleNamespace

from django.core.exceptions import FieldDoesNotExist
from django.db import models
from django.db.models import Count, F
from django.db.models.functions import TruncDay, TruncMonth, TruncYear
from django.utils import formats, timezone

MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre",
        "ottobre", "novembre", "dicembre"]
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
VUOTO = "—"
PARTI = {"giorno": " (giorno)", "mese": " (mese)", "anno": " (anno)"}     # raggruppamenti delle date


def _campo(vista, nome):
    try:
        return vista.opts.get_field(nome)
    except FieldDoesNotExist:
        return None


def _etichetta_campo(f):
    nome = str(f.verbose_name)
    return nome[:1].upper() + nome[1:]


def raggruppabili(vista):
    """[(chiave, etichetta)] dei raggruppamenti ammessi: list_group_by, con 'campo:giorno', 'campo:mese' e
    'campo:anno' per le date (anche con l'ora). Una parte sconosciuta non si offre."""
    risultato = []
    etichette = getattr(vista, "etichette", None) or {}              # i nomi dati con Studio, come nelle colonne
    for chiave in vista.list_group_by:
        nome, _, parte = chiave.partition(":")
        f = _campo(vista, nome)
        if f is None or (parte and (parte not in PARTI or not isinstance(f, (models.DateField, models.DateTimeField)))):
            continue
        risultato.append((chiave, (etichette.get(nome) or _etichetta_campo(f)) + PARTI.get(parte, "")))
    return risultato


def raggruppabili_grafico(vista):
    """Come raggruppabili, ma dagli assi dichiarati in graph["per"]."""
    return raggruppabili(SimpleNamespace(list_group_by=vista.graph["per"], opts=vista.opts,
                                         etichette=getattr(vista, "etichette", None) or {}))


def espressione(vista, chiave):
    """Il valore del gruppo; per giorno, mese e anno la data troncata (nel fuso orario locale per le date con l'ora)."""
    nome, _, parte = chiave.partition(":")
    if parte == "giorno":
        return TruncDay(nome)
    if parte == "mese":
        return TruncMonth(nome)
    if parte == "anno":
        return TruncYear(nome)
    return F(nome)


def etichette(vista, chiave, valori):
    """{valore: etichetta leggibile} per i valori di un raggruppamento."""
    nome, _, parte = chiave.partition(":")
    f = _campo(vista, nome)
    if f.is_relation:
        oggetti = f.related_model._default_manager.in_bulk([v for v in valori if v is not None])
        return {v: str(oggetti.get(v, v)) if v is not None else VUOTO for v in valori}
    scelte = dict(f.flatchoices) if f.choices else {}
    risultato = {}
    for v in valori:
        if v is None or v == "":
            risultato[v] = VUOTO
        elif parte == "giorno":
            giorno = timezone.localtime(v).date() if isinstance(v, datetime.datetime) and timezone.is_aware(v) else v
            risultato[v] = f"{GIORNI[giorno.weekday()]} {giorno.day} {MESI[giorno.month - 1]} {giorno.year}"
        elif parte == "mese":
            risultato[v] = f"{MESI[v.month - 1]} {v.year}"
        elif parte == "anno":
            risultato[v] = str(v.year)
        elif isinstance(v, bool):
            risultato[v] = "Sì" if v else "No"
        else:
            risultato[v] = str(scelte.get(v, v))
    return risultato


def numero(valore):
    if valore is None:
        return ""
    if isinstance(valore, float) or hasattr(valore, "quantize"):
        return formats.number_format(valore, decimal_pos=2, use_l10n=True, force_grouping=True)
    return formats.number_format(valore, use_l10n=True, force_grouping=True)


def somma(vista, campo, valore):
    """Totale formattato: su Postgres la SUM di un intero è un Decimal, si riporta a intero."""
    if valore is not None and isinstance(_campo(vista, campo), models.IntegerField):
        valore = int(valore)
    return numero(valore)


def somme_ammesse(vista):
    return [c for c in vista.list_sum if (f := _campo(vista, c)) is not None
            and isinstance(f, (models.IntegerField, models.DecimalField, models.FloatField))]


def totali(vista, qs):
    """{campo: totale formattato} sull'intero queryset filtrato."""
    campi = somme_ammesse(vista)
    if not campi:
        return {}
    dati = qs.order_by().aggregate(**{f"s_{c}": vista.somma(c) for c in campi})
    return {c: somma(vista, c, dati[f"s_{c}"]) for c in campi}


def gruppi(vista, qs, chiave):
    """(qs ordinato per gruppo con l'annotazione _gruppo, {valore: {etichetta, n, somme}})."""
    campi = somme_ammesse(vista)
    annotato = qs.annotate(_gruppo=espressione(vista, chiave))
    righe = (annotato.order_by().values("_gruppo")
             .annotate(_n=Count("pk"), **{f"s_{c}": vista.somma(c) for c in campi}).order_by("_gruppo"))
    righe = list(righe)
    nomi = etichette(vista, chiave, [r["_gruppo"] for r in righe])
    info = {r["_gruppo"]: {"etichetta": nomi[r["_gruppo"]], "n": r["_n"],
                           "somme": {c: somma(vista, c, r[f"s_{c}"]) for c in campi}} for r in righe}
    ordine = list(qs.query.order_by) or list(vista.opts.ordering) or ["pk"]
    return annotato.order_by(F("_gruppo").asc(nulls_last=True), *ordine), info
