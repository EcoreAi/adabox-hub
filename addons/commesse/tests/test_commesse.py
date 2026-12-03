"""Dalle ore alla fattura: tariffe, monte ore, blocco delle ore, redditività."""
import datetime
from decimal import Decimal as D
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.management import call_command

import fiscale
import helpdesk
import prodotti
from assistenza.models import Contratto, DatiTicket, PoliticaSLA, Supporto
from commesse import operazioni
from commesse.models import Condizioni, CostoOrario, FatturaProgetto, OreFatturate, OreTicket, Tappa, TariffaPersona
from contatti.models import Contatto
from core import parametri
from core.models import Azienda
from fatturazione import operazioni as fatture
from fatturazione.models import Fattura
from helpdesk.models import Ticket
from progetti.models import Compito, FaseCompito, Progetto
from timesheet.models import RigaOre

GIORNO = datetime.date(2026, 6, 1)


@pytest.fixture
def scena(db):
    for app in (fiscale, prodotti, helpdesk):
        call_command("loaddata", str(Path(app.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    azienda = Azienda.objects.get(pk=1)
    cliente = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", partita_iva="12345678903", cliente=True,
                                      indirizzo="Via Po 2", cap="20100", citta="Milano", provincia="MI")
    capo = User.objects.create_user("capo", "capo@example.com", "x")
    anna = User.objects.create_user("anna", "anna@example.com", "x", first_name="Anna", last_name="Neri")
    luca = User.objects.create_user("luca", "luca@example.com", "x")
    progetto = Progetto.objects.create(azienda=azienda, nome="Portale", cliente=cliente, responsabile=capo)
    condizioni = operazioni.condizioni_di(progetto)
    condizioni.tariffa = D(50)
    condizioni.save()
    TariffaPersona.objects.create(condizioni=condizioni, utente=anna, tariffa=D(80))
    return {"azienda": azienda, "cliente": cliente, "progetto": progetto, "condizioni": condizioni, "anna": anna, "luca": luca, "capo": capo}


def _ore(s, utente, ore, **extra):
    return RigaOre.objects.create(azienda=s["azienda"], progetto=s["progetto"], utente=utente, ore=D(ore), data=GIORNO, **extra)


def _ticket(s):
    t = Ticket.objects.create(azienda=s["azienda"], oggetto="Errore", contatto=s["cliente"])
    DatiTicket.objects.update_or_create(ticket=t, defaults={"progetto": s["progetto"]})
    return t


def test_tariffa_personale_o_del_progetto(scena):
    _ore(scena, scena["anna"], 2)
    _ore(scena, scena["luca"], 3)
    voci = operazioni.da_fatturare(scena["progetto"])
    assert [(v["tariffa"], v["importo"]) for v in voci] == [(D(80), D(160)), (D(50), D(150))]


def test_fattura_raggruppa_blocca_e_non_rifattura(scena, client):
    compito_fase = FaseCompito.objects.first() or FaseCompito.objects.create(nome="Da fare")
    compito = Compito.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], titolo="Login", fase=compito_fase)
    a = _ore(scena, scena["anna"], 2, compito=compito)
    b = _ore(scena, scena["anna"], 1, compito=compito)
    _ore(scena, scena["luca"], 1, fatturabile=False)
    f = operazioni.fattura_ore(scena["progetto"])
    riga = f.righe.get()
    assert riga.quantita == 3 and riga.prezzo == D(80) and "Login" in riga.descrizione and "Anna Neri" in riga.descrizione
    assert f.imponibile == D(240) and f.totale == D("292.80") and f.stato == Fattura.BOZZA
    a.refresh_from_db(); b.refresh_from_db()
    assert a.bloccata and b.bloccata and not a.modificabile
    assert operazioni.da_fatturare(scena["progetto"]) == []
    with pytest.raises(ValidationError, match="Non ci sono"):
        operazioni.fattura_ore(scena["progetto"])


def test_righe_scelte_e_tariffa_mancante(scena):
    a = _ore(scena, scena["anna"], 2)
    b = _ore(scena, scena["luca"], 1)
    f = operazioni.fattura_ore(scena["progetto"], [a.pk])
    b.refresh_from_db()
    assert f.imponibile == D(160) and not b.bloccata
    Condizioni.objects.filter(pk=scena["condizioni"].pk).update(tariffa=0)
    with pytest.raises(ValidationError, match="Manca la tariffa"):
        operazioni.fattura_ore(scena["progetto"])


