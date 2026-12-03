"""Le voci del riepilogo giornaliero dell'assistenza: i ticket che aspettano la prima risposta, solo quelli che
l'utente vede."""
from django.urls import reverse
from django.utils import timezone

from core.dashboard import queryset
from core.riepilogo import ATTENZIONE, voce
from helpdesk.models import Ticket


def senza_risposta(request):
    """I ticket aperti che l'utente vede e che nessun collega ha ancora risposto, con una scadenza di prima risposta."""
    return (queryset(request, Ticket).filter(fase__chiusa=False, assistenza__risposta_il__isnull=True,
                                             assistenza__scadenza_risposta__isnull=False)
            .order_by("assistenza__scadenza_risposta"))


def voci(request, dal, oggi):
    scaduti = senza_risposta(request).filter(assistenza__scadenza_risposta__lt=timezone.now())
    return [voce(ATTENZIONE, scaduti.count(), "ticket con la prima risposta scaduta",
                 "ticket con la prima risposta scaduta", reverse("helpdesk:ticket_lista"), urgente=True,
                 dettagli=scaduti)]
