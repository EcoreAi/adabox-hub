"""Domande suggerite sotto la casella della chat. Ogni area di lavoro (anche «Il mio spazio») può avere la sua lista,
che cambia chi ha creato l'area; finché non ce l'ha valgono i predefiniti qui sotto, generali o dell'app a cui la chat
è limitata. Sotto la casella se ne vedono al massimo MAX_VISIBILI: prima quelli dell'area, poi le domande che l'utente
fa più spesso nell'area, poi i predefiniti se l'area non ha una lista sua."""
import hashlib
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import timedelta

GENERALI = [
    "Riassumi cosa c'è da fare oggi",
    "Quali scadenze ho questa settimana?",
    "Ogni mattina alle 8 mandami il riepilogo della giornata",
    "Quali clienti non sento da più di un mese?",
]

PER_APP = {
    "todo": ["Quali attività sono scadute?", "Cosa devo fare oggi?", "Raggruppa le attività aperte per tag"],
    "contatti": ["Quali clienti sono di Cagliari?", "Trova i contatti senza email", "Elenca i fornitori attivi"],
    "calendario": ["Che appuntamenti ho domani?", "Trova un'ora libera giovedì", "Riepiloga gli eventi della settimana"],
    "crm": ["Quali opportunità chiudono questo mese?", "Qual è il valore della pipeline per fase?",
            "Quali trattative sono ferme da due settimane?"],
    "helpdesk": ["Quali ticket hanno lo SLA scaduto?", "Riassumi i ticket aperti più urgenti",
                 "Quali clienti hanno aperto più ticket?"],
    "progetti": ["Quali compiti sono in ritardo?", "A che punto è ogni progetto attivo?", "Chi ha più compiti aperti?"],
    "timesheet": ["Quante ore ho registrato questa settimana?", "Ore per progetto nel mese",
                  "Quali giorni mi mancano nel timesheet?"],
}

MAX_VISIBILI = 8          # sotto la casella
MAX_PROPRI = 8            # nella lista di un'area
MAX_TITOLO = 60
MAX_TESTO = 4000
GIORNI_PIU_USATI = 90
MIN_RIPETIZIONI = 2
MESSAGGI_LETTI = 1000     # le prime domande delle chat più recenti dell'utente nell'area
SOLO_ALLEGATO = "Guarda l'allegato."  # il testo dei messaggi mandati con un file e nient'altro (pagine.invia)


@dataclass(frozen=True)
class Voce:
    """Un suggerimento da mostrare. `tipo`: «area» (della lista dell'area), «usato» (domanda frequente dell'utente),
    «predefinito». `chiave`: il pk per quelli dell'area, `p<n>` per i predefiniti generali, l'impronta del testo per
    i più usati."""
    titolo: str
    testo: str
    invia_subito: bool = False
    tipo: str = "predefinito"
    chiave: str = ""

    def come_dict(self):
        d = asdict(self)
        return {"titolo": d["titolo"], "testo": d["testo"], "invia": d["invia_subito"], "tipo": d["tipo"]}


def normalizza(testo):
    """Il testo per riconoscere la stessa domanda: minuscole, senza punteggiatura, spazi compressi."""
    senza = "".join(" " if unicodedata.category(c).startswith("P") else c for c in str(testo or "").lower())
    return " ".join(senza.split())


def chiave(testo):
    return hashlib.sha256(normalizza(testo).encode()).hexdigest()


def titolo_da(testo):
    """Il titolo breve di una domanda: il suo inizio, tagliato a una parola intera entro MAX_TITOLO caratteri."""
    riga = " ".join(str(testo or "").split())
    if len(riga) <= MAX_TITOLO:
        return riga
    taglio = riga[:MAX_TITOLO - 1]
    if " " in taglio:
        taglio = taglio[:taglio.rindex(" ")]
    return taglio.rstrip(" ,;:.-") + "…"


def predefiniti(ambito=""):
    if ambito in PER_APP:
        return [Voce(t, t) for t in PER_APP[ambito]]
    return [Voce(t, t, chiave=f"p{i}") for i, t in enumerate(GENERALI)]


def dell_area(area):
    """La lista dell'area come si vede nella finestra «Modifica suggerimenti»: la sua, o i predefiniti generali."""
    if area is not None and area.suggerimenti_propri:
        return [Voce(s.titolo, s.testo, s.invia_subito, "area", str(s.pk)) for s in area.suggerimenti.all()]
    return predefiniti("")


def assicura_propri(area):
    """Alla prima modifica i predefiniti generali diventano la lista dell'area, così si cambiano o si tolgono anche
    quelli. Restituisce i pk creati, in ordine; nessuno se la lista era già dell'area (anche con due richieste
    insieme: il flag si accende una volta sola)."""
    from .models import ProgettoChat, SuggerimentoArea
    if not ProgettoChat.objects.filter(pk=area.pk, suggerimenti_propri=False).update(suggerimenti_propri=True):
        area.suggerimenti_propri = True
        return []
    area.suggerimenti_propri = True
    return [SuggerimentoArea.objects.create(area=area, titolo=t[:MAX_TITOLO], testo=t, ordine=i).pk
            for i, t in enumerate(GENERALI)]


