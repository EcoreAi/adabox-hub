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


# ---------- il benvenuto ----------

@pytest.fixture
def capo(db, client):
    u = User.objects.create_superuser("capo", "capo@example.com", "pass12345!")
    client.force_login(u)
    return u


def test_il_benvenuto_c_e_per_chi_entra_la_prima_volta(client, lettore):
    client.force_login(lettore)
    html = client.get(reverse("ai:chat")).content.decode()
    assert 'class="ai-benvenuto"' in html and "sono Ada." in html and "data-giro-avvia" in html


def test_dopo_salta_il_benvenuto_non_torna(client, lettore):
    client.force_login(lettore)
    assert client.post(reverse("ai:salta_benvenuto")).status_code in (200, 204, 302)
    assert 'class="ai-benvenuto"' not in client.get(reverse("ai:chat")).content.decode()


def test_chi_c_era_gia_non_vede_il_benvenuto(client, lettore):
    _risposta(lettore)
    client.force_login(lettore)
    assert 'class="ai-benvenuto"' not in client.get(reverse("ai:chat")).content.decode()


def test_gli_esempi_vengono_dalle_app_con_dati(client, capo):
    from contatti.models import Contatto
    from core.models import Azienda
    Contatto.objects.create(azienda=Azienda.objects.get(pk=1), nome="Rossi Srl", cliente=True)
    html = client.get(reverse("ai:chat")).content.decode()
    assert "Quanti clienti abbiamo?" in html and "Che cosa sai fare con i dati di AdaBox?" not in html


def test_senza_dati_gli_esempi_sono_domande_sulla_guida(client, capo):
    html = client.get(reverse("ai:chat")).content.decode()
    assert "Che cosa sai fare con i dati di AdaBox?" in html and "Quanto abbiamo fatturato" not in html


def test_il_lettore_non_ha_l_esempio_della_pianificata(client, lettore, db):
    client.force_login(lettore)
    assert "riepilogo della settimana" not in client.get(reverse("ai:chat")).content.decode()
    capo = User.objects.create_superuser("capo2", "capo2@example.com", "pass12345!")
    client.force_login(capo)
    assert "riepilogo della settimana" in client.get(reverse("ai:chat")).content.decode()
