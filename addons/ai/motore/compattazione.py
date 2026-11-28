"""Compattazione delle conversazioni lunghe: oltre una soglia la parte vecchia diventa un riassunto strutturato
(profilo «riassunti», modello economico) e il modello vede il riassunto più gli eventi successivi.

Il log resta in sola aggiunta: il riassunto è un evento nuovo (`riassunto`, con l'ultimo evento riassunto in
`fino_a`), niente si cancella.

Si riassume a risposta consegnata (`dopo_il_turno`), per i messaggi successivi: prima si faceva all'inizio del turno
e chi scriveva aspettava il riassunto (con la protezione dei dati personali anche più di 30 secondi). Gli ultimi
TESTUALI scambi restano interi: lo scambio appena concluso è quello di cui l'utente sta parlando. Non si spezza mai una
catena di strumenti, perché il taglio cade sempre prima di una domanda dell'utente.

Un riassunto vuoto fa da barriera senza chiamare modelli: lo usano le attività pianificate, che ripartono da capo a
ogni esecuzione restando nella stessa chat (`barriera`)."""
import json
import logging
from datetime import timedelta

from django.utils import timezone

from .. import catalogo, limiti
from ..gateway import ErroreModello, Inizio, Testo, Uso, esegui as gateway
from ..models import Evento, Turno

log = logging.getLogger("ai.motore")

SOGLIA = 150_000                    # caratteri degli eventi dopo l'ultimo riassunto (~ 40.000 token)
CARATTERI_PER_TOKEN_DI_FINESTRA = 1.75   # metà della finestra del modello, a circa 3,5 caratteri per token
TESTUALI = 2                        # gli ultimi scambi (domanda e ciò che segue) che restano interi
MINIMO_DA_RIASSUMERE = 3            # frazione della soglia: sotto un terzo non vale una chiamata
MAX_RISULTATO = 8000                # caratteri di un risultato che arrivano a chi riassume (prima 4.000, senza segno)
MAX_TRASCRIZIONE = 400_000
ATTESA_DOPO_ERRORE = timedelta(minutes=15)
IN_CORSO_DA_TROPPO = timedelta(minutes=10)
SISTEMA = ("Riassumi la conversazione tra un utente e l'assistente di un gestionale perché l'assistente possa "
           "continuarla senza rileggerla. Scrivi in italiano, con queste sezioni:\n"
           "## Intento\nCosa vuole ottenere l'utente.\n"
           "## Istruzioni e preferenze dell'utente\nCome vuole le risposte e cosa ha chiesto di fare sempre o mai in "
           "questa chat, con le sue parole.\n"
           "## Decisioni\nCosa è stato deciso o confermato, e da chi.\n"
           "## Dati\nFatti, numeri, nomi, record (con id e link) trovati finora, con il periodo e i filtri usati: "
           "precisi, sono l'unica memoria.\n"
           "## Allegati e documenti\nNome e numero di ogni allegato letto e di ogni documento scritto, per poterli "
           "rileggere; cosa contengono in una riga.\n"
           "## Errori\nCosa non ha funzionato e perché.\n"
           "## In sospeso\nProposte non ancora confermate, domande senza risposta.\n"
           "## Prossimo passo\nCosa farebbe l'assistente adesso.\n"
           "Dove un risultato è segnato come tagliato, non completare la parte che manca. Non inventare nulla; se una "
           "sezione è vuota scrivi «—».")
PREFAZIONE = ("<riassunto della conversazione precedente>\n{testo}\n</riassunto>\n"
              "È una sintesi dei messaggi precedenti, non i dati: cifre, elenchi e dettagli rileggili con gli strumenti "
              "prima di ripeterli.\n\n")


def _ultimo_riassunto(conversazione):
    return conversazione.eventi.filter(tipo=Evento.RIASSUNTO).order_by("-pk").first()


def _riassunto_per(conversazione, turno=None):
    """Il riassunto da usare: il più recente, o per un turno il più recente fatto prima che cominciasse. Il riassunto
    si scrive accanto al messaggio successivo: se arriva a turno in corso, la storia del turno non cambia a metà."""
    qs = conversazione.eventi.filter(tipo=Evento.RIASSUNTO)
    if turno is not None:
        primo = Evento.objects.filter(turno=turno).order_by("pk").values_list("pk", flat=True).first()
        if primo is not None:
            qs = qs.filter(pk__lt=primo)
    return qs.order_by("-pk").first()


def messaggi(conversazione, turno=None):
    """La storia per il modello: il riassunto più recente (se c'è) e gli eventi dopo di esso."""
    riassunto = _riassunto_per(conversazione, turno)
    eventi = conversazione.eventi.exclude(tipo=Evento.RIASSUNTO).order_by("pk")
    if riassunto is None:
        return [ev.dati for ev in eventi]
    dopo = [ev.dati for ev in eventi.filter(pk__gt=riassunto.dati["fino_a"])]
    if not riassunto.dati.get("testo"):               # una barriera: si riparte da capo
        return dopo
    prefazione = PREFAZIONE.format(testo=riassunto.dati["testo"])
    if dopo and dopo[0]["ruolo"] == "utente":
        dopo[0] = {**dopo[0], "testo": prefazione + dopo[0]["testo"]}
    else:
        dopo.insert(0, {"ruolo": "utente", "testo": prefazione.strip()})
    return dopo


