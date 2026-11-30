"""Il primo login in assoluto può portare a una pagina scelta da un modulo (la Chat AI: il primo accesso guidato)."""
import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from core.registry import hooks

PAGINA = "/pagina-di-prova/"


def _pagina(request):
    return PAGINA


@pytest.fixture
def hook_prova():
    voce = ("core.tests.test_primo_accesso._pagina", "ai")
    hooks._primo_accesso.append(voce)
    yield
    hooks._primo_accesso.remove(voce)


def _entra(client, username, **extra):
    return client.post(reverse("login"), {"username": username, "password": "pass12345!", **extra})


@pytest.fixture
def nuovo(db):
    return User.objects.create_user("nuovo", "nuovo@example.com", "pass12345!")


def test_il_primo_login_porta_alla_pagina_del_modulo(client, nuovo, hook_prova):
    _entra(client, "nuovo")
    risposta = client.get("/")
    assert risposta.status_code == 302 and risposta.url == PAGINA
    assert client.get("/").url != PAGINA                            # una volta sola


def test_dal_secondo_login_vale_la_prima_pagina(client, nuovo, hook_prova):
    User.objects.filter(pk=nuovo.pk).update(last_login=timezone.now())
    _entra(client, "nuovo")
    assert client.get("/").url != PAGINA


def test_con_next_si_va_al_next_e_poi_niente_sorprese(client, nuovo, hook_prova):
    risposta = _entra(client, "nuovo", next="/profilo/")
    assert risposta.status_code == 302 and risposta.url == "/profilo/"
    assert client.get("/").url != PAGINA


def test_l_hook_di_un_modulo_spento_non_conta(client, nuovo, hook_prova, monkeypatch):
    monkeypatch.setattr("core.registry.modules.disattivati", lambda: frozenset({"ai"}))
    _entra(client, "nuovo")
    assert client.get("/").url != PAGINA


def test_last_login_si_aggiorna_ancora(client, nuovo):
    _entra(client, "nuovo")
    nuovo.refresh_from_db()
    assert nuovo.last_login is not None


def test_un_login_fatto_da_programma_non_conta(client, nuovo, hook_prova):
    """Conta solo il modulo di accesso: un login da programma (force_login nei test, un collegamento automatico) non
    devia la prima pagina."""
    client.force_login(nuovo)
    assert client.get("/").url != PAGINA
