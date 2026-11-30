"""Il markdown delle guide: sezioni condizionate, e la resa in HTML (pagina) e in testo (Ada)."""
import re

TITOLO = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
# le condizioni in fondo a un titolo: una o più {parola: valore}, tutte da soddisfare. Qualsiasi parola, così una
# scritta male nasconde la sezione (il tipo sconosciuto non è soddisfatto) e il test di validità la segnala, invece di
# comparire tra le parole del titolo
CONDIZIONE = re.compile(r"\{(\w+):\s*([^{}]*?)\s*\}")
CONDIZIONI_IN_FONDO = re.compile(r"(?:\s*\{\w+:\s*[^{}]*?\s*\})+\s*$")
RECINTO = re.compile(r"^\s*```")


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


def condizioni(testo):
    """[(tipo, valore)] delle condizioni dei titoli, in ordine."""
    trovate = []
    for _riga, _livello, titolo in _righe_con_titoli(testo):
        if titolo is not None and (m := CONDIZIONI_IN_FONDO.search(titolo)):
            trovate += CONDIZIONE.findall(m.group(0))
    return trovate


def filtra(testo, verifica):
    """Il testo senza le sezioni con una condizione non soddisfatta (`verifica(tipo, valore)` falso; con più condizioni
    sullo stesso titolo valgono tutte): la sezione va dal suo titolo al titolo successivo dello stesso livello o
    superiore. Dai titoli rimasti toglie le condizioni."""
    tenute, salta_da = [], None
    for riga, livello, titolo in _righe_con_titoli(testo):
        if titolo is not None:
            if salta_da is not None and livello <= salta_da:
                salta_da = None
            if salta_da is None and (m := CONDIZIONI_IN_FONDO.search(titolo)):
                if not all(verifica(tipo, valore) for tipo, valore in CONDIZIONE.findall(m.group(0))):
                    salta_da = livello
                    continue
                riga = f"{'#' * livello} {titolo[:m.start()].rstrip()}"
        if salta_da is None:
            tenute.append(riga)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(tenute)).strip("\n")


# ---------- resa ----------

from dataclasses import dataclass, field  # noqa: E402
from typing import Callable  # noqa: E402

from django.urls import NoReverseMatch, reverse  # noqa: E402
from django.utils.html import escape  # noqa: E402
from django.utils.safestring import mark_safe  # noqa: E402

# pagine del kernel che una guida può linkare oltre alle voci di menu dell'app
PAGINE_COMUNI = {"core:dashboard", "core:cerca", "core:profilo", "core:due_fattori", "core:attivita", "core:guida"}

ICONA = re.compile(r"\[\[icona ([\w-]+)\|([^\]\n]+)\]\]")
IMMAGINE = re.compile(r"!\[([^\]\n]*)\]\(static:([^\s)]+)\)")
LINK = re.compile(r"\[([^\]\[\n]+)\]\(([^\s)]+)\)")
LINK_URL = re.compile(r"\]\(url:([\w.:-]+)\)")
LINK_GUIDA = re.compile(r"\]\(guida:([\w-]+)")
CODICE = re.compile(r"`([^`\n]+)`")
GRASSETTO = re.compile(r"\*\*(.+?)\*\*")
CORSIVO = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")
VOCE = re.compile(r"^\s*[-*]\s+(.*)$")
PASSO = re.compile(r"^\s*\d+[.)]\s+(.*)$")
INIZIA_CON_URL = re.compile(r"^\[([^\]\[\n]+)\]\(url:([\w.:-]+)\)")
SEPARATORE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
SEGNAPOSTO = re.compile(r"\x00(\d+)\x00")


@dataclass
class ContestoGuida:
    utente: object
    azienda: object
    voci: dict = field(default_factory=dict)        # url_name -> (etichetta del menu della persona, url)
    guide: dict = field(default_factory=dict)       # slug -> url delle guide che vede
    verifica: Callable = lambda tipo, valore: False
    originali: dict = field(default_factory=dict)   # url_name -> etichetta della voce nel manifest (prima dei rinomi)


def _pagina_comune(nome):
    if nome not in PAGINE_COMUNI:
        return None
    try:
        return reverse(nome)
    except NoReverseMatch:
        return None


