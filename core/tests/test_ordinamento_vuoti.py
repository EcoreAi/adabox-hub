"""Ordinando una lista per colonna (l'intestazione, ?o=) i valori vuoti stanno in fondo, in ordine crescente e
decrescente, su ogni database. Prima li metteva in cima o in fondo il database: Postgres in fondo in ordine crescente e
in cima in ordine decrescente, SQLite al contrario."""
import datetime
from types import SimpleNamespace

import pytest
from django.test import RequestFactory
from django.utils import timezone

from core.models import Azienda, Lavoro
from core.viste import filtri


def _ordini_con_i_vuoti():
    vista = SimpleNamespace(opts=Lavoro._meta, list_display=["funzione", "finito", "azienda"], list_filter=[],
                            search_fields=[])
    zeta = Azienda.objects.create(nome="Zeta")
    alfa = Azienda.objects.create(nome="Alfa")             # creata dopo, ma viene prima per nome
    adesso = timezone.now()
    Lavoro.objects.create(funzione="a", finito=adesso, azienda=zeta)
    Lavoro.objects.create(funzione="b")
    Lavoro.objects.create(funzione="c", finito=adesso - datetime.timedelta(days=1), azienda=alfa)
    Lavoro.objects.create(funzione="d")
    richiesta = RequestFactory().get("/")

    def ordine(o):
        return [lavoro.funzione for lavoro in filtri.applica(vista, richiesta, Lavoro.objects.all(), {"o": o})]
    assert ordine("finito") == ["c", "a", "b", "d"] and ordine("-finito") == ["a", "c", "b", "d"]
    # un campo collegato segue ancora l'ordine del suo modello (le aziende per nome), con i vuoti in fondo
    assert ordine("azienda") == ["c", "a", "b", "d"] and ordine("-azienda") == ["a", "c", "b", "d"]
    # un campo che non è mai vuoto si ordina come prima
    assert ordine("funzione") == ["a", "b", "c", "d"] and ordine("-funzione") == ["d", "c", "b", "a"]
    assert "CASE" not in str(filtri.applica(vista, richiesta, Lavoro.objects.all(), {"o": "funzione"}).query)


@pytest.mark.django_db
def test_i_vuoti_in_fondo_nei_due_versi():
    _ordini_con_i_vuoti()


@pytest.mark.postgres
@pytest.mark.django_db
def test_i_vuoti_in_fondo_nei_due_versi_su_postgres():
    _ordini_con_i_vuoti()
