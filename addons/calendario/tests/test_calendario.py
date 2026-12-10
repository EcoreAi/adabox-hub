import datetime
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.core import mail
from django.utils import timezone

import calendario
from calendario import lavori
from calendario.ics import ics
from calendario.models import Evento
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi

CARTELLA = Path(calendario.__file__).parent


def _quando(giorni=1, ora=10):
    return timezone.make_aware(datetime.datetime.combine(timezone.localdate() + datetime.timedelta(days=giorni),
                                                         datetime.time(ora)))


def _utente(nome):
    u = User.objects.create_user(nome, f"{nome}@example.com", "x", first_name=nome.title())
    u.groups.add(Group.objects.get(name="Calendario / Utente"))
    return User.objects.get(pk=u.pk)


@pytest.fixture
def persone(db):
    crea_gruppi(manifest.leggi(CARTELLA))
    return _utente("anna"), _utente("bruno"), _utente("carlo")


@pytest.fixture
def prima(db):
    return Azienda.objects.get(pk=1)


def test_crea_con_invito(client, persone):
    anna, bruno, _ = persone
    client.force_login(anna)
    r = client.post("/calendario/eventi/nuovo/", {
        "titolo": "Riunione budget", "inizio": _quando().strftime("%Y-%m-%d %H:%M"),
        "fine": _quando(ora=11).strftime("%Y-%m-%d %H:%M"), "partecipanti": [bruno.pk], "promemoria": "15"})
    assert r.status_code == 302
    e = Evento.objects.get(titolo="Riunione budget")
    assert e.organizzatore == anna
    (invito,) = mail.outbox
    assert invito.to == ["bruno@example.com"] and invito.attachments[0][0] == "invito.ics"
    assert "METHOD:REQUEST" in invito.attachments[0][1]


def test_fine_prima_dell_inizio(client, persone):
    client.force_login(persone[0])
    r = client.post("/calendario/eventi/nuovo/", {"titolo": "X", "inizio": _quando(ora=11).strftime("%Y-%m-%d %H:%M"),
                                                  "fine": _quando(ora=10).strftime("%Y-%m-%d %H:%M"), "promemoria": "0"})
    assert r.status_code == 200 and "non può precedere" in r.content.decode()


def test_eventi_privati(client, persone, prima):
    anna, bruno, carlo = persone
    privato = Evento.objects.create(azienda=prima, titolo="Colloquio riservato", inizio=_quando(), fine=_quando(ora=11),
                                    organizzatore=anna, privato=True)
    privato.partecipanti.add(bruno)
    Evento.objects.create(azienda=prima, titolo="Pubblico", inizio=_quando(), fine=_quando(ora=11))
    for u, vede in [(anna, True), (bruno, True), (carlo, False)]:
        client.force_login(u)
        titoli = [o.titolo for o, _ in client.get("/calendario/eventi/").context["righe"]]
        assert ("Colloquio riservato" in titoli) is vede and "Pubblico" in titoli
        assert client.get(f"/calendario/eventi/{privato.pk}/").status_code == (200 if vede else 404)


def test_ics(persone, prima):
    anna, bruno, _ = persone
    e = Evento.objects.create(azienda=prima, titolo="Pranzo, con tutti; anche lunghissimo " * 4, luogo="Bar",
                              inizio=_quando(), fine=_quando(ora=11), organizzatore=anna)
    e.partecipanti.add(bruno)
    testo = ics(e)
    assert testo.startswith("BEGIN:VCALENDAR") and "DTSTART:" in testo and "mailto:bruno@example.com" in testo
    assert "\\," in testo and all(len(r.encode()) <= 75 for r in testo.split("\r\n"))
    e.tutto_il_giorno = True
    assert "DTSTART;VALUE=DATE:" in ics(e)


def test_bottone_ics(client, persone, prima):
    e = Evento.objects.create(azienda=prima, titolo="Scaricabile", inizio=_quando(), fine=_quando(ora=11))
    client.force_login(persone[2])
    r = client.post(f"/calendario/eventi/{e.pk}/bottone/scarica_ics/")
    assert r["Content-Type"].startswith("text/calendar") and b"SUMMARY:Scaricabile" in r.content


