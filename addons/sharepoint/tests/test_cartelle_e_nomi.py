"""SharePoint con i permessi dei Documenti, i conflitti senza versioni precedenti e i nomi già usati su SharePoint.

- La «Cartella dei Documenti» di un collegamento si sceglie solo tra le cartelle che chi lo crea vede nei Documenti,
  con tutte le sottocartelle (pagina e Ada); un collegamento su una cartella che non vede tutta non lo modifica, non lo
  sposta, non lo elimina e non ne preme i pulsanti.
- «File allineati» e il «Da guardare:» della scheda mostrano i nomi dei file solo delle cartelle che chi guarda vede;
  l'«Ultimo esito» non ha nomi di file (lista, scheda, Ada).
- Con «Versioni precedenti da tenere per ogni documento» a 0 un conflitto tiene il contenuto di adabox in una copia.
- Caricamenti e rinomine verso SharePoint non sostituiscono un altro file con lo stesso nome: il documento prende un
  nome nuovo, e l'avviso lo dice; il file già allineato si aggiorna come prima."""
import importlib
import json
from types import SimpleNamespace

import httpx2 as httpx
import pytest
from django.apps import apps
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile

from core import parametri
from documenti import servizi
from documenti.models import Cartella, Documento
from sharepoint import graph, prova
from sharepoint.models import CollegamentoSharePoint, FileProva, FileSharePoint

from .test_sharepoint import (DA, ENTRAMBI, URL, VERSO, _avvisi, _carica, _client, _collegamento, _giro, _sp,  # noqa: F401
                              _testo, _utente, azienda, cartella, file_privati, prova_come_trasporto)

pytestmark = pytest.mark.django_db
TUTTI = ("view_collegamentosharepoint", "add_collegamentosharepoint", "change_collegamentosharepoint",
         "delete_collegamentosharepoint", "view_filesharepoint", "delete_filesharepoint")


@pytest.fixture
def scena(azienda):  # noqa: F811
    """Mario è Responsabile di SharePoint ma non dell'ufficio del personale; Lucia lo è di tutti e due."""
    ufficio = Group.objects.create(name="Ufficio del personale")
    aperta = Cartella.objects.create(azienda=azienda, nome="Contratti")
    personale = Cartella.objects.create(azienda=azienda, nome="Personale")
    personale.gruppi_lettura.set([ufficio])
    amministrazione = Cartella.objects.create(azienda=azienda, nome="Amministrazione")
    buste = Cartella.objects.create(azienda=azienda, nome="Buste paga", padre=amministrazione)
    buste.gruppi_lettura.set([ufficio])
    mario = _utente(azienda, *TUTTI, nome="mario")
    lucia = _utente(azienda, *TUTTI, nome="lucia")
    lucia.groups.add(ufficio)
    return SimpleNamespace(aperta=aperta, personale=personale, amministrazione=amministrazione, buste=buste,
                           mario=mario, lucia=User.objects.get(pk=lucia.pk))


def _contesto(utente, azienda):
    from ai import strumenti
    return strumenti.Contesto(utente=utente, azienda=azienda)


# --- quale cartella si collega ----------------------------------------------------------------------------------------

