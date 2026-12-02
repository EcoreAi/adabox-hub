"""Difetti minori del Personale: «Da approvare» uguale in tutte le pagine, «Annulla» solo quando si può, il contratto
nuovo con i valori della scheda, la scheda riallineata (eliminazioni, giorni senza giro, contratti finiti), le
correzioni delle timbrature tracciate, badge e PIN che riconoscono una persona sola, gli avvisi che mancavano, la copia
dei turni, i tipi non attivi, assenze approvate e schede con dati che non si eliminano."""
import datetime
from decimal import Decimal

import pytest
from django.contrib.auth.models import Permission, User
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from core import chatter
from core.models import Lavoro, Messaggio
from personale import contratti, presenze, turni
from personale.models import (AssegnazioneTurno, Assenza, ContrattoLavoro, Dipendente, DocumentoDipendente, Reparto,
                              RichiestaModifica, Timbratura, TipoAssenza, TurnoLavoro)
from personale.tests.test_permessi import _da_approvare
from personale.tests.test_personale import _utente, scena  # noqa: F401  (fixture)

OGGI = datetime.date.today()
FUTURO = datetime.date(2099, 3, 2)


def _assenza(s, dipendente, dal=FUTURO, al=None, stato=Assenza.RICHIESTA, tipo=None):
    return Assenza.objects.create(azienda=s["azienda"], dipendente=dipendente, tipo=tipo or s["ferie"], dal=dal,
                                  al=al or dal, stato=stato)


def _hr(nome="hr", *codici):
    return _utente(nome, "vedi_tutte_assenze", *codici)


def _root():
    return User.objects.create_superuser("root", "root@example.com", "x")


# ---------- 4: «Da approvare»

def test_da_approvare_uguale_in_le_mie_assenze_dashboard_e_riepilogo(client, rf, scena):
    s = scena
    altro = Dipendente.objects.get(utente=s["altro_u"])
    tecnico = Reparto.objects.create(azienda=s["azienda"], nome="Tecnico", responsabile=s["capo"])
    paolo = Dipendente.objects.create(azienda=s["azienda"], nome="Paolo", cognome="Verdi", reparto=tecnico)
    sara = Dipendente.objects.create(azienda=s["azienda"], nome="Sara", cognome="Blu", reparto=tecnico, responsabile=altro)
    for d in (s["mario"], paolo, sara):                 # Mario (diretto) e Paolo (reparto) sì, Sara no: decide Altro
        _assenza(s, d)
    client.force_login(s["capo_u"])
    assert client.get("/personale/mie/").context["da_approvare"] == 2
    assert _da_approvare(rf, s["capo_u"], s["azienda"]) == (2, 2)
    client.force_login(s["altro_u"])
    assert client.get("/personale/mie/").context["da_approvare"] == 1
    assert _da_approvare(rf, s["altro_u"], s["azienda"]) == (1, 1)
    hr = _hr()
    Dipendente.objects.create(azienda=s["azienda"], nome="Giulia", cognome="Hr", utente=hr)
    client.force_login(hr)                              # chi gestisce il personale: tutte
    assert client.get("/personale/mie/").context["da_approvare"] == 3 and _da_approvare(rf, hr, s["azienda"]) == (3, 3)


# ---------- 6: «Annulla»

def test_annulla_non_compare_al_dipendente_su_un_assenza_approvata_gia_cominciata(client, scena):
    s = scena
    cominciata = _assenza(s, s["mario"], dal=OGGI - datetime.timedelta(days=2), al=OGGI + datetime.timedelta(days=2),
                          stato=Assenza.APPROVATA)
    futura = _assenza(s, s["mario"], stato=Assenza.APPROVATA)
    client.force_login(s["mario_u"])
    assert "bottone/annulla/" not in client.get(f"/personale/assenze/{cominciata.pk}/").content.decode()
    assert "bottone/annulla/" in client.get(f"/personale/assenze/{futura.pk}/").content.decode()
    client.force_login(_hr())
    assert "bottone/annulla/" in client.get(f"/personale/assenze/{cominciata.pk}/").content.decode()


# ---------- 11: avvisi

def test_richiesta_senza_responsabile_la_segue_l_ufficio(client, scena):
    s = scena
    altro = Dipendente.objects.get(utente=s["altro_u"])         # senza responsabile né reparto
    hr = _hr()
    _root()                                                     # c'è chi ha il permesso: il superutente non serve
    mail.outbox.clear()
    client.force_login(s["altro_u"])
    r = client.post("/personale/mie/", {"tipo": s["ferie"].pk, "dal": "2099-03-02", "al": "2099-03-03"}, follow=True)
    assert "la vedrà l'ufficio del personale" in " ".join(str(m) for m in r.context["messages"])
    a = Assenza.objects.get(dipendente=altro)
    assert chatter.segue(a, hr) and not chatter.segue(a, User.objects.get(username="root"))
    assert [m.to for m in mail.outbox] == [[hr.email]]
    con_capo = _assenza(s, s["mario"], dal=datetime.date(2099, 4, 6))
    from personale import flusso
    flusso.richiesta_inviata(con_capo, s["mario_u"])            # c'è il responsabile: l'ufficio no
    assert not chatter.segue(con_capo, hr) and chatter.segue(con_capo, s["capo_u"])
