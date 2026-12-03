import datetime
from email.message import EmailMessage

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from assistenza import instradamento, sla
from assistenza.models import Contratto, DatiTicket, PoliticaSLA, Supporto
from contatti.models import Contatto
from core import chatter, parametri
from core.models import Azienda
from helpdesk.models import Team, Ticket
from progetti.models import Progetto


def _ora(*a):
    return timezone.make_aware(datetime.datetime(*a))


@pytest.fixture
def scena(db):
    import helpdesk
    from pathlib import Path

    from django.core.management import call_command
    call_command("loaddata", str(Path(helpdesk.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    azienda = Azienda.objects.get(pk=1)
    luca, sara, piero = (User.objects.create_user(n, f"{n}@example.com", "x") for n in ("luca", "sara", "piero"))
    team = Team.objects.create(nome="Sviluppo gestionale")
    team.membri.add(luca, sara)
    cliente = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", email="it@rossi.it", cliente=True)
    referente = Contatto.objects.create(azienda=azienda, nome="Anna Rossi", tipo="persona", societa=cliente,
                                        email="anna@rossi.it")
    progetto = Progetto.objects.create(azienda=azienda, nome="Gestionale Rossi", cliente=cliente, responsabile=piero)
    politica = PoliticaSLA.objects.create(nome="Premium", ore_lavorative=False, risposta_media=2, risoluzione_media=10,
                                          risposta_alta=1, risoluzione_alta=4)
    contratto = Contratto.objects.create(azienda=azienda, nome="Premium 2026", cliente=cliente, politica=politica,
                                         inizio=datetime.date(2026, 1, 1))
    supporto = Supporto.objects.create(azienda=azienda, progetto=progetto, team=team, responsabile=sara)
    return {"azienda": azienda, "luca": luca, "sara": sara, "team": team, "cliente": cliente, "referente": referente,
            "progetto": progetto, "contratto": contratto, "supporto": supporto, "politica": politica}


def test_ore_lavorative():
    politica = PoliticaSLA(nome="x", inizio_giornata=datetime.time(9), fine_giornata=datetime.time(18))
    assert sla.aggiungi_ore(_ora(2026, 10, 30, 17), 2, politica) == _ora(2026, 11, 2, 10)      # venerdì → lunedì
    assert sla.aggiungi_ore(_ora(2026, 10, 31, 12), 1, politica) == _ora(2026, 11, 2, 10)      # sabato → lunedì
    assert sla.aggiungi_ore(_ora(2026, 10, 29, 7), 9, politica) == _ora(2026, 10, 29, 18)      # prima dell'apertura
    assert sla.aggiungi_ore(_ora(2026, 10, 29, 10), 20, politica) == _ora(2026, 11, 2, 12)      # gio 8 + ven 9 + lun 3
    politica.ore_lavorative = False
    assert sla.aggiungi_ore(_ora(2026, 10, 30, 17), 2, politica) == _ora(2026, 10, 30, 19)


def test_contratto_valido(scena):
    assert Contratto.valido_per(scena["referente"]) == scena["contratto"]                     # la persona dell'azienda
    Contratto.objects.filter(pk=scena["contratto"].pk).update(fine=datetime.date(2026, 6, 30))
    assert Contratto.valido_per(scena["cliente"], datetime.date(2026, 10, 1)) is None
    assert Contratto.valido_per(None) is None


def test_ticket_del_progetto_al_suo_team_con_le_scadenze_del_contratto(scena):
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Errore nel salvataggio",
                                   contatto=scena["referente"])
    ticket.refresh_from_db()
    dati = DatiTicket.objects.get(ticket=ticket)
    assert dati.progetto == scena["progetto"]                                       # l'unico progetto del cliente
    assert ticket.team == scena["team"] and ticket.assegnatario == scena["sara"]
    assert ticket.scadenza_sla == ticket.creato + datetime.timedelta(hours=10)      # contratto Premium, 24 ore
    assert dati.scadenza_risposta == ticket.creato + datetime.timedelta(hours=2)
    assert set(chatter.follower_di(ticket)) >= {scena["luca"], scena["sara"]}
    ticket.priorita = Ticket.ALTA
    ticket.save()
    ticket.refresh_from_db()
    assert ticket.scadenza_sla == ticket.creato + datetime.timedelta(hours=4)


def test_senza_responsabile_il_meno_carico(scena):
    Supporto.objects.filter(pk=scena["supporto"].pk).update(responsabile=None)
    Ticket.objects.create(azienda=scena["azienda"], oggetto="Vecchio", assegnatario=scena["luca"])
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Nuovo", contatto=scena["cliente"])
    ticket.refresh_from_db()
    assert ticket.assegnatario == scena["sara"]                                       # luca ne ha già uno aperto


def test_senza_progetto_unico_niente_instradamento(scena):
    Progetto.objects.create(azienda=scena["azienda"], nome="App mobile", cliente=scena["cliente"])
    altro = Supporto.objects.create(azienda=scena["azienda"], progetto=Progetto.objects.get(nome="App mobile"))
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Quale?", contatto=scena["cliente"])
    ticket.refresh_from_db()
    assert DatiTicket.objects.get(ticket=ticket).progetto is None and ticket.team is None
    instradamento.instrada(ticket, progetto=altro.progetto, forza=True)
    assert DatiTicket.objects.get(ticket=ticket).progetto == altro.progetto


def test_scelte_manuali_non_si_toccano(scena):
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Già assegnato", contatto=scena["cliente"],
                                   assegnatario=scena["luca"])
    ticket.refresh_from_db()
    assert ticket.assegnatario == scena["luca"]


def test_ticket_da_email_al_progetto(scena):
    from helpdesk.email import apri_ticket
    parametri.scrivi("helpdesk.indirizzo_helpdesk", "assistenza@noi.it")
    Team.objects.create(nome="Aaa primo team")
    msg = EmailMessage()
    msg["Subject"], msg["To"], msg["From"] = "Non funziona la stampa", "assistenza@noi.it", "anna@rossi.it"
    ticket = apri_ticket(msg, "anna@rossi.it")
    ticket.refresh_from_db()
    assert ticket.team == scena["team"] and DatiTicket.objects.get(ticket=ticket).canale == "email"


def test_prima_risposta(scena):
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Domanda", contatto=scena["cliente"])
    chatter.scrivi(ticket, scena["sara"], "Nota interna", tipo="nota")
    assert DatiTicket.objects.get(ticket=ticket).risposta_il is None
    chatter.scrivi(ticket, scena["sara"], "Ciao, ci guardiamo subito.")
    assert DatiTicket.objects.get(ticket=ticket).risposta_il is not None


def test_schede_su_ticket_e_progetto(client, scena):
    client.force_login(User.objects.create_superuser("root", "r@example.com", "x"))
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Scheda", contatto=scena["cliente"])
    html = client.get(f"/helpdesk/ticket/{ticket.pk}/").content.decode()
    assert "Assistenza" in html and "Gestionale Rossi" in html and "Prima risposta entro" in html
    html = client.get(f"/progetti/progetti/{scena['progetto'].pk}/").content.decode()
    assert "Assistenza clienti" in html and "Sviluppo gestionale" in html


def test_segnali_fermi_senza_tabelle_o_con_modulo_disattivato(db, monkeypatch):
    from assistenza import segnali
    from core.models import Modulo
    monkeypatch.setattr(segnali, "_pronte", False)
    monkeypatch.setattr(segnali.connection.introspection, "table_names", lambda *a, **k: [])
    assert not segnali.attiva()                                     # migrazioni non ancora applicate
    monkeypatch.undo()
    assert segnali.attiva()
    Modulo.objects.update_or_create(slug="assistenza", defaults={"nome": "Assistenza", "disattivato": True})
    assert not segnali.attiva()


def test_riaperto_dal_cliente_le_scadenze_del_contratto_ripartono(scena, settings, tmp_path):
    from core.chatter import entrata
    from helpdesk.models import FaseTicket
    settings.EMAIL_RISPOSTE, settings.PRIVATE_MEDIA_ROOT = "risposte@example.com", tmp_path
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Lento", contatto=scena["referente"],
                                   email_cliente="anna@rossi.it")
    m = chatter.scrivi(ticket, scena["sara"], "Sistemato, ci dica")
    m.refresh_from_db()
    ticket.refresh_from_db()
    ticket.fase = FaseTicket.objects.filter(chiusa=True).first()
    ticket.save()
    Ticket.objects.filter(pk=ticket.pk).update(scadenza_sla=timezone.now() - datetime.timedelta(days=2),
                                               sla_avvisato=True)
    risposta = EmailMessage()
    risposta["From"], risposta["To"], risposta["Subject"] = "anna@rossi.it", "risposte@example.com", "Re: Lento"
    risposta["Message-ID"], risposta["In-Reply-To"] = "<a1@rossi.it>", m.message_id
    risposta.set_content("È di nuovo lento")
    assert entrata.ricevi(risposta.as_bytes()).stato == "abbinata"
    ticket.refresh_from_db()
    assert not ticket.fase.chiusa and not ticket.sla_avvisato
    assert ticket.scadenza_sla == ticket.riaperto_il + datetime.timedelta(hours=10)   # contratto Premium, da adesso
    assert DatiTicket.objects.get(ticket=ticket).scadenza_risposta == ticket.riaperto_il + datetime.timedelta(hours=2)


