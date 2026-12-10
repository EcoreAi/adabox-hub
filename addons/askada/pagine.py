"""La finestra «Chiedi ad Ada»: la domanda parte con allegato ciò che la pagina mostra, e la risposta arriva in diretta dal modulo AI."""
import json
from urllib.parse import urlsplit

from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.utils.html import format_html

from ai import aree, motore
from ai.models import Conversazione
from ai.pagine import app_selezionabili
from ai.strumenti import web as ricerca_web
from core.decoratori import post_con_accesso
from core import parametri

from .models import Domanda

PERMESSO = "askada.add_domanda"
MAX_JSON = 8000                     # caratteri dei dati strutturati (KPI, grafici) che vanno ad Ada
TAGLIATO = "Per la lunghezza mancano alcuni elementi in fondo alle liste: i numeri qui non sono tutti quelli della pagina."


def caratteri_max():
    """Quanti caratteri del testo visibile della pagina vanno ad Ada (impostazione «caratteri_max»)."""
    return int(parametri.leggi("askada.caratteri_max") or 6000)


def _con_web(request):
    """Vero se l'azienda ha acceso «Chiedi ad Ada può cercare sul web»."""
    try:
        return bool(parametri.leggi("askada.ricerca_web", getattr(request, "azienda", None)))
    except KeyError:
        return False


def _lunghezza(dati):
    return len(json.dumps(dati, ensure_ascii=False))


def _liste(dati):
    """Le liste dentro i dati, a ogni livello."""
    if isinstance(dati, list):
        yield dati
    for v in (dati.values() if isinstance(dati, dict) else dati if isinstance(dati, list) else ()):
        yield from _liste(v)


def _da_accorciare(dati):
    """La lista da cui togliere: la più lunga tra quelle di elementi interi (KPI, grafici, righe di un grafico), così
    una riga come ["Gennaio", 12] non resta a metà; se non ce ne sono, la più lunga. None se sono tutte vuote."""
    liste = [x for x in _liste(dati) if x]
    di_elementi = [x for x in liste if any(isinstance(v, (dict, list)) for v in x)]
    return max(di_elementi or liste, key=len, default=None)


