"""Quando il connettore risponde e a chi: indirizzi pubblici dell'istanza, interruttori, chi può collegarsi.

Gli indirizzi vengono da SITO_URL e non dalla richiesta: l'emittente e la risorsa devono essere sempre gli stessi,
anche dietro un proxy, perché le chat li confrontano carattere per carattere."""
from django.conf import settings

AMBITO = "adabox:leggi"
PERMESSO = "connettore_ai.add_chatcollegata"


def base():
    return settings.SITO_URL.rstrip("/")


def emittente():
    """L'identificativo del server di autorizzazione: l'origine dell'istanza, senza percorso."""
    return base()


def risorsa():
    """L'indirizzo del server MCP, quello che l'utente incolla nella chat e a cui sono legati i token."""
    return base() + "/mcp"


def metadati_risorsa():
    return base() + "/.well-known/oauth-protected-resource/mcp"


def stessa_risorsa(valore):
    """`resource` può arrivare con o senza barra finale e con maiuscole nell'host: è la stessa risorsa."""
    schema, _, resto = str(valore or "").partition("://")
    host, barra, percorso = resto.partition("/")
    return f"{schema.lower()}://{host.lower()}{barra}{percorso}".rstrip("/") == risorsa()


def spento():
    """Modulo disattivato o fuori licenza, o assistente senza licenza valida: il connettore non esiste (404)."""
    from ai import licenza
    from core.registry.modules import disattivati
    return bool({"connettore_ai", "ai"} & disattivati()) or not licenza.attuale().valida


def global_admin(utente, azienda=None):
    """Ciò che vale per tutta l'istanza (programmi e indirizzi ammessi, credenziali per Gemini Enterprise) lo cambia solo
    il Global Admin: non l'Admin né il Responsabile di una sola azienda. Condizione delle voci di menu e della guida."""
    return bool(utente and utente.is_authenticated and utente.is_superuser)


def attivo_per(azienda):
    from core import parametri
    return azienda is not None and azienda.attiva and bool(parametri.leggi("connettore_ai.attivo", azienda))


def puo_collegare(utente):
    from core.middleware import esterno
    return bool(utente and utente.is_authenticated and utente.is_active and not esterno(utente) and utente.has_perm(PERMESSO))


def aziende_collegabili(utente):
    """Le aziende della persona che hanno acceso il connettore."""
    from core import azienda
    if not puo_collegare(utente):
        return []
    return [a for a in azienda.consentite(utente) if attivo_per(a)]


def ammesso(collegamento):
    """La persona potrebbe creare adesso questo collegamento: utente attivo e interno, con il permesso, nell'azienda,
    che è attiva e ha acceso il connettore."""
    return any(a.pk == collegamento.azienda_id for a in aziende_collegabili(collegamento.utente))


def controlla(collegamento):
    """A ogni chiamata: il token non congela né la persona né l'azienda né gli interruttori.
    True se il collegamento vale adesso. Uno che la persona non potrebbe più creare si revoca qui, alla prima
    richiesta che arriva: non riprende se la condizione torna, serve un consenso nuovo. Il modulo spento o la licenza
    scaduta da soli non revocano: valgono per tutta l'istanza, e intanto il connettore non risponde."""
    if not collegamento.attivo:
        return False
    if not ammesso(collegamento):
        collegamento.revoca()
        return False
    return not spento()


# ---------- revoca dei collegamenti non più ammessi ----------

def revoca_tutti(collegamenti, da=None):
    """Revoca insieme i collegamenti ancora attivi del queryset: nessun loro token vale più. Quanti ne ha revocati."""
    from django.utils import timezone

    from .models import ChatCollegata, Token
    ids = list(collegamenti.filter(revocato__isnull=True).values_list("pk", flat=True))
    if ids:
        ChatCollegata.objects.filter(pk__in=ids).update(revocato=timezone.now(), revocato_da=da)
        Token.objects.filter(collegamento_id__in=ids).delete()
    return len(ids)


def revoca_non_ammessi(collegamenti=None):
    """Revoca i collegamenti attivi (tutti, o quelli del queryset) che la persona non potrebbe più creare, anche con il
    modulo spento o la licenza scaduta. Quanti ne ha revocati."""
    from .models import ChatCollegata
    attivi = (ChatCollegata.objects.all() if collegamenti is None else collegamenti).filter(revocato__isnull=True)
    collegabili, fuori = {}, []
    for c in attivi.select_related("utente"):
        if c.utente_id not in collegabili:
            collegabili[c.utente_id] = {a.pk for a in aziende_collegabili(c.utente)}
        if c.azienda_id not in collegabili[c.utente_id]:
            fuori.append(c.pk)
    return revoca_tutti(ChatCollegata.objects.filter(pk__in=fuori)) if fuori else 0


def impostazione_cambiata(sender, instance, **kwargs):
    """«Le persone di questa azienda possono collegare…» salvata o tolta: se adesso è spenta, i collegamenti
    dell'azienda si revocano subito. Una voce senza azienda (globale) vale per tutte quelle che non hanno la loro."""
    if kwargs.get("raw") or instance.chiave != "connettore_ai.attivo":
        return
    from .models import ChatCollegata
    collegamenti = ChatCollegata.objects.all()
    if instance.azienda_id is not None:
        collegamenti = collegamenti.filter(azienda_id=instance.azienda_id)
    revoca_non_ammessi(collegamenti)


def utente_salvato(sender, instance, **kwargs):
    """Un utente disattivato perde subito tutti i suoi collegamenti, in tutte le aziende."""
    if kwargs.get("raw") or instance.is_active or instance.pk is None:
        return
    from .models import ChatCollegata
    revoca_tutti(ChatCollegata.objects.filter(utente_id=instance.pk))
