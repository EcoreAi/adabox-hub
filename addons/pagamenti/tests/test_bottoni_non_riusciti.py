"""«Prova la chiave» e «Chiedi al fornitore com'è andato» quando il fornitore non risponde o rifiuta: in rosso nella
pagina, 400 dalla API (kernel 1.27). Prima il motivo arrivava come esito riuscito, in verde e con 200."""
import httpx2 as httpx
from django.contrib.auth.models import User
from django.contrib.messages import get_messages

from core.models import TokenApi
from pagamenti import fornitori, servizi
from pagamenti.models import Pagamento

from .test_pagamenti import _fattura, _stripe, s, stripe  # noqa: F401  (fixture)


def _messaggi(r):
    return [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]


def test_prova_la_chiave_che_non_va(client, s, stripe):  # noqa: F811
    fornitore = _stripe(s)                                   # lo Stripe finto non conosce /balance: risponde 404
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    r = client.post(f"/pagamenti/fornitori/{fornitore.pk}/bottone/prova/")
    assert r.status_code == 302 and _messaggi(r) == [("error", "Prova non riuscita: Stripe: sconosciuto")]


def test_chiedi_al_fornitore_che_non_risponde(client, s, stripe, monkeypatch):  # noqa: F811
    stripe.pagato = False
    _stripe(s)
    p = servizi.avvia(_fattura(s))
    giu = httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(503, json={"error": {"message": "Servizio non disponibile"}})))
    monkeypatch.setattr(fornitori, "HTTP", giu)
    root = User.objects.create_superuser("root", "r@x.it", "x")
    client.force_login(root)
    motivo = "Il fornitore non ha risposto: Stripe: Servizio non disponibile"
    r = client.post(f"/pagamenti/pagamenti/{p.pk}/bottone/verifica/")
    assert r.status_code == 302 and _messaggi(r) == [("error", motivo)]
    _, token = TokenApi.genera(root, "t")
    r = client.post(f"/api/v1/pagamenti/pagamenti/{p.pk}/azioni/verifica/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": motivo}
    p.refresh_from_db()
    assert p.stato == Pagamento.AVVIATO
