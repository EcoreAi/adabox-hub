"""«Chiama un webhook»: solo https verso indirizzi pubblici, come i webhook dei Connettori (core.rete). Prima chiamava
qualsiasi indirizzo http o https, anche della rete interna, e lo Storico diceva che cosa rispondeva."""
import json

import httpx2 as httpx
import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from automazioni import motore, regole as controlli
from automazioni.models import Esecuzione, Regola
from contatti.models import Contatto
from core import rete
from core.models import Azienda


@pytest.fixture
def azienda(db):
    return Azienda.objects.get(pk=1)


@pytest.fixture
def ricevute(monkeypatch):
    arrivate = []
    monkeypatch.setattr(motore, "HTTP", httpx.Client(transport=httpx.MockTransport(
        lambda r: arrivate.append(r) or httpx.Response(200))))
    return arrivate


def _testi(esecuzione):
    return " ".join(p["testo"] for p in esecuzione.dettaglio)


def _regola(azienda, url):
    """Una regola con il solo webhook, salvata senza passare dal form: così vale anche per le regole scritte prima
    della correzione, con indirizzi che oggi il form rifiuta. Il contatto va creato prima, se no la regola scatta già
    alla sua nascita."""
    root = User.objects.create_superuser("root", "r@x.it", "x")
    return Regola.objects.create(azienda=azienda, creata_da=root, salvata_da=root, attiva=True, nome="Avvisa il gestionale",
                                 evento="v_contatti_contatto.creato", condizioni=[],
                                 azioni=[{"tipo": "webhook", "url": url, "segreto": ""}])


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "::1"])
def test_il_webhook_non_chiama_la_rete_interna(azienda, ricevute, monkeypatch, ip):
    monkeypatch.setattr(rete.socket, "getaddrinfo", lambda h, p, **k: [(2, 1, 6, "", (ip, p))])
    contatto = Contatto.objects.create(azienda=azienda, nome="Rossi")
    esecuzione = motore.applica(_regola(azienda, "https://gestionale.example.com/hook"), contatto)
    assert not ricevute
    assert esecuzione.esito == Esecuzione.ERRORE
    assert "non pubblico" in _testi(esecuzione) and "risponde" not in _testi(esecuzione)


@pytest.mark.parametrize("url", ["http://gestionale.example.com/hook", "http://127.0.0.1:9/x"])
def test_una_regola_vecchia_con_http_non_parte(azienda, ricevute, monkeypatch, url):
    monkeypatch.setattr(rete.socket, "getaddrinfo", lambda h, p, **k: [(2, 1, 6, "", ("93.184.216.34", p))])
    contatto = Contatto.objects.create(azienda=azienda, nome="Rossi")
    esecuzione = motore.applica(_regola(azienda, url), contatto)
    assert not ricevute and esecuzione.esito == Esecuzione.ERRORE and "https" in _testi(esecuzione)


def test_un_indirizzo_pubblico_si_chiama_su_quell_indirizzo(azienda, ricevute, monkeypatch):
    monkeypatch.setattr(rete.socket, "getaddrinfo", lambda h, p, **k: [(2, 1, 6, "", ("93.184.216.34", p))])
    contatto = Contatto.objects.create(azienda=azienda, nome="Rossi")
    esecuzione = motore.applica(_regola(azienda, "https://gestionale.example.com/hook?x=1"), contatto)
    assert esecuzione.esito == Esecuzione.FATTA, _testi(esecuzione)
    [r] = ricevute
    assert r.url.host == "93.184.216.34" and r.url.path == "/hook" and r.url.query == b"x=1"
    assert r.headers["host"] == "gestionale.example.com" and json.loads(r.content)["id"] == contatto.pk


@pytest.mark.parametrize("url", ["http://gestionale.example.com/hook", "https://u:p@gestionale.example.com/",
                                 "https://gestionale.example.com:8443/", "ftp://gestionale.example.com/"])
def test_il_form_della_regola_vuole_un_indirizzo_https_normale(azienda, url):
    from types import SimpleNamespace
    richiesta = SimpleNamespace(user=User.objects.create_superuser("root", "r@x.it", "x"), azienda=azienda)
    with pytest.raises(ValidationError, match="https"):
        controlli.pulisci({"nome": "X", "evento": "v_contatti_contatto.creato",
                           "azioni": json.dumps([{"tipo": "webhook", "url": url}])}, richiesta)
