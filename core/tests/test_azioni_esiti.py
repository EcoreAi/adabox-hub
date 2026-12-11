"""Bottoni e azioni che non riescono, bottoni che chiedono un testo, record che non si eliminano: pagina e API
(kernel 1.27). Ada è in addons/ai/tests/test_esiti_bottoni.py."""
import json

import pytest
from django.contrib.auth.models import Permission, User
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.urls import reverse

from core.models import Azienda, TokenApi
from core.viste import azioni, registry

API = "/api/v1/core/aziende/"


def _utente(client, *codenames, nome="op"):
    u = User.objects.create_user(nome, f"{nome}@example.com", "pass12345!")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="core", codename__in=codenames))
    u = User.objects.get(pk=u.pk)
    client.force_login(u)
    return u


def _bearer(u):
    _, chiaro = TokenApi.genera(u, "test")
    return {"HTTP_AUTHORIZATION": f"Bearer {chiaro}"}


def _messaggi(r):
    return [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]


@pytest.fixture
def beta(db):
    return Azienda.objects.create(nome="Beta Srl", citta="Roma", attiva=False)


@pytest.fixture
def vista():
    return registry.per_modello(Azienda)


def _bottone(eccezione):
    """Un «Attiva» che non riesce: prima di scrivere, come i servizi dei moduli."""
    def attiva(request, obj):
        raise eccezione
    return attiva


# --- pulsanti che non riescono ---

@pytest.mark.django_db
@pytest.mark.parametrize("eccezione", [azioni.NonRiuscito("Manca la partita IVA."),
                                       ValidationError("Manca la partita IVA.")])
def test_bottone_non_riuscito_nella_pagina_messaggio_rosso_e_niente_di_fatto(client, beta, vista, monkeypatch, eccezione):
    monkeypatch.setattr(vista, "attiva", _bottone(eccezione))
    _utente(client, "view_azienda", "change_azienda")
    r = client.post(reverse("core:aziende_bottone", kwargs={"pk": beta.pk, "nome": "attiva"}))
    assert r.status_code == 302 and r["Location"] == reverse("core:aziende_dettaglio", kwargs={"pk": beta.pk})
    assert _messaggi(r) == [("error", "Manca la partita IVA.")]
    beta.refresh_from_db()
    assert not beta.attiva


@pytest.mark.django_db
def test_azione_di_massa_non_riuscita(client, beta, vista, monkeypatch):
    def disattiva(request, queryset):
        raise ValidationError(["Una è in uso.", "Riprova."])
    monkeypatch.setattr(vista, "disattiva", disattiva)
    _utente(client, "view_azienda", "change_azienda")
    r = client.post(reverse("core:aziende_azione", kwargs={"nome": "disattiva"}), {"pk": [beta.pk]})
    assert r.status_code == 302 and r["Location"] == reverse("core:aziende_lista")
    assert _messaggi(r) == [("error", "Una è in uso. Riprova.")]


@pytest.mark.django_db
@pytest.mark.parametrize("eccezione", [azioni.NonRiuscito("Manca la partita IVA."),
                                       ValidationError("Manca la partita IVA.")])
def test_bottone_non_riuscito_dalla_api_400_con_il_motivo(client, beta, vista, monkeypatch, eccezione):
    monkeypatch.setattr(vista, "attiva", _bottone(eccezione))
    u = _utente(client, "view_azienda", "change_azienda")
    r = client.post(f"{API}{beta.pk}/azioni/attiva/", **_bearer(u))
    assert r.status_code == 400 and r.json() == {"detail": "Manca la partita IVA."}
    beta.refresh_from_db()
    assert not beta.attiva


@pytest.mark.django_db
def test_bottone_riuscito_resta_come_prima(client, beta):
    u = _utente(client, "view_azienda", "change_azienda")
    r = client.post(f"{API}{beta.pk}/azioni/attiva/", **_bearer(u))
    assert r.status_code == 200 and r.json()["esito"] == "Azienda «Beta Srl» attivata." and r.json()["dati"]["attiva"]
    Azienda.objects.filter(pk=beta.pk).update(attiva=False)
    r = client.post(reverse("core:aziende_bottone", kwargs={"pk": beta.pk, "nome": "attiva"}))
    assert _messaggi(r) == [("success", "Azienda «Beta Srl» attivata.")] and Azienda.objects.get(pk=beta.pk).attiva


