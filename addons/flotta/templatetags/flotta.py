from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def costi_veicolo(context, veicolo):
    """La sezione «Costi del …»: spese e canoni dell'anno fino a oggi; i canoni (e il totale che li comprende) solo a
    chi vede i contratti."""
    from django.utils import timezone

    from flotta.models import riepilogo_costi
    request = context.get("request")
    con_canoni = request is not None and request.user.has_perm("flotta.view_contrattoveicolo")
    return {**riepilogo_costi(veicolo, con_canoni=con_canoni, fino_al=timezone.localdate()),
            "scadenze": veicolo.scadenze(30)}


@register.simple_tag(takes_context=True)
def veicoli_assegnati(context, dipendente):
    """I veicoli in uso assegnati al dipendente tra quelli che chi guarda vede (le stesse regole della lista Veicoli)."""
    from core.dashboard import queryset
    from flotta.models import Veicolo
    request = context.get("request")
    if request is None:
        return Veicolo.objects.none()
    return queryset(request, Veicolo).filter(assegnato_a=dipendente, attivo=True)
