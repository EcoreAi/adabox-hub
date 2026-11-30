"""La pagina «Guida»: /guida/ (le basi) e /guida/<slug>/ (la guida di un'app che la persona vede)."""
from django.contrib.auth.decorators import login_required
from django.http import Http404


@login_required
def pagina(request, slug=None):
    raise Http404("in costruzione")
