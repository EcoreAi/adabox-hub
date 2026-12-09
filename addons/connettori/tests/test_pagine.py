"""Le pagine dei connettori: la conferma di «Cambia la chiave» e gli eventi del webhook."""
import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from connettori.models import Webhook
from core import rete
from core.models import Azienda

pytestmark = pytest.mark.django_db


@pytest.fixture
def azienda():
    return Azienda.objects.first()


@pytest.fixture
def root(client, azienda):
    u = User.objects.create_superuser("root", "r@example.com", "x")
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.save()
    client.force_login(u)
    return u


@pytest.fixture
def dns(monkeypatch):
    monkeypatch.setattr(rete.socket, "getaddrinfo", lambda h, p, **k: [(2, 1, 6, "", ("93.184.216.34", p))])


# --- webhook ---------------------------------------------------------------------------------------------------------

def test_cambia_la_chiave_chiede_conferma(client, root, azienda):
    w = Webhook.objects.create(azienda=azienda, nome="CRM", url="https://crm.example.com/hook", eventi="contatti.contatto.*")
    prima = w.segreto_cifrato
    url = f"/connettori/webhook/{w.pk}/bottone/nuovo_segreto/"
    assert f'href="{url}" hx-get="{url}"' in client.get(f"/connettori/webhook/{w.pk}/").content.decode()     # apre la finestra
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert "La chiave di adesso smette subito di valere" in finestra and "Cambia la chiave" in finestra
    w.refresh_from_db()
    assert w.segreto_cifrato == prima                                   # aprire la finestra non cambia niente
    client.post(url)
    w.refresh_from_db()
    assert w.segreto_cifrato != prima


def test_eventi_elenca_i_tipi_e_rifiuta_quelli_che_non_esistono(client, root, azienda, dns):
    pagina = client.get("/connettori/webhook/nuovo/").content.decode()
    assert "Tipi di record:" in pagina and "contatti.contatto" in pagina and "crm.opportunita" in pagina
    dati = {"nome": "CRM", "url": "https://crm.example.com/hook", "eventi": "contatti.contatto.creato\ncontatti.contato.creato",
            "attivo": "on"}
    r = client.post("/connettori/webhook/nuovo/", dati)
    assert r.status_code == 200 and "Eventi che non esistono: contatti.contato.creato." in r.content.decode()
    assert not Webhook.objects.exists()
    for voci in ("contatti.contatto.creato", "contatti.contatto.*", "contatti.*", "*.eliminato", "*"):
        Webhook(azienda=azienda, nome="CRM", url="https://crm.example.com/hook", eventi=voci).full_clean()
    for voci in ("contatti.contatto.cancellato", "magazino.*"):
        with pytest.raises(ValidationError, match="Eventi che non esistono"):
            Webhook(azienda=azienda, nome="CRM", url="https://crm.example.com/hook", eventi=voci).full_clean()
