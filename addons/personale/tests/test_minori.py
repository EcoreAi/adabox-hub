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


# ---------- 7: il contratto nuovo parte dalla scheda

def test_il_primo_contratto_parte_dai_valori_della_scheda(client, scena):
    s = scena
    mario = s["mario"]
    Dipendente.objects.filter(pk=mario.pk).update(ore_settimanali=Decimal(30), giorni_ferie_annui=Decimal(22),
                                                  tipo_contratto="determinato")
    client.force_login(_root())
    form = client.get(f"/personale/contratti/nuovo/?dipendente={mario.pk}").context["form"]
    assert form["ore_permesso_annue"].value() == Decimal(72) and form["ore_settimanali"].value() == Decimal(30)
    assert form["giorni_ferie_annui"].value() == Decimal(22) and form["tipo"].value() == "determinato"
    assert form["dipendente"].value() == str(mario.pk)
    r = client.post("/personale/contratti/nuovo/", {"dipendente": mario.pk, "tipo": "", "dal": OGGI.isoformat(),
                                                    "al": (OGGI + datetime.timedelta(days=90)).isoformat(),
                                                    "ore_settimanali": "", "giorni_ferie_annui": "",
                                                    "ore_permesso_annue": "", "mensilita": 13,
                                                    "righe0-TOTAL_FORMS": "0", "righe0-INITIAL_FORMS": "0"})
    assert r.status_code == 302, r.context["form"].errors
    c = ContrattoLavoro.objects.get()
    assert (c.tipo, c.ore_settimanali, c.giorni_ferie_annui, c.ore_permesso_annue) == (
        "determinato", Decimal(30), Decimal(22), Decimal(72))
    mario.refresh_from_db()
    assert mario.ore_permesso_annue == Decimal(72) and mario.ore_settimanali == Decimal(30)    # il saldo non cambia
    vuoto = client.get("/personale/contratti/nuovo/").context["form"]                    # dipendente da scegliere
    assert vuoto["ore_permesso_annue"].value() is None and "come nella scheda" in vuoto.fields["ore_permesso_annue"].help_text


# ---------- 8: la scheda segue il contratto

def _contratto(s, dipendente, dal, al=None, ore=Decimal(40), permessi=Decimal(72)):
    return ContrattoLavoro.objects.create(azienda=s["azienda"], dipendente=dipendente, dal=dal, al=al,
                                          tipo="determinato" if al else "indeterminato", ore_settimanali=ore,
                                          ore_permesso_annue=permessi)


def test_eliminare_il_contratto_in_vigore_riporta_la_scheda_al_precedente(client, scena):
    s = scena
    mario = s["mario"]
    _contratto(s, mario, OGGI - datetime.timedelta(days=400), OGGI - datetime.timedelta(days=31), ore=Decimal(20))
    nuovo = _contratto(s, mario, OGGI - datetime.timedelta(days=30), ore=Decimal(38))
    mario.refresh_from_db()
    assert mario.ore_settimanali == 38 and mario.tipo_contratto == "indeterminato"
    root = _root()
    client.force_login(root)
    assert client.post(f"/personale/contratti/{nuovo.pk}/elimina/").status_code == 302
    mario.refresh_from_db()
    assert mario.ore_settimanali == 20 and mario.tipo_contratto == "determinato"
    nota = chatter.messaggi_di(mario).get(corpo__startswith="Eliminato il contratto in vigore")
    assert nota.autore == root and "contratto precedente" in nota.corpo


def test_il_giro_recupera_i_giorni_in_cui_non_e_girato(scena):
    s = scena
    mario, altro = s["mario"], Dipendente.objects.get(utente=s["altro_u"])
    c = _contratto(s, mario, OGGI + datetime.timedelta(days=10), ore=Decimal(30))     # salvato prima di cominciare
    ContrattoLavoro.objects.filter(pk=c.pk).update(dal=OGGI - datetime.timedelta(days=3))
    vecchio = _contratto(s, altro, OGGI + datetime.timedelta(days=10), ore=Decimal(25))
    ContrattoLavoro.objects.filter(pk=vecchio.pk).update(dal=OGGI - datetime.timedelta(days=10))
    Lavoro.objects.create(funzione="personale.contratti.giro", stato=Lavoro.FATTO,
                          finito=timezone.now() - datetime.timedelta(days=5))       # l'ultimo giro: 5 giorni fa
    assert contratti.giro() == 1
    mario.refresh_from_db()
    altro.refresh_from_db()
    assert mario.ore_settimanali == 30                      # cominciato 3 giorni fa: recuperato
    assert altro.ore_settimanali == 40                      # cominciato prima dell'ultimo giro: non si tocca


