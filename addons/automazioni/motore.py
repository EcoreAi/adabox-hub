"""Il motore delle regole. Gli eventi al salvataggio accodano un lavoro; quelli a tempo li controlla un lavoro ogni ora.

Tre garanzie: una regola non ne fa scattare altre (niente catene infinite), un evento a tempo agisce una volta sola per
record (Esecuzione.chiave), e un giro non manda più di MAX_PER_GIRO esecuzioni per regola: le altre aspettano il prossimo.
Le azioni sul record (email, attività, nota, assegna, campo, bottone) usano i permessi di chi ha salvato la regola per
ultimo, come se le facesse lui dalla scheda: se non può, l'azione salta e lo Storico dice perché."""
import hashlib
import json
import logging
from contextvars import ContextVar
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from time import monotonic

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError, transaction
from django.utils import timezone

from core import attivita, chatter, lavori, modelli_email
from core.generici import ct_di
from core.models import Messaggio, ModelloEmail, TipoAttivita
from core.registry.modules import disattivati

from . import catalogo, permessi
from .models import Esecuzione, Regola

log = logging.getLogger("automazioni")
MAX_PER_GIRO = 100
ORA_INIZIO = 8                      # le regole a tempo non urgenti partono dalle 8: nessun sollecito di notte
_in_azione = ContextVar("automazioni_in_azione", default=False)


class Saltata(Exception):
    """L'azione non si può fare su questo record (manca l'email, manca la persona): non è un guasto."""


# ---------- eventi al salvataggio

DURATA_CACHE = 10                   # secondi: una regola salvata vale in tutti i processi al più tardi dopo questo tempo
_attivi = {}                        # {azienda_id: (scade, codici)}, per processo


def _codici_attivi(azienda_id):
    """Gli eventi con almeno una regola accesa nell'azienda, in cache: gli eventi generici osservano molti modelli e un
    salvataggio qualsiasi non deve costare una query. La cache è del processo: chi salva una regola svuota la sua
    (dimentica_cache), gli altri processi (i worker del server) la rileggono dopo DURATA_CACHE secondi."""
    adesso = monotonic()
    voce = _attivi.get(azienda_id)
    if voce is None or voce[0] <= adesso:
        codici = set(Regola.objects.filter(azienda_id=azienda_id, attiva=True).values_list("evento", flat=True))
        _attivi[azienda_id] = voce = (adesso + DURATA_CACHE, codici)
    return voce[1]


def dimentica_cache(sender, instance, **kwargs):
    _attivi.pop(instance.azienda_id, None)


def _regole_attive(azienda_id, codici):
    attivi = _codici_attivi(azienda_id) & set(codici)
    return Regola.objects.filter(azienda_id=azienda_id, attiva=True, evento__in=attivi) if attivi else Regola.objects.none()


def prima_di_salvare(sender, instance, raw=False, **kwargs):
    if raw or _in_azione.get() or not instance.pk or not hasattr(instance, "azienda_id"):
        return
    eventi = catalogo.eventi_del_modello(sender)
    campi = sorted({c for e in eventi for c in e.osserva})
    if campi and _regole_attive(instance.azienda_id, [e.codice for e in eventi]).exists():
        instance._automazioni_prima = sender._base_manager.filter(pk=instance.pk).values(*campi).first() or {}


def dopo_il_salvataggio(sender, instance, created, raw=False, **kwargs):
    """Non deve mai impedire il salvataggio del record: un errore qui finisce nel log."""
    if raw or _in_azione.get() or not hasattr(instance, "azienda_id"):
        return
    try:
        eventi = {e.codice: e for e in catalogo.eventi_del_modello(sender)}
        regole = list(_regole_attive(instance.azienda_id, list(eventi))) if eventi else []
        if not regole or "automazioni" in disattivati():
            return
        prima = getattr(instance, "_automazioni_prima", {})
        for regola in regole:
            if eventi[regola.evento].scatta(prima, instance, created):
                lavori.accoda("automazioni.motore.esegui_evento", max_tentativi=1, azienda=instance.azienda,
                              regola_id=regola.pk, ct_id=ct_di(instance).pk, object_id=instance.pk)
    except Exception:
        log.exception("automazioni: valutazione di %s %s", sender.__name__, instance.pk)


