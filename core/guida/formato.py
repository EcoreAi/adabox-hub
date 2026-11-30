"""Il markdown delle guide: sezioni condizionate, e la resa in HTML (pagina) e in testo (Ada).

Pagina, testo per Ada e ricerca partono tutte da `prepara`: sezioni filtrate per la persona e «Le pagine» (le voci
d'elenco che cominciano con un link a una voce di menu) secondo il suo menu. Così le tre strade non possono divergere."""
import re
from dataclasses import dataclass, field
from typing import Callable

from django.urls import NoReverseMatch, reverse
from django.utils.html import escape
from django.utils.safestring import mark_safe

TITOLO = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
# le condizioni in fondo a un titolo: una o più {parola: valore}, tutte da soddisfare. Qualsiasi parola, così un tipo
# scritto male nasconde la sezione (non è soddisfatto) e il test di validità lo segnala
CONDIZIONE = re.compile(r"\{(\w+):\s*([^{}]*?)\s*\}")
CONDIZIONI_IN_FONDO = re.compile(r"(?:\s*\{\w+:\s*[^{}]*?\s*\})+\s*$")
MALFORMATA = "malformata"           # graffe rimaste nel titolo: condizione scritta male, la sezione si nasconde
RECINTO = re.compile(r"^\s*```")

# pagine del kernel che una guida può linkare oltre alle voci di menu dell'app
PAGINE_COMUNI = {"core:dashboard", "core:cerca", "core:profilo", "core:due_fattori", "core:attivita", "core:guida"}

ICONA = re.compile(r"\[\[icona ([\w-]+)\|([^\]\n]+)\]\]")
VOCE_MENU = re.compile(r"\[\[voce ([\w.:-]+)\]\]")       # messa da `prepara`: la voce di menu con il nome della persona
IMMAGINE = re.compile(r"!\[([^\]\n]*)\]\(static:([^\s)]+)\)")
LINK = re.compile(r"\[([^\]\[\n]+)\]\(([^\s)]+)\)")
LINK_URL = re.compile(r"\]\(url:([\w.:-]+)(?:\?[^\s)]*)?\)")   # con una query facoltativa: url:ai:chat?giro=1
LINK_GUIDA = re.compile(r"\]\(guida:([\w-]+)")
CODICE = re.compile(r"`([^`\n]+)`")
GRASSETTO = re.compile(r"\*\*(.+?)\*\*")
CORSIVO = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")
VOCE = re.compile(r"^(\s*[-*]\s+)(.*)$")
PASSO = re.compile(r"^(\s*\d+[.)]\s+)(.*)$")
INIZIA_CON_URL = re.compile(r"^\[([^\]\[\n]+)\]\(url:([\w.:-]+)\)")
SEPARATORE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
# i pezzi di una cella che possono contenere «|» senza essere un confine di colonna
NELLA_CELLA = re.compile(r"\[\[[^\]\n]*\]\]|`[^`\n]+`|!?\[[^\]\[\n]+\]\([^\s)]+\)")
SEGNAPOSTO = re.compile(r"\x00(\d+)\x00")


@dataclass
class ContestoGuida:
    utente: object
    azienda: object
    voci: dict = field(default_factory=dict)        # url_name -> (etichetta del menu della persona, url)
    guide: dict = field(default_factory=dict)       # slug -> url delle guide che vede
    verifica: Callable = lambda tipo, valore: False
    originali: dict = field(default_factory=dict)   # url_name -> etichetta della voce nel manifest (prima dei rinomi)


# ---------- condizioni e sezioni ----------

def _righe_con_titoli(testo):
    """(riga, livello, titolo) per ogni riga; livello e titolo solo per i titoli fuori dai blocchi di codice."""
    nel_codice = False
    for riga in testo.split("\n"):
        if RECINTO.match(riga):
            nel_codice = not nel_codice
            yield riga, 0, None
            continue
        m = None if nel_codice else TITOLO.match(riga)
        yield (riga, len(m.group(1)), m.group(2)) if m else (riga, 0, None)


