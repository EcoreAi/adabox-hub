"""Collegamenti dell'assistenza: ticket nuovi instradati, scadenze dal contratto, prima risposta, ticket da email."""
import contextvars
from contextlib import contextmanager
from datetime import timedelta

from django.db import connection
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from contatti.models import Contatto  # noqa: F401  (l'helpdesk dipende da contatti)
from core.models import Messaggio
from helpdesk.models import Ticket
from helpdesk.segnali import ticket_da_email

from .models import Contratto, DatiTicket, Supporto

_pronte = False
_automatici = contextvars.ContextVar("assistenza_messaggi_automatici", default=False)


@contextmanager
def messaggi_automatici():
    """I messaggi scritti qui dentro (es. «Buone notizie: …» del compito di sviluppo) non valgono come prima risposta:
    li scrive AdaBox, non una persona."""
    token = _automatici.set(True)
    try:
        yield
    finally:
        _automatici.reset(token)


def attiva():
    """Le tabelle esistono (il modulo può essere caricato prima delle sue migrazioni, es. mentre si installano le
    dipendenze) e il modulo non è disattivato. Una volta trovate, le tabelle non si cercano più."""
    global _pronte
    if not _pronte:
        _pronte = DatiTicket._meta.db_table in connection.introspection.table_names()
        if not _pronte:
            return False
    from core.registry.modules import disattivati
    return "assistenza" not in disattivati()


def aggiorna_sla(ticket):
    """Scadenze del contratto del progetto (o del cliente): prima risposta e risoluzione (quella che l'helpdesk
    segue e avvisa). Senza un contratto valido valgono le ore dell'helpdesk e la prima risposta non ha scadenza, anche
    se prima c'era un contratto (progetto o cliente cambiati, contratto scaduto)."""
    dati = DatiTicket.objects.filter(ticket=ticket).select_related("progetto").first()
    supporto = Supporto.objects.filter(progetto_id=dati.progetto_id).first() if dati and dati.progetto_id else None
    contratto = supporto.contratto_valido() if supporto else Contratto.valido_per(ticket.contatto)
    if contratto is None:
        risposta, risoluzione = None, ticket.partenza_sla + timedelta(hours=ticket.ore_sla())
    else:
        from .sla import scadenze
        risposta, risoluzione = scadenze(ticket, contratto)
        if dati is None:
            dati = DatiTicket.objects.create(ticket=ticket)
    if dati is not None:
        DatiTicket.objects.filter(pk=dati.pk).update(scadenza_risposta=risposta)
    if ticket.scadenza_sla != risoluzione:
        Ticket.objects.filter(pk=ticket.pk).update(scadenza_sla=risoluzione, sla_avvisato=False,
                                                   sla_scaduto_avvisato=False)
        ticket.scadenza_sla = risoluzione


@receiver(pre_save, sender=Ticket, dispatch_uid="assistenza.ticket_prima")
def ticket_prima(sender, instance, raw=False, **_):
    """Il «Cliente» com'era prima del salvataggio, per sapere se cambia."""
    if raw or instance.pk is None or not attiva():
        return
    instance._contatto_prima = Ticket.objects.filter(pk=instance.pk).values_list("contatto_id", flat=True).first()


@receiver(post_save, sender=Ticket, dispatch_uid="assistenza.ticket_salvato")
def ticket_salvato(sender, instance, created, raw=False, **_):
    if raw or not attiva():
        return
    if created:
        from .instradamento import instrada
        instrada(instance)                              # riempie progetto, team e assegnatario se mancano
        return
    if getattr(instance, "_contatto_prima", instance.contatto_id) != instance.contatto_id:
        from core import registro

        from .scelta_progetto import cliente_cambiato
        instance._contatto_prima = instance.contatto_id
        cliente_cambiato(instance, registro.utente_corrente())   # il progetto deve essere del nuovo cliente
    riaperto = getattr(instance, "_riaperto", False)
    if riaperto:                                        # riaperto: la prima risposta si aspetta di nuovo
        DatiTicket.objects.filter(ticket=instance).update(risposta_il=None)
    if instance.priorita != getattr(instance, "_priorita_caricata", instance.priorita) or riaperto:
        aggiorna_sla(instance)                          # cambiata la priorità o riaperto: scadenze ricalcolate


@receiver(ticket_da_email, dispatch_uid="assistenza.ticket_da_email")
def da_email(sender, ticket, **_):
    if not attiva():
        return
    from .instradamento import instrada
    instrada(ticket, canale=DatiTicket.EMAIL)


@receiver(post_save, sender=Messaggio, dispatch_uid="assistenza.prima_risposta")
def prima_risposta(sender, instance, created, raw=False, **_):
    """Il primo messaggio pubblico di un utente interno su un ticket è la prima risposta. Non valgono i messaggi
    automatici (messaggi_automatici) né quelli di chi ha chiesto assistenza: un collega che scrive all'indirizzo
    dell'helpdesk apre il ticket con il suo messaggio, ed è lui l'«Email del cliente»."""
    if not created or raw or instance.tipo != Messaggio.MESSAGGIO or instance.autore_id is None or not attiva():
        return
    if _automatici.get():
        return
    from django.contrib.contenttypes.models import ContentType

    from core.middleware import esterno
    if instance.content_type_id != ContentType.objects.get_for_model(Ticket).pk or esterno(instance.autore):
        return
    richiedente = (Ticket.objects.filter(pk=instance.object_id).values_list("email_cliente", flat=True).first() or "")
    if richiedente and richiedente.strip().lower() == (instance.autore.email or "").strip().lower():
        return
    DatiTicket.objects.filter(ticket_id=instance.object_id, risposta_il__isnull=True).update(
        risposta_il=instance.creato)
