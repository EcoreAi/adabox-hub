"""Misura aziendale della Cassa (core.misure): il saldo atteso delle casse attive, calcolato come nella loro scheda.
Il saldo non è un campo, quindi Ada non lo leggerebbe dalla lista."""
from django.urls import reverse

from core.misure import Misura, registra


def saldo(request, di=""):
    from core.dashboard import queryset

    from .models import Cassa
    casse = list(queryset(request, Cassa).filter(attiva=True).order_by("nome"))
    righe = [{"etichetta": c.nome, "url": reverse("cassa:casse_dettaglio", args=[c.pk]), "valore": float(c.saldo)}
             for c in casse]
    return {"valore": float(sum((c.saldo for c in casse), 0)), "url": reverse("cassa:casse_lista"), "righe": righe}


registra(Misura(
    nome="cassa.saldo", etichetta="Saldo di cassa",
    definizione="i contanti che dovrebbero esserci oggi nelle casse attive: saldo iniziale più entrate meno uscite, "
                "come nella scheda di ogni cassa (non il contato dell'ultima chiusura)",
    sinonimi=("cassa", "contanti", "piccola cassa", "soldi in cassa"), funzione=saldo,
    permesso="cassa.view_movimentocassa"))          # senza i movimenti ogni saldo sembrerebbe il saldo iniziale