def _condizioni_del_titolo(titolo):
    """(titolo senza condizioni, [(tipo, valore)]). Graffe che restano nel titolo: (MALFORMATA, titolo)."""
    m = CONDIZIONI_IN_FONDO.search(titolo)
    pulito, trovate = (titolo[:m.start()].rstrip(), CONDIZIONE.findall(m.group(0))) if m else (titolo, [])
    if "{" in pulito or "}" in pulito:
        trovate.append((MALFORMATA, titolo))
    return pulito, trovate


def condizioni(testo):
    """[(tipo, valore)] delle condizioni dei titoli, in ordine (con quelle scritte male come MALFORMATA)."""
    trovate = []
    for _riga, _livello, titolo in _righe_con_titoli(testo):
        if titolo is not None:
            trovate += _condizioni_del_titolo(titolo)[1]
    return trovate


def filtra(testo, verifica):
    """Il testo senza le sezioni con una condizione non soddisfatta (`verifica(tipo, valore)` falso; con più condizioni
    sullo stesso titolo valgono tutte; una scritta male nasconde sempre): la sezione va dal suo titolo al titolo
    successivo dello stesso livello o superiore. Dai titoli rimasti toglie le condizioni."""
    tenute, salta_da = [], None
    for riga, livello, titolo in _righe_con_titoli(testo):
        if titolo is not None:
            if salta_da is not None and livello <= salta_da:
                salta_da = None
            if salta_da is None:
                pulito, trovate = _condizioni_del_titolo(titolo)
                if any(tipo == MALFORMATA or not verifica(tipo, valore) for tipo, valore in trovate):
                    salta_da = livello
                    continue
                if trovate:
                    riga = f"{'#' * livello} {pulito}"
        if salta_da is None:
            tenute.append(riga)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(tenute)).strip("\n")


def _pagina_comune(nome):
    if nome not in PAGINE_COMUNI:
        return None
    try:
        return reverse(nome)
    except NoReverseMatch:
        return None


def _voce_tenuta(contenuto, contesto):
    """Una voce d'elenco: com'è se non comincia con un link url:; se comincia con una voce di menu, None quando la
    persona non la vede e altrimenti il segnaposto della voce (con il nome del suo menu); le pagine comuni restano."""
    m = INIZIA_CON_URL.match(contenuto)
    if not m:
        return contenuto
    nome = m.group(2)
    if nome in contesto.voci:
        return f"[[voce {nome}]]" + contenuto[m.end():]
    return contenuto if _pagina_comune(nome) else None


def prepara(testo, contesto):
    """Il testo della guida per la persona: sezioni filtrate e «Le pagine» secondo il suo menu (una voce d'elenco, con
    le sue righe di continuazione, sparisce se comincia con una voce di menu che la persona non vede)."""
    righe, tenute, i = filtra(testo, contesto.verifica).split("\n"), [], 0
    nel_codice = False
    while i < len(righe):
        riga = righe[i]
        if RECINTO.match(riga):
            nel_codice = not nel_codice
        m = None if nel_codice else (VOCE.match(riga) or PASSO.match(riga))
        if not m:
            tenute.append(riga)
            i += 1
            continue
        fine = i + 1
        while (fine < len(righe) and righe[fine].strip() and righe[fine].startswith((" ", "\t"))
               and not VOCE.match(righe[fine]) and not PASSO.match(righe[fine])):
            fine += 1
        tenuta = _voce_tenuta(m.group(2), contesto)
        if tenuta is not None:
            tenute.append(m.group(1) + tenuta)
            tenute += righe[i + 1:fine]
        i = fine
    return "\n".join(tenute)


# ---------- resa ----------

def _destinazione(url, contesto):
    """L'indirizzo vero di un link della guida, o None se resta testo."""
    if url.startswith("url:"):
        nome, _, query = url[4:].partition("?")
        base = contesto.voci[nome][1] if nome in contesto.voci else _pagina_comune(nome)
        return f"{base}?{query}" if base and query else base
    if url.startswith("guida:"):
        slug, _, ancora = url[6:].partition("#")
        if slug in contesto.guide:
            return contesto.guide[slug] + (f"#{ancora}" if ancora else "")
        return None
    if url.startswith(("https://", "http://", "#")):
        return url
    return None


