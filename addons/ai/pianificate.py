"""Attività pianificate dell'assistente: quando tocca, esecuzione nel worker, consegna del risultato.

Il worker del kernel è l'orologio: la voce `cron` del manifest accoda `esegui_scadute` ogni minuto (e non ne accoda
un'altra finché la precedente è in coda o in corso). Ogni esecuzione è un turno con il compito «pianificate», con
i permessi e l'azienda del proprietario, nella conversazione della pianificazione; il tetto di spesa vale come in
chat. Dopo MAX_ERRORI esecuzioni fallite di fila la pianificazione si spegne e il proprietario riceve un avviso."""
import datetime
import logging
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import connection, transaction
from django.urls import reverse
from django.utils import timezone

from .models import Conversazione, Pianificata, Turno

log = logging.getLogger("ai.pianificate")

UTENTE_ASSISTENTE = "assistente-ai"          # autore dei messaggi in Discuss (non attivo, senza password)
CONTROLLO_EVENTI = datetime.timedelta(minutes=5)
MAX_PER_GIRO = 20
LUNGHEZZA_DISCUSS = 1500
ORA_DEFAULT = datetime.time(8, 0)


# ---------- quando ----------

def _alle(data, ora):
    return timezone.make_aware(datetime.datetime.combine(data, ora))


def calcola_prossima(p, da=None):
    """La prima esecuzione dopo `da` (adesso se manca), secondo la ricorrenza."""
    da = da or timezone.now()
    if p.ricorrenza == Pianificata.ORE:
        return da + datetime.timedelta(hours=max(1, p.ogni_ore or 1))
    if p.ricorrenza == Pianificata.EVENTI:
        return da + CONTROLLO_EVENTI
    ora = p.alle or ORA_DEFAULT
    oggi = timezone.localtime(da).date()
    if p.ricorrenza == Pianificata.MESE:
        giorno = min(max(1, p.giorno_mese or 1), 28)
        candidata = _alle(oggi.replace(day=giorno), ora)
        if candidata <= da:
            mese = oggi.replace(day=1) + datetime.timedelta(days=32)
            candidata = _alle(mese.replace(day=giorno), ora)
        return candidata
    giorni = p.elenco_giorni() or list(range(7))
    for avanti in range(8):
        data = oggi + datetime.timedelta(days=avanti)
        if data.weekday() in giorni and (candidata := _alle(data, ora)) > da:
            return candidata
    return None                                      # non succede: 8 giorni coprono ogni settimana


# ---------- esecuzione ----------

def esegui_scadute():
    """Le pianificazioni scadute: la prossima esecuzione si sposta subito (nella stessa transazione, così con più
    worker ognuna parte una volta sola), poi si eseguono una alla volta."""
    from . import funzioni
    if not funzioni.attiva("pianificate"):
        return "saltata: attività pianificate non comprese nella licenza"
    adesso = timezone.now()
    with transaction.atomic():
        qs = Pianificata.objects.filter(attiva=True, prossima__lte=adesso).order_by("prossima")
        if connection.features.has_select_for_update_skip_locked:
            qs = qs.select_for_update(skip_locked=True)
        scadute = list(qs[:MAX_PER_GIRO])
        for p in scadute:
            p.prossima = calcola_prossima(p, adesso)
            p.save(update_fields=["prossima"])
    fatte = 0
    for p in scadute:
        try:                                         # una che va in errore non ferma le altre del giro
            if p.ricorrenza == Pianificata.EVENTI:
                for evento in eventi_imminenti(p, adesso):
                    esegui(p, evento=evento)
                    fatte += 1
            else:
                esegui(p)
                fatte += 1
        except Exception:
            log.exception("pianificata %s", p.pk)
    return f"pianificate eseguite: {fatte}"


# Fuori dalla transazione del worker (core.lavori): un turno chiama i modelli per minuti e i suoi strumenti girano in
# altri thread, con un'altra connessione. Dentro una transazione sola non vedrebbero il turno e la chat appena creati
# (grafici, documenti e proposte fallirebbero), nessuno vedrebbe costi e risposte fino alla fine del giro, e un errore
# riporterebbe indietro tutto, anche lo spostamento della prossima esecuzione: le stesse attività ripartirebbero.
esegui_scadute.senza_transazione = True