def test_si_collegano_solo_le_cartelle_che_si_vedono_con_le_sottocartelle(client, scena):
    from core.viste import registry
    vista = registry.per_modello(CollegamentoSharePoint)
    richiesta = SimpleNamespace(user=scena.mario, azienda=scena.aperta.azienda)
    scelte = set(vista.get_form_class(richiesta)().fields["cartella"].queryset.values_list("pk", flat=True))
    assert scena.aperta.pk in scelte
    assert not {scena.personale.pk, scena.amministrazione.pk, scena.buste.pk} & scelte    # Amministrazione: le buste paga

    dati = {"nome": "Amministrazione", "cartella": scena.amministrazione.pk, "verso": VERSO, "modalita": "prova",
            "attivo": "on", "percorso": "Adabox"}
    client.force_login(scena.mario)
    for scelta in (scena.amministrazione, scena.personale):
        assert client.post(URL + "nuovo/", {**dati, "cartella": scelta.pk}).status_code == 200      # il form con l'errore
    assert not CollegamentoSharePoint.objects.exists()
    client.force_login(scena.lucia)
    assert client.post(URL + "nuovo/", dati).status_code == 302
    assert CollegamentoSharePoint.objects.get().cartella == scena.amministrazione


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_ada_collega_solo_le_cartelle_che_si_vedono(scena):
    from ai import strumenti
    from ai.strumenti import scritture
    contesto = _contesto(scena.mario, scena.aperta.azienda)
    campi = {"nome": "Buste", "cartella": scena.amministrazione.pk, "verso": VERSO, "modalita": "prova", "attivo": True}
    with pytest.raises(strumenti.ErroreStrumento, match="Dati non validi"):
        scritture.anteprima_crea(contesto, "sharepoint.collegamenti", campi)
    assert scritture.anteprima_crea(contesto, "sharepoint.collegamenti", {**campi, "cartella": scena.aperta.pk})
    c = _collegamento(scena.amministrazione)
    with pytest.raises(PermissionDenied):
        scritture.anteprima_modifica(contesto, "sharepoint.collegamenti", c.pk, {"verso": VERSO})
    with pytest.raises(PermissionDenied):
        scritture.anteprima_modifica(contesto, "sharepoint.collegamenti", c.pk, {"cartella": scena.aperta.pk})
    assert scritture.anteprima_modifica(_contesto(scena.lucia, scena.aperta.azienda), "sharepoint.collegamenti", c.pk,
                                        {"verso": VERSO})


def test_un_collegamento_su_una_cartella_che_non_vede_tutta_si_guarda_soltanto(client, scena):
    c = _collegamento(scena.amministrazione)            # «Da adabox a SharePoint» copierebbe le buste paga
    client.force_login(scena.mario)
    pagina = client.get(f"{URL}{c.pk}/").content.decode()
    assert "Amministrazione" in pagina and "Come funziona" in pagina
    assert f"{URL}{c.pk}/modifica/" not in pagina and f"{URL}{c.pk}/elimina/" not in pagina
    assert f"{URL}{c.pk}/bottone/" not in pagina                    # nessun pulsante
    assert client.get(f"{URL}{c.pk}/modifica/").status_code == 403
    dati = {"nome": c.nome, "cartella": scena.amministrazione.pk, "verso": VERSO, "modalita": "prova", "attivo": "on",
            "percorso": "Adabox"}
    assert client.post(f"{URL}{c.pk}/modifica/", dati).status_code == 403
    assert client.post(f"{URL}{c.pk}/modifica/", {**dati, "verso": DA, "cartella": scena.aperta.pk}).status_code == 403
    for bottone in ("sincronizza", "verifica", "simula_nuovo", "simula_modifica"):
        assert client.post(f"{URL}{c.pk}/bottone/{bottone}/").status_code == 403
    assert client.post(f"{URL}{c.pk}/elimina/").status_code == 403
    c.refresh_from_db()
    assert c.verso == DA and c.cartella == scena.amministrazione and not FileProva.objects.filter(collegamento=c).exists()
    client.force_login(scena.lucia)
    assert client.get(f"{URL}{c.pk}/modifica/").status_code == 200
    assert client.post(f"{URL}{c.pk}/modifica/", dati).status_code == 302


# --- che cosa si vede dei file ----------------------------------------------------------------------------------------

