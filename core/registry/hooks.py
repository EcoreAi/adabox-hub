"""Punti di aggancio tra moduli: sezioni aggiunte al dettaglio di un modello altrui, voci della testata, sezioni in
testa alla dashboard, voci nella pagina «In tasca» e azioni che un modulo aggiunge a un punto preciso di un template
altrui."""
import logging
from collections import defaultdict

log = logging.getLogger(__name__)

_sezioni = defaultdict(list)   # "app.model" -> [dict(template, order, permission)]
_testata = []                  # [dict(template, order, permission)] voci della barra in alto
_dashboard = []                # [dict(template, order, permission)] sezioni in testa alla dashboard
_azioni = defaultdict(list)    # "chiave" -> [dict(template, order, permission)] azioni in un punto di un template
_widget = []                   # [dict(funzione, modulo, permission)] altri widget per la libreria della dashboard
_portale = []                  # prefissi degli indirizzi che i clienti del portale possono aprire
_pagine_app = []               # pagine che un modulo aggiunge dentro le altre app (es. «Aree di lavoro» dell'assistente)
_parti_dashboard = set()       # app le cui pagine sono schede della dashboard (es. Analisi)
_fonti_ricerca = []            # [dict(funzione, modulo, permission)] altre cose da trovare con «Cerca ovunque»
_tasca = []                    # [dict(etichetta, url_name, icona, permission, ...)] voci dei moduli nella pagina «In tasca»
_senza_rete = []               # [dict(url_name, statici, modulo)] pagine dei moduli che il service worker tiene in cache
_condizioni_guida = {}         # nome -> percorso puntato di f(utente, azienda) -> bool: le sezioni {se: nome} delle guide
_primo_accesso = []            # [(percorso puntato di f(request) -> url | None, modulo)]: dove va il primo login


def _chiave(model):
    return model.lower() if isinstance(model, str) else model._meta.label_lower


def sezione_dettaglio(model, template, order=100, permission=None):
    """Da chiamare nel ready() dell'app: il dettaglio di `model` ("app.Model", classe o "*" per tutti) includerà
    `template` con `obj` nel contesto, nell'ordine di `order`, solo per chi ha `permission`."""
    _sezioni[_chiave(model)].append({"template": template, "order": order, "permission": permission})


def sezioni_per(model, request):
    user = request.user
    visibili = [s for s in _sezioni.get(_chiave(model), []) + _sezioni.get("*", [])
                if s["permission"] is None or user.is_superuser or user.has_perm(s["permission"])]
    return sorted(visibili, key=lambda s: s["order"])


def voce_testata(template, order=100, permission=None):
    """Da chiamare nel ready() dell'app: `template` è incluso nella barra in alto, prima del profilo
    (es. l'icona dei messaggi con il contatore), solo per chi ha `permission`."""
    voce = {"template": template, "order": order, "permission": permission}
    if voce not in _testata:
        _testata.append(voce)


