import datetime
import re
import uuid
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils import timezone

import calendario
from calendario import prenotazioni
from calendario.models import Evento, OrarioAppuntamento, Prenotazione, TipoAppuntamento
from contatti.models import Contatto
from core.models import Azienda, TokenApi
from core.registry import manifest
from core.registry.groups import crea_gruppi


def _lunedi_prossimo():
    oggi = timezone.localdate()
    return oggi + datetime.timedelta(days=7 - oggi.weekday())


def _alle(giorno, ora, minuti=0):
    return timezone.make_aware(datetime.datetime.combine(giorno, datetime.time(ora, minuti)))


@pytest.fixture
def tipo(db):
    anna = User.objects.create_user("anna", "anna@example.com", "x")
    bruno = User.objects.create_user("bruno", "bruno@example.com", "x")
    t = TipoAppuntamento.objects.create(azienda=Azienda.objects.get(pk=1), nome="Consulenza", codice="consulenza",
                                        durata=30, pausa=0, preavviso=0, giorni_avanti=14, luogo="Sede")
    t.operatori.add(anna, bruno)
    OrarioAppuntamento.objects.create(tipo=t, giorno=0, dalle=datetime.time(9), alle=datetime.time(11))
    return t


def test_fasce_al_netto_degli_eventi(tipo):
    lun = _lunedi_prossimo()
    fasce = [f for f in prenotazioni.fasce(tipo) if timezone.localdate(f[0]) == lun]
    assert [timezone.localtime(i).strftime("%H:%M") for i, _ in fasce] == ["09:00", "09:30", "10:00", "10:30"]
    anna, bruno = tipo.operatori.order_by("username")
    for u in (anna, bruno):                                  # tutti e due occupati dalle 9 alle 10
        e = Evento.objects.create(azienda=tipo.azienda, titolo="Riunione", inizio=_alle(lun, 9), fine=_alle(lun, 10), organizzatore=u)
    e.partecipanti.add(anna)
    fasce = dict(f for f in prenotazioni.fasce(tipo) if timezone.localdate(f[0]) == lun)
    assert sorted(timezone.localtime(i).strftime("%H:%M") for i in fasce) == ["10:00", "10:30"]
    # nessuna fascia di domenica o oltre i giorni prenotabili
    assert all(timezone.localdate(i).weekday() == 0 for i, _ in prenotazioni.fasce(tipo))


def test_prenotazione_crea_evento_contatto_e_manda_conferma(tipo, settings):
    lun = _lunedi_prossimo()
    p = prenotazioni.prenota(tipo, _alle(lun, 9), "Mario Rossi", "mario@example.com", "333", "Rossi srl", "Vorrei info")
    assert p.evento.titolo == "Consulenza: Mario Rossi" and p.evento.contatti.get() == p.contatto
    assert p.contatto.email == "mario@example.com" and p.contatto.tipo == Contatto.PERSONA
    assert p.operatore in p.evento.partecipanti.all()
    # il secondo alla stessa ora va all'altro operatore, il terzo trova pieno
    q = prenotazioni.prenota(tipo, _alle(lun, 9), "Luca", "MARIO@example.com")
    assert q.operatore != p.operatore and q.contatto == p.contatto      # contatto ritrovato dall'email
    with pytest.raises(Exception, match="non è più libero"):
        prenotazioni.prenota(tipo, _alle(lun, 9), "Terzo", "t@example.com")
    with pytest.raises(Exception):
        prenotazioni.prenota(tipo, _alle(lun, 9, 15), "Fuori fascia", "f@example.com")
    mail.outbox.clear()
    prenotazioni.invia_conferma(p.pk)
    m = mail.outbox[0]
    assert m.to == ["mario@example.com"] and "confermato" in m.subject and "/calendario/prenotazione/" in m.body
    assert m.attachments[0][0] == "appuntamento.ics"


def test_opportunita_con_il_crm(tipo, settings):
    from django.apps import apps
    if not apps.is_installed("crm"):
        pytest.skip("CRM non installato")
    from crm.models import FaseCrm, Opportunita
    FaseCrm.objects.get_or_create(nome="Nuova", defaults={"ordine": 1})
    tipo.crea_opportunita = True
    tipo.save()
    p = prenotazioni.prenota(tipo, _alle(_lunedi_prossimo(), 10), "Gina", "gina@example.com", societa="Gina spa")
    o = Opportunita.objects.get(pk=p.opportunita_id)
    assert o.contatto == p.contatto and o.commerciale == p.operatore and "Prenotazione online" in o.origine


