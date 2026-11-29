"""Guardia «dati senza fonti»: in chat, a voce (prima che la risposta venga letta) e nelle attività pianificate (che
arrivano in Discuss o per email senza che nessuno le abbia viste scrivere).

Se la risposta finale contiene cifre e nel turno non è riuscita nessuna lettura di dati, il motore chiede al modello
una volta di rifarla usando gli strumenti (o di dire che non lo sa, o che è conoscenza generale). Se anche la seconda è
senza fonti: in chat lo dice l'etichetta gialla sotto la risposta; a voce e nelle pianificate, dove nessuno la vede,
alla risposta si aggiunge un avviso. Una chiamata fallita non è una lettura: prima bastava a spegnere la guardia.

In chat scritta contano solo i numeri che la provenienza controlla (non orari, date, anni, numeri piccoli): un saluto o
«alle 13:30» non devono costare un richiamo. A voce e nelle pianificate qualunque cifra.

Le cifre che stanno già nella domanda, nel contesto (data, ora, giorni) o nei risultati degli strumenti non contano;
nelle pianificate solo quelle dell'esecuzione stessa (la chat è la stessa ogni giorno: i numeri di ieri non sono
letti oggi). La regola è del codice, non del modello: costa solo nel caso sbagliato. La pagina vocale aspetta a parlare
finché non sa se la risposta è appoggiata a dati (vedi parla.js), così una risposta scartata non viene letta.

Stessa idea per le classifiche e i totali costruiti leggendo i record uno per uno (`una_per_una`): si chiede una volta
di calcolarli con uno strumento che aggrega, poi lo dice l'etichetta (o il testo, a voce e nelle pianificate)."""
import re

from .models import Evento
from .provenienza import LINK, NON_FONTI

# cifre staccate da lettere e barre: «S00012», «PV/2026/0002» sono codici di documenti, non dati da verificare
CIFRE = re.compile(r"(?<![\w/])\d+(?:[.,:]\d+)*(?![\w/])")
MAX_ESEMPI = 5
RICHIAMO = ("Controllo automatico: la tua risposta contiene dati precisi ({esempi}) ma in questo turno non hai letto "
            "nessun dato con gli strumenti. Se sono dati dell'azienda (appuntamenti, importi, clienti, scadenze...) "
            "leggili con gli strumenti; se non puoi, di' chiaramente che non lo sai. Se sono conoscenza generale e non "
            "dati dell'azienda, rispondi di nuovo dicendolo. Non scusarti e non citare questo controllo: rispondi di "
            "nuovo all'utente, breve.")
AVVISO = "\n\nAttenzione: non ho trovato questi dati negli strumenti, verificali prima di usarli."

# ---------- classifiche e totali da record letti uno per uno ----------
# Il caso della revisione: tre ordini letti con leggi_record e poi «i 10 prodotti più venduti negli ordini confermati».
# Con una lettura che aggrega (anche una sola) il totale viene dal gestionale e la regola tace.
MINIMO_UNA_PER_UNA = 3                                # letture di record singoli della stessa vista
AGGREGANO = {"misura", "aggrega_record", "grafico", "tabella", "previsione"}
TOTALI = re.compile(r"\b(?:total[ei]|in tutto|complessiv[oaie]|somma|media|classifica|più vendut[oaie]|meno vendut[oaie]|"
                    r"più alt[oaie]|i primi \d+|top \d+|nel complesso|in totale)\b", re.IGNORECASE)
RICHIAMO_UNA_PER_UNA = ("Controllo automatico: hai letto {letti} record di «{vista}» uno per uno e la tua risposta dà totali "
                        "o una classifica. Calcolali con aggrega_record sulla vista giusta (o con misura, se c'è una misura "
                        "adatta), con i filtri della domanda; se non si possono calcolare, dillo. Non scusarti e non citare "
                        "questo controllo.")
AVVISO_UNA_PER_UNA = ("\n\nAttenzione: ho costruito questa risposta leggendo {letti} record uno per uno, non con un totale "
                      "calcolato dal gestionale: possono mancare dei dati.")

