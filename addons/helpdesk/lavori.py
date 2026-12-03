"""Lavori dell'helpdesk."""
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.core.mail import get_connection
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from core import modelli_email, parametri
from core.generici import url_record

from .models import Ticket

SALE_VALUTAZIONE = "helpdesk.valutazione"


def link_valutazione(ticket):
    token = signing.dumps(ticket.pk, salt=SALE_VALUTAZIONE)
    return f"{settings.SITO_URL}{reverse('helpdesk:valuta', args=[token])}"


def chiedi_valutazione(ticket_id):
    """Alla chiusura: al cliente il link per dare un voto, se l'azienda lo vuole e non l'ha già dato."""
    ticket = Ticket.objects.select_related("azienda").filter(pk=ticket_id, fase__chiusa=True).first()
    if ticket is None or not ticket.email_cliente or hasattr(ticket, "valutazione"):
        return
    if not parametri.leggi("helpdesk.chiedi_valutazione", ticket.azienda):
        return
    modelli_email.messaggio("helpdesk.valutazione", ticket.azienda, {
        "numero": ticket.numero, "oggetto_ticket": ticket.oggetto, "link": link_valutazione(ticket)},
        [ticket.email_cliente]).send(fail_silently=True)


def destinatari_sla(ticket):
    """A chi va l'avviso SLA: l'assegnatario, se è attivo e ha l'email; altrimenti i membri attivi del team con
    l'email. [] se non c'è nessuno: il ticket resta da avvisare e l'avviso parte quando qualcuno lo riceve."""
    if ticket.assegnatario_id and ticket.assegnatario.is_active and ticket.assegnatario.email:
        return [ticket.assegnatario.email]
    if ticket.team_id:
        return sorted(set(ticket.team.membri.filter(is_active=True).exclude(email="").values_list("email", flat=True)))
    return []


def avvisi_sla():
    """Ogni ora: per i ticket aperti, «sta per superare» quando mancano meno di 2 ore alla scadenza e «ha superato»
    quando è passata, una volta ciascuno, all'assegnatario o (se non c'è) ai membri del team."""
    adesso = timezone.now()
    limite = adesso + timedelta(hours=2)
    ticket = (Ticket.objects.filter(fase__chiusa=False, scadenza_sla__lte=limite)
              .filter(Q(sla_scaduto_avvisato=False, scadenza_sla__lte=adesso)
                      | Q(sla_avvisato=False, scadenza_sla__gt=adesso))
              .select_related("assegnatario", "team", "azienda"))
    avvisati = 0
    with get_connection() as connessione:
        for t in ticket:
            destinatari = destinatari_sla(t)
            if not destinatari:
                continue
            scaduto = t.scadenza_sla <= adesso
            modelli_email.messaggio("helpdesk.sla", t.azienda, {
                "ticket": str(t), "stato": "scaduto" if scaduto else "in scadenza",
                "azione": "ha superato" if scaduto else "sta per superare",
                "scadenza": f"{timezone.localtime(t.scadenza_sla):%d/%m/%Y %H:%M}",
                "link": f"{settings.SITO_URL}{url_record(t) or ''}"}, destinatari, connection=connessione).send()
            Ticket.objects.filter(pk=t.pk).update(**({"sla_avvisato": True, "sla_scaduto_avvisato": True} if scaduto
                                                     else {"sla_avvisato": True}))
            avvisati += 1
    return avvisati
