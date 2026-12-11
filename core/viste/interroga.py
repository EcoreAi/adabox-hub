"""Interrogazioni dichiarative sulle ModelView: filtri, ricerca libera e aggregazioni (conteggi, somme, medie) per
campo, relazione o data, con i permessi e l'azienda della richiesta. È il motore comune dei grafici: lo usano
l'assistente (gli strumenti di lettura e gli artifact), il modulo Analisi e chi vuole un numero di sintesi senza
scrivere una query. Una specifica è un dizionario:

    {"vista": "vendite.ordini", "per": "data:mese" | "cliente" | "", "misura": "count" | "sum:totale" | "avg:...",
     "filtri": {"stato": "confermato", "data__gte": "2026-01-01"}, "testo": "ricerca libera",
     "lista": {"f_stato": "aperta", "q": "..."}}      # i parametri f_* della lista, come li scrive il browser

Il codice valida vista, campi, operatori e permessi a ogni chiamata: la specifica può arrivare da un modello
linguistico o da un form, i dati li calcola sempre il database per l'utente che chiede."""
import copy
import datetime
import json
import re
from decimal import Decimal
from urllib.parse import urlencode

from django.core.exceptions import FieldDoesNotExist, FieldError, ValidationError
from django.db import models
from django.db.models import Avg, Case, Count, F, Max, Min, Q, Sum, Value, When
from django.db.models.fields.json import KT
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek, TruncYear
from django.http import HttpRequest
from django.utils import timezone

from . import registry
from .gruppi import MESI

ESCLUSE = {"ai"}                                         # le viste dell'assistente (provider, chiavi...) mai
# I segreti non entrano mai: né nelle interrogazioni, né nel registro delle modifiche, né nel file della privacy. Con
# loro le impronte (un hash: del PIN, di un token, di un documento), «verifica», il token di verifica di un webhook, e
# i codici di recupero dei due fattori.
SENSIBILE = re.compile(r"password|chiave|token|segret|secret|cifrat|hash|impronta|^verifica$|codici_recupero",
                       re.IGNORECASE)
# I dati personali tecnici, come l'indirizzo IP da cui il cliente ha accettato un preventivo: non sono segreti (il
# registro delle modifiche e il file della privacy li tengono), ma nelle interrogazioni non si leggono, non si filtrano,
# non si sommano, non si raggruppano e non servono a ordinare.
PERSONALE_TECNICO = re.compile(r"(^|_)ip$", re.IGNORECASE)
OPERATORI = {"exact", "iexact", "icontains", "istartswith", "in", "gt", "gte", "lt", "lte", "isnull", "year",
             "month"}
GRUPPI_MASSIMI = 100
MAX_CATEGORIE = 30
AGGREGATI = {"sum": Sum, "avg": Avg, "min": Min, "max": Max}
TRONCATURE = {"giorno": TruncDay, "settimana": TruncWeek, "mese": TruncMonth, "anno": TruncYear}
SOLO_DATA = re.compile(r"\d{4}-\d{2}-\d{2}")


def nota_gruppi_tagliati(massimo, per_data):
    """Che cosa resta quando i gruppi sono più di `massimo`: per data gli ultimi periodi, altrimenti i primi in ordine
    di nome. Il modello deve saperlo: «mostrati i primi» si leggeva come «i più grandi», e ne usciva una classifica."""
    if per_data:
        return f"Più di {massimo} periodi: mostrati gli ultimi {massimo}. Per i precedenti restringi le date."
    return (f"Più di {massimo} gruppi: mostrati i primi {massimo} in ordine di nome, non i più grandi. Per una "
            "classifica usa «ordina» (-valore) o «primi»; per vederli tutti restringi i filtri.")


class ErroreInterrogazione(Exception):
    """Errore previsto (specifica sbagliata, vista o campo inesistenti, valore non valido): il messaggio è per chi
    ha scritto la specifica, persona o modello, senza traceback."""


# ---------- viste ----------

def id_vista(vista):
    return f"{vista.modulo}.{vista.slug}"


def viste_accessibili(request, modulo="", escluse=ESCLUSE):
    """Le viste che l'utente della richiesta può vedere (personalizzate per lui), in ordine stabile; `modulo` le
    limita a un'app."""
    from django.conf import settings

    from core import dipartimenti
    from core.registry.modules import disattivati, per_azienda
    registry.autodiscover(["core", *settings.ADDONS_ATTIVI])
    spenti = disattivati()
    risultato = []
    for m in ["core", *settings.ADDONS_ATTIVI]:
        if m in escluse or m in spenti or (modulo and m != modulo):
            continue
        if not per_azienda(m, getattr(request, "azienda", None), request.user):
            continue                                  # app riservata ad altre aziende (Modulo.aziende)
        if m != "core" and not request.user.is_superuser and not dipartimenti.ammessa(request.user, m):
            continue                                  # app fuori dai suoi dipartimenti: come il middleware e l'API
        for v in registry.viste_di(m):
            v = v.personalizzata(request)
            if getattr(v, "per_assistente", True) and v.has_view_permission(request):
                risultato.append(v)
    return risultato


def senza_sostituite(viste):
    """Le viste meno quelle che un'altra vista dell'elenco sostituisce per l'assistente (`ai_al_posto_di`): con un
    modulo che estende gli ordini di Vendite, Ada vede solo la sua vista e i link aprono le sue pagine. Se la vista che
    sostituisce non c'è (modulo spento, permessi, chat limitata a un'altra app), resta quella sostituita."""
    sostituite = {nome for v in viste for nome in (getattr(v, "ai_al_posto_di", None) or ())}
    return [v for v in viste if id_vista(v) not in sostituite]


def vista_per_nome(nome, request, **limiti):
    for v in viste_accessibili(request, **limiti):
        if id_vista(v) == nome:
            return v
    raise ErroreInterrogazione(f"Vista «{nome}» inesistente o non accessibile.")


def richiesta_di(utente, azienda=None):
    """Una richiesta minima per usare le ModelView fuori dal browser (worker, cache): stesso utente, stessa azienda.
    L'utente della richiesta è una copia: il consolidato su più aziende la chiede con l'utente della pagina, una volta
    per azienda, e la pagina deve restare sulla sua."""
    from django.conf import settings
    host = next((h for h in settings.ALLOWED_HOSTS if h and h != "*" and not h.startswith(".")), "localhost")
    autenticato = getattr(utente, "is_authenticated", False)
    request = HttpRequest()
    request.method = "GET"
    request.user, request.azienda = copy.copy(utente) if autenticato else utente, azienda
    request.META.update({"HTTP_HOST": host, "SERVER_NAME": host, "SERVER_PORT": "80"})
    request.session = {}
    if azienda is None and autenticato:
        from core.azienda import corrente
        request.azienda = corrente(request)
    if autenticato:
        request.user._azienda_corrente = request.azienda    # come il middleware: per modules.app_visibili(user)
    return request


