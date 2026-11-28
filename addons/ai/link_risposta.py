"""I link interni scritti dal modello, controllati a fine risposta.

Nella revisione del 27/11/2026, su 543 link interni delle risposte reali 13 non venivano dagli strumenti: due portavano a
«pagina non trovata» (`/vendite/preventivi/…`, `/fatturazione/1`), uno a un elenco non filtrato mentre la frase diceva
il contrario (`/spese/note/?stato=inviata`: i filtri delle liste si chiamano `f_…`).

Un link che compare nei risultati degli strumenti della chat resta com'è: l'ha costruito il codice. Gli altri si
controllano con i permessi di chi chiede: la pagina deve esistere, il record deve esistere ed essere visibile, i
parametri di una lista devono essere filtri che la lista ha, con un valore ammesso se il campo ha delle scelte. Un link
che non regge resta testo, senza avviso: la frase si legge lo stesso. Nel dubbio (una pagina fuori dalle viste
generiche, un errore del controllo) il link resta: si toglie solo ciò che di sicuro non porta dove dice."""
import logging
import re
from urllib.parse import parse_qsl, unquote, urlsplit

from django.http import Http404
from django.urls import Resolver404, resolve

from .models import Evento

log = logging.getLogger("ai.link")

# come markdown.LINK per i link interni, con lo spazio dopo la parentesi che alcuni modelli scrivono: «[testo]( /url)»
LINK_INTERNO = re.compile(r"\[([^\]\[\n]+)\]\( ?(/(?![/\\])[^\s)\x00]*)\)")
PARAMETRI_LISTA = {"q", "o", "p", "g"}                 # ricerca, ordine, pagina, raggruppamento (core/viste/lista.py)
MASSIMI = 30                                            # link controllati in una risposta: oltre restano come sono


def _restituiti(turno):
    """Il testo dei risultati riusciti degli strumenti della chat."""
    eventi = Evento.objects.filter(conversazione_id=turno.conversazione_id, tipo=Evento.STRUMENTO).order_by("-pk")[:300]
    return "\n".join(str(r.get("contenuto", "")) for ev in eventi for r in ev.dati.get("risultati", []) if not r.get("errore"))


def _comparso(url, testo):
    """L'indirizzo intero, non l'inizio né la coda di un altro («?f_tipo=a» non è comparso perché c'è
    «?f_tipo=azienda», «/ordini/5/» non è comparso perché c'è «/acquisti/ordini/5/»)."""
    return re.search(r"(?<![\w/.\-])" + re.escape(url) + r"(?=[\"'\s)\]<>,\\]|$)", testo) is not None


def _filtro_ammesso(vista, chiave, valore):
    from core.viste import filtri
    if chiave in PARAMETRI_LISTA or chiave.startswith("f_prop_"):
        return True
    if not chiave.startswith("f_"):
        return False
    nome = chiave[2:]
    if any(nome.endswith(coda) and nome[:-len(coda)] in vista.list_filter for coda in ("_da", "_a")):
        return True                                     # intervallo di date
    if nome not in vista.list_filter:
        return False
    campo = filtri._campo(vista, nome)
    if campo is not None and getattr(campo, "choices", None):
        return valore in {str(k) for k, _ in campo.flatchoices}
    return True


def _risolvi(percorso):
    """Come il server: senza la barra finale Django reindirizza alla pagina con la barra (APPEND_SLASH)."""
    percorso = unquote(percorso)
    for prova in (percorso, percorso + "/") if not percorso.endswith("/") else (percorso,):
        try:
            return resolve(prova)
        except Resolver404:
            continue
    return None


def _regge(url, request):
    """False solo se il link di sicuro non porta dove dice."""
    parti = urlsplit(url)
    trovato = _risolvi(parti.path)
    if trovato is None:
        return False
    vista = (getattr(trovato.func, "view_initkwargs", None) or {}).get("vista")
    if vista is None:                                   # una pagina fuori dalle viste generiche: esiste, basta
        return True
    vista = vista.personalizzata(request)               # come la lista: con i filtri aggiunti da Studio
    if "pk" in trovato.kwargs:
        try:
            vista.get_object(request, trovato.kwargs["pk"])
        except Http404:
            return False
        return True
    if (trovato.url_name or "").endswith("_lista"):
        return all(_filtro_ammesso(vista, k, v) for k, v in parse_qsl(parti.query, keep_blank_values=True))
    return True


def controlla(turno, testo):
    """Il testo con i link interni che non reggono ridotti alla loro etichetta."""
    if "](" not in (testo or "") or turno.conversazione_id is None:
        return testo
    noti, richiesta, controllati = None, None, 0

    def sostituisci(m):
        nonlocal noti, richiesta, controllati
        etichetta, url = m.group(1), m.group(2)
        if noti is None:
            noti = _restituiti(turno)
        if _comparso(url, noti) or controllati >= MASSIMI:
            return m.group(0)
        controllati += 1
        if richiesta is None:
            from core.viste.interroga import richiesta_di
            richiesta = richiesta_di(turno.utente, turno.azienda)
        try:
            regge = _regge(url, richiesta)
        except Exception:                               # il controllo è un di più: nel dubbio il link resta
            log.exception("controllo del link %s (turno %s)", url, turno.pk)
            regge = True
        if not regge:
            log.info("turno %s: link senza destinazione ridotto a testo: %s", turno.pk, url)
        return m.group(0) if regge else etichetta

    return LINK_INTERNO.sub(sostituisci, testo)
