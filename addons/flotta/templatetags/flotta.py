from django import template

register = template.Library()


@register.simple_tag
def costi_veicolo(veicolo):
    from flotta.models import riepilogo_costi
    return {**riepilogo_costi(veicolo), "scadenze": veicolo.scadenze(30)}


@register.simple_tag(takes_context=True)
def veicoli_assegnati(context, dipendente):
    """I veicoli assegnati al dipendente tra quelli che chi guarda vede (le stesse regole della lista Veicoli)."""
    from core.dashboard import queryset
    from flotta.models import Veicolo
    request = context.get("request")
    if request is None:
        return Veicolo.objects.none()
    return queryset(request, Veicolo).filter(assegnato_a=dipendente)