# ---------- campi ----------

def _sensibile(campo):
    return bool(SENSIBILE.search(campo.name) or PERSONALE_TECNICO.search(campo.name))


def campi_leggibili(vista, request=None):
    """I campi del modello che si possono leggere e interrogare: concreti e M2M, tranne quelli sensibili, quelli
    interni (non modificabili e non mostrati dalla vista) e quelli nascosti per il ruolo di chi chiede."""
    mostrati = set(vista.readonly_fields) | set(vista.list_display)
    nascosti = set()
    if request is not None:
        from core import regole
        nascosti = regole.nascosti(vista, request)
    campi = []
    for f in vista.opts.get_fields():
        if f.auto_created and not f.concrete:
            continue
        if not (f.concrete or f.many_to_many) or _sensibile(f) or f.name == "proprieta":
            continue
        if not f.primary_key and not getattr(f, "editable", True) and f.name not in mostrati:
            continue
        if f.name in nascosti:
            continue
        campi.append(f)
    return campi


def _campo(modello, nome):
    try:
        f = modello._meta.get_field(nome)
    except FieldDoesNotExist:
        return None
    if _sensibile(f) or not (f.concrete or f.many_to_many):
        return None
    return f


# Di un utente collegato (assegnato_a, responsabile…) si leggono i nomi, che si vedono già ovunque: non l'email,
# l'ultimo accesso, i gruppi o se è amministratore, che raggruppando e filtrando si ricostruirebbero.
CAMPI_UTENTE = {"id", "first_name", "last_name", "username"}
# I campi che fanno da nome di un record collegato, e il suo id: chi vede la relazione li legge già (fase__nome,
# ordine__numero, cliente__id).
NOMI_COLLEGATO = {"id", "nome", "titolo", "name", "ragione_sociale", "numero", "codice", "sigla"}


def _proposti(vista):
    """I campi (o percorsi) che la vista stessa propone per filtrare e raggruppare, con i loro valori: filtri della
    lista, «Raggruppa per», assi del grafico, colonne del kanban, date di calendario e Gantt."""
    nomi = [*(vista.list_filter or ()), *(vista.list_group_by or ()), *((vista.graph or {}).get("per") or ()),
            vista.kanban_group, vista.calendar_date, vista.calendar_end, vista.calendar_color, vista.gantt_inizio,
            vista.gantt_fine, vista.gantt_colore]
    return {n.split(":", 1)[0] for n in nomi if isinstance(n, str) and n}


def raggruppabili(vista):
    """I nomi dei campi per cui si raggruppa la vista: quelli di campi_leggibili più quelli che la vista propone da sé
    (_proposti: per esempio un filtro su una relazione inversa, come i segmenti di un contatto)."""
    return {f.name for f in campi_leggibili(vista)} | _proposti(vista)


def _controlla_raggruppabile(vista, parti, collegato):
    """Per raggruppare: il primo campo deve essere tra i raggruppabili della vista e il secondo, dopo un salto su una
    relazione, tra quelli della vista del modello collegato. Un modello collegato senza vista non ha campi «mostrati»:
    di lui si usano solo i campi che fanno da nome del record e l'id (NOMI_COLLEGATO; per gli utenti CAMPI_UTENTE, già
    controllati in _percorso), che compaiono ovunque la relazione è mostrata. Un percorso che la vista propone da sé
    (fattura__cliente tra i suoi filtri) vale così com'è."""
    ammessi = raggruppabili(vista)
    if "__".join(parti) in ammessi:
        return
    if parti[0] not in ammessi:
        raise ErroreInterrogazione(f"Non si raggruppa per «{parti[0]}»: non è tra i campi che la vista mostra.")
    if len(parti) == 2:
        from django.contrib.auth import get_user_model
        collegata = registry.per_modello(collegato)
        if collegata is not None:
            if parti[1] not in raggruppabili(collegata):
                raise ErroreInterrogazione(f"Non si raggruppa per «{parti[0]}__{parti[1]}»: «{parti[1]}» non è tra i "
                                           f"campi che «{collegata.verbose_name_plural}» mostra.")
        elif collegato is not get_user_model() and parti[1] not in NOMI_COLLEGATO:
            raise ErroreInterrogazione(f"Non si raggruppa per «{parti[0]}__{parti[1]}»: di «{parti[0]}» si usa il nome "
                                       f"(raggruppa per «{parti[0]}»).")


# ---------- campi personalizzati ----------
# Si filtrano, si raggruppano e si contano come i campi della vista, con il nome «prop_<nome>»: solo quelli che la
# persona vede (per tutte le aziende e della sua azienda: ModelView.proprieta) e solo quando chi chiama passa la
# richiesta (filtri e «per» di aggrega, ordine di Ada). Non si sommano e non fanno da data di un KPI.
PROP = "prop_"


def _definizione(vista, request, nome):
    """La definizione del campo personalizzato «prop_<nome>» che la persona della richiesta vede, o None."""
    if request is None or not nome.startswith(PROP) or not hasattr(vista, "proprieta"):
        return None
    return next((d for d in vista.proprieta(request) if f"{PROP}{d.nome}" == nome), None)


def _campo_proprieta(d):
    """Un campo del modello, non legato a nessuna tabella, che fa le veci del campo personalizzato `d` nei controlli
    comuni: il tipo, le scelte (i nomi dei gruppi), l'etichetta, il record collegato (gli utenti)."""
    from django.contrib.auth import get_user_model

    from core.models import CampoPersonalizzato as C
    comuni = {"verbose_name": d.label, "null": True, "blank": True}
    modello = d.collega_a.model_class() if d.tipo == C.COLLEGAMENTO and d.collega_a_id else None
    if d.tipo == C.SCELTA:
        f = models.CharField(max_length=500, choices=d.elenco_scelte(), **comuni)
    elif d.tipo == C.BOOLEANO:
        f = models.BooleanField(**comuni)
    elif d.tipo == C.INTERO:
        f = models.IntegerField(**comuni)
    elif d.tipo == C.DECIMALE:
        f = models.DecimalField(max_digits=20, decimal_places=6, **comuni)
    elif d.tipo == C.DATA:
        f = models.DateField(**comuni)
    elif d.tipo in (C.UTENTE, C.COLLEGAMENTO) and (d.tipo == C.UTENTE or modello is not None):
        f = models.ForeignKey(get_user_model() if d.tipo == C.UTENTE else modello, on_delete=models.DO_NOTHING,
                              related_name="+", **comuni)
    else:
        f = models.CharField(max_length=500, **comuni)
    f.name = f.attname = f"{PROP}{d.nome}"
    f.proprieta = d
    return f


