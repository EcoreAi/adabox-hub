"""Dal ticket al compito di sviluppo, e ritorno: il bug diventa un compito del progetto; quando il compito arriva in
una fase chiusa il cliente riceve un messaggio sul ticket e il ticket passa alla prima fase chiusa («Risolto»);
quando esce la versione che contiene il compito, il cliente riceve un altro messaggio."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.shortcuts import get_object_or_404, redirect

from core.decoratori import post_con_accesso
from core import chatter
from core.dashboard import queryset
from core.viste import registry
from helpdesk.models import FaseTicket, Ticket
from progetti.models import Compito, Progetto, TipoCompito
from progetti.segnali import rilascio_pubblicato

from .models import DatiTicket
from .segnali import messaggi_automatici

PRIORITA_ALTA = {Ticket.ALTA, Ticket.URGENTE}
# come si chiama, per il cliente, il lavoro fatto nel compito: dipende dal tipo del ticket
LAVORO = {DatiTicket.BUG: "la correzione", DatiTicket.RICHIESTA: "la modifica richiesta",
          DatiTicket.DOMANDA: "la soluzione"}


def puo_creare_compito(request, ticket, dati):
    """Serve poter creare compiti nei Progetti, poter modificare il ticket nell'Helpdesk e vedere il progetto del
    ticket, dove nasce il compito."""
    vista = registry.per_modello(Ticket)
    return bool(dati is not None and dati.progetto_id and request.user.has_perm("progetti.add_compito")
                and vista is not None and vista.has_change_permission(request, ticket)
                and queryset(request, Progetto).filter(pk=dati.progetto_id).exists())


def crea_compito(ticket, utente):
    dati = DatiTicket.objects.select_related("progetto").get(ticket=ticket)
    if dati.progetto is None:
        raise ValueError("Il ticket non è collegato a un progetto.")
    if dati.compito_id:
        return dati.compito
    tecnici = "\n".join(f"- {k}: {v}" for k, v in dati.tecnici.items() if k != "ip")
    descrizione = "\n\n".join(p for p in (
        ticket.descrizione, f"Dati tecnici:\n{tecnici}" if tecnici else "",
        f"Dal ticket {ticket.numero} ({dati.get_tipo_display().lower()}, cliente {ticket.contatto or '—'}).") if p)
    compito = Compito.objects.create(azienda=dati.progetto.azienda, progetto=dati.progetto,
                                     titolo=f"[{ticket.numero}] {ticket.oggetto}"[:200], descrizione=descrizione,
                                     priorita=Compito.ALTA if ticket.priorita in PRIORITA_ALTA else Compito.NORMALE,
                                     tipo=TipoCompito.objects.filter(difetto=True).first()
                                     if dati.tipo == DatiTicket.BUG else None)
    if ticket.assegnatario_id:
        compito.assegnatari.add(ticket.assegnatario)
    dati.compito = compito
    dati.save(update_fields=["compito"])
    chatter.scrivi(ticket, utente, f"Creato il compito di sviluppo «{compito}».", tipo="nota")
    return compito


@post_con_accesso
def crea_compito_vista(request, pk):
    ticket = get_object_or_404(queryset(request, Ticket), pk=pk)
    dati = DatiTicket.objects.filter(ticket=ticket).first()
    if dati is None or dati.progetto_id is None:
        messages.error(request, "Il ticket non è collegato a un progetto.")
        return redirect("helpdesk:ticket_dettaglio", pk=pk)
    if not puo_creare_compito(request, ticket, dati):
        raise PermissionDenied
    try:
        compito = crea_compito(ticket, request.user)
    except ValueError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"Compito di sviluppo «{compito}» collegato al ticket.")
    return redirect("helpdesk:ticket_dettaglio", pk=pk)


@receiver(pre_save, sender=Compito, dispatch_uid="assistenza.compito_prima")
def _ricorda_fase(sender, instance, **_):
    instance._era_chiuso = bool(instance.pk) and Compito.objects.filter(pk=instance.pk, fase__chiusa=True).exists()


@receiver(post_save, sender=Compito, dispatch_uid="assistenza.compito_chiuso")
def compito_salvato(sender, instance, raw=False, **_):
    """Il compito è appena passato in una fase chiusa: avviso ai ticket collegati ancora aperti."""
    if raw or getattr(instance, "_era_chiuso", True) or not instance.fase.chiusa:
        return
    from .segnali import attiva
    if not attiva():
        return
    risolto = FaseTicket.objects.filter(chiusa=True).order_by("ordine", "pk").first()
    for dati in DatiTicket.objects.filter(compito=instance, ticket__fase__chiusa=False).select_related("ticket"):
        ticket = dati.ticket
        with messaggi_automatici():
            chatter.scrivi(ticket, ticket.assegnatario, messaggio_pronto(instance, dati))
        if risolto is not None:
            ticket.fase = risolto
            ticket.save(update_fields=["fase"])


def messaggio_pronto(compito, dati):
    """Il messaggio al cliente quando il compito è completato: quando arriva (già uscito, con una versione da
    pubblicare o con il prossimo rilascio), con le parole giuste per il tipo del ticket."""
    lavoro, oggetto = LAVORO.get(dati.tipo, "la correzione"), dati.ticket.oggetto
    rilascio = compito.rilascio if compito.rilascio_id else None
    if rilascio is not None and rilascio.stato == rilascio.RILASCIATO:
        quando = f"è già disponibile nella versione {rilascio.versione}"
    elif rilascio is not None:
        quando = f"è pronta e sarà disponibile con la versione {rilascio.versione}"
    else:
        quando = "è pronta e sarà disponibile con il prossimo rilascio"
    if dati.tipo == DatiTicket.BUG:
        dopo = "Se il problema si ripresenta rispondi pure a questo messaggio: la richiesta si riapre."
    else:
        dopo = "Se qualcosa non va rispondi pure a questo messaggio: la richiesta si riapre."
    return f"Buone notizie: {lavoro} per «{oggetto}» {quando}. {dopo}"


@receiver(rilascio_pubblicato, dispatch_uid="assistenza.rilascio_pubblicato")
def rilascio(sender, rilascio, utente=None, **_):
    """Versione pubblicata: messaggio ai clienti dei ticket legati ai compiti completati del rilascio."""
    from .segnali import attiva
    if not attiva():
        return
    for dati in (DatiTicket.objects.filter(compito__rilascio=rilascio, compito__fase__chiusa=True)
                 .select_related("ticket", "ticket__assegnatario")):
        ticket = dati.ticket
        with messaggi_automatici():
            chatter.scrivi(ticket, ticket.assegnatario or utente,
                           f"La versione {rilascio.versione} di {rilascio.progetto} è disponibile: contiene "
                           f"{LAVORO.get(dati.tipo, 'la correzione')} per «{ticket.oggetto}».")