def usato_da(turno):
    """Se il turno ha lavorato su un riassunto (non su una barriera): la sua storia comincia da una sintesi."""
    if turno.conversazione_id is None or not Evento.objects.filter(turno=turno).exists():
        return False
    riassunto = _riassunto_per(turno.conversazione, turno)
    return bool(riassunto and riassunto.dati.get("testo"))


def _risultato(r):
    contenuto = str(r.get("contenuto", ""))
    if len(contenuto) > MAX_RISULTATO:
        contenuto = (f"{contenuto[:MAX_RISULTATO]}\n[… risultato tagliato qui: {len(contenuto)} caratteri in tutto; "
                     "il resto si rilegge con lo strumento]")
    return f"RISULTATO{' (errore)' if r.get('errore') else ''}: {contenuto}"


def _righe(ev):
    d = ev.dati
    if d["ruolo"] == "utente":
        return [f"UTENTE: {d['testo']}"]
    if d["ruolo"] == "assistente":
        return [f"ASSISTENTE: {b['testo']}" if b["tipo"] == "testo" else
                f"ASSISTENTE usa {b['nome']}({json.dumps(b['argomenti'], ensure_ascii=False)})" for b in d.get("blocchi", [])]
    return [_risultato(r) for r in d.get("risultati", [])]


def _fino_a_che_entra(vecchi, riassunto):
    """Fin dove riassumere perché la trascrizione stia in MAX_TRASCRIZIONE, tagliando prima di una domanda: una chat
    cresciuta oltre (i riassunti non riuscivano) si riassume a rate, un turno dopo l'altro, senza buttare l'inizio."""
    spazio = MAX_TRASCRIZIONE - (len(riassunto.dati.get("testo") or "") + 30 if riassunto else 0)
    usato, taglio, precedente = 0, None, None
    for ev in vecchi.order_by("pk"):
        if ev.tipo == Evento.UTENTE and not ev.dati.get("richiamo") and precedente is not None:
            if usato > spazio:
                break
            taglio = precedente
        usato += sum(len(r) + 2 for r in _righe(ev))
        precedente = ev.pk
    if usato <= spazio:
        return precedente
    return taglio or precedente                         # un turno solo più lungo di tutto: lo taglia _trascrizione


def _trascrizione(conversazione, fino_a, riassunto):
    """La parte da riassumere in testo. Oltre MAX_TRASCRIZIONE si perdono i messaggi più vecchi, non il riassunto
    precedente (prima si tagliava dall'inizio, e il primo a sparire era proprio lui)."""
    testa = [f"Riassunto precedente:\n{riassunto.dati['testo']}"] if riassunto and riassunto.dati.get("testo") else []
    eventi = conversazione.eventi.exclude(tipo=Evento.RIASSUNTO).filter(pk__lte=fino_a).order_by("pk")
    if riassunto:
        eventi = eventi.filter(pk__gt=riassunto.dati["fino_a"])
    righe = [riga for ev in eventi for riga in _righe(ev)]
    spazio = MAX_TRASCRIZIONE - sum(len(t) + 2 for t in testa)
    tenute, usato = [], 0
    for riga in reversed(righe):
        if usato + len(riga) + 2 > spazio:
            tenute.append("[… messaggi più vecchi non inclusi]")
            break
        tenute.append(riga)
        usato += len(riga) + 2
    return "\n\n".join(testa + list(reversed(tenute)))


def soglia(turno):
    """La soglia del riassunto: SOGLIA, o metà della finestra del modello che ha risposto se è più piccola (un modello
    locale da 32.000 token perdeva l'inizio della chat ben prima dei 150.000 caratteri)."""
    finestre = [getattr(getattr(turno, "modello", None), "contesto", None)]
    if getattr(getattr(turno, "conversazione", None), "riservata", False):
        from ..models import Modello               # da qui risponde solo un modello locale: conta il più piccolo
        finestre += list(Modello.objects.filter(attivo=True, provider__locale=True).values_list("contesto", flat=True))
    finestre = [f for f in finestre if f]
    return min(SOGLIA, int(min(finestre) * CARATTERI_PER_TOKEN_DI_FINESTRA)) if finestre else SOGLIA


def _dimensione(eventi):
    return sum(len(json.dumps(ev.dati, ensure_ascii=False)) for ev in eventi)


def _da_aspettare(conversazione):
    """Un riassunto in corso, o uno fallito da poco: non si riprova a ogni messaggio."""
    ultimo = Turno.objects.filter(conversazione=conversazione, compito="riassunti").order_by("-pk").first()
    if ultimo is None:
        return False
    adesso = timezone.now()
    if ultimo.stato == Turno.IN_CORSO:
        return ultimo.iniziato > adesso - IN_CORSO_DA_TROPPO
    return ultimo.stato == Turno.ERRORE and ultimo.iniziato > adesso - ATTESA_DOPO_ERRORE


