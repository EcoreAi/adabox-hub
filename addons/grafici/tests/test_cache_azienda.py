"""L'istantanea dei dati di un grafico vale solo per l'azienda in cui è calcolata: dopo un cambio di azienda il
grafico si ricalcola, e il ricalcolo automatico lavora nell'azienda dell'istantanea."""
import datetime
import json
import re

import pytest
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from core.models import Azienda
from core.viste.interroga import ErroreInterrogazione
from grafici import lavori, motore
from grafici.models import Grafico, Pagina
from grafici.tests.aiuti import in_pagina


def _serie(html, dom):
    m = re.search(rf'<script id="{dom}" type="application/json">(.*?)</script>', html)
    return json.loads(m.group(1)) if m else None


def _richiesta(utente, azienda):
    request = RequestFactory().get("/")
    request.user, request.azienda = utente, azienda
    return request


@pytest.fixture
def attivita(db):
    from todo.models import Attivita
    az = Azienda.objects.get(pk=1)
    Attivita.objects.create(azienda=az, titolo="Alfa")
    Attivita.objects.create(azienda=az, titolo="Beta", stato=Attivita.FATTA)
    Attivita.objects.create(azienda=az, titolo="Gamma", stato=Attivita.FATTA)
    return az


@pytest.fixture
def due_aziende(superuser, attivita):
    from todo.models import Attivita
    seconda = Azienda.objects.create(nome="Seconda Srl")
    superuser.profilo.aziende.add(attivita, seconda)
    superuser.profilo.azienda_predefinita = attivita
    superuser.profilo.save(update_fields=["azienda_predefinita"])
    Attivita.objects.create(azienda=seconda, titolo="Zeta")
    return attivita, seconda


def _in_azienda(client, azienda):
    sessione = client.session
    sessione["azienda_id"] = azienda.pk
    sessione.save()


@pytest.mark.django_db
def test_dopo_il_cambio_di_azienda_il_grafico_si_ricalcola_per_quella_azienda(client, superuser, due_aziende, monkeypatch):
    prima, seconda = due_aziende
    g = Grafico.objects.create(utente=superuser, titolo="Quante", tipo="kpi", spec={"vista": "todo.attivita", "misura": "count"})
    assert motore.aggiorna(g, _richiesta(superuser, prima))[0]["valore"] == 3
    g.refresh_from_db()
    assert g.azienda_dati == prima
    assert motore.aggiorna(g, _richiesta(superuser, seconda))[0]["valore"] == 1          # non i 3 della prima dalla cache
    g.refresh_from_db()
    assert g.azienda_dati == seconda and g.dati["valore"] == 1
    # nella stessa azienda la cache vale ancora; se il ricalcolo in un'altra fallisce, niente numeri dell'altra azienda
    def guasto(*args, **kwargs):
        raise ErroreInterrogazione("guasto")
    monkeypatch.setattr(motore, "dati_di", guasto)
    dati, errore = motore.aggiorna(g, _richiesta(superuser, seconda))
    assert dati["valore"] == 1 and errore == ""
    assert motore.aggiorna(g, _richiesta(superuser, prima)) == ({}, "guasto")


@pytest.mark.django_db
def test_un_istantanea_senza_azienda_non_e_mai_fresca_ma_resta_in_un_guasto(superuser, due_aziende, monkeypatch):
    prima, _ = due_aziende
    g = Grafico.objects.create(utente=superuser, titolo="Quante", tipo="kpi", spec={"vista": "todo.attivita", "misura": "count"},
                               dati={"valore": 99}, aggiornato=timezone.now())         # salvata prima della 1.17
    assert motore.aggiorna(g, _richiesta(superuser, prima))[0]["valore"] == 3
    Grafico.objects.filter(pk=g.pk).update(azienda_dati=None, dati={"valore": 99})
    g.refresh_from_db()

    def guasto(*args, **kwargs):
        raise ErroreInterrogazione("guasto")
    monkeypatch.setattr(motore, "dati_di", guasto)
    assert motore.aggiorna(g, _richiesta(superuser, prima)) == ({"valore": 99}, "guasto")