def _valore_proprieta(f, valore):
    """Il valore di un filtro com'è salvato nel campo personalizzato: numeri e utenti come numeri, Sì/No come vero o
    falso (Ada scrive spesso "3" o "sì"), i decimali come testo."""
    if isinstance(valore, (list, tuple)):
        return [_valore_proprieta(f, v) for v in valore]
    if isinstance(f, models.BooleanField) and isinstance(valore, str):
        return valore.strip().lower() in ("1", "true", "sì", "si", "vero", "yes")
    if isinstance(f, (models.IntegerField, models.ForeignKey)) and isinstance(valore, str) and valore.strip().isdigit():
        return int(valore)
    if isinstance(f, models.DecimalField) and valore not in (None, ""):
        try:
            return str(Decimal(str(valore)))
        except ArithmeticError:
            raise ErroreInterrogazione(f"Valore non valido per «{f.verbose_name}»: serve un numero.")
    return valore


def _filtro_proprieta(lookup, f, operatore, valore, chiave):
    """Il Q di un filtro su un campo personalizzato. Un campo lasciato vuoto è salvato come null: per «isnull» vale
    come mancante. I decimali sono salvati come testo: si confrontano solo per valore esatto."""
    if operatore == "isnull":
        vuoto = Q(**{f"{lookup}__isnull": True}) | Q(**{lookup: None})
        return vuoto if valore in (True, 1) or str(valore).lower() in ("true", "1", "sì", "si") else ~vuoto
    if operatore in ("year", "month"):
        raise ErroreInterrogazione(f"«{chiave}»: per un campo personalizzato usa gte e lte con le date (AAAA-MM-GG).")
    if isinstance(f, models.DecimalField) and operatore not in ("", "exact", "in"):
        raise ErroreInterrogazione(f"«{chiave}»: un campo personalizzato decimale si filtra solo per valore esatto.")
    filtro = Q(**{f"{lookup}__{operatore}" if operatore else lookup: _valore_proprieta(f, valore)})
    if operatore in ("gt", "gte", "lt", "lte"):              # il vuoto (null) non è né più grande né più piccolo
        filtro &= ~Q(**{lookup: None})
    return filtro


def _percorso(vista, chiave, con_operatore=True, per_raggruppare=False, request=None):
    """'cliente__nome__icontains' → (lookup Django, campo finale, operatore). Al massimo un salto su una relazione.
    Con `per_raggruppare` (il «per» di aggrega, gli assi del pivot, la data di un KPI) solo i campi che la vista mostra:
    i valori del raggruppamento diventano i nomi dei gruppi (_controlla_raggruppabile). Con la richiesta anche i campi
    personalizzati che la persona vede («prop_<nome>», lookup «proprieta__<nome>»)."""
    parti = chiave.split("__")
    operatore = parti.pop() if con_operatore and len(parti) > 1 and parti[-1] in OPERATORI else ""
    if len(parti) == 1 and (d := _definizione(vista, request, parti[0])) is not None:
        f = _campo_proprieta(d)
        if per_raggruppare and f.is_relation and d.tipo != "utente":       # i nomi di record di altre aziende, mai
            raise ErroreInterrogazione(f"Non si raggruppa per «{d.label}»: è un collegamento a un record, filtra per il "
                                       f"suo id ({parti[0]}: id).")
        return f"proprieta__{d.nome}", f, operatore
    if not 1 <= len(parti) <= 2:
        raise ErroreInterrogazione(f"Campo «{chiave}» non valido: al massimo un salto su una relazione (es. cliente__nome).")
    f = _campo(vista.model, parti[0])
    if f is None:
        raise ErroreInterrogazione(f"La vista non ha il campo «{parti[0]}».")
    collegato = None
    if len(parti) == 2:
        if not f.is_relation:
            raise ErroreInterrogazione(f"«{parti[0]}» non è una relazione.")
        collegato = f.related_model
        f = _campo(collegato, parti[1])
        if f is None:
            raise ErroreInterrogazione(f"«{parti[0]}» non ha il campo «{parti[1]}».")
        from django.contrib.auth import get_user_model
        if collegato is get_user_model() and parti[1] not in CAMPI_UTENTE:
            raise ErroreInterrogazione(f"Di «{parti[0]}» si usano solo nome, cognome e nome utente ({parti[0]}__first_name…).")
    if per_raggruppare:
        _controlla_raggruppabile(vista, parti, collegato)
    return "__".join(parti), f, operatore


def _decodifica(valore, nome):
    if isinstance(valore, str):
        try:
            valore = json.loads(valore) if valore.strip() else {}
        except ValueError:
            raise ErroreInterrogazione(f"«{nome}» deve essere un oggetto JSON.")
    return valore or {}


def controlla_nascosti(vista, request, *nomi):
    """Un campo nascosto per il ruolo di chi chiede non si filtra, non si raggruppa e non si somma: altrimenti lo si
    ricostruirebbe dai risultati."""
    from core import regole
    via = regole.nascosti(vista, request)
    for nome in nomi:
        testo = str(nome or "")
        if ":" in testo and testo.split(":", 1)[0] in AGGREGATI:      # sum:totale → totale
            testo = testo.split(":", 1)[1]
        parti = testo.split(":", 1)[0].split("__")                      # data:mese → data, cliente__nome → cliente, nome
        radice = parti[0]
        if radice and radice in via:
            raise ErroreInterrogazione(f"Il campo «{radice}» non è disponibile per il tuo ruolo.")
        if len(parti) > 1 and parti[1] not in OPERATORI:
            _controlla_collegato(vista, request, radice, parti[1])


def _controlla_collegato(vista, request, radice, campo):
    """cliente__citta: il secondo campo sta in un'altra tabella. Se quella tabella ha una sua vista, il campo non deve
    essere nascosto lì al ruolo di chi chiede e, tolti i campi che fanno da nome del record (NOMI_COLLEGATO: si leggono
    già ovunque la relazione è mostrata), chi chiede deve poter vedere quella vista. Altrimenti da una vista che vede
    leggerebbe, filtrando e raggruppando, i dati di una che non vede (il codice fiscale del dipendente passando dal
    veicolo assegnato)."""
    f = _campo(vista.model, radice)
    if f is None or not f.is_relation:
        return                                           # lo dice _percorso, con il suo messaggio
    collegata = registry.per_modello(f.related_model)
    if collegata is None:
        return
    from core import regole
    if campo in regole.nascosti(collegata, request):
        raise ErroreInterrogazione(f"Il campo «{campo}» di «{radice}» non è disponibile per il tuo ruolo.")
    if campo not in NOMI_COLLEGATO and not collegata.has_view_permission(request):
        raise ErroreInterrogazione(f"«{radice}__{campo}» non è disponibile: non hai accesso a «{collegata.verbose_name_plural}».")