def esegui_evento(regola_id, ct_id, object_id):
    regola = Regola.objects.filter(pk=regola_id, attiva=True).first()
    record = ContentType.objects.get_for_id(ct_id).model_class()._base_manager.filter(pk=object_id).first() if regola else None
    if regola is None or record is None:
        return "regola spenta"
    esecuzione = applica(regola, record)
    return esecuzione.get_esito_display() if esecuzione else "condizioni non vere"


# ---------- condizioni

def _numero(valore):
    try:
        return Decimal(str(valore).replace(",", "."))
    except InvalidOperation:
        return None


def vera(condizione, dominio, record):
    voce = dominio.condizioni.get(condizione.get("campo"))
    if voce is None:
        return False
    tipo, valore = voce[1], voce[2](record)
    op, atteso = condizione.get("op"), condizione.get("valore", "")
    if tipo == "sino":
        return bool(valore) == (op != "no")
    if tipo == "numero":
        a, b = _numero(valore), _numero(atteso)
        if a is None or b is None:
            return False
        return {"maggiore": a >= b, "minore": a <= b, "uguale": a == b}.get(op, False)
    if tipo == "scelta":
        return (str(valore) == str(atteso)) == (op != "diverso")
    testo, cercato = str(valore or "").lower(), str(atteso).lower()
    return {"contiene": cercato in testo, "non_contiene": cercato not in testo, "uguale": testo == cercato}.get(op, False)


def tutte_vere(regola, dominio, record):
    return all(vera(c, dominio, record) for c in regola.condizioni)


# ---------- azioni

def _richiesta(utente, azienda):
    """Una richiesta finta dell'utente nell'azienda della regola: le viste rispondono come se fosse lui a chiedere."""
    from types import SimpleNamespace
    return SimpleNamespace(user=utente, azienda=azienda, method="POST", POST={}, GET={}, META={}, session={},
                           _messages=_Messaggi())


def _chi_risponde(regola, record, modificare=False):
    """(richiesta finta, vista) di chi ha salvato la regola per ultimo, se lavora nell'azienda e vede il record dalla
    sua scheda (con `modificare`, anche se lo può modificare: una fattura emessa no). Altrimenti l'azione salta."""
    from core import azienda as aziende
    from core.viste import registry
    utente = regola.salvata_da
    if utente is None or not utente.is_active:
        raise Saltata("chi ha salvato la regola per ultimo non è più attivo: va salvata di nuovo")
    nome = catalogo._nome(utente)
    if regola.azienda_id not in {a.pk for a in aziende.consentite(utente)}:
        raise Saltata(f"{nome}, che ha salvato la regola per ultimo, non lavora più in questa azienda")
    finta = _richiesta(utente, regola.azienda)
    vista = registry.per_modello(type(record))
    if vista is None or not permessi.vede_record(vista, finta, record):
        raise Saltata(f"{nome}, che ha salvato la regola per ultimo, non può vedere questo record")
    if modificare and not vista.has_change_permission(finta, record):
        if vista.has_change_permission(finta):
            raise Saltata("questo record non si modifica più dalla sua scheda (per esempio una fattura emessa)")
        raise Saltata(f"{nome}, che ha salvato la regola per ultimo, non può modificare questo record")
    return finta, vista


def _riempi(testo, valori, regola):
    """Il testo con i {{ campi }} del record e quelli di ogni testo ({{ azienda }}, {{ marchio }}, {{ sito }}), come
    nelle email (modelli_email.componi)."""
    import theme
    sempre = {"azienda": str(regola.azienda), "marchio": theme.marchio(regola.azienda), "sito": settings.SITO_URL}
    return modelli_email.riempi(testo, {**sempre, **valori})


def _persona(azione, dominio, record):
    if azione.get("a") == "utente":
        return get_user_model().objects.filter(pk=azione.get("utente"), is_active=True).first()
    voce = dominio.interni.get(azione.get("a"))
    return voce[1](record) if voce else None


def _indirizzo(azione, dominio, record):
    a = azione.get("a")
    if a == "indirizzo":
        return azione.get("indirizzo", "")
    if a in dominio.esterni:
        return dominio.esterni[a][1](record) or ""
    persona = _persona(azione, dominio, record)
    return persona.email if persona else ""


