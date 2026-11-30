"""La pagina «Guida»: /guida/ (le basi) e /guida/<slug>/ (la guida di un'app che la persona vede)."""
from itertools import groupby

from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse

from core.registry import modules

from . import fonti
from .cerca import cerca, parole
from .formato import rendi


def _chiedi_ad_ada(request, apps, q):
    """L'indirizzo della chat (con la domanda già scritta, se c'è), solo se la persona vede la Chat AI."""
    if "ai" not in {a["slug"] for a in apps}:
        return ""
    if q:
        from core.cerca import link_ada
        return link_ada(request, q)
    try:
        return reverse("ai:chat")
    except NoReverseMatch:
        return ""


@login_required
def pagina(request, slug=None):
    apps = modules.app_visibili(request.user)
    guide = fonti.visibili(request.user, apps=apps)
    guida = next((g for g in guide if g.slug == (slug or fonti.KERNEL)), None)
    if guida is None:
        raise Http404("Guida non trovata.")
    contesto = fonti.contesto(request.user, apps=apps)
    q = " ".join(request.GET.get("q", "").split())[:200]
    trovati = cerca(guide, q, contesto, quanti=10) if q else []
    gruppi = [(categoria, list(voci)) for categoria, voci in groupby(guide[1:], key=lambda g: g.categoria)]
    return render(request, "core/guida.html", {
        "guida": guida, "guide_kernel": guide[:1] if guide[0].slug == fonti.KERNEL else [],
        "gruppi": gruppi, "html": "" if q else rendi(guida.testo, contesto),
        "q": q, "troppo_corta": bool(q) and not parole(q),
        "trovati": [{"t": t, "url": f"{fonti.url_per(t.guida.slug)}#{t.ancora}"} for t in trovati],
        "chiedi": _chiedi_ad_ada(request, apps, q),
    })
