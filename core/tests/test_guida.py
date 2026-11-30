"""La guida per chi usa l'applicazione: condizioni delle sezioni, markdown, guide visibili, ricerca."""
import pytest
from django.contrib.auth.models import User

from core.guida.condizioni import soddisfa
from core.guida.formato import condizioni, filtra
from core.registry import hooks


def _vero(utente, azienda):
    return True


def _rotta(utente, azienda):
    raise RuntimeError("condizione rotta")


# ---------- condizioni delle sezioni ----------

def test_una_sezione_con_permesso_sparisce_a_chi_non_lo_ha():
    testo = ("# Guida\n\nPer tutti.\n\n## Crea un'area {permesso: ai.add_progettochat}\n\nSolo chi crea.\n\n"
             "## Altro\n\nAncora per tutti.")
    assert filtra(testo, lambda t, v: False) == "# Guida\n\nPer tutti.\n\n## Altro\n\nAncora per tutti."
    assert "## Crea un'area\n\nSolo chi crea." in filtra(testo, lambda t, v: True)


def test_la_sezione_tolta_porta_via_le_sue_sottosezioni():
    testo = "## A {app: grafici}\n\nx\n\n### A1\n\ny\n\n## B\n\nz"
    assert filtra(testo, lambda t, v: False) == "## B\n\nz"


def test_condizioni_elenca_quelle_dei_titoli():
    testo = "# T\n## A {funzione: ai.memoria}\n```\n## {se: finto}\n```\n## B {se: ai.ricerca_web}"
    assert condizioni(testo) == [("funzione", "ai.memoria"), ("se", "ai.ricerca_web")]


@pytest.fixture
def registro_pulito():
    yield
    hooks._condizioni_guida.pop("prova.vero", None)
    hooks._condizioni_guida.pop("prova.rotta", None)


def test_soddisfa(db, monkeypatch, registro_pulito):
    from core.models import Azienda
    azienda = Azienda.objects.get(pk=1)
    semplice = User.objects.create_user("semplice", "s@example.com", "pass12345!")
    capo = User.objects.create_superuser("capo", "c@example.com", "pass12345!")
    hooks.condizione_guida("prova.vero", "core.tests.test_guida._vero")
    hooks.condizione_guida("prova.rotta", "core.tests.test_guida._rotta")

    assert soddisfa("permesso", "ai.add_progettochat", semplice, azienda) is False
    assert soddisfa("permesso", "ai.add_progettochat", capo, azienda) is True
    assert soddisfa("colore", "blu", capo, azienda) is False
    assert soddisfa("app", "nessuna_app", capo, azienda) is False
    assert soddisfa("app", "ai", capo, azienda) is True
    monkeypatch.setattr("core.funzioni.comprese", lambda slug: frozenset())
    assert soddisfa("funzione", "ai.memoria", capo, azienda) is False
    monkeypatch.setattr("core.funzioni.comprese", lambda slug: None)
    assert soddisfa("funzione", "ai.memoria", capo, azienda) is True
    assert soddisfa("se", "prova.vero", capo, azienda) is True
    assert soddisfa("se", "prova.sconosciuta", capo, azienda) is False
    assert soddisfa("se", "prova.rotta", capo, azienda) is False