def test_contratto_finito_senza_un_altro_avvisa_l_ufficio_e_non_cambia_la_scheda(scena):
    s = scena
    mario = s["mario"]
    c = _contratto(s, mario, OGGI - datetime.timedelta(days=100), OGGI + datetime.timedelta(days=1), ore=Decimal(30))
    ContrattoLavoro.objects.filter(pk=c.pk).update(al=OGGI - datetime.timedelta(days=1))    # finito ieri
    ufficio = _utente("ufficio", "change_contrattolavoro")
    mail.outbox.clear()
    contratti.giro()
    mario.refresh_from_db()
    assert mario.ore_settimanali == 30 and mario.tipo_contratto == "determinato"
    avviso = chatter.messaggi_di(c).get(corpo__startswith="Il contratto è finito")
    assert chatter.segue(c, ufficio) and ufficio.email in [m.to[0] for m in mail.outbox]
    assert "«Cessato il»" in avviso.corpo
    contratti.giro()                                        # una volta sola
    assert chatter.messaggi_di(c).filter(corpo__startswith="Il contratto è finito").count() == 1


# ---------- 9: timbrature corrette ed eliminate

def test_correggere_ed_eliminare_una_timbratura_lascia_traccia(client, scena):
    s = scena
    il = timezone.make_aware(datetime.datetime(2026, 11, 3, 8, 58))
    t = Timbratura.objects.create(azienda=s["azienda"], dipendente=s["mario"], verso="entrata", il=il)
    root = _root()
    client.force_login(root)
    r = client.post(f"/personale/timbrature/{t.pk}/modifica/", {"dipendente": s["mario"].pk, "verso": "entrata",
                                                               "il": "2026-11-03 08:30", "nota": "Badge dimenticato"})
    assert r.status_code == 302
    traccia = chatter.messaggi_di(t).get(tipo=Messaggio.TRACCIAMENTO)
    modifiche = {m["campo"]: (m["prima"], m["dopo"]) for m in traccia.modifiche}
    assert modifiche["il"] == ("03/11/2026 08:58", "03/11/2026 08:30") and traccia.autore == root
    assert modifiche["fonte"] == ("Chiosco", "Inserita a mano")
    client.post(f"/personale/timbrature/{t.pk}/elimina/")
    assert not Timbratura.objects.exists()
    nota = chatter.messaggi_di(s["mario"]).get(corpo__startswith="Timbratura eliminata")
    assert nota.autore == root and "03/11/2026 08:30" in nota.corpo and "Badge dimenticato" in nota.corpo


# ---------- 10: badge e PIN

@pytest.fixture
def chiosco(scena):
    cache.clear()
    u = User.objects.create_user("tablet", "t@example.com", "x")
    u.user_permissions.add(Permission.objects.get(codename="add_timbratura"))
    return User.objects.get(pk=u.pk)


def _dati_scheda(d, **altri):
    return {"nome": d.nome, "cognome": d.cognome, "tipo_contratto": d.tipo_contratto, "ore_settimanali": d.ore_settimanali,
            "data_assunzione": d.data_assunzione.isoformat(), "giorni_ferie_annui": d.giorni_ferie_annui,
            "ore_permesso_annue": d.ore_permesso_annue, "giorni_lavorati": d.giorni_lavorati.split(","),
            "attivo": "on" if d.attivo else "", **altri}