def filtra(vista, request, qs, testo="", filtri=None, lista=None):
    """Ricerca libera sui search_fields della vista, filtri {campo[__operatore]: valore} e, se ci sono, i parametri
    della lista (q, f_*) come li manda il browser."""
    testo = (testo or "").strip()
    if testo:
        if not vista.search_fields:
            raise ErroreInterrogazione("Questa vista non ha la ricerca libera: usa i filtri.")
        q = Q()
        for c in vista.search_fields:
            q |= Q(**{f"{c}__icontains": testo})
        qs = qs.filter(q)
    distinti = False
    for chiave, valore in _decodifica(filtri, "filtri").items():
        controlla_nascosti(vista, request, chiave)
        lookup, f, operatore = _percorso(vista, chiave, request=request)
        if operatore == "in" and not isinstance(valore, list):
            raise ErroreInterrogazione(f"Il filtro «{chiave}» vuole una lista di valori.")
        if hasattr(f, "proprieta"):                       # un campo personalizzato: un valore dentro «proprieta»
            try:
                qs = qs.filter(_filtro_proprieta(lookup, f, operatore, valore, chiave))
            except (ValueError, TypeError, ValidationError, FieldError) as e:
                raise ErroreInterrogazione(f"Filtro non valido per «{chiave}»: {e}")
            continue
        if isinstance(f, models.DateTimeField) and operatore in ("", "exact", "gt", "gte", "lt", "lte") \
                and isinstance(valore, str) and SOLO_DATA.fullmatch(valore.strip()):
            lookup = f"{lookup}__date"                    # «2026-07-01» su data e ora: il giorno, nel fuso locale
        try:
            qs = qs.filter(**{f"{lookup}__{operatore}" if operatore else lookup: valore})
        except (ValueError, TypeError, ValidationError) as e:
            raise ErroreInterrogazione(f"Valore non valido per «{chiave}»: {e}")
        except FieldError:
            raise ErroreInterrogazione(
                f"L'operatore «{operatore}» non vale per «{chiave}»"
                + (f": è un collegamento a un altro record, filtra per id o per un suo campo (es. «{lookup}__id» o «{lookup}__<campo>__icontains»)."
                   if f.is_relation else "."))
        distinti = distinti or f.many_to_many or "__" in lookup
    if lista:
        from .filtri import applica
        try:
            qs = applica(vista, request, qs, parametri={k: v for k, v in dict(lista).items() if k != "o"})
        except (ValueError, TypeError, ValidationError) as e:
            raise ErroreInterrogazione(f"Filtri della lista non validi: {e}")
    return qs.distinct() if distinti else qs


# ---------- aggregazioni ----------

def _etichette_gruppi(f, parte, valori):
    if f.is_relation:
        oggetti = f.related_model._default_manager.in_bulk([v for v in valori if v is not None])
        return {v: str(oggetti.get(v, v)) if v is not None else "—" for v in valori}
    mappa = {k: str(e) for k, e in f.flatchoices} if f.choices else {}
    risultato = {}
    for v in valori:
        if v is None or v == "":
            risultato[v] = "—"
        elif parte == "mese":
            risultato[v] = f"{MESI[v.month - 1]} {v.year}"
        elif parte == "anno":
            risultato[v] = str(v.year)
        elif parte == "settimana":
            risultato[v] = f"sett. {v:%d/%m/%y}"
        elif parte == "giorno":
            risultato[v] = (v.date() if isinstance(v, datetime.datetime) else v).isoformat()
        elif isinstance(v, bool):
            risultato[v] = "sì" if v else "no"
        else:
            risultato[v] = mappa.get(v, str(v))
    return risultato


def _etichette_proprieta(f, valori):
    """Come _etichette_gruppi per un campo personalizzato, raggruppato sul suo valore come testo (aggrega: il vuoto
    salvato come null e il campo mai scritto stanno nello stesso gruppo «—»). Sì/No arrivano come true/false o 1/0,
    numeri e utenti come numero o testo, secondo il database."""
    vuoti = (None, "")
    if isinstance(f, models.BooleanField):
        return {v: "—" if v in vuoti else "sì" if str(v).lower() in ("1", "true") else "no" for v in valori}
    if f.is_relation:                                     # gli utenti (i collegamenti a un record non si raggruppano)
        numeri = {v: int(v) for v in valori if v not in vuoti and str(v).isdigit()}
        persone = f.related_model._default_manager.in_bulk(set(numeri.values()))
        return {v: "—" if v in vuoti else (persone[numeri[v]].get_full_name() or persone[numeri[v]].username)
                if numeri.get(v) in persone else str(v) for v in valori}
    return _etichette_gruppi(f, "", valori)


def _misura(vista, misura):
    """'count' | 'sum:campo' | 'avg:campo' | 'min:campo' | 'max:campo' → (espressione, campo o None)."""
    if misura in ("", "count"):
        return Count("pk", distinct=True), None
    funzione, _, nome = misura.partition(":")
    if funzione not in AGGREGATI or not nome:
        raise ErroreInterrogazione("«misura» è count oppure sum:, avg:, min:, max: seguiti da un campo numerico.")
    if nome.startswith(PROP) and _campo(vista.model, nome) is None:
        raise ErroreInterrogazione("sum:, avg:, min: e max: valgono per i campi della vista: i campi personalizzati si "
                                   "filtrano, si raggruppano e si contano.")
    lookup, f, _ = _percorso(vista, nome, con_operatore=False)
    numerico = isinstance(f, (models.IntegerField, models.DecimalField, models.FloatField))
    if not numerico and not (funzione in ("min", "max") and isinstance(f, models.DateField)):
        raise ErroreInterrogazione(f"«{nome}» non è un campo numerico.")
    if funzione in ("sum", "avg") and "__" not in lookup:          # note di credito in negativo, come nella lista
        return vista.somma(lookup, AGGREGATI[funzione]), f
    return AGGREGATI[funzione](lookup), f