def test_pagina_pubblica_e_annullamento(client, tipo, settings):
    lun = _lunedi_prossimo()
    url = reverse("calendario:prenota", args=["consulenza"])
    r = client.get(url, {"giorno": lun.isoformat()})
    assert r.status_code == 200 and "09:30" in r.content.decode()
    inizio = timezone.localtime(_alle(lun, 9, 30)).isoformat()
    r = client.post(url, {"giorno": lun.isoformat(), "inizio": inizio, "nome": "Sara", "email": "sara@example.com"})
    assert "Prenotazione confermata" in r.content.decode()
    p = Prenotazione.objects.get(email="sara@example.com")
    # il robot che riempie il campo trappola non prenota
    client.post(url, {"inizio": inizio, "nome": "Bot", "email": "bot@example.com", "sito": "x"})
    assert not Prenotazione.objects.filter(email="bot@example.com").exists()
    link = prenotazioni.link(p)
    r = client.post(link.replace(settings.SITO_URL, ""), {"azione": "annulla", "motivo": "imprevisto"})
    p.refresh_from_db()
    assert p.stato == Prenotazione.ANNULLATA and p.evento is None and "annullato" in r.content.decode()
    assert any("annullato" in m.subject for m in mail.outbox)          # l'operatore è avvisato
    assert client.get("/calendario/prenotazione/falso/").status_code == 400
    # le pagine interne: tipo e prenotazione annullata
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    for interna in [f"/calendario/tipi-appuntamento/{tipo.pk}/", f"/calendario/prenotazioni/{p.pk}/", "/calendario/prenotazioni/"]:
        assert client.get(interna).status_code == 200, interna
    tipo.attivo = False
    tipo.save()
    assert client.get(url).status_code == 404


def test_promemoria_ai_clienti(tipo):
    lun = _lunedi_prossimo()
    p = prenotazioni.prenota(tipo, _alle(lun, 9), "Ugo", "ugo@example.com")
    mail.outbox.clear()
    assert prenotazioni.promemoria_clienti(adesso=_alle(lun, 9) - datetime.timedelta(days=2)) == 0
    assert prenotazioni.promemoria_clienti(adesso=_alle(lun, 9) - datetime.timedelta(hours=20)) == 1
    assert mail.outbox[0].to == ["ugo@example.com"] and "Promemoria" in mail.outbox[0].subject
    assert prenotazioni.promemoria_clienti(adesso=_alle(lun, 9) - datetime.timedelta(hours=19)) == 0
    p.refresh_from_db()
    assert p.promemoria_inviato


def test_annullata_da_noi_avvisa_il_cliente(tipo):
    p = prenotazioni.prenota(tipo, _alle(_lunedi_prossimo(), 10), "Ivo", "ivo@example.com")
    mail.outbox.clear()
    prenotazioni.annulla(p, da_cliente=False, motivo="operatore malato")
    destinatari = [m.to[0] for m in mail.outbox]
    assert "ivo@example.com" in destinatari
    cliente = next(m for m in mail.outbox if m.to == ["ivo@example.com"])
    assert "operatore malato" in cliente.body and cliente.attachments[0][0] == "annullato.ics"
    # l'operatore riceve un'email sola, l'avviso con il file che toglie l'appuntamento dal suo calendario
    assert sorted(destinatari) == sorted(["ivo@example.com", p.operatore.email])
    operatore = next(m for m in mail.outbox if m.to == [p.operatore.email])
    nome, allegato, _ = operatore.attachments[0]
    assert nome == "annullato.ics" and "METHOD:CANCEL" in allegato and allegato.count("STATUS:CANCELLED") == 1


# ---------- l'evento di una prenotazione segue la prenotazione ----------

@pytest.fixture
def gruppi(db):
    crea_gruppi(manifest.leggi(Path(calendario.__file__).parent))


def _con_gruppo(nome, gruppo):
    u = User.objects.create_user(nome, f"{nome}@example.com", "x")
    u.groups.add(Group.objects.get(name=gruppo))
    return User.objects.get(pk=u.pk)