def test_il_badge_e_unico_e_non_e_il_pin_di_un_collega(client, scena):
    s = scena
    altro = Dipendente.objects.get(utente=s["altro_u"])
    Dipendente.objects.filter(pk=altro.pk).update(badge="B-7", attivo=False)
    presenze.imposta_pin(s["capo"], "4455")
    client.force_login(_root())
    r = client.post(f"/personale/dipendenti/{s['mario'].pk}/modifica/", _dati_scheda(s["mario"], badge="B-7"))
    assert r.status_code == 200 and "già nella scheda di Collega Altro (non attiva)" in str(r.context["form"].errors)
    r = client.post(f"/personale/dipendenti/{s['mario'].pk}/modifica/", _dati_scheda(s["mario"], badge="4455"))
    assert r.status_code == 200 and "PIN di un collega" in str(r.context["form"].errors)
    assert client.post(f"/personale/dipendenti/{s['mario'].pk}/modifica/", _dati_scheda(s["mario"], badge="B-8")).status_code == 302
    client.post(f"/personale/dipendenti/{s['capo'].pk}/pin/", {"pin": "1111"})
    Dipendente.objects.filter(pk=s["mario"].pk).update(badge="2222")
    r = client.post(f"/personale/dipendenti/{s['capo'].pk}/pin/", {"pin": "2222"}, follow=True)
    assert "badge di un collega" in r.content.decode()
    s["capo"].refresh_from_db()
    assert s["capo"].pin_impronta == presenze.impronta_pin("1111")


def test_al_chiosco_un_codice_di_due_persone_non_riconosce_nessuno(client, scena, chiosco):
    s = scena
    presenze.imposta_pin(s["capo"], "1234")
    Dipendente.objects.filter(pk=s["mario"].pk).update(badge="1234")           # dati di prima del controllo
    client.force_login(chiosco)
    r = client.post("/personale/timbra/", {"codice": "1234"}, follow=True)
    assert "vale per più di una persona" in r.content.decode() and r.context["dipendente"] is None
    r = client.post("/personale/timbra/", {"codice": "1234", "verso": "entrata"}, follow=True)
    assert not Timbratura.objects.exists()
    Dipendente.objects.filter(pk=s["mario"].pk).update(badge="M-1")
    assert client.post("/personale/timbra/", {"codice": "1234"}).context["dipendente"] == s["capo"]


def test_riattivare_una_scheda_con_un_pin_gia_usato_toglie_il_pin(client, scena):
    s = scena
    mario = s["mario"]
    presenze.imposta_pin(mario, "5678")
    Dipendente.objects.filter(pk=mario.pk).update(attivo=False)
    presenze.imposta_pin(s["capo"], "5678")                 # libero tra gli attivi: lo prende un collega
    mario.refresh_from_db()
    client.force_login(_root())
    r = client.post(f"/personale/dipendenti/{mario.pk}/modifica/", _dati_scheda(mario, attivo="on"), follow=True)
    mario.refresh_from_db()
    assert mario.attivo and mario.pin_impronta == "" and "già usato da un collega attivo" in r.content.decode()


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


