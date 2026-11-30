"""Markdown delle risposte in HTML sicuro: prima si fa l'escape di tutto, poi si aggiungono solo i tag ammessi
(paragrafi, titoli, elenchi, tabelle, codice, grassetto, corsivo, link http/https e link interni /...)."""
import re
from html import unescape

from django.utils.html import escape
from django.utils.safestring import mark_safe

LINGUA = re.compile(r"[a-z0-9+#_-]{1,20}")
CODICE_MASSIMO = 20_000
CODICE = re.compile(r"`([^`\n]+)`")
GRASSETTO = re.compile(r"\*\*(.+?)\*\*")
# Le espressioni non devono poter ripartire da ogni carattere di una riga lunga (una riga di sole «[» o « _a» teneva
# occupato il server per secondi, a ogni lettura): il testo di un link non contiene «[», il corsivo è corto.
CORSIVO = re.compile(r"(?<![\w*])\*(?!\s)(.{1,300}?)(?<!\s)\*(?![\w*])|(?<!\w)_(?!\s)(.{1,300}?)(?<!\s)_(?!\w)")
# Negli indirizzi mai il carattere nullo: è quello dei segnaposto di _in_linea, e un segnaposto dentro un href
# porterebbe l'HTML di un altro link dentro l'attributo. «/\sito» per un browser è «//sito»: non è un link interno.
# Uno spazio dopo la parentesi («[testo]( /url)», lo scrive qualche modello) è ammesso: prima restava il testo grezzo.
LINK = re.compile(r"\[([^\]\[\n]+)\]\( ?(https?://[^\s)\x00]+|/(?![/\\])[^\s)\x00]*)\)")
URL = re.compile(r"(?<![\"'=>])\bhttps?://[^\s<\x00]+[^\s<\x00.,;:!?)\]'\"]")
# <https://…> (già passato da escape: &lt;…&gt;): diventava un link con «&gt» nell'indirizzo
TRA_ANGOLARI = re.compile(r"&lt;(https?://(?:(?!&gt;)[^\s<\x00])+)&gt;")
SEPARATORE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
TITOLO = re.compile(r"^(#{1,4})\s+(.*)$")
# alcuni modelli scrivono il grafico come immagine Markdown: il grafico è già sotto la risposta, il segnaposto si toglie
SEGNAPOSTO_ARTIFACT = re.compile(r"(?<![ \t])[ \t]*!\[[^\]\[\n]*\]\(artifact:\d+\)")


def _link(etichetta, url, ritorno):
    if url.startswith("/") and ritorno:
        from .templatetags.ai import con_ritorno
        return f'<a href="{escape(con_ritorno(unescape(url), ritorno))}">{etichetta}</a>'
    return (f'<a href="{url}" target="_blank" rel="noopener noreferrer">{etichetta}</a>'
            f'{_dominio_accanto(etichetta, url)}')


def _dominio_accanto(etichetta, url):
    """Per un link esterno, il sito accanto al testo: il testo lo sceglie il modello, e un «scheda completa» può portare
    altrove (anche con dei dati nell'indirizzo). Niente per i link interni o se il testo dice già il sito."""
    if not url.startswith(("http://", "https://")):
        return ""
    from html import unescape
    from urllib.parse import urlsplit
    try:
        dominio = (urlsplit(unescape(url)).hostname or "").removeprefix("www.")
    except ValueError:
        dominio = ""
    # nascosto solo se il testo dice proprio quel sito, come parola intera («ecore.it» non dice «re.it»)
    if not dominio or re.search(rf"(?<![\w.-]){re.escape(dominio)}(?![\w-])", unescape(etichetta), re.IGNORECASE):
        return ""
    return f' <span class="ai-link-dominio">({escape(dominio)})</span>'


