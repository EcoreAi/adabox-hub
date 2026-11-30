"""Streaming di un turno con Server-Sent Events: segue il turno nel database (testo, avanzamento, fine).

Django 5.2 bufferizza le risposte in streaming se il tipo di generatore non corrisponde al server: sotto ASGI
(il servizio `stream` in produzione) serve un generatore asincrono, sotto WSGI (runserver, test) uno sincrono.
L'id di ogni evento di testo è la posizione nel testo: se la connessione cade, il browser riprende da lì."""
import asyncio
import json
import time

from asgiref.sync import sync_to_async
from django.contrib.auth.decorators import login_required
from django.db import InterfaceError, OperationalError, connection
from django.core.handlers.asgi import ASGIRequest
from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.views.decorators.http import require_GET

from .markdown import rendi
from .models import MessaggioChat, Turno

INTERVALLO = 0.15                       # secondi tra due letture del turno
DURATA_MASSIMA = 600                    # dopo, il browser si ricollega da solo
RESO = 0.4                              # secondi tra due invii del testo formattato
RESO_LUNGO = 2.0                        # ... per le risposte molto lunghe, che costano di più da formattare e spedire
TESTO_LUNGO = 20_000
BATTITO = 15                            # commento periodico: tiene viva la connessione attraverso i proxy


def _evento(nome, dati, id_evento=None):
    testa = f"id: {id_evento}\n" if id_evento is not None else ""
    return f"{testa}event: {nome}\ndata: {json.dumps(dati, ensure_ascii=False)}\n\n"


class _Stato:
    def __init__(self, posizione=0):
        self.posizione, self.avanzamento = posizione, -1
        self.reso, self.ultimo_reso = -1, 0.0


def _leggi(turno_id):
    """Il turno, riaprendo la connessione se è rotta: gira in un thread del pool, e dopo un riavvio del database il
    flusso restava fermo fino al riavvio del servizio. Nessuna query in più finché va tutto bene."""
    def lettura():
        return Turno.objects.filter(pk=turno_id).only("testo", "avanzamento", "stato", "conversazione_id", "provenienza", "battito").first()
    try:
        return lettura()
    except (OperationalError, InterfaceError):
        connection.close()
        return lettura()


def _passo(turno_id, stato, request=None):
    """(eventi, finito) dallo stato attuale del turno. Un turno senza segno di vita da troppo (il processo che
    rispondeva è stato riavviato) si chiude qui come interrotto: prima la pagina restava su «Sto pensando» per sempre."""
    turno = _leggi(turno_id)
    if turno is not None and turno.stato == Turno.IN_CORSO and turno.conversazione_id:
        from django.utils import timezone

        from .motore import turni
        if turno.battito and turno.battito < timezone.now() - turni.SENZA_BATTITO:
            turni.segna_interrotti(turno.conversazione)
            turno = _leggi(turno_id)
    if turno is None:
        return [_evento("fine", {"stato": "errore", "html": ""})], True
    eventi = []
    if len(turno.avanzamento) != stato.avanzamento:
        stato.avanzamento = len(turno.avanzamento)
        eventi.append(_evento("avanzamento", turno.avanzamento))
    if not turno.concluso and len(turno.testo) > stato.posizione:
        eventi.append(_evento("testo", {"delta": turno.testo[stato.posizione:]}, len(turno.testo)))
        stato.posizione = len(turno.testo)
    # il testo già formattato lo fa il server, con lo stesso renderer sicuro della risposta finale: niente Markdown nel browser
    adesso, attesa = time.monotonic(), RESO_LUNGO if len(turno.testo) > TESTO_LUNGO else RESO
    if not turno.concluso and len(turno.testo) != stato.reso and adesso - stato.ultimo_reso >= attesa:
        stato.reso, stato.ultimo_reso = len(turno.testo), adesso
        eventi.append(_evento("html", {"html": str(rendi(turno.testo, ritorno=turno.conversazione_id))}))
    if turno.concluso:
        messaggio = MessaggioChat.objects.filter(turno_id=turno_id, ruolo=MessaggioChat.ASSISTENTE).order_by("-pk").first()
        # con la richiesta: i form delle schede (proposte, salva) hanno il token CSRF
        html = render_to_string("ai/_messaggi.html", {"messaggi": [messaggio]}, request=request) if messaggio else ""
        # il testo completo serve a «Parla con Ada» per leggere l'ultimo tratto (scritto dopo l'ultima lettura)
        pv = turno.provenienza or {}
        titoli = list(dict.fromkeys(f.get("titolo", "") for f in pv.get("fonti", []) if f.get("titolo")))[:4]
        eventi.append(_evento("fine", {"stato": turno.stato, "html": html, "testo": turno.testo,
                                       "verifica": {"esito": pv.get("esito", ""), "fonti": titoli,
                                                    "non_verificati": pv.get("non_verificati", [])}}))
        return eventi, True
    return eventi, False


def _sincrono(turno_id, stato, request=None):
    inizio = ultimo = time.monotonic()
    while time.monotonic() - inizio < DURATA_MASSIMA:
        eventi, finito = _passo(turno_id, stato, request)
        yield from eventi
        if finito:
            return
        if time.monotonic() - ultimo > BATTITO:
            ultimo = time.monotonic()
            yield ": battito\n\n"
        time.sleep(INTERVALLO)


async def _asincrono(turno_id, stato, request=None):
    passo = sync_to_async(_passo, thread_sensitive=False)
    inizio = ultimo = time.monotonic()
    while time.monotonic() - inizio < DURATA_MASSIMA:
        eventi, finito = await passo(turno_id, stato, request)
        for e in eventi:
            yield e
        if finito:
            return
        if time.monotonic() - ultimo > BATTITO:
            ultimo = time.monotonic()
            yield ": battito\n\n"
        await asyncio.sleep(INTERVALLO)


@require_GET
@login_required
def flusso(request, pk):
    turno = get_object_or_404(Turno, pk=pk, conversazione__utente=request.user)
    ultimo = request.headers.get("Last-Event-ID", "")
    stato = _Stato(int(ultimo) if ultimo.isdigit() else 0)
    generatore = (_asincrono(turno.pk, stato, request) if isinstance(request, ASGIRequest)
                  else _sincrono(turno.pk, stato, request))
    risposta = StreamingHttpResponse(generatore, content_type="text/event-stream; charset=utf-8")
    risposta["Cache-Control"] = "no-cache"
    risposta["X-Accel-Buffering"] = "no"
    return risposta
