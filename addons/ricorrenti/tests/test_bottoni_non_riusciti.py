"""«Attiva» che non riesce: in rosso nella pagina, 400 con il motivo dalla API, il contratto resta in bozza
(kernel 1.27)."""
import datetime

from django.contrib.auth.models import User
from django.contrib.messages import get_messages

from core.models import TokenApi
from ricorrenti.models import Canone

from .test_ricorrenti import scena  # noqa: F401  (fixture)

MOTIVO = "Aggiungi almeno una riga con un importo."


def test_attiva_senza_righe_non_riesce(client, scena):  # noqa: F811
    c = Canone.objects.create(azienda=scena["azienda"], cliente=scena["cliente"], nome="Vuoto",
                              inizio=datetime.date(2026, 1, 1))
    admin = User.objects.create_superuser("root", "root@example.com", "x")
    client.force_login(admin)
    r = client.post(f"/ricorrenti/canoni/{c.pk}/bottone/attiva/")
    assert r.status_code == 302 and r["Location"] == f"/ricorrenti/canoni/{c.pk}/"
    assert [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", MOTIVO)]
    _, token = TokenApi.genera(admin, "t")
    r = client.post(f"/api/v1/ricorrenti/canoni/{c.pk}/azioni/attiva/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": MOTIVO}
    c.refresh_from_db()
    assert c.stato == Canone.BOZZA