def _destinazione(url, contesto):
    """L'indirizzo vero di un link della guida, o None se resta testo."""
    if url.startswith("url:"):
        nome = url[4:]
        if nome in contesto.voci:
            return contesto.voci[nome][1]
        return _pagina_comune(nome)
    if url.startswith("guida:"):
        slug, _, ancora = url[6:].partition("#")
        if slug in contesto.guide:
            return contesto.guide[slug] + (f"#{ancora}" if ancora else "")
        return None
    if url.startswith(("https://", "http://", "#")):
        return url
    return None


def _voce_tenuta(contenuto, contesto):
    """Una voce d'elenco che comincia con un link url: (le pagine dell'app): None se la persona non vede quella voce di
    menu, altrimenti il contenuto con l'etichetta del menu al posto del testo del link."""
    m = INIZIA_CON_URL.match(contenuto)
    if not m:
        return contenuto
    nome = m.group(2)
    if nome not in contesto.voci:
        return None
    return f"[{contesto.voci[nome][0]}](url:{nome})" + contenuto[m.end():]


def _etichetta(etichetta, url, contesto):
    """Il testo di un link url: a una voce di menu: se è il nome originale della voce, il nome che la persona vede nel
    menu (chi amministra può averla rinominata); un testo scritto apposta («la lista degli ordini») resta."""
    nome = url[4:] if url.startswith("url:") else ""
    if nome in contesto.voci and contesto.originali.get(nome, "").casefold() == etichetta.strip().casefold():
        return contesto.voci[nome][0]
    return etichetta


def _in_linea(testo, contesto):
    """Una riga di testo della guida in HTML: tutto escapato, poi icone, immagini, link, codice, grassetto, corsivo."""
    pezzi = []

    def tieni(html):
        pezzi.append(html)
        return f"\x00{len(pezzi) - 1}\x00"

    from .icone import icona
    testo = CODICE.sub(lambda m: tieni(f"<code>{escape(m.group(1))}</code>"), testo)
    testo = ICONA.sub(lambda m: tieni(icona(m.group(1), m.group(2))), testo)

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


def _testo_semplice(titolo):
    titolo = ICONA.sub(lambda m: m.group(2), titolo)
    return re.sub(r"[*_`]", "", LINK.sub(lambda m: m.group(1), titolo))


def ancora(titolo, usate):
    """L'id di un titolo («Salvare un grafico» → «salvare-un-grafico», poi «-2» se si ripete)."""
    from django.utils.text import slugify
    base = slugify(_testo_semplice(titolo))[:60].strip("-") or "sezione"
    usate[base] = usate.get(base, 0) + 1
    return base if usate[base] == 1 else f"{base}-{usate[base]}"


def _celle(riga):
    return [c.strip() for c in riga.strip().strip("|").split("|")]


def rendi(testo, contesto):
    """La guida in HTML, con le sole sezioni che la persona vede."""
    righe = filtra(testo, contesto.verifica).split("\n")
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
                    voci.append(v.group(1))
                elif voci and righe[i].startswith((" ", "\t")):
                    voci[-1] += " " + righe[i].strip()
                else:
                    break
                i += 1
            tenute = [t for t in (_voce_tenuta(v, contesto) for v in voci) if t is not None]
            if tenute:
                tag = 'ol class="gd-passi"' if numerato else "ul"
                elementi = "".join(f"<li>{_in_linea(t, contesto)}</li>" for t in tenute)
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
    """La guida per Ada: markdown con le sole sezioni che la persona vede, i link con gli indirizzi veri (o il solo
    testo), le icone con il loro nome, le immagini con la loro descrizione."""
    righe = []
    for riga in filtra(testo, contesto.verifica).split("\n"):
        if m := VOCE.match(riga):
            tenuta = _voce_tenuta(m.group(1), contesto)
            if tenuta is None:
                continue
            riga = riga[:m.start(1)] + tenuta
        riga = ICONA.sub(lambda m: m.group(2), riga)
        riga = IMMAGINE.sub(lambda m: f"[immagine: {m.group(1)}]", riga)

        def link(m):
            dove = _destinazione(m.group(2), contesto)
            etichetta = _etichetta(m.group(1), m.group(2), contesto)
            return f"[{etichetta}]({dove})" if dove else etichetta
        righe.append(LINK.sub(link, riga))
    return "\n".join(righe)


def riferimenti(testo):
    """I nomi usati nel testo, per il test di validità delle guide."""
    return {"url": LINK_URL.findall(testo), "icone": [m.group(1) for m in ICONA.finditer(testo)],
            "immagini": [m.group(2) for m in IMMAGINE.finditer(testo)], "guide": LINK_GUIDA.findall(testo)}
