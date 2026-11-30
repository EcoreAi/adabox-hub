"""La ricerca nelle guide: per parole, nelle sezioni che la persona vede, con il titolo che conta più del testo."""
import re
from dataclasses import dataclass

from .fonti import Guida
from .formato import _righe_con_titoli, ancora, prepara, semplice

# le stesse di addons/helpdesk/guida.py (il kernel non importa i moduli)
PAROLE_VUOTE = {"con", "che", "per", "non", "dal", "del", "dei", "della", "delle", "nel", "nella", "una", "uno", "gli",
                "come", "perché", "sono", "mio", "mia", "the", "and", "ho", "ma"}
ESTRATTO = 300


@dataclass(frozen=True)
class Trovato:
    guida: Guida
    titolo: str
    ancora: str             # vuota per l'introduzione della guida, prima del primo titolo
    estratto: str


def parole(testo):
    return [p for p in re.findall(r"\w{3,}", (testo or "").lower()) if p not in PAROLE_VUOTE][:12]


def _pulito(testo, contesto):
    testo = re.sub(r"^\s*(?:[-*>]|\d+[.)])\s+", "", testo, flags=re.M)
    return " ".join(semplice(testo, contesto).replace("|", " ").split())


def sezioni(guida, contesto):
    """(titolo, ancora, contenuto) dell'introduzione e di ogni titolo, di qualsiasi livello, nel testo preparato per la
    persona; le ancore sono quelle della pagina resa e i blocchi di codice non hanno titoli."""
    trovate, usate = [[guida.titolo, "", []]], {}
    for riga, _livello, titolo in _righe_con_titoli(prepara(guida.testo, contesto)):
        if titolo is not None:
            trovate.append([titolo, ancora(titolo, usate), []])
        else:
            trovate[-1][2].append(riga)
    return [(t, a, "\n".join(c)) for t, a, c in trovate]


def cerca(guide, testo, contesto, quanti=5):
    """Le sezioni più vicine a `testo` tra le guide date, già filtrate per la persona."""
    termini = parole(testo)
    if not termini:
        return []
    punteggi = []
    for guida in guide:
        for titolo, id_, contenuto in sezioni(guida, contesto):
            t, c = _pulito(titolo, contesto), _pulito(contenuto, contesto)
            punti = sum(3 * (p in t.lower()) + (p in c.lower()) for p in termini)
            if punti:
                punteggi.append((-punti, guida.titolo, titolo, Trovato(guida, t, id_, c[:ESTRATTO])))
    return [voce[-1] for voce in sorted(punteggi, key=lambda v: v[:3])[:quanti]]
