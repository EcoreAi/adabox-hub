"""«Registra» fermato da un altro modulo (il segnale `registrazione`): in rosso nella pagina, 400 con il motivo dalla
API, la fattura resta da verificare (kernel 1.27)."""
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError

from core.models import TokenApi
from sdi import ricezione
from sdi.models import FatturaPassiva
from sdi.segnali import registrazione

from .test_passive import xml_fornitore  # noqa: F401  (fixture)

MOTIVO = "Il confronto con l'ordine è fuori tolleranza."


def _ferma(sender, fattura, **kwargs):
    raise ValidationError(MOTIVO)


def test_registra_fermato_da_un_altro_modulo(client, superuser, xml_fornitore):  # noqa: F811
    _, nome, xml, _ = xml_fornitore
    _, fattura = ricezione.ricevi(nome, xml)
    registrazione.connect(_ferma, dispatch_uid="test.ferma")
    try:
        r = client.post(f"/sdi/passive/{fattura.pk}/bottone/registra/")
        assert r.status_code == 302 and r["Location"] == f"/sdi/passive/{fattura.pk}/"
        assert [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", MOTIVO)]
        _, token = TokenApi.genera(superuser, "t")
        r = client.post(f"/api/v1/sdi/passive/{fattura.pk}/azioni/registra/", HTTP_AUTHORIZATION=f"Bearer {token}")
        assert r.status_code == 400 and r.json() == {"detail": MOTIVO}
    finally:
        registrazione.disconnect(dispatch_uid="test.ferma")
    fattura.refresh_from_db()
    assert fattura.stato == FatturaPassiva.DA_VERIFICARE
