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


# ---------- primi passi ----------

from dataclasses import dataclass  # noqa: E402

from django.urls import NoReverseMatch  # noqa: E402


@dataclass(frozen=True)
class Passo:
    chiave: str
    titolo: str
    fatto: bool
    url: str
    azione: str = ""            # "campo": mette il fuoco sul campo della chat


def _url(nome):
    try:
        return reverse(nome)
    except NoReverseMatch:
        return ""


def con_memoria(utente):
    """I ricordi arrivano ad Ada solo con la funzione «memoria»; scriverli chiede il permesso."""
    from . import funzioni
    return funzioni.attiva("memoria") and utente.has_perm("ai.add_memoriautente")


def primi_passi(request, s):
    """I passi che la persona può fare, ognuno spuntato dai dati (non da un clic)."""
    from django.apps import apps

    from core.registry import modules

    from . import funzioni
    from .models import Artifact, MemoriaUtente, ProgettoChat
    utente = request.user
    passi = [Passo("domanda", "Fai la prima domanda", ha_risposte(utente), "#", "campo")]
    if funzioni.attiva("grafici"):
        passi.append(Passo("stella", "Salva un grafico con la stella", Artifact.objects.filter(utente=utente, salvato=True).exists(),
                           "/guida/ai/#salvare-un-grafico"))
        if (apps.is_installed("grafici") and utente.has_perm("grafici.add_grafico")
                and "grafici" in {a["slug"] for a in modules.app_visibili(utente)}):
            from grafici.models import Grafico
            passi.append(Passo("dashboard", "Metti un grafico in dashboard", Grafico.objects.filter(utente=utente).exists(),
                               "/guida/ai/#metterlo-in-dashboard"))
    if funzioni.attiva("aree_di_lavoro") and utente.has_perm("ai.add_progettochat"):
        passi.append(Passo("area", "Crea la tua area di lavoro", ProgettoChat.objects.filter(utente=utente, personale=False).exists(),
                           _url("ai:progetti_nuovo")))
    memoria = con_memoria(utente)
    fatte = s.preferenze_fatte is not None or (memoria and MemoriaUtente.objects.filter(utente=utente).exists())
    passi.append(Passo("preferenze", "Le tue preferenze" if memoria else "Le tue impostazioni", fatte, _url("ai:preferenze")))
    return passi


def lista_visibile(s, passi):
    """No se nascosta. Con tutto fatto si vede una volta («Hai finito i primi passi»), dalla volta dopo no."""
    if s.primi_passi_nascosti:
        return False
    if passi and all(p.fatto for p in passi):
        if s.primi_passi_finiti is not None:
            return False
        s.primi_passi_finiti = timezone.now()
        s.save(update_fields=["primi_passi_finiti"])
    return True
