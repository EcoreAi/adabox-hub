"""«Rifiuta» chiede il motivo (facoltativo) dalla pagina, dalla API e da Ada; un bottone che non riesce arriva come
errore (kernel 1.27)."""
import json

import pytest
from django.apps import apps
from django.contrib.messages import get_messages

from core.models import Messaggio, TokenApi
from spese.models import NotaSpese

from .test_spese import _nota_pronta, scena  # noqa: F401  (fixture)


def _inviata(scena):  # noqa: F811
    nota = _nota_pronta(scena)
    nota.stato = NotaSpese.INVIATA
    nota.save(update_fields=["stato"])
    return nota


def test_rifiuta_dalla_pagina_con_il_motivo(client, scena):  # noqa: F811
    nota = _inviata(scena)
    client.force_login(scena["capo_u"])
    url = f"/spese/note/{nota.pk}/bottone/rifiuta/"
    html = client.get(f"/spese/note/{nota.pk}/").content.decode()
    assert f'hx-get="{url}"' in html
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert "Motivo del rifiuto (facoltativo)" in finestra and 'name="testo"' in finestra
    client.post(url, {"testo": "Manca la ricevuta del pranzo"})
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.RIFIUTATA and nota.nota_decisione == "Manca la ricevuta del pranzo"
    assert Messaggio.objects.filter(object_id=nota.pk, corpo__contains="Manca la ricevuta del pranzo").exists()
    assert "Manca la ricevuta del pranzo" in client.get(f"/spese/note/{nota.pk}/").content.decode()


def test_rifiuta_dalla_api_con_il_motivo(client, scena):  # noqa: F811
    nota = _inviata(scena)
    _, token = TokenApi.genera(scena["capo_u"], "t")
    r = client.post(f"/api/v1/spese/note/{nota.pk}/azioni/rifiuta/", json.dumps({"testo": "Fuori policy"}),
                    content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 200
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.RIFIUTATA and nota.nota_decisione == "Fuori policy"


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_rifiuta_da_ada_con_il_motivo(scena):  # noqa: F811
    from ai import strumenti
    from ai.strumenti import scritture
    nota = _inviata(scena)
    contesto = strumenti.Contesto(utente=scena["capo_u"], azienda=scena["azienda"])
    letto = strumenti.viste.leggi_record(contesto, "spese.note", nota.pk)
    assert {"nome": "rifiuta", "etichetta": "Rifiuta", "chiede_testo": "Motivo del rifiuto (facoltativo)"} \
        in letto["bottoni_disponibili"]
    anteprima = scritture.anteprima_bottone(contesto, "spese.note", nota.pk, "rifiuta", testo="Doppia")
    assert anteprima["dettagli"] == [{"campo": "Motivo del rifiuto (facoltativo)", "dopo": "Doppia"}]
    scritture.esegui_bottone(contesto, "spese.note", nota.pk, "rifiuta", testo="Doppia")
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.RIFIUTATA and nota.nota_decisione == "Doppia"


def test_invia_una_nota_senza_spese_e_un_errore(client, scena):  # noqa: F811
    nota = NotaSpese.objects.create(azienda=scena["azienda"], dipendente=scena["mario"], titolo="Vuota")
    client.force_login(scena["mario_u"])
    r = client.post(f"/spese/note/{nota.pk}/bottone/invia/")
    assert r.status_code == 302 and [m.level_tag for m in get_messages(r.wsgi_request)] == ["error"]
    _, token = TokenApi.genera(scena["mario_u"], "t")
    r = client.post(f"/api/v1/spese/note/{nota.pk}/azioni/invia/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and "non ha spese" in r.json()["detail"]
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.BOZZA
    if apps.is_installed("ai"):
        from ai import strumenti
        from ai.strumenti import scritture
        with pytest.raises(strumenti.ErroreStrumento, match="Non riuscito: La nota non ha spese"):
            scritture.esegui_bottone(strumenti.Contesto(utente=scena["mario_u"], azienda=scena["azienda"]),
                                     "spese.note", nota.pk, "invia")
