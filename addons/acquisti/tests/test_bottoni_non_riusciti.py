"""Un pulsante dell'ordine d'acquisto che non riesce: in rosso nella pagina, 400 dalla API (kernel 1.27). Prima il
motivo arrivava come esito riuscito, in verde e con 200."""
from django.contrib.messages import get_messages

from acquisti.models import OrdineAcquisto
from core.models import TokenApi

from .test_acquisti import scena  # noqa: F401  (fixture)


def test_conferma_di_un_ordine_senza_righe(client, superuser, scena):  # noqa: F811
    azienda, fornitore, _ = scena
    o = OrdineAcquisto.objects.create(azienda=azienda, fornitore=fornitore)
    r = client.post(f"/acquisti/ordini/{o.pk}/bottone/conferma/")
    assert [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", "L'ordine non ha righe.")]
    _, token = TokenApi.genera(superuser, "t")
    r = client.post(f"/api/v1/acquisti/ordini/{o.pk}/azioni/conferma/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": "L'ordine non ha righe."}
    o.refresh_from_db()
    assert o.stato == OrdineAcquisto.BOZZA and not o.confermato_il
