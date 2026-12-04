"""I suggerimenti sotto la casella della chat, per area di lavoro (ai.suggerimenti): la zona che si ricarica dopo ogni
modifica e la finestra «Modifica suggerimenti». Li vede e li usa chi vede l'area; li cambia chi l'ha creata."""
from django.contrib.auth.decorators import login_required, permission_required
from django.http import Http404
from django.shortcuts import render

from . import aree, suggerimenti


def _area_visibile(request, pk):
    area = aree.visibile(request.user, getattr(request, "azienda", None), pk)
    if area is None:
        raise Http404
    return area


@login_required
@permission_required("ai.view_conversazione", raise_exception=True)
def zona(request, pk):
    """La zona sotto la casella, di nuovo, dopo una modifica: nella chat nuova (`?pagina=nuova`, con i predefiniti) o
    nella pagina dell'area (`?pagina=area`)."""
    area = _area_visibile(request, pk)
    z = suggerimenti.zona(request.user, area, con_predefiniti=request.GET.get("pagina") != "area")
    return render(request, "ai/_suggerimenti_zona_dentro.html", {"z": z})


@login_required
@permission_required("ai.view_conversazione", raise_exception=True)
def elenco(request, pk):
    """La finestra con la lista dell'area."""
    area = _area_visibile(request, pk)
    return render(request, "ai/_suggerimenti_area.html", {"area": area, "voci": suggerimenti.dell_area(area)})
