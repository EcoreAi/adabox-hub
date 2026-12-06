"""Import e campi personalizzati: si associano a una colonna con la loro etichetta, aggiornando quelli senza colonna
restano come sono, un campo personalizzato obbligatorio non ferma l'importazione di record nuovi."""
import pytest
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile

from core import importa
from core.models import Azienda, CampoPersonalizzato
from core.viste import registry

URL = "/core/aziende/importa/"


@pytest.fixture(autouse=True)
def privati(settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path


@pytest.fixture
def vista(monkeypatch):
    v = registry.per_modello(Azienda)
    monkeypatch.setattr(v, "import_key", "partita_iva")
    return v


@pytest.fixture
def settore(db):
    return CampoPersonalizzato.objects.create(modello=ContentType.objects.get_for_model(Azienda), nome="settore",
                                              label="Settore", tipo="scelta", scelte="edile|Edilizia\nlegno|Legno")


def _csv(testo):
    return SimpleUploadedFile("aziende.csv", ("﻿" + testo).encode("utf-8"))


def _carica(client, testo):
    return client.post(URL, {"fase": "carica", "file": _csv(testo)})


def _mappa(r):
    return {f"col_{i}": scelto for i, _, scelto in r.context["intestazioni"]}


def test_aggiornando_i_campi_personalizzati_senza_colonna_restano(client, superuser, vista, settore):
    """Il file ha solo la partita IVA e il telefono: il settore (e le chiavi di campi non più definiti) restano."""
    a = Azienda.objects.create(nome="Rossi", partita_iva="222", proprieta={"settore": "edile", "vecchio": 1})
    r = _carica(client, "Partita IVA;Telefono\n222;0612345\n")
    r = client.post(URL, {"fase": "importa", "aggiorna": "1", **_mappa(r)})
    assert r.status_code == 302
    a.refresh_from_db()
    assert a.telefono == "0612345" and a.proprieta == {"settore": "edile", "vecchio": 1}


def test_un_campo_personalizzato_si_associa_con_la_sua_etichetta_e_si_aggiorna(client, superuser, vista, settore):
    a = Azienda.objects.create(nome="Rossi", partita_iva="222", proprieta={"settore": "edile"})
    r = _carica(client, "Partita IVA;Settore\n222;Legno\n")
    assert ("prop_settore", "Settore") in r.context["campi"]
    assert [s for _, _, s in r.context["intestazioni"]] == ["partita_iva", "prop_settore"]
    assert "Settore" in r.content.decode()
    r = client.post(URL, {"fase": "importa", "aggiorna": "1", **_mappa(r)})
    assert r.status_code == 302
    a.refresh_from_db()
    assert a.proprieta == {"settore": "legno"}


def test_campo_personalizzato_obbligatorio_si_importa_con_la_sua_colonna(client, superuser, vista):
    CampoPersonalizzato.objects.create(modello=ContentType.objects.get_for_model(Azienda), nome="zona", label="Zona",
                                       obbligatorio=True)
    r = _carica(client, "Nome;Partita IVA\nNuova Srl;111\n")
    r = client.post(URL, {"fase": "prova", **_mappa(r)})
    assert [(e["campo"], e["messaggio"]) for e in r.context["errori"]] == [("Zona", "Questo campo è obbligatorio.")]
    r = _carica(client, "Nome;Partita IVA;Zona\nNuova Srl;111;Nord\n")
    assert _mappa(r)["col_2"] == "prop_zona"
    r = client.post(URL, {"fase": "importa", **_mappa(r)})
    assert r.status_code == 302
    assert Azienda.objects.get(partita_iva="111").proprieta == {"zona": "Nord"}


def test_aggiornando_un_obbligatorio_senza_colonna_non_si_controlla(client, superuser, vista):
    """Un campo personalizzato obbligatorio aggiunto dopo, vuoto nei record di prima: aggiornarli da un file che non lo
    ha non dà errore e non lo tocca."""
    CampoPersonalizzato.objects.create(modello=ContentType.objects.get_for_model(Azienda), nome="zona", label="Zona",
                                       obbligatorio=True)
    a = Azienda.objects.create(nome="Rossi", partita_iva="222")
    r = _carica(client, "Partita IVA;Telefono\n222;0612345\n")
    r = client.post(URL, {"fase": "importa", "aggiorna": "1", **_mappa(r)})
    assert r.status_code == 302
    a.refresh_from_db()
    assert a.telefono == "0612345" and a.proprieta == {}


def test_il_nome_tecnico_propone_il_campo_ma_non_toglie_il_posto_a_un_campo_dell_app(vista, superuser, rf, db):
    ct = ContentType.objects.get_for_model(Azienda)
    CampoPersonalizzato.objects.create(modello=ct, nome="codice_sdi", label="Codice destinatario")
    CampoPersonalizzato.objects.create(modello=ct, nome="citta_bis", label="Città")       # stessa etichetta di «citta»
    richiesta = rf.get("/")
    richiesta.user, richiesta.azienda = superuser, Azienda.objects.get(pk=1)
    assert importa.proponi(vista, ["codice_sdi", "Codice destinatario", "Città"], richiesta) == [
        "prop_codice_sdi", "prop_codice_sdi", "citta"]
    assert all(not n.startswith("prop_") for n, _ in importa.campi(vista))      # senza richiesta, come prima
