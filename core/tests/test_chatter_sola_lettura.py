"""Chatter: con il solo permesso di vedere un record si scrivono note interne; un messaggio che esce da AdaBox (agli
indirizzi esterni fissi della vista o a quelli di «Anche a») richiede di poter modificare il record."""
from email.message import EmailMessage

import pytest
from django.contrib.auth.models import Permission, User
from django.core import mail

from core import chatter
from core.chatter import entrata
from core.generici import ct_di
from core.models import Azienda, EmailRicevuta, Messaggio
from core.viste import registry


@pytest.fixture(autouse=True)
def ambiente(settings, tmp_path, monkeypatch):
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    settings.EMAIL_RISPOSTE = "risposte@example.com"
    monkeypatch.setattr(entrata, "_GESTORI", [])


@pytest.fixture
def acme(db, monkeypatch):
    """Un record con un destinatario esterno fisso, come l'email del cliente di un ticket."""
    monkeypatch.setattr(registry.per_modello(Azienda), "destinatari_esterni", lambda obj: ["cliente@acme.it"])
    return Azienda.objects.create(nome="Acme", partita_iva="01")


def _utente(nome, *codenames):
    u = User.objects.create_user(nome, f"{nome}@example.com", "pass12345!")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="core", codename__in=codenames))
    return User.objects.get(pk=u.pk)


def test_sola_lettura_scrive_solo_note(client, acme):
    client.force_login(_utente("bruno", "view_azienda"))
    url = f"/chatter/{ct_di(acme).pk}/{acme.pk}/"
    pannello = client.get(url).content.decode()
    assert 'value="messaggio"' not in pannello and 'value="nota" checked' in pannello
    assert "Qui scrivi solo note interne: i messaggi di questa scheda arrivano anche a cliente@acme.it" in pannello

    r = client.post(f"{url}scrivi/", {"corpo": "Le scrivo io", "tipo": "messaggio"}, HTTP_HX_REQUEST="true")
    html = r.content.decode()
    assert r.status_code == 200 and not Messaggio.objects.exists() and mail.outbox == []
    assert "ui-alert-error" in html and "serve poter modificare la scheda" in html
    assert ">Le scrivo io</textarea>" in html                                 # il testo non si perde

    r = client.post(f"{url}scrivi/", {"corpo": "Le scrivo io", "tipo": "messaggio"})   # senza HTMX: errore in pagina
    assert r.status_code == 302 and not Messaggio.objects.exists()
    assert "serve poter modificare la scheda" in client.get(r["Location"]).content.decode()

    client.post(f"{url}scrivi/", {"corpo": "Per i colleghi", "tipo": "nota"})
    assert Messaggio.objects.get().tipo == Messaggio.NOTA and mail.outbox == []


def test_chi_modifica_scrive_al_cliente(client, acme):
    client.force_login(_utente("anna", "view_azienda", "change_azienda"))
    url = f"/chatter/{ct_di(acme).pk}/{acme.pk}/"
    assert 'value="messaggio" checked' in client.get(url).content.decode()
    client.post(f"{url}scrivi/", {"corpo": "Buongiorno", "tipo": "messaggio"})
    assert Messaggio.objects.get().tipo == Messaggio.MESSAGGIO
    assert [e.to for e in mail.outbox] == [["cliente@acme.it"]]


def test_senza_indirizzi_esterni_il_messaggio_resta_ai_follower(client, db):
    altra = Azienda.objects.create(nome="Beta", partita_iva="02")
    collega = _utente("carla", "view_azienda")
    chatter.segui(altra, collega)
    client.force_login(_utente("bruno", "view_azienda"))
    assert 'value="messaggio" checked' in client.get(f"/chatter/{ct_di(altra).pk}/{altra.pk}/").content.decode()
    client.post(f"/chatter/{ct_di(altra).pk}/{altra.pk}/scrivi/", {"corpo": "Ciao", "tipo": "messaggio"})
    assert Messaggio.objects.get().tipo == Messaggio.MESSAGGIO and [e.to for e in mail.outbox] == [[collega.email]]


def _risposta(da, message_id, in_risposta_a):
    e = EmailMessage()
    e["From"], e["To"], e["Subject"] = da, "risposte@example.com", "Re: Acme"
    e["Message-ID"], e["In-Reply-To"] = message_id, in_risposta_a
    e.set_content("Ci penso io")
    return e.as_bytes()


def test_risposta_per_email_di_chi_vede_soltanto_resta_interna(acme):
    bruno = _utente("bruno", "view_azienda")
    anna = _utente("anna", "view_azienda", "change_azienda")
    for u in (bruno, anna):
        chatter.segui(acme, u)
    m = chatter.scrivi(acme, None, "Il cliente chiede un preventivo")
    m.refresh_from_db()
    mail.outbox.clear()

    riga = entrata.ricevi(_risposta(bruno.email, "<b1@example.com>", m.message_id))
    assert riga.stato == EmailRicevuta.ABBINATA and riga.messaggio.tipo == Messaggio.NOTA
    assert riga.messaggio.autore == bruno and "nota interna" in riga.motivo
    assert mail.outbox == []                                                  # al cliente non parte niente

    riga = entrata.ricevi(_risposta(anna.email, "<a1@example.com>", m.message_id))
    assert riga.messaggio.tipo == Messaggio.MESSAGGIO and riga.motivo == ""
    assert "cliente@acme.it" in [e.to[0] for e in mail.outbox]
