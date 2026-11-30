"""Gli esempi del benvenuto nella chat vuota, al primo accesso: uno per capacità (un grafico, un numero con le sue
fonti, un'attività pianificata, un documento allegato), sulle app che la persona vede e in cui ha dei dati. Su
un'istanza appena installata, senza dati, le domande sono sulle guide: un esempio che torna vuoto convince di meno di
nessun esempio."""
from dataclasses import dataclass

from django.apps import apps as registro_app


@dataclass(frozen=True)
class Esempio:
    capacita: str           # grafico | numero | pianificata | documento | guida
    domanda: str
    sotto: str
    icona: str              # id dello sprite
    allega: bool = False


# (app, modello, grafico, numero, pianificata): la prima app visibile in cui la persona vede dei record
ESEMPI = [
    ("fatturazione", "fatturazione.Fattura", "Fammi un grafico del fatturato per mese di quest'anno",
     "Quanto abbiamo fatturato quest'anno?", "Ogni lunedì alle 8 mandami le fatture scadute non pagate"),
    ("vendite", "vendite.OrdineVendita", "Fammi un grafico dei preventivi per stato",
     "Quanti preventivi abbiamo inviato questo mese?", "Ogni lunedì alle 8 mandami i preventivi in scadenza"),
    ("crm", "crm.Opportunita", "Fammi un grafico delle opportunità per fase", "Qual è il valore della pipeline?",
     "Ogni lunedì alle 8 mandami le opportunità che chiudono questa settimana"),
    ("helpdesk", "helpdesk.Ticket", "Fammi un grafico dei ticket aperti per team", "Quali ticket hanno lo SLA scaduto?",
     "Ogni mattina alle 8 mandami i ticket urgenti"),
    ("todo", "todo.Attivita", "Fammi un grafico delle attività aperte per tag", "Quali attività sono scadute?",
     "Ogni mattina alle 8 mandami le attività in scadenza"),
    ("contatti", "contatti.Contatto", "Fammi un grafico dei contatti per categoria", "Quanti clienti abbiamo?",
     "Ogni lunedì alle 8 mandami i clienti che non sento da un mese"),
]
PIANIFICATA_GENERALE = "Ogni lunedì alle 8 mandami il riepilogo della settimana"
SENZA_DATI = "Che cosa sai fare con i dati di AdaBox?"
PRIMO_CLIENTE = "Come inserisco il primo cliente?"            # solo a chi può inserire clienti
ICONE_DELLA_CHAT = "A cosa servono le icone della chat?"
DOCUMENTO = "Riassumi il documento che ti allego"


def _ha_dati(request, etichetta):
    from core.dashboard import queryset
    try:
        modello = registro_app.get_model(etichetta)
    except LookupError:
        return False
    return queryset(request, modello).exists()


def _app_con_dati(request):
    from core.registry import modules
    visibili = {a["slug"] for a in modules.app_visibili(request.user)}
    return next((riga for riga in ESEMPI if riga[0] in visibili and _ha_dati(request, riga[1])), None)


def esempi(request):
    from . import funzioni
    trovata = _app_con_dati(request)
    if trovata is not None:
        _app, _modello, grafico, numero, pianificata = trovata
        lista = []
        if funzioni.attiva("grafici"):
            lista.append(Esempio("grafico", grafico, "Ottieni un grafico da salvare e riaprire con i dati del giorno.", "ai-grafico"))
        lista.append(Esempio("numero", numero, "Ottieni la risposta e le fonti da cui viene.", "icon-search"))
    else:
        from core.registry import modules
        pianificata = PIANIFICATA_GENERALE
        puo_inserire = request.user.has_perm("contatti.add_contatto") and "contatti" in {a["slug"] for a in modules.app_visibili(request.user)}
        lista = [Esempio("guida", SENZA_DATI, "Ada ti spiega che cosa può fare per te.", "ai-scintilla"),
                 Esempio("guida", PRIMO_CLIENTE if puo_inserire else ICONE_DELLA_CHAT, "Ada risponde dalla guida, passo per passo.", "icon-help")]
    if request.user.has_perm("ai.add_pianificata") and funzioni.attiva("pianificate"):
        lista.append(Esempio("pianificata", pianificata, "Ada lo fa da sola, alla scadenza che scegli.", "ai-sveglia"))
    lista.append(Esempio("documento", DOCUMENTO, "Allega un PDF o un foglio: Ada lo legge e risponde citandolo.",
                         "ai-documento", allega=True))
    return lista
