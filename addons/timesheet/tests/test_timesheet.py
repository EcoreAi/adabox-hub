import datetime
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db.models import Sum

import progetti
import timesheet
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi
from progetti.models import Compito, Progetto
from timesheet.models import RigaOre

LUNEDI = datetime.date(2026, 10, 26)


@pytest.fixture
def scena(db):
    call_command("loaddata", str(Path(progetti.__file__).parent / "data" / "fasi.json"), verbosity=0)
    for app in (progetti, timesheet):
        crea_gruppi(manifest.leggi(Path(app.__file__).parent))
    azienda = Azienda.objects.get(pk=1)
    utenti = {}
    for nome in ("ada", "bea"):
        u = User.objects.create_user(nome, f"{nome}@example.com", "x")
        u.groups.add(Group.objects.get(name="Progetti / Utente"), Group.objects.get(name="Timesheet / Utente"))
        utenti[nome] = User.objects.get(pk=u.pk)
    sito = Progetto.objects.create(azienda=azienda, nome="Sito", responsabile=utenti["ada"])
    sito.membri.add(utenti["bea"])
    home = Compito.objects.create(azienda=azienda, progetto=sito, titolo="Home", ore_previste=Decimal("10"))
    home.assegnatari.add(utenti["ada"])
    altro = Progetto.objects.create(azienda=azienda, nome="Altro")
    return utenti, sito, home, altro


def _riga(utente, progetto, ore, data=LUNEDI, compito=None):
    return RigaOre.objects.create(azienda=progetto.azienda, utente=utente, progetto=progetto, compito=compito,
                                  ore=Decimal(ore), data=data)


def test_validazioni(scena):
    utenti, sito, home, altro = scena
    with pytest.raises(ValidationError) as e:
        RigaOre(azienda=sito.azienda, utente=utenti["ada"], progetto=altro, compito=home, ore=Decimal(2), data=LUNEDI).full_clean()
    assert "compito" in e.value.message_dict
    _riga(utenti["ada"], sito, "20")
    with pytest.raises(ValidationError) as e:
        RigaOre(azienda=sito.azienda, utente=utenti["ada"], progetto=sito, ore=Decimal(5), data=LUNEDI).full_clean()
    assert "superano 24" in str(e.value)


def test_ognuno_vede_le_sue_ore(client, scena):
    utenti, sito, home, _ = scena
    _riga(utenti["ada"], sito, "2")
    _riga(utenti["bea"], sito, "3")
    client.force_login(utenti["bea"])
    r = client.get("/timesheet/ore/")
    assert [str(o.ore) for o, _ in r.context["righe"]] == ["3.00"]
    responsabile = utenti["ada"]
    responsabile.user_permissions.add(Permission.objects.get(codename="vedi_tutte_ore"))
    client.force_login(User.objects.get(pk=responsabile.pk))
    r = client.get("/timesheet/ore/")
    assert len(r.context["righe"]) == 2 and r.context["totali"][5] == "5,00"


def test_form_registra_per_se(client, scena):
    utenti, sito, home, altro = scena
    client.force_login(utenti["bea"])
    form = client.get("/timesheet/ore/nuovo/").context["form"]
    assert "utente" not in form.fields and list(form.fields["progetto"].queryset) == [sito]
    r = client.post("/timesheet/ore/nuovo/", {"data": "2026-10-27", "ore": "1,5".replace(",", "."), "progetto": sito.pk,
                                              "compito": home.pk, "fatturabile": "on"})
    assert r.status_code == 302
    assert RigaOre.objects.get().utente == utenti["bea"]


def test_sezioni_su_progetto_e_compito(client, scena):
    utenti, sito, home, _ = scena
    _riga(utenti["ada"], sito, "4", compito=home)
    client.force_login(utenti["ada"])
    pagina = client.get(f"/progetti/progetti/{sito.pk}/").content.decode()
    assert "4,00 h registrate" in pagina
    html = client.get(f"/progetti/compiti/{home.pk}/").content.decode()
    assert "4,00 h registrate su 10,00 h previste" in html and "width: 40%" in html


