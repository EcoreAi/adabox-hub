import json
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, User
from django.urls import URLResolver, reverse

import todo
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi
from core.registry.urls import patterns_moduli
from todo.models import Attivita, Tag

CARTELLA = Path(todo.__file__).parent


@pytest.fixture
def gruppi(db):
    return crea_gruppi(manifest.leggi(CARTELLA))


@pytest.fixture
def membro(gruppi, client):
    u = User.objects.create_user("lucia", "lucia@example.com", "pass12345!")
    u.groups.add(Group.objects.get(name="To-Do / Utente"))
    u = User.objects.get(pk=u.pk)
    client.force_login(u)
    return u


@pytest.fixture
def aziende(membro):
    prima = membro.profilo.azienda_predefinita
    seconda = Azienda.objects.create(nome="Zeta Srl")
    membro.profilo.aziende.add(seconda)
    Attivita.objects.create(azienda=prima, titolo="Mia attività")
    altra = Attivita.objects.create(azienda=seconda, titolo="Attività di Zeta")
    return prima, seconda, altra


def test_manifest_valido():
    m = manifest.leggi(CARTELLA)
    assert m.slug == "todo" and m.application and m.hooks == "todo.hooks"


@pytest.mark.django_db
def test_modelli():
    a = Attivita.objects.create(azienda=Azienda.objects.first(), titolo="Prova")
    a.tag.add(Tag.objects.create(nome="x"))
    assert str(a) == "Prova" and a.stato == Attivita.APERTA and a.tag.count() == 1


def test_url_montati():
    namespaces = [p.namespace for p in patterns_moduli() if isinstance(p, URLResolver)]
    assert "todo" in namespaces
    assert reverse("todo:attivita_lista") == "/todo/attivita/"
    assert reverse("todo:tag_lista") == "/todo/tag/"


def test_fixture_tag_e_demo_coerenti():
    tag = json.loads((CARTELLA / "data" / "tag.json").read_text())
    demo = json.loads((CARTELLA / "data" / "demo.json").read_text())
    assert [t["pk"] for t in tag] == [1, 2, 3]
    assert len(demo) == 10 and all(d["fields"]["azienda"] == 1 for d in demo)
    assert {t for d in demo for t in d["fields"]["tag"]} <= {1, 2, 3}


def test_lista_nuovo_dettaglio(client, membro, aziende):
    prima, seconda, altra = aziende
    html = client.get("/todo/attivita/").content.decode()
    assert "Mia attività" in html and "Attività di Zeta" not in html
    assert 'class="ui-appbar"' in html and "To-Do" in html
    r = client.post("/todo/attivita/nuovo/", {"titolo": "Nuova", "stato": "aperta"})
    nuova = Attivita.objects.get(titolo="Nuova")
    assert r.status_code == 302 and nuova.azienda == prima and nuova.creato_da == membro
    assert client.get(f"/todo/attivita/{nuova.pk}/").status_code == 200
    assert client.get(f"/todo/attivita/{altra.pk}/").status_code == 404


def test_utente_senza_delete(client, membro, aziende):
    prima, _, _ = aziende
    a = Attivita.objects.get(titolo="Mia attività")
    assert client.post(f"/todo/attivita/{a.pk}/elimina/").status_code == 403


def test_api_con_x_azienda(client, membro, aziende):
    prima, seconda, _ = aziende
    titoli = [a["titolo"] for a in client.get("/api/v1/todo/attivita/", HTTP_X_AZIENDA=str(seconda.pk)).json()["results"]]
    assert titoli == ["Attività di Zeta"]
    altra = client.get("/api/v1/todo/attivita/").json()["results"]
    assert [a["titolo"] for a in altra] == ["Mia attività"] and altra[0]["azienda"] == prima.pk


