"""Invio, approvazione, rifiuto e rimborso delle note spese, con avvisi nel chatter."""
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.utils import timezone

from core import chatter

from .models import NotaSpese, euro

DA_SOLO = "L'ha segnata rimborsata il dipendente della nota, perché nessun altro poteva farlo."


def gestore(utente):
    return utente.is_superuser or utente.has_perm("spese.vedi_tutte_note")


def decide(utente):
    """Ha il livello per decidere le note: «Responsabile» delle Note spese, o almeno «Lavoro» (add_notaspese). Con
    «Sola lettura» il responsabile di un collaboratore vede le sue note ma non le decide."""
    return gestore(utente) or utente.has_perm("spese.add_notaspese")


def puo_decidere(utente, nota):
    return gestore(utente) or (utente.has_perm("spese.add_notaspese") and utente in nota.dipendente.approvatori())


def da_approvare(utente, note):
    """Delle note che `utente` vede, quelle «Da approvare» che può decidere lui, per i conteggi della Dashboard e del
    riepilogo: nessuna con «Sola lettura», mai le proprie; senza «Responsabile» quelle dei collaboratori di cui è il
    responsabile nella scheda o, se la scheda non ne ha uno, nel reparto (come Dipendente.approvatori)."""
    note = note.filter(stato=NotaSpese.INVIATA).exclude(dipendente__utente=utente)
    if not decide(utente):
        return note.none()
    if gestore(utente):
        return note
    return note.filter(Q(dipendente__responsabile__utente=utente)
                       | Q(dipendente__responsabile__isnull=True, dipendente__reparto__responsabile__utente=utente))


def altri_gestori(azienda, utente):
    """Gli altri utenti attivi, non esterni, con accesso all'azienda, che vedono e rimborsano le note di tutti o sono
    superutenti."""
    return (get_user_model().objects.with_perm("spese.vedi_tutte_note", include_superusers=True,
                                               backend="django.contrib.auth.backends.ModelBackend")
            .filter(profilo__aziende=azienda).exclude(profilo__esterno=True).exclude(pk=utente.pk))


def puo_rimborsare(utente, nota):
    """Rimborsa chi ha «Responsabile» delle Note spese (o l'accesso tecnico completo); le proprie note solo se nessun
    altro nell'azienda può farlo."""
    if not gestore(utente):
        return False
    if nota.dipendente.utente_id == utente.pk:
        return not altri_gestori(nota.azienda, utente).exists()
    return True


def controlla(nota):
    errori = []
    righe = list(nota.righe.select_related("categoria"))
    if not righe:
        errori.append("La nota non ha spese.")
    for r in righe:
        if r.categoria.ricevuta_obbligatoria and not r.ricevuta:
            errori.append(f"Manca la ricevuta di «{r}».")
    return errori


def invia(nota, utente):
    if nota.stato not in (NotaSpese.BOZZA, NotaSpese.RIFIUTATA):
        raise ValidationError("La nota è già stata inviata.")
    errori = controlla(nota)
    if errori:
        raise ValidationError(errori)
    nota.ricalcola()
    nota.stato, nota.inviata_il = NotaSpese.INVIATA, timezone.now()
    nota.decisa_da, nota.nota_decisione = None, ""             # una decisione di prima non vale per il nuovo invio
    nota.save(update_fields=["stato", "inviata_il", "decisa_da", "nota_decisione"])
    for u in [nota.dipendente.utente, *nota.dipendente.approvatori()]:
        if u is not None:
            chatter.segui(nota, u)
    chatter.scrivi(nota, utente, f"Nota spese inviata per l'approvazione: {euro(nota.totale)}.", tipo="messaggio")


def decidi(nota, utente, approvata, motivo=""):
    if nota.stato != NotaSpese.INVIATA:
        raise ValidationError("La nota non è da approvare.")
    if not puo_decidere(utente, nota) or (nota.dipendente.utente_id == utente.pk and not utente.is_superuser):
        raise PermissionDenied
    nota.stato = NotaSpese.APPROVATA if approvata else NotaSpese.RIFIUTATA
    nota.decisa_da, nota.nota_decisione = utente, motivo[:250]
    nota.save(update_fields=["stato", "decisa_da", "nota_decisione"])
    chatter.scrivi(nota, utente, ("Nota spese approvata: sarà rimborsata." if approvata else "Nota spese rifiutata.")
                   + (f" {motivo}" if motivo else ""), tipo="messaggio")


def riapri(nota, utente):
    """Riporta in bozza una nota rifiutata: chi l'ha rifiutata e il motivo non valgono più (restano nei messaggi)."""
    if nota.stato != NotaSpese.RIFIUTATA:
        raise ValidationError("Si riporta in bozza solo una nota rifiutata.")
    nota.stato, nota.decisa_da, nota.nota_decisione = NotaSpese.BOZZA, None, ""
    nota.save(update_fields=["stato", "decisa_da", "nota_decisione"])


def rimborsa(nota, utente, data=None):
    """Segna la nota rimborsata alla data `data` (oggi se manca). `rimborso_registrato_il` dice quando lo si è fatto:
    il riepilogo del dipendente guarda quello, non la data del rimborso, che può essere passata o futura."""
    if nota.stato != NotaSpese.APPROVATA:
        raise ValidationError("Si rimborsa solo una nota approvata.")
    if not puo_rimborsare(utente, nota):
        raise PermissionDenied
    nota.stato, nota.rimborsata_il = NotaSpese.RIMBORSATA, data or timezone.localdate()
    nota.rimborso_registrato_il = timezone.now()
    nota.save(update_fields=["stato", "rimborsata_il", "rimborso_registrato_il"])
    da_solo = f" {DA_SOLO}" if nota.dipendente.utente_id == utente.pk else ""
    chatter.scrivi(nota, utente, f"Rimborsati {euro(nota.totale)} il {nota.rimborsata_il:%d/%m/%Y}.{da_solo}",
                   tipo="messaggio")
