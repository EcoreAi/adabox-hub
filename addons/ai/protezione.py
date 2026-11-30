"""Protezione dei dati personali verso i modelli cloud, con il servizio adabox-pii.

Il log degli eventi resta in chiaro (è nel nostro database). A ogni chiamata a un modello non locale i messaggi si
mascherano: i dati personali diventano segnaposto stabili per conversazione ([FULLNAME_1], [IBAN_1]...). La risposta
torna in chiaro prima di arrivare all'utente, al log e agli strumenti: testo in streaming, argomenti delle chiamate,
blocchi finali. Se il servizio non risponde, quell'anello della catena fallisce: niente testo in chiaro al cloud.
"""
import hashlib
import json
import logging
import re
import threading
import urllib.request
from collections import OrderedDict

from .gateway.tipi import ChiamataStrumento, ErroreModello, Fine, Testo

log = logging.getLogger("ai.protezione")

TIMEOUT = 30
MAX_CACHE = 2000
# Il servizio impiega circa mezzo secondo ogni 1.000 caratteri: oltre i 60.000 una chiamata sola superava i 30 secondi
# (i riassunti delle chat lunghe non sono mai riusciti). I testi lunghi vanno a pezzi, qualcuno alla volta.
PEZZO = 6000
SOVRAPPOSIZIONE = 200                           # ogni pezzo guarda un po' prima e un po' dopo il suo tratto
PARALLELI = 4                                   # oltre, il servizio non va più veloce (misurato il 28/11/2026)
ESCLUSI_DEFAULT = "DATE,TIME,AMOUNT,AGE,GENDER"
ISTRUZIONE = (
    "\n\nProtezione dei dati: alcuni dati personali (nomi, codici fiscali, IBAN, email, indirizzi...) ti arrivano "
    "come segnaposto tra parentesi quadre, es. [FULLNAME_1] o [EMAIL_2]. Ogni segnaposto indica sempre lo stesso "
    "valore: usalo così com'è nelle risposte e negli argomenti degli strumenti (l'utente vedrà il valore vero) e non "
    "chiedere di rivelarlo. Se la domanda dell'utente contiene un segnaposto, è una parola vera che ha scritto: "
    "rispondi su quella, cercandola con gli strumenti (es. cerca_conoscenza con il segnaposto, che lo strumento "
    "riceve in chiaro), e non spiegare che cos'è un segnaposto. "
    "Se l'indirizzo di un link ti arriva come segnaposto, lascialo con le parentesi: [testo]([URL_1]). Gli indirizzi "
    "che ti arrivano in chiaro (es. /grafici/pagina/3/) scrivili così come sono: non trasformarli in segnaposto e non "
    "inventarne.")
SEGNAPOSTO = re.compile(r"\[\s*([A-Za-z]+(?:_[A-Za-z]+)*)[\s_]+(\d+)\s*\]")
SEGNAPOSTO_COME_LINK = re.compile(r"\[\s*([A-Za-z]+(?:_[A-Za-z]+)*)[\s_]+(\d+)\s*\](?=\()")   # [ORG_1](/url)
LINK_SENZA_QUADRE = re.compile(r"\]\(\s*([A-Z]+(?:_[A-Z]+)*)_(\d+)\s*\)")
LINK_A_SEGNAPOSTO = re.compile(r"\[([^\[\]\n]*)\]\(\s*(\[[^\[\]()\n]{1,60}\])\s*\)")   # [testo]([URL_1]), [testo]([URL_ANALISI])
CHIAVE_JSON = re.compile(r'^"\s*:')
PAROLE = frozenset({"FULLNAME", "USERNAME", "ORG", "CITY", "PROVINCE"})
NUMERICHE = frozenset({"TELEPHONENUM", "CREDITCARDNUMBER", "IBAN", "CF", "PIVA", "IPADDR", "POD", "PDR", "DEVICE_ID",
                       "EMPLOYEE_ID", "ID_DOC", "BUSINESS_CODE", "SECRET", "TARGA", "CATASTO", "BUILDINGNUM",
                       "ZIPCODE", "DOCID", "DATE", "TIME", "AMOUNT", "AGE"})

_cache = OrderedDict()                          # sha1(testo + esclusi) -> [(inizio, fine, etichetta)]
_cache_lock = threading.Lock()


