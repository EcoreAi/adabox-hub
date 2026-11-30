"""Esecuzione di una richiesta lungo la catena di un profilo: retry con backoff per gli errori temporanei e
passaggio al modello successivo, ma solo prima del primo pezzo di risposta (dopo, l'errore risale)."""
import logging
import time

from . import anthropic_api, finto, openai_compat
from .tipi import ErroreModello, Inizio

log = logging.getLogger("ai.gateway")
ADATTATORI = {"anthropic": anthropic_api.flusso, "openai": openai_compat.flusso, "gemini": openai_compat.flusso,
              "mistral": openai_compat.flusso, "openai_compat": openai_compat.flusso, "finto": finto.flusso}
TENTATIVI = 3
ATTESA_MASSIMA = 20.0
_dormi = time.sleep                                  # sostituibile nei test


def _attesa(errore, tentativo):
    if errore.attesa is not None:
        return min(errore.attesa, ATTESA_MASSIMA)
    return min(2.0 ** tentativo, ATTESA_MASSIMA)


def esegui(catena, protezione=None, fermato=None, **richiesta):
    """Generatore di pezzi (Inizio, Testo, ChiamataStrumento, Uso, Fine). `catena`: [(modello, chiave)].

    `formato={"nome": "voci", "schema": {...}}` (JSON Schema, ogni oggetto con "additionalProperties": False) chiede
    un output strutturato: il testo della risposta è JSON valido per lo schema, da leggere con json.loads. Serve per
    estrarre dati da un documento al posto di un tool_choice obbligato, che i modelli Anthropic attuali (Opus e
    Sonnet 5.5) rifiutano con un 400.

    Con `protezione` (ai.protezione) la politica sui dati personali è per anello: ai modelli non locali va la
    richiesta mascherata e la risposta torna in chiaro; se la protezione non è possibile l'anello si salta. La
    richiesta si prepara per il fornitore dell'anello: la riserva di un altro fornitore non riceve i blocchi nativi.
    Senza `protezione` se ne crea una (senza conversazione): nessun chiamante la scavalca per dimenticanza."""
    if protezione is None:
        from ..protezione import Protezione
        protezione = Protezione()
    ultimo, preparate = None, {}
    for modello, chiave in catena:
        if fermato is not None and ultimo is not None and fermato():
            raise ErroreModello("FERMATO", "risposta fermata dall'utente")       # non si prova un altro modello
        adattatore = ADATTATORI.get(modello.provider.tipo)
        if adattatore is None:
            ultimo = ErroreModello("CONFIGURAZIONE", f"tipo di provider sconosciuto: {modello.provider.tipo}")
            continue
        mascherata = protezione.serve(modello)
        politica = (mascherata, modello.provider.tipo)   # per fornitore: i blocchi nativi tornano solo a chi li ha scritti
        try:
            if politica not in preparate:
                preparate[politica] = protezione.richiesta(richiesta, mascherata, modello.provider.tipo)
        except ErroreModello as e:
            ultimo = e
            log.warning("modello %s saltato: %s", modello.id_api, e)
            continue
        da_inviare = preparate[politica]
        for tentativo in range(TENTATIVI):
            iniziato = False
            try:
                pezzi = adattatore(modello, chiave, **da_inviare)
                if mascherata:
                    pezzi = protezione.flusso(pezzi)
                for pezzo in pezzi:
                    if not iniziato:
                        iniziato = True
                        protezione.ultima_mascherata = mascherata
                        yield Inizio(modello)
                    yield pezzo
                return
            except ErroreModello as e:
                if iniziato:
                    raise                            # risposta già partita: niente retry né fallback
                ultimo = e
                log.warning("modello %s: %s (tentativo %d)", modello.id_api, e, tentativo + 1)
                if not e.riprovabile or tentativo == TENTATIVI - 1:
                    break
                if fermato is not None and fermato():
                    raise ErroreModello("FERMATO", "risposta fermata dall'utente")
                _dormi(_attesa(e, tentativo))
    raise ultimo or ErroreModello("CONFIGURAZIONE", "nessun modello nella catena")
