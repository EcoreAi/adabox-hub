"""Seguiti dei difetti minori delle Automazioni: «Un preventivo inviato resta senza risposta» conta solo i preventivi
senza risposta e i giorni dall'ultimo invio."""
import datetime
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import timezone

import fiscale
from automazioni import catalogo, motore
from automazioni.tests.test_automazioni import _regola
from contatti.models import Contatto
from core.models import Azienda
from vendite.models import OrdineVendita

OGGI = timezone.localdate()


@pytest.fixture
def scena(db):
    call_command("loaddata", str(Path(fiscale.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    azienda = Azienda.objects.get(pk=1)
    cliente = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", cliente=True, email="amm@rossi.it")
    return azienda, cliente


def _inviato(azienda, cliente, **altri):
    altri.setdefault("data", OGGI - datetime.timedelta(days=10))
    return OrdineVendita.objects.create(azienda=azienda, cliente=cliente, stato=OrdineVendita.INVIATO, **altri)


# ---------- «resta senza risposta» solo sui preventivi a cui il cliente non ha risposto

@pytest.mark.parametrize("risposta", [OrdineVendita.RIFIUTATO, OrdineVendita.ACCETTATO])
def test_senza_risposta_lascia_fuori_i_preventivi_a_cui_il_cliente_ha_risposto(scena, risposta):
    """Rifiutato online, il preventivo resta «Preventivo inviato»; accettato, anche, se il fido blocca la conferma."""
    azienda, cliente = scena
    aspetta = _inviato(azienda, cliente)
    _inviato(azienda, cliente, risposta=risposta, risposta_il=timezone.now())
    regola = _regola(azienda, "ordine.senza_risposta", [{"tipo": "nota", "testo": "Richiamare"}], giorni=7)
    assert [r.pk for r, _, _ in motore.in_attesa(regola)] == [aspetta.pk]
