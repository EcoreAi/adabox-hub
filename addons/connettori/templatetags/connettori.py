"""Dati delle sezioni del webhook (la chiave, solo per chi può modificarlo; le ultime consegne) e del collegamento."""
from django import template

register = template.Library()


@register.simple_tag
def dati_webhook(webhook):
    return {"segreto": webhook.segreto()}


@register.simple_tag
def ultime_consegne(webhook):
    return list(webhook.consegne.all()[:10])


def _passano(collegamento, opportunita):
    """«le persone, le aziende … e gli ordini di vendita (in sola lettura)»: ciò che passa davvero, con le app che ci
    sono; appuntamenti e ordini solo quando comanda il sistema esterno (per ora da Odoo)."""
    from connettori.sincronia import tipi_attivi
    from connettori.sistemi.base import EVENTI, ORDINI
    tipi = tipi_attivi(collegamento) if collegamento.comanda == collegamento.ESTERNO else []
    voci = ["le persone"]
    voci += ["le aziende con le persone che ci lavorano"] if collegamento.aziende else []
    voci += ["le opportunità (con fase, valore, chiusura prevista e cliente)"] if opportunita else []
    voci += ["gli appuntamenti del calendario"] if EVENTI in tipi else []
    voci += ["gli ordini di vendita (in sola lettura)"] if ORDINI in tipi else []
    return voci[0] if len(voci) == 1 else ", ".join(voci[:-1]) + " e " + voci[-1]


@register.simple_tag
def dati_collegamento(collegamento):
    from connettori.models import RiferimentoEsterno
    from connettori.sincronia import chiave_azienda, crm_attivo
    opportunita_passano = collegamento.opportunita and crm_attivo()
    rif = RiferimentoEsterno.objects.filter(azienda_id=collegamento.azienda_id, sistema=collegamento.sistema)
    contatti = rif.filter(content_type__app_label="contatti", content_type__model="contatto")
    aziende = contatti.filter(id_esterno__startswith=chiave_azienda("")).count()
    opportunita = rif.filter(content_type__app_label="crm", content_type__model="opportunita").count()
    appuntamenti = rif.filter(content_type__app_label="calendario", content_type__model="evento").count()
    ordini = rif.filter(content_type__app_label="vendite", content_type__model="ordinevendita").count()
    from connettori.sistemi import prova_di
    riga = prova_di(collegamento).riga
    tipi = {"companies": "Azienda", "deals": "Opportunità", "contacts": "Persona"}
    record = [{"tipo": tipi.get(r.tipo, r.tipo), "id": r.id_esterno, "nome": n, "dettagli": d,
               "associati": ", ".join(i for ids in r.associazioni.values() for i in ids)}
              for r in collegamento.record_prova.all()[:30] for n, d in [riga(r)]]
    return {"collegati": contatti.count() - aziende, "aziende": aziende, "opportunita": opportunita, "appuntamenti": appuntamenti,
            "ordini": ordini, "record": record,
            "passano": _passano(collegamento, opportunita_passano), "opportunita_passano": opportunita_passano,
            "opportunita_senza_crm": collegamento.opportunita and not opportunita_passano}


@register.simple_tag
def gestito_da(obj):
    from core import esterni
    return esterni.gestito_da(obj)
