"""Richiesta, approvazione e rifiuto delle assenze, con avvisi nel chatter (e in Discuss, se c'è)."""
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.utils import timezone

from core import chatter

from . import saldi
from .models import Assenza

DA_SOLO = "L'ha decisa chi l'ha chiesta, perché nessun altro poteva farlo."


def gestore(utente):
    return utente.is_superuser or utente.has_perm("personale.vedi_tutte_assenze")


def decide(utente):
    """Ha il livello per decidere le richieste: chi gestisce il personale, o almeno il livello «Lavoro» del Personale
    (add_assenza). Con «Sola lettura» il responsabile di un collaboratore vede le sue richieste ma non le decide."""
    return gestore(utente) or utente.has_perm("personale.add_assenza")


def altri_gestori(azienda, utente):
    """Gli altri utenti attivi, non esterni, con accesso all'azienda, che vedono e approvano le assenze di tutti o sono
    superutenti."""
    return (get_user_model().objects.with_perm("personale.vedi_tutte_assenze", include_superusers=True,
                                               backend="django.contrib.auth.backends.ModelBackend")
            .filter(profilo__aziende=azienda).exclude(profilo__esterno=True).exclude(pk=utente.pk))


def ufficio(azienda, permesso="personale.vedi_tutte_assenze"):
    """L'ufficio del personale dell'azienda, per gli avvisi: gli utenti attivi, non esterni, con accesso all'azienda e
    con `permesso` dato dal ruolo. Se non ce n'è nessuno, i superutenti attivi dell'azienda: solo loro possono agire."""
    utenti = get_user_model().objects.filter(profilo__aziende=azienda, is_active=True).exclude(profilo__esterno=True)
    con_permesso = utenti.filter(pk__in=get_user_model().objects.with_perm(
        permesso, include_superusers=False, backend="django.contrib.auth.backends.ModelBackend"))
    return list(con_permesso) or list(utenti.filter(is_superuser=True))


def senza_approvatori(dipendente):
    """Nessun responsabile (nella scheda o nel reparto) può decidere le sue richieste: utente non collegato, non attivo
    o con il solo livello «Sola lettura». Allora le richieste le segue e le decide l'ufficio del personale."""
    return not any(u.is_active and decide(u) for u in dipendente.approvatori())


def nessun_altro_decide(assenza, utente):
    """Vero se la richiesta non la può decidere nessuno tranne `utente`: né il responsabile nella scheda o nel reparto
    né un altro che gestisce il personale nell'azienda."""
    if any(u.pk != utente.pk and u.is_active and decide(u) for u in assenza.dipendente.approvatori()):
        return False
    return not altri_gestori(assenza.azienda, utente).exists()


def puo_decidere(utente, assenza):
    """Chi gestisce il personale decide le richieste di tutti, ma le proprie solo se nessun altro può farlo; il
    responsabile nella scheda o nel reparto decide quelle dei suoi collaboratori, con almeno il livello «Lavoro»."""
    if assenza.dipendente.utente_id == utente.pk:
        return gestore(utente) and nessun_altro_decide(assenza, utente)
    if gestore(utente):
        return True
    return utente.has_perm("personale.add_assenza") and utente in assenza.dipendente.approvatori()


def da_decidere(utente, richieste):
    """Delle richieste in attesa che una pagina conta «da approvare», quelle che `utente` può decidere, come
    puo_decidere: nessuna con «Sola lettura»; chi non gestisce il personale solo quelle di cui è il responsabile nella
    scheda o, se lì manca, nel reparto; le proprie solo se nessun altro può deciderle. Dashboard, riepilogo e Le mie
    assenze contano così le stesse richieste."""
    if not decide(utente):
        return richieste.none()
    if not gestore(utente):
        return (richieste.filter(Q(dipendente__responsabile__utente=utente)
                                 | Q(dipendente__responsabile__isnull=True, dipendente__reparto__responsabile__utente=utente))
                .exclude(dipendente__utente=utente))
    propria = richieste.filter(dipendente__utente=utente).select_related("dipendente", "azienda").first()
    if propria is not None and not puo_decidere(utente, propria):
        return richieste.exclude(dipendente__utente=utente)
    return richieste


def richiesta_inviata(assenza, utente):
    """Il dipendente e chi approva seguono la richiesta; chi approva riceve un messaggio. Se nessun responsabile può
    deciderla, la seguono (e ricevono il messaggio) gli utenti dell'ufficio del personale dell'azienda."""
    approvatori = assenza.dipendente.approvatori()
    if senza_approvatori(assenza.dipendente):
        approvatori = [*approvatori, *ufficio(assenza.azienda)]
    for u in [assenza.dipendente.utente, *approvatori]:
        if u is not None:
            chatter.segui(assenza, u)
    avviso = ""
    if assenza.tipo.saldo:
        residuo = saldi.saldo(assenza.dipendente, assenza.dal.year)[assenza.tipo.saldo]
        avviso = f" Residuo dopo la richiesta: {residuo['residue']} {residuo['unita']}."
        if residuo["residue"] < 0:
            avviso += " Attenzione: il saldo va in negativo."
    chatter.scrivi(assenza, utente, f"Nuova richiesta: {assenza}.{avviso}", tipo="messaggio")


def decidi(assenza, utente, approvata, nota=""):
    if assenza.stato != Assenza.RICHIESTA:
        raise ValidationError("La richiesta è già stata decisa.")
    if not puo_decidere(utente, assenza):
        raise PermissionDenied
    assenza.stato = Assenza.APPROVATA if approvata else Assenza.RIFIUTATA
    assenza.decisa_da, assenza.decisa_il, assenza.nota_decisione = utente, timezone.now(), nota[:250]
    assenza.save(update_fields=["stato", "decisa_da", "decisa_il", "nota_decisione"])
    esito = "approvata" if approvata else "rifiutata"
    da_solo = f" {DA_SOLO}" if assenza.dipendente.utente_id == utente.pk else ""
    chatter.scrivi(assenza, utente, f"Richiesta {esito}.{da_solo}" + (f" {nota}" if nota else ""), tipo="messaggio")


def _gia_iniziata(assenza):
    return assenza.stato == Assenza.APPROVATA and assenza.dal <= timezone.localdate()


def puo_annullare(utente, assenza):
    """«Annulla»: chi gestisce il personale sempre; il dipendente una richiesta in attesa, o approvata finché non
    comincia."""
    if assenza.stato not in (Assenza.RICHIESTA, Assenza.APPROVATA):
        return False
    if gestore(utente):
        return True
    return assenza.dipendente.utente_id == utente.pk and not _gia_iniziata(assenza)


def annulla(assenza, utente):
    proprietario = assenza.dipendente.utente_id == utente.pk
    if not (proprietario or gestore(utente)):
        raise PermissionDenied
    if _gia_iniziata(assenza) and not gestore(utente):
        raise ValidationError("Un'assenza già iniziata la annulla solo l'ufficio del personale.")
    assenza.stato = Assenza.ANNULLATA
    assenza.save(update_fields=["stato"])
    chatter.scrivi(assenza, utente, "Richiesta annullata.", tipo="messaggio")