# ---------- grafico scritto come testo ----------
# Alcuni modelli scrivono il grafico come markup nel testo (<graph>{…}</graph>, un blocco JSON con «datasets», un
# blocco mermaid) invece di chiamare lo strumento grafico: in chat resta testo, niente disegno né clic sui record. Il
# motore chiede una volta di rifarlo con lo strumento; se resta, il markup si toglie (i numeri sono già nel testo).
_TAG_GRAFICO = re.compile(r"[ \t]*<(graph|chart|grafico)\b[^>]*>.*?</\1>[ \t]*\n?", re.S | re.I)
_BLOCCO = re.compile(r"[ \t]*```[ \t]*([\w-]*)[^\n]*\n(.*?)```[ \t]*\n?", re.S)
_MERMAID = re.compile(r"^\s*(pie|xychart(-beta)?|bar|line)\b", re.I)
RICHIAMO_GRAFICO = ("Controllo automatico: hai scritto il grafico come testo, ma in chat il testo non diventa un grafico. "
                    "Chiama lo strumento grafico con la stessa vista, raggruppamento, misura e filtri (o con "
                    "misura_aziendale) e poi commentalo in una frase, senza riscrivere il grafico. Non scusarti e non "
                    "citare questo controllo.")


def _blocco_grafico(linguaggio, corpo):
    linguaggio = linguaggio.lower()
    if linguaggio == "mermaid":
        return bool(_MERMAID.match(corpo))
    return linguaggio in ("", "json", "chart", "chartjs", "vega", "vega-lite") and '"datasets"' in corpo


def grafico_nel_testo(testo):
    testo = testo or ""
    return bool(_TAG_GRAFICO.search(testo)) or any(_blocco_grafico(m.group(1), m.group(2)) for m in _BLOCCO.finditer(testo))


def senza_grafico_testo(testo):
    """Il testo senza il markup dei grafici (resta il resto, con i numeri che il modello ha scritto)."""
    testo = _TAG_GRAFICO.sub("", testo or "")
    testo = _BLOCCO.sub(lambda m: "" if _blocco_grafico(m.group(1), m.group(2)) else m.group(0), testo)
    return re.sub(r"\n{3,}", "\n\n", testo).strip()


def richiama_grafico(conversazione, turno):
    Evento.objects.create(conversazione=conversazione, turno=turno, tipo=Evento.UTENTE, dati={
        "ruolo": "utente", "testo": RICHIAMO_GRAFICO, "richiamo": True})


def letture_riuscite(turno):
    """[(nome, argomenti)] delle chiamate del turno che hanno letto dati e sono andate a buon fine (non quelle che
    orientano o preparano scritture, né quelle finite in errore)."""
    chiamate, lette = {}, []
    for ev in Evento.objects.filter(turno=turno, tipo__in=[Evento.ASSISTENTE, Evento.STRUMENTO]).order_by("pk"):
        if ev.tipo == Evento.ASSISTENTE:
            chiamate.update({b.get("id"): b for b in ev.dati.get("blocchi", []) if b.get("tipo") == "strumento"})
            continue
        for r in ev.dati.get("risultati", []):
            b = chiamate.get(r.get("id"))
            if b and not r.get("errore") and b["nome"] not in NON_FONTI:
                lette.append((b["nome"], b.get("argomenti") if isinstance(b.get("argomenti"), dict) else {}))
    return lette


def _eventi_noti(turno):
    """Dove cercare le cifre già note: la chat (le domande di seguito usano i dati letti prima); per le pianificate solo
    l'esecuzione stessa."""
    qs = Evento.objects.filter(tipo__in=[Evento.UTENTE, Evento.STRUMENTO])
    qs = qs.filter(turno=turno) if turno.compito == "pianificate" else qs.filter(conversazione_id=turno.conversazione_id)
    return qs.order_by("-pk")[:300]


