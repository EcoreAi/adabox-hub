"""KPI dell'assistenza per la dashboard: i ticket che aspettano la prima risposta."""
from django.urls import reverse
from django.utils import timezone

from .riepilogo import senza_risposta


def kpi(request):
    attesa = senza_risposta(request)
    lista = reverse("helpdesk:ticket_lista")
    return {"kpi": [{"valore": attesa.filter(assistenza__scadenza_risposta__lt=timezone.now()).count(),
                     "etichetta": "prima risposta scaduta", "url": lista},
                    {"valore": attesa.count(), "etichetta": "in attesa della prima risposta", "url": lista}]}