def contesto_ridotto(testo, massimo=MAX_JSON):
    """I dati strutturati della pagina in al più `massimo` caratteri, ancora JSON valido: se sono troppi si tolgono
    elementi interi dalla fine della lista più lunga, finché ci stanno, e una nota lo dice ad Ada. "" se non sono
    JSON, o se nemmeno così ci stanno."""
    try:
        dati = json.loads(testo) if testo else None
    except ValueError:
        return ""
    if dati is None:
        return ""
    if _lunghezza(dati) > massimo and isinstance(dati, dict):
        dati["tagliato"] = TAGLIATO
    while (lunghezza := _lunghezza(dati)) > massimo:
        lista = _da_accorciare(dati)
        if lista is None:
            return ""
        # in proporzione a quanto si sfora, almeno uno: pochi giri anche con liste lunghe
        via = max(1, len(lista) - len(lista) * massimo // lunghezza)
        del lista[len(lista) - via:]
    return json.dumps(dati, ensure_ascii=False)


def _app(url, user):
    """L'app della pagina, se è una di quelle a cui l'assistente può limitarsi."""
    slug = url.lstrip("/").split("/", 1)[0]
    return slug if slug in {a["slug"] for a in app_selezionabili(user)} else ""


def suggerimenti(request):
    voci = ["Spiegami questa pagina"]
    if request.GET.get("grafici"):
        voci.append("Spiegami i grafici")
    if request.GET.get("kpi"):
        voci.append("Spiegami i KPI")
    if request.GET.get("grafico"):
        voci.append("Spiegami questo grafico")
    if request.GET.get("analisi"):
        voci += ["Cosa è cambiato rispetto al periodo prima?", "Quale grafico merita attenzione?"]
    voci.append("Che cosa dovrei fare qui?")
    return voci


def _riservata(request, url):
    """Il motivo per cui la pagina rende riservata la chat (un'app riservata, una pagina con dati di tutte le app, una
    cartella riservata: ai.riservatezza), "" se non lo è. Conta anche ciò che la pagina mostra a chi chiede: la sua
    Dashboard, le sue attività e la sua posta di tutte le sue aziende."""
    from ai import riservatezza
    return riservatezza.motivo_pagina(url, getattr(request, "azienda", None), utente=request.user)


def _pagina_salvata(url, riservata):
    """L'indirizzo che resta nella domanda: da una pagina riservata senza la parte dopo «?» (una ricerca, dei filtri)."""
    return urlsplit(url).path if riservata else url


def _nota(url):
    return (f"L'utente ha premuto «Chiedi ad Ada» sulla pagina {url} e chiede di quella pagina: rispondi in base a ciò che "
            "la pagina mostra (nel materiale), chiaro e breve; se la domanda riguarda altro, dillo.")


def _materiale(titolo, contesto, pagina):
    """Ciò che la pagina mostra lo scrivono altri (un ticket, una nota di un cliente), titolo compreso: va nel
    materiale, non nel contesto del server."""
    righe = [f"Titolo della pagina: {titolo}"] if titolo else []
    if contesto:
        righe.append("Dati strutturati della pagina (JSON):\n" + contesto)
    if pagina:
        righe.append("Testo visibile della pagina:\n" + pagina)
    return "\n".join(righe)


@login_required
@permission_required(PERMESSO, raise_exception=True)
def apri(request):
    url, titolo = request.GET.get("url", "")[:300], request.GET.get("titolo", "")[:200]
    riservata = bool(_riservata(request, url))
    recenti = (Domanda.objects.filter(utente=request.user, url=_pagina_salvata(url, riservata), conversazione__isnull=False)
               .select_related("conversazione")[:3])
    return render(request, "askada/_modale.html", {"url": url, "titolo": titolo or "questa pagina", "suggerimenti": suggerimenti(request),
                                                   "recenti": recenti, "riservata": riservata,
                                                   "testo_riservata": Domanda.TESTO_RISERVATA, "caratteri": caratteri_max(),
                                                   "web": _con_web(request) and ricerca_web.abilitata(getattr(request, "azienda", None))})


@post_con_accesso
@permission_required(PERMESSO, raise_exception=True)
def chiedi(request):
    if not request.user.has_perm("ai.add_conversazione"):
        raise PermissionDenied
    testo = request.POST.get("testo", "").strip()[:4000]
    if not testo:
        return HttpResponseBadRequest("Scrivi una domanda.")
    url, titolo = request.POST.get("url", "")[:300], request.POST.get("titolo", "")[:200]
    contesto = contesto_ridotto(request.POST.get("contesto", ""))
    pagina = request.POST.get("pagina", "")[:caratteri_max()]
    pk = request.POST.get("conversazione", "")
    conversazione = (Conversazione.objects.filter(pk=pk, utente=request.user).select_related("progetto__azienda").first()
                     if pk.isdigit() else None)
    # una chat di un'altra azienda (quella della sua area), es. da una scheda rimasta aperta dopo un cambio: come in chat,
    # Ada non ci risponde con i dati dell'azienda corrente. L'avviso arriva nel filo della finestra, non come errore
    if conversazione is not None and (motivo := aree.rifiuto(request.user, getattr(request, "azienda", None), conversazione)):
        return HttpResponse(format_html('<p class="ui-alert ui-alert-warning" role="alert">{}</p>', motivo))
    if conversazione is None:
        nome = f"{titolo or 'Chiedi ad Ada'} · {' '.join(testo.split())}"
        # nell'area corrente, come la voce: istruzioni e record dell'area, e il controllo sull'azienda della chat
        conversazione = Conversazione.objects.create(utente=request.user, ambito=_app(url, request.user), titolo_generato=True,
                                                     titolo=nome[:117] + ("…" if len(nome) > 117 else ""),
                                                     progetto=aree.corrente(request.user, getattr(request, "azienda", None)))
    from ai import riservatezza
    if (riservata := _riservata(request, url)):                              # la pagina va nel messaggio
        riservatezza.segna(conversazione, riservata)
    primo = conversazione.messaggi.order_by("-pk").values_list("pk", flat=True).first() or 0
    web = _con_web(request)                          # il web solo dove l'azienda l'ha acceso per «Chiedi ad Ada»
    turno = motore.avvia(conversazione, testo, request.user, getattr(request, "azienda", None),
                         nota=_nota(url), materiale=_materiale(titolo, contesto, pagina), web=web)
    conversazione.save(update_fields=["aggiornata"])
    # la domanda resta per i responsabili (e per Ada, che può usare un modello cloud): da una pagina riservata solo
    # pagina e data, il resto è nella chat dell'utente
    Domanda.objects.create(utente=request.user, azienda=getattr(request, "azienda", None),
                           url=_pagina_salvata(url, riservata), titolo="" if riservata else titolo,
                           testo=Domanda.TESTO_RISERVATA if riservata else testo, conversazione=conversazione)
    turno.refresh_from_db()
    return render(request, "askada/_risposta.html", {"messaggi": conversazione.messaggi.filter(pk__gt=primo),
                                                      "turno": None if turno.concluso else turno, "conversazione": conversazione})