def _email(azione, regola, dominio, record, valori, simula):
    _chi_risponde(regola, record)
    modello = ModelloEmail.objects.filter(azienda=regola.azienda, codice=azione.get("modello"), dominio=dominio.codice).first()
    if modello is None:
        raise Saltata("il modello dell'email non esiste più")
    indirizzo = _indirizzo(azione, dominio, record)
    if not indirizzo:
        raise Saltata("il destinatario non ha un indirizzo email")
    email = modelli_email.messaggio_da(modello.oggetto, modello.corpo, valori, regola.azienda, [indirizzo])
    if simula:
        return {"testo": f"Email a {indirizzo}: «{email.subject}»", "corpo": email.body}
    email.send()
    chatter.scrivi(record, None, f"Email «{email.subject}» inviata a {indirizzo} dalla regola «{regola}».", tipo=Messaggio.SISTEMA)
    return f"Email a {indirizzo}: «{email.subject}»"


def _attivita(azione, regola, dominio, record, valori, simula):
    _chi_risponde(regola, record)
    persona = _persona(azione, dominio, record)
    if persona is None:
        raise Saltata("non c'è una persona a cui dare l'attività")
    tipo = TipoAttivita.objects.filter(pk=azione.get("tipo_attivita")).first() or TipoAttivita.objects.first()
    if tipo is None:
        raise Saltata("non esistono tipi di attività")
    riepilogo = _riempi(azione.get("testo", ""), valori, regola)[:200]
    testo = f"Attività per {catalogo._nome(persona)}: «{riepilogo}»"
    if not simula:
        scadenza = timezone.localdate() + timedelta(days=int(azione.get("giorni") or 0))
        attivita.pianifica(record, tipo, persona, scadenza=scadenza, riepilogo=riepilogo)
    return testo


def _nota(azione, regola, dominio, record, valori, simula):
    _chi_risponde(regola, record)
    testo = _riempi(azione.get("testo", ""), valori, regola)
    if not simula:
        chatter.scrivi(record, None, testo, tipo=Messaggio.SISTEMA)
    return f"Nota: «{testo[:120]}»"


def _assegna(azione, regola, dominio, record, valori, simula):
    finta, vista = _chi_risponde(regola, record, modificare=True)
    persona = get_user_model().objects.filter(pk=azione.get("utente"), is_active=True).first()
    if not dominio.assegna or persona is None:
        raise Saltata("la persona non c'è più")
    if dominio.assegna in permessi.campi_fermi(vista, finta):
        raise Saltata(f"per {catalogo._nome(finta.user)} il campo dell'assegnatario è in sola lettura")
    if getattr(record, f"{dominio.assegna}_id") == persona.pk:
        return f"Già assegnato a {catalogo._nome(persona)}"
    if not simula:
        vecchi = chatter.valori(record, [dominio.assegna])
        setattr(record, dominio.assegna, persona)
        if dominio.assegna in catalogo._campi_del_form(vista):
            # come l'assegnazione dalla scheda: il save_model della vista fa anche quello che la segue (un'attività del
            # To-Do, per esempio, la segue chi la riceve, con la nota che lo menziona) e traccia il campo, se lo traccia
            vista.save_model(finta, record, _FormVuoto(dominio.assegna), True)
            tracciato = vista.chatter and dominio.assegna in vista.tracked_fields
        else:
            # un campo che il form della scheda non cambia (come «Inserita da» di una timbratura): il save_model della
            # vista non è fatto per questo, e si scrive solo il campo
            record.save(update_fields=[dominio.assegna])
            tracciato = False
        if not tracciato:
            chatter.traccia(record, vecchi, None)
    return f"Assegnato a {catalogo._nome(persona)}"


class _FormVuoto:
    """Il form che save_model riceve da «Assegna»: niente dati dal form, è cambiato solo il campo dell'assegnatario."""

    def __init__(self, campo):
        self.cleaned_data, self.changed_data = {}, [campo]

    def save_m2m(self):
        pass