def test_promemoria(persone, prima):
    anna, bruno, _ = persone
    vicino = Evento.objects.create(azienda=prima, titolo="Tra poco", inizio=timezone.now() + datetime.timedelta(minutes=10),
                                   fine=timezone.now() + datetime.timedelta(minutes=70), organizzatore=anna, promemoria=15)
    vicino.partecipanti.add(bruno)
    Evento.objects.create(azienda=prima, titolo="Domani", inizio=_quando(giorni=2), fine=_quando(giorni=2, ora=11),
                          promemoria=60)
    assert lavori.promemoria() == 1
    assert sorted(m.to[0] for m in mail.outbox) == ["anna@example.com", "bruno@example.com"]
    assert lavori.promemoria() == 0                                     # una volta sola


def test_calendario_e_manifest(client, persone, prima):
    Evento.objects.create(azienda=prima, titolo="In calendario", inizio=_quando(), fine=_quando(ora=11))
    client.force_login(persone[0])
    assert client.get("/calendario/eventi/calendario/").status_code == 200
    m = manifest.leggi(CARTELLA)
    assert m.depends == ["contatti"] and m.cron[0]["ogni"] == "5m"


def test_il_form_dice_che_i_contatti_non_ricevono_l_invito(client, persone):
    """L'invito va solo ai «Partecipanti»: accanto ai «Contatti», nella stessa sezione, il form lo dice."""
    client.force_login(persone[0])
    pagina = client.get("/calendario/eventi/nuovo/").content.decode()
    assert "non ricevono l&#x27;invito" in pagina or "non ricevono l'invito" in pagina


# ---------- gli inviti seguono l'evento ----------

def _dati(evento, **altro):
    dati = {"titolo": evento.titolo, "inizio": timezone.localtime(evento.inizio).strftime("%Y-%m-%d %H:%M"),
            "fine": timezone.localtime(evento.fine).strftime("%Y-%m-%d %H:%M"), "promemoria": "15",
            "partecipanti": [u.pk for u in evento.partecipanti.all()]}
    return {**dati, **altro}


def _a(chi):
    return sorted(m.to[0].split("@")[0] for m in mail.outbox if m.to)


def test_inviti_aggiornamenti_e_cancellazioni_seguono_l_evento(client, persone):
    """Prima l'invito partiva solo alla creazione: ora chi viene aggiunto riceve l'invito, spostando l'evento tutti
    ricevono quello aggiornato (stesso UID, SEQUENCE più alta), chi viene tolto e, eliminandolo, tutti ricevono la
    cancellazione (METHOD:CANCEL)."""
    anna, bruno, carlo = persone
    client.force_login(anna)
    client.post("/calendario/eventi/nuovo/", {"titolo": "Riunione budget", "inizio": _quando().strftime("%Y-%m-%d %H:%M"),
                                              "fine": _quando(ora=11).strftime("%Y-%m-%d %H:%M"),
                                              "partecipanti": [bruno.pk], "promemoria": "15"})
    e = Evento.objects.get(titolo="Riunione budget")
    uid = f"UID:{e.uid}@"
    url = f"/calendario/eventi/{e.pk}/modifica/"
    mail.outbox.clear()
    assert client.post(url, _dati(e, partecipanti=[bruno.pk, carlo.pk])).status_code == 302
    (invito,) = mail.outbox                                                 # solo a chi è stato aggiunto
    assert invito.to == ["carlo@example.com"] and invito.subject.startswith("[") and "Invito: Riunione" in invito.subject
    assert uid in invito.attachments[0][1] and "SEQUENCE:0" in invito.attachments[0][1]
    mail.outbox.clear()
    assert client.post(url, _dati(e, titolo="Riunione budget 2")).status_code == 302
    assert mail.outbox == []                                                # cambiato altro: nessuno è avvisato
    e.refresh_from_db()
    assert client.post(url, _dati(e, inizio=_quando(ora=15).strftime("%Y-%m-%d %H:%M"),
                                  fine=_quando(ora=16).strftime("%Y-%m-%d %H:%M"))).status_code == 302
    assert _a(mail.outbox) == ["bruno", "carlo"]
    assert all("Invito aggiornato" in m.subject and "nuovo orario" in m.body for m in mail.outbox)
    allegato = mail.outbox[0].attachments[0][1]
    assert "METHOD:REQUEST" in allegato and uid in allegato and "SEQUENCE:1" in allegato
    mail.outbox.clear()
    e.refresh_from_db()
    assert client.post(url, _dati(e, partecipanti=[bruno.pk])).status_code == 302
    (tolto,) = mail.outbox
    assert tolto.to == ["carlo@example.com"] and "Non sei più invitato" in tolto.subject
    allegato = tolto.attachments[0][1]
    assert "METHOD:CANCEL" in allegato and uid in allegato and "SEQUENCE:2" in allegato
    assert "mailto:carlo@example.com" in allegato and "mailto:bruno@example.com" not in allegato
    mail.outbox.clear()
    assert client.post(f"/calendario/eventi/{e.pk}/elimina/").status_code == 302
    (annullato,) = mail.outbox
    assert annullato.to == ["bruno@example.com"] and "Annullato: Riunione budget 2" in annullato.subject
    allegato = annullato.attachments[0][1]
    assert "METHOD:CANCEL" in allegato and "STATUS:CANCELLED" in allegato and uid in allegato and "SEQUENCE:3" in allegato


