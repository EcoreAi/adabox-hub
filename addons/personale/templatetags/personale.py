from django import template
from django.utils import timezone

from personale import saldi

register = template.Library()


@register.simple_tag
def saldo_dipendente(dipendente):
    return saldi.saldo(dipendente, timezone.localdate().year)


@register.simple_tag
def ferie_vecchie(dipendente):
    """Le ferie non godute oltre i 18 mesi dalla fine dell'anno in cui sono maturate (saldi.ferie_vecchie)."""
    return saldi.ferie_vecchie(dipendente)