def _campo(azione, regola, dominio, record, valori, simula):
    from django.core.exceptions import ValidationError
    finta, vista = _chi_risponde(regola, record, modificare=True)
    nome = azione.get("campo")
    voce = next((m for m in catalogo.modificabili(dominio) if m[0] == nome), None)
    if voce is None:
        raise Saltata("il campo non si può più cambiare")
    if nome in permessi.campi_fermi(vista, finta):
        raise Saltata(f"per {catalogo._nome(finta.user)} «{voce[1]}» è in sola lettura")
    f = record._meta.get_field(nome)
    testo = _riempi(str(azione.get("valore", "")), valori, regola)
    try:
        valore = f.to_python(testo if voce[2] != "sino" else testo in ("1", "si", "sì", "true", "True"))
    except ValidationError as e:
        raise Saltata(f"valore non valido per {voce[1].lower()}") from e
    if getattr(record, nome) == valore:
        return f"{voce[1]} era già {testo}"
    if not simula:
        vecchi = chatter.valori(record, [nome])
        setattr(record, nome, valore)
        record.full_clean(exclude=[c.name for c in record._meta.fields if c.name != nome])
        record.save(update_fields=[nome])
        chatter.traccia(record, vecchi, None)
    return f"{voce[1]}: {testo}"


def _bottone(azione, regola, dominio, record, valori, simula):
    """Preme il pulsante come lo premerebbe dalla scheda chi ha salvato la regola per ultimo: deve vedere il record,
    poter modificare quel tipo di record e trovare il pulsante tra quelli che la scheda gli offre in quello stato
    (get_buttons). Un record bloccato, come una fattura emessa, ha ancora i suoi pulsanti (Invia, Nota di credito)."""
    finta, vista = _chi_risponde(regola, record)
    nome = azione.get("bottone")
    if nome not in dict(catalogo.bottoni(dominio)):
        raise Saltata("il bottone non c'è più")
    etichetta, utente = vista.etichetta_metodo(nome), finta.user
    if not vista.has_change_permission(finta) or not vista.permesso_metodo(finta, getattr(vista, nome)):
        raise Saltata(f"{catalogo._nome(utente)}, che ha salvato la regola per ultimo, non ha il permesso di «{etichetta}»")
    if nome not in {n for n, _ in vista.get_buttons(finta, record)}:
        raise Saltata(f"«{etichetta}» non si può premere su questo record adesso")
    if simula:
        return f"Premerebbe «{etichetta}»"
    esito = getattr(vista, nome)(finta, record)
    testo = esito if isinstance(esito, str) else "fatto"
    return f"«{etichetta}»: {testo}"[:300]


class _Messaggi(list):
    """Raccoglie i messaggi che un bottone scrive per l'utente (qui non c'è nessuno a leggerli)."""
    level = 0

    def add(self, level, message, extra_tags=""):
        self.append(str(message))


def _webhook(azione, regola, dominio, record, valori, simula):
    """POST JSON firmato (HMAC SHA-256 nell'intestazione X-Adabox-Firma, se c'è un segreto) all'indirizzo indicato: solo
    https verso indirizzi pubblici, come i webhook dei Connettori (core.rete). Vale anche per le regole scritte prima,
    quando si accettavano http e la rete interna: oggi non partono, e lo Storico dice perché senza aver chiamato.
    Manda fuori i dati del record: come le altre azioni, solo se chi ha salvato la regola per ultimo lo vede."""
    import hashlib
    import hmac
    import json

    import httpx2 as httpx

    from core import rete
    _chi_risponde(regola, record)
    url = azione.get("url", "")
    corpo = json.dumps({"regola": regola.nome, "evento": regola.evento, "modello": record._meta.label_lower, "id": record.pk,
                        "valori": valori}, ensure_ascii=False, default=str).encode()
    if simula:
        return f"Chiamerebbe {url}"
    intestazioni = {"Content-Type": "application/json", "User-Agent": "adabox-automazioni"}
    if azione.get("segreto"):
        intestazioni["X-Adabox-Firma"] = hmac.new(azione["segreto"].encode(), corpo, hashlib.sha256).hexdigest()
    try:
        stato = rete.post_sicuro(url, corpo, intestazioni, tempo=15, http_client=HTTP)
    except rete.Rifiutato as e:
        raise RuntimeError(f"{url} non ammesso ({e})") from e
    except httpx.HTTPError as e:
        raise RuntimeError(f"{url} non risponde ({type(e).__name__})") from e
    if stato >= 400:
        raise RuntimeError(f"{url} ha risposto {stato}")
    return f"Chiamato {url} ({stato})"