class ServizioNonDisponibile(Exception):
    pass


# ---------- servizio ----------

def impostazioni():
    from core import parametri
    try:
        url = (parametri.leggi("ai.url_pii") or "").strip().rstrip("/")
        esclusi = parametri.leggi("ai.pii_escludi")
    except KeyError:                                   # impostazioni non dichiarate (modulo non installato)
        return "", ()
    esclusi = ESCLUSI_DEFAULT if esclusi is None else esclusi
    return url, tuple(sorted({e.strip().upper() for e in str(esclusi).split(",") if e.strip()}))


def _analizza(url, testo, esclusi):
    """[(inizio, fine, etichetta)] sulle posizioni di `testo`. Il servizio lavora sul testo senza spazi ai bordi e,
    senza `include_mapping`, toglie il testo originale dai segmenti: si chiede e si controlla che i segmenti
    ricostruiscano esattamente il testo inviato (il valore in chiaro resta sulla rete interna)."""
    if not testo.strip():
        return []
    richiesta = urllib.request.Request(f"{url}/analyze", headers={"Content-Type": "application/json"},
                                       data=json.dumps({"text": testo, "exclude_tags": list(esclusi),
                                                        "include_mapping": True}).encode())
    try:
        with urllib.request.urlopen(richiesta, timeout=TIMEOUT) as risposta:
            segmenti = json.load(risposta)["segments"]
    except Exception as e:
        raise ServizioNonDisponibile(str(e)) from e
    inizio = len(testo) - len(testo.lstrip())
    spans, posizione = [], inizio
    for segmento in segmenti:
        pezzo = segmento.get("t")
        if pezzo is None:
            raise ServizioNonDisponibile("segmento senza testo originale")
        if segmento.get("label"):
            spans.append((posizione, posizione + len(pezzo), segmento["label"]))
        posizione += len(pezzo)
    if posizione - inizio != len(testo.strip()):
        raise ServizioNonDisponibile("i segmenti non ricostruiscono il testo inviato")
    return spans


# Risultati di sola struttura (nomi di viste, app, pagine, la data): nessun dato personale, ed erano metà del testo
# analizzato (revisione del 27/11/2026, velocità 1)
STRUTTURA = {"elenco_viste", "app_disponibili", "data_e_ora"}       # testi fissi del codice, senza nomi scritti da persone
GIORNI_ANALISI = 30                             # quanto restano salvate le analisi
PULIZIA_OGNI = 0.02                             # probabilità, a ogni salvataggio, di togliere quelle più vecchie
SALVA_DA = 500                                  # caratteri: i testi più corti si analizzano in un attimo, non si salvano


def _chiave(testo, esclusi):
    return hashlib.sha1(("|".join(esclusi) + "\0" + testo).encode()).hexdigest()


def _in_memoria(chiave):
    with _cache_lock:
        if chiave in _cache:
            _cache.move_to_end(chiave)
            return _cache[chiave]
    return None


def _ricorda(chiave, risultato):
    with _cache_lock:
        _cache[chiave] = risultato
        while len(_cache) > MAX_CACHE:
            _cache.popitem(last=False)


def _dal_database(chiavi):
    """{chiave: span} salvati da qualunque processo. Solo dal thread che chiama: nei thread del servizio niente database."""
    if not chiavi:
        return {}
    from .models import AnalisiDatiPersonali
    try:
        return {a: [tuple(s) for s in spans] for a, spans in
                AnalisiDatiPersonali.objects.filter(impronta__in=list(chiavi)).values_list("impronta", "spans")}
    except Exception:                                  # la cache è un di più: senza database si va al servizio
        log.debug("analisi salvate non leggibili", exc_info=True)
        return {}


def _nel_database(risultati):
    if not risultati:
        return
    from .models import AnalisiDatiPersonali
    try:
        AnalisiDatiPersonali.objects.bulk_create([AnalisiDatiPersonali(impronta=c, spans=[list(s) for s in r])
                                                  for c, r in risultati.items()], ignore_conflicts=True)
        import random
        if random.random() < PULIZIA_OGNI:             # ogni tanto via le analisi vecchie: la tabella non cresce per sempre
            from datetime import timedelta

            from django.utils import timezone
            AnalisiDatiPersonali.objects.filter(creata__lt=timezone.now() - timedelta(days=GIORNI_ANALISI)).delete()
    except Exception:
        log.debug("analisi non salvate", exc_info=True)