def _ancora(titolo, usate):
    """L'id di un titolo («Resi e rimborsi» → «resi-e-rimborsi», poi «-2» se si ripete): lo stesso per la pagina mostrata
    e per i frammenti della conoscenza, così una citazione apre la pagina alla sezione giusta."""
    from django.utils.text import slugify
    testo = LINK.sub(lambda m: m.group(1), titolo)
    base = slugify(re.sub(r"[*_`]", "", testo))[:60].strip("-") or "sezione"
    usate[base] = usate.get(base, 0) + 1
    return base if usate[base] == 1 else f"{base}-{usate[base]}"


def sezioni(testo):
    """Il markdown diviso ai titoli (# … ####, non dentro i blocchi di codice): [(percorso dei titoli, ancora, testo)].
    Il testo prima del primo titolo ha percorso vuoto e nessuna ancora."""
    voci, percorso, ancora, righe, usate, codice = [], [], "", [], {}, False
    for riga in (testo or "").replace("\r\n", "\n").split("\n"):
        if riga.strip().startswith("```"):
            codice = not codice
        titolo = None if codice else TITOLO.match(riga)
        if titolo:
            if "".join(righe).strip():
                voci.append(([t for _, t in percorso], ancora, "\n".join(righe).strip()))
            livello, nome = len(titolo.group(1)), titolo.group(2).strip()
            percorso = [(lv, t) for lv, t in percorso if lv < livello] + [(livello, nome)]
            ancora, righe = _ancora(nome, usate), []
        else:
            righe.append(riga)
    if "".join(righe).strip() or not voci:
        voci.append(([t for _, t in percorso], ancora, "\n".join(righe).strip()))
    return voci


SEGNAPOSTO = re.compile(r"\x00(\d+)\x00")


def _in_linea(testo, ritorno=None):
    """Su testo già passato da escape. Codice e link si mettono da parte con segnaposto \\x00N\\x00 (grassetto e
    corsivo non devono toccarli): per questo i caratteri nulli del testo si tolgono prima, altrimenti uno scritto
    nella risposta varrebbe come segnaposto (e con un numero che non c'è la pagina andava in errore).
    Un segnaposto può stare dentro un altro solo come testo: il codice nel testo di un link. Mai in un indirizzo
    (LINK e URL escludono il carattere nullo), quindi due passate bastano e nessun HTML finisce in un attributo."""
    testo = testo.replace("\x00", "")
    segnaposti = []

    def proteggi(html):
        segnaposti.append(html)
        return f"\x00{len(segnaposti) - 1}\x00"

    testo = CODICE.sub(lambda m: proteggi(f"<code>{m.group(1)}</code>"), testo)
    testo = LINK.sub(lambda m: proteggi(_link(m.group(1), m.group(2), ritorno)), testo)
    testo = TRA_ANGOLARI.sub(lambda m: proteggi(f'<a href="{m.group(1)}" target="_blank" rel="noopener noreferrer">'
                                                f'{m.group(1)}</a>'), testo)
    testo = URL.sub(lambda m: proteggi(f'<a href="{m.group(0)}" target="_blank" rel="noopener noreferrer">'
                                       f'{m.group(0)}</a>'), testo)
    testo = GRASSETTO.sub(r"<strong>\1</strong>", testo)
    testo = CORSIVO.sub(lambda m: f"<em>{m.group(1) or m.group(2)}</em>", testo)
    for _ in range(2):                                  # la seconda: il codice nel testo di un link
        testo = SEGNAPOSTO.sub(lambda m: segnaposti[int(m.group(1))], testo)
    return testo