def test_gli_eventi_gia_finiti_non_scrivono_a_nessuno(client, persone, prima):
    anna, bruno, carlo = persone
    ieri = Evento.objects.create(azienda=prima, titolo="Ieri", inizio=_quando(giorni=-1), fine=_quando(giorni=-1, ora=11),
                                 organizzatore=anna)
    ieri.partecipanti.add(bruno)
    client.force_login(anna)
    assert client.post(f"/calendario/eventi/{ieri.pk}/modifica/", _dati(ieri, partecipanti=[carlo.pk])).status_code == 302
    assert client.post(f"/calendario/eventi/{ieri.pk}/elimina/").status_code == 302
    assert mail.outbox == []


def test_invia_di_nuovo_l_invito_dice_a_quanti(client, persone, prima):
    """«Invia di nuovo l'invito» diceva «Inviti inviati ai partecipanti.» anche senza nessuno a cui mandarlo."""
    anna, bruno, _ = persone
    e = Evento.objects.create(azienda=prima, titolo="Da solo", inizio=_quando(), fine=_quando(ora=11), organizzatore=anna)
    client.force_login(anna)
    url = f"/calendario/eventi/{e.pk}/bottone/invia_invito/"
    risposta = client.post(url, follow=True)
    assert [(m.level_tag, str(m)) for m in risposta.context["messages"]] == [
        ("error", "Nessun invito inviato: l'evento non ha partecipanti con un'email. Aggiungili in «Partecipanti» "
                  "con «Modifica».")]
    assert mail.outbox == []
    e.partecipanti.add(bruno)
    risposta = client.post(url, follow=True)
    assert [str(m) for m in risposta.context["messages"]] == ["Invito inviato a 1 partecipante."]
    (invito,) = mail.outbox
    assert invito.to == ["bruno@example.com"] and "SEQUENCE:1" in invito.attachments[0][1]


def test_inviti_e_promemoria_con_marchio_e_mittente_dell_azienda(persone, prima):
    """Come le email ai clienti, quelle ai colleghi portano il marchio e il mittente dell'azienda dell'evento, non
    quelli dell'istanza. Il promemoria non va all'organizzatore disattivato."""
    from theme.models import Tema
    anna, bruno, _ = persone
    prima.tema = Tema.objects.create(nome="Zen", marchio="Zen Park")
    prima.email_mittente_nome, prima.email_mittente = "Zen Park", "agenda@zenpark.it"
    prima.save()
    e = Evento.objects.create(azienda=prima, titolo="Tra poco", inizio=timezone.now() + datetime.timedelta(minutes=10),
                              fine=timezone.now() + datetime.timedelta(minutes=70), organizzatore=anna, promemoria=15)
    e.partecipanti.add(bruno)
    lavori.invia_inviti(e.pk)
    User.objects.filter(pk=anna.pk).update(is_active=False)
    assert lavori.promemoria() == 1
    invito, promemoria = mail.outbox
    for m in (invito, promemoria):
        assert m.subject.startswith("[Zen Park] ") and m.from_email == "Zen Park <agenda@zenpark.it>"
    assert promemoria.to == ["bruno@example.com"] and len(mail.outbox) == 2       # anna è disattivata


