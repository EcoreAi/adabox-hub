"""Timbrature e presenze: chi entra ed esce, quante ore ha lavorato ogni giorno rispetto a quelle previste, le assenze
approvate e le anomalie; il riepilogo del mese per il consulente del lavoro.

Il PIN del chiosco si conserva come impronta HMAC con la chiave segreta dell'istanza (non la password: deve essere
cercabile e unico per azienda); dopo troppi tentativi sbagliati il chiosco si ferma per qualche minuto.

Turni che passano la mezzanotte: un'entrata rimasta aperta a fine giornata si chiude con la timbratura che viene dopo,
se è un'uscita entro TURNO_MASSIMO ore; le ore contano nel giorno dell'entrata e quell'uscita non è un'anomalia del
giorno dopo."""
import datetime
import hashlib
import hmac
from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from . import calendario_lavoro
from .models import Assenza, Dipendente, Timbratura

TENTATIVI = 5
BLOCCO_MINUTI = 5
TURNO_MASSIMO = 14                    # ore: oltre, un'uscita non chiude più l'entrata rimasta aperta


def impronta_pin(pin):
    return hmac.new(settings.SECRET_KEY.encode(), f"pin:{pin}".encode(), hashlib.sha256).hexdigest()


def imposta_pin(dipendente, pin):
    """Il PIN (da 4 a 8 cifre), unico tra i dipendenti attivi dell'azienda."""
    pin = str(pin or "").strip()
    if not pin.isdigit() or not 4 <= len(pin) <= 8:
        raise ValueError("Il PIN è fatto di 4–8 cifre.")
    impronta = impronta_pin(pin)
    if Dipendente.objects.filter(azienda=dipendente.azienda, attivo=True, pin_impronta=impronta).exclude(pk=dipendente.pk).exists():
        raise ValueError("Questo PIN è già usato da un collega: scegline un altro.")
    dipendente.pin_impronta = impronta
    dipendente.save(update_fields=["pin_impronta"])


def bloccato(chiave):
    return cache.get(f"personale.chiosco:{chiave}", 0) >= TENTATIVI


def riconosci(azienda, codice, chiave_chiosco="chiosco"):
    """Il dipendente attivo con quel badge o quel PIN, oppure None (e un tentativo in meno)."""
    codice = str(codice or "").strip()
    if not codice or bloccato(chiave_chiosco):
        return None
    attivi = Dipendente.objects.filter(azienda=azienda, attivo=True)
    trovato = attivi.filter(badge=codice).first()                     # prima il badge esatto
    if trovato is None and codice.isdigit():                            # poi il PIN
        trovato = attivi.filter(pin_impronta=impronta_pin(codice)).first()
    if trovato is None:
        cache.set(f"personale.chiosco:{chiave_chiosco}", cache.get(f"personale.chiosco:{chiave_chiosco}", 0) + 1, BLOCCO_MINUTI * 60)
    else:
        cache.delete(f"personale.chiosco:{chiave_chiosco}")
    return trovato


def ultima(dipendente):
    return dipendente.timbrature.order_by("-il").first()


def _entro_un_turno(da, a):
    return datetime.timedelta(0) <= a - da <= datetime.timedelta(hours=TURNO_MASSIMO)


def prossimo_verso(dipendente):
    """Uscita se l'ultima timbratura è un'entrata di oggi, o di meno di TURNO_MASSIMO ore fa (il turno di notte),
    altrimenti entrata."""
    u = ultima(dipendente)
    if u and u.verso == Timbratura.ENTRATA and (timezone.localtime(u.il).date() == timezone.localdate()
                                                 or _entro_un_turno(u.il, timezone.now())):
        return Timbratura.USCITA
    return Timbratura.ENTRATA


def timbra(dipendente, verso=None, fonte="chiosco", utente=None, il=None, nota=""):
    return Timbratura.objects.create(azienda=dipendente.azienda, dipendente=dipendente, verso=verso or prossimo_verso(dipendente),
                                     fonte=fonte, inserita_da=utente, il=il or timezone.now(), nota=nota[:200])


def _ore(da, a):
    return Decimal((a - da).total_seconds() / 3600).quantize(Decimal("0.01"))