@pytest.mark.parametrize("come", ["annulla", "elimina", "storna"])
def test_ore_tornano_da_fatturare(scena, come):
    riga = _ore(scena, scena["anna"], 2)
    f = operazioni.fattura_ore(scena["progetto"])
    if come == "annulla":
        f.stato = Fattura.ANNULLATA
        f.save(update_fields=["stato"])
    elif come == "elimina":
        f.delete()
    else:
        fatture.emetti(f)
        nota = fatture.nota_di_credito(f)
        riga.refresh_from_db()
        assert riga.bloccata                                      # la nota in bozza non libera ancora
        fatture.emetti(nota)
    riga.refresh_from_db()
    assert not riga.bloccata and not OreFatturate.objects.exists() and len(operazioni.da_fatturare(scena["progetto"])) == 1


def test_solo_ore_approvate_se_richiesto(scena):
    riga = _ore(scena, scena["anna"], 2)
    parametri.scrivi("commesse.solo_approvate", True, scena["azienda"])
    assert operazioni.da_fatturare(scena["progetto"]) == []
    RigaOre.objects.filter(pk=riga.pk).update(approvata=True)
    assert len(operazioni.da_fatturare(scena["progetto"])) == 1


def test_a_corpo_e_non_fatturabile(scena):
    _ore(scena, scena["anna"], 2)
    scena["condizioni"].tipo, scena["condizioni"].importo_corpo = Condizioni.CORPO, D(5000)
    scena["condizioni"].save()
    assert operazioni.da_fatturare(scena["progetto"]) == []
    f = operazioni.fattura_corpo(scena["progetto"])
    assert f.imponibile == D(5000) and FatturaProgetto.objects.get().progetto == scena["progetto"]


def test_redditivita_con_storia_dei_costi(scena):
    CostoOrario.objects.create(azienda=scena["azienda"], utente=scena["anna"], costo=D(20), dal=datetime.date(2026, 1, 1))
    CostoOrario.objects.create(azienda=scena["azienda"], utente=scena["anna"], costo=D(30), dal=datetime.date(2026, 7, 1))
    _ore(scena, scena["anna"], 10)
    RigaOre.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], utente=scena["anna"], ore=D(2), data=datetime.date(2026, 8, 1), fatturabile=False)
    fatture.emetti(operazioni.fattura_ore(scena["progetto"]))
    r = operazioni.redditivita(scena["progetto"])
    assert r["ore"] == 12 and r["costo"] == D(260) and r["fatturato"] == D(800) and r["in_attesa"] == 0
    assert r["margine"] == D(540) and r["percentuale"] == 67
    _ore(scena, scena["anna"], 1)
    assert operazioni.redditivita(scena["progetto"])["in_attesa"] == D(80)


def test_nota_di_credito_toglie_i_ricavi(scena):
    _ore(scena, scena["anna"], 10)
    f = fatture.emetti(operazioni.fattura_ore(scena["progetto"]))
    fatture.emetti(fatture.nota_di_credito(f))
    r = operazioni.redditivita(scena["progetto"])
    assert r["fatturato"] == 0 and r["in_attesa"] == D(800)


def _contratto(s, ore):
    return Contratto.objects.create(azienda=s["azienda"], nome="Base", cliente=s["cliente"], ore_incluse=D(ore),
                                    politica=PoliticaSLA.objects.create(nome=f"P{ore}"), inizio=datetime.date(2026, 1, 1))


def test_monte_ore_non_fattura_il_compreso_e_fattura_il_resto(scena):
    contratto = _contratto(scena, 5)
    t = _ticket(scena)
    operazioni.registra_su_ticket(t, scena["anna"], D(3), data=GIORNO)
    assert operazioni.da_fatturare(scena["progetto"]) == []
    seconda = operazioni.registra_su_ticket(t, scena["anna"], D(4), data=GIORNO)
    m = operazioni.monte_ore(contratto)
    assert m["usate"] == 7 and m["oltre"] == 2 and m["livello"] == "oltre"
    voci = operazioni.da_fatturare(scena["progetto"])
    assert [(v["riga"].pk, v["ore"], v["importo"]) for v in voci] == [(seconda.pk, D(2), D(160))]
    f = operazioni.fattura_ore(scena["progetto"])
    assert f.imponibile == D(160) and OreFatturate.objects.get().ore == 2