# ---------- la scheda dell'evento ----------

def test_organizzatore_nella_scheda_in_sola_lettura(client, persone, prima):
    anna, bruno, _ = persone
    e = Evento.objects.create(azienda=prima, titolo="Con organizzatore", inizio=_quando(), fine=_quando(ora=11),
                              organizzatore=anna)
    client.force_login(anna)
    sezioni = dict(client.get(f"/calendario/eventi/{e.pk}/").context["sezioni"])
    campi = {d["campo"]: d for riga in sezioni["Persone"] for d in riga}
    assert campi["organizzatore"]["label"] == "Organizzatore" and campi["organizzatore"]["valore"] == "anna"
    pagina = client.get(f"/calendario/eventi/{e.pk}/modifica/").content.decode()
    assert 'name="organizzatore"' not in pagina
    assert client.post(f"/calendario/eventi/{e.pk}/modifica/", _dati(e, organizzatore=bruno.pk)).status_code == 302
    e.refresh_from_db()
    assert e.organizzatore == anna


def test_un_evento_di_piu_giorni_compare_in_tutti_i_suoi_giorni(client, persone, prima):
    lunedi = timezone.localdate() - datetime.timedelta(days=timezone.localdate().weekday())
    inizio = timezone.make_aware(datetime.datetime.combine(lunedi, datetime.time(9)))
    Evento.objects.create(azienda=prima, titolo="Fiera", inizio=inizio, fine=inizio + datetime.timedelta(days=2, hours=8))
    client.force_login(persone[0])
    settimana = client.get("/calendario/eventi/calendario/", {"settimana": lunedi.isoformat()}).context["settimane"][0]
    giorni = [g["data"] for g in settimana if any(ev["obj"].titolo == "Fiera" for ev in g["eventi"])]
    assert giorni == [lunedi + datetime.timedelta(days=n) for n in range(3)]


def test_cambiano_ed_eliminano_l_evento_organizzatore_partecipanti_e_responsabile(client, persone, prima):
    """Prima chiunque avesse il livello «Lavoro» spostava o eliminava le riunioni dei colleghi che vedeva."""
    from ai import strumenti
    from ai.strumenti import scritture
    from core.models import TokenApi
    anna, bruno, carlo = persone
    rita = User.objects.create_user("rita", "rita@example.com", "x")
    rita.groups.add(Group.objects.get(name="Calendario / Responsabile"))
    e = Evento.objects.create(azienda=prima, titolo="Di Anna", inizio=_quando(), fine=_quando(ora=11), organizzatore=anna)
    e.partecipanti.add(bruno)
    client.force_login(carlo)                                               # la vede ma non è sua
    dettaglio = client.get(f"/calendario/eventi/{e.pk}/").context
    assert not dettaglio["puo_modificare"] and not dettaglio["puo_eliminare"]
    assert [n for n, *_ in dettaglio["bottoni"]] == ["scarica_ics"]
    assert client.get(f"/calendario/eventi/{e.pk}/modifica/").status_code == 403
    assert client.post(f"/calendario/eventi/{e.pk}/elimina/").status_code == 403
    assert client.post(f"/calendario/eventi/{e.pk}/bottone/invia_invito/").status_code == 403
    _, token = TokenApi.genera(carlo, "t")
    risposta = client.patch(f"/api/v1/calendario/eventi/{e.pk}/", {"titolo": "Spostata"},
                            content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert risposta.status_code in (403, 404)
    with pytest.raises(PermissionDenied):
        scritture.modifica_record(strumenti.Contesto(utente=carlo, azienda=prima), "calendario.eventi", e.pk,
                                  {"titolo": "Spostata"})
    client.force_login(bruno)                                               # partecipante
    assert client.post(f"/calendario/eventi/{e.pk}/modifica/", _dati(e, titolo="Di Anna e Bruno")).status_code == 302
    client.force_login(rita)                                                # Responsabile
    assert client.post(f"/calendario/eventi/{e.pk}/elimina/").status_code == 302
    assert not Evento.objects.filter(pk=e.pk).exists()
