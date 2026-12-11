"""I dati di partenza dei moduli (`data` del manifest) si caricano all'installazione, solo nelle tabelle vuote: gli
aggiornamenti e le reinstallazioni non rimettono come nel file ciò che chi usa il modulo ha cambiato o eliminato."""
from decimal import Decimal

import pytest
from django.contrib.auth.models import User

from core.management.commands import modulo_applica as applica
from core.models import Azienda

pytestmark = pytest.mark.django_db


@pytest.fixture
def comando(monkeypatch):
    """Il vero `modulo applica`, senza le migrazioni (lo schema del database di prova c'è già)."""
    monkeypatch.setattr(applica.Command, "_migra", lambda self, slug, *destinazione: None)
    return applica.Command()


def test_l_installazione_carica_i_dati_di_partenza(comando):
    from fiscale.models import AliquotaIva, TerminePagamento
    comando._installa("fiscale", demo=False)
    assert AliquotaIva.objects.count() == 29 and TerminePagamento.objects.count() == 5
    assert AliquotaIva.objects.get(codice="22").percentuale == Decimal("22")


def test_un_aggiornamento_non_svuota_il_team_di_partenza_dell_helpdesk(comando):
    from helpdesk.models import Team
    comando._installa("helpdesk", demo=False)
    operatore = User.objects.create_user("operatore", "operatore@example.com", "x")
    Team.objects.get(nome="Assistenza").membri.add(operatore)

    comando._aggiorna("helpdesk")

    assert list(Team.objects.get(nome="Assistenza").membri.all()) == [operatore]


def test_un_aggiornamento_non_rimette_le_categorie_di_spesa_come_nel_file(comando):
    from spese.models import CategoriaSpesa
    comando._installa("spese", demo=False)
    CategoriaSpesa.objects.filter(nome="Rimborso chilometrico").update(tariffa_km=Decimal("0.5000"))
    CategoriaSpesa.objects.filter(nome="Vitto").update(limite=Decimal("60.00"))
    CategoriaSpesa.objects.filter(nome="Altro").update(attiva=False)

    comando._aggiorna("spese")

    assert CategoriaSpesa.objects.get(nome="Rimborso chilometrico").tariffa_km == Decimal("0.5000")
    assert CategoriaSpesa.objects.get(nome="Vitto").limite == Decimal("60.00")
    assert CategoriaSpesa.objects.get(nome="Altro").attiva is False


def test_un_aggiornamento_non_rende_di_tutte_le_aziende_un_tag_riservato(comando):
    from todo.models import Tag
    comando._installa("todo", demo=False)
    azienda = Azienda.objects.get(pk=1)
    Tag.objects.filter(nome="Cliente").update(solo_azienda=azienda)

    comando._aggiorna("todo")

    assert Tag.objects.get(nome="Cliente").solo_azienda == azienda


def test_reinstallare_con_i_dati_rimasti_riempie_solo_le_tabelle_vuote(comando):
    from crm.models import FaseCrm, MotivoPerdita
    comando._installa("crm", demo=False)
    FaseCrm.objects.filter(nome="Nuova").update(nome="Contatto", probabilita=5)
    FaseCrm.objects.filter(nome="Negoziazione").delete()
    MotivoPerdita.objects.all().delete()

    comando._disinstalla("crm", elimina_dati=False)
    comando._installa("crm", demo=False)

    assert list(FaseCrm.objects.order_by("ordine").values_list("nome", flat=True)) == [
        "Contatto", "Qualificata", "Proposta", "Vinta"]
    assert FaseCrm.objects.get(nome="Contatto").probabilita == 5
    assert MotivoPerdita.objects.count() == 4                     # tabella vuota: i motivi di partenza tornano


@pytest.mark.postgres                                  # su SQLite il contatore dei pk non va riavviato
def test_dopo_i_dati_di_partenza_le_righe_nuove_hanno_un_pk_libero(comando):
    from crm.models import FaseCrm
    comando._installa("crm", demo=False)
    persa = FaseCrm.objects.create(nome="Persa", ordine=60, probabilita=0)
    assert persa.pk not in set(FaseCrm.objects.exclude(pk=persa.pk).values_list("pk", flat=True))