def _ada(utente, azienda):
    from ai import strumenti
    return strumenti.Contesto(utente=utente, azienda=azienda)


def _api(utente):
    _, token = TokenApi.genera(utente, "t")
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}


def _liberi(tipo, quando):
    return dict(prenotazioni.fasce(tipo, dal=timezone.localdate(quando), giorni=0)).get(quando, [])


def test_l_evento_di_una_prenotazione_non_si_elimina_dal_calendario(client, tipo, gruppi):
    """Eliminato dal Calendario, l'evento lasciava la prenotazione «Confermata» e l'orario di nuovo prenotabile: ora
    non si elimina, dalla pagina, dalla API e da Ada, e il motivo dice di annullare la prenotazione."""
    from ai.strumenti import ErroreStrumento, scritture
    lun = _lunedi_prossimo()
    p = prenotazioni.prenota(tipo, _alle(lun, 9), "Mario Rossi", "mario@example.com")
    lavoro = _con_gruppo("carla", "Calendario / Utente")
    p.evento.partecipanti.add(lavoro)                   # tra i partecipanti: l'evento lo potrebbe eliminare
    client.force_login(lavoro)
    url = f"/calendario/eventi/{p.evento_id}/elimina/"
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert "«Annulla e avvisa il cliente»" in finestra and "Mario Rossi" in finestra and "hx-post" not in finestra
    risposta = client.post(url, follow=True)
    assert [m.level_tag for m in risposta.context["messages"]] == ["error"]
    root = User.objects.create_superuser("root", "r@x.it", "x")
    risposta = client.delete(f"/api/v1/calendario/eventi/{p.evento_id}/", **_api(root))
    assert risposta.status_code == 409 and "«Annulla e avvisa il cliente»" in risposta.json()["detail"]
    with pytest.raises(ErroreStrumento, match="Annulla e avvisa il cliente"):
        scritture.anteprima_elimina(_ada(lavoro, tipo.azienda), "calendario.eventi", p.evento_id)
    p.refresh_from_db()
    assert p.evento is not None and p.stato == Prenotazione.CONFERMATA
    assert p.operatore not in _liberi(tipo, _alle(lun, 9))                 # l'orario resta suo
    altro = Evento.objects.create(azienda=tipo.azienda, titolo="Riunione", inizio=_alle(lun, 14), fine=_alle(lun, 15),
                                  organizzatore=lavoro)
    client.post(f"/calendario/eventi/{altro.pk}/elimina/")                  # gli altri eventi si eliminano
    assert not Evento.objects.filter(pk=altro.pk).exists()
    prenotazioni.annulla(p, da_cliente=False)                               # annullando, l'evento sparisce
    assert not Evento.objects.filter(titolo="Consulenza: Mario Rossi").exists()


def test_l_orario_dell_evento_di_una_prenotazione_non_si_cambia_dal_calendario(client, tipo, gruppi):
    """Spostato dal Calendario, l'evento lasciava la prenotazione all'orario di prima (promemoria al cliente compreso):
    ora inizio, fine e «Tutto il giorno» non si cambiano, dal form, dalla API e da Ada; il resto sì."""
    from ai.strumenti import ErroreStrumento, scritture
    lun = _lunedi_prossimo()
    p = prenotazioni.prenota(tipo, _alle(lun, 9), "Mario Rossi", "mario@example.com")
    lavoro = _con_gruppo("carla", "Calendario / Utente")
    p.evento.partecipanti.add(lavoro)                   # tra i partecipanti: l'evento lo potrebbe cambiare
    client.force_login(lavoro)
    url = f"/calendario/eventi/{p.evento_id}/modifica/"
    pagina = client.get(url).content.decode()
    assert "si gestisce dalla prenotazione" in pagina
    for nome in ("inizio", "fine", "tutto_il_giorno"):
        campo = re.search(rf'<input[^>]*name="{nome}"[^>]*>', pagina).group(0)
        assert "disabled" in campo, nome
    dati = {"titolo": "Consulenza: Mario Rossi", "luogo": "Sala 2", "promemoria": "15",
            "partecipanti": [p.operatore_id, lavoro.pk]}
    altra_ora = {"inizio": _alle(lun, 10).strftime("%Y-%m-%d %H:%M"), "fine": _alle(lun, 10, 30).strftime("%Y-%m-%d %H:%M")}
    risposta = client.post(url, {**dati, **altra_ora})                      # anche se qualcuno manda l'orario
    assert risposta.status_code == 200 and "si gestisce dalla prenotazione" in risposta.content.decode()
    assert client.post(url, dati).status_code == 302                        # il browser non manda i campi bloccati
    risposta = client.patch(f"/api/v1/calendario/eventi/{p.evento_id}/", {"inizio": _alle(lun, 10).isoformat()},
                            content_type="application/json", **_api(User.objects.create_superuser("root", "r@x.it", "x")))
    assert risposta.status_code == 422 and "si gestisce dalla prenotazione" in str(risposta.json())
    with pytest.raises(ErroreStrumento, match="si gestisce dalla prenotazione"):
        scritture.modifica_record(_ada(lavoro, tipo.azienda), "calendario.eventi", p.evento_id,
                                  {"tutto_il_giorno": True})
    evento = Evento.objects.get(pk=p.evento_id)
    assert (evento.inizio, evento.fine, evento.tutto_il_giorno, evento.luogo) == (_alle(lun, 9), _alle(lun, 9, 30), False, "Sala 2")
    assert p.operatore not in _liberi(tipo, _alle(lun, 9))
    libero = Evento.objects.create(azienda=tipo.azienda, titolo="Riunione", inizio=_alle(lun, 14), fine=_alle(lun, 15),
                                   organizzatore=lavoro)
    assert "si gestisce dalla prenotazione" not in client.get(f"/calendario/eventi/{libero.pk}/modifica/").content.decode()


