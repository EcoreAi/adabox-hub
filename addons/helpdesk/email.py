"""Ticket dalle email: il gestore del kernel per le email che non rispondono a nessun record."""
from email.utils import getaddresses

from contatti.models import Contatto
from core import chatter, parametri
from core.models import Azienda


def _indirizzi(msg):
    intestazioni = [str(v) for h in ("To", "Cc", "Delivered-To", "X-Original-To") for v in (msg.get_all(h) or [])]
    return {indirizzo.lower() for _, indirizzo in getaddresses(intestazioni) if indirizzo}


def _contatto(azienda, mittente):
    return (Contatto.objects.filter(azienda=azienda, email__iexact=mittente, attivo=True).order_by("pk").first()
            if azienda is not None else None)


def azienda_destinataria(msg, mittente):
    """L'azienda il cui «Indirizzo email dell'helpdesk» è tra i destinatari dell'email, o None. Se più aziende hanno
    lo stesso indirizzo (anche perché vale per tutte quello salvato prima che fosse per azienda), quella in cui il
    mittente è un contatto; altrimenti la prima."""
    destinatari = _indirizzi(msg)
    candidate = []
    for azienda in Azienda.objects.filter(attiva=True).order_by("pk"):
        indirizzo = (parametri.leggi("helpdesk.indirizzo_helpdesk", azienda) or "").strip().lower()
        if indirizzo and indirizzo in destinatari:
            candidate.append(azienda)
    if len(candidate) > 1:
        candidate = [a for a in candidate if _contatto(a, mittente) is not None] or candidate
    return candidate[0] if candidate else None


def team_di_riserva(azienda):
    """Il team per i ticket che nessuno ha instradato: il primo team creato, saltando quelli fatti solo di persone che
    non lavorano in quell'azienda (non potrebbero aprire il ticket). I team non hanno un'azienda, perché uno può
    servirne più d'una: conta chi c'è dentro. Con una sola azienda è sempre il primo team, come prima."""
    from django.db.models import Count, Q

    from .models import Team
    return (Team.objects.annotate(
        attivi=Count("membri", filter=Q(membri__is_active=True), distinct=True),
        qui=Count("membri", filter=Q(membri__is_active=True, membri__profilo__aziende=azienda), distinct=True))
        .filter(Q(attivi=0) | Q(qui__gt=0)).order_by("pk").first())


def apri_ticket(msg, mittente):
    """Un'email nuova all'indirizzo dell'helpdesk di un'azienda apre un ticket in quell'azienda; il cliente si
    riconosce dall'email tra i contatti di quell'azienda."""
    try:
        azienda = azienda_destinataria(msg, mittente)
    except KeyError:                                             # modulo spento: il parametro non c'è
        return None
    if azienda is None:
        return None
    contatto = _contatto(azienda, mittente)
    from .models import Ticket
    from .segnali import ticket_da_email
    ticket = Ticket.objects.create(azienda=azienda, oggetto=str(msg.get("Subject", "") or "(senza oggetto)")[:200],
                                   contatto=contatto, email_cliente=mittente)
    ticket_da_email.send(sender=Ticket, ticket=ticket)          # es. l'assistenza lo mette sul progetto giusto
    ticket.refresh_from_db()
    if ticket.team_id is None:                                   # nessuno l'ha instradato: il team di riserva
        ticket.team = team_di_riserva(azienda)
        if ticket.team_id:
            ticket.save(update_fields=["team"])
    segui_team(ticket)
    return ticket


def segui_team(ticket):
    if ticket.team_id:
        for u in ticket.team.membri.filter(is_active=True):
            chatter.segui(ticket, u)