def test_settimana(client, scena):
    utenti, sito, home, _ = scena
    _riga(utenti["ada"], sito, "1", data=LUNEDI, compito=home)
    _riga(utenti["ada"], sito, "2", data=LUNEDI, compito=home)
    client.force_login(utenti["ada"])
    r = client.get("/timesheet/settimana/", {"data": "2026-10-28"})
    assert r.context["lunedi"] == LUNEDI
    (riga,) = r.context["righe"]
    assert riga["celle"][0]["valore"] == Decimal("3.00") and riga["totale"] == Decimal("3.00")
    dati = {"data": LUNEDI.isoformat(), f"ore_{home.pk}_{LUNEDI.isoformat()}": "2,5",
            f"ore_{home.pk}_{(LUNEDI + datetime.timedelta(days=1)).isoformat()}": "4"}
    assert client.post("/timesheet/settimana/", dati).status_code == 302
    per_giorno = {r["data"]: r["t"] for r in RigaOre.objects.filter(utente=utenti["ada"]).values("data").annotate(t=Sum("ore"))}
    assert per_giorno == {LUNEDI: Decimal("2.50"), LUNEDI + datetime.timedelta(days=1): Decimal("4.00")}


def test_la_settimana_non_rovina_le_righe_che_ci_sono(client, scena):
    """Cambiando una casella, le righe del compito in quel giorno si cancellavano e ne nasceva una «Dalla settimana»,
    fatturabile: si perdevano descrizione, «Fatturabile» spento e il collegamento al ticket (con il monte ore). Ora si
    aggiunge la differenza, o si toglie dalle righe che si possono toccare; le ore di un ticket si tolgono dal ticket."""
    from django.apps import apps
    utenti, sito, home, _ = scena
    riunione = _riga(utenti["ada"], sito, "2", compito=home)
    RigaOre.objects.filter(pk=riunione.pk).update(descrizione="Riunione con il cliente", fatturabile=False)
    client.force_login(utenti["ada"])
    cella = f"ore_{home.pk}_{LUNEDI.isoformat()}"
    client.post("/timesheet/settimana/", {"data": LUNEDI.isoformat(), cella: "3"})
    riunione.refresh_from_db()
    assert (riunione.ore, riunione.descrizione, riunione.fatturabile) == (Decimal("2.00"), "Riunione con il cliente", False)
    assert RigaOre.objects.exclude(pk=riunione.pk).get().ore == Decimal("1.00")       # la differenza, a parte
    client.post("/timesheet/settimana/", {"data": LUNEDI.isoformat(), cella: "2"})
    assert list(RigaOre.objects.values_list("pk", flat=True)) == [riunione.pk]          # tolta prima quella della settimana
    if apps.is_installed("commesse") and apps.is_installed("helpdesk"):
        import helpdesk
        from commesse.models import OreTicket
        from helpdesk.models import Ticket
        call_command("loaddata", str(Path(helpdesk.__file__).parent / "data" / "iniziali.json"), verbosity=0)
        ticket = Ticket.objects.create(azienda=sito.azienda, oggetto="Errore")
        OreTicket.objects.create(riga=riunione, ticket=ticket)
        r = client.post("/timesheet/settimana/", {"data": LUNEDI.isoformat(), cella: ""})
        assert "ticket" in r.content.decode() and RigaOre.objects.filter(pk=riunione.pk).exists()
        assert OreTicket.objects.filter(riga=riunione).exists()


def test_settimana_con_un_valore_non_numerico_non_va_in_errore(client, scena):
    """«nan» passava il controllo del numero e poi faceva fallire il confronto: errore 500."""
    utenti, sito, home, _ = scena
    client.force_login(utenti["ada"])
    r = client.post("/timesheet/settimana/", {"data": LUNEDI.isoformat(), f"ore_{home.pk}_{LUNEDI.isoformat()}": "nan"})
    assert r.status_code == 200 and "non è un numero di ore" in r.content.decode() and not RigaOre.objects.exists()


def test_il_limite_di_24_ore_vale_anche_per_una_riga_nuova(client, scena):
    """Con «Nuovo» l'utente si assegnava dopo i controlli: il limite di 24 ore al giorno non si controllava e una
    persona poteva registrarne di più."""
    utenti, sito, home, _ = scena
    _riga(utenti["bea"], sito, "20")
    client.force_login(utenti["bea"])
    r = client.post("/timesheet/ore/nuovo/", {"data": LUNEDI.isoformat(), "ore": "6", "progetto": sito.pk, "fatturabile": "on"})
    assert r.status_code == 200 and "superano 24" in r.content.decode()
    assert RigaOre.objects.count() == 1


def test_settimana_errori(client, scena):
    utenti, sito, home, _ = scena
    client.force_login(utenti["ada"])
    r = client.post("/timesheet/settimana/", {"data": LUNEDI.isoformat(), f"ore_{home.pk}_{LUNEDI.isoformat()}": "30"})
    assert r.status_code == 200 and not RigaOre.objects.exists()


