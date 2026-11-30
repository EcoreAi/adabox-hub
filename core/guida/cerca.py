"""La ricerca nelle guide: per parole, nelle sezioni che la persona vede, con il titolo che conta più del testo."""
import re
from dataclasses import dataclass

from .fonti import Guida
from .formato import ICONA, IMMAGINE, LINK, TITOLO, ancora, filtra

# le stesse di addons/helpdesk/guida.py (il kernel non importa i moduli)
PAROLE_VUOTE = {"con", "che", "per", "non", "dal", "del", "dei", "della", "delle", "nel", "nella", "una", "uno", "gli",
                "come", "perché", "sono", "mio", "mia", "the", "and", "ho", "ma"}
ESTRATTO = 300


@dataclass(frozen=True)
class Trovato:
    guida: Guida
    titolo: str
    ancora: str
    estratto: str


def parole(testo):
    return [p for p in re.findall(r"\w{3,}", (testo or "").lower()) if p not in PAROLE_VUOTE][:12]


def _semplice(testo):
    testo = ICONA.sub(lambda m: m.group(2), testo)
    testo = IMMAGINE.sub("", testo)
    testo = LINK.sub(lambda m: m.group(1), testo)
    testo = re.sub(r"^\s*(?:[-*>]|\d+[.)])\s+", "", testo, flags=re.M)
    return " ".join(re.sub(r"[*_`|]", "", testo).split())


def _sezioni(testo):
    """(titolo, ancora, contenuto) delle sezioni di livello 2 e 3; le ancore sono quelle della pagina resa."""
    sezioni, usate, corrente = [], {}, None
    for riga in testo.split("\n"):
        if m := TITOLO.match(riga):
            id_ = ancora(m.group(2), usate)
            corrente = [m.group(2), id_, []] if len(m.group(1)) in (2, 3) else None
            if corrente is not None:
                sezioni.append(corrente)
        elif corrente is not None:
            corrente[2].append(riga)
    return [(t, a, "\n".join(c)) for t, a, c in sezioni]


def cerca(guide, testo, contesto, quanti=5):
    """Le sezioni più vicine a `testo` tra le guide date, già filtrate per la persona."""
    termini = parole(testo)
    if not termini:
        return []
    punteggi = []
    for guida in guide:
        for titolo, id_, contenuto in _sezioni(filtra(guida.testo, contesto.verifica)):
            t, c = _semplice(titolo).lower(), _semplice(contenuto).lower()
            punti = sum(3 * (p in t) + (p in c) for p in termini)
            if punti:
                punteggi.append((-punti, guida.titolo, titolo, Trovato(guida, _semplice(titolo), id_, _semplice(contenuto)[:ESTRATTO])))
    return [voce[-1] for voce in sorted(punteggi, key=lambda v: v[:3])[:quanti]]