def _blocco_codice(testo_con_escape, lingua):
    """Il codice è già passato da escape; Pygments riceve il testo originale e fa da sé l'escape di tutto ciò che scrive.
    Lingua sconosciuta, troppo codice o Pygments assente: testo semplice."""
    lingua = lingua if LINGUA.fullmatch(lingua) else ""
    attributo = f' data-lingua="{lingua}"' if lingua else ""
    if lingua and len(testo_con_escape) <= CODICE_MASSIMO:
        try:
            from pygments import highlight
            from pygments.formatters import HtmlFormatter
            from pygments.lexers import get_lexer_by_name
            colorato = highlight(unescape(testo_con_escape), get_lexer_by_name(lingua), HtmlFormatter(nowrap=True))
            return f"<pre{attributo}><code>{colorato.rstrip()}</code></pre>"
        except Exception:                               # ImportError, ClassNotFound: il codice si legge lo stesso
            pass
    return f"<pre{attributo}><code>{testo_con_escape}</code></pre>"


def _celle(riga):
    return [c.strip() for c in riga.strip().strip("|").split("|")]


def rendi(testo, ancore=False, ritorno=None):
    """Con ancore=True i titoli hanno un id (le pagine della wiki: le citazioni puntano alla sezione). Con `ritorno`
    (la conversazione) i link interni si aprono nella stessa finestra con «← Torna alla chat» (?da_chat): prima tutti
    i link si aprivano in una scheda nuova, contro la regola data. Quelli esterni restano in una scheda nuova."""
    righe = escape(SEGNAPOSTO_ARTIFACT.sub("", (testo or "").replace("\x00", ""))).replace("\r\n", "\n").split("\n")
    html, i, usate = [], 0, {}
    paragrafo = []

    def chiudi_paragrafo():
        if paragrafo:
            html.append("<p>" + "<br>".join(_in_linea(r, ritorno) for r in paragrafo) + "</p>")
            paragrafo.clear()

    while i < len(righe):
        riga = righe[i]
        if riga.strip().startswith("```"):
            chiudi_paragrafo()
            lingua = riga.strip()[3:].strip().lower()
            codice, i = [], i + 1
            while i < len(righe) and not righe[i].strip().startswith("```"):
                codice.append(righe[i])
                i += 1
            html.append(_blocco_codice("\n".join(codice), lingua))
            i += 1
            continue
        titolo = TITOLO.match(riga)
        if titolo:
            chiudi_paragrafo()
            livello = min(len(titolo.group(1)) + 2, 6)
            id_ = f' id="{_ancora(unescape(titolo.group(2).strip()), usate)}"' if ancore else ""
            html.append(f"<h{livello}{id_}>{_in_linea(titolo.group(2), ritorno)}</h{livello}>")
            i += 1
            continue
        if riga.strip().startswith("|") and i + 1 < len(righe) and SEPARATORE.match(righe[i + 1].strip()):
            chiudi_paragrafo()
            testa = _celle(riga)
            corpo, i = [], i + 2
            while i < len(righe) and righe[i].strip().startswith("|"):
                corpo.append(_celle(righe[i]))
                i += 1
            html.append('<div class="ai-tabella"><table><thead><tr>'
                        + "".join(f"<th>{_in_linea(c, ritorno)}</th>" for c in testa) + "</tr></thead><tbody>"
                        + "".join("<tr>" + "".join(f"<td>{_in_linea(c, ritorno)}</td>" for c in r) + "</tr>" for r in corpo)
                        + "</tbody></table></div>")
            continue
        elenco = re.match(r"^\s*([-*]|\d+[.)])\s+(.*)$", riga)
        if elenco:
            chiudi_paragrafo()
            numerato = elenco.group(1)[0].isdigit()
            voci = []
            while i < len(righe) and (m := re.match(r"^\s*([-*]|\d+[.)])\s+(.*)$", righe[i])) \
                    and m.group(1)[0].isdigit() == numerato:
                voci.append(f"<li>{_in_linea(m.group(2), ritorno)}</li>")
                i += 1
            tag = "ol" if numerato else "ul"
            html.append(f"<{tag}>{''.join(voci)}</{tag}>")
            continue
        if not riga.strip():
            chiudi_paragrafo()
        else:
            paragrafo.append(riga)
        i += 1
    chiudi_paragrafo()
    return mark_safe("".join(html))
