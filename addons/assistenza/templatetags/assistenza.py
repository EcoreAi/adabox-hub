from django import template

register = template.Library()


@register.simple_tag
def dati_assistenza(ticket):
    from ..models import DatiTicket
    return DatiTicket.objects.filter(ticket=ticket).select_related("progetto", "compito__fase").first()


@register.simple_tag
def supporto_del_progetto(progetto):
    from ..models import Supporto
    return Supporto.objects.filter(progetto=progetto).select_related("team", "responsabile", "contratto").first()


@register.simple_tag(takes_context=True)
def scelta_progetto(context, ticket):
    """Per la sezione «Assistenza» del ticket: se chi guarda può scegliere il progetto, e tra quali."""
    from ..scelta_progetto import progetti_sceglibili, puo_scegliere
    request = context.get("request")
    if request is None or not puo_scegliere(request, ticket):
        return {"puo": False, "progetti": []}
    return {"puo": True, "progetti": list(progetti_sceglibili(request, ticket))}


@register.simple_tag(takes_context=True)
def puo_creare_compito(context, ticket, dati):
    """Il bottone «Crea compito di sviluppo» solo a chi la vista lascia passare."""
    from ..sviluppo import puo_creare_compito as puo
    request = context.get("request")
    return request is not None and puo(request, ticket, dati)


@register.simple_tag(takes_context=True)
def permessi_supporto(context, supporto):
    """Per la sezione «Assistenza clienti» del progetto: se chi guarda può modificare il supporto o attivarlo."""
    from core.viste import registry

    from ..models import Supporto
    request, vista = context.get("request"), registry.per_modello(Supporto)
    if request is None or vista is None:
        return {"modifica": False, "attiva": False}
    return {"modifica": supporto is not None and vista.has_change_permission(request, supporto),
            "attiva": supporto is None and vista.has_add_permission(request)}


@register.simple_tag
def stato_prima_risposta(ticket, dati):
    """(classe della pill, testo) della prima risposta: data, scaduta, vicina (meno di 2 ore) o lontana; None se non
    c'è una scadenza."""
    from datetime import timedelta

    from django.utils import timezone
    if dati is None:
        return None
    if dati.risposta_il:
        return "ui-pill-ok", f"data il {timezone.localtime(dati.risposta_il):%d/%m %H:%M}"
    if dati.scadenza_risposta is None or ticket.fase.chiusa:
        return ("", f"{timezone.localtime(dati.scadenza_risposta):%d/%m/%Y %H:%M}") if dati.scadenza_risposta else None
    ora, adesso = timezone.localtime(dati.scadenza_risposta), timezone.now()
    if dati.scadenza_risposta <= adesso:
        return "ui-pill-danger", f"scaduta il {ora:%d/%m %H:%M}"
    if dati.scadenza_risposta - adesso < timedelta(hours=2):
        return "ui-pill-warn", f"entro le {ora:%H:%M}"
    return "", f"{ora:%d/%m/%Y %H:%M}"