def test_file_allineati_e_da_guardare_solo_delle_cartelle_che_si_vedono(client, scena):
    c = _collegamento(scena.amministrazione)
    prova.prepara(c)
    prova.scrivi(c, "Adabox/Fattura 12.txt", b"fattura")
    prova.scrivi(c, "Adabox/Buste paga/Rossi 2026-11.txt", b"busta")
    prova.scrivi(c, "Adabox/Buste paga/Rossi.exe", b"MZ")          # non passa: da guardare, tra le buste paga
    prova.scrivi(c, "Adabox/Bianchi.exe", b"MZ")                   # non passa: da guardare, dove la vede anche Mario
    esito = _giro(c)
    assert "3 file copiati da SharePoint" in esito and "Da guardare: 2 file" in esito
    assert "Rossi" not in esito and "Bianchi" not in esito
    assert Documento.objects.get(nome="Rossi 2026-11.txt").cartella == scena.buste
    riga = FileSharePoint.objects.get(percorso="Buste paga/Rossi 2026-11.txt")

    client.force_login(scena.mario)
    lista = client.get("/sharepoint/file/").content.decode()
    assert "Fattura 12.txt" in lista and "Rossi" not in lista
    assert client.get(f"/sharepoint/file/{riga.pk}/").status_code == 404
    assert "Rossi" not in client.get(URL).content.decode()
    scheda = client.get(f"{URL}{c.pk}/").content.decode()
    assert "Bianchi.exe" in scheda and "Rossi" not in scheda
    assert "E altri 1 file in cartelle che non vedi nei Documenti" in scheda
    assert "I file della SharePoint finta li vede solo chi vede" in scheda

    client.force_login(scena.lucia)
    assert "Rossi 2026-11.txt" in client.get("/sharepoint/file/").content.decode()
    scheda = client.get(f"{URL}{c.pk}/").content.decode()
    assert "Rossi.exe" in scheda and "Bianchi.exe" in scheda and "cartelle che non vedi" not in scheda


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_ada_legge_i_file_e_gli_esiti_come_la_pagina(scena):
    from ai import strumenti
    from ai.strumenti import viste
    c = _collegamento(scena.amministrazione)
    prova.prepara(c)
    prova.scrivi(c, "Adabox/Buste paga/Rossi 2026-11.txt", b"busta")
    prova.scrivi(c, "Adabox/Buste paga/Rossi.exe", b"MZ")
    _giro(c)
    contesto = _contesto(scena.mario, scena.aperta.azienda)
    trovati = viste.cerca_record(contesto, "sharepoint.file", campi=["percorso"])
    assert {r["percorso"] for r in trovati["risultati"]} == {"Benvenuto.txt"}
    riga = FileSharePoint.objects.get(percorso="Buste paga/Rossi 2026-11.txt")
    with pytest.raises(strumenti.ErroreStrumento):
        viste.leggi_record(contesto, "sharepoint.file", riga.pk)
    letto = viste.leggi_record(contesto, "sharepoint.collegamenti", c.pk)
    assert "Rossi" not in json.dumps(letto, default=str) and "Da guardare: 1 file" in letto["ultimo_esito"]
    assert viste.cerca_record(contesto, "sharepoint.collegamenti", filtri={"ultimo_esito__icontains": "Rossi"})["totale"] == 0
    tutti = viste.cerca_record(_contesto(scena.lucia, scena.aperta.azienda), "sharepoint.file", campi=["percorso"])
    assert {r["percorso"] for r in tutti["risultati"]} == {"Benvenuto.txt", "Buste paga/Rossi 2026-11.txt"}


def test_gli_esiti_gia_salvati_perdono_i_nomi(cartella):  # noqa: F811
    migrazione = importlib.import_module("sharepoint.migrations.0002_avvisi_dell_ultimo_giro")
    c = _collegamento(cartella)
    CollegamentoSharePoint.objects.filter(pk=c.pk).update(
        ultimo_esito="1 file copiati da SharePoint. Da guardare: «Personale/Rossi.pdf» supera 20 MB, il massimo dei Documenti.")
    migrazione.esiti_senza_nomi(apps, None)
    c.refresh_from_db()
    assert c.ultimo_esito == "1 file copiati da SharePoint. Da guardare: i dettagli dopo il prossimo giro."


# --- conflitti senza versioni precedenti ------------------------------------------------------------------------------

