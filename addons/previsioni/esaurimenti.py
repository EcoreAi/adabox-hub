"""Ciò che la lista «Articoli in esaurimento» e il riquadro del prodotto mostrano allo stesso modo."""
import datetime
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Exists, Max, OuterRef, Q
from django.utils import timezone

from . import motore
from .models import PrevisioneArticolo, PrevisionePronta, StatoCalcolo

# le viste da cui vengono i numeri delle previsioni del magazzino, quelle delle Giacenze (magazzino/pagine.py)
VISTE_MAGAZZINO = ("magazzino.movimenti", "magazzino.magazzini", "prodotti.prodotti")


def visibili(request, qs):
    """Le previsioni del magazzino di `qs` che l'utente della richiesta può vedere, con le regole sulle righe del suo
    ruolo (e i filtri dei moduli) sulle viste di Magazzino, come le Giacenze: Movimenti, Magazzini e Prodotti.

    Le previsioni salvate si calcolano sull'intera azienda (calcolo.py). Chi vede tutte quelle viste (anche il Global
    Admin) le vede tutte; chi ne vede solo una parte (`pronte.limitato`, come per le Vendite) vede solo le righe fatte
    tutte di dati suoi: quelle dei magazzini che vede, senza movimenti che non vede, e i totali («Tutti i magazzini»)
    degli articoli che hanno movimenti, merce in arrivo o impegnata solo lì. Una vista che manca nasconde tutto."""
    from . import pronte

    if getattr(request, "azienda", None) is None:
        return qs.none()
    limitate = [v for v in VISTE_MAGAZZINO if pronte.limitato(request, v, ())]
    if not limitate:
        return qs
    viste = {v: pronte._vista(v) for v in limitate}
    if any(vista is None for vista in viste.values()):
        return qs.none()
    from magazzino.models import Magazzino, Movimento, impegni_e_arrivi

    azienda = request.azienda
    tutti = Movimento.objects.filter(azienda=azienda)
    visti = viste["magazzino.movimenti"].get_queryset(request) if "magazzino.movimenti" in viste else tutti
    if "prodotti.prodotti" in viste:
        prodotti = viste["prodotti.prodotti"].get_queryset(request).values("pk")
        qs, visti = qs.filter(prodotto_pk__in=prodotti), visti.filter(prodotto__in=prodotti)
    if "magazzino.magazzini" in viste:
        magazzini = viste["magazzino.magazzini"].get_queryset(request).values("pk")
        altrove = set(Magazzino.objects.filter(azienda=azienda).exclude(pk__in=magazzini).values_list("pk", flat=True))
        qs, visti = qs.exclude(magazzino_pk__in=altrove), visti.filter(magazzino__in=magazzini)
        if altrove:                         # la merce in arrivo o impegnata nei magazzini che non vede è nei totali
            impegni, arrivi = impegni_e_arrivi(azienda, con_richieste=False)      # come nella partenza
            qs = qs.exclude(magazzino_pk__isnull=True,
                            prodotto_pk__in={p for p, m in (*impegni, *arrivi) if m in altrove})
    nascosti = tutti.exclude(pk__in=visti.values("pk"))
    return (qs.exclude(Q(magazzino_pk__isnull=True) & Exists(nascosti.filter(prodotto_id=OuterRef("prodotto_pk"))))
              .exclude(Exists(nascosti.filter(prodotto_id=OuterRef("prodotto_pk"), magazzino_id=OuterRef("magazzino_pk")))))


def fine_orizzonte(riga):
    """L'ultimo giorno coperto dalla previsione: i periodi di `futuro` dal periodo in cui è stata calcolata."""
    inizio = motore.inizio(timezone.localtime(riga.calcolata_il).date(), riga.per)
    return motore.avanti(inizio, riga.per, len(riga.futuro)) - datetime.timedelta(days=1)


def avviso(azienda, cosa=StatoCalcolo.MAGAZZINO):
    """Se l'ultimo calcolo delle previsioni salvate dell'azienda (di magazzino o di vendite) non è riuscito:
    {"dal": da quando non sono aggiornate (l'ultimo calcolo riuscito, altrimenti la più recente delle righe), o None
    se non ci sono righe («Previsioni non calcolate»), "motivo": il perché, "tentativo": quando si è provato}.
    None se l'ultimo calcolo è riuscito o non c'è stato. Lo mostrano allo stesso modo pagina, lista e riquadro
    (previsioni/_avviso.html)."""
    stato = StatoCalcolo.objects.filter(azienda=azienda, cosa=cosa).first()
    if stato is None or not stato.errore:
        return None
    modello = PrevisioneArticolo if cosa == StatoCalcolo.MAGAZZINO else PrevisionePronta
    ultima = modello.objects.filter(azienda=azienda).aggregate(m=Max("calcolata_il"))["m"]
    return {"dal": (stato.ultimo_ok or ultima) if ultima is not None else None, "motivo": stato.errore,
            "tentativo": stato.ultimo_tentativo}


def quantita(valore):
    """«1.234,5»: una quantità all'italiana, con al più tre decimali e senza zeri in fondo; "" se manca."""
    if valore is None:
        return ""
    testo = f"{Decimal(str(valore)).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP):,.3f}".rstrip("0").rstrip(".")
    return testo.replace(",", "X").replace(".", ",").replace("X", ".")


def fascia_consumo(riga):
    """(basso, alto) del consumo previsto al mese: medie dei quantili 10 % e 90 % di `futuro`, riportate al mese come
    `consumo_mensile` (× 52 / 12 per le serie settimanali)."""
    futuro = riga.futuro or []
    if not futuro:
        return None, None
    fattore = 1 if riga.per == "mese" else 52 / 12
    return (round(sum(f[1] for f in futuro) / len(futuro) * fattore, 3),
            round(sum(f[3] for f in futuro) / len(futuro) * fattore, 3))


def fascia(riga):
    """«08/03/2027 – 18/04/2027»; un estremo oltre l'orizzonte è «oltre …». Vuoto senza il primo estremo."""
    if not riga.esaurimento_da:
        return ""
    fine = riga.esaurimento_a
    a = fine.strftime("%d/%m/%Y") if fine else f"oltre {fine_orizzonte(riga):%d/%m/%Y}"
    return f"{riga.esaurimento_da:%d/%m/%Y} – {a}"