def da_mostrare(utente, area, ambito="", con_predefiniti=True, usati=None):
    """I suggerimenti sotto la casella: quelli dell'area, poi i più usati dall'utente nell'area, poi i predefiniti
    (generali o dell'app `ambito`) se l'area non ha una lista sua; senza doppioni, al massimo MAX_VISIBILI."""
    propri = area is not None and area.suggerimenti_propri
    fissati = dell_area(area) if propri else []
    altri = predefiniti(ambito) if con_predefiniti and not propri else []
    if usati is None:
        usati = piu_usati(utente, area) if area is not None else []
    visti = {chiave(v.testo) for v in (*fissati, *altri)}
    return [*fissati, *(u for u in usati if u.chiave not in visti), *altri][:MAX_VISIBILI]


def piu_usati(utente, area):
    """Le domande con cui l'utente ha aperto almeno MIN_RIPETIZIONI chat dell'area negli ultimi GIORNI_PIU_USATI giorni,
    mai quelle dei colleghi (le loro chat possono essere private). Conta solo la prima domanda di ogni chat: le
    risposte e i seguiti («sì», «grazie», «e a novembre?») non sono domande da cui partire. Stessa domanda = stesso
    testo normalizzato; si propone il testo dell'ultima volta. Fuori le chat interne, quelle delle attività
    pianificate (anche eliminate: restano i loro turni), quelle di «Chiedi ad Ada» (domande sulla pagina aperta), i
    testi troppo lunghi per un suggerimento e quelli che l'utente ha nascosto."""
    from django.apps import apps as django_apps
    from django.db.models import Exists, OuterRef, Subquery
    from django.utils import timezone

    from .models import Conversazione, MessaggioChat, Pianificata, SuggerimentoNascosto, Turno
    da = timezone.now() - timedelta(days=GIORNI_PIU_USATI)
    chat = (Conversazione.objects.filter(utente=utente, progetto=area, nascosta=False, creata__gte=da)
            .exclude(pk__in=Pianificata.objects.exclude(conversazione=None).values("conversazione_id"))
            .exclude(Exists(Turno.objects.filter(conversazione=OuterRef("pk"), compito="pianificate"))))
    if django_apps.is_installed("askada"):            # ai non dipende da «Chiedi ad Ada»: le sue chat solo se c'è
        domande = django_apps.get_model("askada", "Domanda")
        chat = chat.exclude(pk__in=domande.objects.exclude(conversazione=None).values("conversazione_id"))
    prima = MessaggioChat.objects.filter(conversazione=OuterRef("pk"), ruolo=MessaggioChat.UTENTE).order_by("pk").values("pk")[:1]
    testi = (MessaggioChat.objects
             .filter(pk__in=chat.annotate(prima=Subquery(prima)).values("prima"), creato__gte=da)
             .order_by("-pk").values_list("testo", flat=True)[:MESSAGGI_LETTI])
    nascosti = set(SuggerimentoNascosto.objects.filter(utente=utente, area=area).values_list("chiave", flat=True))
    conteggi, ultimo = Counter(), {}
    for testo in testi:
        testo = testo.strip()
        if not testo or len(testo) > MAX_TESTO or testo == SOLO_ALLEGATO:
            continue
        k = chiave(testo)
        if k in nascosti:
            continue
        conteggi[k] += 1
        ultimo.setdefault(k, testo)                       # dal più recente: il primo visto è l'ultima volta
    recente = {k: i for i, k in enumerate(ultimo)}        # a parità di ripetizioni, la più recente prima
    scelte = sorted((k for k, n in conteggi.items() if n >= MIN_RIPETIZIONI), key=lambda k: (-conteggi[k], recente[k]))
    return [Voce(titolo_da(ultimo[k]), ultimo[k], tipo="usato", chiave=k) for k in scelte]


def per_ambiti(utente, area, con_predefiniti=True, usati=None):
    """I suggerimenti per ogni app a cui si può limitare la chat, per lo script della casella: `""` per tutte le app
    (e per le app senza predefiniti propri). Un'area con la sua lista mostra la stessa per ogni app."""
    if usati is None:
        usati = piu_usati(utente, area) if area is not None else []
    ambiti = [""]
    if con_predefiniti and not (area is not None and area.suggerimenti_propri):
        ambiti += list(PER_APP)
    return {a: [v.come_dict() for v in da_mostrare(utente, area, a, con_predefiniti, usati)] for a in ambiti}


def gestisce(utente, area):
    """Chi cambia la lista dell'area: chi l'ha creata, se può modificare le aree."""
    return area is not None and area.utente_id == utente.pk and utente.has_perm("ai.change_progettochat")


def zona(utente, area, ambito="", con_predefiniti=True):
    """Ciò che serve alla zona sotto la casella (ai/_suggerimenti_zona.html). `con_predefiniti` è falso nella pagina
    dell'area: lì solo la lista dell'area e i più usati, non le domande generiche."""
    usati = piu_usati(utente, area) if area is not None else []
    return {"area": area, "pagina": "nuova" if con_predefiniti else "area", "gestisce": gestisce(utente, area),
            "voci": da_mostrare(utente, area, ambito, con_predefiniti, usati),
            "per_ambiti": per_ambiti(utente, area, con_predefiniti, usati)}
