from django import template

from .. import visibili
from ..models import FileProva, FileSharePoint

register = template.Library()


@register.simple_tag(takes_context=True)
def dati_sharepoint(context, collegamento):
    """I dati della scheda «Come funziona»: i nomi dei file (avvisi dell'ultimo giro, SharePoint finta) solo per chi
    vede le loro cartelle nei Documenti (visibili.py)."""
    request = context.get("request")
    viste = visibili.cartelle(request) if request is not None else set()
    avvisi = list(collegamento.avvisi.all())
    mostrati = [a for a in avvisi if a.cartella_id in viste]
    prova = collegamento.modalita == collegamento.PROVA
    intera = request is not None and visibili.gestisce(request, collegamento)
    return {"allineati": FileSharePoint.objects.filter(collegamento=collegamento).count(),
            "avvisi": mostrati, "avvisi_nascosti": len(avvisi) - len(mostrati),
            "prova": list(FileProva.objects.filter(collegamento=collegamento).order_by("percorso")[:200]) if prova and intera else [],
            "prova_nascosta": prova and not intera}


@register.filter
def byte(valore):
    return len(bytes(valore or b""))