def _conversazione(p):
    """La chat dell'attività; con un progetto sta nel progetto (istruzioni, file, cartella e record collegati)."""
    from . import aree                                   # l'area deve essere sua o condivisa con lui, nella sua azienda
    progetto = (p.progetto if p.progetto_id and p.progetto.azienda_id == p.azienda_id and aree.puo_vedere(p.utente, p.progetto)
                else None)
    if p.conversazione_id is None or not Conversazione.objects.filter(pk=p.conversazione_id).exists():
        p.conversazione = Conversazione.objects.create(utente=p.utente, ambito=p.ambito, progetto=progetto,
                                                       titolo=f"Pianificata: {p.nome}"[:120], titolo_generato=True)
        p.save(update_fields=["conversazione"])
    elif p.conversazione.progetto_id != getattr(progetto, "pk", None):         # progetto cambiato nel form
        p.conversazione.progetto = progetto
        p.conversazione.save(update_fields=["progetto"])
    return p.conversazione


def nota_per_il_modello(p, evento=None):
    nota = (f"Esecuzione pianificata «{p.nome}» ({p.frequenza()}): l'utente non è presente. Fai il lavoro con gli "
            "strumenti e scrivi il risultato completo e autosufficiente. Non preparare modifiche ai dati se le "
            "istruzioni non lo chiedono esplicitamente.")
    if evento is not None:
        nota += " Prepara l'evento descritto nel materiale."
    return nota


def esegui_id(pianificata_id):
    """Per «Esegui ora» (lavoro in background): un'esecuzione subito, senza toccare la prossima."""
    p = Pianificata.objects.filter(pk=pianificata_id).select_related("utente", "azienda").first()
    if p is None:
        return "pianificata eliminata"
    if p.ricorrenza == Pianificata.EVENTI:
        eventi = eventi_imminenti(p) or [None]
        for evento in eventi:
            esegui(p, evento=evento)
        return f"eseguita {len(eventi)} volte"
    turno = esegui(p)
    return f"turno {getattr(turno, 'pk', None)}"


esegui_id.senza_transazione = True


def esegui(p, evento=None):
    """Un'esecuzione della pianificazione (dal worker o da «Esegui ora»). Restituisce il turno."""
    from . import motore, riservatezza
    if not p.utente.is_active:
        _spegni(p, "Il proprietario non è più attivo.")
        return None
    # Il turno gira con l'azienda salvata nell'attività, senza passare dal middleware che controlla le aziende di chi
    # si collega: chi è stato tolto da un'azienda continuerebbe a riceverne i dati ogni mattina.
    from core.azienda import consentite
    if p.azienda_id is not None and p.azienda_id not in {a.pk for a in consentite(p.utente)}:
        _spegni(p, f"Il proprietario non ha più accesso all'azienda «{p.azienda}».")
        return None
    if not p.utente.has_perm("ai.add_conversazione"):
        _spegni(p, "Il proprietario non può più usare l'assistente.")
        return None
    conversazione = _conversazione(p)
    if motore.in_corso_di(conversazione) is None:
        # ogni esecuzione riparte da capo (decisione del 28/11/2026): il modello non rilegge quelle dei giorni prima
        # (costi da 15.000 a 199.000 token in undici giorni, numeri di ieri davanti a quelli di oggi); nella chat chi
        # guarda le vede tutte. Con qualcuno che sta scrivendo nella chat non si taglia: si riprova più tardi.
        from .motore import compattazione
        compattazione.barriera(conversazione, "pianificata")
    # l'evento (titolo e luogo li scrive chi invita) va nel materiale, non nel testo «dell'utente»
    testo = p.istruzioni if evento is None else f"{p.istruzioni}\n\n(evento del calendario n. {evento['id']})"
    materiale = "" if evento is None else f"Evento: {evento['descrizione']}"
    if evento is not None and "calendario" in riservatezza.app_riservate(p.azienda):
        riservatezza.segna(conversazione, "app «calendario»")       # i dati dell'evento entrano senza uno strumento
    try:
        turno = motore.avvia(conversazione, testo, p.utente, p.azienda, compito="pianificate", sincrono=True,
                             nota=nota_per_il_modello(p, evento), web=p.web, materiale=materiale)
    except Exception:
        _da_rifare(p, evento)                          # l'evento non è stato preparato: alla prossima
        raise
    turno.refresh_from_db()
    p.ultima = timezone.now()
    if turno.compito != "pianificate":                 # l'utente stava scrivendo nella stessa chat: si riprova
        p.prossima = timezone.now() + CONTROLLO_EVENTI
        p.esito = "Rimandata: la conversazione era occupata."
        p.save(update_fields=["ultima", "prossima", "esito"])
        _da_rifare(p, evento)
        return turno
    if turno.stato == Turno.COMPLETATO:
        p.errori, p.esito = 0, f"Eseguita il {timezone.localtime(p.ultima):%d/%m/%Y alle %H:%M}."
        p.save(update_fields=["ultima", "errori", "esito"])
        consegna(p, turno)
    else:
        _da_rifare(p, evento)
        p.errori += 1
        p.esito = f"Non riuscita: {turno.errore or turno.get_stato_display()}"[:300]
        p.save(update_fields=["ultima", "errori", "esito"])
        if p.errori >= Pianificata.MAX_ERRORI:
            _spegni(p, f"{Pianificata.MAX_ERRORI} esecuzioni non riuscite di fila. Ultimo errore: {p.esito}")
    return turno


