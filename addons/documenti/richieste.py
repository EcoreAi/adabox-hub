"""Richieste di documenti: un'attività pianificata per il destinatario, chiusa dal caricamento."""
from django.db import transaction

from core import attivita, chatter
from core.generici import ct_di
from core.models import AttivitaPianificata, TipoAttivita

from . import servizi
from .models import Richiesta


PREFISSO = "Carica il documento: "


def apri(richiesta, utente):
    tipo, _ = TipoAttivita.objects.get_or_create(nome="Da fare", defaults={"icona": "check"})
    attivita.pianifica(richiesta, tipo, richiesta.destinatario, richiesta.scadenza,
                       riepilogo=f"{PREFISSO}{richiesta.titolo}"[:200], nota=richiesta.descrizione,
                       creato_da=utente)
    chatter.segui(richiesta, richiesta.destinatario)


def riassegna(richiesta, destinatario_prima_id):
    """«Richiesto a» o «Entro il» cambiati: l'attività «Carica il documento: …» passa alla persona e alla data nuove,
    e la persona nuova segue la richiesta."""
    AttivitaPianificata.objects.filter(content_type=ct_di(richiesta), object_id=richiesta.pk,
                                       assegnatario_id=destinatario_prima_id, riepilogo__startswith=PREFISSO).update(
        assegnatario=richiesta.destinatario, scadenza=richiesta.scadenza)
    chatter.segui(richiesta, richiesta.destinatario)


def _chiudi_attivita(richiesta):
    AttivitaPianificata.objects.filter(content_type=ct_di(richiesta), object_id=richiesta.pk).delete()


@transaction.atomic
def evadi(richiesta, file, utente):
    """Il documento richiesto va nella cartella indicata (anche se chi carica non ci scrive di solito)."""
    documento = servizi.carica(richiesta.cartella, file, utente, descrizione=f"Richiesto: {richiesta.titolo}")
    richiesta.documento, richiesta.stato = documento, Richiesta.COMPLETATA
    richiesta.save(update_fields=["documento", "stato"])
    _chiudi_attivita(richiesta)
    chatter.scrivi(richiesta, utente, f"Documento caricato: {documento.nome}.", tipo="nota")
    return documento


def annulla(richiesta, utente):
    richiesta.stato = Richiesta.ANNULLATA
    richiesta.save(update_fields=["stato"])
    _chiudi_attivita(richiesta)
    chatter.scrivi(richiesta, utente, "Richiesta annullata.", tipo="sistema")