def _numero(v, f):
    if v is None:
        return 0
    if isinstance(v, Decimal):
        return int(v) if isinstance(f, models.IntegerField) else float(round(v, 2))
    if isinstance(v, float):
        return round(v, 2)
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    return v


def etichetta_misura(vista, misura):
    """«Numero», «Somma di totale», «Media di ore»…"""
    funzione, _, nome = (misura or "count").partition(":")
    if funzione == "count":
        return "Numero"
    try:
        _, f, _ = _percorso(vista, nome, con_operatore=False)
        nome = str(f.verbose_name).lower()
    except ErroreInterrogazione:
        pass
    return {"sum": "Somma di", "avg": "Media di", "min": "Minimo di", "max": "Massimo di"}.get(funzione, funzione) + f" {nome}"


def _chiave(v):
    """Il valore grezzo di un gruppo in forma serializzabile (pk, codice della scelta, data ISO)."""
    if isinstance(v, datetime.datetime):
        v = timezone.localtime(v) if timezone.is_aware(v) else v
        return v.date().isoformat()
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    return v


# ---------- più aziende insieme (consolidato) ----------

def aziende_di(request, valore):
    """Le aziende da consolidare: "tutte" (quelle dell'utente) o una lista di id tra le sue; None = solo la corrente."""
    if not valore:
        return None
    from core.azienda import consentite
    tutte = consentite(request.user)
    if valore == "tutte":
        scelte = list(tutte)
    else:
        ids = {int(x) for x in (valore if isinstance(valore, (list, tuple)) else str(valore).split(",")) if str(x).strip().isdigit()}
        scelte = [a for a in tutte if a.pk in ids]
    return scelte or None


def _ordina_chiavi(chiavi):
    try:
        return sorted(chiavi, key=lambda k: (k is None, k))
    except TypeError:
        return chiavi


def _unisci(valori, funzione):
    valori = [v for v in valori if v is not None]
    if not valori:
        return 0
    if funzione == "min":
        return min(valori)
    if funzione == "max":
        return max(valori)
    return round(sum(valori), 2) if any(isinstance(v, float) for v in valori) else sum(valori)


def _aggrega_aziende(vista, request, aziende, per, misura, filtri, testo, lista, con_chiavi, massimo=GRUPPI_MASSIMI):
    """Ogni azienda con le sue regole (la vista e il suo queryset, come se l'utente ci lavorasse), poi si sommano i
    gruppi con la stessa chiave; le medie vengono da somme e conteggi, così restano giuste."""
    funzione, _, campo = (misura or "count").partition(":")
    if funzione == "avg":
        somme = _aggrega_aziende(vista, request, aziende, per, f"sum:{campo}", filtri, testo, lista, True)
        conti = _aggrega_aziende(vista, request, aziende, per, "count", filtri, testo, lista, True)
        n = {g.get("chiave"): g["valore"] for g in conti.get("gruppi", [])}
        gruppi = [{**g, "valore": round(g["valore"] / n[g.get("chiave")], 2) if n.get(g.get("chiave")) else 0}
                  for g in somme.get("gruppi", [])]
        risultato = {**somme, "misura": misura, "totale": round(somme["totale"] / conti["totale"], 2) if conti["totale"] else 0}
        if per:
            risultato["gruppi"] = gruppi if con_chiavi else [{k: v for k, v in g.items() if k != "chiave"} for g in gruppi]
        return risultato
    parziali = [aggrega(vista, richiesta_di(request.user, a), per, misura, filtri, testo, lista, con_chiavi=True, massimo=massimo)
                for a in aziende]
    risultato = {"vista": id_vista(vista), "misura": misura or "count", "totale": _unisci([r["totale"] for r in parziali], funzione),
                 "aziende": [str(a) for a in aziende]}
    if not per:
        return risultato
    valori, etichette = {}, {}
    for r in parziali:
        for g in r.get("gruppi", []):
            chiave = g.get("chiave")
            valori.setdefault(chiave, []).append(g["valore"])
            etichette.setdefault(chiave, g["gruppo"])
    gruppi = [{"gruppo": etichette[k], "valore": _unisci(valori[k], funzione), **({"chiave": k} if con_chiavi else {})}
              for k in _ordina_chiavi(list(valori))]
    per_data = ":" in per
    risultato.update(per=per, gruppi=(gruppi[-massimo:] if per_data else gruppi[:massimo]) if massimo else gruppi)
    if (massimo and len(gruppi) > massimo) or any(r.get("nota") for r in parziali):
        risultato["nota"] = nota_gruppi_tagliati(massimo or GRUPPI_MASSIMI, per_data)
    return risultato


def aggrega(vista, request, per="", misura="count", filtri=None, testo="", lista=None, con_chiavi=False, aziende=None,
            massimo=GRUPPI_MASSIMI):
    """{"misura", "per", "gruppi": [{"gruppo", "valore"[, "chiave"]}], "totale"} con i dati aggregati nel database;
    con `con_chiavi` ogni gruppo porta anche il valore grezzo, per aprire la lista filtrata su quel gruppo.
    Con `aziende` (vedi aziende_di) il consolidato di più aziende."""
    controlla_nascosti(vista, request, per, misura)
    if aziende:
        return _aggrega_aziende(vista, request, aziende, per, misura, filtri, testo, lista, con_chiavi, massimo)
    espressione, f_misura = _misura(vista, misura or "count")
    qs = filtra(vista, request, vista.get_queryset(request), testo, filtri, lista).order_by()
    if qs.query.distinct:                     # filtro su una relazione multipla: senza doppioni nelle somme
        qs = vista.model._default_manager.filter(pk__in=qs.values("pk"))
    totale = _numero(qs.aggregate(_v=espressione)["_v"], f_misura)
    risultato = {"vista": id_vista(vista), "misura": misura or "count", "totale": totale}
    if not per:
        return risultato
    nome, _, parte = per.partition(":")
    lookup, f, _ = _percorso(vista, nome, con_operatore=False, per_raggruppare=True, request=request)
    if parte and hasattr(f, "proprieta"):
        raise ErroreInterrogazione(f"«{nome}» è un campo personalizzato: si raggruppa per valore, senza :giorno, :mese "
                                   "o :anno (per un periodo filtra con gte e lte).")
    if parte:
        if parte not in TRONCATURE or not isinstance(f, (models.DateField, models.DateTimeField)):
            raise ErroreInterrogazione("«per» con :giorno, :settimana, :mese o :anno vale solo per i campi data.")
        chiave = TRONCATURE[parte](lookup)
    elif isinstance(f, models.DateTimeField):
        raise ErroreInterrogazione(f"Raggruppa «{nome}» per :giorno, :settimana, :mese o :anno.")
    elif isinstance(f, models.TextField):
        raise ErroreInterrogazione("Non si raggruppa per un testo lungo.")
    elif hasattr(f, "proprieta"):                       # il valore come testo; vuoto (null) e mai scritto: un gruppo
        vuoto = Q(**{f"{lookup}__isnull": True}) | Q(**{lookup: None})
        chiave = Case(When(vuoto, then=Value(None)), default=KT(lookup), output_field=models.CharField())
    else:
        chiave = F(lookup)
    righe = qs.annotate(_g=chiave).values("_g").annotate(_v=espressione)
    if massimo and parte:                       # per data, oltre il massimo restano i periodi più recenti (in ordine)
        righe = list(righe.order_by("-_g")[:massimo + 1])
        troppi, righe = len(righe) > massimo, righe[:massimo][::-1]
    else:                                       # massimo=None: tutti (i primi N veri, le serie lunghe)
        righe = list(righe.order_by("_g")[:massimo + 1] if massimo else righe.order_by("_g"))
        troppi, righe = bool(massimo) and len(righe) > massimo, righe[:massimo] if massimo else righe
    etichette = (_etichette_proprieta if hasattr(f, "proprieta") else
                 lambda f, valori: _etichette_gruppi(f, parte, valori))(f, [r["_g"] for r in righe])
    gruppi = [{"gruppo": etichette[r["_g"]], "valore": _numero(r["_v"], f_misura)} for r in righe]
    if con_chiavi:
        for g, r in zip(gruppi, righe):
            g["chiave"] = _chiave(r["_g"])
    risultato.update(per=per, gruppi=gruppi)
    if troppi:
        risultato["nota"] = nota_gruppi_tagliati(massimo, bool(parte))
    return risultato


