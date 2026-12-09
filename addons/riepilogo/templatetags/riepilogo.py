from django import template

from riepilogo import accessi

register = template.Library()


@register.simple_tag(takes_context=True)
def riepilogo_da_aprire(context):
    """Nella barra in alto: la finestra del riepilogo va aperta da sola in questa pagina (la prima del giorno)?"""
    request = context.get("request")
    return request is not None and accessi.da_aprire(request)