def test_azione_e_bottone(client, membro, aziende):
    a = Attivita.objects.get(titolo="Mia attività")
    client.post(f"/todo/attivita/{a.pk}/bottone/segna_fatta/")
    a.refresh_from_db()
    assert a.stato == Attivita.FATTA
    client.post("/todo/attivita/azione/annulla/", {"pk": [a.pk]})
    a.refresh_from_db()
    assert a.stato == Attivita.FATTA                         # una fatta resta fatta


def test_annulla_cambia_solo_le_aperte_e_in_corso(client, membro):
    """«Annulla» (prima «Archivia») portava ad «Annullata» anche le attività fatte, e il fatto che fossero finite si
    perdeva: ora cambia solo quelle aperte o in corso, e il messaggio dice quante."""
    azienda = membro.profilo.azienda_predefinita
    attivita = {stato: Attivita.objects.create(azienda=azienda, titolo=stato, stato=stato, creato_da=membro)
                for stato in (Attivita.APERTA, Attivita.IN_CORSO, Attivita.FATTA, Attivita.ANNULLATA)}
    lista = client.get("/todo/attivita/").content.decode()
    assert "/todo/attivita/azione/annulla/" in lista and "Archivia" not in lista
    r = client.post("/todo/attivita/azione/annulla/", {"pk": [a.pk for a in attivita.values()]}, follow=True)
    assert [str(m) for m in r.context["messages"]] == [
        "Attività annullate: 2. Restano come sono le 2 già fatte o annullate."]
    assert {a.titolo: a.stato for a in Attivita.objects.all()} == {
        Attivita.APERTA: Attivita.ANNULLATA, Attivita.IN_CORSO: Attivita.ANNULLATA,
        Attivita.FATTA: Attivita.FATTA, Attivita.ANNULLATA: Attivita.ANNULLATA}
    nuova = Attivita.objects.create(azienda=azienda, titolo="Nuova", creato_da=membro)
    r = client.post("/todo/attivita/azione/annulla/", {"pk": [nuova.pk]}, follow=True)
    assert [str(m) for m in r.context["messages"]] == ["Attività annullate: 1."]
    r = client.post("/todo/attivita/azione/annulla/", {"pk": [attivita[Attivita.FATTA].pk]}, follow=True)
    assert [str(m) for m in r.context["messages"]] == [
        "Attività annullate: 0. Resta com'è quella già fatta o annullata."]


@pytest.mark.parametrize("stato, offerto", [(Attivita.APERTA, True), (Attivita.IN_CORSO, True),
                                            (Attivita.FATTA, False), (Attivita.ANNULLATA, False)])
def test_segna_fatta_solo_sulle_aperte_e_in_corso(client, membro, stato, offerto):
    """«Segna fatta» compariva anche sulle attività già fatte o annullate, e un'annullata tornava «Fatta»."""
    a = Attivita.objects.create(azienda=membro.profilo.azienda_predefinita, titolo="Prova", stato=stato, creato_da=membro)
    url = f"/todo/attivita/{a.pk}/bottone/segna_fatta/"
    assert (url in client.get(f"/todo/attivita/{a.pk}/").content.decode()) is offerto
    r = client.post(url)
    a.refresh_from_db()
    if offerto:
        assert r.status_code == 302 and a.stato == Attivita.FATTA
    else:
        assert r.status_code == 403 and a.stato == stato


def test_lista_per_scadenza_dalla_piu_vicina(client, membro):
    """In alto le scadenze più vicine (prima le scadute), in fondo quelle senza scadenza: prima era il contrario."""
    import datetime
    oggi = datetime.date.today()
    azienda = membro.profilo.azienda_predefinita
    for titolo, giorni in [("Voce senza data", None), ("Voce tra un mese", 30), ("Voce scaduta", -3), ("Voce domani", 1)]:
        Attivita.objects.create(azienda=azienda, titolo=titolo, creato_da=membro,
                                scadenza=None if giorni is None else oggi + datetime.timedelta(days=giorni))
    ordine = ["Voce scaduta", "Voce domani", "Voce tra un mese", "Voce senza data"]
    html = client.get("/todo/attivita/").content.decode()
    posizioni = [html.index(t) for t in ordine]
    assert posizioni == sorted(posizioni)
    assert [a.titolo for a in Attivita.objects.all()] == ordine          # anche l'ordine del modello (Ada, API)
    raggruppata = client.get("/todo/attivita/", {"g": "stato"}).content.decode()   # nel gruppo, lo stesso ordine
    assert [raggruppata.index(t) for t in ordine] == sorted(raggruppata.index(t) for t in ordine)
    assert client.get("/todo/attivita/pivot/").status_code == 200