def _campo_lista(vista, nome):
    try:
        return vista.model._meta.get_field(nome)
    except FieldDoesNotExist:
        return None


def _filtro_in_lista(vista, chiave, valore):
    """{parametro: valore} della lista per un filtro del grafico, o None se la lista non lo sa applicare uguale."""
    nome, _, operatore = chiave.partition("__")
    f = _campo_lista(vista, nome) if nome in (vista.list_filter or []) else None
    if f is None or isinstance(valore, (list, dict, tuple)) or "__" in operatore:
        return None
    data = isinstance(f, (models.DateField, models.DateTimeField))
    testo = str(valore).strip()
    if data:
        if operatore == "year" and testo.isdigit():
            return {f"f_{nome}_da": f"{testo}-01-01", f"f_{nome}_a": f"{testo}-12-31"}
        if not SOLO_DATA.fullmatch(testo):
            return None
        if operatore in ("", "exact"):
            return {f"f_{nome}_da": testo, f"f_{nome}_a": testo}
        return {"gte": {f"f_{nome}_da": testo}, "lte": {f"f_{nome}_a": testo}}.get(operatore)
    if operatore not in ("", "exact"):
        return None
    if isinstance(f, models.BooleanField):
        return {f"f_{nome}": "1" if valore in (True, "true", "True", "1", 1) else "0"}
    return {f"f_{nome}": testo}


def _unisci_parametri(parametri, nuovi):
    """Due limiti sullo stesso campo data (il filtro e il periodo del gruppo): vale l'intersezione."""
    for k, v in nuovi.items():
        if k in parametri and k.endswith("_da"):
            parametri[k] = max(parametri[k], v)
        elif k in parametri and k.endswith("_a"):
            parametri[k] = min(parametri[k], v)
        else:
            parametri[k] = v


def link_gruppo(vista, spec, chiave):
    """L'indirizzo della lista filtrata come il grafico e sul gruppo con quella chiave (il clic su un punto), o None se
    la lista non sa applicare tutto (un filtro con un operatore che non ha, un campo che non filtra, più aziende):
    un link che mostra altri record sarebbe una bugia. La ricerca libera diventa «q», che cerca negli stessi campi."""
    per = spec.get("per", "") or ""
    nome, _, parte = per.partition(":")
    if vista is None or chiave is None or nome not in (vista.list_filter or []) or spec.get("aziende"):
        return None
    try:
        filtri = _decodifica(spec.get("filtri"), "filtri")
    except ErroreInterrogazione:
        return None
    if not isinstance(filtri, dict):
        return None
    parametri_lista = dict(spec.get("lista") or {})
    if (testo := (spec.get("testo") or "").strip()):
        parametri_lista["q"] = testo
    for k, v in filtri.items():
        tradotto = _filtro_in_lista(vista, k, v)
        if tradotto is None:
            return None
        _unisci_parametri(parametri_lista, tradotto)
    if parte:
        try:
            inizio = datetime.date.fromisoformat(str(chiave))
        except ValueError:
            return None
        fine = avanti_periodo(inizio, parte) - datetime.timedelta(days=1)
        _unisci_parametri(parametri_lista, {f"f_{nome}_da": inizio.isoformat(), f"f_{nome}_a": fine.isoformat()})
    else:
        parametri_lista[f"f_{nome}"] = "1" if chiave is True else "0" if chiave is False else str(chiave)
    try:
        return vista.url("lista") + "?" + urlencode(parametri_lista)
    except Exception:
        return None


def ordina_gruppi(gruppi, per="", ordina="", primi=None):
    """I gruppi di aggrega ordinati e tagliati ai primi N. `ordina`: per valore («valore», «-valore»; anche il nome
    della misura o «totale», come lo chiamano i modelli) oppure per il campo del raggruppamento. Con `primi` e senza
    ordine esplicito, i più grandi."""
    ordina = (ordina or "").strip()
    discendente = ordina.startswith("-")
    chiave = ordina.lstrip("-")
    campo = (per or "").split(":", 1)[0]
    if chiave and chiave == campo:
        gruppi = sorted(gruppi, key=lambda g: str(g["gruppo"]), reverse=discendente)
    elif chiave or primi:
        gruppi = sorted(gruppi, key=lambda g: g["valore"] or 0, reverse=discendente or not chiave)
    if primi:
        try:
            primi = max(1, min(int(primi), GRUPPI_MASSIMI))
        except (TypeError, ValueError):
            raise ErroreInterrogazione("«primi» è un numero intero.")
        gruppi = gruppi[:primi]
    return list(gruppi)


def con_altro(coppie, primi):
    """[(etichetta, valore)]: le prime `primi` per valore più «Altro» con la somma delle restanti."""
    ordinate = sorted(coppie, key=lambda c: c[1] or 0, reverse=True)
    resto = ordinate[primi:]
    return ordinate[:primi] + ([("Altro", round(sum(v or 0 for _, v in resto), 2))] if resto else [])