def test_cambiare_operatore_alla_prenotazione_cambia_l_evento(client, tipo, gruppi):
    """Il nuovo operatore diventa organizzatore e partecipante dell'evento al posto del vecchio: il suo calendario
    risulta occupato, quello del vecchio libero. «Operatore» non si lascia vuoto."""
    lun = _lunedi_prossimo()
    p = prenotazioni.prenota(tipo, _alle(lun, 9), "Mario Rossi", "mario@example.com")
    vecchio = p.operatore
    nuovo = tipo.operatori.exclude(pk=vecchio.pk).get()
    collega = User.objects.create_user("dario", "dario@example.com", "x")
    p.evento.partecipanti.add(collega)                                      # un collega aggiunto all'evento resta
    assert _liberi(tipo, _alle(lun, 9)) == [nuovo]
    client.force_login(_con_gruppo("carla", "Calendario / Utente"))
    url = f"/calendario/prenotazioni/{p.pk}/modifica/"
    assert client.post(url, {"operatore": "", "telefono": "333"}).status_code == 200
    mail.outbox.clear()
    risposta = client.post(url, {"operatore": nuovo.pk, "telefono": "333"})
    assert risposta.status_code == 302
    # il nuovo operatore riceve l'invito, quello di prima la cancellazione, il cliente nulla
    assert sorted((m.to[0], m.subject.split("] ")[1].split(":")[0]) for m in mail.outbox) == sorted(
        [(nuovo.email, "Invito"), (vecchio.email, "Non sei più invitato")])
    p.refresh_from_db()
    evento = Evento.objects.get(pk=p.evento_id)
    assert p.operatore == nuovo and p.telefono == "333"
    assert evento.organizzatore == nuovo and set(evento.partecipanti.all()) == {nuovo, collega}
    assert (evento.inizio, evento.fine) == (p.inizio, p.fine)
    assert _liberi(tipo, _alle(lun, 9)) == [vecchio]


def test_le_prenotazioni_nascono_solo_dalla_pagina_pubblica(client, tipo, gruppi):
    """In Prenotazioni non c'è «Nuovo», nemmeno per il Responsabile (il form senza orario finiva in errore 500), né
    dalla API né da Ada."""
    from ai.strumenti import scritture
    responsabile = _con_gruppo("rita", "Calendario / Responsabile")
    client.force_login(responsabile)
    assert client.get("/calendario/prenotazioni/").context["puo_aggiungere"] is False
    assert client.get("/calendario/prenotazioni/nuovo/").status_code == 403
    dati = {"operatore": responsabile.pk, "telefono": "333", "societa": "", "note": ""}
    assert client.post("/calendario/prenotazioni/nuovo/", dati).status_code == 403
    root = User.objects.create_superuser("root", "r@x.it", "x")
    risposta = client.post("/api/v1/calendario/prenotazioni/", dati, content_type="application/json", **_api(root))
    assert risposta.status_code == 403
    with pytest.raises(PermissionDenied):
        scritture.crea_record(_ada(responsabile, tipo.azienda), "calendario.prenotazioni", dati)
    assert not Prenotazione.objects.exists()