def test_le_ore_non_fatturabili_non_consumano_il_monte(scena):
    """Le ore che non si fanno pagare non tolgono copertura a quelle che si fanno pagare, e non fanno partire avvisi."""
    contratto = _contratto(scena, 5)
    Supporto.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], contratto=contratto)
    t = _ticket(scena)
    regalate = _ore(scena, scena["anna"], 4, fatturabile=False)
    operazioni.ore_da_cronometro(None, regalate, ticket_id=t.pk)
    assert OreTicket.objects.get(riga=regalate).contratto == contratto
    assert not [m for m in mail.outbox if "Monte ore" in m.subject]
    pagate = operazioni.registra_su_ticket(t, scena["anna"], D(4), data=GIORNO)
    m = operazioni.monte_ore(contratto)
    assert m["usate"] == 4 and m["residue"] == 1 and m["oltre"] == 0 and m["percentuale"] == 80
    assert operazioni.ore_coperte(contratto) == {pagate.pk: D(4)}
    assert operazioni.da_fatturare(scena["progetto"]) == []


def test_il_ticket_dice_quali_ore_restano_fuori_dal_monte(client, superuser, scena):
    _contratto(scena, 5)
    t = _ticket(scena)
    regalate = _ore(scena, scena["anna"], 1, fatturabile=False, descrizione="Cortesia")
    operazioni.ore_da_cronometro(None, regalate, ticket_id=t.pk)
    operazioni.registra_su_ticket(t, scena["anna"], D(2), descrizione="Analisi", data=GIORNO)
    html = client.get(f"/helpdesk/ticket/{t.pk}/").content.decode()
    assert html.count("non fatturabile, fuori dal monte") == 1


def test_una_riga_retrodatata_non_toglie_copertura_alle_righe_gia_calcolate(scena):
    """Il monte si consuma nell'ordine di registrazione: una riga con una data precedente arriva per ultima, e il
    totale fatturato resta le ore lavorate meno quelle del monte anche dopo una fattura."""
    _contratto(scena, 10)
    t = _ticket(scena)
    operazioni.registra_su_ticket(t, scena["anna"], D(8), data=GIORNO)
    operazioni.registra_su_ticket(t, scena["anna"], D(5), data=GIORNO + datetime.timedelta(days=1))
    fatture.emetti(operazioni.fattura_ore(scena["progetto"]))
    assert sum(o.ore for o in OreFatturate.objects.all()) == 3
    retrodatata = operazioni.registra_su_ticket(t, scena["anna"], D(3), data=GIORNO - datetime.timedelta(days=1))
    assert [(v["riga"].pk, v["ore"]) for v in operazioni.da_fatturare(scena["progetto"])] == [(retrodatata.pk, D(3))]
    fatture.emetti(operazioni.fattura_ore(scena["progetto"]))
    assert sum(o.ore for o in OreFatturate.objects.all()) == 6                 # 16 ore lavorate, 10 nel monte


def test_avviso_monte_una_volta_per_soglia(scena):
    contratto = _contratto(scena, 10)
    Supporto.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], contratto=contratto)
    t = _ticket(scena)
    operazioni.registra_su_ticket(t, scena["anna"], D(7), data=GIORNO)
    assert not [m for m in mail.outbox if "Monte ore" in m.subject]
    operazioni.registra_su_ticket(t, scena["anna"], D(1), data=GIORNO)
    operazioni.registra_su_ticket(t, scena["anna"], D("0.5"), data=GIORNO)
    avvisi = [m for m in mail.outbox if "Monte ore" in m.subject]
    assert len(avvisi) == 1 and "80%" in avvisi[0].subject and avvisi[0].to == ["capo@example.com"]
    operazioni.registra_su_ticket(t, scena["anna"], D(2), data=GIORNO)
    assert len([m for m in mail.outbox if "Monte ore" in m.subject]) == 2


def test_ticket_senza_progetto(scena):
    t = Ticket.objects.create(azienda=scena["azienda"], oggetto="Senza")
    with pytest.raises(ValidationError, match="progetto"):
        operazioni.registra_su_ticket(t, scena["anna"], D(1))