def serie(gruppi, per, massimo=MAX_CATEGORIE):
    """[(etichetta, valore)] da disegnare: oltre `massimo` categorie le prime per valore più «Altro» (per le date:
    le ultime, in ordine di tempo)."""
    coppie = [(g["gruppo"], g["valore"]) for g in gruppi]
    if len(coppie) <= massimo:
        return coppie
    if ":" in per:
        return coppie[-massimo:]
    ordinate = sorted(coppie, key=lambda c: c[1], reverse=True)
    return ordinate[:massimo - 1] + [("Altro", round(sum(v for _, v in ordinate[massimo - 1:]), 2))]


def serie_con_chiavi(gruppi, per, massimo=MAX_CATEGORIE, ordine=""):
    """([(etichetta, valore)], [chiave o None]) da disegnare: come serie(), più la chiave grezza di ogni punto
    («Altro» non ne ha); con ordine="valore" le categorie vanno dalla più grande (le date restano in ordine di tempo)."""
    terne = [(g["gruppo"], g["valore"], g.get("chiave")) for g in gruppi]
    temporale = ":" in per
    if temporale:
        terne = [t for t in terne if t[2] is not None]   # i record senza data non hanno un posto sulla linea del tempo
    if len(terne) > massimo:
        if temporale:
            terne = terne[-massimo:]
        else:
            ordinate = sorted(terne, key=lambda t: t[1], reverse=True)
            terne = ordinate[:massimo - 1] + [("Altro", round(sum(v for _, v, _ in ordinate[massimo - 1:]), 2), None)]
    if ordine == "valore" and not temporale:
        terne.sort(key=lambda t: (t[0] == "Altro", -t[1]))
    return [(e, v) for e, v, _ in terne], [k for _, _, k in terne]


def calcola(spec, request):
    """La serie di una specifica di grafico: {"serie": [(etichetta, valore)], "chiavi", "totale", "misura", "per"}."""
    vista = vista_per_nome(spec["vista"], request)
    per = spec.get("per", "") or ""
    if not per:
        raise ErroreInterrogazione("Un grafico ha bisogno di «per»: un campo o una data (data:mese, data:anno…).")
    r = aggrega(vista, request, per, spec.get("misura", "count"), spec.get("filtri"), spec.get("testo", ""),
                spec.get("lista"), con_chiavi=True, aziende=aziende_di(request, spec.get("aziende")),
                massimo=None)                 # tutti: tagliando i primi 100 per nome il gruppo più grande poteva mancare
    if spec.get("primi") and ":" not in per:          # le prime N per valore più «Altro» (grafici dell'assistente)
        valori, chiavi = _primi_con_chiavi(r.get("gruppi", []), int(spec["primi"]))
    else:
        valori, chiavi = serie_con_chiavi(r.get("gruppi", []), per, int(spec.get("massimo") or MAX_CATEGORIE), spec.get("ordine", ""))
    return {"serie": valori, "chiavi": chiavi, "totale": r["totale"], "misura": r["misura"], "per": per}


def _primi_con_chiavi(gruppi, primi):
    ordinati = sorted(gruppi, key=lambda g: g["valore"] or 0, reverse=True)
    valori = con_altro([(g["gruppo"], g["valore"]) for g in ordinati], primi)
    return valori, [g.get("chiave") for g in ordinati[:primi]] + ([None] if len(ordinati) > primi else [])


# ---------- periodi e KPI ----------

PERIODI = {"giorno": TruncDay, "settimana": TruncWeek, "mese": TruncMonth, "anno": TruncYear}
MESI_BREVI = [m[:3] for m in MESI]


def inizio_periodo(data, periodo):
    if periodo == "anno":
        return data.replace(month=1, day=1)
    if periodo == "mese":
        return data.replace(day=1)
    if periodo == "settimana":
        return data - datetime.timedelta(days=data.weekday())
    return data