HTTP = None                                         # solo per i test: un client httpx finto

AZIONI = {"email": _email, "attivita": _attivita, "nota": _nota, "assegna": _assegna, "campo": _campo, "bottone": _bottone,
          "webhook": _webhook}


def _impronta(azione):
    """Riconosce l'azione nel dettaglio di un'esecuzione anche se poi la regola cambia l'ordine delle azioni."""
    return hashlib.sha256(json.dumps(azione, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _fai(regola, record, extra, simula, gia_fatte=None):
    """[(testo, esito)] di tutte le azioni: se una non riesce, le altre si fanno lo stesso. `gia_fatte`: {indice: passo}
    delle azioni riuscite in un giro precedente (riprova), che non si rifanno."""
    dominio = catalogo.dominio_di(regola.evento)
    valori = {**dominio.valori(record), **extra}
    risultato = []
    gettone = _in_azione.set(True)
    try:
        for i, azione in enumerate(regola.azioni):
            impronta = {"impronta": _impronta(azione)}
            if gia_fatte and i in gia_fatte:
                risultato.append({**gia_fatte[i], **impronta})
                continue
            try:
                with transaction.atomic():
                    fatto = AZIONI[azione["tipo"]](azione, regola, dominio, record, valori, simula)
                fatto = fatto if isinstance(fatto, dict) else {"testo": fatto}
                risultato.append({"esito": Esecuzione.FATTA, **fatto, **impronta})
            except Saltata as e:
                testo = str(e)
                risultato.append({"esito": Esecuzione.SALTATA, "testo": testo[:1].upper() + testo[1:], **impronta})
            except Exception as e:
                log.exception("automazioni: regola %s su %s", regola.pk, record)
                risultato.append({"esito": Esecuzione.ERRORE, "testo": f"Errore: {e}"[:300], **impronta})
    finally:
        _in_azione.reset(gettone)
    return risultato


def _fai_e_scrivi(esecuzione, regola, record, extra, gia_fatte=None):
    """Fa le azioni e scrive com'è andata nella riga dello Storico. Un guasto fuori dalle singole azioni (per esempio
    nel leggere i dati del record) resta nella riga come errore: la riga c'è, e la regola non riparte da sola."""
    try:
        passi = _fai(regola, record, extra, simula=False, gia_fatte=gia_fatte)
    except Exception as e:
        log.exception("automazioni: regola %s su %s", regola.pk, record)
        passi = [{"esito": Esecuzione.ERRORE, "testo": f"Errore: {e}"[:300]}]
    esecuzione.dettaglio, esecuzione.esito = passi, _esito(passi)
    esecuzione.save(update_fields=["dettaglio", "esito"])
    return esecuzione


def _esito(passi):
    esiti = {p["esito"] for p in passi}
    return Esecuzione.ERRORE if Esecuzione.ERRORE in esiti else Esecuzione.SALTATA if Esecuzione.SALTATA in esiti else Esecuzione.FATTA


def applica(regola, record, chiave=None, extra=None):
    """Controlla le condizioni e fa le azioni; None se le condizioni non valgono o se con questa chiave è già stata fatta."""
    dominio = catalogo.dominio_di(regola.evento)
    if dominio is None or not tutte_vere(regola, dominio, record):
        return None
    extra = {k: str(v) for k, v in (extra or {}).items()}
    try:
        with transaction.atomic():              # prima la riga: due lavori insieme non mandano due solleciti
            esecuzione = Esecuzione.objects.create(regola=regola, content_type=ct_di(record), object_id=record.pk,
                                                   nome_record=str(record)[:200], chiave=chiave, extra=extra)
    except IntegrityError:
        return None
    return _fai_e_scrivi(esecuzione, regola, record, extra)


def simula(regola, record, extra=None):
    """Che cosa farebbe sul record, senza mandare né scrivere nulla."""
    return _fai(regola, record, {k: str(v) for k, v in (extra or {}).items()}, simula=True)


# ---------- eventi a tempo

def _gia_fatte(regola):
    return {(c, o, k) for c, o, k in regola.esecuzioni.exclude(chiave=None).values_list("content_type_id", "object_id", "chiave")}


def in_attesa(regola):
    """[(record, chiave, extra)] su cui la regola a tempo agirebbe adesso."""
    evento, dominio = catalogo.evento(regola.evento), catalogo.dominio_di(regola.evento)
    if evento is None or not evento.a_tempo:
        return []
    fatte = _gia_fatte(regola)
    return [(r, k, e) for r, k, e in evento.cerca(regola.azienda, regola.giorni)
            if (ct_di(r).pk, r.pk, k) not in fatte and tutte_vere(regola, dominio, r)]


def controlla_tempo():
    """Ogni ora. Una regola che fallisce non ferma le altre, e un record che fallisce non ferma gli altri: ogni
    esecuzione si scrive subito, così un guasto non cancella quelle del giro (e al giro dopo non ripartono le email)."""
    adesso = timezone.localtime()
    fatte = 0
    for regola in Regola.objects.filter(attiva=True).select_related("azienda"):
        evento = catalogo.evento(regola.evento)
        if evento is None or not evento.a_tempo or (adesso.hour < ORA_INIZIO and not evento.urgente):
            continue
        try:
            attese = in_attesa(regola)[:MAX_PER_GIRO]
        except Exception:
            log.exception("automazioni: regola a tempo %s", regola.pk)
            continue
        for record, chiave, extra in attese:
            try:
                if applica(regola, record, chiave, extra):
                    fatte += 1
            except Exception:
                log.exception("automazioni: regola a tempo %s su %s", regola.pk, record)
    return f"{fatte} esecuzioni"


def accendi(regola, anche_esistenti=False):
    """Accende la regola. Se non deve toccare ciò che è già in attesa, lo segna come saltato: partirà solo da ora in poi."""
    if not anche_esistenti:
        for record, chiave, extra in in_attesa(regola):
            Esecuzione.objects.get_or_create(
                regola=regola, content_type=ct_di(record), object_id=record.pk, chiave=chiave,
                defaults={"nome_record": str(record)[:200], "esito": Esecuzione.SALTATA, "extra": {k: str(v) for k, v in extra.items()},
                          "dettaglio": [{"esito": Esecuzione.SALTATA, "testo": "Era già in attesa quando la regola è stata accesa"}]})
    regola.attiva, regola.attivata_il = True, timezone.now()
    regola.save(update_fields=["attiva", "attivata_il"])


def riprova(esecuzione):
    """Rifà le azioni non riuscite di un'esecuzione, nella stessa riga dello Storico: quelle già fatte (un'email già
    partita) non si rifanno. Saltata, con il motivo, se il record non c'è più, se la regola ora scatta su un altro tipo di
    record o se le condizioni non valgono più: allora la riga resta com'era."""
    regola, record = esecuzione.regola, esecuzione.record
    if record is None:
        raise Saltata("Il record non c'è più: nessuna azione.")
    dominio = catalogo.dominio_di(regola.evento)
    if dominio is None:
        raise Saltata("Questa regola usa un modulo che non è più attivo: nessuna azione.")
    etichetta = dominio.modello or dominio.vista
    if etichetta and apps.get_model(etichetta)._meta.concrete_model is not record._meta.concrete_model:
        raise Saltata("La regola ora scatta su un altro tipo di record: nessuna azione.")   # il «Quando» cambiato dopo
    if not tutte_vere(regola, dominio, record):
        raise Saltata("Le condizioni della regola non valgono più per questo record: nessuna azione.")
    riuscite = [p for p in esecuzione.dettaglio if p.get("esito") == Esecuzione.FATTA]
    gia_fatte = {}
    for i, azione in enumerate(regola.azioni):
        impronta = _impronta(azione)
        passo = next((p for p in riuscite if p.get("impronta") == impronta), None)
        if passo is None and i < len(esecuzione.dettaglio) and not esecuzione.dettaglio[i].get("impronta"):
            vecchio = esecuzione.dettaglio[i]       # righe scritte prima delle impronte: si va per posizione
            passo = vecchio if vecchio.get("esito") == Esecuzione.FATTA else None
        if passo is not None:
            riuscite.remove(passo)
            gia_fatte[i] = passo
    return _fai_e_scrivi(esecuzione, regola, record, esecuzione.extra, gia_fatte)
