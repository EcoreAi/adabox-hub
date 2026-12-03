"""Calcoli del Personale: giorni lavorativi per persona e santo patrono, ore di un'assenza a giorni, assenze a cavallo
d'anno, giorni di assenza nelle presenze, riporto senza limite di anni e ferie oltre i 18 mesi, assenti di oggi senza
lo smart working, tipi di assenza di partenza creati una volta sola e comuni a tutte le aziende."""
import datetime
import importlib
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth.models import Permission, User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.utils import timezone

import personale
from core import parametri
from core.models import Azienda
from personale import calendario_lavoro, hooks, presenze, saldi
from personale.models import Assenza, Dipendente, TipoAssenza


def _utente(nome, *codici):
    u = User.objects.create_user(nome, f"{nome}@example.com", "x")
    u.user_permissions.set(Permission.objects.filter(content_type__app_label="personale",
                                                     codename__in=["view_assenza", "add_assenza", *codici]))
    return User.objects.get(pk=u.pk)


@pytest.fixture
def s(db):
    call_command("loaddata", str(Path(personale.__file__).parent / "data" / "tipi.json"), verbosity=0)
    az = Azienda.objects.get(pk=1)
    capo_u, mario_u = _utente("capo"), _utente("mario")
    capo = Dipendente.objects.create(azienda=az, nome="Laura", cognome="Ferri", utente=capo_u,
                                     data_assunzione=datetime.date(2020, 1, 1))
    mario = Dipendente.objects.create(azienda=az, nome="Mario", cognome="Rossi", utente=mario_u, responsabile=capo,
                                      data_assunzione=datetime.date(2020, 1, 1), ore_settimanali=Decimal(40))
    return {"az": az, "capo": capo, "capo_u": capo_u, "mario": mario, "mario_u": mario_u,
            "ferie": TipoAssenza.objects.get(saldo="ferie"), "permesso": TipoAssenza.objects.get(saldo="permessi"),
            "malattia": TipoAssenza.objects.get(nome="Malattia"), "smart": TipoAssenza.objects.get(nome="Smart working")}


def _assenza(s, dal, al, tipo="ferie", stato="approvata", dipendente=None, **altro):
    return Assenza.objects.create(azienda=s["az"], dipendente=dipendente or s["mario"], tipo=s[tipo], dal=dal, al=al,
                                  stato=stato, **altro)


# ---------- minore 1: «Ore» su un'assenza a giorni

def test_le_ore_su_un_assenza_a_giorni_non_si_accettano(client, s):
    a = Assenza(azienda=s["az"], dipendente=s["mario"], tipo=s["ferie"], dal=datetime.date(2026, 10, 5),
                al=datetime.date(2026, 10, 7), ore=Decimal(4))
    with pytest.raises(ValidationError, match="si chiede a giorni"):
        a.full_clean()
    client.force_login(s["mario_u"])
    r = client.post("/personale/mie/", {"tipo": s["ferie"].pk, "dal": "2026-10-05", "al": "2026-10-07", "ore": "4"})
    assert r.status_code == 200 and "si chiede a giorni" in r.content.decode() and not Assenza.objects.exists()


def test_presenze_contano_la_giornata_intera_di_un_assenza_a_giorni(s):
    """Un'assenza a giorni registrata prima della correzione con delle ore toglie comunque la giornata intera, come il
    saldo che la conta a giorni."""
    a = _assenza(s, datetime.date(2026, 10, 5), datetime.date(2026, 10, 7), ore=Decimal(4))
    assert a.quantita == 3 and saldi.saldo(s["mario"], 2026)["ferie"]["godute"] == Decimal("3.00")
    g = presenze.giornata(s["mario"], datetime.date(2026, 10, 6))
    assert g["ore_assenza"] == Decimal("8.00") and g["previste"] == 0


# ---------- minore 2: assenza a cavallo d'anno

def test_assenza_a_cavallo_d_anno_scala_da_ogni_anno_i_suoi_giorni(s):
    # dal 28/12/2026 (lun) all'8/1/2027 (ven): 28-31 dicembre = 4; 4, 5, 7, 8 gennaio = 4 (1 e 6 festivi)
    a = _assenza(s, datetime.date(2026, 12, 28), datetime.date(2027, 1, 8))
    assert a.quantita == 8
    s26, s27 = saldi.saldo(s["mario"], 2026)["ferie"], saldi.saldo(s["mario"], 2027)["ferie"]
    assert s26["godute"] == Decimal("4.00") and s26["residue"] == Decimal("22.00")
    assert s27["godute"] == Decimal("4.00") and s27["residue"] == Decimal("22.00")
    Assenza.objects.filter(pk=a.pk).update(stato="richiesta")
    assert saldi.saldo(s["mario"], 2027)["ferie"]["richieste"] == Decimal("4.00")


