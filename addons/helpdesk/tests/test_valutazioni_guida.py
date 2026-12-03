"""Valutazione del cliente alla chiusura e guida online."""
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command

import helpdesk
from contatti.models import Contatto
from core import parametri
from core.models import Azienda, Messaggio, TipoAttivita
from helpdesk import lavori
from helpdesk.models import Articolo, FaseTicket, Team, Ticket, Valutazione


@pytest.fixture
def scena(db):
    call_command("loaddata", str(Path(helpdesk.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    azienda = Azienda.objects.get(pk=1)
    return azienda, FaseTicket.objects.filter(chiusa=True).first()


def _chiuso(azienda, chiusa, **extra):
    t = Ticket.objects.create(azienda=azienda, oggetto="Stampa", email_cliente="c@rossi.it", **extra)
    t.fase = chiusa
    t.save()
    return t


def _link():
    testo = [m for m in mail.outbox if "Com'è andata" in m.subject][-1].body
    return "/" + testo.split("://")[1].split("/", 1)[1].split()[0]


def test_chiusura_manda_il_link_una_volta(client, scena):
    azienda, chiusa = scena
    t = _chiuso(azienda, chiusa)
    assert len([m for m in mail.outbox if "Com'è andata" in m.subject]) == 1
    t.oggetto = "Altro"
    t.save()
    assert len([m for m in mail.outbox if "Com'è andata" in m.subject]) == 1
    assert b"hd-scelta-stelle" in client.get(_link()).content


def test_senza_email_o_con_parametro_spento_niente_invito(scena):
    azienda, chiusa = scena
    t = Ticket.objects.create(azienda=azienda, oggetto="Senza email")
    t.fase = chiusa
    t.save()
    parametri.scrivi("helpdesk.chiedi_valutazione", False, azienda)
    _chiuso(azienda, chiusa)
    assert not [m for m in mail.outbox if "Com'è andata" in m.subject]


def test_voto_buono_e_correzione(client, scena):
    azienda, chiusa = scena
    t = _chiuso(azienda, chiusa)
    link = _link()
    assert client.post(link, {"voto": "9"}).status_code == 200 and not Valutazione.objects.exists()
    assert b"Grazie" in client.post(link, {"voto": "5", "commento": "Veloci"}).content
    assert Valutazione.objects.get(ticket=t).stelle == "★★★★★"
    client.post(link, {"voto": "4"})
    assert Valutazione.objects.get(ticket=t).voto == 4


def test_voto_basso_avvisa_chi_ha_seguito(client, scena):
    azienda, chiusa = scena
    TipoAttivita.objects.get_or_create(nome="Da fare")
    anna = User.objects.create_user("anna", "a@example.com", "x")
    t = _chiuso(azienda, chiusa, assegnatario=anna)
    client.post(_link(), {"voto": "1", "commento": "Lenti"})
    from core import attivita
    voci = list(attivita.di(t))
    assert voci[0].assegnatario == anna and "1/5" in voci[0].riepilogo
    assert Messaggio.objects.filter(tipo=Messaggio.NOTA, corpo__contains="Lenti").exists()


def test_link_manomesso(client, scena):
    assert client.get("/helpdesk/valuta/falso/").status_code == 400


def test_media_nel_team_e_nel_ticket(client, superuser, scena):
    azienda, chiusa = scena
    team = Team.objects.create(nome="Supporto")
    t = _chiuso(azienda, chiusa, team=team)
    Valutazione.objects.create(ticket=t, voto=4)
    assert "4,0 ★" in client.get("/helpdesk/team/").content.decode()               # con la virgola
    assert "Giudizio del cliente" in client.get(f"/helpdesk/ticket/{t.pk}/").content.decode()
    assert client.get("/helpdesk/valutazioni/").status_code == 200
    assert client.get(f"/helpdesk/valutazioni/{t.valutazione.pk}/modifica/").status_code in (403, 404)


def _articolo(azienda, titolo="Come stampare una fattura", **extra):
    return Articolo.objects.create(azienda=azienda, titolo=titolo, corpo="Apri la fattura e premi stampa.",
                                   **{"pubblicato": True, "pubblico": True, **extra})


def test_guida_pubblica_solo_gli_articoli_online(client, scena):
    azienda, _ = scena
    online = _articolo(azienda)
    bozza = _articolo(azienda, "Bozza segreta", pubblicato=False)
    clienti = _articolo(azienda, "Solo clienti", pubblico=False)
    pagina = client.get("/helpdesk/guida/").content.decode()
    assert online.titolo in pagina and bozza.titolo not in pagina and clienti.titolo not in pagina
    assert client.get(f"/helpdesk/guida/{bozza.pk}/").status_code == 404
    assert client.get(f"/helpdesk/guida/{clienti.pk}/").status_code == 404
    assert client.get(f"/helpdesk/guida/{online.pk}/").status_code == 200
    online.refresh_from_db()
    assert online.visite == 1


def test_ricerca_per_parole(client, scena):
    azienda, _ = scena
    _articolo(azienda)
    _articolo(azienda, "Cambiare la password")
    risposta = client.get("/helpdesk/guida/cerca/", {"q": "non riesco a stampare la fattura"}).json()
    assert [a["titolo"] for a in risposta["articoli"]][0] == "Come stampare una fattura"
    assert "Cambiare" not in client.get("/helpdesk/guida/", {"q": "stampare"}).content.decode()


def test_utile_conta_una_volta_per_sessione(client, scena):
    azienda, _ = scena
    a = _articolo(azienda)
    client.post(f"/helpdesk/guida/{a.pk}/utile/", {"utile": "si"})
    client.post(f"/helpdesk/guida/{a.pk}/utile/", {"utile": "si"})
    a.refresh_from_db()
    assert a.utile_si == 1


def test_suggerimenti_sul_ticket(client, superuser, scena):
    azienda, _ = scena
    _articolo(azienda)
    t = Ticket.objects.create(azienda=azienda, oggetto="Non riesco a stampare")
    assert "Come stampare una fattura" in client.get(f"/helpdesk/ticket/{t.pk}/").content.decode()


def test_gestione_articoli(client, superuser, scena):
    assert client.get("/helpdesk/articoli/").status_code == 200
    r = client.post("/helpdesk/articoli/nuovo/", {"titolo": "Nuovo", "corpo": "Testo", "pubblicato": "on"})
    assert r.status_code == 302 and Articolo.objects.get().autore == superuser


def test_gradimento_con_la_virgola_nella_dashboard(rf, superuser, scena):
    from helpdesk.dashboard import kpi
    azienda, chiusa = scena
    for voto in (4, 5):
        Valutazione.objects.create(ticket=_chiuso(azienda, chiusa), voto=voto)
    request = rf.get("/")
    request.user, request.azienda = superuser, azienda
    assert {k["etichetta"]: k["valore"] for k in kpi(request)["kpi"]}["gradimento"] == "4,5 ★"


def _attivita(t):
    from core import attivita
    return list(attivita.di(t))


def test_tre_stelle_senza_promesse(client, scena):
    azienda, chiusa = scena
    t = _chiuso(azienda, chiusa, assegnatario=User.objects.create_user("anna", "a@example.com", "x"))
    html = client.post(_link(), {"voto": "3"}).content.decode()
    assert "ricontatterà" not in html and "lo diremo" not in html and "Grazie per il tuo giudizio" in html
    assert not _attivita(t)


def test_voto_buono_avvisa_chi_ha_seguito(client, scena):
    azienda, chiusa = scena
    t = _chiuso(azienda, chiusa, assegnatario=User.objects.create_user("anna", "a@example.com", "x"))
    html = client.post(_link(), {"voto": "5", "commento": "Velocissimi"}).content.decode()
    assert "lo diremo a chi ti ha seguito" in html
    avviso = [m for m in mail.outbox if "Valutazione 5/5" in m.subject]
    assert len(avviso) == 1 and avviso[0].to == ["a@example.com"] and "Velocissimi" in avviso[0].body
    client.post(_link(), {"voto": "4"})                               # resta buono: nessun altro avviso
    assert len([m for m in mail.outbox if "Valutazione" in m.subject]) == 1
    nessuno = _chiuso(azienda, chiusa)                                # nessuno da avvisare: nessuna promessa
    html = client.post(_link(), {"voto": "5"}).content.decode()
    assert "lo diremo" not in html and "Ci fa molto piacere" in html
    assert Messaggio.objects.filter(object_id=nessuno.pk, tipo=Messaggio.NOTA, corpo__contains="★★★★★").exists()


def test_voto_cambiato_in_basso_crea_l_attivita_e_resta_traccia(client, scena):
    azienda, chiusa = scena
    team = Team.objects.create(nome="Supporto")
    spento = User.objects.create_user("spento", "s@example.com", "x", is_active=False)
    bruno = User.objects.create_user("bruno", "b@example.com", "x")
    team.membri.add(spento, bruno)
    t = _chiuso(azienda, chiusa, team=team)                           # senza assegnatario: il primo membro attivo
    link = _link()
    client.post(link, {"voto": "4"})
    assert not _attivita(t)
    html = client.post(link, {"voto": "1", "commento": "Ci ho ripensato"}).content.decode()
    assert "ricontatterà" in html
    (voce,) = _attivita(t)
    assert voce.assegnatario == bruno and voce.tipo.nome == "Chiamata" and "1/5" in voce.riepilogo
    client.post(link, {"voto": "2"})                                  # resta basso: una sola attività
    assert len(_attivita(t)) == 1
    note = list(Messaggio.objects.filter(object_id=t.pk, tipo=Messaggio.NOTA).order_by("pk").values_list("corpo", flat=True))
    assert note[0].startswith("Valutazione del cliente: ★★★★☆")
    assert note[1].startswith("Il cliente ha cambiato la valutazione: da ★★★★☆ a ★☆☆☆☆")


def test_voto_basso_senza_tipi_di_attivita(client, scena):
    azienda, chiusa = scena
    TipoAttivita.objects.all().delete()
    t = _chiuso(azienda, chiusa, assegnatario=User.objects.create_user("anna", "a@example.com", "x"))
    client.post(_link(), {"voto": "2"})
    assert _attivita(t)[0].tipo.nome == "Chiamata"


def test_guida_online_di_una_sola_azienda(client, superuser, scena):
    alfa, _ = scena
    beta = Azienda.objects.create(nome="Beta", partita_iva="02")
    di_alfa, di_beta = _articolo(alfa, "Stampare in Alfa"), _articolo(beta, "Stampare in Beta")
    pagina = client.get("/helpdesk/guida/").content.decode()
    assert di_alfa.titolo in pagina and di_beta.titolo not in pagina    # con più aziende: la prima, da sola
    pagina = client.get("/helpdesk/guida/", {"azienda": beta.pk}).content.decode()
    assert di_beta.titolo in pagina and di_alfa.titolo not in pagina
    assert f'name="azienda" value="{beta.pk}"' in pagina               # la ricerca resta nella stessa guida
    risultati = client.get("/helpdesk/guida/cerca/", {"q": "stampare", "azienda": beta.pk}).json()["articoli"]
    assert [a["titolo"] for a in risultati] == ["Stampare in Beta"]
    assert client.get("/helpdesk/guida/", {"azienda": 999}).status_code == 404
    assert f"/helpdesk/guida/?azienda={beta.pk}" in client.get(f"/helpdesk/guida/{di_beta.pk}/").content.decode()
    html = client.get(f"/helpdesk/articoli/{di_alfa.pk}/").content.decode()     # il link nell'app
    assert "Guida online" in html and f"/helpdesk/guida/?azienda={alfa.pk}" in html
