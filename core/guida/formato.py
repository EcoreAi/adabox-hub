"""Il markdown delle guide: sezioni condizionate, e la resa in HTML (pagina) e in testo (Ada)."""
import re

TITOLO = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
# la condizione in fondo a un titolo: qualsiasi {parola: valore}, così una scritta male nasconde la sezione (il tipo
# sconosciuto non è soddisfatto) e il test di validità la segnala, invece di comparire tra le parole del titolo
CONDIZIONE = re.compile(r"\s*\{(\w+):\s*([^{}]*?)\s*\}\s*$")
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
        if titolo is not None and (m := CONDIZIONE.search(titolo)):
            trovate.append((m.group(1), m.group(2)))
    return trovate


def filtra(testo, verifica):
    """Il testo senza le sezioni la cui condizione non è soddisfatta (`verifica(tipo, valore)` falso): la sezione va
    dal suo titolo al titolo successivo dello stesso livello o superiore. Dai titoli rimasti toglie la condizione."""
    tenute, salta_da = [], None
    for riga, livello, titolo in _righe_con_titoli(testo):
        if titolo is not None:
            if salta_da is not None and livello <= salta_da:
                salta_da = None
            if salta_da is None and (m := CONDIZIONE.search(titolo)):
                if not verifica(m.group(1), m.group(2)):
                    salta_da = livello
                    continue
                riga = f"{'#' * livello} {titolo[:m.start()].rstrip()}"
        if salta_da is None:
            tenute.append(riga)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(tenute)).strip("\n")