def test_contratto_scaduto_nel_supporto_non_vale(scena):
    gold = PoliticaSLA.objects.create(nome="Gold", ore_lavorative=False, risposta_media=1, risoluzione_media=2)
    vecchio = Contratto.objects.create(azienda=scena["azienda"], nome="Gold 2024", cliente=scena["cliente"],
                                       politica=gold, inizio=datetime.date(2024, 1, 1), fine=datetime.date(2024, 12, 31))
    assert not vecchio.valido() and vecchio.valido(datetime.date(2024, 6, 1))
    Supporto.objects.filter(pk=scena["supporto"].pk).update(contratto=vecchio)
    supporto = Supporto.objects.get(pk=scena["supporto"].pk)
    assert supporto.contratto_valido() == scena["contratto"]                      # vale quello in corso del cliente
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Dopo la scadenza", contatto=scena["referente"])
    ticket.refresh_from_db()
    assert ticket.scadenza_sla == ticket.creato + datetime.timedelta(hours=10)     # Premium, non i tempi di Gold
    Contratto.objects.filter(pk=scena["contratto"].pk).update(attivo=False)
    assert supporto.contratto_valido() is None


def _persona(nome, *permessi):
    from django.contrib.auth.models import Permission
    u = User.objects.create_user(nome, f"{nome}@example.com", "x")
    for p in permessi:
        app, codename = p.split(".")
        u.user_permissions.add(Permission.objects.get(content_type__app_label=app, codename=codename))
    return User.objects.get(pk=u.pk)