def test_un_evento_tutto_il_giorno_occupa_le_giornate_intere(tipo):
    """Salvato con le sole date (inizio = fine = 00:00) l'evento «Tutto il giorno» non toglieva nessun orario, e uno
    di più giorni lasciava libero l'ultimo: ora occupa le giornate da quella di «Inizio» a quella di «Fine» compresa."""
    lun = _lunedi_prossimo()
    OrarioAppuntamento.objects.create(tipo=tipo, giorno=1, dalle=datetime.time(9), alle=datetime.time(10))
    anna, bruno = tipo.operatori.order_by("username")

    def liberi(giorno):
        return {timezone.localtime(i).strftime("%H:%M"): sorted(o.username for o in chi)
                for i, chi in prenotazioni.fasce(tipo) if timezone.localdate(i) == giorno}
    Evento.objects.create(azienda=tipo.azienda, titolo="Ferie", inizio=_alle(lun, 0), fine=_alle(lun, 0),
                          tutto_il_giorno=True, organizzatore=anna)
    assert liberi(lun) == {o: ["bruno"] for o in ("09:00", "09:30", "10:00", "10:30")}
    sabato = lun - datetime.timedelta(days=2)
    Evento.objects.create(azienda=tipo.azienda, titolo="Trasferta", inizio=_alle(sabato, 0), fine=_alle(lun, 0),
                          tutto_il_giorno=True, organizzatore=bruno)
    assert liberi(lun) == {}
    with pytest.raises(Exception, match="non è più libero"):
        prenotazioni.prenota(tipo, _alle(lun, 9), "Ugo", "ugo@example.com")
    martedi = lun + datetime.timedelta(days=1)                              # il giorno dopo è libero
    assert liberi(martedi) == {"09:00": ["anna", "bruno"], "09:30": ["anna", "bruno"]}


def test_indirizzo_gia_usato_anche_da_un_altra_azienda(tipo):
    """L'«Indirizzo» è unico per tutte le aziende (sta nel link pubblico): l'errore lo dice, invece di far credere che
    il tipo esista nell'azienda in cui si lavora. L'aiuto di «Operatori» dice come si sceglie davvero l'operatore."""
    from django.core.exceptions import ValidationError
    altra = Azienda.objects.create(nome="Altra srl")
    with pytest.raises(ValidationError, match="di questa o di un'altra azienda"):
        TipoAppuntamento(azienda=altra, nome="Consulenza", codice="consulenza").validate_unique()
    aiuto = TipoAppuntamento._meta.get_field("operatori").help_text
    assert "meno prenotazioni confermate" in aiuto and "primo libero" not in aiuto


def test_il_nuovo_operatore_deve_essere_libero(client, tipo, gruppi):
    """Cambiando «Operatore» non si guardava il suo calendario: gli si dava un appuntamento sopra un altro impegno."""
    lun = _lunedi_prossimo()
    p = prenotazioni.prenota(tipo, _alle(lun, 9), "Mario Rossi", "mario@example.com")
    nuovo = tipo.operatori.exclude(pk=p.operatore_id).get()
    Evento.objects.create(azienda=tipo.azienda, titolo="Dal dentista", inizio=_alle(lun, 9, 15), fine=_alle(lun, 10),
                          organizzatore=nuovo)
    client.force_login(_con_gruppo("carla", "Calendario / Utente"))
    url = f"/calendario/prenotazioni/{p.pk}/modifica/"
    mail.outbox.clear()
    risposta = client.post(url, {"operatore": nuovo.pk})
    assert risposta.status_code == 200 and "ha già un impegno in calendario in quell" in risposta.content.decode()
    p.refresh_from_db()
    assert p.operatore != nuovo and mail.outbox == []
    assert client.post(url, {"operatore": p.operatore_id, "telefono": "333"}).status_code == 302   # lo stesso va bene


