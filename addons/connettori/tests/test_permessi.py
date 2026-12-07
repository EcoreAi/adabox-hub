"""Chi può che cosa in Connettori: «Lavoro» e «Sola lettura» vedono collegamenti, webhook, consegne e collegamenti
esterni; il Responsabile li cambia, vede la chiave dei webhook e tutti i dati arrivati con la chiave di ogni utente."""
import pytest
from django.contrib.auth.models import Group, Permission, User

from connettori.models import CollegamentoEsterno, ConsegnaWebhook, Webhook
from core import ruoli
from core.models import Azienda, Ruolo
from core.registry import modules
from core.registry.groups import crea_gruppi

pytestmark = pytest.mark.django_db
VISTE = {"view_collegamentoesterno", "view_webhook", "view_consegnawebhook", "view_riferimentoesterno"}


def _manifest():
    return modules.manifests_attivi()["connettori"]


def _persona(username, azienda, ruolo, *gruppi):
    u = User.objects.create_user(username, f"{username}@x.it", "x")
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.ruolo = ruolo
    u.profilo.save()
    u.groups.add(*Group.objects.filter(name__in=gruppi))
    return u


def test_il_livello_lavoro_riceve_il_gruppo_di_sola_lettura():
    m = _manifest()
    crea_gruppi(m)
    assert ruoli.gruppi_per_livello(m, ruoli.LAVORO) == {"Connettori / Utente"}
    assert ruoli.gruppi_per_livello(m, ruoli.RESPONSABILE) == {"Connettori / Utente", "Connettori / Responsabile"}
    assert ruoli.livello_dai_gruppi({"Connettori / Responsabile"}, m) == ruoli.RESPONSABILE
    assert ruoli.livello_dai_gruppi({"Connettori / Utente"}, m) == ruoli.LAVORO
    assert {p.codename for p in Permission.objects.filter(group__name="Connettori / Utente")} == VISTE
    assert ruoli.viste_di_lettura(m) == {f"connettori.{v}" for v in VISTE}
    assert Permission.objects.filter(group__name="Connettori / Responsabile", codename="vede_tutti_i_dati_esterni").exists()


def test_dopo_l_aggiornamento_chi_ha_lavoro_vede_ma_non_cambia_e_non_vede_le_chiavi(client):
    """Prima il livello «Lavoro» riceveva «Connettori / Responsabile», l'unico gruppo del modulo: l'aggiornamento
    (crea_gruppi, gruppi_del_kernel e applica_a_tutti, come `modulo aggiorna`) lo porta al gruppo di sola lettura."""
    azienda = Azienda.objects.first() or Azienda.objects.create(nome="Azienda A")
    m = _manifest()
    crea_gruppi(m)
    sara = _persona("sara", azienda, Ruolo.objects.create(nome="Impiegato", livello_base="lavoro"), "Connettori / Responsabile")
    bruno = _persona("bruno", azienda, Ruolo.objects.create(nome="Capo", livello_base="responsabile"))
    ruoli.gruppi_del_kernel(m)
    ruoli.applica_a_tutti()
    sara, bruno = User.objects.get(pk=sara.pk), User.objects.get(pk=bruno.pk)
    assert set(sara.groups.filter(name__startswith="Connettori").values_list("name", flat=True)) == {"Connettori / Utente"}
    assert all(sara.has_perm(f"connettori.{v}") for v in VISTE)
    assert not sara.has_perm("connettori.vede_tutti_i_dati_esterni")         # i dati di Odoo per utente: solo i suoi
    assert not any(sara.has_perm(f"connettori.{a}_{m}") for a in ("add", "change", "delete")
                   for m in ("webhook", "collegamentoesterno", "riferimentoesterno"))
    assert bruno.has_perm("connettori.vede_tutti_i_dati_esterni") and bruno.has_perm("connettori.change_webhook")

    w = Webhook.objects.create(azienda=azienda, nome="CRM", url="https://crm.example.com/h", eventi="contatti.contatto.*")
    ConsegnaWebhook.objects.create(webhook=w, azienda=azienda, evento="connettori.prova", istantanea={})
    c = CollegamentoEsterno.objects.create(azienda=azienda, sistema=CollegamentoEsterno.HUBSPOT)
    segreto = w.segreto()
    client.force_login(sara)
    for url in ("/connettori/collegamenti/", "/connettori/webhook/", "/connettori/consegne/", "/connettori/riferimenti/",
                f"/connettori/collegamenti/{c.pk}/"):
        assert client.get(url).status_code == 200, url
    pagina = client.get(f"/connettori/webhook/{w.pk}/").content.decode()
    assert "Ultime consegne" in pagina and "connettori.prova" in pagina
    assert segreto not in pagina and "Chiave e firma" not in pagina
    assert client.get("/connettori/webhook/nuovo/").status_code == 403
    assert client.get("/connettori/riferimenti/nuovo/").status_code == 403
    assert client.get(f"/connettori/collegamenti/{c.pk}/modifica/").status_code == 403
    assert client.post(f"/connettori/collegamenti/{c.pk}/elimina/").status_code == 403
    assert client.post(f"/connettori/webhook/{w.pk}/bottone/nuovo_segreto/").status_code == 403
    assert client.post(f"/connettori/collegamenti/{c.pk}/bottone/sincronizza/").status_code == 403
    w.refresh_from_db()
    assert w.segreto() == segreto and CollegamentoEsterno.objects.filter(pk=c.pk).exists()
    client.force_login(bruno)
    pagina = client.get(f"/connettori/webhook/{w.pk}/").content.decode()
    assert segreto in pagina and "Ultime consegne" in pagina
