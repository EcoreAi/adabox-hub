"""Il progetto di un ticket: si sceglie e si corregge dalla scheda del ticket, tra i progetti del suo cliente; se cambia
il «Cliente» del ticket, un progetto che non è del nuovo cliente si toglie."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect

from core import chatter
from core.dashboard import queryset
from core.decoratori import post_con_accesso
from core.models import Messaggio
from core.viste import registry
from helpdesk.models import Ticket
from progetti.models import Progetto

from .instradamento import instrada
from .models import DatiTicket


def clienti_di(contatto):
    """Il cliente e, per una persona, l'azienda di cui fa parte: i progetti di entrambi sono «del cliente»."""
    if contatto is None:
        return []
    return [contatto.pk] + ([contatto.societa_id] if contatto.societa_id else [])


def del_cliente(progetto, contatto):
    return progetto is not None and progetto.cliente_id is not None and progetto.cliente_id in clienti_di(contatto)


def progetti_sceglibili(request, ticket):
    """I progetti del cliente del ticket che chi guarda vede, nell'azienda del ticket."""
    clienti = clienti_di(ticket.contatto)
    if not clienti:
        return Progetto.objects.none()
    return queryset(request, Progetto).filter(cliente__in=clienti, azienda_id=ticket.azienda_id).order_by("nome")


def puo_scegliere(request, ticket):
    """Serve poter modificare il ticket nell'Helpdesk e i dati di assistenza (livello «Lavoro» dell'Assistenza)."""
    vista = registry.per_modello(Ticket)
    return (request.user.has_perm("assistenza.change_datiticket") and vista is not None
            and vista.has_change_permission(request, ticket))


def _traccia(ticket, utente, prima, dopo):
    if prima != dopo:
        chatter.scrivi(ticket, utente, tipo=Messaggio.TRACCIAMENTO, modifiche=[
            {"campo": "progetto", "label": "Progetto", "prima": str(prima or chatter.VUOTO),
             "dopo": str(dopo or chatter.VUOTO)}])


@post_con_accesso
def scegli(request, pk):
    ticket = get_object_or_404(queryset(request, Ticket).select_related("contatto"), pk=pk)
    if not puo_scegliere(request, ticket):
        raise PermissionDenied
    dati, _ = DatiTicket.objects.select_related("progetto").get_or_create(ticket=ticket)
    prima, scelto = dati.progetto, request.POST.get("progetto", "").strip()
    if scelto == str(dati.progetto_id or ""):        # lo stesso di prima (anche uno che non potresti scegliere)
        return redirect("helpdesk:ticket_dettaglio", pk=pk)
    if not scelto:
        dati.progetto = None
        dati.save(update_fields=["progetto"])
        from .segnali import aggiorna_sla
        aggiorna_sla(ticket)                       # senza progetto: il contratto del cliente o le ore dell'helpdesk
        _traccia(ticket, request.user, prima, None)
        messages.success(request, "Il ticket non ha più un progetto.")
        return redirect("helpdesk:ticket_dettaglio", pk=pk)
    progetto = progetti_sceglibili(request, ticket).filter(pk=scelto).first() if scelto.isdigit() else None
    if progetto is None:
        messages.error(request, "Scegli uno dei progetti del cliente del ticket.")
        return redirect("helpdesk:ticket_dettaglio", pk=pk)
    instrada(ticket, progetto=progetto)            # team e assegnatario se mancano, follower, tempi del contratto
    _traccia(ticket, request.user, prima, progetto)
    messages.success(request, f"Ticket collegato al progetto {progetto}.")
    return redirect("helpdesk:ticket_dettaglio", pk=pk)


def cliente_cambiato(ticket, utente=None):
    """Cambiato il «Cliente» del ticket: un progetto che non è del nuovo cliente si toglie; senza progetto, il ticket
    si collega da solo all'unico progetto con assistenza attiva del cliente, come quando nasce."""
    dati = DatiTicket.objects.filter(ticket=ticket).select_related("progetto").first()
    prima = dati.progetto if dati else None
    if prima is not None and not del_cliente(prima, ticket.contatto):
        dati.progetto = None
        dati.save(update_fields=["progetto"])
    if dati is None or dati.progetto_id is None:
        dati = instrada(ticket)
    _traccia(ticket, utente, prima, dati.progetto)