def test_annulla_e_avvisa_il_cliente_chiede_conferma_e_motivo(client, tipo, gruppi):
    """«Annulla e avvisa il cliente» partiva al primo clic, senza motivo: ora apre una finestra con il motivo
    facoltativo, che arriva nell'email al cliente."""
    p = prenotazioni.prenota(tipo, _alle(_lunedi_prossimo(), 10), "Ivo", "ivo@example.com")
    client.force_login(_con_gruppo("carla", "Calendario / Utente"))
    assert client.get(f"/calendario/prenotazioni/{p.pk}/").context["bottoni_con_testo"] == {"annulla"}
    url = f"/calendario/prenotazioni/{p.pk}/bottone/annulla/"
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert "che il cliente legge nell" in finestra and "Annulla e avvisa il cliente" in finestra
    p.refresh_from_db()
    assert p.stato == Prenotazione.CONFERMATA
    mail.outbox.clear()
    client.post(url, {"testo": "operatore malato"})
    p.refresh_from_db()
    assert p.stato == Prenotazione.ANNULLATA
    cliente = next(m for m in mail.outbox if m.to == ["ivo@example.com"])
    assert "Motivo: operatore malato" in cliente.body


def test_una_prenotazione_confermata_non_si_elimina(client, tipo, gruppi):
    """Eliminata, la prenotazione confermata lasciava l'evento in calendario senza avvisare nessuno: ora si annulla
    prima; eliminando una prenotazione annullata se ne va anche il suo evento, se è rimasto."""
    from ai.strumenti import ErroreStrumento, scritture
    p = prenotazioni.prenota(tipo, _alle(_lunedi_prossimo(), 10), "Ivo", "ivo@example.com")
    responsabile = _con_gruppo("rita", "Calendario / Responsabile")
    client.force_login(responsabile)
    url = f"/calendario/prenotazioni/{p.pk}/elimina/"
    assert "«Annulla e avvisa il cliente»" in client.get(url, HTTP_HX_REQUEST="true").content.decode()
    risposta = client.post(url, follow=True)
    assert [m.level_tag for m in risposta.context["messages"]] == ["error"]
    with pytest.raises(ErroreStrumento, match="Annulla e avvisa il cliente"):
        scritture.anteprima_elimina(_ada(responsabile, tipo.azienda), "calendario.prenotazioni", p.pk)
    assert Prenotazione.objects.filter(pk=p.pk).exists() and Evento.objects.filter(pk=p.evento_id).exists()
    rimasto = p.evento
    prenotazioni.annulla(p, da_cliente=False)
    rimasto.pk = None                                                   # un evento rimasto da prima
    rimasto.uid = uuid.uuid4()
    rimasto.save()
    Prenotazione.objects.filter(pk=p.pk).update(evento=rimasto)
    assert client.post(url).status_code == 302
    assert not Prenotazione.objects.filter(pk=p.pk).exists() and not Evento.objects.filter(pk=rimasto.pk).exists()


def test_pagina_pubblica_con_limite_di_frequenza(client, tipo, monkeypatch):
    """La pagina pubblica creava prenotazioni, eventi e contatti senza limite: un robot che lascia vuoto il campo
    trappola occupava tutti gli orari. Ora al massimo PRENOTAZIONI_ORA tentativi l'ora per indirizzo."""
    from django.core.cache import cache

    from calendario import pagine
    cache.clear()
    monkeypatch.setattr(pagine, "PRENOTAZIONI_ORA", 2)
    lun = _lunedi_prossimo()
    url = reverse("calendario:prenota", args=["consulenza"])

    def prenota(minuti, ip="203.0.113.7"):
        inizio = timezone.localtime(_alle(lun, 9, minuti)).isoformat()
        return client.post(url, {"giorno": lun.isoformat(), "inizio": inizio, "nome": f"Robot {minuti}",
                                 "email": f"r{minuti}@example.com"}, REMOTE_ADDR=ip)
    assert "Prenotazione confermata" in prenota(0).content.decode()
    assert "Prenotazione confermata" in prenota(30).content.decode()
    risposta = prenota(30, ip="203.0.113.7")
    assert risposta.status_code == 429 and pagine.TROPPE.replace("'", "&#x27;") in risposta.content.decode()
    assert Prenotazione.objects.count() == 2
    assert "Prenotazione confermata" in prenota(0, ip="198.51.100.4").content.decode()    # un altro indirizzo sì
    cache.clear()