def voci_testata(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return []
    from .modules import disattivati
    spenti = disattivati()                         # i template delle app seguono «<modulo>/...»
    visibili = [v for v in _testata if (v["permission"] is None or user.is_superuser or user.has_perm(v["permission"]))
                and v["template"].split("/", 1)[0] not in spenti]
    return sorted(visibili, key=lambda v: v["order"])


def _visibili(voci, request):
    """Le voci permesse all'utente, senza quelle dei moduli spenti (i template delle app seguono «<modulo>/...»)."""
    user = getattr(request, "user", None)
    from .modules import disattivati
    if user is None or not user.is_authenticated:          # chi non è entrato vede solo le voci pubbliche
        spenti = disattivati()
        return sorted([v for v in voci if v.get("pubblica") and v["permission"] is None
                       and v["template"].split("/", 1)[0] not in spenti], key=lambda v: v["order"])
    spenti = disattivati()
    return sorted([v for v in voci if (v["permission"] is None or user.is_superuser or user.has_perm(v["permission"]))
                   and v["template"].split("/", 1)[0] not in spenti], key=lambda v: v["order"])


def voce_tasca(etichetta, url_name, icona="zap", permission=None, sotto="", conta=None, order=100, scorciatoia=False, modulo=None,
               condizione=None):
    """Da chiamare nel ready() dell'app: una voce nella pagina «In tasca» (quella del telefono), per esempio
    «Scansiona documento» a un tocco dall'avvio. La vede chi ha `permission`, se l'app è accesa, è attiva per l'azienda
    corrente ed è tra quelle dei suoi dipartimenti.

    - `url_name`: il nome URL della pagina; l'app è la sua prima parte («iem:scansiona» → iem), o `modulo`;
    - `icona`: il nome di un'icona del tema (#icon-<nome>); `sotto`: la riga piccola sotto l'etichetta;
    - `conta`: una funzione che riceve la richiesta e dà il numero da mostrare nel bollino (None o 0 = niente);
    - `scorciatoia`: la voce va anche tra le scorciatoie dell'icona dell'app installata (poche: il telefono ne mostra
      tre o quattro). Si apre da `/tasca/?apri=<url_name>`, che controlla gli stessi permessi;
    - `condizione`: una funzione che riceve la richiesta e dice se la persona può davvero usare la pagina (kernel 1.26),
      oltre al permesso. Per le pagine di una ModelView (lista, nuovo…) il kernel guarda già i permessi della vista."""
    voce = {"etichetta": etichetta, "url_name": url_name, "icona": icona, "permission": permission, "sotto": sotto, "conta": conta,
            "order": order, "scorciatoia": scorciatoia, "modulo": modulo or url_name.split(":", 1)[0], "condizione": condizione}
    if not any(v["url_name"] == url_name for v in _tasca):
        _tasca.append(voce)


def in_tasca_per(request, url_name, permission=None, condizione=None, modulo=None, spenti=None):
    """L'indirizzo della pagina `url_name` se questa persona la può davvero usare, altrimenti None: l'app è accesa,
    vale per la sua azienda ed è tra quelle dei suoi dipartimenti, ha il permesso, la `condizione(request)` è vera e,
    per una pagina di una ModelView, la vista gliela apre (core.viste.registry.puo_aprire). Lo usano le voci di
    «In tasca», dei moduli e del kernel."""
    from django.urls import NoReverseMatch, reverse

    from core import dipartimenti
    from core.viste.registry import puo_aprire

    from .modules import disattivati, per_azienda
    user = request.user
    modulo = modulo or url_name.split(":", 1)[0]
    if modulo != "core":
        spenti = disattivati() if spenti is None else spenti
        if modulo in spenti or not per_azienda(modulo, getattr(request, "azienda", None), user):
            return None
        if not user.is_superuser and not dipartimenti.ammessa(user, modulo):
            return None
    if permission and not user.has_perm(permission):
        return None
    try:
        url = reverse(url_name)
    except NoReverseMatch:
        return None
    if puo_aprire(request, url_name) is False:
        return None
    try:
        if condizione is not None and not condizione(request):
            return None
    except Exception:                                      # noqa: BLE001 - una condizione rotta nasconde la voce
        log.warning("condizione della voce di «In tasca» %r non riuscita", url_name, exc_info=True)
        return None
    return url


def voci_tasca(request):
    """Le voci dei moduli per «In tasca» che questa persona può usare, già risolte: [{etichetta, url, url_name, icona,
    sotto, conta}]."""
    from .modules import disattivati
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return []
    spenti, voci = disattivati(), []
    for v in sorted(_tasca, key=lambda v: v["order"]):
        url = in_tasca_per(request, v["url_name"], v["permission"], v.get("condizione"), v["modulo"], spenti)
        if url is None:
            continue
        conta = None
        if v["conta"] is not None:
            try:
                conta = v["conta"](request) or None
            except Exception:                              # noqa: BLE001 - il bollino non deve far cadere la pagina
                conta = None
        voci.append({"etichetta": v["etichetta"], "url": url, "url_name": v["url_name"], "icona": v["icona"], "sotto": v["sotto"],
                     "conta": conta})
    return voci


def scorciatoie_tasca():
    """Per il manifest dell'app installata (uguale per tutti: non c'è una persona): le voci che lo hanno chiesto, dei
    moduli accesi. Chi le tocca passa da /tasca/?apri=, che controlla permessi, azienda e dipartimenti."""
    from .modules import disattivati
    spenti = disattivati()
    return [{"name": v["etichetta"], "url": f"/tasca/?apri={v['url_name']}"} for v in sorted(_tasca, key=lambda v: v["order"])
            if v["scorciatoia"] and v["modulo"] not in spenti]


def pagina_senza_rete(url_name, statici=(), modulo=None):
    """Da chiamare nel ready() dell'app: la pagina `url_name` (un nome URL senza argomenti) resta apribile senza rete.
    Il service worker dell'app installata ne tiene l'ultima copia sul dispositivo di chi l'ha aperta almeno una volta
    con la rete, e la mostra quando la rete manca (al posto di «Sei offline») o tarda più di quattro secondi.
    `statici`: i suoi file, scritti come in `{% statico %}` ("iem/scansiona.js"): entrano in cache all'installazione
    dell'app. Anche l'avvio dell'app e le scorciatoie, se con la rete hanno portato a questa pagina, senza rete portano
    alla sua copia; e «Sei offline» elenca le pagine di cui c'è una copia.

    Da sapere, per chi scrive la pagina:
    - la copia può comparire anche con la rete (lenta): la pagina non dia per scontato né di essere senza rete né di
      essere aggiornata, e provi lei a raggiungere il server;
    - la copia è quella dell'ultima apertura, con il token CSRF di allora: tornata la rete, prima di inviare qualcosa
      si rilegge il token (un `fetch` della pagina stessa e `<meta name="csrf-token">`), o si ricarica la pagina;
    - i dati che la pagina raccoglie senza rete li tiene lei (IndexedDB) e li invia quando la rete torna;
    - le copie si cancellano dal dispositivo quando si passa dal login o dal logout."""
    voce = {"url_name": url_name, "statici": tuple(statici), "modulo": modulo or url_name.split(":", 1)[0]}
    if not any(v["url_name"] == url_name for v in _senza_rete):
        _senza_rete.append(voce)


def pagine_senza_rete():
    """Per il service worker (uguale per tutti: non c'è una persona): {"pagine": [percorsi], "statici": [indirizzi]}
    delle pagine dichiarate dai moduli accesi."""
    from django.urls import NoReverseMatch, reverse

    from theme.templatetags.tema import statico

    from .modules import disattivati
    spenti, pagine, statici = disattivati(), [], []
    for v in _senza_rete:
        if v["modulo"] in spenti:
            continue
        try:
            pagine.append(reverse(v["url_name"]))
        except NoReverseMatch:
            continue
        statici += [statico(percorso) for percorso in v["statici"]]
    return {"pagine": pagine, "statici": list(dict.fromkeys(statici))}


def sezione_dashboard(template, order=100, permission=None):
    """Da chiamare nel ready() dell'app: `template` è incluso in testa alla dashboard, sotto il titolo (es. le schede
    delle pagine di Analisi), solo per chi ha `permission`."""
    voce = {"template": template, "order": order, "permission": permission}
    if voce not in _dashboard:
        _dashboard.append(voce)


def sezioni_dashboard(request):
    return _visibili(_dashboard, request)


def parte_della_dashboard(app):
    """Da chiamare nel ready() dell'app: le sue pagine sono schede della dashboard. Non ha una voce sua nella barra in alto,
    e nelle sue pagine l'header resta quello della Dashboard (voce evidenziata, niente sottomenu dell'app)."""
    _parti_dashboard.add(app)


def parti_dashboard():
    return frozenset(_parti_dashboard)


def widget_dashboard(funzione, modulo, permission=None):
    """Da chiamare nel ready() dell'app: `funzione` (percorso puntato, riceve la richiesta) dà altri widget da mettere
    in dashboard: [{id, tipo, titolo, app, su_richiesta, template, carica}]. `carica()` dà il widget completo quando serve."""
    voce = {"funzione": funzione, "modulo": modulo, "permission": permission}
    if voce not in _widget:
        _widget.append(voce)


def widget_extra(request):
    from .modules import disattivati
    user = request.user
    spenti = disattivati()
    return [v["funzione"] for v in _widget if v["modulo"] not in spenti and (v["permission"] is None or user.is_superuser or user.has_perm(v["permission"]))]


def fonte_ricerca(funzione, modulo, permission=None):
    """Da chiamare nel ready() dell'app: `funzione` (percorso puntato, riceve la richiesta) dà altre cose che «Cerca
    ovunque» trova per titolo, con la visibilità di chi cerca: {"gruppo": "Grafici e pagine di Analisi", "grafici": True,
    "voci": [{"titolo", "url", "sotto"}]}. `grafici`: se nessuna voce corrisponde, la ricerca propone di chiedere ad Ada."""
    voce = {"funzione": funzione, "modulo": modulo, "permission": permission}
    if voce not in _fonti_ricerca:
        _fonti_ricerca.append(voce)


def fonti_ricerca(request):
    from .modules import disattivati
    user = request.user
    spenti = disattivati()
    return [v["funzione"] for v in _fonti_ricerca if v["modulo"] not in spenti
            and (v["permission"] is None or user.is_superuser or user.has_perm(v["permission"]))]


def azione(chiave, template, order=100, permission=None, pubblica=False):
    """Da chiamare nel ready() dell'app: dove un template altrui scrive {% agganci "chiave" %} compare `template`,
    con il contesto di quel punto (es. «Salva in Analisi» sotto un grafico dell'assistente: chiave «ai.artifact»).
    `pubblica`: compare anche a chi non ha fatto l'accesso (es. i bottoni nella pagina di login)."""
    voce = {"template": template, "order": order, "permission": permission}
    if pubblica:
        voce["pubblica"] = True
    if voce not in _azioni[chiave]:
        _azioni[chiave].append(voce)


def azioni_per(chiave, request):
    return _visibili(_azioni.get(chiave, []), request)


def condizione_guida(nome, funzione):
    """Da chiamare nel ready() dell'app: le sezioni delle guide con il titolo che finisce con {se: nome} compaiono solo
    se `funzione` (percorso puntato, riceve utente e azienda) dice True. Per ciò che dipende dalle impostazioni
    dell'azienda (es. «ai.ricerca_web»: la ricerca sul web accesa). Il nome comincia con lo slug del modulo."""
    _condizioni_guida[nome] = funzione


def condizioni_guida():
    """{nome: percorso puntato} delle condizioni dei moduli non spenti. Non si svuota con svuota(): le registra il
    ready() dei moduli una volta sola, e le guide dei moduli installati le usano in ogni test."""
    from .modules import disattivati
    spenti = disattivati()
    return {nome: f for nome, f in _condizioni_guida.items() if nome.split(".", 1)[0] not in spenti}


def pagina_primo_accesso(funzione, modulo):
    """Da chiamare nel ready() dell'app: al primo login in assoluto di una persona (senza `next`) la prima pagina è
    quella che `funzione` (percorso puntato, riceve la richiesta) restituisce; None per lasciare la solita."""
    voce = (funzione, modulo)
    if voce not in _primo_accesso:
        _primo_accesso.append(voce)


def pagine_primo_accesso():
    from .modules import disattivati
    spenti = disattivati()
    return [funzione for funzione, modulo in _primo_accesso if modulo not in spenti]


def svuota():
    """Solo per i test."""
    _sezioni.clear()
    _testata.clear()
    _dashboard.clear()
    _azioni.clear()
    _widget.clear()
    _fonti_ricerca.clear()


def percorso_portale(prefisso):
    """Da chiamare nel ready() dell'app: gli utenti esterni (clienti del portale) possono aprire gli indirizzi che
    iniziano con `prefisso`, es. "/fatturazione/portale/". Il resto dell'applicazione resta chiuso per loro."""
    if prefisso not in _portale:
        _portale.append(prefisso)


def percorsi_portale():
    """I prefissi del portale dei moduli accesi (i loro indirizzi iniziano con «/<modulo>/»)."""
    from .modules import disattivati
    spenti = disattivati()
    return tuple(p for p in _portale if p.strip("/").split("/", 1)[0] not in spenti)


def pagina_app(percorso, vista, nome, etichetta, mostra=None, escluse=()):
    """Da chiamare nel ready() dell'app: la pagina `vista` si monta dentro ogni app applicazione, al suo indirizzo
    «/<app>/<percorso>» e nel suo namespace (quindi con il menu di quell'app), e compare nel menu dell'app quando
    `mostra(request, slug)` è vero. La vista riceve l'app da request.resolver_match.namespace."""
    voce = {"percorso": percorso, "vista": vista, "nome": nome, "etichetta": etichetta, "mostra": mostra, "escluse": set(escluse)}
    if not any(v["nome"] == nome for v in _pagine_app):
        _pagine_app.append(voce)


def pagine_app():
    return list(_pagine_app)
