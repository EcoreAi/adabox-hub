"""Strumenti dell'assistente per le Comunicazioni (chiave "ai" del manifest): cercare e leggere le conversazioni, sempre con
ciò che l'utente può già leggere, e scrivere un messaggio, che si propone all'utente e parte solo se conferma."""
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from ai.strumenti import ErroreStrumento, Strumento, registra

from . import servizi
from .models import Canale

MASSIMO_DA_LEGGERE = 100


def _voce(m):
    return {"quando": timezone.localtime(m.creato).strftime("%d/%m/%Y %H:%M"), "autore": m.nome_mittente,
            "testo": m.corpo or m.trascrizione or "(un allegato)", "url": reverse("discuss:canale", args=[m.canale_id]) + f"?a={m.pk}"}


def _persona(testo):
    testo = testo.strip().lstrip("@")
    utenti = get_user_model().objects.filter(is_active=True)
    u = utenti.filter(username__iexact=testo).first()
    if u is not None:
        return u
    parole = testo.split()
    trovati = [x for x in utenti.filter(first_name__icontains=parole[0]) if all(p.lower() in x.get_full_name().lower() for p in parole)] if parole else []
    return trovati[0] if len(trovati) == 1 else None


def _conversazione(contesto, dove, crea=True):
    """Un canale per nome (visibile all'utente) o il messaggio diretto con una persona. `crea=False` per chi legge
    soltanto: una lettura non deve aprire una conversazione nuova (e avvisarne l'altra persona)."""
    testo = str(dove or "").strip()
    if not testo:
        raise ErroreStrumento("Indica un canale o una persona.")
    if not testo.startswith("@"):
        nome = testo.lstrip("#").strip()
        canale = servizi.visibili(contesto.utente).exclude(tipo=Canale.DIRETTO).filter(Q(nome__iexact=nome), archiviato=False).first()
        if canale is not None:
            return canale
    persona = _persona(testo)
    if persona is None or persona.pk == contesto.utente.pk:
        raise ErroreStrumento(f"Non trovo il canale o la persona «{testo}».")
    canale = servizi.diretto([contesto.utente, persona], crea=crea)
    if canale is None:
        raise ErroreStrumento(f"Non hai ancora una conversazione con {persona.get_full_name() or persona.username}.")
    return canale


def cerca(contesto, testo):
    trovati = servizi.cerca(contesto.utente, testo)
    if not trovati:
        return "Nessun messaggio trovato."
    return [{**_voce(m), "dove": m.canale.titolo_per(contesto.utente)} for m in trovati]


def leggi(contesto, dove, quanti=30):
    canale = _conversazione(contesto, dove, crea=False)
    if not servizi.puo_vedere(contesto.utente, canale):
        raise ErroreStrumento("Non puoi leggere questa conversazione.")
    elenco = servizi.messaggi(canale)[-max(1, min(int(quanti or 30), MASSIMO_DA_LEGGERE)):]
    return {"conversazione": canale.titolo_per(contesto.utente),
            "messaggi": [_voce(m) for m in elenco if m.tipo == "normale" and not m.eliminato]}


def _destinazione(contesto, dove, testo):
    if not (testo or "").strip():
        raise ErroreStrumento("Il messaggio è vuoto.")
    canale = _conversazione(contesto, dove)
    if not servizi.puo_scrivere(contesto.utente, canale):
        raise ErroreStrumento(f"Non puoi scrivere in {canale.titolo_per(contesto.utente)}.")
    return canale


def _titolo_senza_aprire(contesto, dove, testo):
    """Il titolo della conversazione per l'anteprima, senza aprirla: una proposta in attesa non deve far comparire una
    conversazione vuota tra i messaggi diretti dell'altra persona (si apre solo all'invio)."""
    if not (testo or "").strip():
        raise ErroreStrumento("Il messaggio è vuoto.")
    try:
        canale = _conversazione(contesto, dove, crea=False)
    except ErroreStrumento:
        persona = _persona(str(dove or "").strip())
        if persona is None or persona.pk == contesto.utente.pk:
            raise
        if not contesto.utente.has_perm("discuss.add_messaggio"):
            raise ErroreStrumento(f"Non puoi scrivere a {persona.get_full_name() or persona.username}.")
        return persona.get_full_name() or persona.username
    if not servizi.puo_scrivere(contesto.utente, canale):
        raise ErroreStrumento(f"Non puoi scrivere in {canale.titolo_per(contesto.utente)}.")
    return canale.titolo_per(contesto.utente)