# --- bottoni che chiedono un testo ---

def _con_testo(ricevuti):
    def attiva(request, obj):
        ricevuti.append(azioni.testo(request))
        return "Fatto."
    attiva.short_description = "Attiva"
    attiva.chiede_testo = "Perché la riattivi (facoltativo)"
    return attiva


@pytest.mark.django_db
def test_bottone_che_chiede_un_testo_nella_pagina(client, beta, vista, monkeypatch):
    ricevuti = []
    monkeypatch.setattr(vista, "attiva", _con_testo(ricevuti))
    _utente(client, "view_azienda", "change_azienda")
    url = reverse("core:aziende_bottone", kwargs={"pk": beta.pk, "nome": "attiva"})
    dettaglio = client.get(reverse("core:aziende_dettaglio", kwargs={"pk": beta.pk}))
    html = dettaglio.content.decode()
    assert f'href="{url}" hx-get="{url}"' in html and f'<form method="post" action="{url}">' not in html
    assert "attiva" in [n for n, _, _ in dettaglio.context["bottoni"]]       # «bottoni» resta (nome, etichetta, url)
    assert dettaglio.context["bottoni_con_testo"] == {"attiva"}
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert "<html" not in finestra and "Perché la riattivi (facoltativo)" in finestra
    assert 'name="testo"' in finestra and f'action="{url}"' in finestra and ricevuti == []
    assert "<html" in client.get(url).content.decode()                      # senza JavaScript: una pagina
    client.post(url, {"testo": "  Ha pagato.  "})
    client.post(url)
    assert ricevuti == ["Ha pagato.", ""]


@pytest.mark.django_db
def test_bottone_che_chiede_un_testo_dalla_api(client, beta, vista, monkeypatch):
    ricevuti = []
    monkeypatch.setattr(vista, "attiva", _con_testo(ricevuti))
    u = _utente(client, "view_azienda", "change_azienda")
    h = _bearer(u)
    url = f"{API}{beta.pk}/azioni/attiva/"
    assert client.post(url, json.dumps({"testo": "Ha pagato."}), content_type="application/json", **h).status_code == 200
    assert client.post(url, **h).status_code == 200
    assert client.post(url, json.dumps({"testo": 3}), content_type="application/json", **h).status_code == 400
    assert ricevuti == ["Ha pagato.", ""]
    doc = client.get("/api/v1/openapi.json").json()["paths"][f"{API}{{pk}}/azioni/{{nome}}/"]
    assert "testo" in json.dumps(doc["post"]["requestBody"]) and "400" in doc["post"]["responses"]


@pytest.mark.django_db
def test_bottone_senza_testo_non_lo_riceve_e_get_non_lo_preme(client, beta):
    _utente(client, "view_azienda", "change_azienda")
    url = reverse("core:aziende_bottone", kwargs={"pk": beta.pk, "nome": "attiva"})
    r = client.get(url)
    assert r.status_code == 302 and r["Location"] == reverse("core:aziende_dettaglio", kwargs={"pk": beta.pk})
    assert not Azienda.objects.get(pk=beta.pk).attiva


@pytest.mark.django_db
def test_get_del_bottone_con_gli_stessi_controlli_del_post(client, beta, vista, monkeypatch):
    monkeypatch.setattr(vista, "attiva", _con_testo([]))
    _utente(client, "view_azienda")
    assert client.get(reverse("core:aziende_bottone", kwargs={"pk": beta.pk, "nome": "attiva"})).status_code == 403
    assert client.get(reverse("core:aziende_bottone", kwargs={"pk": beta.pk, "nome": "esplodi"})).status_code == 404


# --- bottoni che chiedono solo una conferma ---

def _con_conferma(ricevuti):
    def attiva(request, obj):
        ricevuti.append(azioni.testo(request))
        return "Fatto."
    attiva.short_description = "Attiva"
    attiva.chiede_conferma = "L'azienda torna tra quelle attive."
    return attiva


