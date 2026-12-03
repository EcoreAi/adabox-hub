"""«Emetti», «Fattura elettronica (XML)» e «Invia per email» che non riescono: in rosso nella pagina,
400 con il motivo dalla API, niente di fatto (kernel 1.26)."""
import pytest
from django.contrib.messages import get_messages

from contatti.models import Contatto
from core.models import TokenApi
from fatturazione import operazioni

from .test_fatturazione import _fattura, scena  # noqa: F401  (fixture)


def _errori(r):
    return [str(m) for m in get_messages(r.wsgi_request) if m.level_tag == "error"]


def _api(client, utente, percorso):
    _, token = TokenApi.genera(utente, "t")
    return client.post(f"/api/v1/fatturazione/{percorso}", HTTP_AUTHORIZATION=f"Bearer {token}")


@pytest.fixture
def privato(scena):  # noqa: F811
    azienda, _, monitor, _ = scena
    cliente = Contatto.objects.create(azienda=azienda, nome="Mario Bianchi", cliente=True)
    return _fattura(azienda, cliente, [(monitor, 1)])


def test_emetti_non_riuscito(client, superuser, privato):
    r = client.post(f"/fatturazione/fatture/{privato.pk}/bottone/emetti/")
    assert r.status_code == 302 and r["Location"] == f"/fatturazione/fatture/{privato.pk}/"
    assert any("né partita IVA né codice fiscale" in m for m in _errori(r))
    r = _api(client, superuser, f"fatture/{privato.pk}/azioni/emetti/")
    assert r.status_code == 400 and "né partita IVA né codice fiscale" in r.json()["detail"]
    privato.refresh_from_db()
    assert privato.stato == "bozza" and privato.numero == ""


def test_xml_non_riuscito_dalla_api(client, superuser, scena):  # noqa: F811
    azienda, cliente, monitor, _ = scena
    f = _fattura(azienda, cliente, [(monitor, 1)])
    operazioni.emetti(f)                                    # senza i dati fiscali dell'azienda l'XML non si genera
    r = _api(client, superuser, f"fatture/{f.pk}/azioni/xml/")
    assert r.status_code == 400 and r.json()["detail"]
    r = client.post(f"/fatturazione/fatture/{f.pk}/bottone/xml/")
    assert r.status_code == 302 and _errori(r)


def test_invia_senza_email(client, superuser, scena):  # noqa: F811
    azienda, cliente, monitor, _ = scena
    f = _fattura(azienda, cliente, [(monitor, 1)])
    operazioni.emetti(f)
    Contatto.objects.filter(pk=cliente.pk).update(email="")
    r = client.post(f"/fatturazione/fatture/{f.pk}/bottone/invia/")
    assert _errori(r) == ["Il cliente Rossi Srl non ha un indirizzo email."]
    r = _api(client, superuser, f"fatture/{f.pk}/azioni/invia/")
    assert r.status_code == 400 and r.json() == {"detail": "Il cliente Rossi Srl non ha un indirizzo email."}