def test_launcher_e_nav(client, membro):
    r = client.get("/app/")
    assert "To-Do" in r.content.decode() and "todo/icon.svg" in r.content.decode()
    assert [v["label"] for v in r.context["theme"]["nav"]] == ["Dashboard", "To-Do"]
    estraneo = User.objects.create_user("estraneo", "e@example.com", "pass12345!")
    client.force_login(estraneo)
    r = client.get("/app/")
    assert [v["label"] for v in r.context["theme"]["nav"]] == ["Dashboard"] and "todo/icon.svg" not in r.content.decode()


@pytest.mark.django_db
def test_hook_post_install(gruppi):
    from todo import hooks
    attivo = User.objects.create_user("attivo", "a@example.com", "pass12345!")
    spento = User.objects.create_user("spento", "s@example.com", "pass12345!", is_active=False)
    hooks.post_install(None)
    assert attivo.groups.filter(name="To-Do / Utente").exists()
    assert not spento.groups.exists()


# --- 1.1.0: chatter, numero, promemoria ---

def test_numero_e_chatter_alla_creazione(client, membro, aziende):
    from core import chatter
    from django.utils import timezone
    client.post("/todo/attivita/nuovo/", {"titolo": "Numerata", "stato": "aperta"})
    a = Attivita.objects.get(titolo="Numerata")
    assert a.numero == f"ATT/{timezone.localdate().year}/0001"
    assert [m.tipo for m in chatter.messaggi_di(a)] == ["sistema"] and chatter.segue(a, membro)
    html = client.get(f"/todo/attivita/{a.pk}/").content.decode()
    assert 'id="chatter"' in html and a.numero in html


def test_tracciamento_di_stato_e_bottone(client, membro, aziende):
    from core import chatter
    a = Attivita.objects.get(titolo="Mia attività")
    client.post(f"/todo/attivita/{a.pk}/bottone/segna_fatta/")
    (m,) = chatter.messaggi_di(a)
    assert m.modifiche == [{"campo": "stato", "label": "Stato", "prima": "Aperta", "dopo": "Fatta"}]


def test_promemoria_scadenze_con_parametro(membro, aziende):
    import datetime

    from django.core import mail
    from django.utils import timezone

    from core import parametri
    from todo import lavori
    prima, seconda, _ = aziende
    oggi = timezone.localdate()
    Attivita.objects.create(azienda=prima, titolo="Tra tre giorni", assegnatario=membro,
                            scadenza=oggi + datetime.timedelta(days=3))
    Attivita.objects.create(azienda=prima, titolo="Già fatta", assegnatario=membro, scadenza=oggi, stato="fatta")
    assert lavori.promemoria_scadenze() == 0                   # preavviso di default: 2 giorni
    parametri.scrivi("todo.giorni_preavviso", 3, azienda=prima)
    assert lavori.promemoria_scadenze() == 1
    (email,) = mail.outbox
    assert "Tra tre giorni" in email.body and "Già fatta" not in email.body


