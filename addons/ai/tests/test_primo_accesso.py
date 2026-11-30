"""Il primo accesso alla Chat AI: stato, arrivo in chat, benvenuto, primi passi, preferenze, suggerimenti, giro."""
import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse

from ai import primo_accesso
from ai.models import Conversazione, Turno

PERMESSI_CHAT = ("view_conversazione", "add_conversazione")


def _utente(username, *codici):
    u = User.objects.create_user(username, f"{username}@example.com", "pass12345!")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="ai", codename__in=codici))
    return User.objects.get(pk=u.pk)


def _risposta(utente):
    c = Conversazione.objects.create(utente=utente, titolo="Prova", titolo_generato=True)
    return Turno.objects.create(conversazione=c, utente=utente, compito="chat", stato=Turno.COMPLETATO, testo="Fatto.")


@pytest.fixture
def lettore(db):
    return _utente("lettore", *PERMESSI_CHAT)


# ---------- stato e arrivo in chat ----------

def test_un_utente_nuovo_ha_tutto_aperto(lettore):
    s = primo_accesso.stato(lettore)
    assert s.benvenuto_chiuso is None and not s.primi_passi_nascosti and s.suggerimenti_visti == []


def test_chi_ha_gia_usato_la_chat_trova_tutto_chiuso(lettore):
    _risposta(lettore)
    s = primo_accesso.stato(lettore)
    assert s.benvenuto_chiuso is not None and s.primi_passi_nascosti
    assert s.suggerimenti_visti == list(primo_accesso.SUGGERIMENTI)


def test_il_benvenuto_si_chiude_alla_prima_risposta(lettore):
    s = primo_accesso.stato(lettore)
    assert primo_accesso.mostra_benvenuto(lettore, s)
    _risposta(lettore)
    assert not primo_accesso.mostra_benvenuto(lettore, s)
    s.refresh_from_db()
    assert s.benvenuto_chiuso is not None


def test_al_primo_login_si_arriva_in_chat(client, lettore):
    client.post(reverse("login"), {"username": "lettore", "password": "pass12345!"})
    risposta = client.get("/")
    assert risposta.status_code == 302 and risposta.url == reverse("ai:chat")


def test_chi_non_ha_la_chat_non_ci_arriva(client, db):
    _utente("senza")
    client.post(reverse("login"), {"username": "senza", "password": "pass12345!"})
    assert client.get("/").url != reverse("ai:chat")