def _da_rifare(p, evento):
    """L'evento non è stato preparato: torna tra quelli da fare (eventi_imminenti lo segna quando lo restituisce, prima
    dell'esecuzione; senza, un'esecuzione rimandata o in errore lo saltava per sempre)."""
    if evento is not None and evento.get("id") in (p.eventi_fatti or []):
        p.eventi_fatti = [e for e in p.eventi_fatti if e != evento["id"]]
        p.save(update_fields=["eventi_fatti"])


def _spegni(p, motivo):
    p.attiva, p.esito = False, f"Sospesa: {motivo}"[:300]
    p.save(update_fields=["attiva", "esito"])
    log.warning("pianificata %s sospesa: %s", p.pk, motivo)
    if p.utente.email:
        send_mail(f"Attività pianificata sospesa: {p.nome}",
                  f"L'attività pianificata «{p.nome}» è stata sospesa.\n\n{motivo}\n\n"
                  f"Puoi riattivarla da {settings.SITO_URL}{reverse('ai:pianificate_lista')}",
                  None, [p.utente.email], fail_silently=True)


# ---------- prima degli eventi del calendario ----------

def eventi_imminenti(p, adesso=None):
    """Gli eventi visibili al proprietario che iniziano entro `minuti_prima` minuti e non sono ancora stati
    preparati (se l'app calendario c'è). Segna come preparati quelli restituiti."""
    if "calendario" not in settings.ADDONS_ATTIVI:
        return []
    from .strumenti import Contesto, ErroreStrumento, richiesta
    from .strumenti.viste import vista_per
    adesso = adesso or timezone.now()
    contesto = Contesto(utente=p.utente, azienda=p.azienda)
    try:
        vista = vista_per(contesto, "calendario.eventi")
    except ErroreStrumento:
        return []
    limite = adesso + datetime.timedelta(minutes=p.minuti_prima or 30)
    qs = (vista.get_queryset(richiesta.per(contesto)).filter(inizio__gt=adesso, inizio__lte=limite)
          .exclude(pk__in=p.eventi_fatti or []).order_by("inizio"))
    mie = [e for e in qs[:10] if e.organizzatore_id == p.utente.pk or e.partecipanti.filter(pk=p.utente.pk).exists()]
    if not mie:
        return []
    p.eventi_fatti = (list(p.eventi_fatti or []) + [e.pk for e in mie])[-200:]
    p.save(update_fields=["eventi_fatti"])
    return [{"id": e.pk, "titolo": e.titolo,
             "descrizione": f"«{e.titolo}» il {timezone.localtime(e.inizio):%d/%m/%Y alle %H:%M}"
                            + (f", luogo {e.luogo}" if e.luogo else "")
                            + f" (calendario.eventi id {e.pk}, {vista.url('dettaglio', pk=e.pk)})"} for e in mie]


