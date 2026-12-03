"""I pulsanti della riparazione che non riescono: in rosso nella pagina e 400 con il motivo dalla API (kernel 1.27).
Prima la pagina era già rossa, ma la API rispondeva con il rinvio alla scheda (302) e Ada non riceveva un errore."""
from django.contrib.messages import get_messages

from core import parametri
from core.models import TokenApi
from core.viste import registry
from fatturazione.models import Fattura
from magazzino.models import giacenza
from magazzino.tests.test_magazzino import scena  # noqa: F401  (fixture)
from riparazioni import servizi
from riparazioni.models import Riparazione, RigaRicambio

from .test_riparazioni import _in_lavorazione, s  # noqa: F401  (fixture)


def _esiti(r):
    return [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]


def _api(client, utente, r, nome):
    _, token = TokenApi.genera(utente, "t")
    return client.post(f"/api/v1/riparazioni/riparazioni/{r.pk}/azioni/{nome}/", HTTP_AUTHORIZATION=f"Bearer {token}")


def test_pronta_senza_merce_non_riesce(client, superuser, s):  # noqa: F811
    parametri.scrivi("magazzino.giacenza_negativa", False, s["azienda"])
    r = _in_lavorazione(s)
    RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=6)            # ce ne sono 5
    pagina = client.post(f"/riparazioni/riparazioni/{r.pk}/bottone/pronta/")
    assert pagina.status_code == 302 and pagina["Location"] == f"/riparazioni/riparazioni/{r.pk}/"
    (livello, testo), = _esiti(pagina)
    assert livello == "error" and testo.startswith("Merce insufficiente: Scheda video")
    risposta = _api(client, superuser, r, "pronta")
    assert risposta.status_code == 400 and risposta.json() == {"detail": testo}
    r.refresh_from_db()
    assert r.stato == Riparazione.LAVORAZIONE and giacenza(s["scheda"]) == 5


def test_crea_la_fattura_da_una_pagina_aperta_prima_non_riesce(client, superuser, s, monkeypatch):  # noqa: F811
    """La riparazione è stata fatturata da un'altra pagina, rimasta aperta con «Crea la fattura»."""
    r = _in_lavorazione(s)
    servizi.pronta(r)
    servizi.fattura(r)
    vista = registry.per_modello(Riparazione)
    monkeypatch.setattr(vista, "get_buttons", lambda request, obj: [("fattura", "Crea la fattura")])
    pagina = client.post(f"/riparazioni/riparazioni/{r.pk}/bottone/fattura/")
    assert pagina.status_code == 302 and pagina["Location"] == f"/riparazioni/riparazioni/{r.pk}/"
    assert _esiti(pagina) == [("error", "La riparazione è già fatturata.")]
    risposta = _api(client, superuser, r, "fattura")
    assert risposta.status_code == 400 and risposta.json() == {"detail": "La riparazione è già fatturata."}
    assert Fattura.objects.count() == 1

