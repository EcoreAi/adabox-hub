"""Pagine dello SDI."""
from django.urls import path

from . import pagine

urlpatterns = [
    path("invia/<int:pk>/", pagine.invia, name="invia"),
    path("trasmissione/<int:pk>/xml/", pagine.xml, name="xml"),
    path("trasmissione/<int:pk>/caricata/", pagine.caricata, name="caricata"),
    path("trasmissione/<int:pk>/annulla/", pagine.annulla_pronta, name="annulla_pronta"),
    path("carica/", pagine.carica, name="carica"),
    path("ricevute/<int:pk>/originale/", pagine.originale, name="originale"),
    path("registro-acquisti/", pagine.registro_acquisti, name="registro_acquisti"),
    path("ritenute/", pagine.ritenute_pagina, name="ritenute"),
    path("pagamenti/<int:pk>/registra/", pagine.pagamento_passivo, name="pagamento_passivo"),
    path("scadenzario/", pagine.scadenzario_fornitori, name="scadenzario"),
]
