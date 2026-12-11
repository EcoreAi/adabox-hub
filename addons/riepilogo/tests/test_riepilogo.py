"""Riepilogo giornaliero: si apre da solo all'accesso, dice solo ciò che l'utente vede, e un modulo rotto non lo ferma."""
import datetime
import re
from decimal import Decimal as D
from pathlib import Path

import pytest
from django.contrib.auth.models import Permission, User
from django.core.management import call_command
from django.test import RequestFactory
from django.utils import timezone

import fiscale
import helpdesk
from calendario.models import Evento
from contatti.models import Contatto
from core.models import Azienda, ProfiloUtente
from fatturazione.models import Fattura, Scadenza
from helpdesk.models import FaseTicket, Ticket
from riepilogo import accessi, motore
from riepilogo.models import Preferenza
from todo.models import Attivita
from vendite.models import OrdineVendita


def _con_azienda(modello, azienda):
    return {"azienda": azienda} if any(f.name == "azienda" for f in modello._meta.fields) else {}


@pytest.fixture
def scena(db):
    for app in (fiscale, helpdesk):
        call_command("loaddata", str(Path(app.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    azienda = Azienda.objects.get(pk=1)
    root = User.objects.create_superuser("root", "r@example.com", "x", first_name="Anna")
    cliente = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", cliente=True, partita_iva="12345678903")
    return {"az": azienda, "root": root, "cliente": cliente, "oggi": timezone.localdate()}


def _richiesta(utente, azienda):
    richiesta = RequestFactory().get("/")
    richiesta.user, richiesta.azienda, richiesta.session = utente, azienda, {}
    return richiesta


def _dati(s, utente):
    oggi = s["oggi"]
    OrdineVendita.objects.create(azienda=s["az"], cliente=s["cliente"], numero="PV/1", numero_ordine="OV/1", stato=OrdineVendita.CONFERMATO, confermato_il=oggi, totale=D(100))
    f = Fattura.objects.create(azienda=s["az"], cliente=s["cliente"], stato=Fattura.EMESSA, numero="1/2026", totale=D(122))
    Scadenza.objects.create(fattura=f, data=oggi - datetime.timedelta(days=1), importo=D(122))
    t = Ticket.objects.create(azienda=s["az"], oggetto="Server giù", fase=FaseTicket.objects.filter(chiusa=False).first())
    Ticket.objects.filter(pk=t.pk).update(scadenza_sla=timezone.now() - datetime.timedelta(hours=1))
    Attivita.objects.create(titolo="Chiama Rossi", assegnatario=utente, scadenza=oggi, **_con_azienda(Attivita, s["az"]))
    inizio = timezone.make_aware(datetime.datetime.combine(oggi, datetime.time(10, 30)))
    Evento.objects.create(titolo="Riunione di avvio", inizio=inizio, fine=inizio + datetime.timedelta(hours=1), organizzatore=utente, **_con_azienda(Evento, s["az"]))


APERTURA = "apertura=giorno"                # la finestra che si apre da sola nella pagina


def _giorno_della_sessione(client, giorno):
    sessione = client.session
    sessione[accessi.CHIAVE_SESSIONE] = giorno.isoformat()
    sessione.save()


def test_si_apre_da_solo_alla_prima_pagina_del_giorno(scena, client):
    """Si apriva da solo solo al login: con «Ricordami» non si riapriva per giorni, e dopo un nuovo login nello stesso
    giorno si riapriva. Ora alla prima pagina di ogni giorno in cui non è ancora stato aperto, anche senza login."""
    client.force_login(scena["root"])
    assert not Preferenza.objects.filter(utente=scena["root"]).exists()          # il login non scrive più nulla
    html = client.get("/dashboard/").content.decode()
    assert 'hx-trigger="load"' in html and APERTURA in html and 'id="rp-icona"' in html
    r = client.get(f"/riepilogo/pannello/?{APERTURA}")
    assert r.status_code == 200 and "prima volta che apri il riepilogo" in r.content.decode()
    p = Preferenza.objects.get(utente=scena["root"])
    assert timezone.localdate(p.aperto_il) == scena["oggi"] and p.apertura_precedente is None
    assert APERTURA not in client.get("/dashboard/").content.decode()
    client.logout()
    client.force_login(scena["root"])                    # esce e rientra nello stesso giorno: non si riapre
    assert APERTURA not in client.get("/dashboard/").content.decode()
    # il giorno dopo, ancora collegato: si riapre alla prima pagina
    Preferenza.objects.filter(pk=p.pk).update(aperto_il=timezone.now() - datetime.timedelta(days=1))
    _giorno_della_sessione(client, scena["oggi"] - datetime.timedelta(days=1))
    assert APERTURA in client.get("/dashboard/").content.decode()
    # chi non lo vuole aprire da solo non lo vede aprirsi
    Preferenza.objects.filter(pk=p.pk).update(mostra_al_login=False)
    _giorno_della_sessione(client, scena["oggi"] - datetime.timedelta(days=1))
    assert APERTURA not in client.get("/dashboard/").content.decode()


def test_dall_ultima_apertura_e_aggiorna_senza_scritture(scena, client):
    """«Dall'ultimo accesso» partiva dal login precedente e aperto_il si scriveva a ogni apertura e a ogni «Aggiorna»
    senza che nessuno lo leggesse. Ora le novità partono dall'ultima apertura dei giorni prima, uguali per tutto il
    giorno, e «Aggiorna» o la scelta di «Da quando» non scrivono nulla."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    client.force_login(scena["root"])
    p = accessi.di(scena["root"])
    ieri_sera = (timezone.localtime() - datetime.timedelta(days=1)).replace(hour=17, minute=30, second=0, microsecond=0)
    Preferenza.objects.filter(pk=p.pk).update(aperto_il=ieri_sera, apertura_precedente=ieri_sera - datetime.timedelta(days=3))
    html = client.get("/riepilogo/").content.decode()                  # la prima apertura di oggi
    p.refresh_from_db()
    assert p.apertura_precedente == ieri_sera and timezone.localdate(p.aperto_il) == scena["oggi"]
    assert "ultima apertura, " in html and "alle 17:30" in html
    aperto = p.aperto_il
    with CaptureQueriesContext(connection) as query:
        for url in ("/riepilogo/pannello/?da=accesso", "/riepilogo/?da=accesso", "/riepilogo/pannello/?da=ieri"):
            assert client.get(url).status_code == 200
    assert not [q for q in query.captured_queries if "riepilogo_preferenza" in q["sql"] and q["sql"].startswith("UPDATE")]
    client.get("/riepilogo/pannello/")                                  # un'altra apertura, nello stesso giorno
    p.refresh_from_db()
    assert p.apertura_precedente == ieri_sera and p.aperto_il > aperto


def test_le_voci_dei_moduli_nelle_tre_sezioni(scena, client):
    _dati(scena, scena["root"])
    client.force_login(scena["root"])
    html = client.get("/riepilogo/").content.decode()
    for testo in ("<h3>Da ieri</h3>", "Oggi", "Da fare", "ordine confermato", "OV/1", "pagamento scaduto da incassare", "122,00 €",
                  "ticket con SLA scaduto", "Server giù", "ticket nuovo", "attività in scadenza oggi", "Chiama Rossi", "appuntamento oggi", "10:30 · Riunione di avvio"):
        assert testo in html, testo
    assert "is-urgente" in html and "Buongiorno, Anna" in html or "Buon pomeriggio, Anna" in html or "Buonasera, Anna" in html
    richiesta = _richiesta(scena["root"], scena["az"])
    dati = motore.calcola(richiesta, timezone.now() - datetime.timedelta(days=1), rigoroso=True)       # ogni modulo: nessuno deve rompersi
    assert [s["codice"] for s in dati["sezioni"]] == ["novita", "oggi", "attenzione"] and dati["urgenti"] >= 2
    attenzione = next(s for s in dati["sezioni"] if s["codice"] == "attenzione")
    assert all(v["urgente"] for v in attenzione["voci"][:2])                 # prima le urgenti


def test_solo_cio_che_l_utente_puo_vedere(scena, client):
    anna = User.objects.create_user("anna", "a@example.com", "x")
    profilo, _ = ProfiloUtente.objects.get_or_create(utente=anna)
    profilo.azienda_predefinita = scena["az"]
    profilo.save()
    profilo.aziende.add(scena["az"])
    anna.user_permissions.add(*Permission.objects.filter(codename__in=("view_preferenza", "view_attivita")))
    _dati(scena, anna)
    client.force_login(anna)
    html = client.get("/riepilogo/").content.decode()
    assert "Chiama Rossi" in html and "ticket" not in html.lower().split("<main", 1)[-1] and "OV/1" not in html
    senza = User.objects.create_user("bruno", "b@example.com", "x")
    client.force_login(senza)
    assert client.get("/riepilogo/").status_code == 403 and client.get("/riepilogo/pannello/").status_code == 403
    assert 'id="rp-icona"' not in client.get("/dashboard/").content.decode()


def test_un_modulo_con_errore_non_ferma_gli_altri(scena, monkeypatch):
    _dati(scena, scena["root"])
    vero = motore.risolvi

    def finto(percorso):
        return (lambda *a, **k: 1 / 0) if percorso.startswith("vendite.") else vero(percorso)
    monkeypatch.setattr(motore, "risolvi", finto)
    richiesta = _richiesta(scena["root"], scena["az"])
    dal = timezone.now() - datetime.timedelta(days=1)
    dati = motore.calcola(richiesta, dal)
    assert dati["totale"] >= 4 and not any("ordine" in v["etichetta"] for s in dati["sezioni"] for v in s["voci"])
    with pytest.raises(ZeroDivisionError):
        motore.calcola(richiesta, dal, rigoroso=True)


def test_da_quando(scena):
    adesso = timezone.now()
    p = Preferenza(utente=scena["root"], apertura_precedente=adesso - datetime.timedelta(days=3))
    dal, testo = motore.da_quando(p, "accesso", adesso)
    assert dal == p.apertura_precedente and testo.startswith("dall'ultima apertura, ")
    p.apertura_precedente = adesso - datetime.timedelta(days=90)
    dal, testo = motore.da_quando(p, "accesso", adesso)
    mezzanotte = timezone.localtime(adesso).replace(hour=0, minute=0, second=0, microsecond=0)
    assert dal == mezzanotte - datetime.timedelta(days=30) and "al massimo 30 giorni" in testo
    dal, testo = motore.da_quando(p, "settimana", adesso)
    assert testo == "dagli ultimi 7 giorni" and timezone.localtime(dal).hour == 0 and (timezone.localtime(adesso).date() - timezone.localtime(dal).date()).days == 7
    dal, testo = motore.da_quando(Preferenza(utente=scena["root"]), "accesso", adesso)
    assert "prima volta" in testo and (timezone.localtime(adesso).date() - timezone.localtime(dal).date()).days == 1


def test_preferenza_ed_esterni(scena, client):
    client.force_login(scena["root"])
    assert client.post("/riepilogo/preferenza/", {"mostra": "0"}).status_code == 204
    assert not Preferenza.objects.get(utente=scena["root"]).mostra_al_login
    client.force_login(scena["root"])
    assert APERTURA not in client.get("/dashboard/").content.decode()
    esterno = User.objects.create_user("cliente", "c@example.com", "x")
    profilo, _ = ProfiloUtente.objects.get_or_create(utente=esterno)
    profilo.esterno = True
    profilo.save()
    client.force_login(User.objects.get(pk=esterno.pk))        # come al login vero: l'utente si ricarica dal database
    assert not Preferenza.objects.filter(utente=esterno).exists() and accessi.CHIAVE_SESSIONE not in client.session


def test_senza_niente_e_saluto(scena, client):
    client.force_login(scena["root"])
    assert "Niente di nuovo e niente in sospeso" in client.get("/riepilogo/").content.decode()
    giorno = datetime.datetime(2026, 11, 3, 9, 0, tzinfo=datetime.timezone.utc)
    assert motore.saluto(scena["root"], giorno) == "Buongiorno, Anna"
    assert motore.saluto(scena["root"], giorno.replace(hour=14)).startswith("Buon pomeriggio")
    assert motore.saluto(scena["root"], giorno.replace(hour=19)).startswith("Buonasera")


def _spuntate(html):
    """{chiave: spuntata} delle caselle «mostra» della pagina «Cosa mostrare»."""
    return {m.group(1): m.group(2) is not None
            for m in re.finditer(r'<input type="checkbox" name="mostra" value="([^"]+)"( checked)?>', html)}


def test_silenziare_le_voci(scena, client):
    _dati(scena, scena["root"])
    client.force_login(scena["root"])
    html = client.get("/riepilogo/impostazioni/").content.decode()
    for testo in ("Ordini confermati", "Pagamenti scaduti da incassare", "Ticket con SLA scaduto", "Appuntamenti oggi", "Preventivi scaduti senza risposta",
                  "Giorno lavorativo senza ore registrate", "Attività pianificate"):
        assert testo in html, testo                          # anche le voci a zero, per poterle spegnere prima
    chiavi = re.findall(r'name="mostra" value="([^"]+)"', html)
    vendite = [c for c in chiavi if c.startswith("vendite:")]
    assert vendite and len(chiavi) == len(set(chiavi))
    r = client.post("/riepilogo/impostazioni/", {"mostra": [c for c in chiavi if c not in vendite], "mostra_al_login": "1"})
    assert r.status_code == 302
    p = Preferenza.objects.get(utente=scena["root"])
    assert set(p.silenziate) == set(vendite) and p.mostra_al_login
    # riletta dopo il salvataggio, la pagina mostra senza spunta le voci silenziate (prima: tutte spuntate, e il
    # «Salva» successivo le riattivava)
    html = client.get("/riepilogo/impostazioni/").content.decode()
    assert _spuntate(html) == {c: c not in vendite for c in chiavi}
    assert html.count("rp-imp-voce is-silenziata") == len(vendite)
    # «Salva» per cambiare solo «Apri il riepilogo da solo ogni giorno»: il browser manda le caselle come sono
    spuntate = [c for c, si in _spuntate(html).items() if si]
    assert client.post("/riepilogo/impostazioni/", {"mostra": spuntate}).status_code == 302
    p.refresh_from_db()
    assert set(p.silenziate) == set(vendite) and not p.mostra_al_login
    html = client.get("/riepilogo/").content.decode()
    assert "ordine confermato" not in html and "ticket con SLA scaduto" in html and "silenziat" in html
    chiave = "helpdesk:attenzione:ticket-con-sla-scaduto"
    r = client.post("/riepilogo/silenzia/", {"chiave": chiave}, HTTP_HX_REQUEST="true")
    assert r.status_code == 200 and "SLA scaduto" not in r.content.decode() and "rp-modal" in r.content.decode()
    p.refresh_from_db()
    assert chiave in p.silenziate
    assert client.post("/riepilogo/silenzia/", {"chiave": chiave}).status_code == 302        # di nuovo: la riaccende
    p.refresh_from_db()
    assert chiave not in p.silenziate and client.post("/riepilogo/silenzia/", {}).status_code == 400


def test_salvare_non_perde_le_voci_silenziate_dei_moduli_che_non_compaiono(scena, client):
    """Le voci silenziate di un modulo che in quel momento non compare (in errore, non visibile nell'azienda) restano
    silenziate al salvataggio: prima «Salva» ricalcolava le silenziate solo sulle voci della pagina."""
    client.force_login(scena["root"])
    p = accessi.di(scena["root"])
    altrove = "modulo-assente:attenzione:una-voce"
    p.silenziate = [altrove, "helpdesk:attenzione:ticket-con-sla-scaduto"]
    p.save()
    html = client.get("/riepilogo/impostazioni/").content.decode()
    assert _spuntate(html)["helpdesk:attenzione:ticket-con-sla-scaduto"] is False and altrove not in html
    tutte = list(_spuntate(html))
    assert client.post("/riepilogo/impostazioni/", {"mostra": tutte}).status_code == 302      # riaccende l'helpdesk
    p.refresh_from_db()
    assert p.silenziate == [altrove]


def test_e_altri_con_il_numero(scena, client, monkeypatch):
    """Sotto una voce con più record di quelli elencati, il link diceva «e altri …» senza il numero."""
    from core.riepilogo import ATTENZIONE, voce
    vero = motore.risolvi

    def finto(percorso):
        if not percorso.startswith("vendite."):
            return vero(percorso)
        return lambda *a: [voce(ATTENZIONE, 8, "preventivo da guardare", "preventivi da guardare", "/vendite/",
                                dettagli=[(f"PV/{i}", "") for i in range(1, 6)])]
    monkeypatch.setattr(motore, "risolvi", finto)
    client.force_login(scena["root"])
    html = client.get("/riepilogo/").content.decode()
    assert "PV/5" in html and "e altri 3…" in html


def test_dagli_ultimi_30_giorni_dalla_mezzanotte(scena):
    """«Dagli ultimi 30 giorni» veniva sempre tagliato dal limite di 30 giorni, contato da adesso: partiva all'ora
    attuale e diceva «(al massimo 30 giorni)». Il limite ora si conta dalla mezzanotte, come le scelte."""
    from core import parametri
    adesso = timezone.now()
    mezzanotte = timezone.localtime(adesso).replace(hour=0, minute=0, second=0, microsecond=0)
    p = Preferenza(utente=scena["root"])
    dal, testo = motore.da_quando(p, "mese", adesso)
    assert dal == mezzanotte - datetime.timedelta(days=30) and testo == "dagli ultimi 30 giorni"
    parametri.scrivi("riepilogo.giorni_massimi", 10)
    dal, testo = motore.da_quando(p, "mese", adesso)
    assert dal == mezzanotte - datetime.timedelta(days=10) and testo == "dagli ultimi 30 giorni (al massimo 10 giorni)"


def test_ritorno_solo_sullo_stesso_sito(scena, client):
    """Dopo la × fuori dalla finestra si torna a «ritorno», ma solo se è una pagina di AdaBox."""
    client.force_login(scena["root"])
    chiave = "helpdesk:attenzione:ticket-con-sla-scaduto"
    r = client.post("/riepilogo/silenzia/", {"chiave": chiave, "ritorno": "https://altro.example/x"})
    assert r.status_code == 302 and r["Location"] == "/riepilogo/"
    r = client.post("/riepilogo/silenzia/", {"chiave": chiave, "ritorno": "//altro.example/x"})
    assert r["Location"] == "/riepilogo/"
    r = client.post("/riepilogo/silenzia/", {"chiave": chiave, "ritorno": "/riepilogo/?da=ieri"})
    assert r["Location"] == "/riepilogo/?da=ieri"


def test_attivita_pianificate_dell_azienda_corrente(scena):
    """Le «Attività pianificate» contavano quelle dell'utente in tutte le aziende, le voci dei moduli solo quelle
    dell'azienda corrente: ora anche loro sono dell'azienda in cui si lavora (più quelle dei record senza azienda)."""
    from core import attivita
    from core.models import TipoAttivita
    altra = Azienda.objects.create(nome="Altra Srl")
    tipo, oggi = TipoAttivita.objects.get(nome="Chiamata"), scena["oggi"]
    for azienda, nome in ((scena["az"], "Rossi qui"), (altra, "Bianchi altrove")):
        cliente = Contatto.objects.create(azienda=azienda, nome=nome, cliente=True)
        attivita.pianifica(cliente, tipo, scena["root"], oggi, riepilogo=f"Chiamare {nome}")
    voci = {v["etichetta"]: v for v in motore._kernel(_richiesta(scena["root"], scena["az"]), timezone.now(), oggi)}
    di_oggi = voci["attività pianificata per oggi"]
    assert di_oggi["numero"] == 1 and [t for t, _ in di_oggi["dettagli"]] == ["Chiamata · Chiamare Rossi qui"]


def test_il_titolo_delle_novita_dice_il_periodo(scena, client):
    """La sezione delle novità si chiamava «Dall'ultimo accesso», ma conta dall'ultima apertura del riepilogo o dal
    periodo scelto in «Da quando». Ora il titolo è quel periodo, con le parole della scelta."""
    import html as testo_html

    from core import riepilogo
    assert dict((c, t) for c, t, _ in riepilogo.SEZIONI)[riepilogo.NOVITA] == "Dall'ultima apertura"
    _dati(scena, scena["root"])
    client.force_login(scena["root"])
    p = accessi.di(scena["root"])
    ieri_sera = (timezone.localtime() - datetime.timedelta(days=1)).replace(hour=17, minute=30, second=0, microsecond=0)
    Preferenza.objects.filter(pk=p.pk).update(aperto_il=ieri_sera, apertura_precedente=ieri_sera - datetime.timedelta(days=3))

    def prima_sezione(url):
        return testo_html.unescape(re.findall(r"<h3>(.*?)</h3>", client.get(url).content.decode())[0])
    assert prima_sezione("/riepilogo/") == "Dall'ultima apertura"
    assert prima_sezione("/riepilogo/?da=ieri") == "Da ieri"
    assert prima_sezione("/riepilogo/pannello/?da=settimana") == "Dagli ultimi 7 giorni"
    assert prima_sezione("/riepilogo/?da=mese") == "Dagli ultimi 30 giorni"
    # la prima volta non c'è un'apertura precedente: le novità partono da ieri, e il titolo lo dice
    Preferenza.objects.filter(pk=p.pk).update(aperto_il=None, apertura_precedente=None)
    assert prima_sezione("/riepilogo/") == "Da ieri"
    # in «Cosa mostrare» la sezione ha il nome del kernel
    assert "Dall&#x27;ultima apertura" in client.get("/riepilogo/impostazioni/").content.decode()
