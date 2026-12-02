"""Avvisi e tracce del Personale nei messaggi dei record (core.chatter; in Discuss, se c'è): documenti nuovi al
dipendente, richieste di modifica dei dati all'ufficio e la loro decisione al dipendente, la timbratura eliminata
nella scheda del dipendente. Le richieste di assenza sono in flusso.py, i contratti in contratti.py."""
from django.db import models

from core import chatter, registro

from . import flusso


def eliminato_da_solo(instance, origin):
    """Vero se l'eliminazione è partita da questo record o da altri dello stesso modello, non in cascata da un altro
    (es. la scheda del dipendente)."""
    if origin is None:
        return True
    modello = type(origin) if isinstance(origin, models.Model) else getattr(origin, "model", None)
    return modello is type(instance)


def documento_nuovo(documento, autore):
    """Il dipendente, se la scheda è attiva e ha un utente attivo, segue il documento e riceve un messaggio."""
    d = documento.dipendente
    if not d.attivo or d.utente is None or not d.utente.is_active:
        return
    chatter.segui(documento, d.utente)
    chatter.scrivi(documento, autore, f"Nuovo documento per te: «{documento.titolo}». Lo trovi in «Il mio profilo», "
                                      "nella sezione «Cedolini e documenti».", tipo="messaggio")


def _cosa(richiesta):
    """Che cosa chiede di cambiare, senza i valori (l'IBAN, per esempio, non va nelle email)."""
    voci = [nome for nome, valore in (("email", richiesta.email), ("telefono", richiesta.telefono),
                                      ("altro", richiesta.altro.strip())) if valore]
    return ", ".join(voci)


def richiesta_modifica_inviata(richiesta, autore):
    """Il dipendente e l'ufficio del personale (chi decide le richieste di modifica) seguono la richiesta; l'ufficio
    riceve un messaggio."""
    for u in [autore, *flusso.ufficio(richiesta.azienda, "personale.change_richiestamodifica")]:
        chatter.segui(richiesta, u)
    chatter.scrivi(richiesta, autore, f"Nuova richiesta di modifica dei dati: {_cosa(richiesta)}.", tipo="messaggio")


def richiesta_modifica_decisa(richiesta, autore, testo):
    """Il dipendente riceve l'esito nei messaggi della richiesta (anche se la richiesta è di prima che la seguisse)."""
    utente = richiesta.dipendente.utente
    if utente is not None:
        chatter.segui(richiesta, utente)
    chatter.scrivi(richiesta, autore, f"{testo} L'esito è anche in «Il mio profilo», sotto «I miei dati».",
                   tipo="messaggio")


def timbratura_eliminata(sender, instance, origin=None, **kwargs):
    """Chi elimina una timbratura lascia nei messaggi della scheda del dipendente che cosa c'era, chi e quando."""
    if not eliminato_da_solo(instance, origin):
        return
    from .models import Dipendente
    dipendente = Dipendente.objects.filter(pk=instance.dipendente_id).first()
    if dipendente is None:
        return
    da = instance.get_fonte_display()
    nota = f", nota «{instance.nota}»" if instance.nota else ""
    chatter.scrivi(dipendente, registro.utente_corrente(),
                   f"Timbratura eliminata: {instance.get_verso_display().lower()} del "
                   f"{chatter.testo_campo(instance, 'il')} ({da}{nota}).", tipo="sistema")
