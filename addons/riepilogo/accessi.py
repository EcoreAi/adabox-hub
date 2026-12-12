"""Quando il riepilogo si apre da solo e da quando contano le novità: tutto parte dalle sue aperture, non dal login.
Si apre da solo alla prima pagina del giorno, se oggi non è ancora stato aperto e l'utente lo vuole; le novità di
«Dall'ultima apertura» contano dall'ultima volta che l'ha aperto in un giorno precedente."""
from django.utils import timezone

from .models import Preferenza

CHIAVE_SESSIONE = "riepilogo_visto"          # il giorno (aaaa-mm-gg) in cui la sessione sa già che non va aperto


def di(utente):
    return Preferenza.objects.get_or_create(utente=utente)[0]


def apri(request, p, adesso=None):
    """Il riepilogo si apre: dall'icona, da solo o come pagina, non con «Aggiorna». La prima apertura di un giorno
    sposta l'inizio delle novità all'ultima apertura dei giorni prima; le altre dello stesso giorno lo lasciano dov'è."""
    adesso = adesso or timezone.now()
    if p.aperto_il is None or timezone.localdate(p.aperto_il) < timezone.localdate(adesso):
        p.apertura_precedente = p.aperto_il
    p.aperto_il = adesso
    p.save(update_fields=["apertura_precedente", "aperto_il"])
    if hasattr(request, "session"):
        request.session[CHIAVE_SESSIONE] = timezone.localdate(adesso).isoformat()


def da_aprire(request):
    """True alla prima pagina del giorno, se il riepilogo oggi non è ancora stato aperto e l'utente lo vuole da solo.
    Anche per chi resta collegato da ieri; non per chi esce e rientra nello stesso giorno. Saputo che oggi non va
    aperto, la sessione lo ricorda fino a domani: le altre pagine non rileggono la preferenza."""
    sessione = getattr(request, "session", None)
    if sessione is None or not getattr(request.user, "is_authenticated", False):
        return False
    oggi = timezone.localdate().isoformat()
    if sessione.get(CHIAVE_SESSIONE) == oggi:
        return False
    p = Preferenza.objects.filter(utente=request.user).only("mostra_al_login", "aperto_il").first()
    if p is not None and (not p.mostra_al_login or (p.aperto_il and timezone.localdate(p.aperto_il).isoformat() == oggi)):
        sessione[CHIAVE_SESSIONE] = oggi
        return False
    return True
