"""Segnali dell'helpdesk per chi lo estende (es. l'assistenza per progetto) e la riapertura dei ticket chiusi."""
from django.db.models.signals import post_save
from django.dispatch import Signal, receiver
from django.utils import timezone

from core.models import Messaggio

ticket_da_email = Signal()          # kwargs: ticket (appena aperto da un'email, ancora senza team)


def riapri(ticket):
    """Il cliente ha risposto a un ticket chiuso: torna nella prima fase aperta, con lo SLA che riparte da adesso
    (Ticket.save), e una voce nel ticket lo dice. False se non c'è una fase aperta."""
    from core import chatter

    from .models import FaseTicket
    fase = FaseTicket.objects.filter(chiusa=False).order_by("ordine", "pk").first()
    if fase is None:
        return False
    ticket.fase = fase
    ticket.save(update_fields=["fase"])
    scadenza = (f" Nuova scadenza SLA: {timezone.localtime(ticket.scadenza_sla):%d/%m/%Y %H:%M}."
                if ticket.scadenza_sla else "")
    chatter.scrivi(ticket, None, f"Il cliente ha risposto a un ticket chiuso: riaperto in «{fase}».{scadenza}",
                   tipo=Messaggio.SISTEMA)
    return True


@receiver(post_save, sender=Messaggio, dispatch_uid="helpdesk.risposta_del_cliente")
def risposta_del_cliente(sender, instance, created, raw=False, **_):
    """Un messaggio del cliente su un ticket chiuso, per email (mittente esterno) o dal portale (utente esterno),
    riapre il ticket. Le risposte dei colleghi no: un ticket chiuso lo riapre a mano chi lo gestisce."""
    if not created or raw or instance.tipo != Messaggio.MESSAGGIO:
        return
    from django.contrib.contenttypes.models import ContentType

    from core.middleware import esterno
    from core.registry.modules import disattivati

    from .models import Ticket
    if instance.content_type_id != ContentType.objects.get_for_model(Ticket).pk or "helpdesk" in disattivati():
        return
    if not (esterno(instance.autore) if instance.autore_id else instance.autore_email):
        return
    ticket = Ticket.objects.select_related("fase").filter(pk=instance.object_id).first()
    if ticket is not None and ticket.fase.chiusa:
        riapri(ticket)