def anteprima_invia(contesto, dove, testo):
    from ai.proposte import per_la_scheda
    titolo = _titolo_senza_aprire(contesto, dove, testo)
    # tutto il messaggio che partirà (servizi.invia ne tiene 10.000 caratteri): prima se ne vedevano 1.000
    return {"titolo": f"Scrivi a {titolo}",
            "dettagli": [{"campo": "Messaggio", "dopo": per_la_scheda(testo.strip()[:10000], massimo=10000)}]}


def invia(contesto, dove, testo):
    canale = _destinazione(contesto, dove, testo)
    m = servizi.invia(canale, contesto.utente, testo, anteprime=False)     # testo scritto dal modello: niente anteprime
    return {"inviato": True, "url": reverse("discuss:canale", args=[canale.pk]) + f"?a={m.pk}"}


registra(Strumento(
    "comunicazioni_cerca", "Cerca nei messaggi delle Comunicazioni che l'utente può leggere: canali e messaggi diretti. Oltre alle "
                           "parole capisce da:nome, in:canale, ha:file, ha:link, fissato:si.",
    {"type": "object", "properties": {"testo": {"type": "string"}}, "required": ["testo"]}, cerca, permesso="discuss.view_canale", app="discuss"))
registra(Strumento(
    "comunicazioni_leggi", "Gli ultimi messaggi di un canale o del messaggio diretto con una persona, per riassumere o rispondere.",
    {"type": "object", "properties": {"dove": {"type": "string", "description": "#canale oppure @persona"},
                                      "quanti": {"type": "integer", "description": "quanti messaggi, massimo 100 (default 30)"}},
     "required": ["dove"]}, leggi, permesso="discuss.view_canale", app="discuss"))
registra(Strumento(
    "comunicazioni_scrivi", "Manda un messaggio a nome dell'utente in un canale o a una persona. Si propone all'utente, che conferma.",
    {"type": "object", "properties": {"dove": {"type": "string", "description": "#canale oppure @persona"}, "testo": {"type": "string"}},
     "required": ["dove", "testo"]}, invia, rischio="scrittura", concorrente=False, anteprima=anteprima_invia, permesso="discuss.add_messaggio", app="discuss"))


def notifiche(contesto, anche_lette=False, quanti=20):
    """Le notifiche delle Comunicazioni della persona, le più recenti prima. Leggerle con Ada non le segna come lette."""
    from django.utils import timezone

    from .models import Notifica
    qs = Notifica.objects.filter(utente=contesto.utente).select_related("autore")
    non_lette = qs.filter(letta=False).count()
    if not anche_lette:
        qs = qs.filter(letta=False)
    try:
        quanti = max(1, min(int(quanti), 50))
    except (TypeError, ValueError):
        quanti = 20
    return {"non_lette": non_lette, "notifiche": [
        {"tipo": n.get_tipo_display(), "titolo": n.titolo, "testo": n.testo[:300], "url": n.url,
         "da": (n.autore.get_full_name() or n.autore.username) if n.autore else "",
         "quando": timezone.localtime(n.creata).strftime("%d/%m/%Y %H:%M"), "letta": n.letta}
        for n in qs[:quanti]]}


registra(Strumento(
    "notifiche_leggi", "Le notifiche dell'utente nelle Comunicazioni (menzioni, messaggi diretti, risposte, attività, "
                       "condivisioni): per «che notifiche ho?». Di default solo le non lette.",
    {"type": "object", "properties": {"anche_lette": {"type": "boolean", "description": "anche quelle già lette"},
                                      "quanti": {"type": "integer", "description": "quante, massimo 50 (default 20)"}},
     "required": []}, notifiche, permesso="discuss.view_canale", app="discuss"))