def _timbrature_attorno(dipendente, dal, al):
    """Le timbrature dal giorno prima di `dal` al giorno dopo `al`, in ordine: servono per i turni di notte."""
    return list(dipendente.timbrature.filter(il__date__gte=dal - datetime.timedelta(days=1),
                                             il__date__lte=al + datetime.timedelta(days=1)).order_by("il"))


def _del_giorno(tutte, giorno):
    """(l'ultima timbratura prima del giorno, quelle del giorno, la prima dopo) da un elenco in ordine di ora."""
    prima, del_giorno, dopo = None, [], None
    for t in tutte:
        d = timezone.localtime(t.il).date()
        if d < giorno:
            prima = t
        elif d == giorno:
            del_giorno.append(t)
        else:
            dopo = t
            break
    return prima, del_giorno, dopo


def _chiude(entrata, uscita):
    """L'uscita chiude l'entrata rimasta aperta (anche del giorno prima): entro TURNO_MASSIMO ore."""
    return (entrata is not None and uscita is not None and entrata.verso == Timbratura.ENTRATA
            and uscita.verso == Timbratura.USCITA and _entro_un_turno(entrata.il, uscita.il))


def giornata(dipendente, giorno, timbrature=None, assenze=None):
    """{giorno, lavorativo, lavorate, previste, assenza, assente, ore_assenza, differenza, anomalia, timbrature}.
    `timbrature`: in ordine di ora, quelle del giorno e attorno (vedi _timbrature_attorno); `assenze`: quelle approvate
    del giorno. Lavorativo è un giorno della settimana in cui la persona lavora (scheda), non festivo e non il patrono
    dell'azienda; le previste sono le ore di una sua giornata. Un tipo di assenza che è lavoro (smart working) non toglie
    ore previste e non rende il giorno assente; un'assenza a giorni toglie la giornata intera, anche con delle ore
    scritte."""
    if timbrature is None:
        timbrature = _timbrature_attorno(dipendente, giorno, giorno)
    if assenze is None:
        assenze = list(dipendente.assenze.filter(stato=Assenza.APPROVATA, dal__lte=giorno, al__gte=giorno).select_related("tipo"))
    prima, del_giorno, dopo = _del_giorno(timbrature, giorno)
    da_contare = del_giorno
    if del_giorno and _chiude(prima, del_giorno[0]):
        da_contare = del_giorno[1:]                     # chiude il turno di notte cominciato ieri: lì contano le ore
    lavorate, aperta, anomalie = Decimal(0), None, []
    for t in da_contare:
        if t.verso == Timbratura.ENTRATA:
            if aperta is not None:
                anomalie.append("due entrate di seguito")
            aperta = t
        else:
            if aperta is None:
                anomalie.append("uscita senza entrata")
            else:
                lavorate += _ore(aperta.il, t.il)
                aperta = None
    if aperta is not None:
        if _chiude(aperta, dopo):                       # turno che passa la mezzanotte
            lavorate += _ore(aperta.il, dopo.il)
        elif giorno < timezone.localdate() and not _entro_un_turno(aperta.il, timezone.now()):
            anomalie.append("manca l'uscita")
    lavorativo = calendario_lavoro.lavorativo(giorno, dipendente)       # i giorni della persona, festività e patrono
    previste = dipendente.ore_al_giorno if lavorativo else Decimal(0)
    ore_assenza = Decimal(0)
    nomi, assente = [], False
    for a in assenze:
        nomi.append(str(a.tipo))
        if not a.tipo.lavoro:
            assente = True
            ore_assenza += a.ore if a.tipo.unita == "ore" and a.ore else previste      # a giorni: la giornata intera
    previste_nette = max(previste - ore_assenza, Decimal(0))
    if lavorativo and not del_giorno and not assente and giorno < timezone.localdate():
        anomalie.append("nessuna timbratura")
    return {"giorno": giorno, "lavorativo": lavorativo, "lavorate": lavorate, "previste": previste_nette.quantize(Decimal("0.01")),
            "assenza": ", ".join(nomi), "assente": assente, "ore_assenza": ore_assenza.quantize(Decimal("0.01")),
            "differenza": (lavorate - previste_nette).quantize(Decimal("0.01")), "anomalia": "; ".join(anomalie),
            "timbrature": del_giorno}