def avanti_periodo(data, periodo, passi=1):
    if periodo == "anno":
        return data.replace(year=data.year + passi)
    if periodo == "mese":
        mese = data.month - 1 + passi
        return data.replace(year=data.year + mese // 12, month=mese % 12 + 1, day=1)
    return data + datetime.timedelta(days=passi * (7 if periodo == "settimana" else 1))


def etichetta_periodo(data, periodo):
    if periodo == "anno":
        return str(data.year)
    if periodo == "mese":
        return f"{MESI_BREVI[data.month - 1]} {data.year}"
    if periodo == "settimana":
        return f"sett. {data:%d/%m}"
    return f"{data:%d/%m}"


def tratto_precedente(oggi, periodo):
    """Lo stesso tratto del periodo prima, con cui un KPI confronta il periodo in corso (che non è finito): dal suo
    inizio al giorno che corrisponde a oggi. Il 9 del mese, dal 1° al 9 del mese scorso (un mese più corto si ferma al
    suo ultimo giorno); di mercoledì, da lunedì a mercoledì della settimana scorsa; il 9 dicembre, dal 1° gennaio al 9
    dicembre dell'anno scorso (il 29 febbraio, al 28); oggi, ieri. (dal, al), compresi."""
    attuale = inizio_periodo(oggi, periodo)
    dal = avanti_periodo(attuale, periodo, -1)
    if periodo == "mese":
        return dal, dal.replace(day=min(oggi.day, (attuale - datetime.timedelta(days=1)).day))
    if periodo == "anno":
        return dal, (oggi.replace(year=oggi.year - 1, day=28) if (oggi.month, oggi.day) == (2, 29)
                     else oggi.replace(year=oggi.year - 1))
    return dal, dal + (oggi - attuale)


# come la card di un KPI nomina il periodo in corso e il tratto con cui si confronta (tratto_precedente)
NOMI_PERIODO = {"giorno": ("oggi", "ieri"), "settimana": ("questa settimana", "stessi giorni della settimana scorsa"),
                "mese": ("questo mese", "stessi giorni del mese scorso"),
                "anno": ("quest'anno", "stesso periodo dell'anno scorso")}


def _come_data(valore):
    if isinstance(valore, datetime.datetime):
        return timezone.localtime(valore).date() if timezone.is_aware(valore) else valore.date()
    return valore


def kpi(spec, request, storia=12):
    """Il numero di un KPI: la misura nel periodo in corso, quella dello stesso tratto del periodo prima (per il
    delta %: tratto_precedente) e gli ultimi `storia` periodi interi (per la sparkline), sul campo data della
    specifica; senza campo data, solo il totale.
    {"valore", "precedente", "delta", "storico": [(etichetta, valore)], "periodo", "unita"}
    Con spec["aziende"] il consolidato di più aziende (somme e conteggi sommati, medie da somma e conteggio)."""
    aziende = aziende_di(request, spec.get("aziende"))
    if aziende:
        return _kpi_aziende(spec, request, aziende, storia)
    vista = vista_per_nome(spec["vista"], request)
    misura = spec.get("misura", "count") or "count"
    controlla_nascosti(vista, request, misura, spec.get("data"))
    espressione, f_misura = _misura(vista, misura)
    unita = "€" if f_misura is not None and "€" in str(f_misura.verbose_name) else ""
    qs = filtra(vista, request, vista.get_queryset(request), spec.get("testo", ""), spec.get("filtri"), spec.get("lista")).order_by()
    if qs.query.distinct:
        qs = vista.model._default_manager.filter(pk__in=qs.values("pk"))
    data = spec.get("data", "") or ""
    if not data:
        return {"valore": _numero(qs.aggregate(_v=espressione)["_v"], f_misura), "precedente": None, "delta": None,
                "storico": [], "periodo": "", "unita": unita}
    periodo = spec.get("periodo", "mese") or "mese"
    if periodo not in PERIODI:
        raise ErroreInterrogazione("«periodo» è giorno, settimana, mese o anno.")
    lookup, f, _ = _percorso(vista, data, con_operatore=False, per_raggruppare=True)     # i periodi sono gruppi
    if not isinstance(f, (models.DateField, models.DateTimeField)):
        raise ErroreInterrogazione(f"«{data}» non è un campo data.")
    oggi = timezone.localdate()
    attuale = inizio_periodo(oggi, periodo)
    primo = avanti_periodo(attuale, periodo, -(storia - 1))
    campo = f"{lookup}__date" if isinstance(f, models.DateTimeField) else lookup
    righe = qs.filter(**{f"{campo}__gte": primo}).annotate(_p=PERIODI[periodo](lookup)).values("_p").annotate(_v=espressione).order_by("_p")
    valori = {_come_data(r["_p"]): _numero(r["_v"], f_misura) for r in righe if r["_p"] is not None}
    periodi = [avanti_periodo(primo, periodo, i) for i in range(storia)]
    dal, al = tratto_precedente(oggi, periodo)
    tratto = qs.filter(**{f"{campo}__gte": dal, f"{campo}__lte": al}).aggregate(_v=espressione)["_v"]
    valore, precedente = valori.get(attuale, 0), _numero(tratto, f_misura)
    delta = round((valore - precedente) * 100 / precedente, 1) if precedente else None
    return {"valore": valore, "precedente": precedente, "delta": delta, "periodo": periodo, "unita": unita,
            "storico": [(etichetta_periodo(p, periodo), valori.get(p, 0)) for p in periodi]}


def _kpi_aziende(spec, request, aziende, storia):
    base = {k: v for k, v in spec.items() if k != "aziende"}
    funzione, _, campo = (spec.get("misura") or "count").partition(":")
    if funzione == "avg":
        s = _kpi_aziende({**base, "misura": f"sum:{campo}"}, request, aziende, storia)
        c = _kpi_aziende({**base, "misura": "count"}, request, aziende, storia)
        dividi = lambda a, b: round(a / b, 2) if b else 0          # noqa: E731
        valore, precedente = dividi(s["valore"], c["valore"]), dividi(s["precedente"] or 0, c["precedente"] or 0)
        return {**s, "valore": valore, "precedente": precedente if s["precedente"] is not None else None,
                "delta": round((valore - precedente) * 100 / precedente, 1) if precedente else None,
                "storico": [(e, dividi(v, c["storico"][i][1])) for i, (e, v) in enumerate(s["storico"])]}
    parziali = [kpi(base, richiesta_di(request.user, a), storia) for a in aziende]
    primo = parziali[0]
    valore = _unisci([p["valore"] for p in parziali], funzione)
    precedente = None if primo["precedente"] is None else _unisci([p["precedente"] for p in parziali], funzione)
    storico = [(e, _unisci([p["storico"][i][1] for p in parziali], funzione)) for i, (e, _) in enumerate(primo["storico"])]
    return {**primo, "valore": valore, "precedente": precedente, "storico": storico, "aziende": [str(a) for a in aziende],
            "delta": round((valore - precedente) * 100 / precedente, 1) if precedente else None}


# ---------- per il costruttore ----------

def opzioni_vista(vista):
    """Che cosa si può chiedere a una vista: {"misure": [(valore, etichetta)], "raggruppamenti": [...], "date": [...]}
    dai campi leggibili; prima quelli che la vista stessa suggerisce (list_sum, list_group_by)."""
    campi = [f for f in campi_leggibili(vista) if not f.primary_key]
    misure = [("count", "Numero di record")]
    numerici = [f for f in campi if isinstance(f, (models.IntegerField, models.DecimalField, models.FloatField))
                and not isinstance(f, models.AutoField) and not f.is_relation]
    posizione_somme = {c: i for i, c in enumerate(vista.list_sum)}
    numerici.sort(key=lambda f: (posizione_somme.get(f.name, len(posizione_somme)), str(f.verbose_name).lower()))
    for f in numerici:
        nome = str(f.verbose_name)
        misure += [(f"sum:{f.name}", f"Somma di {nome}"), (f"avg:{f.name}", f"Media di {nome}")]
    raggruppamenti, date = [], []
    for f in campi:
        nome = str(f.verbose_name)
        if f.many_to_many or isinstance(f, (models.TextField, models.JSONField, models.FileField)):
            continue
        if isinstance(f, (models.DateField, models.DateTimeField)):
            date.append((f.name, nome))
            raggruppamenti += [(f"{f.name}:mese", f"{nome} (mese)"), (f"{f.name}:settimana", f"{nome} (settimana)"),
                               (f"{f.name}:anno", f"{nome} (anno)"), (f"{f.name}:giorno", f"{nome} (giorno)")]
        elif isinstance(f, (models.DecimalField, models.FloatField)):
            continue                                     # non si raggruppa per un importo
        elif f.is_relation or f.choices or isinstance(f, (models.BooleanField, models.CharField, models.IntegerField)):
            raggruppamenti.append((f.name, nome))
    posizione = {c: i for i, c in enumerate(vista.list_group_by)}     # prima quelli della vista, nel suo ordine
    raggruppamenti.sort(key=lambda c: (posizione.get(c[0], len(posizione)), c[1].lower()))
    return {"misure": misure, "raggruppamenti": raggruppamenti, "date": date}