def test_pagine(client, superuser, scena):
    t = _ticket(scena)
    _ore(scena, scena["anna"], 2)
    assert client.get(f"/helpdesk/ticket/{t.pk}/").status_code == 200
    r = client.post(f"/commesse/ticket/{t.pk}/ore/", {"ore": "1,5", "descrizione": "Analisi"})
    assert r.status_code == 302 and OreTicket.objects.get().riga.ore == D("1.5")
    assert b"Portale" in client.get("/commesse/da-fatturare/").content
    pagina = client.get(f"/commesse/progetto/{scena['progetto'].pk}/fattura-ore/").content.decode()
    assert "data-ore-form" in pagina
    html = client.get(f"/progetti/progetti/{scena['progetto'].pk}/").content.decode()
    assert "Redditività" in html and "Fattura le ore" in html
    prima = RigaOre.objects.filter(progetto=scena["progetto"]).order_by("pk").first()
    r = client.post(f"/commesse/progetto/{scena['progetto'].pk}/fattura-ore/", {"riga": [prima.pk]})
    f = Fattura.objects.get()
    assert r.url == f"/fatturazione/fatture/{f.pk}/" and f.imponibile == D(160)
    assert client.get(f"/assistenza/contratti/{_contratto(scena, 8).pk}/").status_code == 200


def test_fatture_di_un_altra_azienda_non_si_collegano(client, superuser, scena):
    altra = Azienda.objects.create(nome="Zeta")
    cliente = Contatto.objects.create(azienda=altra, nome="X")
    estranea = Fattura.objects.create(azienda=altra, cliente=cliente)
    r = client.post(f"/commesse/progetto/{scena['progetto'].pk}/collega/", {"fattura": estranea.pk})
    assert r.status_code == 404 and not FatturaProgetto.objects.exists()


def _con_permessi(s, *codici, nome="lettore"):
    from django.contrib.auth.models import Permission
    from progetti.models import Progetto
    u = User.objects.create_user(nome, f"{nome}@x.it", "x")
    perms = Permission.objects.filter(content_type__app_label__in=["commesse", "progetti", "fatturazione", "timesheet"],
                                      codename__in=codici)
    u.user_permissions.add(*perms)
    u.profilo.aziende.set([s["azienda"]])
    Progetto.objects.filter(pk=s["progetto"].pk).first().membri.add(u)
    return User.objects.get(pk=u.pk)


def test_chi_legge_soltanto_non_crea_condizioni_e_non_vede_i_costi_dei_colleghi(client, scena):
    """Aprire scheda del progetto, Portafoglio o «Condizioni» creava le condizioni anche a chi ha solo la lettura, e la
    tabella della redditività mostrava a tutti il costo di ogni persona (dividendo per le ore, il costo orario). Ora
    leggere non scrive, e il costo per persona lo vede chi vede i costi orari."""
    from progetti.models import Progetto
    nuovo = Progetto.objects.create(azienda=scena["azienda"], nome="Nuovo", cliente=scena["cliente"])
    CostoOrario.objects.create(azienda=scena["azienda"], utente=scena["anna"], costo=D(30), dal=datetime.date(2026, 1, 1))
    _ore(scena, scena["anna"], 4)
    lettore = _con_permessi(scena, "view_condizioni", "view_progetto", "view_rigaore")
    Progetto.objects.get(pk=nuovo.pk).membri.add(lettore)
    client.force_login(lettore)
    client.get(f"/progetti/progetti/{nuovo.pk}/")
    client.get("/commesse/portafoglio/")
    client.get(f"/commesse/progetto/{nuovo.pk}/condizioni/")
    assert not Condizioni.objects.filter(progetto=nuovo).exists()
    html = client.get(f"/progetti/progetti/{scena['progetto'].pk}/").content.decode()
    assert "Redditività" in html and '<th class="num">Costo</th>' not in html    # niente costo per persona
    assert "Fattura</a>" not in client.get("/commesse/da-fatturare/").content.decode()
    capo = _con_permessi(scena, "view_condizioni", "view_progetto", "view_rigaore", "view_costoorario", nome="capo2")
    client.force_login(capo)
    assert '<th class="num">Costo</th>' in client.get(f"/progetti/progetti/{scena['progetto'].pk}/").content.decode()


