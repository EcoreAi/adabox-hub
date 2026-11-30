"""Il turno dell'assistente: dalla domanda alla risposta, passo dopo passo (modello → strumenti → modello...).

- Il contesto del modello si ricostruisce solo dal log degli eventi (sola aggiunta).
- Budget per turno: passi, secondi, costo. Al superamento si chiude in modo controllato, mai con un'eccezione.
- Ogni chiamata a uno strumento ha un risultato: se il turno si ferma a metà, se ne scrive uno sintetico.
- Il testo in uscita si salva sul turno a intervalli brevi: lo streaming lo segue dal database.
"""
import logging
import threading
import time
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import close_old_connections, connection, transaction
from django.utils import timezone

from .. import catalogo, proposte, protezione, strumenti
from ..gateway import ChiamataStrumento, ErroreModello, Fine, Inizio, Testo, Uso, esegui as gateway
from core import allegati as core_allegati

from .. import allegati_chat, contesto_utente
from ..models import Artifact, Conversazione, Evento, MessaggioChat, Proposta, Turno
from . import prompt

log = logging.getLogger("ai.motore")

MAX_PASSI = 12
DI_SERVIZIO = ("titoli", "riassunti", "classificazione", "esperto")       # turni senza una risposta da mostrare
MAX_SECONDI = 300
MAX_COSTO = Decimal("0.50")                     # dollari per turno
MAX_TOKEN_DESCRIZIONE = 350                     # descrizione di un'immagine fatta in locale (su CPU circa 40 secondi)
INTERVALLO_SALVATAGGIO = 0.25                   # secondi tra due salvataggi del testo in uscita
SENZA_BATTITO = timedelta(seconds=90)
ATTESA_STOP = 10                                # secondi: quanto si aspetta che un turno fermato si chiuda

MESSAGGI_ERRORE = {
    "AUTENTICAZIONE": "La chiave API del modello non è valida: avvisa l'amministratore.",
    "RATE_LIMIT": "Il servizio del modello è sovraccarico in questo momento: riprova tra poco.",
    "CONTESTO": "La conversazione è diventata troppo lunga: aprine una nuova.",
    "CONFIGURAZIONE": "L'assistente non è configurato: manca un modello o una chiave API.",
    "RICHIESTA": "Il provider ha rifiutato la richiesta: controlla URL, modello e chiave nelle impostazioni "
                 "dell'assistente.",
    "SILENZIO": "Il modello non ha risposto in tempo: riprova tra poco.",
    "PII": "Il servizio che protegge i dati personali non risponde: per sicurezza non ho inviato nulla al modello. "
           "Riprova tra poco o avvisa l'amministratore.",
}


def messaggi_del_modello(conversazione, turno=None):
    """La storia neutra per il gateway, dal log degli eventi (dall'ultimo riassunto, se la conversazione è lunga; per
    un turno, dall'ultimo fatto prima che cominciasse)."""
    from .compattazione import messaggi
    return messaggi(conversazione, turno)


def segna_interrotti(conversazione=None):
    """I turni senza segno di vita da troppo: interrotti (processo riavviato), con la storia rimessa in ordine."""
    limite = timezone.now() - SENZA_BATTITO
    qs = Turno.objects.filter(stato=Turno.IN_CORSO, battito__lt=limite)
    if conversazione is not None:
        qs = qs.filter(conversazione=conversazione)
    for t in qs:
        # una sola volta anche con più chiamanti insieme (la pagina, il flusso, un invio): vince chi lo chiude
        if not Turno.objects.filter(pk=t.pk, stato=Turno.IN_CORSO).update(
                stato=Turno.INTERROTTO, finito=timezone.now(), errore="nessun segno di vita"):
            continue
        _chiudi_chiamate_aperte(t, "Il turno si è interrotto prima del risultato: verifica lo stato prima di riprovare.")
        if t.compito in DI_SERVIZIO:                    # titolo o riassunto: la risposta c'era già, niente avviso
            continue
        avviso = ("_La risposta si è interrotta (il servizio si è riavviato): premi Rigenera per riprovare._"
                  if t.compito == "chat" and not t.voce else "La risposta si è interrotta (il servizio si è riavviato): riprova.")
        t.testo = f"{t.testo.strip()}\n\n{avviso}" if t.testo.strip() else avviso
        Turno.objects.filter(pk=t.pk).update(testo=t.testo)
        if t.conversazione_id:
            # nella chat resta ciò che si era già visto e la spiegazione (prima: niente, e la domanda senza risposta);
            # nella storia del modello una risposta, così l'alternanza utente/assistente resta in ordine
            ultimo = t.conversazione.eventi.exclude(tipo=Evento.RIASSUNTO).order_by("-pk").first()
            if ultimo is None or ultimo.tipo != Evento.ASSISTENTE or any(
                    b.get("tipo") == "strumento" for b in ultimo.dati.get("blocchi", [])):
                Evento.objects.create(conversazione=t.conversazione, turno=t, tipo=Evento.ASSISTENTE, dati={
                    "ruolo": "assistente", "blocchi": [{"tipo": "testo", "testo": t.testo}]})
            MessaggioChat.objects.create(conversazione=t.conversazione, ruolo=MessaggioChat.ASSISTENTE, testo=t.testo, turno=t)


