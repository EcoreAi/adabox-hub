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


# ---------- suggerimenti al momento giusto ----------

TESTI_SUGGERIMENTI = {
    "grafico": "Ti servirà ancora? Salvalo con la stella qui sopra: lo ritrovi nei Preferiti, con i dati del giorno.",
    "dashboard": "Per vederlo appena entri, mettilo in dashboard con «Salva in Analisi».",
    "fonti": "Premi «fonti lette» per vedere da quali dati viene ogni numero.",
    "area": "Lavori spesso sullo stesso argomento? Raccogli le chat in un'area di lavoro, con le sue istruzioni e i suoi file.",
}
CHAT_PER_L_AREA = 3


def _ultima_risposta(request, conversazione_id):
    from .models import MessaggioChat
    gia = getattr(request, "_ai_ultime_risposte", None)
    if gia is None:
        gia = request._ai_ultime_risposte = {}
    if conversazione_id not in gia:
        gia[conversazione_id] = MessaggioChat.objects.filter(conversazione_id=conversazione_id, ruolo=MessaggioChat.ASSISTENTE) \
            .order_by("-pk").values_list("pk", flat=True).first()
    return gia[conversazione_id]


def _nella_chat(request):
    """La pagina della chat, o il flusso di una risposta chiesto dalla chat (lo stesso flusso serve «Chiedi ad Ada» nelle
    pagine delle app, dove «Ho capito» ricaricherebbe la pagina con ciò che si stava scrivendo)."""
    from urllib.parse import urlsplit
    match = getattr(request, "resolver_match", None)
    if match is None:
        return False
    if match.view_name in ("ai:chat", "ai:conversazione", "ai:progetto"):
        return True
    if match.view_name == "ai:flusso":
        da = urlsplit(request.META.get("HTTP_REFERER", "")).path
        return da.startswith((reverse("ai:chat"), reverse("ai:progetto", args=[0])[:-2]))
    return False


def suggerimento(request, m):
    """Il suggerimento da mostrare sotto la risposta `m`, o None: una volta sola per chiave, solo sull'ultima risposta
    di una chat della persona, al massimo uno per volta (grafico, poi fonti, poi area)."""
    utente = getattr(request, "user", None)
    if utente is None or not utente.is_authenticated or getattr(m, "ruolo", "") != "assistente" or not m.turno_id:
        return None
    visti = set(stato(utente).suggerimenti_visti or [])
    if visti >= set(SUGGERIMENTI) or not _nella_chat(request) or m.conversazione.utente_id != utente.pk:
        return None
    if _ultima_risposta(request, m.conversazione_id) != m.pk:
        return None
    from . import funzioni
    from .models import Artifact, Conversazione
    if "grafico" not in visti and funzioni.attiva("grafici") and Artifact.objects.filter(turno_id=m.turno_id).exists():
        from .giro import con_analisi
        extra = TESTI_SUGGERIMENTI["dashboard"] if con_analisi(utente) else ""
        return {"chiave": "grafico", "testo": TESTI_SUGGERIMENTI["grafico"], "extra": extra, "link": ""}
    if "fonti" not in visti and (m.turno.provenienza or {}).get("fonti"):
        return {"chiave": "fonti", "testo": TESTI_SUGGERIMENTI["fonti"], "extra": "", "link": ""}
    if "area" not in visti and funzioni.attiva("aree_di_lavoro") and utente.has_perm("ai.add_progettochat"):
        from django.db.models import Q
        fuori = Conversazione.objects.filter(Q(progetto__isnull=True) | Q(progetto__personale=True), utente=utente).count()
        if fuori >= CHAT_PER_L_AREA:
            return {"chiave": "area", "testo": TESTI_SUGGERIMENTI["area"], "extra": "", "link": _url("ai:progetti_nuovo")}
    return None


def segna_visto(utente, chiave):
    s = stato(utente)
    if chiave in SUGGERIMENTI and chiave not in (s.suggerimenti_visti or []):
        s.suggerimenti_visti = [*(s.suggerimenti_visti or []), chiave]
        s.save(update_fields=["suggerimenti_visti"])
