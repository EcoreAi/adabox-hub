"""Saldo di ferie e permessi di un dipendente per anno (spettanze in proporzione al periodo lavorato).

Un'assenza scala i giorni lavorativi del dipendente (i suoi giorni della settimana, senza festività e patrono); a
cavallo d'anno, da ogni anno i giorni che vi cadono. Con il riporto acceso il residuo passa tutto all'anno dopo, a
partire dall'anno scelto nelle impostazioni.

Ferie vecchie: quelle maturate in un anno vanno godute entro 18 mesi dalla sua fine, cioè entro il 30 giugno del
secondo anno dopo. Non scadono, si segnalano. Regola: si consumano prima le ferie più vecchie, quindi nel residuo
restano quelle più recenti; ciò che nel residuo di quest'anno (con le sole assenze approvate, anche future) supera le
spettanze degli anni non ancora oltre il limite è di anni oltre il limite."""
import datetime
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from . import calendario_lavoro
from .models import Assenza

CHIAVI = ("ferie", "permessi")


def _q(valore):
    return Decimal(valore).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def frazione_lavorata(dipendente, anno):
    inizio, fine = datetime.date(anno, 1, 1), datetime.date(anno, 12, 31)
    dal = max(inizio, dipendente.data_assunzione or inizio)
    al = min(fine, dipendente.data_cessazione or fine)
    if al < dal:
        return Decimal(0)
    return Decimal((al - dal).days + 1) / Decimal((fine - inizio).days + 1)


def nell_anno(assenza, anno, dipendente=None):
    """Quanto dell'assenza cade nell'anno: i giorni lavorativi del dipendente tra il 1° gennaio e il 31 dicembre, o le
    ore di un permesso a ore se il suo giorno è in quell'anno."""
    if assenza.tipo.unita == "ore":
        return (assenza.ore or Decimal(0)) if assenza.dal.year == anno else Decimal(0)
    dal, al = max(assenza.dal, datetime.date(anno, 1, 1)), min(assenza.al, datetime.date(anno, 12, 31))
    return Decimal(calendario_lavoro.giorni_lavorativi(dal, al, dipendente or assenza.dipendente))


def _nel_saldo(assenza, saldo, dipendente, anno):
    """Quanto pesa l'assenza sul saldo dell'anno (giorni per le ferie, ore per i permessi)."""
    q = nell_anno(assenza, anno, dipendente)
    if saldo == "ferie" and assenza.tipo.unita == "ore":
        return q / dipendente.ore_al_giorno
    if saldo == "permessi" and assenza.tipo.unita == "giorni":
        return q * dipendente.ore_al_giorno
    return q


def maturate(dipendente, anno, oggi=None):
    """Ratei mensili: la parte di spettanza maturata fino al mese in corso (un dodicesimo per mese lavorato)."""
    oggi = oggi or datetime.date.today()
    if anno < oggi.year:
        mesi = 12
    elif anno > oggi.year:
        return {"ferie": Decimal(0), "permessi": Decimal(0)}
    else:
        inizio = dipendente.data_assunzione.month if dipendente.data_assunzione.year == anno else 1
        mesi = max(oggi.month - inizio + 1, 0)
        if dipendente.data_cessazione and dipendente.data_cessazione.year == anno:
            mesi = min(mesi, dipendente.data_cessazione.month - inizio + 1)
    if dipendente.data_assunzione.year > anno:
        mesi = 0
    return {"ferie": _q(dipendente.giorni_ferie_annui * mesi / 12), "permessi": _q(dipendente.ore_permesso_annue * mesi / 12)}


def riporto_dal(azienda):
    """L'anno delle impostazioni da cui il residuo passa all'anno dopo (personale.riporto_dal), 0 se il riporto è
    spento."""
    from core import parametri
    try:
        return int(parametri.leggi("personale.riporto_dal", azienda) or 0)
    except KeyError:
        return 0


def inizio_riporto(dipendente):
    """Il primo anno il cui residuo passa all'anno dopo: quello delle impostazioni (prima di allora le assenze
    potrebbero non essere registrate qui), non prima dell'assunzione. None se il riporto è spento."""
    dal = riporto_dal(dipendente.azienda_id)
    return max(dal, dipendente.data_assunzione.year) if dal else None


