"""I pulsanti dei record nelle schede della chat (kernel 1.27): un pulsante che chiede un testo («Rifiuta» con il motivo)
apre la stessa finestra della scheda del record invece di partire senza; l'esito del pulsante, anche quando non riesce,
compare subito nella scheda. Prima il pulsante partiva con un POST diretto e l'esito si perdeva nella pagina del record
caricata dietro le quinte."""
import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils.html import escape

from core.generici import ct_di
from core.models import Azienda
from core.viste import registry
from core.viste.azioni import NonRiuscito
from discuss import servizi
from discuss.models import Canale
from discuss.pagine import NON_PARTITO
from todo.models import Attivita


@pytest.fixture
def anna(db, client, settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    u = User.objects.create_user("anna", "anna@example.com", "x")
    u.user_permissions.set(Permission.objects.filter(codename__in=[
        "view_canale", "add_canale", "add_messaggio", "view_attivita", "change_attivita"]))
    u = User.objects.get(pk=u.pk)
    client.force_login(u)
    return u


@pytest.fixture
def record(db):
    return Attivita.objects.create(azienda=Azienda.objects.get(pk=1), titolo="Rinnovo contratto Rossi")


@pytest.fixture
def vista():
    return registry.per_modello(Attivita)


def _con_motivo(ricevuti):
    def segna_fatta(request, obj):
        from core.viste.azioni import testo
        ricevuti.append(testo(request))
        return f"«{obj}» chiusa."
    segna_fatta.short_description = "Segna come fatta"
    segna_fatta.chiede_testo = "Perché la chiudi (facoltativo)"
    return segna_fatta


def _scheda(client, record, **parametri):
    return client.get(reverse("discuss:scheda", args=[ct_di(record).pk, record.pk]), parametri).content.decode()


def test_un_pulsante_che_chiede_un_testo_apre_la_finestra_anche_dalla_chat(client, anna, record, vista, monkeypatch):
    ricevuti = []
    monkeypatch.setattr(vista, "segna_fatta", _con_motivo(ricevuti))
    canale = servizi.crea_canale("team", Canale.PUBBLICO, anna)
    servizi.invia(canale, anna, "da chiudere", record=[record])
    url = reverse("todo:attivita_bottone", args=[record.pk, "segna_fatta"])
    pagina = client.get(f"/discuss/c/{canale.pk}/").content.decode()
    assert 'id="modale"' in pagina
    scheda = pagina.split('class="ds-scheda"')[1]
    assert f'hx-get="{url}" hx-target="#modale"' in scheda and f'data-bottone="{url}"' not in scheda
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()        # la finestra del kernel, senza effetti
    assert "Perché la chiudi (facoltativo)" in finestra and 'name="testo"' in finestra and ricevuti == []
    client.post(url, {"testo": "Firmato"}, HTTP_HX_REQUEST="true")              # come la manda la chat
    assert ricevuti == ["Firmato"]
    assert "«Rinnovo contratto Rossi» chiusa." in _scheda(client, record, esito="si")


def test_un_pulsante_senza_testo_parte_dalla_scheda_con_la_conferma(client, anna, record):
    url = reverse("todo:attivita_bottone", args=[record.pk, "segna_fatta"])
    scheda = _scheda(client, record)
    assert f'data-scheda-azione data-bottone="{url}" data-conferma="' in scheda and "hx-get=\"" + url not in scheda


def test_i_pulsanti_della_scheda_sono_quelli_della_pagina_del_record(client, record, vista, monkeypatch):
    """Chi non può modificare il record vede nella scheda i pulsanti che la pagina del record gli mostra (per esempio
    «Approva» di chi decide una richiesta), non quelli che chiedono la modifica."""
    vera = User.objects.create_user("vera", "vera@example.com", "x")
    vera.user_permissions.set(Permission.objects.filter(codename__in=[
        "view_canale", "add_canale", "add_messaggio", "view_attivita"]))
    client.force_login(User.objects.get(pk=vera.pk))
    url = reverse("todo:attivita_bottone", args=[record.pk, "segna_fatta"])
    assert url not in _scheda(client, record)                       # chiede la modifica: né qui né nella pagina

    def segna_fatta(request, obj):
        return f"«{obj}» chiusa."
    segna_fatta.short_description = "Segna come fatta"
    segna_fatta.permission = "view"
    monkeypatch.setattr(vista, "segna_fatta", segna_fatta)
    assert url in client.get(reverse("todo:attivita_dettaglio", args=[record.pk])).content.decode()
    scheda = _scheda(client, record)
    assert f'data-bottone="{url}"' in scheda and reverse("todo:attivita_modifica", args=[record.pk]) not in scheda


def test_l_esito_del_pulsante_compare_nella_scheda_anche_rosso(client, anna, record, vista, monkeypatch):
    def segna_fatta(request, obj):
        raise NonRiuscito("L'attività ha ancora sotto-attività aperte.")
    segna_fatta.short_description = "Segna come fatta"
    monkeypatch.setattr(vista, "segna_fatta", segna_fatta)
    r = client.post(reverse("todo:attivita_bottone", args=[record.pk, "segna_fatta"]), HTTP_HX_REQUEST="true")
    assert r.status_code == 302                                    # la chat non segue il rinvio: il messaggio resta
    assert "sotto-attività" not in _scheda(client, record)          # l'aggiornamento di ogni minuto non lo prende
    scheda = _scheda(client, record, esito="si")
    assert ('<div class="ds-scheda-avviso is-errore" role="alert">L&#x27;attività ha ancora sotto-attività aperte.</div>'
            in scheda)
    assert "sotto-attività" not in _scheda(client, record, esito="si")   # letto una volta sola
    assert escape(NON_PARTITO) in _scheda(client, record, esito="no")    # pulsante non più disponibile o rete giù
