from functools import partial

from theme.context_processors import theme as _theme   # core importa theme, mai il contrario

from . import altre_aziende, attivita, azienda, barra, funzioni, licenza
from .registry import hooks, modules


def piattaforma(request):
    """theme.nav dalle app installate, app corrente con il suo menu, aziende dell'utente."""
    from django.conf import settings
    base = _theme(request)["theme"]
    sandbox = getattr(settings, "SANDBOX", False)
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"theme": base, "sandbox": sandbox}
    apps = modules.app_visibili(request.user)
    match = getattr(request, "resolver_match", None)
    in_dashboard = bool(match) and (match.view_name == "core:dashboard" or match.namespace.split(":")[0] in hooks.parti_dashboard())
    corrente = None if in_dashboard else modules.app_corrente(request, apps)     # le schede sono la navigazione
    voci_app, dashboard = barra.voci(apps)
    in_testa, resto = barra.in_testa(voci_app)             # es. l'assistente AI: di norma per primo
    nav = [*in_testa, dashboard, *resto]
    da_fare = attivita.da_fare_oggi(request.user)
    coda = [{"label": f"Attività · {da_fare}", "url_name": "core:attivita"}] if da_fare else []
    nav += coda
    scelta = barra.per_utente(request.user)
    principali, altre = barra.componi(voci_app, dashboard, scelta, corrente)
    principali = [*principali, *coda]                                    # le attività da fare restano in fondo
    return {
        "theme": {**base, "nav": nav, "nav_principale": principali, "nav_altre": altre, "nav_altre_gruppi": barra.gruppi(altre),
                  "nav_dashboard_attiva": in_dashboard,
                  # le app delle altre aziende: calcolate solo se la pagina le mostra (non per i frammenti HTMX)
                  "nav_altre_aziende": partial(altre_aziende.voci, request, apps)},
        "apps": apps, "app_corrente": corrente, "menu_app": corrente["menu"] if corrente else [],
        "aziende": azienda.consentite(request.user), "azienda": getattr(request, "azienda", None),
        "voci_testata": hooks.voci_testata(request), "voci_profilo": modules.voci_profilo(request.user),
        "avviso_licenza": licenza.avviso() if request.user.has_perm("core.view_modulo") else "",
        "sandbox": sandbox, "funzioni": funzioni.PerPagina(), "torna_alla_chat": _torna_alla_chat(request),
        "guida_url": partial(_guida_url, request, corrente),     # il «?» della barra: calcolato solo se la pagina lo mostra
    }


def _guida_url(request, corrente):
    """La guida dell'app della pagina, se ne ha una; altrimenti la guida delle basi. Niente per gli utenti esterni."""
    from .guida import fonti
    from .middleware import esterno
    if esterno(request.user):
        return ""
    return fonti.url_per(corrente["slug"] if corrente and corrente["slug"] in fonti.tutte() else None)


def _torna_alla_chat(request):
    """«← Torna alla chat» sulle pagine aperte da una proposta di Ada (?da_chat=<id>): solo per le proprie chat e se
    l'assistente è installato (il kernel non dipende dal modulo AI)."""
    pk = request.GET.get("da_chat", "")
    if not pk.isdigit():
        return ""
    from django.apps import apps
    from django.urls import NoReverseMatch, reverse
    try:
        Conversazione = apps.get_model("ai", "Conversazione")
        if not Conversazione.objects.filter(pk=int(pk), utente=request.user).exists():
            return ""
        return reverse("ai:conversazione", args=[int(pk)])
    except (LookupError, NoReverseMatch):
        return ""