def test_viste(client, scena):
    utenti, sito, _, _ = scena
    _riga(utenti["ada"], sito, "2")
    client.force_login(utenti["ada"])
    for url in ("/timesheet/ore/grafico/?misura=sum:ore", "/timesheet/ore/calendario/?mese=2026-10",
                "/timesheet/ore/?g=progetto", "/timesheet/ore/esporta/?formato=csv"):
        assert client.get(url).status_code == 200, url


def _riga_mia(utente):
    from core.models import Azienda
    from progetti.models import Progetto
    azienda = Azienda.objects.get(pk=1)
    progetto = Progetto.objects.create(azienda=azienda, nome="Crono", responsabile=utente)
    return RigaOre.objects.create(azienda=azienda, progetto=progetto, utente=utente, ore=2)


def test_ore_approvate_non_si_modificano(client, superuser):
    riga = _riga_mia(superuser)
    client.post("/timesheet/ore/azione/approva/", {"pk": [riga.pk]})
    riga.refresh_from_db()
    assert riga.approvata and riga.approvata_da == superuser
    assert client.post(f"/timesheet/ore/{riga.pk}/modifica/", {"ore": "9"}).status_code in (403, 404)
    riga.refresh_from_db()
    assert riga.ore == 2
    client.post("/timesheet/ore/azione/riapri/", {"pk": [riga.pk]})
    riga.refresh_from_db()
    assert not riga.approvata


def test_solo_chi_ha_il_permesso_approva(client, db):
    from django.contrib.auth.models import Permission, User
    utente = User.objects.create_user("semplice", "s@example.com", "x")
    utente.user_permissions.add(*Permission.objects.filter(content_type__app_label="timesheet", codename__in=["view_rigaore", "change_rigaore"]),
                                Permission.objects.get(codename="vedi_tutti_progetti"))
    client.force_login(User.objects.get(pk=utente.pk))
    riga = _riga_mia(utente)
    assert client.post("/timesheet/ore/azione/approva/", {"pk": [riga.pk]}).status_code == 403
    riga.refresh_from_db()
    assert not riga.approvata


def test_cronometro_avvia_ferma_e_arrotonda(client, superuser):
    from datetime import timedelta

    from django.utils import timezone

    from timesheet.models import Cronometro
    from core.models import Azienda
    from progetti.models import Progetto
    progetto = Progetto.objects.create(azienda=Azienda.objects.get(pk=1), nome="Crono")
    client.post("/timesheet/cronometro/avvia/", {"progetto": progetto.pk, "descrizione": "Riunione"})
    crono = Cronometro.objects.get(utente=superuser)
    assert b"data-cronometro-da" in client.get("/timesheet/ore/").content
    Cronometro.objects.filter(pk=crono.pk).update(avviato=timezone.now() - timedelta(minutes=20))
    client.post("/timesheet/cronometro/ferma/")
    riga = RigaOre.objects.get(progetto=progetto)
    assert riga.ore == Decimal("0.50") and riga.descrizione == "Riunione" and not Cronometro.objects.exists()


def test_settimana_non_tocca_le_ore_approvate(client, superuser):
    from django.utils import timezone

    from core.models import Azienda
    from progetti.models import Compito, FaseCompito, Progetto
    azienda = Azienda.objects.get(pk=1)
    progetto = Progetto.objects.create(azienda=azienda, nome="Sett")
    fase = FaseCompito.objects.first() or FaseCompito.objects.create(nome="Da fare")
    compito = Compito.objects.create(azienda=azienda, progetto=progetto, titolo="C", fase=fase)
    compito.assegnatari.add(superuser)
    oggi = timezone.localdate()
    riga = RigaOre.objects.create(azienda=azienda, progetto=progetto, compito=compito, utente=superuser, ore=3, data=oggi, approvata=True)
    assert b"disabled" in client.get(f"/timesheet/settimana/?data={oggi.isoformat()}").content
    client.post("/timesheet/settimana/", {"data": oggi.isoformat(), f"ore_{compito.pk}_{oggi.isoformat()}": "8"})
    riga.refresh_from_db()
    assert riga.ore == 3


