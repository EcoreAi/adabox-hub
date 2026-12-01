"""KPI dello SDI per la dashboard."""
from django.urls import reverse

from core.dashboard import queryset

from core.viste.gruppi import numero

from . import passive
from .models import FatturaPassiva, ScadenzaPassiva, Trasmissione


def kpi(request):
    qs = queryset(request, Trasmissione)
    lista = reverse("sdi:trasmissioni_lista")
    return {"kpi": [
        # ogni numero conta lo stato che il suo link filtra (la lista filtra un valore solo)
        {"valore": qs.filter(stato=Trasmissione.PRONTA).count(), "etichetta": "pronte da caricare sul portale",
         "url": f"{lista}?f_stato={Trasmissione.PRONTA}"},
        {"valore": qs.filter(stato=Trasmissione.INVIATA).count(), "etichetta": "in attesa dello SDI",
         "url": f"{lista}?f_stato={Trasmissione.INVIATA}"},
        {"valore": qs.filter(stato=Trasmissione.SCARTATA).count(), "etichetta": "scartate da correggere",
         "url": f"{lista}?f_stato={Trasmissione.SCARTATA}"},
        {"valore": qs.filter(stato=Trasmissione.ERRORE).count(), "etichetta": "errori di invio",
         "url": f"{lista}?f_stato={Trasmissione.ERRORE}"},
        {"valore": qs.filter(stato=Trasmissione.MANCATA_CONSEGNA).count(), "etichetta": "non recapitate"},
        {"valore": queryset(request, FatturaPassiva).filter(stato=FatturaPassiva.DA_VERIFICARE).count(),
         "etichetta": "fatture ricevute da verificare", "url": reverse("sdi:passive_lista") + "?f_stato=da_verificare"},
        {"valore": f"{numero(passive.residuo_totale(passive.debiti(queryset(request, ScadenzaPassiva))))} €",
         "etichetta": "da pagare ai fornitori", "url": reverse("sdi:pagamenti_lista") + "?f_pagata=0"},
    ]}