def test_progetto_del_ticket_scelto_dalla_scheda(client, scena):
    app = Progetto.objects.create(azienda=scena["azienda"], nome="App mobile", cliente=scena["cliente"])
    Supporto.objects.create(azienda=scena["azienda"], progetto=app)                 # due progetti: nessuno da solo
    segreto = Progetto.objects.create(azienda=scena["azienda"], nome="Progetto riservato", cliente=scena["cliente"])
    bianchi = Contatto.objects.create(azienda=scena["azienda"], nome="Bianchi Spa", cliente=True)
    altrui = Progetto.objects.create(azienda=scena["azienda"], nome="Sito Bianchi", cliente=bianchi)
    luca = _persona("luca2", "helpdesk.view_ticket", "helpdesk.change_ticket", "assistenza.view_datiticket",
                    "assistenza.change_datiticket", "progetti.view_progetto", "progetti.add_compito")
    for p in (scena["progetto"], app, altrui):
        p.membri.add(luca)
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Quale progetto?", contatto=scena["cliente"])
    assert DatiTicket.objects.get(ticket=ticket).progetto is None
    client.force_login(luca)
    url = f"/helpdesk/ticket/{ticket.pk}/"
    html = client.get(url).content.decode()
    assert "Progetto del ticket" in html and "Crea compito di sviluppo" not in html
    assert f'value="{app.pk}"' in html and f'value="{scena["progetto"].pk}"' in html
    assert "Sito Bianchi" not in html and "Progetto riservato" not in html        # altro cliente, o non lo vede

    scegli = f"/assistenza/ticket/{ticket.pk}/progetto/"
    for vietato in (altrui, segreto):
        r = client.post(scegli, {"progetto": vietato.pk}, follow=True)
        assert "Scegli uno dei progetti del cliente del ticket." in r.content.decode()
        assert DatiTicket.objects.get(ticket=ticket).progetto is None
    r = client.post(scegli, {"progetto": app.pk}, follow=True)
    assert "Ticket collegato al progetto App mobile." in r.content.decode()
    assert DatiTicket.objects.get(ticket=ticket).progetto == app
    assert "Crea compito di sviluppo" in r.content.decode()                       # ora il compito si può creare
    voce = chatter.messaggi_di(ticket).filter(tipo="tracciamento").first()
    assert voce.modifiche == [{"campo": "progetto", "label": "Progetto", "prima": "—", "dopo": "App mobile"}]
    client.post(scegli, {"progetto": ""})
    assert DatiTicket.objects.get(ticket=ticket).progetto is None