def sospetti(turno, testo, solo_da_verificare=False):
    """Le cifre della risposta che non vengono da nessuna parte: [] se il turno ha letto dati o se non ce ne sono.
    `solo_da_verificare` (chat scritta): solo i numeri che controlla la provenienza, non orari, anni, numeri piccoli."""
    if letture_riuscite(turno):
        return []
    from . import provenienza
    noti, valori = set(), []
    for ev in _eventi_noti(turno):
        if ev.dati.get("richiamo"):
            continue                                  # il richiamo stesso contiene le cifre sospette
        testi = [ev.dati.get("testo", "")] if ev.tipo == Evento.UTENTE else [
            str(r.get("contenuto", "")) for r in ev.dati.get("risultati", [])]
        for t in testi:
            noti.update(CIFRE.findall(t))
            valori.extend(v for _, v in provenienza.numeri(t, italiano=False))
            valori.extend(v for _, v in provenienza.numeri(t))
    from .motore import prompt                        # le istruzioni di Ada, come in provenienza.fonti_precedenti
    valori.extend(v for _, v in provenienza.numeri(prompt.sistema(None)))
    if solo_da_verificare:                            # con «circa» il margine della provenienza: guardia ed etichetta concordano
        candidate = [(scritto, approssimato) for scritto, _, approssimato in provenienza.da_verificare(testo)]
    else:
        candidate = [(cifra, False) for cifra in CIFRE.findall(LINK.sub(" ", testo or ""))]
    trovati = []
    for cifra, approssimato in candidate:
        if cifra in noti or cifra in trovati:
            continue
        valore = provenienza._valore(cifra) if ":" not in cifra else None        # «48.250,50» = 48250.5 nei dati
        if valore is not None and provenienza._trovato(valore, valori, approssimato):
            continue
        trovati.append(cifra)
    return trovati[:MAX_ESEMPI]


def richiama(conversazione, turno, cifre):
    """Il richiamo al modello: va nella storia del modello (non tra i messaggi della chat)."""
    Evento.objects.create(conversazione=conversazione, turno=turno, tipo=Evento.UTENTE, dati={
        "ruolo": "utente", "testo": RICHIAMO.format(esempi=", ".join(cifre)), "richiamo": True})


def una_per_una(turno, testo):
    """{"letti": N, "vista": etichetta} se la risposta dà totali o classifiche e il turno ha letto almeno MINIMO_UNA_PER_UNA
    record della stessa vista uno per uno senza nessuna lettura che aggrega; altrimenti None."""
    from . import provenienza
    if not TOTALI.search(testo or "") or not provenienza.numeri(testo):
        return None
    letture = letture_riuscite(turno)
    if any(nome in AGGREGANO for nome, _ in letture):
        return None
    per_vista = {}
    for nome, argomenti in letture:
        vista = argomenti.get("vista")
        if nome == "leggi_record" and vista and isinstance(vista, str):       # gli argomenti li scrive il modello
            per_vista[vista] = per_vista.get(vista, 0) + 1
    vista, letti = max(per_vista.items(), key=lambda v: v[1], default=("", 0))
    if letti < MINIMO_UNA_PER_UNA:
        return None
    return {"letti": letti, "vista": str(provenienza._vista(vista)[0])}


def richiama_una_per_una(conversazione, turno, trovata):
    Evento.objects.create(conversazione=conversazione, turno=turno, tipo=Evento.UTENTE, dati={
        "ruolo": "utente", "testo": RICHIAMO_UNA_PER_UNA.format(**trovata), "richiamo": True})


# ---------- «da ricordare»: ciò che uno strumento chiede di non tacere ----------
# Uno strumento può restituire {"da_ricordare": {"testo": "...", "segno": 6}}: se nella risposta finale il segno (un
# numero) non compare né in cifre né in lettere, la frase si aggiunge in coda. Esempio: l'agenda con 6 appuntamenti già
# passati e 4 da venire; il modello, a voce, diceva «hai 4 appuntamenti» tacendo i passati anche con l'istruzione.
NUMERI = ["zero", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "undici", "dodici",
          "tredici", "quattordici", "quindici", "sedici", "diciassette", "diciotto", "diciannove", "venti"]
DA_RICORDARE = re.compile(r'"da_ricordare":\s*(\{[^{}]*\})')