def _chiudi_chiamate_aperte(turno, motivo):
    """Se l'ultimo evento dell'assistente ha chiamate senza risultato, si aggiunge un risultato sintetico."""
    if turno.conversazione_id is None:
        return
    ultimo = turno.conversazione.eventi.exclude(tipo=Evento.RIASSUNTO).order_by("-pk").first()
    if ultimo is None or ultimo.tipo != Evento.ASSISTENTE:
        return
    aperte = [b for b in ultimo.dati.get("blocchi", []) if b["tipo"] == "strumento"]
    if aperte:
        Evento.objects.create(conversazione=turno.conversazione, turno=turno, tipo=Evento.STRUMENTO, dati={
            "ruolo": "strumento", "risultati": [{"id": b["id"], "contenuto": f"ESITO SCONOSCIUTO: {motivo}",
                                                 "errore": True} for b in aperte]})


def in_corso_di(conversazione):
    """La risposta che l'utente sta aspettando. I turni del titolo e del riassunto non contano: girano dopo la risposta,
    e se bloccassero la chat il messaggio scritto in quel momento andrebbe perso."""
    return conversazione.turni.filter(stato=Turno.IN_CORSO).exclude(compito__in=("titoli", "riassunti")).first()


def compito_di(turno):
    return getattr(turno, "compito", "chat")


class NonSiPuoRipartire(Exception):
    """Il messaggio per l'utente: perché non si può rigenerare o modificare da quel punto."""


def riparti(conversazione, messaggio, testo, utente, azienda=None):
    """Rigenera o modifica: il messaggio resta con i suoi allegati, ciò che viene dopo sparisce, e la cronologia del
    modello (ricostruita dagli eventi) torna a quel punto, riassunti compresi. I turni restano: i costi sono stati
    pagati. Una proposta già eseguita ferma tutto: cancellare la risposta non annullerebbe la modifica ai dati."""
    segna_interrotti(conversazione)
    with transaction.atomic():
        if in_corso_di(conversazione) is not None:
            raise NonSiPuoRipartire("C'è già una risposta in corso: fermala o aspetta che finisca.")
        posizione = conversazione.messaggi.filter(ruolo=MessaggioChat.UTENTE, pk__lt=messaggio.pk).count()
        # i richiami dei controlli a fine risposta sono eventi dell'utente scritti dal codice, non domande
        domande = list(conversazione.eventi.filter(tipo=Evento.UTENTE).exclude(dati__has_key="richiamo").order_by("pk")
                       .values_list("pk", flat=True))
        if messaggio.ruolo != MessaggioChat.UTENTE or posizione >= len(domande):
            raise NonSiPuoRipartire("Da questo messaggio non si può ripartire.")
        da_togliere = conversazione.eventi.filter(pk__gte=domande[posizione])
        domanda = Evento.objects.filter(pk=domande[posizione]).select_related("turno").first()
        originale, conferma = domanda.turno, domanda.dati.get("immagini_confermate")
        # ciò che la domanda aveva ricevuto con sé: gli esiti delle proposte decise prima (già segnati come comunicati,
        # non tornerebbero più) e la nota di chi l'ha mandata («Chiedi ad Ada»: la pagina). Non la nota della voce:
        # si rigenera dalla chat scritta.
        esiti_prima = domanda.dati.get("esiti") or []
        # solo dalle chat: la nota di una pianificata («l'utente non è presente») o di «Scrivi con Ada» non vale per il
        # turno di chat che la rigenera
        dalla_chat = compito_di(originale) == "chat" and not getattr(originale, "voce", False)
        nota_prima = domanda.dati.get("nota_chiamante", "") if dalla_chat else ""
        materiale_prima = domanda.dati.get("materiale_chiamante", "") if dalla_chat else ""
        compito, con_web = getattr(originale, "compito", "chat"), getattr(originale, "web", True)
        turni_tolti = set(da_togliere.exclude(turno=None).values_list("turno_id", flat=True))
        decise = Proposta.objects.filter(turno_id__in=turni_tolti)
        if decise.filter(stato=Proposta.ESEGUITA).exists():
            raise NonSiPuoRipartire("In questa parte della chat una modifica ai dati è già stata eseguita: ripartire non "
                                    "la annullerebbe. Scrivi un nuovo messaggio.")
        decise.filter(stato=Proposta.IN_ATTESA).update(stato=Proposta.ANNULLATA, esito="Chat ripartita da un messaggio precedente.")
        decise.update(comunicata=True)
        Artifact.objects.filter(turno_id__in=turni_tolti, salvato=False).delete()
        conversazione.messaggi.filter(pk__gt=messaggio.pk).delete()
        da_togliere.delete()
        messaggio.testo = testo
        messaggio.save(update_fields=["testo"])
    if compito == "ricerca":
        from .. import ricerca
        return avvia(conversazione, testo, utente, azienda, messaggio=messaggio, compito=compito, nota=ricerca.ISTRUZIONI,
                     immagini_confermate=conferma, esiti=esiti_prima)
    return avvia(conversazione, testo, utente, azienda, messaggio=messaggio, web=con_web, immagini_confermate=conferma,
                 nota=nota_prima, esiti=esiti_prima, materiale=materiale_prima)


