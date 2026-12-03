"""Il portale clienti come modulo: sezioni dalle app, ogni cliente vede solo i suoi documenti, risposta ai preventivi
e PDF; gli accessi esistenti passano dall'assistenza al portale con permessi ed email personalizzate."""
import datetime
from decimal import Decimal

import pytest
from django.contrib.auth.models import Group, Permission, User
from django.urls import reverse

from contatti.models import Contatto
from core.models import Azienda
from fatturazione.models import Fattura, Scadenza
from portale.inviti import invita
from vendite.models import OrdineVendita


@pytest.fixture
def scena(db, settings, mailoutbox):
    azienda = Azienda.objects.get(pk=1)
    rossi = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", cliente=True)
    anna = Contatto.objects.create(azienda=azienda, nome="Anna Rossi", tipo="persona", societa=rossi, email="anna@rossi.it")
    bianchi = Contatto.objects.create(azienda=azienda, nome="Bianchi Spa", cliente=True, email="info@bianchi.it")
    interno = User.objects.create_superuser("sara", "sara@example.com", "x")
    return {"azienda": azienda, "rossi": rossi, "anna": anna, "bianchi": bianchi, "interno": interno}


def _entra(client, scena):
    accesso = invita(scena["anna"], scena["interno"])
    client.force_login(accesso.utente)
    return accesso


def _ordine(scena, cliente, stato, numero):
    return OrdineVendita.objects.create(azienda=scena["azienda"], cliente=cliente, stato=stato, numero=numero)


def _fattura(scena, cliente, stato, numero, residuo):
    f = Fattura.objects.create(azienda=scena["azienda"], cliente=cliente, numero=numero)
    Fattura.objects.filter(pk=f.pk).update(stato=stato, totale=Decimal("122.00"))
    if residuo:
        Scadenza.objects.create(fattura=f, data=datetime.date(2026, 12, 31), importo=Decimal(residuo))
    return f


def test_home_con_le_sezioni_delle_app(client, scena):
    _ordine(scena, scena["rossi"], OrdineVendita.INVIATO, "PRV/1")
    _fattura(scena, scena["rossi"], Fattura.EMESSA, "FT/1", "122.00")
    _entra(client, scena)
    html = client.get("/portale/").content.decode()
    for testo in ("Preventivi e ordini", "Fatture", "Richieste", "preventivi da guardare", "da pagare, in tutto 122,00 €"):
        assert testo in html, testo
    assert client.get("/dashboard/").url == "/portale/"                               # le app interne restano chiuse


def test_ognuno_vede_solo_i_suoi_documenti(client, scena):
    mio = _ordine(scena, scena["rossi"], OrdineVendita.INVIATO, "PRV/1")
    _ordine(scena, scena["rossi"], OrdineVendita.BOZZA, "PRV/BOZZA")
    altrui = _ordine(scena, scena["bianchi"], OrdineVendita.INVIATO, "PRV/ALTRUI")
    fattura = _fattura(scena, scena["rossi"], Fattura.EMESSA, "FT/1", "50.00")
    _fattura(scena, scena["rossi"], Fattura.BOZZA, "FT/BOZZA", 0)
    altra = _fattura(scena, scena["bianchi"], Fattura.EMESSA, "FT/ALTRUI", "10.00")
    _entra(client, scena)
    ordini = client.get(reverse("vendite:portale_ordini")).content.decode()
    assert "PRV/1" in ordini and "PRV/BOZZA" not in ordini and "PRV/ALTRUI" not in ordini and "/vendite/preventivo/" in ordini
    fatture = client.get(reverse("fatturazione:portale_fatture")).content.decode()
    assert "FT/1" in fatture and "50,00 €" in fatture and "FT/BOZZA" not in fatture and "FT/ALTRUI" not in fatture
    assert client.get(reverse("vendite:portale_pdf", args=[altrui.pk])).status_code == 404
    assert client.get(reverse("fatturazione:portale_pdf", args=[altra.pk])).status_code == 404
    pdf = client.get(reverse("fatturazione:portale_pdf", args=[fattura.pk]))
    assert pdf.status_code in (200, 503)                                              # 503 senza Pango (fuori da Docker)
    assert client.get(reverse("vendite:portale_pdf", args=[mio.pk])).status_code in (200, 503)