def _etichetta(etichetta, url, contesto):
    """Il testo di un link url: a una voce di menu: se è il nome originale della voce, il nome che la persona vede nel
    menu (chi amministra può averla rinominata); un testo scritto apposta («la lista degli ordini») resta."""
    nome = url[4:].partition("?")[0] if url.startswith("url:") else ""
    if nome in contesto.voci and contesto.originali.get(nome, "").casefold() == etichetta.strip().casefold():
        return contesto.voci[nome][0]
    return etichetta


def _in_linea(testo, contesto):
    """Una riga di testo della guida in HTML: tutto escapato, poi icone, voci di menu, immagini, link, codice, grassetto,
    corsivo."""
    pezzi = []

    def tieni(html):
        pezzi.append(html)
        return f"\x00{len(pezzi) - 1}\x00"

    from .icone import icona
    testo = CODICE.sub(lambda m: tieni(f"<code>{escape(m.group(1))}</code>"), testo)
    testo = ICONA.sub(lambda m: tieni(icona(m.group(1), m.group(2))), testo)

    def voce(m):
        etichetta, url = contesto.voci.get(m.group(1), (m.group(1), ""))
        return tieni(f'<a href="{escape(url)}">{escape(etichetta)}</a>' if url else escape(etichetta))
    testo = VOCE_MENU.sub(voce, testo)

    def immagine(m):
        from theme.templatetags.tema import statico
        return tieni(f'<img class="gd-immagine" src="{escape(statico(m.group(2)))}" alt="{escape(m.group(1))}">')
    testo = IMMAGINE.sub(immagine, testo)

    def link(m):
        etichetta, url = m.group(1), m.group(2)
        etichetta = _etichetta(etichetta, url, contesto)
        dove = _destinazione(url, contesto)
        if dove is None:
            return tieni(escape(etichetta))
        esterno = ' target="_blank" rel="noopener"' if dove.startswith(("https://", "http://")) else ""
        return tieni(f'<a href="{escape(dove)}"{esterno}>{escape(etichetta)}</a>')
    testo = LINK.sub(link, testo)
    testo = escape(testo)
    testo = GRASSETTO.sub(r"<strong>\1</strong>", testo)
    testo = CORSIVO.sub(r"<em>\1</em>", testo)
    return SEGNAPOSTO.sub(lambda m: pezzi[int(m.group(1))], testo)


def semplice(testo, contesto):
    """Una riga senza sintassi della guida: icone e voci con il loro nome, link con il loro testo, senza segni."""
    testo = ICONA.sub(lambda m: m.group(2), testo)
    testo = VOCE_MENU.sub(lambda m: contesto.voci.get(m.group(1), (m.group(1), ""))[0], testo)
    testo = IMMAGINE.sub("", testo)
    testo = LINK.sub(lambda m: _etichetta(m.group(1), m.group(2), contesto), testo)
    return re.sub(r"[*_`]", "", testo)


def ancora(titolo, usate):
    """L'id di un titolo («Salvare un grafico» → «salvare-un-grafico», poi «-2» se si ripete)."""
    from django.utils.text import slugify
    titolo = ICONA.sub(lambda m: m.group(2), titolo)
    base = slugify(re.sub(r"[*_`]", "", LINK.sub(lambda m: m.group(1), titolo)))[:60].strip("-") or "sezione"
    usate[base] = usate.get(base, 0) + 1
    return base if usate[base] == 1 else f"{base}-{usate[base]}"


def _celle(riga):
    """Le celle di una riga di tabella: «|» dentro icone, codice e link non separa le colonne."""
    pezzi = []

    def tieni(m):
        pezzi.append(m.group(0))
        return f"\x01{len(pezzi) - 1}\x01"
    protetta = NELLA_CELLA.sub(tieni, riga.strip().strip("|"))
    return [re.sub(r"\x01(\d+)\x01", lambda m: pezzi[int(m.group(1))], c).strip() for c in protetta.split("|")]