@pytest.mark.django_db
def test_la_card_e_il_csv_dopo_il_cambio_di_azienda(client, superuser, due_aziende):
    prima, seconda = due_aziende
    p = Pagina.objects.create(utente=superuser, titolo="Direzione")
    g = in_pagina(p, utente=superuser, titolo="Per stato", spec={"vista": "todo.attivita", "per": "stato"})
    _in_azienda(client, prima)
    html = client.get(reverse("grafici:pagina", args=[p.pk])).content.decode()
    assert _serie(html, f"wd-g-{g.pk}")["valori"] == [1.0, 2.0]
    _in_azienda(client, seconda)
    html = client.get(reverse("grafici:pagina", args=[p.pk])).content.decode()
    assert _serie(html, f"wd-g-{g.pk}")["valori"] == [1.0]
    _in_azienda(client, prima)
    assert "Fatta;2" in client.get(reverse("grafici:grafico_csv", args=[g.pk])).content.decode("utf-8-sig")
    _in_azienda(client, seconda)
    testo = client.get(reverse("grafici:grafico_csv", args=[g.pk])).content.decode("utf-8-sig")
    assert "Aperta;1" in testo and "Fatta" not in testo


@pytest.mark.django_db
def test_il_ricalcolo_automatico_calcola_nell_azienda_dell_istantanea(superuser, due_aziende):
    prima, seconda = due_aziende
    vecchio = timezone.now() - datetime.timedelta(hours=2)
    g = Grafico.objects.create(utente=superuser, titolo="Quante", tipo="kpi", spec={"vista": "todo.attivita", "misura": "count"},
                               aggiorna_ogni=1, aggiornato=vecchio, azienda_dati=seconda, dati={"valore": 99})
    assert lavori.aggiorna_scaduti() == 1
    g.refresh_from_db()
    assert g.azienda_dati == seconda and g.dati["valore"] == 1                              # non quella predefinita
    # se il proprietario non lavora più in quell'azienda: la sua predefinita, segnata come azienda dei dati
    superuser.profilo.aziende.remove(seconda)
    Grafico.objects.filter(pk=g.pk).update(aggiornato=vecchio)
    assert lavori.aggiorna_scaduti() == 1
    g.refresh_from_db()
    assert g.azienda_dati == prima and g.dati["valore"] == 3


@pytest.mark.django_db
def test_l_ora_dei_dati_solo_con_i_numeri_dell_istantanea(client, superuser, due_aziende, monkeypatch):
    """Se in un'altra azienda il ricalcolo non riesce, la card non ha numeri e nemmeno l'ora dell'istantanea dell'altra
    azienda («dati delle …»); nella stessa azienda, in un guasto, numeri e ora sono quelli dell'istantanea."""
    prima, seconda = due_aziende
    p = Pagina.objects.create(utente=superuser, titolo="Direzione")
    g = in_pagina(p, utente=superuser, titolo="Per stato", spec={"vista": "todo.attivita", "per": "stato"})
    _in_azienda(client, prima)
    assert 'class="an-ora"' in client.get(reverse("grafici:pagina", args=[p.pk])).content.decode()
    g.refresh_from_db()

    def guasto(*args, **kwargs):
        raise ErroreInterrogazione("guasto")
    monkeypatch.setattr(motore, "dati_di", guasto)
    _in_azienda(client, seconda)
    html = client.get(reverse("grafici:pagina", args=[p.pk])).content.decode()
    assert "guasto" in html and 'class="an-ora"' not in html
    w = motore.widget_salvato(g, _richiesta(superuser, seconda))
    assert w["errore"] == "guasto" and w["aggiornato"] is None
    w = motore.widget_salvato(g, _richiesta(superuser, prima), forza=True)
    assert w["errore"] == "guasto" and w["aggiornato"] == g.aggiornato and w["serie"]["valori"] == [1.0, 2.0]