@pytest.fixture
def doc(settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path


def test_richiesta_di_modifica_e_documento_avvisano(client, scena, doc):
    s = scena
    ufficio = _utente("ufficio", "change_richiestamodifica", "view_richiestamodifica")
    mail.outbox.clear()
    client.force_login(s["mario_u"])
    client.post("/personale/profilo/", {"email": "", "telefono": "333", "altro": "IBAN IT00X"})
    r = RichiestaModifica.objects.get()
    assert chatter.segue(r, ufficio) and [m.to for m in mail.outbox] == [[ufficio.email]]
    assert "telefono, altro" in mail.outbox[0].body and "IT00X" not in mail.outbox[0].body
    mail.outbox.clear()
    client.force_login(ufficio)
    client.post(f"/personale/richieste/{r.pk}/decidi/", {"esito": "rifiuta"})
    assert [m.to for m in mail.outbox] == [[s["mario_u"].email]] and "Richiesta rifiutata." in mail.outbox[0].body
    mail.outbox.clear()
    root = _root()
    client.force_login(root)
    client.post("/personale/documenti/nuovo/", {"dipendente": s["mario"].pk, "tipo": "cedolino",
                                                "titolo": "Cedolino novembre", "file": SimpleUploadedFile("c.pdf", b"%PDF-1")})
    d = DocumentoDipendente.objects.get()
    assert chatter.segue(d, s["mario_u"]) and [m.to for m in mail.outbox] == [[s["mario_u"].email]]
    assert "«Il mio profilo»" in mail.outbox[0].body


# ---------- 12: email e «altro»

def test_approvare_email_e_altro_ricorda_cio_che_resta_da_fare(client, scena):
    s = scena
    r = RichiestaModifica.objects.create(azienda=s["azienda"], dipendente=s["mario"], email="nuova@example.com",
                                         altro="Via Roma 1")
    client.force_login(_root())
    risposta = client.post(f"/personale/richieste/{r.pk}/decidi/", {"esito": "approva"}, follow=True)
    testo = " ".join(str(m) for m in risposta.context["messages"])
    assert "Aggiorna a mano ciò che è scritto in «altro»." in testo
    assert "L'email del suo utente di AdaBox non cambia" in testo
    s["mario"].refresh_from_db()
    s["mario_u"].refresh_from_db()
    assert s["mario"].email == "nuova@example.com" and s["mario_u"].email == "mario@example.com"


# ---------- 14: copia dei turni

def test_copia_solo_attivi_e_non_nei_giorni_di_assenza(scena):
    s = scena
    lun = turni.lunedi()
    dopo = lun + datetime.timedelta(days=7)
    giornata = TurnoLavoro.objects.create(azienda=s["azienda"], nome="Giornata", inizio=datetime.time(8), fine=datetime.time(17))
    altro = Dipendente.objects.get(utente=s["altro_u"])
    for d in (s["mario"], s["capo"], altro):
        for i in range(3):
            AssegnazioneTurno.objects.create(azienda=s["azienda"], dipendente=d, data=lun + datetime.timedelta(days=i),
                                             turno=giornata)
    Dipendente.objects.filter(pk=altro.pk).update(attivo=False)
    _assenza(s, s["mario"], dal=dopo, stato=Assenza.APPROVATA)                        # ferie lunedì
    smart = TipoAssenza.objects.get(lavoro=True)
    _assenza(s, s["capo"], dal=dopo, al=dopo + datetime.timedelta(days=1), stato=Assenza.APPROVATA, tipo=smart)
    assert turni.copia_settimana(s["azienda"], lun, dopo) == 5
    copiati = set(AssegnazioneTurno.objects.filter(data__gte=dopo).values_list("dipendente_id", "data"))
    assert (s["mario"].pk, dopo) not in copiati and (s["mario"].pk, dopo + datetime.timedelta(days=1)) in copiati
    assert (s["capo"].pk, dopo) in copiati                                            # lo smart working è lavoro
    assert not any(d == altro.pk for d, _ in copiati)


# ---------- 18: tipi non attivi

def test_nel_form_delle_assenze_solo_i_tipi_attivi(client, scena):
    s = scena
    TipoAssenza.objects.filter(pk=s["malattia"].pk).update(attivo=False)
    vecchia = _assenza(s, s["mario"], tipo=s["malattia"])
    client.force_login(_hr("hr", "change_assenza", "add_assenza"))
    tipi = client.get("/personale/assenze/nuovo/").context["form"].fields["tipo"].queryset
    assert s["ferie"] in tipi and s["malattia"] not in tipi
    tipi = client.get(f"/personale/assenze/{vecchia.pk}/modifica/").context["form"].fields["tipo"].queryset
    assert s["malattia"] in tipi                             # il valore già salvato resta


# ---------- 19: eliminazioni

def test_assenza_approvata_e_scheda_con_dati_non_si_eliminano(client, scena):
    s = scena
    approvata = _assenza(s, s["mario"], stato=Assenza.APPROVATA)
    in_attesa = _assenza(s, s["mario"], dal=datetime.date(2099, 4, 6))
    client.force_login(_root())
    assert "Elimina" not in client.get(f"/personale/assenze/{approvata.pk}/").content.decode()
    assert client.post(f"/personale/assenze/{approvata.pk}/elimina/").status_code == 403
    assert client.post(f"/personale/assenze/{in_attesa.pk}/elimina/").status_code == 302
    html = client.get(f"/personale/dipendenti/{s['mario'].pk}/").content.decode()
    assert "Questa scheda non si elimina" in html and "/elimina/" not in html
    assert client.post(f"/personale/dipendenti/{s['mario'].pk}/elimina/").status_code == 403
    assert Assenza.objects.filter(pk=approvata.pk).exists()
    altro = Dipendente.objects.get(utente=s["altro_u"])                      # senza dati: si elimina
    assert "Questa scheda non si elimina" not in client.get(f"/personale/dipendenti/{altro.pk}/").content.decode()
    assert client.post(f"/personale/dipendenti/{altro.pk}/elimina/").status_code == 302