@pytest.mark.parametrize("verso, su_sharepoint", [(ENTRAMBI, True), (DA, False)])
def test_conflitto_senza_versioni_precedenti_tiene_adabox_in_una_copia(cartella, verso, su_sharepoint):  # noqa: F811
    parametri.scrivi("documenti.versioni_max", 0, cartella.azienda)
    c = _collegamento(cartella, verso=verso)
    prova.prepara(c)
    prova.scrivi(c, "Adabox/Listino.txt", b"di partenza")
    _giro(c)
    doc = Documento.objects.get(cartella=cartella, nome="Listino.txt")
    servizi.nuova_versione(doc, ContentFile(b"modificato qui", name="x.txt"))
    prova.scrivi(c, "Adabox/Listino.txt", b"modificato la")
    esito = _giro(c)
    assert _testo(doc) == b"modificato la"
    copia = Documento.objects.get(cartella=cartella, nome="Listino (copia di adabox).txt")
    assert _testo(copia) == b"modificato qui"                      # niente si perde
    assert _avvisi(c) == ["«Listino.txt» cambiato da entrambe le parti: tenuto quello di SharePoint, quello di "
                          "adabox è nel documento «Listino (copia di adabox).txt»"]
    assert "Da guardare: 1 file" in esito
    assert FileProva.objects.filter(percorso="Adabox/Listino (copia di adabox).txt").exists() == su_sharepoint
    assert "0 file copiati da SharePoint" in _giro(c) and Documento.objects.filter(nome__contains="copia di").count() == 1


# --- nomi già usati su SharePoint -------------------------------------------------------------------------------------

def test_un_documento_nuovo_non_sostituisce_un_altro_file_con_lo_stesso_nome(cartella):  # noqa: F811
    c = _collegamento(cartella, verso=VERSO)
    prova.prepara(c)
    prova.scrivi(c, "Adabox/Offerta.txt", b"di sharepoint")
    doc = _carica(cartella, "Offerta.txt", b"di adabox")
    esito = _giro(c)
    assert "1 file copiati su SharePoint" in esito and "Da guardare: 1 file" in esito
    assert _sp(c, "Adabox/Offerta.txt") == b"di sharepoint" and _sp(c, "Adabox/Offerta (2).txt") == b"di adabox"
    assert _avvisi(c) == ["«Offerta.txt»: su SharePoint c'è già un altro file con questo nome, il documento è lì come "
                          "«Offerta (2).txt»"]
    assert FileSharePoint.objects.get(documento=doc).percorso == "Offerta (2).txt"
    assert "0 file copiati" in _giro(c) and _avvisi(c) == []       # non riprova a rinominarlo
    servizi.nuova_versione(doc, ContentFile(b"di adabox, v2", name="x.txt"))
    assert "1 file copiati" in _giro(c) and _avvisi(c) == []       # il file allineato si aggiorna come prima
    assert _sp(c, "Adabox/Offerta (2).txt") == b"di adabox, v2" and _sp(c, "Adabox/Offerta.txt") == b"di sharepoint"


def test_una_rinomina_non_sostituisce_un_altro_file(cartella):  # noqa: F811
    c = _collegamento(cartella, verso=VERSO)
    a = _carica(cartella, "A.txt", b"a")
    _carica(cartella, "B.txt", b"b")
    assert "2 file copiati" in _giro(c)
    Documento.objects.filter(pk=a.pk).update(nome="B.txt")
    _giro(c)
    assert _sp(c, "Adabox/B.txt") == b"b" and _sp(c, "Adabox/B (2).txt") == b"a"
    assert not FileProva.objects.filter(percorso="Adabox/A.txt").exists()          # spostato, non duplicato
    assert _avvisi(c) == ["«B.txt»: su SharePoint c'è già un altro file con questo nome, il documento è lì come «B (2).txt»"]
    assert "0 file copiati" in _giro(c)


