"""Seguiti dei difetti minori delle Automazioni: «Un preventivo inviato resta senza risposta» conta solo i preventivi
senza risposta e i giorni dall'ultimo invio («Inviato il» di Vendite); lo Storico legge i record con una query per
tipo; «Assegna» salva come l'assegnazione dalla scheda."""
import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

import fiscale
import helpdesk
from automazioni import catalogo, motore
from automazioni.models import Esecuzione
from automazioni.tests.test_automazioni import _autore, _regola
from contatti.models import Contatto
from core import chatter
from core.generici import ct_di
from core.models import Azienda, Messaggio
from core.viste import registry
from fiscale.models import AliquotaIva
from helpdesk.models import Ticket
from personale.models import Dipendente, Timbratura
from todo.models import Attivita
from vendite.models import OrdineVendita, RigaVendita

OGGI = timezone.localdate()


@pytest.fixture
def scena(db):
    for app in (fiscale, helpdesk):
        call_command("loaddata", str(Path(app.__file__).parent / "data" / "iniziali.json"), verbosity=0)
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


@pytest.mark.parametrize("risposta", [OrdineVendita.RIFIUTATO, OrdineVendita.ACCETTATO])
def test_sta_per_scadere_lascia_fuori_i_preventivi_a_cui_il_cliente_ha_risposto(scena, risposta):
    """Come «resta senza risposta»: il promemoria della scadenza non va a chi ha già rifiutato (o accettato)."""
    azienda, cliente = scena
    fra_due_giorni = OGGI + datetime.timedelta(days=2)
    aspetta = _inviato(azienda, cliente, validita=fra_due_giorni)
    _inviato(azienda, cliente, validita=fra_due_giorni, risposta=risposta, risposta_il=timezone.now())
    regola = _regola(azienda, "ordine.in_scadenza", [{"tipo": "nota", "testo": "Scade"}], giorni=3)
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


# ---------- lo Storico legge i record della pagina con una query per tipo, non una o due per riga

def _righe(regola, record):
    for r in record:
        Esecuzione.objects.create(regola=regola, content_type=ct_di(r), object_id=r.pk, nome_record=str(r),
                                  dettaglio=[{"esito": "fatta", "testo": f"Nota su {r}"}])


def test_lo_storico_non_fa_query_per_riga(client, superuser, scena, django_assert_max_num_queries):
    azienda, cliente = scena
    regola = _regola(azienda, "ticket.aperto_da", [{"tipo": "nota", "testo": "Ancora aperto"}], attiva=False)
    sparito = Ticket.objects.create(azienda=azienda, oggetto="Eliminato")
    _righe(regola, [sparito])
    sparito.delete()                                             # resta il nome salvato
    _righe(regola, [Ticket.objects.create(azienda=azienda, oggetto="Ticket 0"), _inviato(azienda, cliente)])
    with CaptureQueriesContext(connection) as poche:
        assert client.get("/automazioni/storico/").status_code == 200
    _righe(regola, [Ticket.objects.create(azienda=azienda, oggetto=f"Ticket {i}") for i in range(1, 25)])
    _righe(regola, [_inviato(azienda, cliente) for _ in range(24)])
    with django_assert_max_num_queries(len(poche)):              # 50 righe in pagina: le stesse query di 3
        html = client.get("/automazioni/storico/").content.decode()
    assert html.count("au-storico-voce") == 50 and "Pagina 1 di 2" in html
    assert "Ticket 24" in html and "Nota su " in html and "/helpdesk/ticket/" in html and "/vendite/ordini/" in html
    html = client.get("/automazioni/storico/?pagina=2").content.decode()
    assert "Eliminato" in html and "un record che non puoi vedere" not in html


# ---------- «Assegna» salva come l'assegnazione dalla scheda (save_model della vista)

def test_assegna_un_attivita_come_dalla_scheda(scena):
    """Chi riceve l'attività da una regola la segue e riceve la nota che lo menziona, come assegnandola dalla scheda;
    la modifica è tracciata una volta sola."""
    azienda, _ = scena
    sara = User.objects.create_user("sara", "sara@x.it", "x")
    regola = _regola(azienda, "attivita.creata", [{"tipo": "assegna", "utente": sara.pk}])
    a = Attivita.objects.create(azienda=azienda, titolo="Richiamare Rossi")
    assert regola.esecuzioni.get().esito == "fatta"
    a.refresh_from_db()
    assert a.assegnatario == sara and a.assegnata_il is not None
    assert chatter.segue(a, sara)
    assert chatter.messaggi_di(a).filter(tipo=Messaggio.NOTA, corpo="Attività assegnata a @sara").count() == 1
    tracciati = [m for m in chatter.messaggi_di(a).filter(tipo=Messaggio.TRACCIAMENTO)
                 if any(c["campo"] == "assegnatario" for c in m.modifiche)]
    assert len(tracciati) == 1 and tracciati[0].autore == _autore()          # come «Premi un bottone»


def test_assegna_su_un_campo_che_la_scheda_non_cambia_non_passa_dal_save_model(scena):
    """«Inserita da» di una timbratura non si cambia dal form: il save_model della vista, che segna come «Inserita a
    mano» ogni salvataggio dalla scheda, non si usa, e la timbratura del chiosco resta del chiosco."""
    azienda, _ = scena
    sara = User.objects.create_user("sara", "sara@x.it", "x")
    regola = _regola(azienda, "v_personale_timbratura.creato", [{"tipo": "assegna", "utente": sara.pk}])
    dipendente = Dipendente.objects.create(azienda=azienda, nome="Luca", cognome="Neri")
    t = Timbratura.objects.create(azienda=azienda, dipendente=dipendente, verso=Timbratura.ENTRATA)
    assert regola.esecuzioni.get().esito == "fatta"
    t.refresh_from_db()
    assert t.fonte == "chiosco"