def _con_cache(url, testo, esclusi):
    """Un pezzo di testo, con la sola memoria del processo (gira anche nei thread del servizio)."""
    chiave = _chiave(testo, esclusi)
    if (risultato := _in_memoria(chiave)) is not None:
        return risultato
    risultato = _analizza(url, testo, esclusi)
    _ricorda(chiave, risultato)
    return risultato


def _pezzi(testo):
    """[(inizio, fine)]: pezzi di al più PEZZO caratteri, tagliati a fine riga o, se non c'è, a uno spazio."""
    limiti, inizio = [], 0
    while len(testo) - inizio > PEZZO:
        fine = inizio + PEZZO
        taglio = testo.rfind("\n", inizio + PEZZO // 2, fine)
        if taglio < 0:
            taglio = testo.rfind(" ", inizio + PEZZO // 2, fine)
        taglio = taglio if taglio > inizio else fine
        limiti.append((inizio, taglio))
        inizio = taglio
    limiti.append((inizio, len(testo)))
    return limiti


def spans(url, testo, esclusi):
    """Gli span dei dati personali di un testo: dalla memoria del processo, poi dal database (l'analisi la ritrova ogni
    processo, anche dopo un riavvio: prima un aggiornamento faceva rianalizzare tutta la storia, 25 s per 50.000
    caratteri), poi dal servizio."""
    chiave = _chiave(testo, esclusi)
    if (risultato := _in_memoria(chiave)) is not None:
        return risultato
    if len(testo) >= SALVA_DA and (salvato := _dal_database([chiave]).get(chiave)) is not None:
        _ricorda(chiave, salvato)
        return salvato
    risultato = _calcola(url, testo, esclusi)
    _ricorda(chiave, risultato)
    if len(testo) >= SALVA_DA:
        _nel_database({chiave: risultato})
    return risultato


def prepara(url, testi, esclusi):
    """Analizza insieme, PARALLELI alla volta, i testi non ancora noti: i risultati nuovi di un passo andavano al
    servizio uno dopo l'altro. Database solo qui, nel thread che chiama."""
    da_fare = {}
    for testo in testi:
        if testo and testo.strip() and _in_memoria(chiave := _chiave(testo, esclusi)) is None:
            da_fare[chiave] = testo
    for chiave, risultato in _dal_database([c for c, t in da_fare.items() if len(t) >= SALVA_DA]).items():
        _ricorda(chiave, risultato)
        da_fare.pop(chiave)
    if not da_fare:
        return
    from concurrent.futures import ThreadPoolExecutor
    voci = list(da_fare.items())
    try:
        with ThreadPoolExecutor(min(PARALLELI, len(voci))) as esecutore:
            risultati = list(esecutore.map(lambda v: _calcola(url, v[1], esclusi), voci))
    except ServizioNonDisponibile:                      # un'ottimizzazione: ci pensano le chiamate normali (e l'errore)
        return
    nuovi = {}
    for (chiave, testo), risultato in zip(voci, risultati):
        _ricorda(chiave, risultato)
        if len(testo) >= SALVA_DA:
            nuovi[chiave] = risultato
    _nel_database(nuovi)


def _calcola(url, testo, esclusi):
    """Un testo lungo
    va al servizio a pezzi, PARALLELI alla volta. Ogni pezzo si allarga di SOVRAPPOSIZIONE caratteri da tutte e due le
    parti e tiene i dati che toccano il suo tratto; i tratti accavallati dello stesso dato trovati da due pezzi si
    uniscono, così un dato tagliato a metà (un CSV, un JSON senza spazi) si maschera tutto."""
    if len(testo) <= PEZZO:
        return _analizza(url, testo, esclusi)
    from concurrent.futures import ThreadPoolExecutor
    limiti = _pezzi(testo)

    def analizza(limite):
        da = max(0, limite[0] - SOVRAPPOSIZIONE)
        return da, _con_cache(url, testo[da:limite[1] + SOVRAPPOSIZIONE], esclusi)
    with ThreadPoolExecutor(min(PARALLELI, len(limiti))) as esecutore:
        risultati = list(esecutore.map(analizza, limiti))
    trovati = []
    for (inizio, fine), (da, pezzo) in zip(limiti, risultati):
        trovati += [(da + a, da + b, etichetta) for a, b, etichetta in pezzo if da + a < fine and da + b > inizio]
    uniti = []
    for a, b, etichetta in sorted(trovati):
        if uniti and a < uniti[-1][1]:                       # accavallato al precedente: un dato solo
            uniti[-1] = (uniti[-1][0], max(uniti[-1][1], b), uniti[-1][2])
        else:
            uniti.append((a, b, etichetta))
    return uniti


def _numerico(valore):
    cifre = "".join(c for c in valore if c not in " .,/-+")
    return bool(cifre) and cifre.isdigit()


def _sembra_codice(valore, etichetta):
    v = valore.strip()
    if any(c.isdigit() for c in v):
        return True
    if " " in v:
        return False
    if any(c in "_/.\\#:" for c in v):
        return True
    if "-" in v and any(parte.isupper() and len(parte) >= 2 for parte in v.split("-")):     # SYN-KIT, non Anna-Maria
        return True
    return etichetta in ("ORG", "USERNAME") and v.isupper() and len(v) <= 4


NOTI_SECONDI = 300
_noti = {"quando": None, "propri": frozenset(), "utenti": frozenset()}       # None: mai calcolati


def _nomi_noti():
    """(nomi propri dell'istanza, username degli utenti), in minuscolo, ricalcolati ogni 5 minuti. I nomi propri sono
    le aziende dell'istanza e il marchio, con le loro parole: non sono dati personali di nessuno."""
    import time
    adesso = time.monotonic()
    # monotonic() parte dall'accensione della macchina: con «0» come inizio, nei primi 5 minuti di vita del server
    # (o del runner della CI) la lista restava vuota e il nome dell'azienda veniva mascherato
    if _noti["quando"] is None or adesso - _noti["quando"] > NOTI_SECONDI:
        from django.conf import settings
        from django.contrib.auth import get_user_model

        from core.models import Azienda
        nomi = [*Azienda.objects.values_list("nome", flat=True), getattr(settings, "THEME", {}).get("brand") or "", "adabox"]
        propri = set()
        for nome in nomi:
            nome = (nome or "").strip().lower()
            if nome:
                propri.add(nome)
                propri.update(p for p in re.findall(r"\w{3,}", nome))
        utenti = {u.lower() for u in get_user_model().objects.values_list("username", flat=True)}
        _noti.update(quando=adesso, propri=frozenset(propri), utenti=frozenset(utenti))
    return _noti["propri"], _noti["utenti"]


def _non_personale(valore, etichetta):
    """Il nome dell'azienda o del marchio preso per un'organizzazione o un nome utente, o un «nome utente» che non è
    lo username di nessuno (es. «adabox» in «che cos'è adabox?»): da non mascherare."""
    if etichetta not in ("ORG", "USERNAME"):
        return False
    try:
        propri, utenti = _nomi_noti()
    except Exception:                                    # database non pronto: meglio mascherare
        return False
    v = " ".join(valore.lower().split())
    if v in propri:
        return True
    return etichetta == "USERNAME" and v not in utenti


def _di_un_utente(valore):
    """Se il valore è lo username di qualcuno: allora si maschera sempre, anche con punti, trattini o cifre (il nome
    utente di chi scrive è in ogni messaggio, nel contesto)."""
    try:
        return " ".join(valore.lower().split()) in _nomi_noti()[1]
    except Exception:                                    # database non pronto: decide il resto di plausibile
        return False


def plausibile(testo, inizio, fine, etichetta):
    """Scarta le rilevazioni tipiche dei risultati degli strumenti: chiavi JSON, codici presi per nomi, numeri presi
    per dati personali di tipo "a parole", i nomi dell'azienda e i «nomi utente» che non sono di nessun utente."""
    valore = testo[inizio:fine]
    if inizio > 0 and testo[inizio - 1] == '"' and CHIAVE_JSON.match(testo[fine:fine + 4]):
        return False
    if etichetta == "USERNAME" and _di_un_utente(valore):
        return True                                      # «m.rossi», «mrossi82»: sembrano codici, ma sono persone
    if etichetta not in NUMERICHE and _numerico(valore):
        return False
    if etichetta in PAROLE and _sembra_codice(valore, etichetta):
        return False
    if _non_personale(valore, etichetta):
        return False
    return bool(valore.strip())


# ---------- segnaposto ----------

class Vault:
    """Segnaposto ↔ valore di una conversazione: lo stesso valore (maiuscole e spazi a parte) ha sempre lo stesso
    segnaposto, anche con etichette diverse."""

    def __init__(self, mappa=None):
        self.mappa = dict(mappa or {})                       # "[FULLNAME_1]" -> "Mario Rossi"
        self._per_valore = {self._norma(v): s for s, v in self.mappa.items()}
        self._contatori = {}
        for s in self.mappa:
            m = SEGNAPOSTO.fullmatch(s)
            if m:
                self._contatori[m.group(1)] = max(self._contatori.get(m.group(1), 0), int(m.group(2)))
        self.nuovi = 0

    @staticmethod
    def _norma(valore):
        return " ".join(valore.split()).casefold()

    def segnaposto(self, etichetta, valore):
        chiave = self._norma(valore)
        if chiave not in self._per_valore:
            etichetta = etichetta.upper()
            self._contatori[etichetta] = self._contatori.get(etichetta, 0) + 1
            s = f"[{etichetta}_{self._contatori[etichetta]}]"
            self._per_valore[chiave], self.mappa[s] = s, valore
            self.nuovi += 1
        return self._per_valore[chiave]

    def smaschera(self, testo):
        """(testo in chiaro, segnaposto sconosciuti) — tollera [fullname 1], [ FULLNAME_1 ] e i link senza quadre."""
        sconosciuti = 0

        def valore(etichetta, numero, originale):
            nonlocal sconosciuti
            s = f"[{etichetta.upper()}_{numero}]"
            if s in self.mappa:
                return self.mappa[s]
            sconosciuti += 1
            return originale
        def link(m):
            # un link verso qualcosa tra quadre che non è un segnaposto noto: il modello l'ha inventato al posto di un
            # indirizzo che non conosceva o che gli era arrivato in chiaro ([URL_1], [URL_ANALISI]). Resta il testo del
            # link, non un «link» che non si può aprire
            nonlocal sconosciuti
            noto = SEGNAPOSTO.fullmatch(m.group(2))
            s = f"[{noto.group(1).upper()}_{noto.group(2)}]" if noto else ""
            if s in self.mappa:
                return f"[{m.group(1)}]({self.mappa[s]})"
            sconosciuti += 1
            return m.group(1)
        testo = LINK_A_SEGNAPOSTO.sub(link, testo)
        testo = LINK_SENZA_QUADRE.sub(lambda m: "](" + valore(m.group(1), m.group(2), m.group(0)[2:-1]) + ")", testo)
        testo = SEGNAPOSTO_COME_LINK.sub(lambda m: "[" + valore(m.group(1), m.group(2), m.group(0)[1:-1]) + "]", testo)
        testo = SEGNAPOSTO.sub(lambda m: valore(m.group(1), m.group(2), m.group(0)), testo)
        return testo, sconosciuti


def maschera_testo(testo, vault, url, esclusi):
    if not testo or not testo.strip():
        return testo, 0
    pezzi, posizione, trovati = [], 0, 0
    for inizio, fine, etichetta in sorted(spans(url, testo, esclusi)):
        if inizio < posizione or not plausibile(testo, inizio, fine, etichetta):
            continue
        pezzi.append(testo[posizione:inizio])
        pezzi.append(vault.segnaposto(etichetta, testo[inizio:fine]))
        posizione, trovati = fine, trovati + 1
    pezzi.append(testo[posizione:])
    return "".join(pezzi), trovati


def _mappa_stringhe(valore, funzione):
    if isinstance(valore, str):
        return funzione(valore)
    if isinstance(valore, list):
        return [_mappa_stringhe(v, funzione) for v in valore]
    if isinstance(valore, dict):
        return {k: _mappa_stringhe(v, funzione) for k, v in valore.items()}
    return valore


# ---------- protezione di una chiamata ----------

class Protezione:
    """Una per turno: sa se un modello va protetto, maschera la richiesta e smaschera ciò che torna."""

    def __init__(self, conversazione=None, url=None, esclusi=None):
        self._url, self._esclusi = url, esclusi             # None = dalle impostazioni, lette solo se servono
        self.conversazione = conversazione
        self.vault = Vault(getattr(conversazione, "segnaposto", None))
        self.protetti = set()                                # segnaposto usati in questo turno
        self.sconosciuti = 0
        self.ultima_mascherata = False
        self._nomi = {}                                      # id della chiamata → strumento, per i risultati di struttura

    def _impostazioni(self):
        if self._url is None:
            self._url, self._esclusi = impostazioni()
        return self._url, tuple(self._esclusi or ())

    @property
    def url(self):
        return self._impostazioni()[0]

    @property
    def esclusi(self):
        return self._impostazioni()[1]

    @property
    def attiva(self):
        return bool(self.url)

    def serve(self, modello):
        return not modello.provider.locale and self.attiva

    def _testo(self, testo):
        mascherato, _ = maschera_testo(testo, self.vault, self.url, self.esclusi)
        for etichetta, numero in SEGNAPOSTO.findall(mascherato):
            if f"[{etichetta}_{numero}]" in self.vault.mappa:
                self.protetti.add(f"[{etichetta}_{numero}]")
        return mascherato

    def _con_valori_noti(self, testo):
        """Negli argomenti delle chiamate passate: i valori già nel vault tornano segnaposto (senza servizio). A parole
        intere e senza badare alle maiuscole: «mario rossi» è lo stesso Mario Rossi, e «Ada» non è dentro «Adamo»."""
        for s, v in sorted(self.vault.mappa.items(), key=lambda x: -len(x[1])):
            if len(v) >= 3 and v.lower() in testo.lower():
                testo = re.sub(rf"(?<!\w){re.escape(v)}(?!\w)", lambda m: s, testo, flags=re.IGNORECASE)
        return testo

    def _argomento(self, testo):
        """Un argomento di una chiamata passata: i valori già noti e poi, come per il resto del testo, il servizio.
        Gli argomenti scritti da un modello locale (in chiaro) o prima che la protezione fosse accesa non devono
        arrivare così a un modello cloud che riprende la chat."""
        testo = self._con_valori_noti(testo)
        return self._testo(testo) if len(testo) >= 4 and re.search(r"[^\W\d_]{3}", testo) else testo

    def richiesta(self, richiesta, mascherata, provider=""):
        """La richiesta per un anello: mascherata (modelli cloud) o in chiaro, con i blocchi nativi coerenti.

        I blocchi nativi di una risposta tornano solo al fornitore che li ha scritti (`provider`, il tipo del provider
        dell'anello) e con la stessa politica. Gli altri adattatori leggono «blocchi», che per una risposta mascherata
        sono già in chiaro (è il testo mostrato all'utente): senza i nativi `_messaggio` li maschera di nuovo. Prima
        restavano com'erano, e una chat cominciata con Claude arrivava in chiaro alla riserva di un altro fornitore."""
        messaggi = []
        for m in richiesta["messaggi"]:
            if m["ruolo"] == "assistente" and m.get("nativo") and (
                    bool(m.get("mascherato")) != mascherata or m["nativo"].get("provider") != provider):
                m = {k: v for k, v in m.items() if k != "nativo"}           # di un altro fornitore o dell'altra politica
            messaggi.append(m)
        if not mascherata:
            return {**richiesta, "messaggi": messaggi}
        # i nomi degli strumenti dalle chiamate del messaggio subito prima: gli id si ripetono tra un passo e l'altro
        # (chiamata_0 di un fornitore che non li manda), e un elenco unico confonderebbe un risultato con un altro
        self._nomi, chiamate = {}, {}
        for m in messaggi:
            if m["ruolo"] == "assistente":
                chiamate = {b.get("id"): b.get("nome") for b in m.get("blocchi", []) if b.get("tipo") == "strumento"}
            elif m["ruolo"] == "strumento":
                self._nomi[id(m)] = chiamate
        try:
            prepara(self.url, self._da_analizzare(messaggi), self.esclusi)
            protetti = [self._messaggio(m) for m in messaggi]
        except ServizioNonDisponibile as e:
            log.warning("servizio PII non disponibile: %s", e)
            raise ErroreModello("PII", "il servizio di protezione dei dati personali non risponde")
        self._salva()
        return {**richiesta, "sistema": richiesta["sistema"] + ISTRUZIONE, "messaggi": protetti}

    def _struttura(self, m, r):
        return self._nomi.get(id(m), {}).get(r.get("id")) in STRUTTURA

    def _da_analizzare(self, messaggi):
        """I testi che _messaggio analizzerà: si preparano insieme prima (prepara)."""
        testi = []
        for m in messaggi:
            if m["ruolo"] == "utente":
                testi.append(m["testo"])
            elif m["ruolo"] == "strumento":
                testi += [r["contenuto"] for r in m["risultati"] if not self._struttura(m, r)]
            elif not m.get("nativo"):
                testi += [b["testo"] for b in m["blocchi"] if b["tipo"] == "testo"]
        return testi

    def _messaggio(self, m):
        if m["ruolo"] == "utente":
            return {**m, "testo": self._testo(m["testo"])}
        if m["ruolo"] == "strumento":
            return {**m, "risultati": [r if self._struttura(m, r) else {**r, "contenuto": self._testo(r["contenuto"])}
                                       for r in m["risultati"]]}
        if m.get("nativo"):                                  # torna a chi l'ha scritto, già mascherato allora (vedi richiesta)
            return m
        blocchi = []
        for b in m["blocchi"]:
            if b["tipo"] == "testo":
                blocchi.append({**b, "testo": self._testo(b["testo"])})
            else:
                blocchi.append({**b, "argomenti": _mappa_stringhe(b["argomenti"], self._argomento)})
        return {**m, "blocchi": blocchi}

    def _salva(self):
        if self.conversazione is not None and self.vault.nuovi and self.conversazione.pk:
            type(self.conversazione).objects.filter(pk=self.conversazione.pk).update(segnaposto=self.vault.mappa)
            self.conversazione.segnaposto = dict(self.vault.mappa)
            self.vault.nuovi = 0

    def smaschera(self, testo):
        chiaro, sconosciuti = self.vault.smaschera(testo)
        self.sconosciuti += sconosciuti
        return chiaro

    def flusso(self, pezzi):
        """I pezzi di un modello protetto, in chiaro. Il testo da un «[» aperto resta nel buffer finché il segnaposto
        non si chiude (o supera 40 caratteri): un segnaposto può arrivare spezzato su più pezzi."""
        buffer = ""
        for pezzo in pezzi:
            if isinstance(pezzo, Testo):
                buffer += pezzo.testo
                trattieni = None
                aperta = buffer.rfind("[")
                if aperta >= 0 and "]" not in buffer[aperta:] and len(buffer) - aperta <= 40:
                    trattieni = aperta
                link = buffer.rfind("](")
                if link >= 0 and ")" not in buffer[link:] and len(buffer) - link <= 40:
                    testo_link = buffer.rfind("[", 0, link)           # anche il testo del link: [[ORG_1]](url)
                    if testo_link >= 0 and link - testo_link <= 40:
                        link = testo_link
                    trattieni = link if trattieni is None else min(trattieni, link)
                pronto, buffer = (buffer[:trattieni], buffer[trattieni:]) if trattieni is not None else (buffer, "")
                if pronto:
                    yield Testo(self.smaschera(pronto))
                continue
            if buffer:
                yield Testo(self.smaschera(buffer))
                buffer = ""
            if isinstance(pezzo, ChiamataStrumento):
                yield ChiamataStrumento(pezzo.id, pezzo.nome, _mappa_stringhe(pezzo.argomenti, self.smaschera))
            elif isinstance(pezzo, Fine):
                blocchi = [{**b, "testo": self.smaschera(b["testo"])} if b["tipo"] == "testo" else
                           {**b, "argomenti": _mappa_stringhe(b["argomenti"], self.smaschera)} for b in pezzo.blocchi]
                yield Fine(pezzo.motivo, blocchi, pezzo.nativo)
            else:
                yield pezzo
        if buffer:
            yield Testo(self.smaschera(buffer))
