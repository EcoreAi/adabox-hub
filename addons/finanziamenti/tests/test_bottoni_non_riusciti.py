"""«Annulla il pagamento» e «Ricalcola il piano» che non riescono: in rosso nella pagina, 400 con il motivo dalla API,
niente cambia (kernel 1.27)."""
import datetime

import pytest
from django.contrib.auth.models import User
from django.contrib.messages import get_messages

from core.models import TokenApi
from finanziamenti import piano

from .test_finanziamenti import _con_permessi, _f


def _errori(r):
    return [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]


@pytest.mark.django_db
def test_annullare_il_pagamento_di_una_rata_non_l_ultima_non_riesce(client):
    f = _f()
    prima, seconda = f.rate.order_by("numero")[:2]
    piano.paga(prima, datetime.date(2026, 2, 15))
    piano.paga(seconda, datetime.date(2026, 3, 15))
    motivo = "Annulla prima il pagamento della rata 2: le rate si riaprono dall'ultima."
    root = User.objects.create_superuser("root", "r@x.it", "x")
    root.profilo.aziende.set([f.azienda])
    client.force_login(root)
    r = client.post(f"/finanziamenti/rate/{prima.pk}/bottone/annulla_pagamento/")
    assert r.status_code == 302 and r["Location"] == f"/finanziamenti/rate/{prima.pk}/"
    assert _errori(r) == [("error", motivo)]
    _, token = TokenApi.genera(root, "t")
    r = client.post(f"/api/v1/finanziamenti/rate/{prima.pk}/azioni/annulla_pagamento/",
                    HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": motivo}
    prima.refresh_from_db()
    assert prima.pagata


@pytest.mark.django_db
def test_annullare_il_pagamento_abbinato_alla_banca_senza_permesso_non_riesce(client, monkeypatch):
    f = _f()
    prima = f.rate.order_by("numero").first()
    piano.paga(prima, datetime.date(2026, 2, 15))
    monkeypatch.setattr(piano, "abbinata_alla_banca", lambda rata: True)
    u = _con_permessi("rate", "finanziamenti.view_ratafinanziamento", "finanziamenti.change_ratafinanziamento",
                      "finanziamenti.view_finanziamento")
    u.profilo.aziende.set([f.azienda])
    client.force_login(u)
    r = client.post(f"/finanziamenti/rate/{prima.pk}/bottone/annulla_pagamento/")
    assert [livello for livello, _ in _errori(r)] == ["error"] and "abbinata a un movimento" in _errori(r)[0][1]
    prima.refresh_from_db()
    assert prima.pagata