def riporto(dipendente, anno, inizio=None):
    """Il residuo dell'anno prima che passa a questo (anche negativo): tutto, anno dopo anno, dal primo anno del riporto
    (vedi inizio_riporto). Per il riporto contano solo le assenze approvate."""
    inizio = inizio_riporto(dipendente) if inizio is None else inizio
    residuo = {k: Decimal(0) for k in CHIAVI}
    if not inizio:
        return residuo
    for anno_prima in range(inizio, anno):
        prima = _calcola(dipendente, anno_prima, residuo, solo_godute=True)
        residuo = {k: prima[k]["residue"] for k in CHIAVI}
    return residuo


def spettanze(dipendente, anno):
    frazione = frazione_lavorata(dipendente, anno)
    return {"ferie": dipendente.giorni_ferie_annui * frazione, "permessi": dipendente.ore_permesso_annue * frazione}


def _calcola(dipendente, anno, da_prima, solo_godute=False):
    inizio, fine = datetime.date(anno, 1, 1), datetime.date(anno, 12, 31)
    ratei = maturate(dipendente, anno)
    assenze = (dipendente.assenze.filter(dal__lte=fine, al__gte=inizio, tipo__saldo__in=CHIAVI)
               .exclude(stato__in=[Assenza.RIFIUTATA, Assenza.ANNULLATA]).select_related("tipo"))
    risultato = {}
    for chiave, spettanti in spettanze(dipendente, anno).items():
        godute = sum((_nel_saldo(a, chiave, dipendente, anno) for a in assenze
                      if a.tipo.saldo == chiave and a.stato == Assenza.APPROVATA), Decimal(0))
        richieste = sum((_nel_saldo(a, chiave, dipendente, anno) for a in assenze
                         if a.tipo.saldo == chiave and a.stato == Assenza.RICHIESTA), Decimal(0))
        if solo_godute:                                  # per il riporto contano solo quelle davvero godute
            richieste = Decimal(0)
        risultato[chiave] = {"unita": "giorni" if chiave == "ferie" else "ore", "spettanti": _q(spettanti),
                             "maturate": ratei[chiave], "riporto": _q(da_prima[chiave]),
                             "godute": _q(godute), "richieste": _q(richieste),
                             "residue": _q(da_prima[chiave] + spettanti - godute - richieste)}
    return risultato


def saldo(dipendente, anno, solo_godute=False):
    """{"ferie": {...}, "permessi": {...}} con spettanti, maturate (ratei a oggi), riporto dall'anno prima, godute,
    richieste (da approvare) e residue (riporto + spettanti − godute − richieste)."""
    return _calcola(dipendente, anno, riporto(dipendente, anno), solo_godute)


def entro(anno):
    """Entro quando si godono le ferie maturate nell'anno: 18 mesi dalla sua fine, il 30 giugno di due anni dopo."""
    return datetime.date(anno + 2, 6, 30)


def ferie_vecchie_possibili(azienda, oggi=None):
    """Vero se nell'azienda ci possono essere ferie oltre il limite: il riporto è acceso da un anno già oltre."""
    dal = riporto_dal(azienda)
    return bool(dal) and entro(dal) < (oggi or timezone.localdate())


def ferie_vecchie(dipendente, oggi=None):
    """[{"anno", "giorni", "entro"}] delle ferie maturate in un anno, non ancora godute e oltre il limite dei 18 mesi
    (vedi la regola in cima). Senza riporto il residuo non passa d'anno e non ci sono ferie vecchie."""
    oggi = oggi or timezone.localdate()
    inizio = inizio_riporto(dipendente)
    oltre = [anno for anno in range(inizio, oggi.year) if entro(anno) < oggi] if inizio else []
    if not oltre:
        return []
    residuo = _calcola(dipendente, oggi.year, riporto(dipendente, oggi.year, inizio), solo_godute=True)["ferie"]["residue"]
    vecchie = residuo - sum(_q(spettanze(dipendente, anno)["ferie"]) for anno in range(oltre[-1] + 1, oggi.year + 1))
    risultato = []
    for anno in reversed(oltre):                         # le più recenti tra quelle oltre il limite restano per ultime
        if vecchie <= 0:
            break
        parte = min(vecchie, _q(spettanze(dipendente, anno)["ferie"]))
        if parte > 0:
            risultato.append({"anno": anno, "giorni": _q(parte), "entro": entro(anno)})
        vecchie -= parte
    return sorted(risultato, key=lambda v: v["anno"])