def test_collegare_una_fattura_e_completare_una_tappa_si_controllano_sul_server(client, superuser, scena):
    """«Collega al progetto» accettava qualunque fattura dell'azienda (di un altro cliente, in bozza, una nota di credito,
    o già su un altro progetto, che spostava senza dirlo); «Completata: fattura» non guardava se il progetto si vede."""
    from progetti.models import Progetto
    altro = Contatto.objects.create(azienda=scena["azienda"], nome="Bianchi", cliente=True)
    di_altri = Fattura.objects.create(azienda=scena["azienda"], cliente=altro)
    Fattura.objects.filter(pk=di_altri.pk).update(stato=Fattura.EMESSA)
    bozza = Fattura.objects.create(azienda=scena["azienda"], cliente=scena["cliente"])
    url = f"/commesse/progetto/{scena['progetto'].pk}/collega/"
    for f in (di_altri, bozza):
        client.post(url, {"fattura": f.pk})
    assert not FatturaProgetto.objects.exists()
    giusta = Fattura.objects.create(azienda=scena["azienda"], cliente=scena["cliente"])
    Fattura.objects.filter(pk=giusta.pk).update(stato=Fattura.EMESSA)
    secondo = Progetto.objects.create(azienda=scena["azienda"], nome="Secondo", cliente=scena["cliente"])
    FatturaProgetto.objects.create(fattura=giusta, progetto=secondo)
    client.post(url, {"fattura": giusta.pk})
    assert FatturaProgetto.objects.get(fattura=giusta).progetto == secondo           # non si sposta in silenzio
    c = scena["condizioni"]
    c.tipo, c.importo_corpo = Condizioni.TAPPE, D(1000)
    c.save()
    tappa = Tappa.objects.create(condizioni=c, nome="Analisi", percentuale=D(50))
    estraneo = _con_permessi(scena, "add_fattura", "view_condizioni", nome="estraneo")
    Progetto.objects.get(pk=scena["progetto"].pk).membri.remove(estraneo)
    client.force_login(estraneo)
    assert client.post(f"/commesse/tappa/{tappa.pk}/completa/").status_code == 404
    assert not Fattura.objects.filter(tappe=tappa).exists()


def test_sola_lettura_non_vede_i_costi_orari(db):
    """Il gruppo «Sola lettura» lo costruiva il kernel con tutti i permessi di vista del modulo, anche quello dei costi
    orari che il modulo dà solo al Responsabile: «Sola lettura» vedeva i costi, «Lavoro» no. Ora il modulo lo dichiara."""
    from django.contrib.auth.models import Group

    import commesse
    from core import ruoli
    from core.registry import manifest, modules
    from core.registry.groups import crea_gruppi
    crea_gruppi(manifest.leggi(Path(commesse.__file__).parent))
    m = modules.manifests_attivi()["commesse"]
    assert not Group.objects.get(name="Commesse / Lettura").permissions.filter(codename="view_costoorario").exists()
    assert ruoli.gruppi_per_livello(m, ruoli.LETTURA) == {"Commesse / Lettura"}
    assert "commesse.view_costoorario" not in m.groups["Commesse / Lettura"]
    assert "commesse.view_condizioni" in m.groups["Commesse / Lettura"]
    assert "commesse.add_oreticket" not in m.groups["Commesse / Utente"]         # non serviva: le ore le registra il Timesheet


def test_l_avviso_sul_monte_ore_arriva_anche_con_il_contratto_del_cliente(scena):
    """I destinatari si cercavano solo tra i supporti con il contratto scritto: con «Contratto» vuoto (vale quello del
    cliente) le ore si scalavano ma l'email non partiva. E la soglia si segnava come avvisata anche senza destinatari,
    quindi l'avviso non arrivava più nemmeno dopo."""
    contratto = _contratto(scena, 10)
    t = _ticket(scena)
    operazioni.registra_su_ticket(t, scena["anna"], D(8), data=GIORNO)            # 80%, ancora nessun supporto
    contratto.refresh_from_db()
    assert contratto.monte_avvisato == 0 and not [m for m in mail.outbox if "Monte ore" in m.subject]
    Supporto.objects.create(azienda=scena["azienda"], progetto=scena["progetto"])   # «Contratto» vuoto
    operazioni.registra_su_ticket(t, scena["anna"], D("0.5"), data=GIORNO)
    avvisi = [m for m in mail.outbox if "Monte ore" in m.subject]
    assert len(avvisi) == 1 and avvisi[0].to == ["capo@example.com"]