def test_risposta_al_preventivo_dal_portale(client, scena):
    import re
    ordine = _ordine(scena, scena["rossi"], OrdineVendita.INVIATO, "PRV/1")
    _entra(client, scena)
    link = re.search(r'href="(/vendite/preventivo/[^"]+)"', client.get(reverse("vendite:portale_ordini")).content.decode()).group(1)
    pagina = client.get(link)
    assert pagina.status_code == 200 and "Preventivo PRV/1" in pagina.content.decode()   # il cliente ci arriva dal portale e lo vede
    client.post(link, {"azione": "accetta", "nome": "Anna Rossi", "conferma": "1"})
    ordine.refresh_from_db()
    assert ordine.risposta == OrdineVendita.ACCETTATO


def test_invito_e_sospensione_con_i_permessi_del_portale(client, scena):
    from portale.models import AccessoPortale
    commerciale = User.objects.create_user("luca", password="x")
    commerciale.user_permissions.set(Permission.objects.filter(content_type__app_label="contatti"))
    client.force_login(commerciale)
    assert client.post(f"/portale/contatto/{scena['anna'].pk}/invita/").status_code == 403
    commerciale.user_permissions.add(Permission.objects.get(content_type__app_label="portale", codename="add_accessoportale"))
    client.force_login(User.objects.get(pk=commerciale.pk))
    client.post(f"/portale/contatto/{scena['anna'].pk}/invita/")
    accesso = AccessoPortale.objects.get(contatto=scena["anna"])
    assert accesso.utente.profilo.esterno


# ---------- accessi eliminati, utenti esterni riattivati, livelli del ruolo

def test_eliminare_l_accesso_o_il_contatto_disattiva_l_utente_e_si_puo_reinvitare(client, scena):
    from portale.models import AccessoPortale, IdentitaEsterna
    accesso = invita(scena["anna"], scena["interno"])
    utente = accesso.utente
    utente.set_password("vecchia-password")
    utente.save()
    IdentitaEsterna.objects.create(utente=utente, tipo="google", soggetto="g-1", email="anna@rossi.it")
    client.force_login(scena["interno"])
    assert client.post(f"/portale/accessi/{accesso.pk}/elimina/").status_code == 302
    utente.refresh_from_db()
    assert not utente.is_active                                     # senza accesso non entra più
    r = client.post(f"/portale/contatto/{scena['anna'].pk}/invita/", follow=True)
    assert "Invito al portale mandato a anna@rossi.it." in r.content.decode()
    nuovo = AccessoPortale.objects.get(contatto=scena["anna"])
    utente.refresh_from_db()
    assert nuovo.utente_id == utente.pk and utente.is_active and utente.username == "anna@rossi.it"
    assert not utente.check_password("vecchia-password") and not IdentitaEsterna.objects.filter(utente=utente).exists()
    scena["anna"].delete()                                          # eliminando il contatto, lo stesso
    utente.refresh_from_db()
    assert not utente.is_active and not AccessoPortale.objects.filter(utente=utente).exists()
    anna2 = Contatto.objects.create(azienda=scena["azienda"], nome="Anna Rossi", tipo="persona", societa=scena["rossi"],
                                    email="Anna@Rossi.it")
    assert invita(anna2, scena["interno"]).utente_id == utente.pk
    utente.refresh_from_db()
    assert utente.is_active and utente.email == "Anna@Rossi.it"


def test_si_riattiva_solo_un_utente_esterno_senza_altro_accesso(client, scena):
    from core.models import ProfiloUtente
    collega = User.objects.create_user("info@bianchi.it", "info@bianchi.it", "x")      # un collega interno
    with pytest.raises(ValueError, match="Esiste già un utente info@bianchi.it"):
        invita(scena["bianchi"], scena["interno"])
    ProfiloUtente.objects.filter(utente=collega).update(esterno=True)
    for cambia in ({"is_staff": True}, {"is_superuser": True}):
        User.objects.filter(pk=collega.pk).update(**cambia)
        with pytest.raises(ValueError, match="Esiste già un utente"):
            invita(scena["bianchi"], scena["interno"])
        User.objects.filter(pk=collega.pk).update(is_staff=False, is_superuser=False)
    collega.groups.add(Group.objects.get_or_create(name="Vendite / Utente")[0])
    with pytest.raises(ValueError, match="Esiste già un utente"):
        invita(scena["bianchi"], scena["interno"])
    accesso = invita(scena["anna"], scena["interno"])                  # già l'accesso di un altro contatto
    bianca = Contatto.objects.create(azienda=scena["azienda"], nome="Bianca", tipo="persona", email="anna@rossi.it")
    with pytest.raises(ValueError, match="Esiste già un utente"):
        invita(bianca, scena["interno"])
    accesso.refresh_from_db()
    assert accesso.contatto == scena["anna"] and accesso.utente.is_active
    collega.refresh_from_db()
    assert collega.is_active and collega.check_password("x")