def test_promemoria_solo_agli_attivi_e_per_le_loro_aziende(membro, aziende):
    """Il promemoria andava anche agli assegnatari disattivati e comprendeva le attività delle aziende a cui la persona
    non ha più accesso."""
    from django.core import mail
    from django.utils import timezone

    from todo import lavori
    prima, seconda, _ = aziende
    oggi = timezone.localdate()
    tolta = Azienda.objects.create(nome="Tolta Srl")                 # membro non ci lavora (più)
    Attivita.objects.create(azienda=prima, titolo="Della mia azienda", assegnatario=membro, scadenza=oggi)
    Attivita.objects.create(azienda=tolta, titolo="Di un'azienda tolta", assegnatario=membro, scadenza=oggi)
    spento = User.objects.create_user("spento", "spento@example.com", "x", is_active=False)
    spento.profilo.aziende.add(prima)
    Attivita.objects.create(azienda=prima, titolo="Di un disattivato", assegnatario=spento, scadenza=oggi)
    assert lavori.promemoria_scadenze() == 1
    (email,) = mail.outbox
    assert email.to == [membro.email] and "Della mia azienda" in email.body and "azienda tolta" not in email.body


def test_manifest():
    m = manifest.leggi(CARTELLA)
    from core.registry.manifest import versione_tupla
    assert versione_tupla(m.version) >= (1, 3, 0) and m.cron and m.settings and m.sequences


# --- 1.2.0: viste kanban, calendario, grafico, import ---

def test_viste_nel_selettore(client, membro, aziende):
    html = client.get("/todo/attivita/").content.decode()
    for url in ("/todo/attivita/kanban/", "/todo/attivita/calendario/", "/todo/attivita/grafico/"):
        assert url in html
        assert client.get(url).status_code == 200


def test_kanban_sposta_con_tracciamento(client, membro, aziende):
    from core import chatter
    a = Attivita.objects.get(titolo="Mia attività")
    assert client.post(f"/todo/attivita/{a.pk}/sposta/", {"valore": "in_corso"}, HTTP_HX_REQUEST="true").status_code == 204
    a.refresh_from_db()
    assert a.stato == "in_corso" and chatter.messaggi_di(a).first().modifiche[0]["dopo"] == "In corso"


def test_calendario_solo_azienda_corrente(client, membro, aziende):
    import datetime
    prima, seconda, altra = aziende
    oggi = datetime.date.today()
    Attivita.objects.filter(pk=altra.pk).update(scadenza=oggi)
    Attivita.objects.filter(titolo="Mia attività").update(scadenza=oggi)
    r = client.get("/todo/attivita/calendario/")
    titoli = [e["obj"].titolo for s in r.context["settimane"] for g in s for e in g["eventi"]]
    assert titoli == ["Mia attività"]


