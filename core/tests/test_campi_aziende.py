"""«Campi personalizzati» tra più aziende: chi non è superutente vede i campi per tutte le aziende e quelli delle aziende
in cui lavora, sceglie l'«Azienda» solo tra le sue e non apre, non cambia e non elimina i campi delle altre (pagina,
API, Ada). Il superutente (Global Admin) vede e cambia tutto."""
import json

import pytest
from django.apps import apps
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType

from core.models import Azienda, CampoPersonalizzato, TokenApi

pytestmark = pytest.mark.django_db
API = "/api/v1/core/campi/"


@pytest.fixture
def scena(client):
    mia, seconda = Azienda.objects.get(pk=1), Azienda.objects.create(nome="Seconda Srl")
    altra = Azienda.objects.create(nome="Estranea Spa")
    studio = User.objects.create_user("studio", "s@example.com", "x")
    studio.user_permissions.add(*Permission.objects.filter(
        content_type__app_label="core", codename__in=["view_campopersonalizzato", "add_campopersonalizzato",
                                                      "change_campopersonalizzato", "delete_campopersonalizzato"]))
    studio.profilo.aziende.set([mia, seconda])
    studio.profilo.azienda_predefinita = mia
    studio.profilo.save()
    tipo = ContentType.objects.get_for_model(Azienda)
    crea = CampoPersonalizzato.objects.create
    campi = {"tutte": crea(modello=tipo, nome="settore", label="Settore di tutti"),
             "mia": crea(modello=tipo, nome="zona", label="Zona della mia", azienda=mia),
             "altra": crea(modello=tipo, nome="riservato", label="Campo riservato altrui", azienda=altra)}
    client.force_login(User.objects.get(pk=studio.pk))
    return {"mia": mia, "seconda": seconda, "altra": altra, "studio": studio, "tipo": tipo, "campi": campi}


def _nuovo(scena, **extra):
    return {"modello": scena["tipo"].pk, "label": "Nuovo", "nome": "nuovo", "tipo": "testo", "ordine": "10", **extra}


def test_lista_scheda_e_filtro_solo_delle_proprie_aziende(client, scena):
    campi = scena["campi"]
    html = client.get("/core/campi/").content.decode()
    assert "Settore di tutti" in html and "Zona della mia" in html
    assert "Campo riservato altrui" not in html and "Estranea Spa" not in html
    for pagina in ("", "modifica/", "elimina/"):
        assert client.get(f"/core/campi/{campi['altra'].pk}/{pagina}").status_code == 404
    assert client.post(f"/core/campi/{campi['altra'].pk}/elimina/").status_code == 404
    assert client.post(f"/core/campi/{campi['altra'].pk}/modifica/", _nuovo(scena)).status_code == 404
    assert CampoPersonalizzato.objects.filter(pk=campi["altra"].pk, label="Campo riservato altrui").exists()
    assert client.get(f"/core/campi/{campi['mia'].pk}/").status_code == 200
    assert client.get(f"/core/campi/{campi['tutte'].pk}/").status_code == 200


def test_azienda_si_sceglie_solo_tra_le_proprie(client, scena):
    html = client.get("/core/campi/nuovo/").content.decode()
    assert "Seconda Srl" in html and "Estranea Spa" not in html
    r = client.post("/core/campi/nuovo/", _nuovo(scena, azienda=scena["altra"].pk))
    assert r.status_code == 200 and not CampoPersonalizzato.objects.filter(nome="nuovo").exists()
    assert client.post("/core/campi/nuovo/", _nuovo(scena, azienda=scena["seconda"].pk)).status_code == 302
    assert client.post("/core/campi/nuovo/", _nuovo(scena, nome="per_tutte")).status_code == 302
    assert CampoPersonalizzato.objects.get(nome="nuovo").azienda == scena["seconda"]
    assert CampoPersonalizzato.objects.get(nome="per_tutte").azienda is None
    mio = scena["campi"]["mia"]
    r = client.post(f"/core/campi/{mio.pk}/modifica/", _nuovo(scena, nome="zona", azienda=scena["altra"].pk))
    assert r.status_code == 200
    mio.refresh_from_db()
    assert mio.azienda == scena["mia"]


def test_api_solo_dei_campi_delle_proprie_aziende(client, scena):
    _, token = TokenApi.genera(scena["studio"], "t")
    h = {"HTTP_AUTHORIZATION": f"Bearer {token}"}
    campi = scena["campi"]
    etichette = {c["label"] for c in client.get(API, {"per_page": 200}, **h).json()["results"]}
    assert etichette == {"Settore di tutti", "Zona della mia"}
    assert client.get(f"{API}{campi['altra'].pk}/", **h).status_code == 404
    assert client.patch(f"{API}{campi['altra'].pk}/", json.dumps({"label": "Preso"}), content_type="application/json",
                        **h).status_code == 404
    assert client.delete(f"{API}{campi['altra'].pk}/", **h).status_code == 404
    r = client.post(API, json.dumps({**_nuovo(scena), "azienda": scena["altra"].pk, "ordine": 10}),
                    content_type="application/json", **h)
    assert r.status_code == 422 and "azienda" in r.json()["errori"]
    assert CampoPersonalizzato.objects.get(pk=campi["altra"].pk).label == "Campo riservato altrui"
    assert not CampoPersonalizzato.objects.filter(nome="nuovo").exists()


def test_ada_solo_dei_campi_delle_proprie_aziende(scena):
    if not apps.is_installed("ai"):
        pytest.skip("serve l'Assistente AI")
    from ai import strumenti
    from ai.strumenti import scritture, viste
    contesto = strumenti.Contesto(utente=User.objects.get(pk=scena["studio"].pk), azienda=scena["mia"])
    trovati = viste.cerca_record(contesto, "core.campi", limite=50)
    assert {r["id"] for r in trovati["risultati"]} == {scena["campi"]["tutte"].pk, scena["campi"]["mia"].pk}
    with pytest.raises(strumenti.ErroreStrumento):
        viste.leggi_record(contesto, "core.campi", scena["campi"]["altra"].pk)
    with pytest.raises(strumenti.ErroreStrumento):
        scritture.anteprima_crea(contesto, "core.campi", {**_nuovo(scena), "azienda": scena["altra"].pk})
    with pytest.raises(strumenti.ErroreStrumento):
        scritture.anteprima_elimina(contesto, "core.campi", scena["campi"]["altra"].pk)


def test_il_superutente_vede_e_cambia_tutti_i_campi(client, scena):
    root = User.objects.create_superuser("root", "r@example.com", "x")
    root.profilo.aziende.set([scena["mia"]])
    client.force_login(root)
    html = client.get("/core/campi/").content.decode()
    assert "Campo riservato altrui" in html
    assert "Estranea Spa" in client.get("/core/campi/nuovo/").content.decode()
    assert client.post("/core/campi/nuovo/", _nuovo(scena, azienda=scena["altra"].pk)).status_code == 302
    altro = scena["campi"]["altra"]
    assert client.post(f"/core/campi/{altro.pk}/elimina/").status_code == 302
    assert not CampoPersonalizzato.objects.filter(pk=altro.pk).exists()
