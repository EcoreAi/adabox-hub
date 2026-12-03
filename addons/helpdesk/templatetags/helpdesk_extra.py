from django import template

from helpdesk.guida import cerca
from helpdesk.models import Articolo

register = template.Library()


@register.simple_tag
def articoli_suggeriti(ticket):
    if ticket.fase.chiusa:
        return []
    return cerca(Articolo.objects.filter(azienda=ticket.azienda, pubblicato=True), f"{ticket.oggetto} {ticket.descrizione}", 3)


@register.simple_tag
def guida_online(articolo):
    """Gli indirizzi della guida online dell'azienda dell'articolo e, se è «Online», dell'articolo stesso."""
    from django.conf import settings
    from django.urls import reverse

    from helpdesk.pagine import url_guida
    pagina = f"{settings.SITO_URL}{reverse('helpdesk:guida_articolo', args=[articolo.pk])}" \
        if articolo.pubblicato and articolo.pubblico else ""
    return {"guida": url_guida(articolo.azienda), "articolo": pagina}