def test_nemmeno_i_file_grandi_con_la_sessione(cartella, monkeypatch):  # noqa: F811
    monkeypatch.setattr(graph, "PICCOLO", 1000)
    monkeypatch.setattr(graph, "PEZZO", 320)
    c = _collegamento(cartella, verso=VERSO)
    prova.prepara(c)
    prova.scrivi(c, "Adabox/Grande.bin", b"altro")
    contenuto = bytes(range(256)) * 10
    doc = _carica(cartella, "Grande.bin", contenuto)
    assert "1 file copiati" in _giro(c)
    assert _sp(c, "Adabox/Grande.bin") == b"altro" and _sp(c, "Adabox/Grande (2).bin") == contenuto
    servizi.nuova_versione(doc, ContentFile(contenuto[::-1], name="x.bin"))
    assert "1 file copiati" in _giro(c)
    assert _sp(c, "Adabox/Grande (2).bin") == contenuto[::-1] and _sp(c, "Adabox/Grande.bin") == b"altro"


def test_graph_non_chiede_mai_di_sostituire():
    chiamate = []

    def gestore(r):
        if r.url.host == "login.microsoftonline.com":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        chiamate.append(r)
        if r.method == "GET":
            occupati = {"/v1.0/drives/d/items/p:/Offerta.pdf:": "altro", "/v1.0/drives/d/items/p:/Mio.pdf:": "mio"}
            return httpx.Response(200, json={"id": occupati[r.url.path]}) if r.url.path in occupati else \
                httpx.Response(404, json={"error": {"code": "itemNotFound", "message": "no"}})
        if r.method == "PUT":                                           # nato un attimo prima
            return httpx.Response(409, json={"error": {"code": "nameAlreadyExists", "message": "esiste"}})
        return httpx.Response(200, json={"id": "mio", "name": json.loads(r.content)["name"]})

    g = _client(gestore)
    with pytest.raises(graph.NomeOccupato):
        g.carica("d", "p", "Offerta.pdf", b"x")
    assert [c.method for c in chiamate] == ["GET"]                      # nemmeno ci prova
    with pytest.raises(graph.NomeOccupato):
        g.carica("d", "p", "Nuovo.pdf", b"x")
    assert chiamate[-1].method == "PUT" and chiamate[-1].url.params["@microsoft.graph.conflictBehavior"] == "fail"
    with pytest.raises(graph.NomeOccupato):
        g.sposta("d", "mio", "p", "Offerta.pdf")
    assert g.sposta("d", "mio", "p", "Mio.pdf")["name"] == "Mio.pdf"   # il suo stesso nome
    assert json.loads(chiamate[-1].content)["@microsoft.graph.conflictBehavior"] == "fail"


# --- nomi di cartella lunghi ------------------------------------------------------------------------------------------

def test_una_cartella_con_il_nome_lungo_non_sposta_i_file(cartella):  # noqa: F811
    """I nomi delle cartelle dei Documenti si fermano a 120 caratteri: il file in una cartella di SharePoint con un nome
    più lungo resta dov'è, non si sposta in una cartella nuova con il nome accorciato."""
    c = _collegamento(cartella, verso=ENTRAMBI)
    lunga = "Verbali delle riunioni " + "del consiglio di amministrazione " * 4
    prova.prepara(c)
    prova.scrivi(c, f"Adabox/{lunga}/Verbale.txt", b"verbale")
    _giro(c)
    doc = Documento.objects.get(nome="Verbale.txt")
    assert len(lunga) > 120 and doc.cartella.nome == lunga[:120]
    assert "0 file copiati da SharePoint, 0 file copiati su SharePoint" in _giro(c)
    assert list(FileProva.objects.filter(collegamento=c, percorso__endswith="Verbale.txt").values_list("percorso", flat=True)) == [
        f"Adabox/{lunga}/Verbale.txt"]
    servizi.nuova_versione(doc, ContentFile(b"verbale firmato", name="x.txt"))
    assert "1 file copiati su SharePoint" in _giro(c)
    assert _sp(c, f"Adabox/{lunga}/Verbale.txt") == b"verbale firmato"