def _richieste(contenuto):
    import json
    try:
        dati = json.loads(contenuto)
        voce = dati.get("da_ricordare") if isinstance(dati, dict) else None
    except (TypeError, ValueError):                    # risultato troncato: si cerca il pezzo
        m = DA_RICORDARE.search(contenuto or "")
        try:
            voce = json.loads(m.group(1)) if m else None
        except ValueError:
            voce = None
    return [voce] if isinstance(voce, dict) and voce.get("testo") else []


def _detto(segno, testo):
    if segno is None:
        return False
    testo = (testo or "").lower()
    parole = {str(segno)} | ({NUMERI[segno]} if isinstance(segno, int) and 0 <= segno < len(NUMERI) else set())
    return any(re.search(rf"(?<![\w]){re.escape(p)}(?![\w])", testo) for p in parole)


def da_ricordare(turno, testo):
    """Le frasi da aggiungere alla risposta: quelle chieste dagli strumenti del turno e non dette."""
    frasi = []
    for ev in Evento.objects.filter(turno=turno, tipo=Evento.STRUMENTO).order_by("pk"):
        for r in ev.dati.get("risultati", []):
            if r.get("errore"):
                continue
            for voce in _richieste(r.get("contenuto")):
                if not _detto(voce.get("segno"), testo) and voce["testo"] not in frasi and voce["testo"] not in (testo or ""):
                    frasi.append(str(voce["testo"])[:300])
    return frasi


# ---------- «me lo ricorderò» senza ricorda ----------
# Nelle sonde del 27/11 il modello diceva «da ora in poi ricorderò» senza chiamare ricorda: alla chat dopo non lo sa.
# solo le promesse di ricordare per le prossime volte: «ho preso nota dell'appuntamento» non lo è
PROMESSA = re.compile(r"\b(?:(?:lo|la|li|le|me lo|me la|te lo) )?(?:ricorderò|terrò a mente)\b|\bme lo (?:segno|annoto)\b|"
                      r"\bda (?:ora|adesso|oggi) in poi (?:(?:lo|la|li|le|ti) )?(?:farò|userò|terrò|ricorderò|scriverò|"
                      r"risponderò|metterò|darò)\b", re.IGNORECASE)
APPENA_DECISA = 30                                    # minuti: un ricordo appena confermato o ancora da confermare
MEMORIA = {"ricorda", "correggi_ricordo", "dimentica_ricordo"}
RICHIAMO_RICORDO = ("Controllo automatico: hai detto che lo ricorderai, ma non hai usato lo strumento ricorda: senza, "
                    "alla prossima chat non lo saprai. Se l'utente ti ha chiesto di ricordarlo, chiama ricorda (lo "
                    "conferma lui); altrimenti non promettere di ricordarlo. Non scusarti e non citare questo controllo.")


def promessa_senza_ricorda(turno, testo, ammessi):
    """True se la risposta promette di ricordare, ricorda c'è, nel turno non è stato chiamato nessuno strumento della
    memoria e nella chat non c'è un ricordo appena confermato o in attesa («Fatto, me lo ricorderò» dopo il sì). Solo in
    chat: nelle pianificate nessuno potrebbe confermarlo."""
    if turno.compito != "chat" or "ricorda" not in ammessi or not PROMESSA.search(testo or ""):
        return False
    from datetime import timedelta

    from django.db.models import Q

    from .models import Proposta
    if Proposta.objects.filter(conversazione_id=turno.conversazione_id, strumento__in=MEMORIA).filter(
            Q(stato=Proposta.IN_ATTESA) | Q(decisa__gte=turno.iniziato - timedelta(minutes=APPENA_DECISA))).exists():
        return False
    for ev in Evento.objects.filter(turno=turno, tipo=Evento.ASSISTENTE):
        if any(b.get("nome") in MEMORIA for b in ev.dati.get("blocchi", []) if b.get("tipo") == "strumento"):
            return False
    return True


def richiama_ricordo(conversazione, turno):
    Evento.objects.create(conversazione=conversazione, turno=turno, tipo=Evento.UTENTE, dati={
        "ruolo": "utente", "testo": RICHIAMO_RICORDO, "richiamo": True})