def mese(dipendente, anno, numero):
    primo = datetime.date(anno, numero, 1)
    ultimo = (primo + datetime.timedelta(days=32)).replace(day=1) - datetime.timedelta(days=1)
    tutte = _timbrature_attorno(dipendente, primo, ultimo)
    assenze = list(dipendente.assenze.filter(stato=Assenza.APPROVATA, dal__lte=ultimo, al__gte=primo).select_related("tipo"))
    giorni = []
    d = primo
    while d <= ultimo:
        if d < dipendente.data_assunzione or (dipendente.data_cessazione and d > dipendente.data_cessazione):
            d += datetime.timedelta(days=1)
            continue
        giorni.append(giornata(dipendente, d, tutte, [a for a in assenze if a.dal <= d <= a.al]))
        d += datetime.timedelta(days=1)
    return giorni


def in_forza(azienda, primo, ultimo):
    """I dipendenti in forza tra `primo` e `ultimo`: assunti entro la fine e non cessati prima dell'inizio, attivi o no
    oggi. Chi è disattivato senza «Cessato il» conta solo se nel periodo ha timbrature o assenze approvate."""
    timbrature = Timbratura.objects.filter(dipendente=OuterRef("pk"), il__date__gte=primo, il__date__lte=ultimo)
    assenze = Assenza.objects.filter(dipendente=OuterRef("pk"), stato=Assenza.APPROVATA, dal__lte=ultimo, al__gte=primo)
    return (Dipendente.objects.filter(azienda=azienda, data_assunzione__lte=ultimo)
            .annotate(ha_timbrature=Exists(timbrature), ha_assenze=Exists(assenze))
            .filter(Q(data_cessazione__gte=primo) | Q(data_cessazione__isnull=True, attivo=True)
                    | Q(data_cessazione__isnull=True, ha_timbrature=True) | Q(data_cessazione__isnull=True, ha_assenze=True)))


def riepilogo(azienda, anno, numero):
    """[{dipendente, lavorate, previste, differenza, giorni_assenza, anomalie, giorni}] dei dipendenti in forza nel
    mese (vedi in_forza), anche se oggi la loro scheda non è più attiva. I giorni di assenza sono i giorni lavorativi
    della persona coperti da un'assenza che non è lavoro."""
    primo = datetime.date(anno, numero, 1)
    ultimo = (primo + datetime.timedelta(days=32)).replace(day=1) - datetime.timedelta(days=1)
    righe = []
    for dip in in_forza(azienda, primo, ultimo).order_by("cognome", "nome"):
        giorni = mese(dip, anno, numero)
        righe.append({"dipendente": dip, "giorni": giorni,
                      "lavorate": sum((g["lavorate"] for g in giorni), Decimal(0)),
                      "previste": sum((g["previste"] for g in giorni), Decimal(0)),
                      "differenza": sum((g["differenza"] for g in giorni), Decimal(0)),
                      "giorni_assenza": sum(1 for g in giorni if g["assente"] and g["lavorativo"]),
                      "anomalie": sum(1 for g in giorni if g["anomalia"])})
    return righe


def esporta(azienda, anno, numero):
    """Il file Excel per il consulente del lavoro: una riga per dipendente e giorno."""
    from core.esporta import xlsx_bytes
    intestazioni = ["Dipendente", "Codice fiscale", "Data", "Lavorativo", "Ore lavorate", "Ore previste", "Assenza", "Ore di assenza",
                    "Differenza", "Anomalie", "Timbrature"]
    righe = []
    for r in riepilogo(azienda, anno, numero):
        d = r["dipendente"]
        for g in r["giorni"]:
            righe.append([str(d), d.codice_fiscale, g["giorno"].strftime("%d/%m/%Y"), "sì" if g["lavorativo"] else "no",
                          float(g["lavorate"]), float(g["previste"]), g["assenza"], float(g["ore_assenza"]), float(g["differenza"]),
                          g["anomalia"], " ".join(f"{t.get_verso_display()[0]} {timezone.localtime(t.il):%H:%M}" for t in g["timbrature"])])
    return xlsx_bytes(intestazioni, righe, f"Presenze {numero:02d}-{anno}")