# ---------- consegna ----------

def _link(p):
    return f"{settings.SITO_URL}{reverse('ai:conversazione', args=[p.conversazione_id])}"


def _testo_semplice(testo):
    """Il Markdown della risposta in testo leggibile per Discuss ed email (link come «testo (url)»)."""
    testo = re.sub(r"\[([^\]\n]+)\]\( ?(/[^\s)]*)\)", lambda m: f"{m.group(1)} ({settings.SITO_URL}{m.group(2)})", testo)
    testo = re.sub(r"\[([^\]\n]+)\]\( ?(https?://[^\s)]+)\)", r"\1 (\2)", testo)
    testo = re.sub(r"^\|?\s*:?-{3,}.*$\n?", "", testo, flags=re.M)               # separatori delle tabelle
    return re.sub(r"^#{1,6}\s+", "", testo, flags=re.M).strip()


def discuss_attivo():
    """Installato e non spento: in un modulo disattivato il messaggio non lo leggerebbe nessuno."""
    from core.registry.modules import disattivati
    return "discuss" in settings.ADDONS_ATTIVI and "discuss" not in disattivati()


def da_controllare(turno):
    """La riga per Discuss ed email quando i numeri non tornano: lì non c'è l'etichetta della chat. In testa, così
    l'estratto di Discuss non la taglia. Il caso «nessuna lettura» dopo il richiamo è già nel testo (guardia.AVVISO)."""
    from .guardia import AVVISO
    pv = turno.provenienza or {}
    numeri = ", ".join(pv.get("non_verificati") or [])
    if pv.get("esito") == "parziale" and numeri:
        return f"⚠ Da controllare: numeri non trovati nei dati letti ({numeri})."
    if pv.get("esito") == "senza fonti" and numeri and AVVISO.strip() not in (turno.testo or ""):
        return f"⚠ Da controllare: nessun dato letto, numeri non verificati ({numeri})."
    return ""


def consegna(p, turno):
    testo = _testo_semplice(turno.testo)
    if riga := da_controllare(turno):
        testo = f"{riga}\n\n{testo}"
    if p.in_discuss and discuss_attivo():
        try:
            _in_discuss(p, testo)
        except Exception:                            # la consegna in più non deve far fallire l'esecuzione
            log.exception("pianificata %s: consegna in Discuss", p.pk)
    if p.per_email and p.utente.email:
        send_mail(" ".join(p.nome.split()), f"{testo}\n\n—\nRisultato completo (con grafici e tabelle): {_link(p)}\n"
                               f"Attività pianificata {p.frequenza()}.", None, [p.utente.email], fail_silently=True)


def utente_assistente():
    """L'autore dei messaggi dell'assistente in Discuss: un utente non attivo e senza password (non entra mai)."""
    assistente, creato = get_user_model().objects.get_or_create(
        username=UTENTE_ASSISTENTE, defaults={"first_name": "Assistente", "is_active": False})
    if creato:
        assistente.set_unusable_password()
        assistente.save(update_fields=["password"])
    return assistente


def _in_discuss(p, testo):
    from discuss import servizi
    estratto = testo if len(testo) <= LUNGHEZZA_DISCUSS else testo[:LUNGHEZZA_DISCUSS].rsplit("\n", 1)[0] + "\n…"
    canale = servizi.diretto([utente_assistente(), p.utente])
    # il testo lo scrive il modello: il server non apre da sé i suoi link per farne l'anteprima
    servizi.invia(canale, utente_assistente(), f"**{p.nome}**\n\n{estratto}\n\nRisultato completo: {_link(p)}",
                  anteprime=False)
