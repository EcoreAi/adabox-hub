"""«Rifiuta» di un'assenza chiede il motivo (facoltativo), che va in «Nota» e nei messaggi della richiesta: dalla
pagina, dalla API e da Ada (kernel 1.27)."""
import datetime
import json

import pytest
from django.apps import apps

from core.models import Messaggio, TokenApi
from personale.models import Assenza

from .test_personale import scena  # noqa: F401  (fixture)


def _richiesta(scena):  # noqa: F811
    return Assenza.objects.create(azienda=scena["azienda"], dipendente=scena["mario"], tipo=scena["ferie"],
                                  dal=datetime.date(2099, 8, 10), al=datetime.date(2099, 8, 11))


def test_rifiuta_dalla_pagina_con_il_motivo(client, scena):  # noqa: F811
    a = _richiesta(scena)
    client.force_login(scena["capo_u"])
    url = f"/personale/assenze/{a.pk}/bottone/rifiuta/"
    html = client.get(f"/personale/assenze/{a.pk}/").content.decode()
    assert f'hx-get="{url}"' in html and f'action="/personale/assenze/{a.pk}/bottone/approva/"' in html
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert "Motivo del rifiuto (facoltativo)" in finestra and 'name="testo"' in finestra
    client.post(url, {"testo": "Periodo di chiusura bilancio"})
    a.refresh_from_db()
    assert a.stato == "rifiutata" and a.nota_decisione == "Periodo di chiusura bilancio"
    assert Messaggio.objects.filter(object_id=a.pk, corpo__contains="Periodo di chiusura bilancio").exists()


def test_rifiuta_senza_motivo_e_approva_senza_nota(client, scena):  # noqa: F811
    a, b = _richiesta(scena), Assenza.objects.create(azienda=scena["azienda"], dipendente=scena["mario"],
                                                    tipo=scena["ferie"], dal=datetime.date(2099, 9, 7),
                                                    al=datetime.date(2099, 9, 8))
    client.force_login(scena["capo_u"])
    client.post(f"/personale/assenze/{a.pk}/bottone/rifiuta/")
    client.post(f"/personale/assenze/{b.pk}/bottone/approva/", {"testo": "non chiesto"})
    a.refresh_from_db()
    b.refresh_from_db()
    assert (a.stato, a.nota_decisione, b.stato, b.nota_decisione) == ("rifiutata", "", "approvata", "")


def test_rifiuta_dalla_api_con_il_motivo(client, scena):  # noqa: F811
    a = _richiesta(scena)
    _, token = TokenApi.genera(scena["capo_u"], "t")
    r = client.post(f"/api/v1/personale/assenze/{a.pk}/azioni/rifiuta/", json.dumps({"testo": "Troppi assenti"}),
                    content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 200
    a.refresh_from_db()
    assert a.stato == "rifiutata" and a.nota_decisione == "Troppi assenti"


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_rifiuta_da_ada_con_il_motivo(scena):  # noqa: F811
    from ai import strumenti
    from ai.strumenti import scritture
    a = _richiesta(scena)
    contesto = strumenti.Contesto(utente=scena["capo_u"], azienda=scena["azienda"])
    with pytest.raises(strumenti.ErroreStrumento, match="non chiede un testo"):
        scritture.anteprima_bottone(contesto, "personale.assenze", a.pk, "approva", testo="Brava")
    scritture.esegui_bottone(contesto, "personale.assenze", a.pk, "rifiuta", testo="Troppi assenti")
    a.refresh_from_db()
    assert a.stato == "rifiutata" and a.nota_decisione == "Troppi assenti"
