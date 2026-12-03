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
