"""I pulsanti dei collegamenti e delle consegne che non riescono («Verifica il collegamento», «Sincronizza ora»,
«Simula un cliente nuovo», «Simula una modifica», «Riprova»): in rosso nella pagina, 400 dalla API (kernel 1.27).
Prima il motivo arrivava come esito riuscito, in verde e con 200."""
import pytest
from django.contrib.auth.models import User
from django.contrib.messages import get_messages

from connettori import sincronia
from connettori.models import CollegamentoEsterno, ConsegnaWebhook, Webhook
from connettori.sistemi.base import ErroreConnettore
from core.models import Azienda, TokenApi
from core.viste import registry
from core.viste.azioni import NonRiuscito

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


def _messaggi(r):
    return [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]


def _rifiuta(collegamento, account=None):
    class Client:
        def verifica(self):
            raise ErroreConnettore("HubSpot non accetta il token.")
    return Client()


def test_verifica_che_non_riesce(client, root, azienda, monkeypatch):
    c = CollegamentoEsterno.objects.create(azienda=azienda)
    monkeypatch.setattr(sincronia, "client", _rifiuta)
    r = client.post(f"/connettori/collegamenti/{c.pk}/bottone/verifica/")
    assert r.status_code == 302 and _messaggi(r) == [("error", "HubSpot non accetta il token.")]
    _, token = TokenApi.genera(root, "t")
    r = client.post(f"/api/v1/connettori/collegamenti/{c.pk}/azioni/verifica/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": "HubSpot non accetta il token."}


@pytest.mark.parametrize("nome, campi, motivo", [
    ("sincronizza", {"attivo": False}, "Il collegamento è spento."),
    ("simula_modifica", {}, "Nessun record da modificare."),           # sul sistema finto non c'è ancora niente
])
def test_pulsanti_del_collegamento_che_non_riescono(client, root, azienda, nome, campi, motivo):
    c = CollegamentoEsterno.objects.create(azienda=azienda, **campi)
    r = client.post(f"/connettori/collegamenti/{c.pk}/bottone/{nome}/")
    assert r.status_code == 302 and _messaggi(r) == [("error", motivo)]


def test_fuori_stato_non_riesce(rf, root, azienda):
    """La scheda non mostra questi pulsanti fuori stato, ma la pagina può essere vecchia."""
    richiesta = rf.post("/")
    richiesta.user = root
    vero = CollegamentoEsterno.objects.create(azienda=azienda, modalita=CollegamentoEsterno.VERA)
    with pytest.raises(NonRiuscito, match="Solo in prova."):
        registry.per_modello(CollegamentoEsterno).simula_nuovo(richiesta, vero)
    w = Webhook.objects.create(azienda=azienda, nome="CRM", url="https://crm.example.com/hook", eventi="contatti.*")
    consegna = ConsegnaWebhook.objects.create(webhook=w, azienda=azienda, evento="contatti.contatto.creato",
                                              stato=ConsegnaWebhook.CONSEGNATA)
    with pytest.raises(NonRiuscito, match="Si riprovano solo le consegne fallite."):
        registry.per_modello(ConsegnaWebhook).riprova(richiesta, consegna)
    consegna.refresh_from_db()
    assert consegna.stato == ConsegnaWebhook.CONSEGNATA


def test_riprova_con_il_webhook_spento_dice_di_riaccenderlo(client, root, azienda):
    w = Webhook.objects.create(azienda=azienda, nome="CRM", url="https://crm.example.com/hook", eventi="contatti.*", attivo=False)
    consegna = ConsegnaWebhook.objects.create(webhook=w, azienda=azienda, evento="contatti.contatto.creato", stato=ConsegnaWebhook.FALLITA,
                                              tentativi=5, errore="HTTP 500")
    r = client.post(f"/connettori/consegne/{consegna.pk}/bottone/riprova/")
    assert _messaggi(r) == [("error", "Il webhook è spento: riaccendilo prima (in «Modifica» spunta «Attivo»), poi premi «Riprova».")]
    consegna.refresh_from_db()
    assert consegna.stato == ConsegnaWebhook.FALLITA and consegna.tentativi == 5 and consegna.errore == "HTTP 500"