def test_progetto_del_ticket_solo_a_chi_modifica(client, scena):
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Sola lettura", contatto=scena["cliente"])
    for chi in (_persona("lettore", "helpdesk.view_ticket", "assistenza.view_datiticket", "progetti.view_progetto"),
                _persona("lettore2", "helpdesk.view_ticket", "assistenza.view_datiticket",
                         "assistenza.change_datiticket", "progetti.view_progetto")):   # il ticket non lo modifica
        client.force_login(chi)
        assert "Progetto del ticket" not in client.get(f"/helpdesk/ticket/{ticket.pk}/").content.decode()
        assert client.post(f"/assistenza/ticket/{ticket.pk}/progetto/", {"progetto": ""}).status_code == 403
    assert DatiTicket.objects.get(ticket=ticket).progetto == scena["progetto"]


def test_cambiando_il_cliente_il_progetto_si_toglie(scena):
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Cliente sbagliato", contatto=scena["referente"])
    assert DatiTicket.objects.get(ticket=ticket).progetto == scena["progetto"]
    ticket.contatto = scena["cliente"]                                    # l'azienda della persona: il progetto resta
    ticket.save()
    assert DatiTicket.objects.get(ticket=ticket).progetto == scena["progetto"]
    bianchi = Contatto.objects.create(azienda=scena["azienda"], nome="Bianchi Spa", cliente=True)
    ticket.contatto = bianchi
    ticket.save()
    assert DatiTicket.objects.get(ticket=ticket).progetto is None
    assert chatter.messaggi_di(ticket).filter(tipo="tracciamento").first().modifiche[0]["dopo"] == "—"
    ticket.contatto = scena["referente"]                                  # di nuovo Rossi: si ricollega da solo
    ticket.save()
    assert DatiTicket.objects.get(ticket=ticket).progetto == scena["progetto"]


def test_festivita_e_patrono_non_contano(scena):
    politica = PoliticaSLA(nome="x", inizio_giornata=datetime.time(9), fine_giornata=datetime.time(18))
    # lunedì 7 dicembre 2026 alle 17: martedì 8 è l'Immacolata, si riprende mercoledì 9
    assert sla.aggiungi_ore(_ora(2026, 12, 7, 17), 2, politica) == _ora(2026, 12, 9, 10)
    # giovedì 2 aprile 2026 alle 17: venerdì 3 lavorativo, lunedì 6 è Pasquetta
    assert sla.aggiungi_ore(_ora(2026, 4, 3, 17), 2, politica) == _ora(2026, 4, 7, 10)
    azienda = scena["azienda"]
    assert sla.aggiungi_ore(_ora(2026, 10, 2, 17), 2, politica, azienda) == _ora(2026, 10, 5, 10)
    parametri.scrivi("personale.patrono_giorno", 5, azienda)                # San ... il 5 ottobre, un lunedì
    parametri.scrivi("personale.patrono_mese", 10, azienda)
    assert sla.aggiungi_ore(_ora(2026, 10, 2, 17), 2, politica, azienda) == _ora(2026, 10, 6, 10)
    assert sla.aggiungi_ore(_ora(2026, 10, 2, 17), 2, politica) == _ora(2026, 10, 5, 10)   # senza azienda: nessun patrono