def test_le_ore_si_registrano_anche_sui_compiti_assegnati_fuori_dai_propri_progetti(client, scena):
    """Assegnata a un compito di un progetto di cui non è membro, la persona lo vedeva ma non poteva registrarci ore:
    il cronometro dava 404, il compito non era in Settimana né nel form, e le sue righe sparivano dalla lista."""
    utenti, sito, home, altro = scena
    lavoro = Compito.objects.create(azienda=altro.azienda, progetto=altro, titolo="Traduzione")
    lavoro.assegnatari.add(utenti["bea"])
    client.force_login(utenti["bea"])
    righe = client.get("/timesheet/settimana/", {"data": LUNEDI.isoformat()}).context["righe"]
    assert "Traduzione" in [r["compito"].titolo for r in righe]
    assert altro in client.get("/timesheet/ore/nuovo/").context["form"].fields["progetto"].queryset
    r = client.post("/timesheet/cronometro/avvia/", {"progetto": altro.pk, "compito": lavoro.pk})
    assert r.status_code == 302
    from timesheet.models import Cronometro
    assert Cronometro.objects.get(utente=utenti["bea"]).compito == lavoro
    _riga(utenti["bea"], altro, "1", compito=lavoro)
    assert any(o.compito == lavoro for o, _ in client.get("/timesheet/ore/").context["righe"])
    segreto = Compito.objects.create(azienda=altro.azienda, progetto=altro, titolo="Non mio")      # gli altri compiti no
    assert client.post("/timesheet/cronometro/avvia/", {"progetto": altro.pk, "compito": segreto.pk}).status_code == 404


def test_registra_ore_e_cronometro_solo_dove_si_puo_e_ada_legge_lo_stato(client, scena):
    """«Registra ore» compariva anche a chi non registra (403) e il cronometro anche nei progetti sospesi o chiusi
    (404). Ada non leggeva se una riga è approvata o fatturata."""
    utenti, sito, home, _ = scena
    lettore = User.objects.create_user("lettore", "l@example.com", "x")
    lettore.user_permissions.add(*Permission.objects.filter(codename__in=["view_rigaore", "view_compito", "view_progetto"]))
    sito.membri.add(lettore)
    client.force_login(User.objects.get(pk=lettore.pk))
    assert "Registra ore" not in client.get(f"/progetti/compiti/{home.pk}/").content.decode()
    Progetto.objects.filter(pk=sito.pk).update(stato="sospeso")
    client.force_login(utenti["ada"])
    assert "Avvia il cronometro" not in client.get(f"/progetti/compiti/{home.pk}/").content.decode()
    from core.viste import interroga
    vista = interroga.vista_per_nome("timesheet.ore", interroga.richiesta_di(utenti["ada"]))
    assert {"approvata", "bloccata"} <= {f.name for f in interroga.campi_leggibili(vista)}


def test_il_promemoria_delle_ore_salta_festivita_e_ferie(scena):
    """Il promemoria del riepilogo saltava solo sabato e domenica: il lunedì dopo Natale ricordava il 25 dicembre, e al
    rientro dalle ferie segnalava un giorno senza ore."""
    from timesheet import riepilogo
    from core.viste.interroga import richiesta_di
    utenti, sito, home, _ = scena
    ada = utenti["ada"]
    for giorno in (datetime.date(2026, 12, 10), datetime.date(2026, 12, 24)):
        _riga(ada, sito, "4", data=giorno)
    lunedi = datetime.date(2026, 12, 28)                     # il 25 è venerdì (Natale), il 26 sabato
    voce, = riepilogo.voci(richiesta_di(ada), lunedi, lunedi)
    assert voce["numero"] == 0                               # ieri lavorativo = giovedì 24, con ore
    from django.apps import apps
    if apps.is_installed("personale"):
        from personale.models import Assenza, Dipendente, TipoAssenza
        RigaOre.objects.filter(data=datetime.date(2026, 12, 24)).delete()
        dip = Dipendente.objects.create(azienda=sito.azienda, nome="Ada", cognome="Rossi", utente=ada)
        ferie = TipoAssenza.objects.create(nome="Ferie")
        Assenza.objects.create(azienda=sito.azienda, dipendente=dip, tipo=ferie, dal=datetime.date(2026, 12, 21),
                               al=datetime.date(2026, 12, 24),
                               stato=Assenza.APPROVATA)
        voce, = riepilogo.voci(richiesta_di(ada), lunedi, lunedi)
        assert voce["numero"] == 0                           # in ferie: niente promemoria


