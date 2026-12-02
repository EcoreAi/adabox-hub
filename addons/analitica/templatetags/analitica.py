from django import template

register = template.Library()


@register.simple_tag
def analitica_documento(documento):
    """Per la scheda di fattura, fattura ricevuta o nota spese: le righe con le loro imputazioni."""
    from analitica import fonti, operazioni
    fonte, righe = fonti.documento_e_righe(documento)
    if fonte is None or not righe:
        return None
    mappa = operazioni.imputazioni_di(fonte, righe)
    # una bozza o una da verificare non si imputa ancora: conta se almeno una delle sue righe conta
    conta = fonte.righe(documento.azienda, ids=[r.pk for r in righe]).exists()
    date = [fonte.data(r) for r in righe]            # le spese di una nota possono essere di giorni diversi
    return {"fonte": fonte, "dal": min(date), "al": max(date), "conta": conta,  # «Imputa» apre la pagina su quei giorni
            "righe": [{"r": r, "descrizione": fonte.descrizione(r), "imputazioni": mappa.get(r.pk, [])} for r in righe]}


@register.simple_tag
def confronto_budget(budget):
    from analitica import operazioni
    return operazioni.confronto(budget)
