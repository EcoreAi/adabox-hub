"""Entrata e uscita dei visitatori, avviso a chi li riceve, chiusura d'ufficio e conservazione limitata."""
from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone

from core import chatter, parametri

from .models import Visita

GIORNI_DI_PARTENZA = 365
CHIUSA_D_UFFICIO = "Visita chiusa d'ufficio: il visitatore non risultava uscito a fine giornata."


def presenti(azienda):
    return Visita.objects.filter(azienda=azienda, entrata__isnull=False, uscita__isnull=True).select_related("ospite").order_by("entrata")


def attese_oggi(azienda):
    oggi = timezone.localdate()
    return Visita.objects.filter(azienda=azienda, entrata__isnull=True, prevista_il__date=oggi).select_related("ospite")


def responsabili(azienda):
    """Chi sta in reception nell'azienda: può modificare le visite (livello «Lavoro» o «Responsabile»; non l'utente del
    tablet, che ha «Solo chiosco»), esterni esclusi. Riceve l'arrivo dei visitatori che sul tablet non scelgono chi
    incontrano."""
    return (get_user_model().objects.with_perm("reception.change_visita", include_superusers=False,
                                               backend="django.contrib.auth.backends.ModelBackend")
            .filter(profilo__aziende=azienda).exclude(profilo__esterno=True))


def entra(azienda, nome, societa="", ospite=None, motivo="", email="", telefono="", registrata_da=None, privacy=False):
    """Il visitatore si registra sul tablet: si usa la visita attesa di oggi con lo stesso nome (o email), altrimenti
    una nuova. `privacy`: ha accettato l'informativa (solo il tablet la mostra). Chi lo riceve è avvisato; senza chi lo
    riceve, chi sta in reception (vedi responsabili). `v.avvisati` dice chi ha ricevuto il messaggio: vuoto, nessuno."""
    nome = " ".join(nome.split())
    attesa = attese_oggi(azienda).filter(Q(nome__iexact=nome) | (Q(email__iexact=email) if email else Q(pk=None))).first()
    v = attesa or Visita(azienda=azienda, nome=nome)
    v.societa = societa or v.societa
    v.ospite = ospite or v.ospite
    v.motivo = motivo or v.motivo
    v.email, v.telefono = email or v.email, telefono or v.telefono
    v.privacy, v.entrata = v.privacy or privacy, timezone.now()
    v.save()
    v.avvisati = _annuncia(v, registrata_da, dal_tablet=True)
    return v


def segna_entrata(visita, utente=None):
    """L'entrata segnata dalla scheda o da Ada: proprio questa visita, senza cercarne altre per nome, e senza toccare
    l'informativa, che il visitatore accetta solo sul tablet. Chi lo riceve è avvisato come dal tablet."""
    if visita.entrata is None:
        visita.entrata = timezone.now()
        visita.save(update_fields=["entrata"])
        _annuncia(visita, utente, dal_tablet=False)
    return visita


def _annuncia(v, autore, dal_tablet):
    """Chi lo riceve segue la visita e riceve il messaggio d'arrivo: per email e, se c'è Discuss, nella posta in arrivo.
    Dal tablet, senza chi lo riceve, il messaggio va a chi sta in reception (e a chi segue già la visita, per
    esempio chi l'ha registrata). Dalla scheda, senza chi lo riceve, nessun avviso: l'entrata la segna la reception.
    [chi riceve il messaggio]"""
    testo = f"{v} è arrivato in reception" + (f" per: {v.motivo}" if v.motivo else "") + "."
    if v.ospite_id:
        chatter.segui(v, v.ospite)
    elif dal_tablet:
        for u in responsabili(v.azienda):
            chatter.segui(v, u)
        testo += " Non ha indicato chi incontra."
    avvisati = [] if not (v.ospite_id or dal_tablet) else [
        u for u in chatter.follower_di(v).filter(is_active=True) if autore is None or u.pk != autore.pk]
    if not v.ospite_id and not avvisati:
        chatter.scrivi(v, autore, "Entrato in reception.", tipo="sistema")
        return []
    chatter.scrivi(v, autore, testo)
    return avvisati


def esce(visita, utente=None):
    if visita.uscita is None and visita.entrata is not None:
        visita.uscita = timezone.now()
        visita.save(update_fields=["uscita"])
        chatter.scrivi(visita, utente, "Uscito.", tipo="sistema")
    return visita


def giorni_conservazione(azienda):
    """I «Giorni di conservazione delle visite» dell'azienda. La pagina delle impostazioni accetta da 1 a 3650 (min e max
    nel manifest); un valore mancante, zero o negativo scritto da altre parti (o salvato prima) vale 365: un numero
    negativo sposterebbe il limite nel futuro."""
    giorni = parametri.leggi("reception.giorni_conservazione", azienda)
    return giorni if isinstance(giorni, int) and giorni >= 1 else GIORNI_DI_PARTENZA


def informativa(azienda):
    """Il testo dell'informativa per il tablet, con {giorni} al posto del numero dei giorni di conservazione."""
    testo = parametri.leggi("reception.informativa", azienda) or ""
    return testo.replace("{giorni}", str(giorni_conservazione(azienda)))


def chiudi_rimaste_aperte():
    """Le visite entrate in un giorno passato e mai uscite si chiudono d'ufficio: «Uscito alle» alla fine del giorno di
    entrata, nell'ora locale, e un messaggio nella visita. Quelle entrate oggi restano aperte. Restituisce quante."""
    inizio_oggi = timezone.make_aware(datetime.combine(timezone.localdate(), time.min))
    aperte = list(Visita.objects.filter(entrata__lt=inizio_oggi, uscita__isnull=True))
    for v in aperte:
        giorno_dopo = timezone.localtime(v.entrata).date() + timedelta(days=1)
        v.uscita = timezone.make_aware(datetime.combine(giorno_dopo, time.min)) - timedelta(microseconds=1)
        v.save(update_fields=["uscita"])
        chatter.scrivi(v, None, CHIUSA_D_UFFICIO, tipo="sistema")
    return len(aperte)


def cancella_vecchie():
    """Lavoro pianificato di ogni notte: prima chiude d'ufficio le visite rimaste aperte nei giorni passati
    (chiudi_rimaste_aperte), poi cancella le visite oltre il tempo di conservazione dell'azienda, contato da «Registrata
    il», se il visitatore è uscito o non è mai entrato. Restituisce quante ne ha cancellate."""
    from core.models import Azienda
    chiudi_rimaste_aperte()
    cancellate = 0
    for azienda in Azienda.objects.all():
        try:
            limite = timezone.now() - timedelta(days=giorni_conservazione(azienda))
        except OverflowError:                       # più giorni di quanti ne conti il calendario: niente da cancellare
            continue
        n, _ = Visita.objects.filter(azienda=azienda, creato__lt=limite).filter(Q(uscita__isnull=False) | Q(entrata__isnull=True)).delete()
        cancellate += n
    return cancellate