def test_import_con_utenti_e_tag(client, membro, aziende, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    Tag.objects.create(nome="Urgente")
    csv = "Titolo;Scadenza;Assegnatario;Tag;Stato\nDa file;03/11/2026;lucia;urgente;In corso\n"
    r = client.post("/todo/attivita/importa/", {"fase": "carica", "file": SimpleUploadedFile("a.csv", csv.encode())})
    mappa = {f"col_{i}": s for i, _, s in r.context["intestazioni"]}
    r = client.post("/todo/attivita/importa/", {"fase": "importa", **mappa})
    a = Attivita.objects.get(titolo="Da file")
    assert (a.assegnatario, a.stato, list(a.tag.values_list("nome", flat=True))) == (membro, "in_corso", ["Urgente"])
    assert a.azienda == aziende[0] and a.numero.startswith("ATT/")


# --- 1.3.0: scheda PDF e campi personalizzati ---

def test_scheda_attivita_html(client, membro, aziende):
    a = Attivita.objects.get(titolo="Mia attività")
    html = client.get(f"/todo/attivita/{a.pk}/stampa/0/", {"html": 1}).content.decode()
    assert "Mia attività" in html and "Aperta" in html and aziende[0].nome in html
    assert f"/todo/attivita/{a.pk}/stampa/0/" in client.get(f"/todo/attivita/{a.pk}/").content.decode()


def test_campo_personalizzato_nella_sezione_classificazione(client, membro, aziende):
    from django.contrib.contenttypes.models import ContentType

    from core.models import CampoPersonalizzato
    CampoPersonalizzato.objects.create(modello=ContentType.objects.get_for_model(Attivita), nome="cliente",
                                       label="Cliente", in_lista=True)
    html = client.get("/todo/attivita/nuovo/").content.decode()
    classificazione = html[html.index("Classificazione"):]
    assert 'name="prop_cliente"' in classificazione and "Altre informazioni" not in html
    client.post("/todo/attivita/nuovo/", {"titolo": "Con cliente", "stato": "aperta", "prop_cliente": "Rossi"})
    assert Attivita.objects.get(titolo="Con cliente").proprieta == {"cliente": "Rossi"}
    assert "Rossi" in client.get("/todo/attivita/").content.decode()


@pytest.mark.pdf
def test_scheda_pdf(client, membro, aziende):
    from core import report
    if not report.disponibile():
        pytest.skip("WeasyPrint senza Pango: deploy/test-pdf.sh")
    a = Attivita.objects.get(titolo="Mia attività")
    r = client.get(f"/todo/attivita/{a.pk}/stampa/0/")
    assert r["Content-Type"] == "application/pdf" and r.content.startswith(b"%PDF")


def test_attivita_riservate(client, membro, aziende):
    azienda = aziende[0]
    collega = User.objects.create_user("marco", "marco@example.com", "pass12345!")
    mia = Attivita.objects.create(azienda=azienda, titolo="Assegnata a me", assegnatario=membro)
    creata = Attivita.objects.create(azienda=azienda, titolo="Creata da me", creato_da=membro)
    altrui = Attivita.objects.create(azienda=azienda, titolo="Riservata del collega", assegnatario=collega, creato_da=collega)
    lista = client.get("/todo/attivita/").content.decode()
    assert mia.titolo in lista and creata.titolo in lista and "Mia attività" in lista      # senza titolare: di squadra
    assert altrui.titolo not in lista
    assert client.get(f"/todo/attivita/{altrui.pk}/").status_code == 404
    assert altrui.pk not in [r["id"] for r in client.get("/api/v1/todo/attivita/", HTTP_X_AZIENDA=str(azienda.pk)).json().get("items", [])]

    responsabile = User.objects.create_user("capo", "capo@example.com", "pass12345!")
    responsabile.groups.add(Group.objects.get(name="To-Do / Responsabile"))
    client.force_login(User.objects.get(pk=responsabile.pk))
    assert client.get(f"/todo/attivita/{altrui.pk}/").status_code == 200


# --- 1.4.0: assegnazioni, tag per azienda ---

@pytest.fixture
def collega(gruppi, membro):
    """Marco, nel gruppo Utente e nella stessa azienda di Lucia."""
    u = User.objects.create_user("marco", "marco@example.com", "pass12345!")
    u.groups.add(Group.objects.get(name="To-Do / Utente"))
    u.profilo.aziende.add(membro.profilo.azienda_predefinita)
    u.profilo.azienda_predefinita = membro.profilo.azienda_predefinita
    u.profilo.save()
    return User.objects.get(pk=u.pk)


def _modifica(client, a, **campi):
    dati = {"titolo": a.titolo, "stato": a.stato, "assegnatario": a.assegnatario_id or "", **campi}
    return client.post(f"/todo/attivita/{a.pk}/modifica/", dati)


def _voci_riepilogo(utente, dal):
    from django.test import RequestFactory
    from django.utils import timezone

    from todo import riepilogo
    richiesta = RequestFactory().get("/")
    richiesta.user, richiesta.azienda = utente, utente.profilo.azienda_predefinita
    return {v["nome"]: v for v in riepilogo.voci(richiesta, dal, timezone.localdate())}


def test_riepilogo_nuove_dalla_data_dell_assegnazione(client, membro, collega):
    """«attività nuove assegnate a te» guardava la data di creazione: un'attività che esisteva già e che un collega ti
    passava dopo il tuo ultimo accesso non compariva. Le attività che ti assegni da solo restano fuori."""
    import datetime

    from django.utils import timezone
    azienda = membro.profilo.azienda_predefinita
    tre_giorni_fa = timezone.now() - datetime.timedelta(days=3)
    vecchia = Attivita.objects.create(azienda=azienda, titolo="Vecchia di Marco", assegnatario=collega, creato_da=collega)
    Attivita.objects.filter(pk=vecchia.pk).update(creato=tre_giorni_fa, assegnata_il=tre_giorni_fa)
    dal = timezone.now() - datetime.timedelta(hours=1)
    assert client.post("/todo/attivita/nuovo/", {"titolo": "Mia per me", "stato": "aperta",
                                                 "assegnatario": membro.pk}).status_code == 302
    client.force_login(collega)
    assert _modifica(client, Attivita.objects.get(pk=vecchia.pk), assegnatario=membro.pk).status_code == 302
    vecchia.refresh_from_db()
    assert vecchia.assegnata_da == collega and vecchia.assegnata_il >= dal
    nuove = _voci_riepilogo(membro, dal)["attività nuove assegnate a te"]
    assert nuove["numero"] == 1 and [t for t, _ in nuove["dettagli"]] == ["Vecchia di Marco"]
    # la stessa attività, salvata di nuovo senza cambiare l'assegnatario, non cambia la data dell'assegnazione
    quando = vecchia.assegnata_il
    assert _modifica(client, vecchia, titolo="Vecchia di Marco, rivista").status_code == 302
    vecchia.refresh_from_db()
    assert vecchia.assegnata_il == quando
    # assegnata da codice, come fa una regola delle Automazioni (solo l'assegnatario tra i campi da salvare)
    vecchia.assegnatario = collega
    vecchia.save(update_fields=["assegnatario"])
    vecchia.refresh_from_db()
    assert vecchia.assegnata_il > quando and vecchia.assegnata_da is None


@pytest.mark.parametrize("da_nuova", [True, False])
def test_assegnare_a_un_collega_lo_rende_follower_e_lo_avvisa(client, membro, collega, da_nuova):
    """Assegnare un'attività a un collega non lo avvisava e non lo rendeva follower: nemmeno i «Messaggio» della scheda
    gli arrivavano."""
    from django.apps import apps

    from core import chatter
    if da_nuova:
        client.post("/todo/attivita/nuovo/", {"titolo": "Per Marco", "stato": "aperta", "assegnatario": collega.pk})
        a = Attivita.objects.get(titolo="Per Marco")
    else:
        a = Attivita.objects.create(azienda=membro.profilo.azienda_predefinita, titolo="Per Marco", creato_da=membro)
        assert _modifica(client, a, assegnatario=collega.pk).status_code == 302
    assert chatter.segue(a, collega)
    (nota,) = chatter.messaggi_di(a).filter(tipo="nota")
    assert nota.autore == membro and chatter.menzionati(nota.corpo) == [collega]
    if apps.is_installed("discuss"):                     # la menzione arriva nella posta in arrivo di Discuss
        Notifica = apps.get_model("discuss", "Notifica")
        assert Notifica.objects.filter(utente=collega, messaggio_chatter=nota).count() == 1
    # salvare di nuovo senza cambiare l'assegnatario non lo avvisa un'altra volta; chi si assegna da sé non si avvisa
    assert _modifica(client, a, titolo="Per Marco, rivista").status_code == 302
    assert client.post("/todo/attivita/nuovo/", {"titolo": "Per me", "stato": "aperta",
                                                 "assegnatario": membro.pk}).status_code == 302
    assert chatter.messaggi_di(a).filter(tipo="nota").count() == 1
    assert not chatter.messaggi_di(Attivita.objects.get(titolo="Per me")).filter(tipo="nota").exists()


@pytest.fixture
def responsabile(gruppi, aziende, client):
    """Un Responsabile del To-Do che lavora nelle due aziende di Lucia."""
    prima, seconda, _ = aziende
    u = User.objects.create_user("capo", "capo@example.com", "pass12345!")
    u.groups.add(Group.objects.get(name="To-Do / Responsabile"))
    u.profilo.aziende.add(prima, seconda)
    u.profilo.azienda_predefinita = prima
    u.profilo.save()
    u = User.objects.get(pk=u.pk)
    client.force_login(u)
    return u


def _in_azienda(client, azienda):
    sessione = client.session
    sessione["azienda_id"] = azienda.pk
    sessione.save()


def test_tag_per_azienda(client, aziende, responsabile):
    """I tag erano di tutta l'istanza, con il nome unico ovunque: il Responsabile di un'azienda rinominava o eliminava
    quelli usati dalle altre. Ora i tag nuovi sono dell'azienda in cui si lavora; quelli comuni li vedono tutte."""
    prima, seconda, _ = aziende
    comune = Tag.objects.create(nome="Urgente")
    r = client.post("/todo/tag/nuovo/", {"nome": "Fiera", "colore": "#123456"}, follow=True)   # legge la conferma
    assert r.redirect_chain
    fiera = Tag.objects.get(nome="Fiera")
    assert fiera.solo_azienda == prima
    _in_azienda(client, seconda)
    lista = client.get("/todo/tag/").content.decode()
    assert "Urgente" in lista and "Tutte (comune)" in lista and "Fiera" not in lista
    assert client.get(f"/todo/tag/{fiera.pk}/").status_code == 404
    scelte = client.get("/todo/attivita/nuovo/").context["form"].fields["tag"].queryset
    assert list(scelte) == [comune]
    # lo stesso nome in un'altra azienda va bene; due volte nella stessa, o come un tag comune, no
    assert client.post("/todo/tag/nuovo/", {"nome": "Fiera", "colore": "#654321"}).status_code == 302
    assert Tag.objects.filter(nome="Fiera").count() == 2
    for nome in ("Fiera", "urgente"):
        r = client.post("/todo/tag/nuovo/", {"nome": nome, "colore": "#000000"})
        assert r.status_code == 200 and r.context["form"].errors["__all__" if nome == "Fiera" else "nome"]
    assert Tag.objects.count() == 3
    _in_azienda(client, prima)
    scelte = client.get("/todo/attivita/nuovo/").context["form"].fields["tag"].queryset
    assert set(scelte) == {comune, fiera}


def test_tag_comuni_solo_dal_global_admin(client, aziende, responsabile):
    """I tag comuni a tutte le aziende (quelli di partenza e quelli di prima) li cambia o li elimina solo il Global
    Admin; modificandoli restano comuni."""
    comune = Tag.objects.create(nome="Cliente")
    assert client.get(f"/todo/tag/{comune.pk}/modifica/").status_code == 403
    assert client.post(f"/todo/tag/{comune.pk}/modifica/", {"nome": "Cliente rinominato", "colore": "#000000"}).status_code == 403
    assert client.post(f"/todo/tag/{comune.pk}/elimina/").status_code == 403
    assert client.patch(f"/api/v1/todo/tag/{comune.pk}/", '{"nome": "Da API"}', content_type="application/json").status_code in (403, 404)
    comune.refresh_from_db()
    assert comune.nome == "Cliente"
    admin = User.objects.create_superuser("admin", "admin@example.com", "pass12345!")
    admin.profilo.aziende.add(aziende[0])
    client.force_login(User.objects.get(pk=admin.pk))
    assert client.post(f"/todo/tag/{comune.pk}/modifica/", {"nome": "Clienti", "colore": "#1e3a8a"}).status_code == 302
    comune.refresh_from_db()
    assert comune.nome == "Clienti" and comune.solo_azienda is None
