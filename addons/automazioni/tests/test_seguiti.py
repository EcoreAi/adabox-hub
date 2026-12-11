"""Seguiti dei difetti minori delle Automazioni: «Un preventivo inviato resta senza risposta» conta solo i preventivi
senza risposta e i giorni dall'ultimo invio («Inviato il» di Vendite)."""
import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from django.core.management import call_command
from django.utils import timezone

import fiscale
from automazioni import catalogo, motore
from automazioni.tests.test_automazioni import _autore, _regola
from contatti.models import Contatto
from core.models import Azienda
from core.viste import registry
from fiscale.models import AliquotaIva
from vendite.models import OrdineVendita, RigaVendita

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


# ---------- «resta senza risposta» conta dall'ultimo invio e riparte a ogni invio

def test_senza_risposta_conta_dall_ultimo_invio_e_riparte_a_ogni_invio(scena):
    azienda, cliente = scena
    adesso = timezone.now()
    o = _inviato(azienda, cliente, data=OGGI - datetime.timedelta(days=30), inviato_il=adesso - datetime.timedelta(days=3))
    regola = _regola(azienda, "ordine.senza_risposta", [{"tipo": "nota", "testo": "Richiamare"}], giorni=7)
    assert motore.in_attesa(regola) == []                       # documento vecchio, ma inviato tre giorni fa
    primo = adesso - datetime.timedelta(days=8)
    OrdineVendita.objects.filter(pk=o.pk).update(inviato_il=primo)
    [(record, chiave, extra)] = motore.in_attesa(regola)
    assert chiave == catalogo.chiave_risposta(primo) == f"r{primo:%Y%m%d%H%M}"
    motore.applica(regola, record, chiave, extra)
    assert motore.in_attesa(regola) == []
    OrdineVendita.objects.filter(pk=o.pk).update(inviato_il=adesso)          # rimandato con la stessa data
    assert motore.in_attesa(regola) == []
    secondo = adesso - datetime.timedelta(days=7, minutes=1)                  # sette giorni dopo il nuovo invio
    OrdineVendita.objects.filter(pk=o.pk).update(inviato_il=secondo)
    [(record, chiave, extra)] = motore.in_attesa(regola)
    assert chiave == catalogo.chiave_risposta(secondo) != catalogo.chiave_risposta(primo)


def test_senza_risposta_dopo_l_invio_da_vendite(scena):
    """«Invia per email» scrive «Inviato il»: un preventivo con la data di un mese fa, appena inviato, non scatta."""
    azienda, cliente = scena
    o = OrdineVendita.objects.create(azienda=azienda, cliente=cliente, data=OGGI - datetime.timedelta(days=30))
    RigaVendita.objects.create(ordine=o, descrizione="Sito", prezzo=1000, aliquota=AliquotaIva.objects.get(codice="22"))
    regola = _regola(azienda, "ordine.senza_risposta", [{"tipo": "nota", "testo": "Richiamare"}], giorni=7)
    registry.per_modello(OrdineVendita).invia(SimpleNamespace(user=_autore(), azienda=azienda), o)
    o.refresh_from_db()
    assert o.stato == OrdineVendita.INVIATO and o.inviato_il and motore.in_attesa(regola) == []
