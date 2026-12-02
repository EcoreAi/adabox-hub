"""Avvisi e tracce del Personale nei messaggi dei record (core.chatter): la timbratura eliminata nella scheda del
dipendente. Le richieste di assenza sono in flusso.py, i contratti in contratti.py."""
from django.db import models

from core import chatter, registro


def eliminato_da_solo(instance, origin):
    """Vero se l'eliminazione è partita da questo record o da altri dello stesso modello, non in cascata da un altro
    (es. la scheda del dipendente)."""
    if origin is None:
        return True
    modello = type(origin) if isinstance(origin, models.Model) else getattr(origin, "model", None)
    return modello is type(instance)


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