def test_la_politica_controlla_giorni_e_orari(client, scena):
    from django.core.exceptions import ValidationError
    for giorni, inizio, fine, campo in (("", datetime.time(9), datetime.time(18), "giorni"),
                                        ("0,1,7", datetime.time(9), datetime.time(18), "giorni"),
                                        ("lun,mar", datetime.time(9), datetime.time(18), "giorni"),
                                        ("0,1,2", datetime.time(18), datetime.time(9), "fine_giornata")):
        with pytest.raises(ValidationError) as errore:
            PoliticaSLA(nome="Sbagliata", giorni=giorni, inizio_giornata=inizio, fine_giornata=fine).full_clean()
        assert campo in errore.value.message_dict
    PoliticaSLA(nome="Notte", giorni="5,6", ore_lavorative=False, inizio_giornata=datetime.time(18),
                fine_giornata=datetime.time(9)).full_clean()                 # sulle 24 ore la fascia non conta
    client.force_login(User.objects.create_superuser("root", "r@example.com", "x"))
    r = client.post("/assistenza/politiche/nuovo/", {
        "nome": "Weekend", "ore_lavorative": "on", "giorni": "8", "inizio_giornata": "09:00", "fine_giornata": "18:00",
        **{f"{t}_{p}": 1 for t in ("risposta", "risoluzione") for p in ("urgente", "alta", "media", "bassa")}})
    assert r.status_code == 200 and "Non sono giorni: 8" in r.content.decode()
    assert not PoliticaSLA.objects.filter(nome="Weekend").exists()


def test_messaggi_automatici_e_di_chi_chiede_non_sono_la_prima_risposta(scena):
    from assistenza.segnali import messaggi_automatici
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Dal collega", contatto=scena["cliente"],
                                   email_cliente="SARA@example.com")      # l'ha aperto Sara scrivendo all'helpdesk
    chatter.scrivi(ticket, scena["sara"], "La stampante del magazzino non va")
    assert DatiTicket.objects.get(ticket=ticket).risposta_il is None
    with messaggi_automatici():
        chatter.scrivi(ticket, scena["luca"], "Buone notizie: …")
    assert DatiTicket.objects.get(ticket=ticket).risposta_il is None
    chatter.scrivi(ticket, scena["luca"], "Ci penso io")
    assert DatiTicket.objects.get(ticket=ticket).risposta_il is not None


def test_riaperto_la_prima_risposta_si_aspetta_di_nuovo(scena):
    from helpdesk.models import FaseTicket
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Torna", contatto=scena["referente"])
    chatter.scrivi(ticket, scena["sara"], "Fatto")
    assert DatiTicket.objects.get(ticket=ticket).risposta_il is not None
    ticket.refresh_from_db()
    ticket.fase = FaseTicket.objects.filter(chiusa=True).first()
    ticket.save()
    ticket.fase = FaseTicket.objects.filter(chiusa=False).first()
    ticket.save()
    dati = DatiTicket.objects.get(ticket=ticket)
    assert dati.risposta_il is None and dati.scadenza_risposta == ticket.riaperto_il + datetime.timedelta(hours=2)


def test_senza_contratto_tornano_le_ore_dell_helpdesk(scena):
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Contratto", contatto=scena["referente"])
    ticket.refresh_from_db()
    assert ticket.scadenza_sla == ticket.creato + datetime.timedelta(hours=10)      # Premium
    bianchi = Contatto.objects.create(azienda=scena["azienda"], nome="Bianchi Spa", cliente=True)
    ticket.contatto = bianchi                                             # nessun contratto: le 24 ore dell'helpdesk
    ticket.save()
    ticket.refresh_from_db()
    dati = DatiTicket.objects.get(ticket=ticket)
    assert ticket.scadenza_sla == ticket.creato + datetime.timedelta(hours=24) and dati.scadenza_risposta is None


def test_senza_progetto_vale_il_contratto_del_cliente(scena):
    Progetto.objects.create(azienda=scena["azienda"], nome="App mobile", cliente=scena["cliente"])
    Supporto.objects.create(azienda=scena["azienda"], progetto=Progetto.objects.get(nome="App mobile"))
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Quale?", contatto=scena["cliente"])
    ticket.refresh_from_db()
    assert DatiTicket.objects.get(ticket=ticket).progetto is None
    assert ticket.scadenza_sla == ticket.creato + datetime.timedelta(hours=10)      # Premium, anche senza progetto


