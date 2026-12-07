from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def pagina_wiki(context, pagina):
    from wiki import servizi
    utente = context["request"].user
    scrive = servizi.puo_scrivere(utente, pagina.spazio)
    figlie = pagina.figlie.filter(spazio__in=servizi.spazi_leggibili(utente, pagina.azienda_id))
    return {"html": servizi.rendi(pagina), "figlie": list(figlie.order_by("ordine", "titolo")), "percorso": pagina.percorso(),
            "versioni": list(pagina.versioni.select_related("autore")[:15]), "citata_da": servizi.citata_da(pagina),
            "sotto": scrive and utente.has_perm("wiki.add_paginawiki"),
            "ripristina": scrive and utente.has_perm("wiki.change_paginawiki"), "chiedi": servizi.si_puo_chiedere(utente)}
