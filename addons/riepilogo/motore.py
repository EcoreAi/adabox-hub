"""Mette insieme le voci dei moduli nell'ordine delle sezioni, solo per i moduli che l'utente vede."""
import datetime
import logging

from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.text import capfirst, slugify

from core import attivita, parametri
from core import riepilogo as contratto
from core.generici import url_record
from core.lavori import risolvi
from core.registry import modules
from core.riepilogo import ATTENZIONE, NOVITA, OGGI, voce

log = logging.getLogger(__name__)
SCELTE = [("accesso", "dall'ultima apertura"), ("ieri", "da ieri"), ("settimana", "dagli ultimi 7 giorni"), ("mese", "dagli ultimi 30 giorni")]


def saluto(utente, adesso=None):
    ora = timezone.localtime(adesso or timezone.now()).hour
    parola = "Buongiorno" if ora < 13 else "Buon pomeriggio" if ora < 18 else "Buonasera"
    return f"{parola}, {utente.first_name or utente.get_username()}"


def da_quando(preferenza, scelta="accesso", adesso=None):
    """(istante, descrizione). «accesso» parte dall'ultima volta che l'utente ha aperto il riepilogo in un giorno
    precedente (riepilogo.accessi.apri): durante il giorno resta lo stesso. Mai oltre i giorni massimi, contati dalla
    mezzanotte come le scelte (con il valore di partenza «Dagli ultimi 30 giorni» non si taglia): dopo le ferie il
    riepilogo non elenca mesi interi."""
    adesso = adesso or timezone.now()
    mezzanotte = timezone.localtime(adesso).replace(hour=0, minute=0, second=0, microsecond=0)
    giorni = {"ieri": 1, "settimana": 7, "mese": 30}
    if scelta in giorni:
        dal, testo = mezzanotte - datetime.timedelta(days=giorni[scelta]), dict(SCELTE)[scelta]
    elif preferenza.apertura_precedente is None:
        dal, testo = mezzanotte - datetime.timedelta(days=1), "da ieri: è la prima volta che apri il riepilogo"
    else:
        locale = timezone.localtime(preferenza.apertura_precedente)
        dal, testo = preferenza.apertura_precedente, f"dall'ultima apertura, {date_format(locale, 'l j F')} alle {locale:%H:%M}"
    massimo = int(parametri.leggi("riepilogo.giorni_massimi") or 30)
    limite = mezzanotte - datetime.timedelta(days=massimo)
    if dal < limite:
        dal, testo = limite, f"{testo} (al massimo {massimo} giorni)"
    return dal, testo


def titolo_novita(preferenza, scelta="accesso"):
    """Il titolo della sezione delle novità: il periodo, con le parole di «Da quando» («Dall'ultima apertura», «Da
    ieri»…). La prima volta non c'è un'apertura precedente e le novità partono da ieri: «Da ieri»."""
    if scelta == "accesso" and preferenza.apertura_precedente is None:
        scelta = "ieri"
    return capfirst(dict(SCELTE).get(scelta, SCELTE[0][1]))


def _kernel(request, dal, oggi):
    """Le attività pianificate dell'utente nell'azienda in cui lavora, come le voci dei moduli, più quelle sui record
    senza azienda («Le mie attività» invece le mostra di tutte le aziende)."""
    azienda_id = getattr(getattr(request, "azienda", None), "pk", None)
    mie = attivita.mie(request.user).filter(Q(azienda_id=azienda_id) | Q(azienda__isnull=True))
    url = reverse("core:attivita")

    def righe(qs):
        return [(f"{a.tipo} · {a.riepilogo or a.record}", url_record(a.record) or "") for a in qs[:contratto.MAX_DETTAGLI]]

    nuove, di_oggi, tardi = mie.filter(creato__gte=dal).exclude(creato_da=request.user), mie.filter(scadenza=oggi), mie.filter(scadenza__lt=oggi)
    return [
        voce(NOVITA, nuove.count(), "attività pianificata nuova per te", "attività pianificate nuove per te", url, dettagli=righe(nuove)),
        voce(OGGI, di_oggi.count(), "attività pianificata per oggi", "attività pianificate per oggi", url, dettagli=righe(di_oggi)),
        voce(ATTENZIONE, tardi.count(), "attività pianificata in ritardo", "attività pianificate in ritardo", url, urgente=True, dettagli=righe(tardi)),
    ]


def chiave(slug, v):
    """Stabile finché il modulo non cambia nome alla voce: è quella che l'utente silenzia."""
    return f"{slug}:{v['sezione']}:{slugify(v['nome'])[:60]}"


def calcola(request, dal, oggi=None, rigoroso=False, silenziate=(), tutte=False, novita=""):
    """{sezioni: [{codice, titolo, sottotitolo, voci}], totale, urgenti, voci}. Un modulo con un errore non ferma gli altri
    (salvo `rigoroso`, nei test). `silenziate`: le chiavi che l'utente non vuole vedere. Con `tutte` restano anche le voci a
    zero e quelle silenziate, segnate con `vuota` e `silenziata`: è il catalogo delle impostazioni. `novita`: il titolo
    della sezione delle novità (titolo_novita), se non è quello del kernel."""
    oggi = oggi or timezone.localdate()
    raccolte = [("core", "Attività pianificate", v) for v in _kernel(request, dal, oggi)]
    spenti = modules.disattivati()
    visibili = {a["slug"] for a in modules.app_visibili(request.user)}
    for slug, m in modules.manifests_attivi().items():
        if not m.riepilogo or slug in spenti or (m.application and slug not in visibili):
            continue
        try:
            nuove = list(risolvi(m.riepilogo)(request, dal, oggi) or [])
        except Exception:
            if rigoroso:
                raise
            log.exception("riepilogo di %s non disponibile", slug)
            continue
        raccolte += [(slug, m.name, v) for v in nuove if v]
    silenziate, voci = set(silenziate), []
    for slug, modulo, v in raccolte:
        v["chiave"], v["modulo"] = chiave(slug, v), modulo
        v["silenziata"], v["vuota"] = v["chiave"] in silenziate, not v["numero"]
        v["altri"] = max(v["numero"] - len(v["dettagli"]), 0) if v["dettagli"] else 0       # «e altri N…»
        if tutte or (v["numero"] and not v["silenziata"]):
            voci.append(v)
    mostrate = [v for v in voci if v["numero"] and not v["silenziata"]]
    sezioni = []
    for codice, titolo, sottotitolo in contratto.SEZIONI:
        mie = sorted((v for v in mostrate if v["sezione"] == codice), key=lambda v: (not v["urgente"], -v["numero"]))
        if mie:
            titolo = (novita or titolo) if codice == NOVITA else titolo
            sezioni.append({"codice": codice, "titolo": titolo, "sottotitolo": sottotitolo, "voci": mie})
    return {"sezioni": sezioni, "totale": len(mostrate), "urgenti": sum(1 for v in mostrate if v["urgente"]), "voci": voci}