def test_prima_risposta_scaduta_in_rosso_nel_riepilogo_e_nella_dashboard(client, rf, scena):
    from assistenza import dashboard, riepilogo
    root = User.objects.create_superuser("root", "r@example.com", "x")
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Nessuno risponde", contatto=scena["cliente"])
    DatiTicket.objects.filter(ticket=ticket).update(scadenza_risposta=timezone.now() - datetime.timedelta(hours=1))
    client.force_login(root)
    assert "scaduta il" in client.get(f"/helpdesk/ticket/{ticket.pk}/").content.decode()
    request = rf.get("/")
    request.user, request.azienda = root, scena["azienda"]
    (voce,) = riepilogo.voci(request, timezone.now(), timezone.localdate())
    assert voce["numero"] == 1 and voce["urgente"]
    assert dashboard.kpi(request)["kpi"][0]["valore"] == 1
    chatter.scrivi(ticket, scena["sara"], "Eccoci")
    assert riepilogo.voci(request, timezone.now(), timezone.localdate())[0]["numero"] == 0


def test_link_del_supporto_solo_a_chi_puo(client, scena):
    lettore = _persona("lettore3", "progetti.view_progetto", "progetti.vedi_tutti_progetti", "assistenza.view_supporto")
    client.force_login(lettore)
    html = client.get(f"/progetti/progetti/{scena['progetto'].pk}/").content.decode()
    assert "Sviluppo gestionale" in html                                  # la sezione c'è, senza «Modifica»
    assert f"/assistenza/supporto/{scena['supporto'].pk}/modifica/" not in html
    nuovo = Progetto.objects.create(azienda=scena["azienda"], nome="Senza assistenza", cliente=scena["cliente"])
    html = client.get(f"/progetti/progetti/{nuovo.pk}/").content.decode()
    assert "non ha ancora l'assistenza" in html and "Attivala" not in html and "/assistenza/supporto/nuovo/" not in html
    capo = _persona("capo3", "progetti.view_progetto", "progetti.vedi_tutti_progetti", "assistenza.view_supporto",
                    "assistenza.add_supporto", "assistenza.change_supporto")
    client.force_login(capo)
    assert "Attivala" in client.get(f"/progetti/progetti/{nuovo.pk}/").content.decode()
    assert f"/assistenza/supporto/{scena['supporto'].pk}/modifica/" in \
        client.get(f"/progetti/progetti/{scena['progetto'].pk}/").content.decode()


def test_tolto_il_progetto_le_scadenze_seguono(client, scena):
    gold = PoliticaSLA.objects.create(nome="Gold", ore_lavorative=False, risposta_media=1, risoluzione_media=3)
    del_progetto = Contratto.objects.create(azienda=scena["azienda"], nome="Gold progetto", politica=gold,
                                            cliente=scena["cliente"], inizio=datetime.date(2026, 1, 1))
    Supporto.objects.filter(pk=scena["supporto"].pk).update(contratto=del_progetto)
    Contratto.objects.filter(pk=scena["contratto"].pk).update(attivo=False)            # il cliente non ne ha altri
    ticket = Ticket.objects.create(azienda=scena["azienda"], oggetto="Progetto", contatto=scena["referente"])
    ticket.refresh_from_db()
    assert ticket.scadenza_sla == ticket.creato + datetime.timedelta(hours=3)          # Gold, dal supporto
    Contratto.objects.filter(pk=del_progetto.pk).update(cliente=Contatto.objects.create(
        azienda=scena["azienda"], nome="Altro cliente", cliente=True))                 # non vale più per Rossi
    luca = _persona("luca4", "helpdesk.view_ticket", "helpdesk.change_ticket", "assistenza.view_datiticket",
                    "assistenza.change_datiticket", "progetti.view_progetto", "progetti.vedi_tutti_progetti")
    client.force_login(luca)
    client.post(f"/assistenza/ticket/{ticket.pk}/progetto/", {"progetto": ""})
    ticket.refresh_from_db()
    assert DatiTicket.objects.get(ticket=ticket).progetto is None
    assert ticket.scadenza_sla == ticket.creato + datetime.timedelta(hours=24)         # le ore dell'helpdesk
    assert DatiTicket.objects.get(ticket=ticket).scadenza_risposta is None
