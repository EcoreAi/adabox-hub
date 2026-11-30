"""Il primo accesso guidato alla Chat AI: lo stato della persona (benvenuto, giro, primi passi, preferenze,
suggerimenti) e dove arriva al primo login. Ciò che si può ricavare dai dati (risposte, grafici salvati, aree,
ricordi) si ricava; si salva solo ciò che la persona ha chiuso o visto."""
from django.urls import reverse
from django.utils import timezone

from .models import PrimoAccesso, Turno

SUGGERIMENTI = ("grafico", "fonti", "area")


def ha_risposte(utente):
    return Turno.objects.filter(utente=utente, compito="chat", stato=Turno.COMPLETATO).exists()


def stato(utente):
    """La riga della persona, creata se manca. Chi ha già delle risposte in chat la trova tutta chiusa: il percorso è
    per chi comincia, non per chi usa la chat da prima."""
    try:
        return utente.primo_accesso_ai
    except PrimoAccesso.DoesNotExist:
        pass
    valori = {}
    if ha_risposte(utente):
        valori = {"benvenuto_chiuso": timezone.now(), "primi_passi_nascosti": True, "suggerimenti_visti": list(SUGGERIMENTI)}
    s, _ = PrimoAccesso.objects.get_or_create(utente=utente, defaults=valori)
    return s


def mostra_benvenuto(utente, s):
    """Il benvenuto nella chat vuota: finché la persona non lo chiude e non ha avuto la prima risposta."""
    if s.benvenuto_chiuso is not None:
        return False
    if ha_risposte(utente):
        s.benvenuto_chiuso = timezone.now()
        s.save(update_fields=["benvenuto_chiuso"])
        return False
    return True


def pagina(request):
    """Il primo login porta nella chat chi la può usare (hooks.pagina_primo_accesso)."""
    from core.registry import modules
    if not request.user.has_perm("ai.add_conversazione"):
        return None
    if "ai" not in {a["slug"] for a in modules.app_visibili(request.user)}:
        return None
    return reverse("ai:chat")