def avvia(conversazione, testo, utente, azienda=None, compito="chat", sincrono=False, nota="", file=(), messaggio=None, web=True,
          immagini_confermate=None, voce=False, esiti=None, materiale="", costo_massimo=None):
    """Registra la domanda e avvia il turno: in un thread, oppure nel processo stesso con `sincrono` (worker delle
    pianificate) o AI_TURNI_SINCRONI (test). `nota` va al modello nel <contesto>, non nella chat; `materiale` (testi
    scritti da altri: una pagina, un evento) nel blocco <materiale>, che il modello legge senza eseguire. `file`: gli allegati
    del messaggio, già controllati. `messaggio`: quello esistente, quando si riparte da lì."""
    segna_interrotti(conversazione)
    in_corso = in_corso_di(conversazione)
    if in_corso is not None:
        return in_corso
    with transaction.atomic():
        turno = Turno.objects.create(conversazione=conversazione, utente=utente, azienda=azienda, compito=compito, web=web, voce=voce)
        esiti = [*(esiti or []), *proposte.da_comunicare(conversazione)]
        nota_chiamante, materiale_chiamante = nota, materiale
        if messaggio is None:
            messaggio = MessaggioChat.objects.create(conversazione=conversazione, ruolo=MessaggioChat.UTENTE, testo=testo)
        for f in file:
            core_allegati.salva(messaggio, f, utente)
        from .. import riservatezza
        if (motivo := riservatezza.motivo_area(conversazione, azienda)):    # la nota dell'area elenca i documenti
            riservatezza.segna(conversazione, motivo)
        nota = "\n".join(n for n in (contesto_utente.nota_memoria_per(conversazione, utente, azienda), contesto_utente.nota_progetto(conversazione),
                                     nota, allegati_chat.nota(messaggio)) if n)
        immagini = [a.pk for a in allegati_chat.immagini_di(messaggio)]
        # chi ha confermato l'invio delle immagini verso il cloud, e quando: resta nella storia della chat
        conferma = immagini_confermate if immagini and immagini_confermate else None
        if conferma is True:
            conferma = {"utente": utente.username, "quando": timezone.now().isoformat()}
        Evento.objects.create(conversazione=conversazione, turno=turno, tipo=Evento.UTENTE, dati={
            "ruolo": "utente", "testo": prompt.con_contesto(testo, utente, azienda, conversazione.ambito, esiti, nota, materiale),
            **({"immagini": immagini} if immagini else {}), **({"immagini_confermate": conferma} if conferma else {}),
            **({"esiti": esiti} if esiti else {}), **({"nota_chiamante": nota_chiamante} if nota_chiamante else {}),
            **({"materiale_chiamante": materiale_chiamante} if materiale_chiamante else {})})
        if conferma:
            log.info("immagini verso il cloud confermate da %s (chat %s, allegati %s)", utente.username, conversazione.pk, immagini)
    if sincrono or getattr(settings, "AI_TURNI_SINCRONI", False):
        esegui(turno.pk, costo_massimo)
    else:
        threading.Thread(target=_in_thread, args=(turno.pk, costo_massimo), daemon=True, name=f"ai-turno-{turno.pk}").start()
    return turno


def _in_thread(turno_id, costo_massimo=None):
    close_old_connections()
    try:
        esegui(turno_id, costo_massimo)
    finally:
        connection.close()


def ferma(turno):
    Turno.objects.filter(pk=turno.pk, stato=Turno.IN_CORSO).update(richiesta_stop=True)


def ferma_e_attendi(turno, secondi=None, intervallo=0.2):
    """Chiede lo stop e aspetta che il turno si chiuda davvero: lo stop si vede solo tra un pezzo di testo e l'altro e
    a fine strumento, quindi può volerci qualche secondo. True se si è chiuso in tempo. Serve a chi deve avviare
    subito un altro turno nella stessa conversazione (a voce, dopo un'interruzione): `avvia` con un turno ancora in
    corso restituisce quello, e la domanda nuova andrebbe persa."""
    ferma(turno)
    scadenza = time.monotonic() + (ATTESA_STOP if secondi is None else secondi)
    while Turno.objects.filter(pk=turno.pk, stato=Turno.IN_CORSO).exists():
        if time.monotonic() >= scadenza:
            return False
        time.sleep(intervallo)
    return True


class _Fermati(Exception):
    pass


CARATTERI_PER_TOKEN = 4
TOKEN_PER_IMMAGINE = 1600                       # circa, per un'immagine da un megapixel