@pytest.mark.django_db
def test_bottone_che_chiede_solo_una_conferma_nella_pagina(client, beta, vista, monkeypatch):
    """La finestra ha la domanda, «Annulla» e il bottone, senza un campo da scrivere; il bottone parte con il POST."""
    ricevuti = []
    monkeypatch.setattr(vista, "attiva", _con_conferma(ricevuti))
    _utente(client, "view_azienda", "change_azienda")
    url = reverse("core:aziende_bottone", kwargs={"pk": beta.pk, "nome": "attiva"})
    dettaglio = client.get(reverse("core:aziende_dettaglio", kwargs={"pk": beta.pk}))
    html = dettaglio.content.decode()
    assert f'href="{url}" hx-get="{url}"' in html and f'<form method="post" action="{url}">' not in html
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert "<html" not in finestra and "L&#x27;azienda torna tra quelle attive." in finestra
    assert "<textarea" not in finestra and 'name="testo"' not in finestra
    assert f'action="{url}"' in finestra and "Annulla" in finestra and ">Attiva</button>" in finestra
    assert "<html" in client.get(url).content.decode() and ricevuti == []          # senza JavaScript: una pagina
    client.post(url)
    assert ricevuti == [""]


@pytest.mark.django_db
def test_bottone_che_chiede_solo_una_conferma_dalla_api(client, beta, vista, monkeypatch):
    """Dalla API parte come un bottone senza testo: un testo mandato non arriva al bottone."""
    ricevuti = []
    monkeypatch.setattr(vista, "attiva", _con_conferma(ricevuti))
    u = _utente(client, "view_azienda", "change_azienda")
    h = _bearer(u)
    url = f"{API}{beta.pk}/azioni/attiva/"
    assert client.post(url, **h).status_code == 200
    assert client.post(url, json.dumps({"testo": "Ha pagato."}), content_type="application/json", **h).status_code == 200
    assert ricevuti == ["", ""]


# --- record che non si eliminano ---

MOTIVO = "Beta ha delle fatture: per non usarla più togli la spunta ad «Attiva»."


@pytest.mark.django_db
def test_motivo_per_cui_non_si_elimina_nella_pagina(client, beta, vista, monkeypatch):
    monkeypatch.setattr(vista, "motivo_non_eliminabile", lambda request, obj: MOTIVO if obj.pk == beta.pk else None)
    _utente(client, "view_azienda", "delete_azienda")
    url = reverse("core:aziende_elimina", kwargs={"pk": beta.pk})
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert MOTIVO in finestra and "«Beta Srl» non si elimina" in finestra and "hx-post" not in finestra
    pagina = client.get(url).content.decode()
    assert "<html" in pagina and MOTIVO in pagina and "Torna alla scheda" in pagina and f'action="{url}"' not in pagina
    r = client.post(url)
    assert r.status_code == 302 and r["Location"] == reverse("core:aziende_dettaglio", kwargs={"pk": beta.pk})
    assert _messaggi(r) == [("error", MOTIVO)] and Azienda.objects.filter(pk=beta.pk).exists()


@pytest.mark.django_db
def test_motivo_per_cui_non_si_elimina_dalla_api_409(client, beta, vista, monkeypatch):
    monkeypatch.setattr(vista, "motivo_non_eliminabile", lambda request, obj: MOTIVO)
    u = _utente(client, "view_azienda", "delete_azienda")
    r = client.delete(f"{API}{beta.pk}/", **_bearer(u))
    assert r.status_code == 409 and r.json() == {"detail": MOTIVO} and Azienda.objects.filter(pk=beta.pk).exists()


@pytest.mark.django_db
def test_riferimenti_protetti_dalla_api_409_non_500(client, beta, monkeypatch):
    def protetta(self, *args, **kwargs):
        raise ProtectedError("riferita", set())
    monkeypatch.setattr(Azienda, "delete", protetta)
    u = _utente(client, "view_azienda", "delete_azienda")
    r = client.delete(f"{API}{beta.pk}/", **_bearer(u))
    assert r.status_code == 409 and r.json() == {"detail": "Impossibile eliminare «Beta Srl»: altri dati vi fanno riferimento."}