def test_lavoro_invita_ma_non_tocca_google_e_microsoft(client, scena):
    """Google e Microsoft valgono per tutta l'istanza: client ID e segreto restano al Responsabile."""
    from pathlib import Path

    import contatti
    import portale
    from core import ruoli
    from core.models import Ruolo
    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    from portale.models import AccessoPortale, ProviderAccesso
    m = manifest.leggi(Path(portale.__file__).parent)
    assert ruoli.gruppi_per_livello(m, ruoli.LAVORO) == {"Portale / Utente"}
    crea_gruppi(manifest.leggi(Path(contatti.__file__).parent))
    commerciale = User.objects.create_user("luca", password="x")
    commerciale.profilo.aziende.set([scena["azienda"]])
    commerciale.profilo.azienda_predefinita = scena["azienda"]
    commerciale.profilo.ruolo = Ruolo.objects.create(nome="Commerciale del portale", livello_base="lavoro")
    commerciale.profilo.save()
    gestore, _ = Group.objects.get_or_create(name="Portale / Gestore")       # com'era prima: «Lavoro» = Gestore
    commerciale.groups.add(gestore)
    crea_gruppi(m)                                                           # come fa `modulo aggiorna`
    ruoli.gruppi_del_kernel(m)
    ruoli.applica_a_tutti()
    commerciale = User.objects.get(pk=commerciale.pk)
    gruppi = set(commerciale.groups.values_list("name", flat=True))
    assert "Portale / Utente" in gruppi and "Portale / Gestore" not in gruppi
    assert not commerciale.has_perm("portale.view_provideraccesso")
    assert not Group.objects.get(name="Portale clienti / Lettura").permissions.filter(codename="view_provideraccesso").exists()
    google = ProviderAccesso.objects.create(tipo="google", client_id="id-vero", segreto_cifrato="")
    client.force_login(commerciale)
    assert client.get("/portale/accessi/").status_code == 200
    assert "/portale/provider/" not in client.get("/portale/accessi/").content.decode()
    assert client.get("/portale/provider/").status_code == 403
    assert client.get(f"/portale/provider/{google.pk}/").status_code == 403
    assert client.post(f"/portale/provider/{google.pk}/modifica/", {"tipo": "google", "client_id": "rubato",
                                                                    "nuovo_segreto": "x", "attivo": "on"}).status_code == 403
    google.refresh_from_db()
    assert google.client_id == "id-vero"
    client.post(f"/portale/contatto/{scena['anna'].pk}/invita/")             # invita e sospende come prima
    accesso = AccessoPortale.objects.get(contatto=scena["anna"])
    client.post(f"/portale/contatto/{scena['anna'].pk}/revoca/")
    accesso.utente.refresh_from_db()
    assert not accesso.utente.is_active
    capo = User.objects.create_user("capo", password="x")
    capo.profilo.aziende.set([scena["azienda"]])
    capo.profilo.ruolo = Ruolo.objects.create(nome="Capo del portale", livello_base="responsabile")
    capo.profilo.save()
    ruoli.applica(capo)
    assert User.objects.get(pk=capo.pk).has_perm("portale.change_provideraccesso")


# ---------- minori: pagine degli accessi e degli account, cambio di email, posta che non risponde