def test_il_cronometro_del_ticket_passa_il_compito(client, superuser, scena):
    """«Registra» metteva le ore sul compito del ticket, il cronometro no: le ore prese col cronometro restavano senza
    compito e non contavano nella sezione «Ore» del compito né nel piano di Capacità."""
    import progetti
    from progetti.models import Compito
    call_command("loaddata", str(Path(progetti.__file__).parent / "data" / "fasi.json"), verbosity=0)
    t = _ticket(scena)
    compito = Compito.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], titolo="Errore sul login")
    DatiTicket.objects.filter(ticket=t).update(compito=compito)
    html = client.get(f"/helpdesk/ticket/{t.pk}/").content.decode()
    assert f'name="compito" value="{compito.pk}"' in html


def test_il_portafoglio_dice_quando_taglia(client, superuser, scena, monkeypatch):
    """Il Portafoglio si fermava a 150 progetti senza dirlo, e anche i totali in alto contavano solo quelli."""
    from commesse import pagine
    from progetti.models import Progetto
    monkeypatch.setattr(pagine, "PORTAFOGLIO_MASSIMO", 1)
    Progetto.objects.create(azienda=scena["azienda"], nome="Zeta", cliente=scena["cliente"])
    html = client.get("/commesse/portafoglio/").content.decode()
    assert "mostra i primi 1 progetti" in html
    monkeypatch.setattr(pagine, "PORTAFOGLIO_MASSIMO", 150)
    assert "mostra i primi" not in client.get("/commesse/portafoglio/").content.decode()


def test_le_ore_sul_ticket_di_un_compito_padre_restano_sul_ticket(scena):
    """Con le ore vietate sui compiti padre, «Registra» del ticket le rifiutava se il compito del ticket ha dei
    sottocompiti (dalla scheda del ticket non si sceglie un sottocompito): vanno sul ticket e sul progetto, come il cronometro."""
    import progetti
    call_command("loaddata", str(Path(progetti.__file__).parent / "data" / "fasi.json"), verbosity=0)
    t = _ticket(scena)
    padre = Compito.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], titolo="Login")
    Compito.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], titolo="Password dimenticata", padre=padre)
    DatiTicket.objects.filter(ticket=t).update(compito=padre)
    riga = operazioni.registra_su_ticket(t, scena["anna"], D(2), data=GIORNO)
    assert riga.compito_id is None and riga.progetto == scena["progetto"]
    assert OreTicket.objects.get(riga=riga).ticket == t


def test_un_contratto_scaduto_nel_supporto_non_consuma_il_suo_monte(scena):
    """Il contratto scritto nel supporto vale solo nel suo periodo: scaduto, le ore vanno sul contratto valido del
    cliente, e l'avviso del monte arriva anche a chi ha quel supporto."""
    scaduto = Contratto.objects.create(azienda=scena["azienda"], nome="Base 2024", cliente=scena["cliente"],
                                       ore_incluse=D(20), politica=PoliticaSLA.objects.create(nome="P2024"),
                                       inizio=datetime.date(2024, 1, 1), fine=datetime.date(2024, 12, 31))
    in_corso = _contratto(scena, 10)
    Supporto.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], contratto=scaduto)
    t = _ticket(scena)
    operazioni.registra_su_ticket(t, scena["anna"], D(8), data=GIORNO)
    assert OreTicket.objects.get().contratto == in_corso
    assert operazioni.monte_ore(scaduto)["usate"] == 0 and operazioni.monte_ore(in_corso)["usate"] == 8
    avvisi = [m for m in mail.outbox if "Monte ore" in m.subject]
    assert len(avvisi) == 1 and avvisi[0].to == ["capo@example.com"]


def test_le_ore_di_un_giorno_passato_vanno_sul_contratto_di_quel_giorno(scena):
    """Il contratto delle ore è quello valido nel giorno delle ore, non quello di oggi."""
    vecchio = Contratto.objects.create(azienda=scena["azienda"], nome="Base 2025", cliente=scena["cliente"],
                                       ore_incluse=D(20), politica=PoliticaSLA.objects.create(nome="P2025"),
                                       inizio=datetime.date(2025, 1, 1), fine=datetime.date(2025, 12, 31))
    in_corso = _contratto(scena, 10)                                           # dal 2026-01-01
    t = _ticket(scena)
    passata = operazioni.registra_su_ticket(t, scena["anna"], D(3), data=datetime.date(2025, 12, 15))
    recente = operazioni.registra_su_ticket(t, scena["anna"], D(2), data=GIORNO)
    assert OreTicket.objects.get(riga=passata).contratto == vecchio
    assert OreTicket.objects.get(riga=recente).contratto == in_corso