def test_a_cavallo_d_anno_anche_nel_riporto(s):
    parametri.scrivi("personale.riporto_dal", 2026, s["az"])
    _assenza(s, datetime.date(2026, 12, 28), datetime.date(2027, 1, 8))
    s27 = saldi.saldo(s["mario"], 2027)["ferie"]
    assert s27["riporto"] == Decimal("22.00") and s27["godute"] == Decimal("4.00") and s27["residue"] == Decimal("44.00")


# ---------- minore 3: giorni lavorati per persona e santo patrono

def test_giorni_lavorati_della_persona(s):
    mario = s["mario"]
    assert mario.giorni_lavorati == "lun,mar,mer,gio,ven" and mario.ore_al_giorno == 8
    Dipendente.objects.filter(pk=mario.pk).update(giorni_lavorati="lun,mer,ven", ore_settimanali=Decimal(24))
    mario = Dipendente.objects.get(pk=mario.pk)                                    # part-time verticale
    assert mario.ore_al_giorno == 8
    a = _assenza(s, datetime.date(2026, 10, 5), datetime.date(2026, 10, 9), dipendente=mario)
    a = Assenza.objects.select_related("dipendente").get(pk=a.pk)
    assert a.quantita == 3 and saldi.saldo(mario, 2026)["ferie"]["godute"] == Decimal("3.00")
    martedi = presenze.giornata(mario, datetime.date(2026, 10, 13))
    assert not martedi["lavorativo"] and martedi["previste"] == 0 and not martedi["anomalia"]
    lunedi = presenze.giornata(mario, datetime.date(2026, 10, 12))
    assert lunedi["lavorativo"] and lunedi["previste"] == Decimal("8.00") and "nessuna timbratura" in lunedi["anomalia"]
    with pytest.raises(ValidationError, match="giorni lavorativi"):        # il martedì e il giovedì non lavora
        Assenza(azienda=s["az"], dipendente=mario, tipo=s["malattia"], dal=datetime.date(2026, 10, 13),
                al=datetime.date(2026, 10, 13)).full_clean()
    Dipendente.objects.filter(pk=mario.pk).update(giorni_lavorati="lun,mar,mer,gio,ven,sab", ore_settimanali=Decimal(36))
    mario = Dipendente.objects.get(pk=mario.pk)                                    # sei giorni
    sabato = presenze.giornata(mario, datetime.date(2026, 10, 10))
    assert mario.ore_al_giorno == 6 and sabato["lavorativo"] and sabato["previste"] == Decimal("6.00")


def test_previste_e_giorni_lavorativi_del_mese_della_persona(s):
    Dipendente.objects.filter(pk=s["mario"].pk).update(giorni_lavorati="lun,mer,ven", ore_settimanali=Decimal(24))
    riga = next(r for r in presenze.riepilogo(s["az"], 2026, 10) if r["dipendente"].pk == s["mario"].pk)
    # ottobre 2026: 13 tra lunedì, mercoledì e venerdì, nessuna festività
    assert sum(1 for g in riga["giorni"] if g["lavorativo"]) == 13 and riga["previste"] == Decimal("104.00")


def test_santo_patrono_dell_azienda(client, s):
    mario, giorno = s["mario"], datetime.date(2026, 6, 29)                          # lunedì, San Pietro e Paolo
    assert calendario_lavoro.patrono(s["az"]) is None
    parametri.scrivi("personale.patrono_giorno", "29", s["az"])
    parametri.scrivi("personale.patrono_mese", "6", s["az"])
    assert calendario_lavoro.patrono(s["az"].pk) == (29, 6)
    mario = Dipendente.objects.get(pk=mario.pk)
    a = _assenza(s, giorno, datetime.date(2026, 7, 3), dipendente=mario)
    assert Assenza.objects.get(pk=a.pk).quantita == 4 and saldi.saldo(mario, 2026)["ferie"]["godute"] == Decimal("4.00")
    g = presenze.giornata(mario, giorno)
    assert not g["lavorativo"] and g["previste"] == 0
    altra = Azienda.objects.create(nome="Altra Srl")                               # il patrono è per azienda
    assert calendario_lavoro.patrono(altra) is None
    capo = User.objects.create_superuser("root", "r@example.com", "x")
    client.force_login(capo)
    html = client.get("/impostazioni/").content.decode()
    assert "Santo patrono: giorno" in html and "Santo patrono: mese" in html


