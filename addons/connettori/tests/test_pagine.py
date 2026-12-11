"""Le pagine dei connettori: la conferma di «Cambia la chiave», gli eventi del webhook, i campi dei collegamenti esterni
aggiunti a mano, «Come funziona» del collegamento."""
import pytest
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError

from connettori import riferimenti, sincronia
from connettori.models import CollegamentoEsterno, RiferimentoEsterno, Webhook
from contatti.models import Contatto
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
    # chiede solo la conferma: niente campo da scrivere e niente avviso che non serve scrivere
    assert "<textarea" not in finestra and "non serve scrivere" not in finestra and "Annulla" in finestra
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


# --- collegamenti esterni aggiunti a mano ------------------------------------------------------------------------------

def test_il_collegamento_esterno_a_mano_vuole_un_sistema_noto_e_il_prefisso_giusto(client, root, azienda):
    ditta = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", tipo=Contatto.AZIENDA)
    persona = Contatto.objects.create(azienda=azienda, nome="Anna Rossi", tipo=Contatto.PERSONA)
    pagina = client.get("/connettori/riferimenti/nuovo/").content.decode()
    assert '<option value="hubspot">HubSpot</option>' in pagina and "companies:4711" in pagina

    def crea(sistema, contatto, id_esterno):
        dati = {"sistema": sistema, "content_type": ContentType.objects.get_for_model(Contatto).pk, "object_id": contatto.pk,
                "id_esterno": id_esterno}
        r = client.post("/connettori/riferimenti/nuovo/", dati)
        return r.status_code, r.content.decode()
    stato, testo = crea("HubSpot", persona, "1")                         # scritto a modo suo: non lo troverebbe nessuno
    assert stato == 200 and "HubSpot non è tra quelle disponibili" in testo
    stato, testo = crea("hubspot", ditta, "4711")
    assert stato == 200 and f"Il contatto {ditta.pk} è un&#x27;azienda: scrivi companies: davanti" in testo and "companies:4711" in testo
    stato, testo = crea("hubspot", persona, "companies:12")
    assert stato == 200 and "companies: va solo davanti agli identificativi delle aziende" in testo
    assert not RiferimentoEsterno.objects.exists()
    assert crea("hubspot", ditta, "companies:4711")[0] == 302 and crea("hubspot", persona, "12")[0] == 302
    assert riferimenti.trova(Contatto, azienda, "hubspot", sincronia.chiave_azienda("4711")) == ditta


def test_collegamenti_esterni_mostrano_il_nome_del_sistema(client, root, azienda):
    """La colonna «Sistema» e la scheda mostrano «HubSpot», non il valore scritto nel database; un valore che non è tra i
    sistemi noti, salvato prima, resta e si vede com'è."""
    ditta = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", tipo=Contatto.AZIENDA)
    persona = Contatto.objects.create(azienda=azienda, nome="Anna Rossi", tipo=Contatto.PERSONA)
    ct = ContentType.objects.get_for_model(Contatto)
    noto = RiferimentoEsterno.objects.create(azienda=azienda, sistema="hubspot", content_type=ct, object_id=persona.pk,
                                             id_esterno="4711")
    altro = RiferimentoEsterno.objects.create(azienda=azienda, sistema="pipedrive", content_type=ct, object_id=ditta.pk,
                                              id_esterno="companies:9")
    lista = client.get("/connettori/riferimenti/").content.decode()
    assert "HubSpot" in lista and "pipedrive" in lista and "hubspot" not in lista.replace('value="hubspot"', "")
    scheda = client.get(f"/connettori/riferimenti/{noto.pk}/").content.decode()
    assert "HubSpot: 4711" in scheda and ">hubspot<" not in scheda
    assert "pipedrive: companies:9" in client.get(f"/connettori/riferimenti/{altro.pk}/").content.decode()
    assert str(noto) == "HubSpot: 4711" and noto.get_sistema_display() == "HubSpot" and altro.get_sistema_display() == "pipedrive"


# --- «Come funziona» -----------------------------------------------------------------------------------------------------

def test_come_funziona_dice_che_cosa_passa_davvero(client, root, azienda, monkeypatch):
    hs = CollegamentoEsterno.objects.create(azienda=azienda, comanda=CollegamentoEsterno.ESTERNO, opportunita=True)
    od = CollegamentoEsterno.objects.create(azienda=azienda, sistema=CollegamentoEsterno.ODOO, comanda=CollegamentoEsterno.ESTERNO,
                                            calendario=True, ordini=True)
    pagina = client.get(f"/connettori/collegamenti/{od.pk}/").content.decode()
    assert "gli appuntamenti del calendario e gli ordini di vendita (in sola lettura)." in pagina
    assert "appuntamenti del calendario" not in client.get(f"/connettori/collegamenti/{hs.pk}/").content.decode()
    monkeypatch.setattr(sincronia, "crm_attivo", lambda: False)        # senza l'app CRM le opportunità si saltano
    pagina = client.get(f"/connettori/collegamenti/{hs.pk}/").content.decode()
    assert "Passano le persone e le aziende con le persone che ci lavorano. Le opportunità non passano: serve l'app CRM." in pagina
    assert "con fase, valore" not in pagina and "Le fasi si abbinano per nome" not in pagina
