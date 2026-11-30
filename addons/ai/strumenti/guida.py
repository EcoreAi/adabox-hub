"""Lo strumento guida: Ada legge la guida d'uso di AdaBox e delle sue app (core.guida), con le sole guide e sezioni
che la persona vede, per rispondere a «come si fa…» dalla guida invece che a memoria."""
from core.guida import fonti
from core.guida.cerca import cerca as cerca_nelle_guide
from core.guida.cerca import sezioni
from core.guida.formato import in_testo

from .registro import ErroreStrumento, Strumento, registra


def guida(contesto, app="", cerca=""):
    utente, azienda = contesto.utente, contesto.azienda
    guide = fonti.visibili(utente, azienda)
    if app:
        trovata = next((g for g in guide if g.slug == app.strip()), None)
        if trovata is None:
            raise ErroreStrumento(f"Nessuna guida per «{app}» tra le app che l'utente vede.")
        per_lei = fonti.contesto(utente, azienda)
        # gli indirizzi veri delle sezioni: il link a una sezione si copia da qui, non si inventa
        return {"app": trovata.slug, "titolo": trovata.titolo, "indirizzo": fonti.url_per(trovata.slug),
                "sezioni": [{"titolo": t, "indirizzo": fonti.url_per(trovata.slug, a)} for t, a, _ in sezioni(trovata, per_lei) if a],
                "testo": in_testo(trovata.testo, per_lei)}
    if cerca:
        trovati = cerca_nelle_guide(guide, cerca, fonti.contesto(utente, azienda))
        return {"trovati": [{"app": t.guida.slug, "titolo": t.titolo, "indirizzo": fonti.url_per(t.guida.slug, t.ancora),
                             "estratto": t.estratto} for t in trovati]}
    return {"guide": [{"app": g.slug, "titolo": g.titolo, "indirizzo": fonti.url_per(g.slug)} for g in guide]}


registra(Strumento(
    "guida", "La guida d'uso di AdaBox e delle sue app, come la vede l'utente: per le domande su come si fa una cosa, "
             "dove si trova una pagina, a cosa serve un pulsante o un'icona. Con app (es. \"ai\", \"vendite\", \"adabox\" "
             "per le basi) dà la guida intera; con cerca le sezioni più vicine; senza niente l'elenco delle guide.",
    {"type": "object", "properties": {
        "app": {"type": "string", "description": "lo slug dell'app (\"adabox\" per le basi comuni a tutte)"},
        "cerca": {"type": "string", "description": "le parole da cercare nelle guide"}},
     "required": []},
    guida, rischio="lettura", concorrente=True, ovunque=True))
