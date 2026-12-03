"""«Annulla la chiusura» su una chiusura che non è l'ultima: in rosso nella pagina, 400 con il motivo dalla API,
la chiusura resta (kernel 1.27)."""
from decimal import Decimal

from django.contrib.auth.models import User
from django.contrib.messages import get_messages

from cassa import operazioni
from cassa.models import ChiusuraCassa
from core.models import TokenApi

from .test_cassa import IERI, OGGI, s  # noqa: F401  (fixture)

MOTIVO = "Si annulla solo l'ultima chiusura della cassa."


def test_annullare_una_chiusura_che_non_e_l_ultima_non_riesce(client, s):  # noqa: F811
    prima = operazioni.chiudi(s["cassa"], IERI, Decimal("100.00"))
    operazioni.chiudi(s["cassa"], OGGI, Decimal("100.00"))
    root = User.objects.create_superuser("root", "r@x.it", "x")
    client.force_login(root)
    r = client.post(f"/cassa/chiusure/{prima.pk}/bottone/annulla/")
    assert r.status_code == 302 and r["Location"] == f"/cassa/chiusure/{prima.pk}/"
    assert [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", MOTIVO)]
    _, token = TokenApi.genera(root, "t")
    r = client.post(f"/api/v1/cassa/chiusure/{prima.pk}/azioni/annulla/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": MOTIVO}
    assert ChiusuraCassa.objects.count() == 2