def test_il_promemoria_delle_ore_conta_lo_smart_working(scena):
    """Un giorno di smart working (un tipo di assenza che «È lavoro») è un giorno in cui le ore si registrano: il
    promemoria lo saltava come un giorno di ferie."""
    from django.apps import apps
    if not apps.is_installed("personale"):
        pytest.skip("serve Personale")
    from personale.models import Assenza, Dipendente, TipoAssenza
    from timesheet import riepilogo
    from core.viste.interroga import richiesta_di
    utenti, sito, _, _ = scena
    ada = utenti["ada"]
    _riga(ada, sito, "4", data=datetime.date(2026, 12, 10))
    dip = Dipendente.objects.create(azienda=sito.azienda, nome="Ada", cognome="Rossi", utente=ada)
    smart = TipoAssenza.objects.create(nome="Smart working prova", lavoro=True)
    Assenza.objects.create(azienda=sito.azienda, dipendente=dip, tipo=smart, dal=datetime.date(2026, 12, 24),
                           al=datetime.date(2026, 12, 24), stato=Assenza.APPROVATA)
    lunedi = datetime.date(2026, 12, 28)                     # ieri lavorativo = giovedì 24, in smart working
    voce, = riepilogo.voci(richiesta_di(ada), lunedi, lunedi)
    assert voce["numero"] == 1


def test_niente_ore_su_un_compito_con_sottocompiti(client, scena):
    """Le ore registrate su un compito padre non scalavano le stime dei sottocompiti, e Capacità non le contava: il
    piano restava più lungo del vero. Ora si registrano sui sottocompiti, in ogni modo: form (anche di Ada),
    Settimana, cronometro."""
    from timesheet.models import Cronometro
    utenti, sito, home, _ = scena
    header = Compito.objects.create(azienda=sito.azienda, progetto=sito, titolo="Header", padre=home)
    header.assegnatari.add(utenti["ada"])
    with pytest.raises(ValidationError) as e:
        RigaOre(azienda=sito.azienda, utente=utenti["ada"], progetto=sito, compito=home, ore=Decimal(1), data=LUNEDI).full_clean()
    assert e.value.message_dict["compito"] == ["«Home» ha dei sottocompiti: registra le ore su uno di quelli."]
    client.force_login(utenti["ada"])
    scelte = client.get("/timesheet/ore/nuovo/").context["form"].fields["compito"].queryset
    assert header in scelte and home not in scelte
    r = client.post("/timesheet/ore/nuovo/", {"data": LUNEDI.isoformat(), "ore": "1", "progetto": sito.pk, "compito": home.pk})
    assert r.status_code == 200 and not RigaOre.objects.exists()
    righe = client.get("/timesheet/settimana/", {"data": LUNEDI.isoformat()}).context["righe"]
    assert [r["compito"].titolo for r in righe] == ["Header"]
    client.post("/timesheet/settimana/", {"data": LUNEDI.isoformat(), f"ore_{home.pk}_{LUNEDI.isoformat()}": "2"})
    assert not RigaOre.objects.exists()
    r = client.post("/timesheet/cronometro/avvia/", {"progetto": sito.pk, "compito": home.pk}, follow=True)
    assert not Cronometro.objects.exists() and "ha dei sottocompiti" in r.content.decode()
    html = client.get(f"/progetti/compiti/{home.pk}/").content.decode()
    assert "Avvia il cronometro" not in html and "Registra ore" not in html and "si registrano sui sottocompiti" in html


def test_le_ore_gia_registrate_su_un_compito_padre_restano_modificabili(client, scena):
    """Le righe di prima restano dove sono e si possono correggere; spostarci altre righe no. Dal ticket il cronometro
    parte lo stesso: le ore restano sul ticket e sul progetto, senza il compito."""
    from timesheet.models import Cronometro
    utenti, sito, home, _ = scena
    vecchia = _riga(utenti["ada"], sito, "2", compito=home)
    altra = _riga(utenti["ada"], sito, "1")
    Compito.objects.create(azienda=sito.azienda, progetto=sito, titolo="Header", padre=home)
    vecchia.ore = Decimal("3")
    vecchia.full_clean()
    client.force_login(utenti["ada"])
    dati = {"data": LUNEDI.isoformat(), "ore": "2.5", "progetto": sito.pk, "compito": home.pk, "fatturabile": "on"}
    assert client.post(f"/timesheet/ore/{vecchia.pk}/modifica/", dati).status_code == 302
    vecchia.refresh_from_db()
    assert vecchia.ore == Decimal("2.5")
    altra.compito = home
    with pytest.raises(ValidationError):
        altra.full_clean()
    righe = client.get("/timesheet/settimana/", {"data": LUNEDI.isoformat()}).context["righe"]
    (cella,) = [c for c in righe[0]["celle"] if c["giorno"] == LUNEDI]
    assert righe[0]["compito"] == home and cella["chiusa"]
    client.post("/timesheet/cronometro/avvia/", {"progetto": sito.pk, "compito": home.pk, "ticket": "7"})
    crono = Cronometro.objects.get(utente=utenti["ada"])
    assert crono.compito is None and crono.ticket_id_origine == 7