def test_giorni_lavorati_nel_form_della_scheda(client, s):
    from core.viste import registry
    capo = User.objects.create_superuser("root", "r@example.com", "x")
    capo.profilo.aziende.set([s["az"]])
    client.force_login(capo)
    assert 'name="giorni_lavorati"' in client.get("/personale/dipendenti/nuovo/").content.decode()
    form_class = registry.per_modello(Dipendente).get_form_class()
    dati = {"nome": "Anna", "cognome": "Blu", "tipo_contratto": "indeterminato", "ore_settimanali": "30",
            "data_assunzione": "2026-01-01", "giorni_ferie_annui": "26", "ore_permesso_annue": "72", "attivo": "on"}
    form = form_class(data={**dati, "giorni_lavorati": "Lunedì, mer ven"})        # come da un'importazione o dalla API
    assert form.is_valid(), form.errors
    assert form.cleaned_data["giorni_lavorati"] == "lun,mer,ven"
    assert not form_class(data={**dati, "giorni_lavorati": []}).is_valid()
    assert not form_class(data={**dati, "giorni_lavorati": "lun-ven"}).is_valid()


def test_la_migrazione_mette_a_tutti_da_lunedi_a_venerdi():
    mig = importlib.import_module("personale.migrations." + next(
        p.stem for p in (Path(personale.__file__).parent / "migrations").glob("*_giorni_lavorati.py")))
    (campo,) = [op.field for op in mig.Migration.operations if getattr(op, "name", "") == "giorni_lavorati"]
    assert campo.default == "lun,mar,mer,gio,ven"


# ---------- minore 15: giorni di assenza nelle presenze

def test_giorni_di_assenza_solo_lavorativi_della_persona(s):
    _assenza(s, datetime.date(2026, 10, 5), datetime.date(2026, 10, 11))           # da lunedì a domenica
    riga = next(r for r in presenze.riepilogo(s["az"], 2026, 10) if r["dipendente"].pk == s["mario"].pk)
    assert riga["giorni_assenza"] == 5
    Dipendente.objects.filter(pk=s["mario"].pk).update(giorni_lavorati="lun,mer,ven", ore_settimanali=Decimal(24))
    riga = next(r for r in presenze.riepilogo(s["az"], 2026, 10) if r["dipendente"].pk == s["mario"].pk)
    assert riga["giorni_assenza"] == 3


# ---------- minore 20: riporto senza limite di anni e ferie oltre i 18 mesi

def test_il_riporto_risale_fino_all_anno_delle_impostazioni(s):
    Dipendente.objects.filter(pk=s["mario"].pk).update(data_assunzione=datetime.date(2018, 1, 1))
    mario = Dipendente.objects.get(pk=s["mario"].pk)
    parametri.scrivi("personale.riporto_dal", 2018, s["az"])
    assert saldi.saldo(mario, 2026)["ferie"]["riporto"] == Decimal("208.00")      # 8 anni da 26 giorni


def test_ferie_vecchie_oltre_i_18_mesi(s):
    mario, oggi = s["mario"], datetime.date(2026, 12, 2)
    assert saldi.ferie_vecchie(mario, oggi) == []                                  # senza riporto non ce ne sono
    parametri.scrivi("personale.riporto_dal", 2023, s["az"])
    assert saldi.ferie_vecchie(mario, oggi) == [{"anno": 2023, "giorni": Decimal("26.00"),
                                                 "entro": datetime.date(2025, 6, 30)},
                                                {"anno": 2024, "giorni": Decimal("26.00"),
                                                 "entro": datetime.date(2026, 6, 30)}]
    _assenza(s, datetime.date(2024, 3, 4), datetime.date(2024, 3, 15))            # 10 giorni nel 2024
    _assenza(s, datetime.date(2025, 7, 7), datetime.date(2025, 8, 11))            # 26 giorni nel 2025
    _assenza(s, datetime.date(2026, 9, 7), datetime.date(2026, 9, 11))            # 5 giorni nel 2026
    _assenza(s, datetime.date(2026, 12, 14), datetime.date(2026, 12, 18), stato="richiesta")   # non ancora decisa
    # prima le più vecchie: le 26 del 2023 vanno via con 10 giorni del 2024 e 16 del 2025; le 26 del 2024 con gli
    # altri 10 del 2025 e i 5 del 2026: ne restano 11 del 2024, oltre il 30/6/2026. Quelle del 2025 hanno tempo.
    assert saldi.ferie_vecchie(mario, oggi) == [{"anno": 2024, "giorni": Decimal("11.00"),
                                                 "entro": datetime.date(2026, 6, 30)}]
    assert saldi.ferie_vecchie(mario, datetime.date(2026, 6, 30)) == []       # al 30/6 il 2024 è ancora in tempo
    _assenza(s, datetime.date(2026, 11, 2), datetime.date(2026, 11, 16))          # 11 giorni: non resta niente
    assert saldi.ferie_vecchie(mario, oggi) == []


