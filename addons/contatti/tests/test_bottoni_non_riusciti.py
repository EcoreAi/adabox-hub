"""«Verifica nel VIES» quando il VIES non risponde: in rosso nella pagina, 400 dalla API (kernel 1.27). Prima il
motivo arrivava come esito riuscito, in verde e con 200. Una partita IVA non attiva resta un esito: la verifica c'è
stata."""
from django.contrib.messages import get_messages

from contatti import vies
from contatti.models import Contatto
from core.models import Azienda, TokenApi

MOTIVO = "Il VIES non risponde in questo momento: riprova più tardi."


def test_vies_che_non_risponde(client, superuser, monkeypatch):
    c = Contatto.objects.create(azienda=Azienda.objects.get(pk=1), nome="Müller", nazione="DE", partita_iva="811907980")

    def giu(*a):
        raise vies.ViesNonDisponibile
    monkeypatch.setattr(vies, "controlla", giu)
    r = client.post(f"/contatti/contatti/{c.pk}/bottone/verifica_vies/")
    assert r.status_code == 302 and [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", MOTIVO)]
    _, token = TokenApi.genera(superuser, "t")
    r = client.post(f"/api/v1/contatti/contatti/{c.pk}/azioni/verifica_vies/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": MOTIVO}
    c.refresh_from_db()
    assert c.vies_valido is None and c.vies_il is None
    monkeypatch.setattr(vies, "controlla", lambda *a: {"valido": False, "nome": "", "indirizzo": ""})
    r = client.post(f"/api/v1/contatti/contatti/{c.pk}/azioni/verifica_vies/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 200 and "non è attiva nel VIES" in r.json()["esito"]
