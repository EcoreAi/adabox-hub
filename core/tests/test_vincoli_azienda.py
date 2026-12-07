"""I vincoli unici che comprendono l'azienda (una targa per azienda, un collegamento per sistema…): l'azienda non è un
campo del form, quindi la validazione di Django li salta. Il form delle viste li controlla con l'azienda in cui si
lavora, così la pagina, la API e Ada danno lo stesso errore e non salvano nulla, invece di un errore del database."""
import json

import pytest
from django.apps import apps
from django.contrib.auth.models import User

from core.models import Azienda, TokenApi

pytestmark = [pytest.mark.django_db,
              pytest.mark.skipif(not apps.is_installed("flotta"), reason="serve il Parco auto")]


@pytest.fixture
def scena(client):
    from flotta.models import Veicolo
    azienda = Azienda.objects.get(pk=1)
    altra = Azienda.objects.create(nome="Altra")
    root = User.objects.create_superuser("root", "r@example.com", "x")
    root.profilo.aziende.set([azienda, altra])
    root.profilo.azienda_predefinita = azienda
    root.profilo.save()
    client.force_login(root)
    _, token = TokenApi.genera(root, "t")
    altrove = Veicolo.objects.create(azienda=altra, targa="ZZ999ZZ", modello="Punto")
    return {"azienda": azienda, "root": root, "token": token, "altrove": altrove}


def _salva(client, scena, dove, dati, pk=None):
    """(salvato, testo dell'errore) creando (pk None) o modificando un veicolo dalla pagina, dalla API o da Ada."""
    if dove == "pagina":
        url = f"/flotta/veicoli/{pk}/modifica/" if pk else "/flotta/veicoli/nuovo/"
        r = client.post(url, {"tipo_possesso": "proprieta", "km": "0", **dati})
        return r.status_code == 302, r.content.decode()
    if dove == "api":
        intestazioni = {"HTTP_AUTHORIZATION": f"Bearer {scena['token']}"}
        if pk:
            r = client.patch(f"/api/v1/flotta/veicoli/{pk}/", json.dumps(dati), content_type="application/json",
                             **intestazioni)
            return r.status_code == 200, json.dumps(r.json(), ensure_ascii=False)
        r = client.post("/api/v1/flotta/veicoli/", json.dumps({"tipo_possesso": "proprieta", "km": 0, **dati}),
                        content_type="application/json", **intestazioni)
        return r.status_code == 201, json.dumps(r.json(), ensure_ascii=False)
    from ai import strumenti
    from ai.strumenti import scritture
    contesto = strumenti.Contesto(utente=scena["root"], azienda=scena["azienda"])
    try:
        if pk:
            scritture.anteprima_modifica(contesto, "flotta.veicoli", pk, dati)
            scritture.modifica_record(contesto, "flotta.veicoli", pk, dati)
        else:
            scritture.anteprima_crea(contesto, "flotta.veicoli", dati)
            scritture.crea_record(contesto, "flotta.veicoli", dati)
    except strumenti.ErroreStrumento as e:
        return False, str(e)
    return True, ""


@pytest.mark.parametrize("dove", ["pagina", "api", "ada"])
def test_targa_doppia_fermata_dalla_pagina_dalla_api_e_da_ada(client, scena, dove):
    """Una seconda targa uguale nella stessa azienda, creando o modificando: errore di validazione (nella API 422 con
    il messaggio, per Ada un messaggio leggibile), nessun record salvato. La stessa targa in un'altra azienda va."""
    from flotta.models import Veicolo
    if dove == "ada" and not apps.is_installed("ai"):
        pytest.skip("serve l'Assistente AI")
    assert _salva(client, scena, dove, {"targa": "AA111AA", "modello": "Panda"})[0]
    assert _salva(client, scena, dove, {"targa": "ZZ999ZZ", "modello": "Punto"})[0]      # c'è solo nell'altra azienda
    salvato, testo = _salva(client, scena, dove, {"targa": "aa 111 aa", "modello": "Doppia"})
    assert not salvato and "esiste già" in testo
    if dove == "api":
        assert "__all__" in json.loads(testo)["errori"]
    assert not Veicolo.objects.filter(modello="Doppia").exists()
    secondo = Veicolo.objects.create(azienda=scena["azienda"], targa="BB222BB", modello="Tipo")
    salvato, testo = _salva(client, scena, dove, {"targa": "AA111AA", "modello": "Tipo"}, pk=secondo.pk)
    assert not salvato and "esiste già" in testo
    secondo.refresh_from_db()
    assert secondo.targa == "BB222BB"
    assert _salva(client, scena, dove, {"targa": "CC333CC", "modello": "Tipo"}, pk=secondo.pk)[0]     # libera: si salva
    secondo.refresh_from_db()
    assert secondo.targa == "CC333CC"
    assert Veicolo.objects.filter(targa="AA111AA").count() == 1
    assert Veicolo.objects.filter(targa="ZZ999ZZ").count() == 2


def test_l_errore_compare_una_volta_sola_anche_se_la_vista_lo_controlla_gia(client, scena):
    """Una vista che controllava già da sé i vincoli con l'azienda (Collegamenti esterni dei Connettori) non mostra
    lo stesso errore due volte."""
    if not apps.is_installed("connettori"):
        pytest.skip("serve Connettori")
    from django.contrib.contenttypes.models import ContentType

    from connettori.models import RiferimentoEsterno
    from core.viste import registry
    from core.viste.interroga import richiesta_di
    vista = registry.per_modello(RiferimentoEsterno)
    request = richiesta_di(scena["root"], scena["azienda"])
    tipo = ContentType.objects.get_for_model(Veicolo := apps.get_model("flotta", "Veicolo"))
    mio = Veicolo.objects.create(azienda=scena["azienda"], targa="DD444DD", modello="Ka")
    RiferimentoEsterno.objects.create(azienda=scena["azienda"], sistema="hubspot", content_type=tipo, object_id=mio.pk,
                                      id_esterno="1")
    form = vista.get_form_class(request)(data={"sistema": "hubspot", "content_type": tipo.pk, "object_id": mio.pk,
                                               "id_esterno": "2"})
    assert not form.is_valid()
    errori = list(form.non_field_errors())
    assert len(errori) == 1 and "esiste già" in errori[0]