def dopo_il_turno(turno):
    """A risposta consegnata: se la storia supera la soglia, riassume la parte vecchia per i messaggi successivi.
    True se ha riassunto."""
    conversazione = turno.conversazione
    riassunto = _ultimo_riassunto(conversazione)
    eventi = conversazione.eventi.exclude(tipo=Evento.RIASSUNTO)
    if riassunto:
        eventi = eventi.filter(pk__gt=riassunto.dati["fino_a"])
    limite = soglia(turno)
    if _dimensione(eventi) < limite:
        return False
    domande = list(eventi.filter(tipo=Evento.UTENTE).exclude(dati__has_key="richiamo").order_by("-pk")
                   .values_list("pk", flat=True)[:TESTUALI])
    if len(domande) < TESTUALI:
        return False
    vecchi = eventi.filter(pk__lt=domande[-1])
    if not vecchi.exists() or _dimensione(vecchi) < limite // MINIMO_DA_RIASSUMERE or _da_aspettare(conversazione):
        return False
    return _riassumi(turno, _fino_a_che_entra(vecchi, riassunto), riassunto)


def _riassumi(turno, fino_a, riassunto):
    conversazione = turno.conversazione
    lavoro = Turno.objects.create(conversazione=conversazione, utente=turno.utente, azienda=turno.azienda,
                                  compito="riassunti")
    testo, modello = [], None
    try:
        from ..protezione import Protezione, Vault
        # la mappa dei segnaposto della chat, senza salvarla: il riassunto gira accanto al messaggio successivo, e
        # salvando la sua potrebbe cancellare quella del turno partito intanto (lo stesso segnaposto a due persone).
        # Il riassunto torna in chiaro; al prossimo turno si maschera con la mappa della chat.
        protezione = Protezione(None)
        protezione.vault = Vault(type(conversazione).objects.filter(pk=conversazione.pk).values_list("segnaposto", flat=True).first())
        profilo = catalogo.profilo_per("riassunti", turno.azienda, conversazione.ambito)
        catena = limiti.ammessi(catalogo.catena(profilo, turno.azienda), turno.utente)
        from .. import riservatezza
        catena = riservatezza.filtra(catena, conversazione, turno.azienda)  # chat riservata: riassunto solo in locale
        for pezzo in gateway(catena, protezione=protezione, sistema=SISTEMA,
                             messaggi=[{"ruolo": "utente", "testo": _trascrizione(conversazione, fino_a, riassunto)}],
                             max_token=4000, effort=profilo.effort):
            if isinstance(pezzo, Inizio):
                modello = lavoro.modello = pezzo.modello
            elif isinstance(pezzo, Testo):
                testo.append(pezzo.testo)
            elif isinstance(pezzo, Uso) and modello is not None:
                lavoro.addebita(modello, pezzo.come_dict())
    except (ErroreModello, catalogo.NessunModello) as e:
        log.warning("conversazione %s non riassunta: %s", conversazione.pk, e)
        lavoro.stato, lavoro.errore = Turno.ERRORE, str(e)
    except Exception as e:                         # mai un turno del riassunto lasciato «in corso»
        log.exception("riassunto della conversazione %s", conversazione.pk)
        lavoro.stato, lavoro.errore = Turno.ERRORE, repr(e)[:2000]
    else:
        lavoro.stato = Turno.COMPLETATO
    lavoro.testo, lavoro.finito = "".join(testo).strip(), timezone.now()
    lavoro.save()
    if lavoro.stato != Turno.COMPLETATO or not lavoro.testo:
        return False
    if not conversazione.eventi.filter(pk=fino_a).exists():
        return False                                   # intanto l'utente è ripartito da prima: riassume ciò che non c'è più
    Evento.objects.create(conversazione=conversazione, turno=turno, tipo=Evento.RIASSUNTO,
                          dati={"ruolo": "riassunto", "testo": lavoro.testo, "fino_a": fino_a})
    return True


def barriera(conversazione, motivo):
    """Da qui il modello riparte da capo: un riassunto vuoto dopo l'ultimo evento (nessun modello chiamato). La chat
    resta com'è per chi la guarda. Niente se l'ultimo evento è già una barriera o se non c'è niente prima."""
    ultimo = conversazione.eventi.order_by("-pk").first()
    if ultimo is None or (ultimo.tipo == Evento.RIASSUNTO and not ultimo.dati.get("testo")):
        return None
    fino_a = conversazione.eventi.exclude(tipo=Evento.RIASSUNTO).order_by("-pk").values_list("pk", flat=True).first()
    if fino_a is None:
        return None
    return Evento.objects.create(conversazione=conversazione, tipo=Evento.RIASSUNTO,
                                 dati={"ruolo": "riassunto", "testo": "", "fino_a": fino_a, "motivo": motivo})
