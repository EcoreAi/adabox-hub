"""«Invia per email» e «Conferma l'ordine» che non riescono: in rosso nella pagina, 400 dalla API, errore per Ada
(kernel 1.27). Prima il motivo arrivava come esito riuscito, in verde e con 200."""
import pytest
from django.apps import apps
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError

from core.models import TokenApi
from vendite.models import OrdineVendita, RigaVendita
from vendite.segnali import ordine_confermato

from .test_vendite import ANNO, scena  # noqa: F401  (fixture)


def test_invia_e_conferma_senza_righe(client, superuser, scena):  # noqa: F811
    azienda, cliente, monitor, _ = scena
    o = OrdineVendita.objects.create(azienda=azienda, cliente=cliente)
    for bottone in ("invia", "conferma"):
        r = client.post(f"/vendite/ordini/{o.pk}/bottone/{bottone}/")
        assert {(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)} == {("error", "Il documento non ha righe.")}
    _, token = TokenApi.genera(superuser, "t")
    r = client.post(f"/api/v1/vendite/ordini/{o.pk}/azioni/conferma/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": "Il documento non ha righe."}
    o.refresh_from_db()
    assert o.stato == OrdineVendita.BOZZA and not o.numero_ordine
    RigaVendita.objects.create(ordine=o, prodotto=monitor, quantita=1)
    r = client.post(f"/api/v1/vendite/ordini/{o.pk}/azioni/conferma/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 200 and "confermato" in r.json()["esito"]                   # quando va, come prima


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_ada_invia_senza_email(superuser, scena):  # noqa: F811
    from ai import strumenti
    from ai.strumenti import scritture
    azienda, cliente, monitor, _ = scena
    cliente.email = ""
    cliente.save(update_fields=["email"])
    o = OrdineVendita.objects.create(azienda=azienda, cliente=cliente)
    RigaVendita.objects.create(ordine=o, prodotto=monitor, quantita=1)
    with pytest.raises(strumenti.ErroreStrumento, match="Non riuscito: Il cliente Rossi Srl non ha un indirizzo email"):
        scritture.esegui_bottone(strumenti.Contesto(utente=superuser, azienda=azienda), "vendite.ordini", o.pk, "invia")
    o.refresh_from_db()
    assert o.stato == OrdineVendita.BOZZA


def _ferma(sender, ordine, **kwargs):
    raise ValidationError("Il magazzino non accetta l'ordine.")


def test_conferma_fermata_da_un_altro_modulo(client, superuser, scena):  # noqa: F811
    """Un ricevitore di `ordine_confermato` che alza un ValidationError: l'ordine non resta confermato né numerato,
    l'opzione non scelta torna, il numero non si consuma (la conferma è in una transazione, come l'annullamento)."""
    azienda, cliente, monitor, _ = scena
    o = OrdineVendita.objects.create(azienda=azienda, cliente=cliente)
    RigaVendita.objects.create(ordine=o, prodotto=monitor, quantita=1)
    RigaVendita.objects.create(ordine=o, descrizione="Garanzia estesa", quantita=1, prezzo=50, opzionale=True)
    _, token = TokenApi.genera(superuser, "t")
    ordine_confermato.connect(_ferma, dispatch_uid="test.ferma")
    try:
        r = client.post(f"/vendite/ordini/{o.pk}/bottone/conferma/")
        assert r.status_code == 302 and [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [
            ("error", "Il magazzino non accetta l'ordine.")]
        o.refresh_from_db()
        assert o.stato == OrdineVendita.BOZZA and not o.numero_ordine and not o.confermato_il
        assert o.righe.filter(opzionale=True).exists()
        r = client.post(f"/api/v1/vendite/ordini/{o.pk}/azioni/conferma/", HTTP_AUTHORIZATION=f"Bearer {token}")
        assert r.status_code == 400 and r.json() == {"detail": "Il magazzino non accetta l'ordine."}
    finally:
        ordine_confermato.disconnect(dispatch_uid="test.ferma")
    r = client.post(f"/api/v1/vendite/ordini/{o.pk}/azioni/conferma/", HTTP_AUTHORIZATION=f"Bearer {token}")
    o.refresh_from_db()
    assert r.status_code == 200 and o.numero_ordine == f"OV/{ANNO}/0001"         # il primo numero, non il terzo