def test_accessi_senza_modifica_e_account_collegati_dal_menu(client, scena):
    """«Modifica» apriva un form vuoto (tutti i campi in sola lettura); gli account collegati, l'unica pagina da cui
    scollegarne uno, non erano nel menu; la descrizione per Ada prometteva dati che non legge."""
    from core.viste import registry
    from portale.models import AccessoPortale, IdentitaEsterna
    accesso = invita(scena["anna"], scena["interno"])
    IdentitaEsterna.objects.create(utente=accesso.utente, tipo="google", soggetto="g-anna", email="anna@rossi.it")
    altra = Azienda.objects.create(nome="Altra azienda")                     # un cliente di un'altra azienda
    luigi = Contatto.objects.create(azienda=altra, nome="Luigi Verdi", tipo="persona", email="luigi@verdi.it")
    estraneo = invita(luigi, scena["interno"])
    IdentitaEsterna.objects.create(utente=estraneo.utente, tipo="google", soggetto="g-luigi", email="luigi@verdi.it")
    client.force_login(scena["interno"])
    html = client.get(f"/portale/accessi/{accesso.pk}/").content.decode()
    assert f"/portale/accessi/{accesso.pk}/modifica/" not in html and f"/portale/accessi/{accesso.pk}/elimina/" in html
    assert client.get(f"/portale/accessi/{accesso.pk}/modifica/").status_code == 403
    assert "/portale/account_collegati/" in client.get("/portale/accessi/").content.decode()
    collegati = client.get("/portale/account_collegati/").content.decode()
    assert "anna@rossi.it" in collegati and "luigi@verdi.it" not in collegati
    identita = IdentitaEsterna.objects.get(soggetto="g-anna")
    assert f"/portale/account_collegati/{identita.pk}/modifica/" not in client.get(
        f"/portale/account_collegati/{identita.pk}/").content.decode()
    assert client.get(f"/portale/account_collegati/{IdentitaEsterna.objects.get(soggetto='g-luigi').pk}/").status_code == 404
    descrizione = registry.per_modello(AccessoPortale).ai_descrizione
    assert "se è attivo, l'ultimo accesso" not in descrizione and "non sono tra i dati leggibili" in descrizione


def test_rimanda_l_invito_dopo_un_cambio_di_email(client, scena, mailoutbox):
    """Il link partiva per il nuovo indirizzo, ma nome utente, email dell'utente, password e account collegati restavano
    quelli di prima."""
    from portale.models import IdentitaEsterna
    accesso = invita(scena["anna"], scena["interno"])
    accesso.utente.set_password("password-di-prima")
    accesso.utente.save()
    IdentitaEsterna.objects.create(utente=accesso.utente, tipo="google", soggetto="g-1", email="anna@rossi.it")
    Contatto.objects.filter(pk=scena["anna"].pk).update(email="Anna.Bianchi@rossi.it")
    scena["anna"].refresh_from_db()
    client.force_login(scena["interno"])
    r = client.post(f"/portale/contatto/{scena['anna'].pk}/invita/", follow=True)
    assert "Invito al portale mandato a Anna.Bianchi@rossi.it." in r.content.decode()
    utente = User.objects.get(pk=accesso.utente_id)
    assert (utente.username, utente.email) == ("anna.bianchi@rossi.it", "Anna.Bianchi@rossi.it")
    assert not IdentitaEsterna.objects.filter(utente=utente).exists() and not utente.check_password("password-di-prima")
    assert mailoutbox[-1].to == ["Anna.Bianchi@rossi.it"] and "anna.bianchi@rossi.it" in mailoutbox[-1].body
    User.objects.create_user("anna@altrove.it", "anna@altrove.it", "x")       # l'indirizzo nuovo è già un utente
    Contatto.objects.filter(pk=scena["anna"].pk).update(email="anna@altrove.it")
    scena["anna"].refresh_from_db()
    r = client.post(f"/portale/contatto/{scena['anna'].pk}/invita/", follow=True)
    assert "Esiste già un utente anna@altrove.it" in r.content.decode()
    utente.refresh_from_db()
    assert utente.username == "anna.bianchi@rossi.it"


def test_se_la_posta_non_risponde_l_invito_non_lascia_niente(client, scena, monkeypatch):
    """L'utente e l'accesso nascevano prima dell'email: se il server di posta non rispondeva restavano, e la pagina
    dava errore 500."""
    from django.core.mail.backends.locmem import EmailBackend

    from portale.models import AccessoPortale

    def non_risponde(self, messaggi):
        raise ConnectionRefusedError("server di posta spento")
    monkeypatch.setattr(EmailBackend, "send_messages", non_risponde)
    client.force_login(scena["interno"])
    r = client.post(f"/portale/contatto/{scena['anna'].pk}/invita/", follow=True)
    assert r.status_code == 200 and "invito non è partito: il server di posta non risponde." in r.content.decode()
    assert not AccessoPortale.objects.exists() and not User.objects.filter(username="anna@rossi.it").exists()
    monkeypatch.undo()
    accesso = invita(scena["anna"], scena["interno"])
    from portale.inviti import sospendi
    sospendi(accesso)
    monkeypatch.setattr(EmailBackend, "send_messages", non_risponde)
    with pytest.raises(ValueError, match="L'invito non è partito"):           # «Riattiva e invita»: resta sospeso
        invita(scena["anna"], scena["interno"])
    accesso.utente.refresh_from_db()
    assert not accesso.utente.is_active
