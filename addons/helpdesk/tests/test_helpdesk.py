import datetime
from email.message import EmailMessage
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, User
from django.contrib.messages import get_messages
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

import helpdesk
from contatti.models import Contatto
from core import chatter, parametri
from core.chatter import email as posta
from core.chatter import entrata
from core.models import Azienda, TokenApi
from core.registry import manifest
from core.registry.groups import crea_gruppi
from helpdesk import lavori
from helpdesk.models import FaseTicket, Team, Ticket

CARTELLA = Path(helpdesk.__file__).parent


@pytest.fixture(autouse=True)
def ambiente(settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    settings.EMAIL_RISPOSTE = "risposte@example.com"


@pytest.fixture
def dati(db):
    call_command("loaddata", str(CARTELLA / "data" / "iniziali.json"), verbosity=0)
    crea_gruppi(manifest.leggi(CARTELLA))


@pytest.fixture
def operatore(dati, client):
    u = User.objects.create_user("olga", "olga@example.com", "x")
    u.groups.add(Group.objects.get(name="Helpdesk / Operatore"))
    u = User.objects.get(pk=u.pk)
    client.force_login(u)
    return u


def _ticket(**kw):
    return Ticket.objects.create(azienda=Azienda.objects.get(pk=1), **{"oggetto": "Problema", **kw})


def test_numero_e_sla(dati):
    t = _ticket(priorita="urgente")
    assert t.numero == f"TK/{timezone.localdate().year}/00001"
    assert abs((t.scadenza_sla - t.creato) - datetime.timedelta(hours=4)) < datetime.timedelta(seconds=5)
    parametri.scrivi("helpdesk.ore_bassa", 100, azienda=t.azienda)
    t.priorita = "bassa"
    t.save()
    assert abs((t.scadenza_sla - t.creato) - datetime.timedelta(hours=100)) < datetime.timedelta(seconds=5)


def test_chiusura(dati):
    t = _ticket()
    t.fase = FaseTicket.objects.get(chiusa=True)
    t.save(update_fields=["fase"])
    t.refresh_from_db()
    assert t.chiuso_il is not None
    t.fase = FaseTicket.objects.get(nome="In lavorazione")
    t.save()
    assert t.chiuso_il is None


def test_bottoni(client, operatore):
    t = _ticket()
    client.post(f"/helpdesk/ticket/{t.pk}/bottone/prendi_in_carico/")
    t.refresh_from_db()
    assert t.assegnatario == operatore and t.fase.nome == "In lavorazione" and chatter.segue(t, operatore)
    client.post(f"/helpdesk/ticket/{t.pk}/bottone/risolvi/")
    t.refresh_from_db()
    assert t.fase.chiusa and t.chiuso_il


def test_risolvi_senza_fase_di_chiusura_non_riesce(client, operatore):
    """Nessuna fase chiude il ticket: «Risolvi» è in rosso nella pagina, 400 con il motivo dalla API, e il ticket resta
    aperto (kernel 1.27). Prima il motivo arrivava come esito riuscito, in verde e con 200."""
    motivo = "Nessuna fase di chiusura configurata: in «Fasi» spunta «Chiude il ticket» sulla fase finale."
    t = _ticket()
    FaseTicket.objects.filter(chiusa=True).update(chiusa=False)
    r = client.post(f"/helpdesk/ticket/{t.pk}/bottone/risolvi/")
    assert r.status_code == 302 and r["Location"] == f"/helpdesk/ticket/{t.pk}/"
    assert [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", motivo)]
    _, token = TokenApi.genera(operatore, "t")
    r = client.post(f"/api/v1/helpdesk/ticket/{t.pk}/azioni/risolvi/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": motivo}
    t.refresh_from_db()
    assert not t.fase.chiusa and t.chiuso_il is None


def test_messaggi_al_cliente_e_risposta(client, operatore):
    t = _ticket(email_cliente="cliente@acme.it")
    m = chatter.scrivi(t, operatore, "Stiamo verificando")
    (email,) = mail.outbox
    assert email.to == ["cliente@acme.it"]
    m.refresh_from_db()
    risposta = EmailMessage()
    risposta["From"], risposta["To"], risposta["Subject"] = "cliente@acme.it", "risposte@example.com", "Re"
    risposta["Message-ID"], risposta["In-Reply-To"] = "<r1@acme>", m.message_id
    risposta.set_content("Grazie, ora funziona")
    riga = entrata.ricevi(risposta.as_bytes())
    assert riga.stato == "abbinata" and riga.messaggio.autore_email == "cliente@acme.it"


def test_ticket_da_email_solo_all_indirizzo_helpdesk(dati):
    Team.objects.get(pk=1).membri.add(User.objects.create_user("t1", "t1@example.com", "x"))
    acme = Contatto.objects.create(azienda=Azienda.objects.get(pk=1), nome="Acme", email="Info@Acme.it")

    def email(a, mid):
        e = EmailMessage()
        e["From"], e["To"], e["Subject"], e["Message-ID"] = "info@acme.it", a, "Stampante bloccata", mid
        e.set_content("La stampante non stampa da stamattina")
        return e.as_bytes()
    assert entrata.ricevi(email("assistenza@example.com", "<e0@acme>")).stato == "non_abbinata"   # parametro vuoto
    parametri.scrivi("helpdesk.indirizzo_helpdesk", "assistenza@example.com")
    riga = entrata.ricevi(email("Assistenza <assistenza@example.com>", "<e1@acme>"))
    t = Ticket.objects.get(oggetto="Stampante bloccata")
    assert riga.stato == "abbinata" and riga.messaggio.record == t
    assert t.contatto == acme and t.email_cliente == "info@acme.it" and t.team_id == 1
    assert chatter.messaggi_di(t).first().corpo == "La stampante non stampa da stamattina"
    assert "t1@example.com" in [m.to[0] for m in mail.outbox]          # il team segue il ticket


def test_avvisi_sla(dati):
    olga = User.objects.create_user("o2", "o2@example.com", "x")
    t = _ticket(assegnatario=olga, priorita="urgente")
    Ticket.objects.filter(pk=t.pk).update(scadenza_sla=timezone.now() + datetime.timedelta(minutes=30))
    _ticket(assegnatario=olga, priorita="bassa")
    assert lavori.avvisi_sla() == 1 and lavori.avvisi_sla() == 0
    assert "in scadenza" in mail.outbox[0].subject


def test_viste_e_sla_in_lista(client, operatore):
    t = _ticket()
    Ticket.objects.filter(pk=t.pk).update(scadenza_sla=timezone.now() - datetime.timedelta(hours=1))
    assert "scaduto" in client.get("/helpdesk/ticket/").content.decode()
    for url in ("/helpdesk/ticket/kanban/", "/helpdesk/ticket/grafico/", f"/helpdesk/ticket/{t.pk}/"):
        assert client.get(url).status_code == 200, url


def test_post_install_numera_i_demo(dati):
    call_command("loaddata", str(CARTELLA / "data" / "demo.json"), verbosity=0)
    from helpdesk import hooks
    hooks.post_install(None)
    assert not Ticket.objects.filter(numero="").exists() and not Ticket.objects.filter(scadenza_sla=None).exists()
    assert Ticket.objects.get(oggetto="Aggiornamento completato?").chiuso_il is not None


def _risposta_del_cliente(m, mid, testo="Il problema è tornato"):
    e = EmailMessage()
    e["From"], e["To"], e["Subject"] = "cliente@acme.it", "risposte@example.com", "Re"
    e["Message-ID"], e["In-Reply-To"] = mid, m.message_id
    e.set_content(testo)
    return e.as_bytes()


def test_risposta_per_email_a_un_ticket_chiuso_lo_riapre(operatore):
    t = _ticket(email_cliente="cliente@acme.it", assegnatario=operatore)
    m = chatter.scrivi(t, operatore, "Risolto, ci dica se va")
    m.refresh_from_db()
    t.fase = FaseTicket.objects.get(chiusa=True)
    t.save()
    Ticket.objects.filter(pk=t.pk).update(scadenza_sla=timezone.now() - datetime.timedelta(days=3), sla_avvisato=True)

    riga = entrata.ricevi(_risposta_del_cliente(m, "<r1@acme>"))
    t.refresh_from_db()
    assert riga.stato == "abbinata" and riga.messaggio.autore_email == "cliente@acme.it"
    assert t.fase == FaseTicket.objects.get(nome="Nuovo") and t.chiuso_il is None and t.riaperto_il is not None
    adesso = timezone.now()
    assert abs(t.scadenza_sla - (adesso + datetime.timedelta(hours=24))) < datetime.timedelta(minutes=1)
    assert not t.sla_avvisato                                       # l'avviso SLA potrà ripartire
    voce = chatter.messaggi_di(t).filter(tipo="sistema").first()
    assert voce.corpo.startswith("Il cliente ha risposto a un ticket chiuso: riaperto in «Nuovo».")

    t.priorita = "alta"                                             # da qui la priorità conta dalla riapertura
    t.save()
    assert abs(t.scadenza_sla - (t.riaperto_il + datetime.timedelta(hours=8))) < datetime.timedelta(seconds=5)


def test_la_risposta_di_un_collega_non_riapre(operatore):
    t = _ticket(email_cliente="cliente@acme.it")
    m = chatter.scrivi(t, operatore, "Chiudo")
    t.fase = FaseTicket.objects.get(chiusa=True)
    t.save()
    m.refresh_from_db()
    e = EmailMessage()
    e["From"], e["To"], e["Subject"] = operatore.email, "risposte@example.com", "Re"
    e["Message-ID"], e["In-Reply-To"] = "<o1@example.com>", m.message_id
    e.set_content("Visto")
    assert entrata.ricevi(e.as_bytes()).stato == "abbinata"
    t.refresh_from_db()
    assert t.fase.chiusa and t.riaperto_il is None


def test_riaperto_a_mano_lo_sla_riparte(dati):
    t = _ticket(priorita="urgente")
    t.fase = FaseTicket.objects.get(chiusa=True)
    t.save()
    Ticket.objects.filter(pk=t.pk).update(scadenza_sla=timezone.now() - datetime.timedelta(days=1), sla_avvisato=True)
    t.refresh_from_db()
    t.fase = FaseTicket.objects.get(nome="In lavorazione")
    t.save()
    t.refresh_from_db()
    assert abs(t.scadenza_sla - (timezone.now() + datetime.timedelta(hours=4))) < datetime.timedelta(minutes=1)
    assert not t.sla_avvisato and t.riaperto_il is not None


def _email_nuova(a, mid, da="info@rossi.it"):
    e = EmailMessage()
    e["From"], e["To"], e["Subject"], e["Message-ID"] = da, a, f"Richiesta {mid}", mid
    e.set_content("Non funziona")
    return e.as_bytes()


def _persona_di(nome, azienda):
    u = User.objects.create_user(nome, f"{nome}@example.com", "x")
    u.profilo.aziende.set([azienda])
    return u


def test_email_all_azienda_del_suo_indirizzo(dati):
    alfa = Azienda.objects.get(pk=1)
    beta = Azienda.objects.create(nome="Beta", partita_iva="02")
    parametri.scrivi("helpdesk.indirizzo_helpdesk", "help@alfa.it", azienda=alfa)
    parametri.scrivi("helpdesk.indirizzo_helpdesk", "help@beta.it", azienda=beta)
    Team.objects.get(pk=1).membri.add(_persona_di("aldo", alfa))          # il primo team: solo persone di Alfa
    team_beta = Team.objects.create(nome="Assistenza Beta")
    team_beta.membri.add(_persona_di("bea", beta))
    Contatto.objects.create(azienda=alfa, nome="Rossi (Alfa)", email="info@rossi.it")
    rossi_beta = Contatto.objects.create(azienda=beta, nome="Rossi (Beta)", email="info@rossi.it")

    entrata.ricevi(_email_nuova("help@beta.it", "<b1@rossi>"))
    t = Ticket.objects.get(oggetto="Richiesta <b1@rossi>")
    assert t.azienda == beta and t.contatto == rossi_beta and t.team == team_beta

    entrata.ricevi(_email_nuova("Help <help@beta.it>", "<b2@ignoto>", da="nuovo@ignoto.it"))
    t = Ticket.objects.get(oggetto="Richiesta <b2@ignoto>")
    assert t.azienda == beta and t.contatto is None and t.team == team_beta     # mai nella prima azienda attiva

    entrata.ricevi(_email_nuova("help@alfa.it", "<a1@rossi>"))
    t = Ticket.objects.get(oggetto="Richiesta <a1@rossi>")
    assert t.azienda == alfa and t.contatto.nome == "Rossi (Alfa)" and t.team_id == 1


def test_indirizzo_salvato_prima_vale_per_tutte_le_aziende(dati):
    alfa = Azienda.objects.get(pk=1)
    beta = Azienda.objects.create(nome="Beta", partita_iva="02")
    parametri.scrivi("helpdesk.indirizzo_helpdesk", "assistenza@example.com")   # quello comune, di prima
    bianchi = Contatto.objects.create(azienda=beta, nome="Bianchi", email="it@bianchi.it")
    entrata.ricevi(_email_nuova("assistenza@example.com", "<c1@bianchi>", da="it@bianchi.it"))
    t = Ticket.objects.get(oggetto="Richiesta <c1@bianchi>")
    assert t.azienda == beta and t.contatto == bianchi                         # l'azienda dove è un contatto
    entrata.ricevi(_email_nuova("assistenza@example.com", "<c2@ignoto>", da="nuovo@ignoto.it"))
    assert Ticket.objects.get(oggetto="Richiesta <c2@ignoto>").azienda == alfa
    parametri.scrivi("helpdesk.indirizzo_helpdesk", "", azienda=alfa)             # Alfa lo spegne: resta a Beta
    entrata.ricevi(_email_nuova("assistenza@example.com", "<c3@ignoto>", da="nuovo@ignoto.it"))
    assert Ticket.objects.get(oggetto="Richiesta <c3@ignoto>").azienda == beta


def _modifica(client, t, **campi):
    dati = {"oggetto": t.oggetto, "contatto": t.contatto_id or "", "email_cliente": t.email_cliente,
            "team": t.team_id or "", "assegnatario": t.assegnatario_id or "", "priorita": t.priorita,
            "fase": t.fase_id, **campi}
    return client.post(f"/helpdesk/ticket/{t.pk}/modifica/", dati)


def test_cambiando_il_cliente_l_email_lo_segue(client, operatore):
    azienda = Azienda.objects.get(pk=1)
    rossi = Contatto.objects.create(azienda=azienda, nome="Rossi", email="it@rossi.it")
    bianchi = Contatto.objects.create(azienda=azienda, nome="Bianchi", email="info@bianchi.it")
    verdi = Contatto.objects.create(azienda=azienda, nome="Verdi")                      # senza email
    t = _ticket(contatto=rossi, email_cliente="IT@rossi.it")
    assert _modifica(client, t, contatto=bianchi.pk).status_code == 302
    t.refresh_from_db()
    assert t.email_cliente == "info@bianchi.it"                       # era quella di Rossi: segue Bianchi
    voce = chatter.messaggi_di(t).filter(tipo="tracciamento").first()
    assert {m["campo"] for m in voce.modifiche} >= {"contatto", "email_cliente"}
    _modifica(client, t, contatto=verdi.pk)
    t.refresh_from_db()
    assert t.email_cliente == ""                                      # al cliente di prima non arriva più nulla
    scritta = _ticket(contatto=rossi, email_cliente="ufficio@rossi.it")
    _modifica(client, scritta, contatto=bianchi.pk)
    scritta.refresh_from_db()
    assert scritta.email_cliente == "ufficio@rossi.it"                # scritta a mano: resta


def test_cambiando_il_team_i_nuovi_membri_seguono(client, operatore):
    bea = User.objects.create_user("bea", "bea@example.com", "x")
    secondo = Team.objects.create(nome="Secondo livello")
    secondo.membri.add(bea)
    t = _ticket(team=Team.objects.get(pk=1))
    assert _modifica(client, t, team=secondo.pk).status_code == 302
    assert chatter.segue(t, bea)


def test_avvisi_sla_al_team_e_alla_scadenza(dati):
    aldo = User.objects.create_user("aldo", "aldo@example.com", "x")
    User.objects.create_user("spento", "spento@example.com", "x", is_active=False)
    team = Team.objects.get(pk=1)
    team.membri.add(aldo, User.objects.get(username="spento"))
    t = _ticket(team=team)                                            # senza assegnatario: avvisa il team
    Ticket.objects.filter(pk=t.pk).update(scadenza_sla=timezone.now() + datetime.timedelta(minutes=30))
    assert lavori.avvisi_sla() == 1 and lavori.avvisi_sla() == 0
    assert mail.outbox[-1].to == ["aldo@example.com"] and "in scadenza" in mail.outbox[-1].subject
    Ticket.objects.filter(pk=t.pk).update(scadenza_sla=timezone.now() - datetime.timedelta(minutes=1))
    assert lavori.avvisi_sla() == 1 and lavori.avvisi_sla() == 0       # e di nuovo quando scade davvero
    assert "scaduto" in mail.outbox[-1].subject
    nessuno = _ticket()
    Ticket.objects.filter(pk=nessuno.pk).update(scadenza_sla=timezone.now() - datetime.timedelta(minutes=1))
    assert lavori.avvisi_sla() == 0
    nessuno.refresh_from_db()
    assert not nessuno.sla_scaduto_avvisato                           # resta da avvisare: parte quando c'è qualcuno


def test_fasi_e_categorie_nel_menu(dati):
    voci = {v["url_name"]: v["permission"] for v in manifest.leggi(CARTELLA).menu}
    assert voci["helpdesk:fasi_lista"] == "helpdesk.change_faseticket"
    assert voci["helpdesk:categorie-guida_lista"] == "helpdesk.change_categoriaarticolo"


def test_prendi_in_carico_e_risolvi_solo_sui_ticket_aperti(client, operatore):
    t = _ticket()
    t.fase = FaseTicket.objects.get(chiusa=True)
    t.save()
    assert "/bottone/prendi_in_carico/" not in client.get(f"/helpdesk/ticket/{t.pk}/").content.decode()
    client.post(f"/helpdesk/ticket/{t.pk}/bottone/prendi_in_carico/")
    t.refresh_from_db()
    assert t.assegnatario is None and t.fase.chiusa


def test_esempi_dei_modelli_email_con_il_numero_vero(dati):
    from automazioni import catalogo
    numero = f"TK/{timezone.localdate().year}/00001"
    assert _ticket().numero == numero                                 # lo stesso formato degli esempi
    import assistenza
    for cartella in (CARTELLA, Path(assistenza.__file__).parent):
        for modello in manifest.leggi(cartella).email:
            assert "HD/" not in str(modello["campi"]), modello["codice"]
    assert "HD/" not in Path(catalogo.__file__).read_text()