def test_ferie_vecchie_nella_scheda_e_nel_riepilogo(client, rf, s):
    from personale.riepilogo import voci
    anno = timezone.localdate().year
    parametri.scrivi("personale.riporto_dal", anno - 4, s["az"])
    hr = User.objects.create_superuser("hr", "hr@example.com", "x")
    hr.profilo.aziende.set([s["az"]])
    client.force_login(hr)
    html = client.get(f"/personale/dipendenti/{s['mario'].pk}/").content.decode()
    assert "Ferie non godute da oltre 18 mesi" in html and f"giorni del {anno - 4}" in html
    richiesta = rf.get("/")
    richiesta.user, richiesta.azienda = hr, s["az"]
    (voce,) = [v for v in voci(richiesta, timezone.now(), timezone.localdate()) if "18 mesi" in v["nome"]]
    assert voce["numero"] == 2 and any("Rossi Mario" in testo for testo, _ in voce["dettagli"])
    richiesta.user = s["mario_u"]                                                  # solo all'ufficio del personale
    (voce,) = [v for v in voci(richiesta, timezone.now(), timezone.localdate()) if "18 mesi" in v["nome"]]
    assert voce["numero"] == 0


# ---------- «assenti oggi» senza lo smart working

def test_assenti_oggi_senza_i_tipi_che_sono_lavoro(rf, s):
    from personale.dashboard import kpi
    from personale.riepilogo import voci
    oggi = timezone.localdate()
    _assenza(s, oggi, oggi, tipo="smart")
    richiesta = rf.get("/")
    richiesta.user, richiesta.azienda = s["capo_u"], s["az"]

    def numeri():
        dashboard = {k["etichetta"]: k["valore"] for k in kpi(richiesta)["kpi"]}["assenti oggi"]
        (colleghi,) = [v["numero"] for v in voci(richiesta, timezone.now(), oggi) if v["nome"] == "colleghi assenti oggi"]
        return dashboard, colleghi
    assert numeri() == (0, 0)
    altro = Dipendente.objects.create(azienda=s["az"], nome="Ugo", cognome="Neri", responsabile=s["capo"])
    _assenza(s, oggi, oggi, tipo="malattia", dipendente=altro)
    assert numeri() == (1, 1)


# ---------- tipi di assenza: di partenza una volta sola, comuni a tutte le aziende

def test_aggiornare_il_modulo_non_riporta_i_tipi_ai_valori_di_partenza(s):
    from core.management.commands.modulo_applica import carica_fixture
    from core.registry import manifest as mf
    manifest = mf.leggi(Path(personale.__file__).parent)
    ferie = s["ferie"]
    ferie.nome, ferie.colore = "Ferie annuali", "#000000"
    ferie.save()
    carica_fixture(manifest)                                                       # come fa «modulo aggiorna»
    ferie.refresh_from_db()
    assert (ferie.nome, ferie.colore) == ("Ferie annuali", "#000000")
    assert hooks.tipi_di_partenza() is False and TipoAssenza.objects.count() == 6
    Assenza.objects.all().delete()
    TipoAssenza.objects.all().delete()
    assert hooks.tipi_di_partenza() is True                                        # installazione nuova
    assert TipoAssenza.objects.count() == 6 and TipoAssenza.objects.get(nome="Smart working").lavoro


def test_i_tipi_valgono_per_tutte_le_aziende(client, s):
    User.objects.create_superuser("root", "r@example.com", "x")
    client.force_login(User.objects.get(username="root"))
    assert "valgono per tutte le aziende dell&#x27;istanza" in client.get("/personale/tipi/nuovo/").content.decode()
