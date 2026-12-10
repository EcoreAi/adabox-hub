"""Il client del servizio di previsione (Timestral): URL e chiave cifrata nella pagina «Servizio di previsione», solo
del Global Admin; spento se l'URL è vuoto.

Come `ai.specialisti.chiama`: la rete interna è ammessa perché l'URL lo decide il Global Admin."""
import contextvars
import ipaddress
import json
import logging
import urllib.error
import urllib.request
from contextlib import contextmanager
from urllib.parse import urlsplit

from core import licenza
from core.registry import modules

log = logging.getLogger("previsioni.servizio")

# Ruling 27: dentro una richiesta web (pagine, riga del prodotto, Analisi, strumento di Ada) si aspetta meno di quanto
# gunicorn lascia vivere il worker (--timeout 60, deploy/entrypoint.sh); nei lavori in background (la notte,
# «Aggiorna») il servizio ha tempo per molte serie.
TIMEOUT_WEB = 25
TIMEOUT_LAVORO = 120
_in_lavoro = contextvars.ContextVar("previsioni_in_lavoro", default=False)
SENZA_MODULO = "Serve il modulo Previsioni."      # il messaggio di chi usa le previsioni senza che il modulo ci sia


class ErrorePrevisione(Exception):
    """Un errore da mostrare così com'è all'utente."""


class StoriaInsufficiente(ErrorePrevisione):
    """La serie è vuota o troppo corta per prevedere: nella previsione per gruppo quel gruppo si esclude (gli altri
    errori, per esempio un campo sbagliato, fermano tutto). `periodi`: quanti periodi di storia ci sono, se è corta."""

    def __init__(self, messaggio, periodi=None):
        super().__init__(messaggio)
        self.periodi = periodi


class ErroreServizio(ErrorePrevisione):
    """Il servizio non ha dato una previsione (non configurato, irraggiungibile, ha rifiutato, risposta non valida):
    non dipende dai dati, quindi le previsioni salvate di prima restano."""


def url():
    """L'indirizzo del servizio, senza la barra finale; "" se non c'è (previsioni spente)."""
    from .models import ServizioPrevisioni
    return (ServizioPrevisioni.corrente().url or "").strip().rstrip("/")


def imposta_url(valore):
    """Salva l'indirizzo del servizio (vuoto: previsioni spente). Lo chiama la pagina del Global Admin."""
    from .models import ServizioPrevisioni
    servizio = ServizioPrevisioni.corrente()
    servizio.url = (valore or "").strip()
    servizio.save(update_fields=["url"])


def chiave():
    from .models import ServizioPrevisioni
    return ServizioPrevisioni.corrente().chiave


SUFFISSI_LOCALI = (".localhost", ".local", ".internal", ".lan", ".home.arpa")


def _host_locale(host):
    """Il server è nella rete interna: un indirizzo IP che non è pubblico (privato, locale, di una VPN), oppure un nome
    senza punti (il container accanto all'istanza, per esempio adabox-forecast-1), «localhost» o un nome di rete locale
    (.local, .internal…)."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return "." not in host or host == "localhost" or host.endswith(SUFFISSI_LOCALI)
    return not ip.is_global


def chiave_in_chiaro(indirizzo, con_chiave):
    """La chiave viaggerebbe in chiaro fuori dalla rete interna: c'è una chiave e l'indirizzo è http:// verso un server
    che non è locale. La pagina del servizio lo dice (meglio https://)."""
    parti = urlsplit(indirizzo or "")
    return bool(con_chiave) and parti.scheme == "http" and not _host_locale((parti.hostname or "").lower())


def abilitato(azienda=None, user=None):
    """Le previsioni ci sono: il modulo è installato, acceso (non spento dalla pagina Moduli), in licenza e, se si dà
    l'azienda, vale per lei (non riservato ad altre: Modulo.aziende). L'unico controllo per le pagine, Analisi, la chat
    e i lavori; l'indirizzo del servizio può mancare: lo dice `chiama` (è un guasto, non una licenza)."""
    return ("previsioni" in modules.manifests_attivi() and "previsioni" not in modules.disattivati()
            and licenza.ammesso("previsioni") and modules.per_azienda("previsioni", azienda, user))


def attivo(azienda=None, user=None):
    """`abilitato` e con l'indirizzo del servizio configurato."""
    return abilitato(azienda, user) and bool(url())


@contextmanager
def in_lavoro():
    """Le chiamate fatte qui dentro sono di un lavoro in background: possono aspettare TIMEOUT_LAVORO."""
    token = _in_lavoro.set(True)
    try:
        yield
    finally:
        _in_lavoro.reset(token)


def timeout():
    """Quanto aspettare il servizio: TIMEOUT_LAVORO dentro `in_lavoro()`, altrimenti TIMEOUT_WEB."""
    return TIMEOUT_LAVORO if _in_lavoro.get() else TIMEOUT_WEB


def chiama(percorso, dati):
    base = url()
    if not base:
        raise ErroreServizio("Il servizio di previsione non è configurato.")
    intestazioni = {"Content-Type": "application/json"}
    if segreto := chiave():
        intestazioni["Authorization"] = f"Bearer {segreto}"
    richiesta = urllib.request.Request(f"{base}{percorso}", data=json.dumps(dati).encode(), headers=intestazioni)
    try:
        with urllib.request.urlopen(richiesta, timeout=timeout()) as risposta:
            return json.load(risposta)
    except urllib.error.HTTPError as e:
        # il corpo della risposta può dire cose interne del servizio: va solo nel registro, il motivo resta generico
        log.warning("il servizio di previsione ha rifiutato la richiesta (codice %s): %s", e.code,
                    e.read().decode(errors="replace")[:300])
        raise ErroreServizio(f"Il servizio di previsione ha rifiutato la richiesta (codice {e.code}): i dettagli sono "
                             "nel registro del server.") from e
    except Exception as e:
        log.warning("servizio di previsione non raggiungibile: %s", e)
        raise ErroreServizio("Il servizio di previsione non risponde: riprova tra poco.") from e
