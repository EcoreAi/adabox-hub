"""Chi vede e chi modifica condivisioni, cartelle e richieste, con i gruppi veri dei livelli dei ruoli."""
import datetime
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile
from django.utils import timezone

import documenti
from core import ruoli
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi
from documenti import servizi
from documenti.models import Cartella, Condivisione, Documento, QuotaUtente, Richiesta, Spazio
from documenti.pagine import crea_spazio, spazio_personale

OGGI = timezone.localdate()
KB = 1024


def _persona(nome, livello, m):
    u = User.objects.create_user(nome, password="x")
    u.groups.set(Group.objects.filter(name__in=ruoli.gruppi_per_livello(m, livello)))
    return User.objects.get(pk=u.pk)


@pytest.fixture
def s(db, settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    m = manifest.leggi(Path(documenti.__file__).parent)
    crea_gruppi(m)
    azienda = Azienda.objects.get(pk=1)
    persone = {"resp": _persona("resp", ruoli.RESPONSABILE, m), "luca": _persona("luca", ruoli.LAVORO, m),
               "anna": _persona("anna", ruoli.LAVORO, m), "marco": _persona("marco", ruoli.LAVORO, m),
               "sara": _persona("sara", ruoli.LETTURA, m)}
    comune = Cartella.objects.create(azienda=azienda, nome="Comune")
    riservata = Cartella.objects.create(azienda=azienda, nome="Buste paga")
    riservata.gruppi_lettura.set(Group.objects.filter(name="Documenti / Responsabile"))
    storico = Cartella.objects.create(azienda=azienda, nome="Archivio storico")      # la vede, non ci carica
    storico.gruppi_lettura.set(Group.objects.filter(name="Documenti / Utente"))
    storico.gruppi_scrittura.set(Group.objects.filter(name="Documenti / Responsabile"))
    medico = Cartella.objects.create(azienda=azienda, nome="Lettere al medico",
                                     padre=spazio_personale(persone["anna"], azienda).cartelle.get(padre__isnull=True))
    return {"azienda": azienda, **persone, "comune": comune, "riservata": riservata, "storico": storico,
            "medico": medico,
            "listino": servizi.carica(comune, ContentFile(b"listino", name="listino.txt"), persone["luca"]),
            "busta": servizi.carica(riservata, ContentFile(b"busta", name="busta-rossi.txt"), persone["resp"])}


def _link(s, nome, creata_da, cartella=None, documenti=()):
    c = Condivisione.objects.create(azienda=s["azienda"], nome=nome, cartella=cartella, creata_da=creata_da,
                                    scadenza=OGGI + datetime.timedelta(days=30))
    c.documenti.set(documenti)
    return c


@pytest.mark.parametrize("chi", ["luca", "sara"])
def test_condivisioni_solo_sul_contenuto_che_si_vede(client, s, chi):
    """In Condivisioni (lista e scheda, e così per Ada) ognuno vede i link su cartelle e documenti che vede, più i suoi;
    l'indirizzo pubblico solo se vede ciò che il link mostra."""
    cartella_riservata = _link(s, "Cartella dei responsabili", s["resp"], cartella=s["riservata"])
    documento_riservato = _link(s, "Busta di Rossi", s["resp"], documenti=[s["busta"]])
    misto = _link(s, "Misto", s["resp"], cartella=s["comune"], documenti=[s["busta"]])
    aperto = _link(s, "Listino per i clienti", s["resp"], cartella=s["comune"])
    client.force_login(s[chi])
    html = client.get("/documenti/condivisioni/").content.decode()
    assert "Listino per i clienti" in html
    assert "Cartella dei responsabili" not in html and "Busta di Rossi" not in html and "Misto" not in html
    for c in (cartella_riservata, documento_riservato, misto):
        assert client.get(f"/documenti/condivisioni/{c.pk}/").status_code == 404
    assert f"/documenti/condivisi/{aperto.token}/" in client.get(f"/documenti/condivisioni/{aperto.pk}/").content.decode()
    client.force_login(s["resp"])                                   # i responsabili li vedono tutti, come prima
    html = client.get("/documenti/condivisioni/").content.decode()
    assert "Cartella dei responsabili" in html and "Busta di Rossi" in html and "Misto" in html


def test_il_link_proprio_si_vede_ma_l_indirizzo_solo_con_il_contenuto(client, s):
    suo = _link(s, "Per il notaio", s["luca"], documenti=[s["listino"]])
    personale = _link(s, "Esami", s["anna"], cartella=s["medico"])
    client.force_login(s["luca"])
    assert f"/documenti/condivisi/{suo.token}/" in client.get(f"/documenti/condivisioni/{suo.pk}/").content.decode()
    s["comune"].gruppi_lettura.set(Group.objects.filter(name="Documenti / Responsabile"))
    html = client.get(f"/documenti/condivisioni/{suo.pk}/").content.decode()
    assert "Per il notaio" in html and suo.token not in html and "Revoca il link" in html
    client.force_login(s["resp"])                     # lo spazio personale di Anna è privato anche per i responsabili
    html = client.get(f"/documenti/condivisioni/{personale.pk}/").content.decode()
    assert "Esami" in html and personale.token not in html


def test_chi_crea_il_link_lo_revoca_e_lo_proroga(client, s):
    client.force_login(s["luca"])
    r = client.post("/documenti/azione/", {"azione": "condividi", "pk": [s["listino"].pk]})
    c = Condivisione.objects.get()
    assert r.status_code == 302 and c.creata_da == s["luca"]
    html = client.get(f"/documenti/condivisioni/{c.pk}/").content.decode()
    assert "Revoca il link" in html and f"/documenti/condivisioni/{c.pk}/modifica/" in html
    nuova = OGGI + datetime.timedelta(days=60)
    r = client.post(f"/documenti/condivisioni/{c.pk}/modifica/", {"nome": "Per il notaio", "scadenza": nuova.isoformat(),
                                                                  "documenti": [s["listino"].pk]})
    c.refresh_from_db()
    assert r.status_code == 302 and c.scadenza == nuova and c.nome == "Per il notaio"
    client.force_login(s["anna"])                     # una collega vede il link, ma non è suo
    html = client.get(f"/documenti/condivisioni/{c.pk}/").content.decode()
    assert "Per il notaio" in html and "Revoca il link" not in html
    assert client.get(f"/documenti/condivisioni/{c.pk}/modifica/").status_code == 403
    assert client.post(f"/documenti/condivisioni/{c.pk}/bottone/revoca/").status_code == 403
    client.force_login(s["luca"])
    client.post(f"/documenti/condivisioni/{c.pk}/bottone/revoca/")
    c.refresh_from_db()
    assert c.revocata


def test_modifica_del_link_proprio_tiene_cio_che_non_si_vede_piu(client, s):
    """Chi non vede più la cartella o i documenti del suo link li ritrova tra le scelte di «Modifica»: salvando, il
    link non li perde."""
    suo = _link(s, "Per il notaio", s["luca"], cartella=s["comune"], documenti=[s["listino"]])
    s["comune"].gruppi_lettura.set(Group.objects.filter(name="Documenti / Responsabile"))   # luca non la vede più
    client.force_login(s["luca"])
    html = client.get(f"/documenti/condivisioni/{suo.pk}/modifica/").content.decode()
    assert ">Comune</option>" in html and ">listino.txt</option>" in html and "Buste paga" not in html
    nuova = OGGI + datetime.timedelta(days=60)
    r = client.post(f"/documenti/condivisioni/{suo.pk}/modifica/", {
        "nome": "Per il notaio", "scadenza": nuova.isoformat(), "cartella": s["comune"].pk,
        "documenti": [s["listino"].pk]})
    suo.refresh_from_db()
    assert r.status_code == 302 and suo.scadenza == nuova and suo.cartella == s["comune"]
    assert list(suo.documenti.all()) == [s["listino"]]


def test_modifica_della_richiesta_tiene_la_cartella_che_non_si_vede_piu(client, s):
    """Chi non vede più la cartella di arrivo della sua richiesta la ritrova tra le scelte di «Dove va archiviato»:
    salva la data nuova senza perderla. Una richiesta nuova offre solo le cartelle che si vedono."""
    entro = OGGI + datetime.timedelta(days=7)
    sua = Richiesta.objects.create(azienda=s["azienda"], titolo="Offerta firmata", cartella=s["comune"],
                                   destinatario=s["anna"], richiesta_da=s["luca"], scadenza=entro)
    s["comune"].gruppi_lettura.set(Group.objects.filter(name="Documenti / Responsabile"))   # luca non la vede più
    client.force_login(s["luca"])
    html = client.get(f"/documenti/richieste/{sua.pk}/modifica/").content.decode()
    assert ">Comune</option>" in html and "Buste paga" not in html
    nuova = entro + datetime.timedelta(days=7)
    r = client.post(f"/documenti/richieste/{sua.pk}/modifica/", {
        "titolo": "Offerta firmata", "destinatario": s["anna"].pk, "scadenza": nuova.isoformat(),
        "cartella": s["comune"].pk, "descrizione": ""})
    sua.refresh_from_db()
    assert r.status_code == 302 and sua.scadenza == nuova and sua.cartella == s["comune"]
    html = client.get("/documenti/richieste/nuovo/").content.decode()
    assert ">Comune</option>" not in html and ">Archivio storico</option>" in html


def test_cartella_del_documento_solo_dove_si_scrive_e_con_le_quote(client, s):
    """«Modifica» del documento (e Ada, che usa lo stesso form): la «Cartella» è tra quelle in cui si carica, e lo
    spostamento in un altro spazio passa dalle quote come «Sposta»."""
    listino = s["listino"]
    client.force_login(s["luca"])
    html = client.get(f"/documenti/documenti/{listino.pk}/modifica/").content.decode()
    assert "Comune" in html and "Buste paga" not in html and "Lettere al medico" not in html
    assert "Archivio storico" not in html

    def sposta(cartella):
        return client.post(f"/documenti/documenti/{listino.pk}/modifica/", {"nome": "listino.txt",
                                                                            "cartella": cartella.pk, "descrizione": ""})
    for vietata in (s["riservata"], s["storico"], s["medico"]):
        assert sposta(vietata).status_code == 200
        listino.refresh_from_db()
        assert listino.cartella == s["comune"]
    QuotaUtente.objects.create(azienda=s["azienda"], utente=s["luca"], quota_mb=1)
    grosso = servizi.carica(s["comune"], ContentFile(b"x" * 1100 * KB, name="grosso.bin"), s["luca"])
    mio = spazio_personale(s["luca"], s["azienda"]).cartelle.get(padre__isnull=True)
    r = client.post(f"/documenti/documenti/{grosso.pk}/modifica/", {"nome": "grosso.bin", "cartella": mio.pk,
                                                                    "descrizione": ""})
    grosso.refresh_from_db()
    assert grosso.cartella == s["comune"] and "Spostamento non fatto: quota personale esaurita" in r.content.decode()
    assert sposta(mio).status_code == 302
    listino.refresh_from_db()
    assert listino.cartella == mio


def test_pagina_cartelle_solo_le_visibili(client, s):
    progetto = crea_spazio(s["azienda"], s["resp"], "Gara Sassari", Spazio.CONDIVISO)
    client.force_login(s["luca"])
    html = client.get("/documenti/cartelle/").content.decode()
    assert "Comune" in html and "Buste paga" not in html and "Lettere al medico" not in html
    assert "Gara Sassari" not in html
    assert client.get(f"/documenti/cartelle/{s['riservata'].pk}/").status_code == 404
    client.force_login(s["resp"])
    html = client.get("/documenti/cartelle/").content.decode()
    assert "Buste paga" in html and "Gara Sassari" in html and "Lettere al medico" not in html


def test_pagina_spazi_e_spazi_personali_dei_colleghi(client, s):
    """«Spazi», e con la stessa vista Ada e la API: con «I responsabili dei documenti vedono gli spazi personali»
    spenta (la partenza) un responsabile non vede, non rinomina e non elimina gli spazi personali dei colleghi, come
    per i loro documenti; i suoi e gli spazi condivisi sì. Accesa, vede anche quelli dei colleghi."""
    from ai import strumenti
    from ai.strumenti import viste
    from ai.strumenti.registro import ErroreStrumento
    from core import parametri
    from core.models import TokenApi
    azienda, resp = s["azienda"], s["resp"]
    ricerche = crea_spazio(azienda, s["anna"], "Ricerche di Anna", Spazio.PERSONALE)       # vuoto: si eliminerebbe
    suo = crea_spazio(azienda, resp, "Appunti del responsabile", Spazio.PERSONALE)
    crea_spazio(azienda, resp, "Gara Sassari", Spazio.CONDIVISO)
    client.force_login(resp)
    html = client.get("/documenti/spazi/").content.decode()
    assert "Appunti del responsabile" in html and "Gara Sassari" in html and "Ricerche di Anna" not in html
    assert client.get(f"/documenti/spazi/{suo.pk}/").status_code == 200
    for spazio in (ricerche, spazio_personale(s["anna"], azienda)):
        assert client.get(f"/documenti/spazi/{spazio.pk}/").status_code == 404
        r = client.post(f"/documenti/spazi/{spazio.pk}/modifica/", {"nome": "Rinominato", "descrizione": "",
                                                                    "quota_mb": "0"})
        assert r.status_code == 404
        assert client.post(f"/documenti/spazi/{spazio.pk}/elimina/").status_code == 404
    assert sorted(Spazio.objects.filter(proprietario=s["anna"]).values_list("nome", flat=True)) == [
        "Il mio spazio", "Ricerche di Anna"]
    contesto = strumenti.Contesto(utente=resp, azienda=azienda)
    assert "Ricerche di Anna" not in str(viste.cerca_record(contesto, "documenti.spazi"))
    with pytest.raises(ErroreStrumento):
        viste.leggi_record(contesto, "documenti.spazi", ricerche.pk)
    _, token = TokenApi.genera(resp, "t")
    api = f"/api/v1/documenti/spazi/{ricerche.pk}/"
    assert client.get(api, HTTP_AUTHORIZATION=f"Bearer {token}").status_code == 404
    parametri.scrivi("documenti.responsabili_vedono_personali", True, azienda)       # se l'azienda lo decide
    assert "Ricerche di Anna" in client.get("/documenti/spazi/").content.decode()
    assert client.get(f"/documenti/spazi/{ricerche.pk}/").status_code == 200
    assert viste.leggi_record(contesto, "documenti.spazi", ricerche.pk)["nome"] == "Ricerche di Anna"
    assert client.get(api, HTTP_AUTHORIZATION=f"Bearer {token}").status_code == 200


def test_richieste_chi_le_vede_e_chi_le_modifica(client, s):
    entro = OGGI + datetime.timedelta(days=7)
    a_hr = Richiesta.objects.create(azienda=s["azienda"], titolo="Certificato di malattia", cartella=s["riservata"],
                                    destinatario=s["anna"], richiesta_da=s["resp"], scadenza=entro)
    di_luca = Richiesta.objects.create(azienda=s["azienda"], titolo="Offerta firmata", cartella=s["comune"],
                                       destinatario=s["anna"], richiesta_da=s["luca"], scadenza=entro)
    client.force_login(s["marco"])                    # collega qualsiasi: vede quella sulla cartella che vede
    html = client.get("/documenti/richieste/").content.decode()
    assert "Offerta firmata" in html and "Certificato di malattia" not in html
    assert client.get(f"/documenti/richieste/{a_hr.pk}/").status_code == 404
    assert client.get(f"/documenti/richieste/{di_luca.pk}/modifica/").status_code == 403
    assert "Annulla la richiesta" not in client.get(f"/documenti/richieste/{di_luca.pk}/").content.decode()
    client.force_login(s["sara"])
    assert "Certificato di malattia" not in client.get("/documenti/richieste/").content.decode()
    client.force_login(s["anna"])                     # chi la riceve la vede, anche sulla cartella riservata
    assert client.get(f"/documenti/richieste/{a_hr.pk}/").status_code == 200
    assert client.get(f"/documenti/richieste/{di_luca.pk}/modifica/").status_code == 403
    client.force_login(s["luca"])
    assert client.get(f"/documenti/richieste/{di_luca.pk}/modifica/").status_code == 200
    client.force_login(s["resp"])
    assert client.get(f"/documenti/richieste/{a_hr.pk}/modifica/").status_code == 200
    assert client.get(f"/documenti/richieste/{di_luca.pk}/modifica/").status_code == 200