def rendi(testo, contesto):
    """La guida in HTML, con le sole sezioni e pagine che la persona vede."""
    righe = prepara(testo, contesto).split("\n")
    html, usate, i = [], {}, 0
    while i < len(righe):
        riga = righe[i]
        if not riga.strip():
            i += 1
            continue
        if RECINTO.match(riga):
            fine = next((j for j in range(i + 1, len(righe)) if RECINTO.match(righe[j])), len(righe))
            html.append(f"<pre><code>{escape(chr(10).join(righe[i + 1:fine]))}</code></pre>")
            i = fine + 1
            continue
        if m := TITOLO.match(riga):
            livello = len(m.group(1))
            html.append(f'<h{livello} id="{ancora(m.group(2), usate)}">{_in_linea(m.group(2), contesto)}</h{livello}>')
            i += 1
            continue
        if VOCE.match(riga) or PASSO.match(riga):
            numerato = bool(PASSO.match(riga))
            schema = PASSO if numerato else VOCE
            voci = []
            while i < len(righe) and righe[i].strip():
                if (v := schema.match(righe[i])) and not (numerato is False and PASSO.match(righe[i])):
                    voci.append(v.group(2))
                elif voci and righe[i].startswith((" ", "\t")):
                    voci[-1] += " " + righe[i].strip()
                else:
                    break
                i += 1
            tag = 'ol class="gd-passi"' if numerato else "ul"
            elementi = "".join(f"<li>{_in_linea(t, contesto)}</li>" for t in voci)
            html.append(f"<{tag}>{elementi}</{tag.split()[0]}>")
            continue
        if riga.lstrip().startswith(">"):
            blocco = []
            while i < len(righe) and righe[i].lstrip().startswith(">"):
                blocco.append(righe[i].lstrip()[1:].strip())
                i += 1
            contenuto = " ".join(b for b in blocco if b)
            if contenuto.startswith("**Esempio.**"):
                html.append(f'<aside class="gd-esempio">{_in_linea(contenuto, contesto)}</aside>')
            else:
                html.append(f"<blockquote><p>{_in_linea(contenuto, contesto)}</p></blockquote>")
            continue
        if riga.lstrip().startswith("|") and i + 1 < len(righe) and SEPARATORE.match(righe[i + 1].strip()):
            testa = "".join(f"<th>{_in_linea(c, contesto)}</th>" for c in _celle(riga))
            corpo, i = [], i + 2
            while i < len(righe) and righe[i].lstrip().startswith("|"):
                corpo.append("<tr>" + "".join(f"<td>{_in_linea(c, contesto)}</td>" for c in _celle(righe[i])) + "</tr>")
                i += 1
            html.append(f'<table class="gd-tabella"><thead><tr>{testa}</tr></thead><tbody>{"".join(corpo)}</tbody></table>')
            continue
        paragrafo = []
        while (i < len(righe) and righe[i].strip() and not TITOLO.match(righe[i]) and not VOCE.match(righe[i])
               and not PASSO.match(righe[i]) and not righe[i].lstrip().startswith((">", "|")) and not RECINTO.match(righe[i])):
            paragrafo.append(righe[i].strip())
            i += 1
        html.append(f"<p>{_in_linea(' '.join(paragrafo), contesto)}</p>")
    return mark_safe("\n".join(html))


def in_testo(testo, contesto):
    """La guida per Ada: markdown con le sole sezioni e pagine che la persona vede, i link con gli indirizzi veri (o il
    solo testo), le icone con il loro nome, le immagini con la loro descrizione."""
    righe = []
    for riga in prepara(testo, contesto).split("\n"):
        riga = ICONA.sub(lambda m: m.group(2), riga)
        riga = IMMAGINE.sub(lambda m: f"[immagine: {m.group(1)}]", riga)

        def link(m):
            dove = _destinazione(m.group(2), contesto)
            etichetta = _etichetta(m.group(1), m.group(2), contesto)
            return f"[{etichetta}]({dove})" if dove else etichetta
        riga = LINK.sub(link, riga)
        # per ultime le voci di menu: il loro link ha già l'indirizzo vero e non va riletto come un link della guida
        righe.append(VOCE_MENU.sub(lambda m: "[{}]({})".format(*contesto.voci[m.group(1)]) if m.group(1) in contesto.voci else m.group(1), riga))
    return "\n".join(righe)


def riferimenti(testo):
    """I nomi usati nel testo, per il test di validità delle guide."""
    return {"url": LINK_URL.findall(testo), "icone": [m.group(1) for m in ICONA.finditer(testo)],
            "immagini": [m.group(2) for m in IMMAGINE.finditer(testo)], "guide": LINK_GUIDA.findall(testo)}