def _stima_fermata(sistema, richiesta, strumenti, testo):
    """L'uso stimato di una risposta fermata prima che il modello lo dicesse. Prompt e strumenti come lettura dalla
    cache (sono il prefisso che si ripete: con i fornitori senza prezzo della cache vale quello dell'input); le immagini
    a un costo fisso, non come il loro base64 (prima centinaia di migliaia di token per una foto)."""
    import json
    testi = [{k: v for k, v in m.items() if k != "immagini_dati"} for m in richiesta]
    immagini = sum(len(m.get("immagini_dati") or []) for m in richiesta)
    return {"input": len(json.dumps(testi, ensure_ascii=False, default=str)) // CARATTERI_PER_TOKEN + immagini * TOKEN_PER_IMMAGINE,
            "cache_lettura": len(sistema + json.dumps(strumenti, ensure_ascii=False, default=str)) // CARATTERI_PER_TOKEN,
            "output": max(1, len(testo) // CARATTERI_PER_TOKEN), "stimato": 1}


TETTO_MENSILE = "il tetto di spesa mensile dell'assistente"


def costo_massimo_di(turno):
    """La spesa massima di una risposta: più ampia per la ricerca approfondita."""
    from .. import ricerca
    return ricerca.COSTO if getattr(turno, "compito", "") == ricerca.COMPITO else MAX_COSTO


class _Esecuzione:
    def __init__(self, turno, costo_massimo=None):
        from .. import ricerca
        self.turno = turno
        self.inizio = time.monotonic()
        lunga = turno.compito == ricerca.COMPITO          # la ricerca approfondita ha un budget più ampio
        self.passi, self.secondi, self.costo = (ricerca.PASSI, ricerca.SECONDI, ricerca.COSTO) if lunga else (MAX_PASSI, MAX_SECONDI, MAX_COSTO)
        if costo_massimo is not None:                     # un esperto: quello che resta alla risposta che lo chiede
            self.costo = min(self.costo, costo_massimo)
        self.ultimo_salvataggio = 0.0
        self.testo_turno = []                     # tutto il testo visibile del turno (tra un passo e l'altro)
        self.protezione = None
        self.extra = {}                           # del contesto degli strumenti: qui gli esperti sommano il loro costo
        self.ricontrollato = False                # la guardia dei dati senza fonti ha già chiesto di rifare
        self.una_per_una_richiamata = False       # idem per totali e classifiche da record letti uno per uno
        self.ricordo_richiamato = False           # idem per «me lo ricorderò» senza lo strumento ricorda
        self.grafico_richiamato = False           # il grafico scritto come testo: chiesto una volta di usare lo strumento

    def salva_testo(self, forza=False):
        adesso = time.monotonic()
        if forza or adesso - self.ultimo_salvataggio >= INTERVALLO_SALVATAGGIO:
            self.ultimo_salvataggio = adesso
            self.turno.testo, self.turno.battito = "".join(self.testo_turno), timezone.now()
            self.turno.save(update_fields=["testo", "battito"])
            if Turno.objects.filter(pk=self.turno.pk, richiesta_stop=True).exists():
                raise _Fermati

    def fermato(self):
        """Stop chiesto: il gateway lo guarda prima di provare un altro modello (dopo un silenzio, un errore), così lo
        stop vale anche quando il modello non scrive niente."""
        return Turno.objects.filter(pk=self.turno.pk, richiesta_stop=True).exists()

    def avanzamento(self, voce):
        self.turno.avanzamento = [*self.turno.avanzamento, voce]
        self.turno.battito = timezone.now()
        self.turno.save(update_fields=["avanzamento", "battito"])

    def aggiungi_uso(self, modello, uso):
        self.turno.addebita(modello, uso.come_dict())

    def oltre_budget(self):
        """Il motivo per cui il turno si ferma prima del prossimo passo, o None. Nel costo della risposta contano anche
        gli esperti consultati (ognuno ha un turno suo: senza, dodici passi da otto esperti l'uno non avevano tetto); il
        tetto mensile dell'azienda si riguarda a ogni passo, non solo all'inizio (il costo si salva passo per passo,
        così lo vedono anche le chat che girano insieme)."""
        from decimal import Decimal as D

        from .. import limiti
        if time.monotonic() - self.inizio > self.secondi:
            return "il tempo massimo del turno"
        if self.turno.costo + D(str(self.extra.get("costo_esperti", 0))) > self.costo:
            return "la spesa massima per una risposta"
        if self.turno.passi and limiti.tetto_raggiunto(self.turno.azienda):
            return TETTO_MENSILE
        return None


# i compiti le cui risposte vanno a una persona (la chat, anche a voce, le pianificate, la ricerca approfondita): lì si
# guarda se i numeri vengono da letture. Non i titoli, i riassunti, gli esperti (rispondono al modello) e «Scrivi con Ada».
GUARDATI = ("chat", "pianificate", "ricerca")

BATTITO_OGNI = 20                               # secondi tra due segni di vita mentre il turno non scrive
BATTITO_MASSIMO = 1800                          # oltre, un turno muto è bloccato davvero: lo si può dichiarare interrotto


class _Battito:
    """Il segno di vita del turno mentre non scrive: uno strumento lungo (un esperto arriva a 300 secondi), un modello
    che ragiona a lungo prima della prima parola. `battito` si aggiornava solo con il testo e all'inizio e alla fine
    degli strumenti: dopo 90 secondi di silenzio chi apriva la chat lo faceva dichiarare interrotto (segna_interrotti)
    mentre lavorava ancora, con risultati sintetici nel log e poi quelli veri, e un secondo turno accanto al primo."""

    def __init__(self, turno_id, ogni=None, massimo=None):
        self.turno_id = turno_id
        self.ogni = BATTITO_OGNI if ogni is None else ogni
        self.massimo = BATTITO_MASSIMO if massimo is None else massimo
        self._fine = threading.Event()

    def segna(self):
        Turno.objects.filter(pk=self.turno_id, stato=Turno.IN_CORSO).update(battito=timezone.now())

    def _gira(self):
        scadenza = time.monotonic() + self.massimo
        try:
            while not self._fine.wait(self.ogni) and time.monotonic() < scadenza:
                try:
                    self.segna()
                except Exception:                  # il database occupato un momento: si riprova al giro dopo
                    log.exception("battito del turno %s", self.turno_id)
        finally:
            connection.close()                     # thread suo, connessione sua

    def __enter__(self):
        threading.Thread(target=self._gira, daemon=True, name=f"ai-battito-{self.turno_id}").start()
        return self

    def __exit__(self, *errore):
        self._fine.set()


def esegui(turno_id, costo_massimo=None):
    with _Battito(turno_id):
        return _esegui(turno_id, costo_massimo)


def _esegui(turno_id, costo_massimo=None):
    turno = Turno.objects.select_related("conversazione", "utente", "azienda").get(pk=turno_id)
    conversazione, utente = turno.conversazione, turno.utente
    e = _Esecuzione(turno, costo_massimo)
    try:
        from .. import limiti
        limiti.verifica(turno.azienda, utente, turno=turno)
        from .. import assistenti
        assistente = assistenti.risolvi(conversazione, utente)
        if assistente is not None and assistente.profilo_id and assistente.profilo.attivo:
            profilo, anelli = assistente.profilo, catalogo.catena(assistente.profilo, turno.azienda)
        else:
            # a voce: il profilo «voce» (un modello veloce e regolare, risposte corte) se l'amministratore l'ha creato,
            # altrimenti quello della chat con «Automatico»
            profilo = catalogo.profilo_per("voce" if turno.voce and turno.compito == "chat" else turno.compito,
                                           turno.azienda, conversazione.ambito)
            anelli = (catalogo.automatico(profilo, turno.azienda) if profilo.compito == "chat"
                      else catalogo.catena(profilo, turno.azienda))
        from .. import funzioni
        scelto = conversazione.modello if funzioni.attiva("piu_modelli") else None
        catena = limiti.ammessi(catalogo.con_scelta(anelli, scelto, turno.azienda), utente)
        from .. import riservatezza
        catena = riservatezza.filtra(catena, conversazione, turno.azienda)   # chat riservata: solo modelli locali
        from ..strumenti import web
        ammessi = {s.nome: s for s in assistenti.filtra_strumenti(
            web.filtra(strumenti.disponibili(utente, conversazione.ambito, turno.azienda), turno.azienda, turno.web), assistente, esperto=turno.compito == "esperto")}
        if turno.voce:                                    # «Parla con Ada»: solo gli strumenti utili al telefono
            from ..parla import STRUMENTI_VOCE
            ammessi = {n: s for n, s in ammessi.items() if n in STRUMENTI_VOCE}
        if turno.compito == "aiuto":                      # «Scrivi con Ada»: solo letture del gestionale
            from .. import aiuto_testi
            ammessi = aiuto_testi.filtra_strumenti(ammessi)
        ammessi = riservatezza.senza_uscite(ammessi, conversazione)   # chat riservata: niente web né sistemi esterni
        copia, con_immagine, nell_ultimo = allegati_chat.con_immagini(messaggi_del_modello(conversazione, turno))
        senza_immagini = False
        if con_immagine:
            confermate = _immagini_confermate(conversazione)
            adatti = [a for a in catena if allegati_chat.modello_ammesso_per_immagini(a[0], turno.azienda, confermate)]
            locali = allegati_chat.visione_locale(turno.azienda)
            if not adatti and nell_ultimo and locali:
                # l'immagine non può uscire: la descrive un modello sui nostri server e la descrizione (testo, mascherato
                # come il resto) va al modello della chat, che tiene strumenti e dati del gestionale
                _descrivi_in_locale(e, conversazione, copia, locali)
                copia, con_immagine, nell_ultimo = allegati_chat.con_immagini(messaggi_del_modello(conversazione, turno))
        if con_immagine:
            if adatti:
                catena = adatti
            elif nell_ultimo:
                raise catalogo.NessunModello("Nessun modello abilitato può leggere questa immagine.")
            else:                                      # un'immagine di prima: la chat continua senza vederla
                senza_immagini = True
        sistema = prompt.sistema(assistente)
        contesto = strumenti.Contesto(utente=utente, azienda=turno.azienda, conversazione=conversazione, turno=turno, extra=e.extra)
        e.protezione = protezione.Protezione(conversazione)
        for passo in range(1, e.passi + 1):
            motivo = e.oltre_budget()
            if motivo:
                seguito = "L'amministratore può alzarlo nelle impostazioni." if motivo == TETTO_MENSILE else "Chiedimi di continuare."
                _chiudi(e, Turno.COMPLETATO, f"\n\n_Mi fermo qui: ho raggiunto {motivo}. {seguito}_")
                return turno
            turno.passi = passo
            modello, chiamate, fine, usato = None, [], None, False
            testo_passo = []
            richiesta = (messaggi_del_modello(conversazione, turno) if senza_immagini
                         else allegati_chat.con_immagini(messaggi_del_modello(conversazione, turno))[0])
            try:
                for pezzo in gateway(catena, protezione=e.protezione, sistema=sistema, fermato=e.fermato,
                                     messaggi=richiesta,
                                     strumenti=[s.definizione() for s in ammessi.values()],
                                     max_token=profilo.max_token, effort=profilo.effort):
                    if isinstance(pezzo, Inizio):
                        modello = pezzo.modello
                        turno.modello = modello
                    elif isinstance(pezzo, Testo):
                        testo_passo.append(pezzo.testo)
                        e.testo_turno.append(pezzo.testo)
                        e.salva_testo()
                    elif isinstance(pezzo, ChiamataStrumento):
                        chiamate.append(pezzo)
                    elif isinstance(pezzo, Uso):
                        e.aggiungi_uso(modello, pezzo)
                        usato = True
                    elif isinstance(pezzo, Fine):
                        fine = pezzo
            except _Fermati:
                if modello is not None and not usato:
                    # l'uso arriva solo a fine flusso: fermata a metà la risposta risultava gratis (e fuori dal tetto
                    # mensile). Una stima, segnata come tale
                    e.turno.addebita(modello, _stima_fermata(sistema, richiesta, [s.definizione() for s in ammessi.values()],
                                                             "".join(testo_passo)))
                _registra_parziale(turno, testo_passo)
                _chiudi(e, Turno.FERMATO, "\n\n_Risposta interrotta._")
                return turno
            if not Conversazione.objects.filter(pk=conversazione.pk).exists():
                # la chat è stata eliminata mentre Ada rispondeva: niente eventi né messaggi di una chat che non c'è
                log.info("turno %s: chat %s eliminata durante la risposta", turno.pk, conversazione.pk)
                _chiudi(e, Turno.INTERROTTO, errore="chat eliminata durante la risposta")
                return turno
            # il costo di questo passo subito nel database: il tetto mensile lo vedono anche gli altri turni in corso,
            # e un turno che muore a metà (riavvio) non perde quello che ha già speso
            turno.save(update_fields=["uso", "costo", "costo_fornito", "passi", "modello"])
            dati = {"ruolo": "assistente", "blocchi": fine.blocchi if fine else [{"tipo": "testo",
                                                                                 "testo": "".join(testo_passo)}]}
            if fine and fine.nativo:
                dati["nativo"] = fine.nativo
            if e.protezione.ultima_mascherata:
                dati["mascherato"] = True                 # i blocchi nativi contengono i segnaposto
            Evento.objects.create(conversazione=conversazione, turno=turno, tipo=Evento.ASSISTENTE, dati=dati)
            if not chiamate:
                # un richiamo cancella la risposta e chiede di rifarla: solo se c'è ancora un passo, altrimenti dopo
                # resterebbe solo «Mi fermo qui» e la risposta andrebbe persa
                si_puo_rifare = passo < e.passi and e.oltre_budget() is None
                from .. import guardia as _grafici
                if _grafici.grafico_nel_testo("".join(e.testo_turno)):
                    gia_disegnato = Artifact.objects.filter(turno=turno, tipo=Artifact.GRAFICO).exists()
                    if "grafico" in ammessi and not gia_disegnato and not e.grafico_richiamato and si_puo_rifare:
                        e.grafico_richiamato = True
                        log.info("turno %s: grafico scritto come testo, si chiede lo strumento", turno.pk)
                        _grafici.richiama_grafico(conversazione, turno)
                        e.testo_turno = []
                        e.salva_testo(forza=True)
                        continue
                    e.testo_turno = [_grafici.senza_grafico_testo("".join(e.testo_turno))]
                # niente dati senza fonti, né totali da record letti uno per uno: si chiede una volta di rifare; poi in
                # chat lo dice l'etichetta, a voce e nelle pianificate (nessuno la vede) il testo
                if turno.compito in GUARDATI:
                    from .. import guardia
                    nessuno_vede = turno.voce or turno.compito == "pianificate"
                    finale = "".join(testo_passo)
                    cifre = guardia.sospetti(turno, finale, solo_da_verificare=not nessuno_vede)
                    if cifre and not e.ricontrollato and si_puo_rifare:
                        e.ricontrollato = True
                        log.info("turno %s: risposta con dati senza fonti (%s): si rifà", turno.pk, cifre)
                        guardia.richiama(conversazione, turno, cifre)
                        e.testo_turno = []
                        e.salva_testo(forza=True)
                        continue
                    una_per_una = None if cifre else guardia.una_per_una(turno, finale)
                    if una_per_una and not e.una_per_una_richiamata and si_puo_rifare:
                        e.una_per_una_richiamata = True
                        log.info("turno %s: totali da %s record letti uno per uno: si rifà", turno.pk, una_per_una["letti"])
                        guardia.richiama_una_per_una(conversazione, turno, una_per_una)
                        e.testo_turno = []
                        e.salva_testo(forza=True)
                        continue
                    if (not cifre and not una_per_una and not e.ricordo_richiamato and si_puo_rifare
                            and guardia.promessa_senza_ricorda(turno, finale, ammessi)):
                        e.ricordo_richiamato = True
                        log.info("turno %s: promette di ricordare senza ricorda: si rifà", turno.pk)
                        guardia.richiama_ricordo(conversazione, turno)
                        e.testo_turno = []
                        e.salva_testo(forza=True)
                        continue
                    if nessuno_vede and cifre:
                        e.testo_turno.append(guardia.AVVISO)
                    elif nessuno_vede and una_per_una:
                        e.testo_turno.append(guardia.AVVISO_UNA_PER_UNA.format(**una_per_una))
                from .. import guardia as _guardia      # ciò che uno strumento chiede di non tacere (es. i passati)
                for frase in _guardia.da_ricordare(turno, "".join(e.testo_turno)):
                    e.testo_turno.append(f"\n\n{frase}")
                if fine and fine.motivo == "limite":
                    e.testo_turno.append("\n\n_La risposta ha raggiunto la lunghezza massima._")
                elif fine and fine.motivo == "rifiuto":
                    e.testo_turno.append("\n\n_Il modello non ha voluto rispondere a questa richiesta._")
                _chiudi(e, Turno.COMPLETATO)
                return turno
            if e.testo_turno and not "".join(e.testo_turno).endswith("\n"):
                e.testo_turno.append("\n\n")
            for c in chiamate:
                e.avanzamento({"strumento": c.nome, "stato": "in corso", "passo": passo})
            risultati = strumenti.esegui(chiamate, contesto, ammessi)
            for c, r in zip(chiamate, risultati):         # letture da fonti riservate: da qui solo modelli locali
                if not r["errore"] and (motivo := riservatezza.fonte_riservata(
                        c.nome, c.argomenti, r["contenuto"], turno.azienda, getattr(ammessi.get(c.nome), "app", ""), utente)):
                    riservatezza.segna(conversazione, motivo)
            catena = riservatezza.filtra(catena, conversazione, turno.azienda)
            ammessi = riservatezza.senza_uscite(ammessi, conversazione)
            Evento.objects.create(conversazione=conversazione, turno=turno, tipo=Evento.STRUMENTO,
                                  dati={"ruolo": "strumento", "risultati": risultati})
            e.avanzamento({"passo": passo, "fatti": [{"strumento": c.nome, "errore": r["errore"]}
                                                     for c, r in zip(chiamate, risultati)]})
            e.salva_testo(forza=True)
        _chiudi(e, Turno.COMPLETATO, "\n\n_Mi fermo qui: troppi passi per una sola risposta. Chiedimi di continuare._")
    except _Fermati:
        _chiudi(e, Turno.FERMATO, "\n\n_Risposta interrotta._")
    except (ErroreModello, catalogo.NessunModello) as errore:
        codice = getattr(errore, "codice", "CONFIGURAZIONE")
        if codice == "FERMATO":                        # stop chiesto mentre il modello taceva (gateway, tra due modelli)
            _chiudi_chiamate_aperte(turno, "risposta fermata dall'utente")
            _chiudi(e, Turno.FERMATO, "\n\n_Risposta interrotta._")
            return turno
        log.warning("turno %s: %s", turno.pk, errore)
        _chiudi_chiamate_aperte(turno, "il turno si è fermato per un errore")
        messaggio = MESSAGGI_ERRORE.get(codice, "Il modello non ha risposto: riprova tra poco.")
        if isinstance(errore, catalogo.NessunModello) or codice == "LIMITE":
            messaggio = str(errore)
        if isinstance(errore, catalogo.NessunModello) or codice in ("AUTENTICAZIONE", "CONFIGURAZIONE", "RICHIESTA"):
            messaggio += (" Un amministratore la sistema da **Impostazioni dell'assistente → Provider e chiavi** "
                          "(/ai/provider/).")
        _chiudi(e, Turno.ERRORE, f"\n\n⚠️ **{messaggio}**", errore=str(errore))
    except Exception as errore:                    # mai lasciare un turno appeso
        log.exception("turno %s", turno.pk)
        _chiudi_chiamate_aperte(turno, "il turno si è fermato per un errore interno")
        _chiudi(e, Turno.ERRORE, "\n\n_Si è verificato un errore interno._", errore=repr(errore))
    return turno


DESCRIVI = ("Descrivi in italiano, in modo fedele e concreto, l'immagine allegata: che cosa mostra e i testi leggibili, trascritti "
            "esattamente. Non inventare ciò che non si vede. Domanda dell'utente sull'immagine: {domanda}")


def _descrivi_in_locale(e, conversazione, messaggi, locali):
    """Fa descrivere le immagini dell'ultimo messaggio a un modello locale e mette la descrizione nella domanda, al posto
    dei file: il modello della chat (anche cloud) riceve solo il testo."""
    indice = max(i for i, m in enumerate(messaggi) if m.get("immagini_dati"))
    domanda = prompt.domanda_di(messaggi[indice]["testo"]).strip()[:1000]
    e.avanzamento({"strumento": "leggi_immagine", "stato": "in corso", "passo": 0})
    pezzi, modello = [], None
    for pezzo in gateway(locali, protezione=None, sistema="Descrivi le immagini in modo fedele, senza inventare.",
                         messaggi=[{"ruolo": "utente", "testo": DESCRIVI.format(domanda=domanda), "immagini_dati": messaggi[indice]["immagini_dati"]}],
                         strumenti=[], max_token=MAX_TOKEN_DESCRIZIONE, effort="none"):
        if isinstance(pezzo, Inizio):
            modello = pezzo.modello
        elif isinstance(pezzo, Testo):
            pezzi.append(pezzo.testo)
        elif isinstance(pezzo, Uso):
            e.aggiungi_uso(modello, pezzo)
    descrizione = "".join(pezzi).strip() or "(il modello locale non ha saputo descriverla)"
    ultimo = conversazione.eventi.filter(tipo=Evento.UTENTE, dati__has_key="immagini").order_by("-pk").first()
    dati = dict(ultimo.dati)
    dati["immagini_descritte"] = dati.pop("immagini")
    dati["testo"] += (f"\n\n<immagini_allegate descritte_da=\"{getattr(modello, 'etichetta', 'modello locale')}, sui nostri server\">\n"
                      f"Le immagini non ti vengono inviate: questa è la loro descrizione, fatta da un modello piccolo che può sbagliare "
                      f"i dettagli.\n{descrizione}\n</immagini_allegate>")
    ultimo.dati = dati
    ultimo.save(update_fields=["dati"])
    e.avanzamento({"passo": 0, "fatti": [{"strumento": "leggi_immagine", "errore": False}]})


def _immagini_confermate(conversazione):
    """Se l'utente ha confermato l'invio verso il cloud dell'ultima immagine (quella che va al modello)."""
    ultimo = conversazione.eventi.filter(tipo=Evento.UTENTE, dati__has_key="immagini").order_by("-pk").first()
    return bool(ultimo and ultimo.dati.get("immagini_confermate"))


def _registra_parziale(turno, testo_passo):
    if turno.conversazione_id:
        Evento.objects.create(conversazione=turno.conversazione, turno=turno, tipo=Evento.ASSISTENTE, dati={
            "ruolo": "assistente", "blocchi": [{"tipo": "testo", "testo": "".join(testo_passo) or "…"}]})


def _chiudi(e, stato, coda="", errore=""):
    turno = e.turno
    if coda:
        e.testo_turno.append(coda)
    testo = "".join(e.testo_turno).strip()
    if turno.conversazione_id and not Conversazione.objects.filter(pk=turno.conversazione_id).exists():
        # eliminata: il turno si chiude lo stesso, come le righe di costo che restano (segnali._restano_i_costi), senza
        # testo né altro della conversazione
        turno.conversazione, testo, turno.avanzamento, turno.provenienza = None, "", [], {}
    if stato == Turno.COMPLETATO and turno.conversazione_id:
        from .. import link_risposta                   # i link interni che non portano da nessuna parte restano testo
        try:
            testo = link_risposta.controlla(turno, testo)
        except Exception:                          # il controllo è un di più: non deve rompere il turno
            log.exception("link della risposta del turno %s", turno.pk)
    turno.testo, turno.stato, turno.finito, turno.errore = testo, stato, timezone.now(), errore[:2000]
    turno.battito = turno.finito
    if stato == Turno.COMPLETATO and turno.compito == "ricerca" and turno.conversazione_id:
        from .. import ricerca
        try:
            ricerca.concludi(turno)
        except Exception:                          # le fonti sono un di più: non devono rompere il turno
            log.exception("fonti della ricerca %s", turno.pk)
    if stato == Turno.COMPLETATO and turno.conversazione_id:
        from .. import provenienza
        try:
            turno.provenienza = provenienza.calcola(turno, testo, segnaposto=e.protezione.protetti if e.protezione else ())
        except Exception:                          # la provenienza è un di più: non deve rompere il turno
            log.exception("provenienza del turno %s", turno.pk)
        from .. import funzioni, verifica
        try:
            if funzioni.attiva("conoscenza") and verifica.accesa():
                citazioni = verifica.citazioni(turno, testo, e.protezione)
                if citazioni:
                    turno.provenienza = {**(turno.provenienza or {}), "citazioni": citazioni}
        except Exception:                          # anche la verifica è un di più
            log.exception("verifica delle citazioni del turno %s", turno.pk)
    with transaction.atomic():                         # insieme: chi vede il turno concluso trova già il messaggio
        turno.save()
        if turno.conversazione_id and testo:
            MessaggioChat.objects.create(conversazione=turno.conversazione, ruolo=MessaggioChat.ASSISTENTE, testo=testo,
                                         turno=turno)
            turno.conversazione.save(update_fields=["aggiornata"])
    if stato == Turno.COMPLETATO and turno.compito in ("chat", "ricerca") and turno.conversazione_id \
            and not turno.conversazione.nascosta:
        from . import titoli
        try:
            titoli.genera(turno.conversazione, turno.utente, turno.azienda)
        except Exception:                          # il titolo è un di più: non deve rompere il turno
            log.exception("titolo della conversazione %s", turno.conversazione_id)
    if stato == Turno.COMPLETATO and turno.compito in ("chat", "ricerca") and turno.conversazione_id:
        from . import compattazione                    # per i prossimi messaggi, a risposta consegnata
        try:
            compattazione.dopo_il_turno(turno)
        except Exception:                          # il riassunto è un di più: la risposta è già consegnata
            log.exception("riassunto della conversazione %s", turno.conversazione_id)
