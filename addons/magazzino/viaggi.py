"""Viaggi di consegna con il proprio mezzo: tappe in ordine, partenza (le consegne pronte si spediscono), esito di
ogni tappa (una consegna non fatta rientra in magazzino e si rifà), foglio di viaggio da stampare."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core import chatter

from . import operazioni
from .models import Consegna, RigaConsegna, TappaViaggio, Viaggio


def parti(viaggio, utente=None):
    """Le consegne ancora aperte si spediscono e il viaggio va «In corso». I controlli prima della spedizione nascono
    qui, fuori dalla transazione: se una spedizione si ferma per quei controlli, restano da fare."""
    from . import qualita_merce
    for t in viaggio.tappe.select_related("consegna"):
        if t.consegna.stato in Consegna.APERTI:
            qualita_merce.mancanti_per_spedire(t.consegna)
    return _parti(viaggio, utente)


@transaction.atomic
def _parti(viaggio, utente=None):
    """Il viaggio parte: le consegne ancora aperte delle tappe si spediscono (DDT), e il mezzo diventa il vettore."""
    if viaggio.stato != Viaggio.PIANIFICATO:
        raise ValidationError("Il viaggio è già partito.")
    tappe = list(viaggio.tappe.select_related("consegna"))
    if not tappe:
        raise ValidationError("Aggiungi almeno una consegna.")
    for t in tappe:
        c = t.consegna
        if c.stato in Consegna.APERTI:
            if not c.vettore:
                c.vettore, c.trasporto_a_cura = _vettore(viaggio), "mittente"
                c.save(update_fields=["vettore", "trasporto_a_cura"])
            operazioni.spedisci(c, utente)
    viaggio.stato = Viaggio.IN_CORSO
    viaggio.save(update_fields=["stato"])


def _vettore(viaggio):
    return f"Mezzo proprio {viaggio.mezzo}"[:120]


@transaction.atomic
def esito(tappa, consegnata, nota="", utente=None):
    """L'esito di una tappa, una volta sola. Non consegnata: la merce rientra in magazzino (la consegna si storna e il suo
    DDT resta, annullato, così non si fattura) e nasce la consegna da rifare, da caricare in un altro viaggio."""
    tappa = TappaViaggio.objects.select_for_update(of=("self",)).select_related("viaggio", "consegna").get(pk=tappa.pk)
    if tappa.viaggio.stato != Viaggio.IN_CORSO:
        raise ValidationError("Il viaggio non è in corso.")
    if tappa.esito != TappaViaggio.DA_FARE:
        raise ValidationError(f"L'esito della tappa è già registrato: {tappa.get_esito_display()}.")
    tappa.esito = TappaViaggio.CONSEGNATA if consegnata else TappaViaggio.NON_CONSEGNATA
    tappa.nota, tappa.alle = nota[:200], timezone.now()
    campi = ["esito", "nota", "alle"]
    if not consegnata:
        tappa.da_rifare = _rientra(tappa, utente)
        campi.append("da_rifare")
    tappa.save(update_fields=campi)
    if not tappa.viaggio.tappe.filter(esito=TappaViaggio.DA_FARE).exists():
        tappa.viaggio.stato = Viaggio.CONCLUSO
        tappa.viaggio.save(update_fields=["stato"])
    return tappa


def _rientra(tappa, utente):
    """Storna la consegna non fatta (movimenti opposti: stessi prodotti, componenti dei kit, lotti e ubicazioni) e ne
    crea una uguale da spedire, con la stessa origine (l'ordine) e senza il mezzo di questo viaggio come vettore."""
    originale, viaggio = tappa.consegna, tappa.viaggio
    ddt = originale.numero
    if originale.stato == Consegna.FATTO:
        operazioni.storna(originale, utente)
    nuova = Consegna.objects.get(pk=originale.pk)
    nuova.pk = nuova.id = None
    nuova._state.adding = True
    nuova.stato, nuova.numero, nuova.data = Consegna.BOZZA, "", timezone.localdate()
    if nuova.vettore == _vettore(viaggio):
        nuova.vettore = ""
    motivo = f" ({tappa.nota})" if tappa.nota else ""
    nuova.note = (f"Da rifare: il DDT {ddt} del {originale.data:%d/%m/%Y} non è stato consegnato{motivo}. " + (originale.note or "")).strip()
    nuova.save()
    for r in originale.righe.all():
        RigaConsegna.objects.create(consegna=nuova, prodotto=r.prodotto, descrizione=r.descrizione, quantita=r.quantita,
                                    ubicazione=r.ubicazione, lotti=r.lotti)
    chatter.scrivi(originale, utente, f"Non consegnata nel {viaggio}{motivo}: la merce è rientrata in magazzino e la consegna "
                   f"si rifà con una nuova da spedire.", tipo="nota")
    chatter.scrivi(nuova, utente, f"Rifà la consegna del DDT {ddt}, non consegnata nel {viaggio}{motivo}.", tipo="nota")
    return nuova


def consegne_da_caricare(viaggio):
    """Le consegne aperte del magazzino del viaggio non ancora in un viaggio."""
    gia = TappaViaggio.objects.filter(consegna__magazzino=viaggio.magazzino).exclude(viaggio__stato=Viaggio.CONCLUSO).values_list("consegna_id", flat=True)
    return Consegna.objects.filter(azienda=viaggio.azienda, magazzino=viaggio.magazzino, stato__in=Consegna.APERTI).exclude(pk__in=gia) \
        .select_related("cliente", "destinazione").order_by("data", "pk")
