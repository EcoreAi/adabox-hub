"""SharePoint: il formato delle chiamate a Microsoft Graph, l'accesso «client credentials», l'allineamento nei due versi
contro la SharePoint finta e le garanzie di base del modulo (azienda, permessi, segreti)."""
from urllib.parse import parse_qs

import httpx2 as httpx
import pytest
from django.contrib.auth.models import Permission, User
from django.contrib.messages import get_messages
from django.core.files.base import ContentFile

from core.models import Azienda, Lavoro
from documenti import servizi
from documenti.models import Cartella, Documento, Versione
from sharepoint import graph, prova, sincronia
from sharepoint.forms import CollegamentoForm
from sharepoint.models import AvvisoSharePoint, CollegamentoSharePoint, FileProva, FileSharePoint

pytestmark = pytest.mark.django_db
URL = "/sharepoint/collegamenti/"
DA, VERSO, ENTRAMBI = CollegamentoSharePoint.DA_SHAREPOINT, CollegamentoSharePoint.VERSO_SHAREPOINT, CollegamentoSharePoint.ENTRAMBI


@pytest.fixture(autouse=True)
def file_privati(settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path


@pytest.fixture(autouse=True)
def prova_come_trasporto(monkeypatch):
    """La SharePoint finta come trasporto per i test: anche i documenti veri ci vanno (dal vero, con la prova, no)."""
    monkeypatch.setattr(sincronia, "PROVA_SOLO_I_SUOI_FILE", False)


@pytest.fixture
def azienda():
    return Azienda.objects.first()


@pytest.fixture
def cartella(azienda):
    return Cartella.objects.create(azienda=azienda, nome="Contratti")


def _collegamento(cartella, verso=DA, percorso="Adabox"):
    return CollegamentoSharePoint.objects.create(azienda=cartella.azienda, nome="Contratti", cartella=cartella, verso=verso,
                                                 percorso=percorso)


def _giro(c):
    return sincronia.giro(c.pk)


def _testo(doc):
    doc.refresh_from_db()
    with doc.file.open("rb") as f:
        return f.read()


def _sp(c, percorso):
    return bytes(FileProva.objects.get(collegamento=c, percorso=percorso).contenuto)


def _carica(cartella, nome, testo):
    return servizi.carica(cartella, ContentFile(testo, name=nome), None)


def _avvisi(c):
    return [a.testo for a in AvvisoSharePoint.objects.filter(collegamento=c)]


# --- valori scritti dall'utente -------------------------------------------------------------------------------------

def test_sito_tenant_e_percorso():
    assert graph.sito_valido("https://azienda.sharepoint.com/sites/Ufficio/Shared%20Documents/Forms/AllItems.aspx") == "azienda.sharepoint.com/sites/Ufficio"
    assert graph.sito_valido("azienda.sharepoint.com/teams/Vendite") == "azienda.sharepoint.com/teams/Vendite"
    assert graph.sito_valido("https://azienda.sharepoint.com/") == "azienda.sharepoint.com"
    for sbagliato in ("https://example.com/sites/x", "sharepoint.com", "", "https://azienda.sharepoint.com.evil.it/sites/x"):
        with pytest.raises(graph.ErroreSharePoint):
            graph.sito_valido(sbagliato)
    assert graph.tenant_valido(" Azienda.onmicrosoft.com ") == "azienda.onmicrosoft.com"
    assert graph.tenant_valido("72f988bf-86f1-41af-91ab-2d7cd011db47") == "72f988bf-86f1-41af-91ab-2d7cd011db47"
    with pytest.raises(graph.ErroreSharePoint):
        graph.tenant_valido("../evil")
    assert graph.percorso_pulito("/Commerciale//Contratti/") == "Commerciale/Contratti"
    with pytest.raises(graph.ErroreSharePoint):
        graph.percorso_pulito("Commerciale/../Segreti")
    assert graph.nome_per_sharepoint('Offerta: "Rossi"?.pdf') == "Offerta_ _Rossi__.pdf"


# --- il client Graph ------------------------------------------------------------------------------------------------

def _client(gestore, deposito=None):
    return graph.Graph("azienda.onmicrosoft.com", "app-id", "segreto", deposito=deposito, transport=httpx.MockTransport(gestore))


def test_token_client_credentials_e_nuovo_token_al_401():
    chiamate = []

    def gestore(r):
        chiamate.append(r)
        if r.url.host == "login.microsoftonline.com":
            dati = parse_qs(r.content.decode())
            assert r.url.path == "/azienda.onmicrosoft.com/oauth2/v2.0/token"
            assert dati == {"grant_type": ["client_credentials"], "client_id": ["app-id"], "client_secret": ["segreto"],
                            "scope": ["https://graph.microsoft.com/.default"]}
            numero = sum(1 for c in chiamate if c.url.host == "login.microsoftonline.com")
            return httpx.Response(200, json={"access_token": f"t{numero}", "expires_in": 3600})
        if r.headers["Authorization"] == "Bearer t1":
            return httpx.Response(401, json={"error": {"code": "InvalidAuthenticationToken", "message": "expired"}})
        assert r.url.path == "/v1.0/sites/azienda.sharepoint.com:/sites/Ufficio"
        return httpx.Response(200, json={"id": "sito-1", "displayName": "Ufficio"})

    salvati = []

    class Deposito(graph.Deposito):
        def salva(self, token, scade):
            salvati.append(token)

    assert _client(gestore, Deposito()).sito("azienda.sharepoint.com/sites/Ufficio")["nome"] == "Ufficio"
    assert salvati == ["t1", "t2"]


def test_errori_di_graph():
    def gestore(stato, **altro):
        def risposta(r):
            if r.url.host == "login.microsoftonline.com":
                return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
            return httpx.Response(stato, json={"error": {"code": "x", "message": "dettaglio"}}, **altro)
        return risposta

    with pytest.raises(graph.ErroreTemporaneo, match="429"):
        _client(gestore(429, headers={"Retry-After": "10"})).sito("a.sharepoint.com")
    with pytest.raises(graph.ErroreTemporaneo):
        _client(gestore(503)).sito("a.sharepoint.com")
    with pytest.raises(graph.ErroreSharePoint, match="Sites.Selected") as e:
        _client(gestore(403)).sito("a.sharepoint.com")
    assert not isinstance(e.value, graph.ErroreTemporaneo)
    with pytest.raises(graph.ErroreSharePoint, match="non esiste"):
        _client(gestore(404)).sito("a.sharepoint.com/sites/x")

    def rifiutato(r):
        return httpx.Response(400, json={"error": "unauthorized_client", "error_description": "AADSTS7000215: Invalid client secret."})
    with pytest.raises(graph.ErroreSharePoint, match="AADSTS7000215"):
        _client(rifiutato).sito("a.sharepoint.com")


def test_indirizzi_fuori_da_microsoft_rifiutati():
    def gestore(r):
        if r.url.host == "login.microsoftonline.com":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        if r.url.path.endswith("/content"):
            return httpx.Response(302, headers={"Location": "https://169.254.169.254/latest/meta-data"})
        return httpx.Response(200, json={"value": [], "@odata.nextLink": "https://evil.example/pagina2"})

    g = _client(gestore)
    with pytest.raises(graph.ErroreSharePoint, match="indirizzo inatteso"):
        g.scarica("d", "i", 1000)
    with pytest.raises(graph.ErroreSharePoint, match="pagina inatteso"):
        list(g.figli("d", "root"))


# --- da SharePoint ad adabox ----------------------------------------------------------------------------------------

def test_da_sharepoint_porta_file_e_sottocartelle(cartella):
    c = _collegamento(cartella)
    prova.prepara(c)
    for i in range(4):                                  # più di una pagina della prova: si segue @odata.nextLink
        prova.scrivi(c, f"Adabox/Offerte/Offerta {i}.txt", f"offerta {i}".encode())
    prova.scrivi(c, "Fuori/Altro.txt", b"non collegato")
    esito = _giro(c)
    assert "5 file copiati da SharePoint" in esito, esito
    offerte = Cartella.objects.get(padre=cartella, nome="Offerte")
    assert offerte.documenti.count() == 4 and _testo(offerte.documenti.get(nome="Offerta 2.txt")) == b"offerta 2"
    assert cartella.documenti.get().nome == "Benvenuto.txt"
    assert not Documento.objects.filter(nome="Altro.txt").exists()
    c.refresh_from_db()
    assert not c.in_errore and c.ultimo_giro and c.accesso_cifrato and b"prova-graph" not in c.accesso_cifrato.encode()
    assert "0 file copiati" in _giro(c)                 # niente è cambiato: niente si scarica


def test_da_sharepoint_modifica_spostamento_e_cancellazione(cartella):
    c = _collegamento(cartella)
    prova.prepara(c)
    f = prova.scrivi(c, "Adabox/Listino.csv", b"v1")
    _giro(c)
    doc = Documento.objects.get(nome="Listino.csv")
    prova.scrivi(c, "Adabox/Listino.csv", b"v2")
    assert "1 file copiati" in _giro(c)
    assert _testo(doc) == b"v2" and doc.versione == 2 and Versione.objects.filter(documento=doc).count() == 1
    f.refresh_from_db()
    f.percorso = "Adabox/Archivio/Listino 2026.csv"     # rinominato e spostato su SharePoint
    f.save()
    FileProva.objects.create(collegamento=c, percorso="Adabox/Archivio", cartella=True, id_esterno="Farch", ctag="x")
    assert "0 file copiati" in _giro(c)
    doc.refresh_from_db()
    assert doc.nome == "Listino 2026.csv" and doc.cartella.nome == "Archivio" and doc.cartella.padre == cartella
    FileProva.objects.filter(pk=f.pk).delete()
    assert "1 documenti nel cestino" in _giro(c)
    doc.refresh_from_db()
    assert doc.cestinato_il is not None and not FileSharePoint.objects.filter(documento=doc).exists()


def test_da_sharepoint_non_scrive_e_non_crea_cartelle(cartella):
    c = _collegamento(cartella, percorso="Non esiste")
    FileProva.objects.create(collegamento=c, percorso="Altro", cartella=True, id_esterno="F1", ctag="x")
    _carica(cartella, "Solo qui.txt", b"adabox")
    esito = _giro(c)
    c.refresh_from_db()
    assert c.in_errore and "Non esiste" in esito
    assert not FileProva.objects.filter(percorso__startswith="Non esiste").exists()


def test_file_troppo_grandi_o_vietati_restano_fuori(cartella, settings):
    c = _collegamento(cartella)
    prova.prepara(c)
    prova.scrivi(c, "Adabox/virus.exe", b"MZ")
    prova.scrivi(c, "Adabox/enorme.bin", b"x" * (21 * 1024 * 1024))
    esito = _giro(c)
    assert "Da guardare: 2 file" in esito and "virus.exe" not in esito, esito     # i nomi negli avvisi
    avvisi = " ".join(_avvisi(c))
    assert "virus.exe" in avvisi and "enorme.bin" in avvisi and "supera 20 MB" in avvisi
    assert set(Documento.objects.values_list("nome", flat=True)) == {"Benvenuto.txt"}


# --- da adabox a SharePoint -----------------------------------------------------------------------------------------

def test_verso_sharepoint_carica_aggiorna_e_rinomina(cartella):
    c = _collegamento(cartella, verso=VERSO, percorso="Da adabox/Contratti")
    sotto = Cartella.objects.create(azienda=cartella.azienda, nome="Clienti: 2026", padre=cartella)
    uno = _carica(cartella, "Contratto quadro.txt", b"bozza")
    due = _carica(sotto, "Rossi?.txt", b"rossi")
    prova.prepara(c)
    prova.scrivi(c, "Da adabox/Contratti/Solo su SharePoint.txt", b"resta la")
    esito = _giro(c)
    assert "2 file copiati su SharePoint" in esito and "da SharePoint" not in esito, esito
    assert _sp(c, "Da adabox/Contratti/Contratto quadro.txt") == b"bozza"
    assert _sp(c, "Da adabox/Contratti/Clienti_ 2026/Rossi_.txt") == b"rossi"
    assert not Documento.objects.filter(nome="Solo su SharePoint.txt").exists()
    assert "0 file copiati" in _giro(c)
    servizi.nuova_versione(uno, ContentFile(b"firmato", name="x.txt"))
    Documento.objects.filter(pk=due.pk).update(nome="Rossi Srl.txt")
    assert "2 file copiati" in _giro(c)
    assert _sp(c, "Da adabox/Contratti/Contratto quadro.txt") == b"firmato"
    assert _sp(c, "Da adabox/Contratti/Clienti_ 2026/Rossi Srl.txt") == b"rossi"
    assert not FileProva.objects.filter(percorso__endswith="Rossi_.txt").exists()     # spostato, non duplicato
    servizi.cestina([uno])
    _giro(c)
    assert FileProva.objects.filter(percorso="Da adabox/Contratti/Contratto quadro.txt").exists()   # su SharePoint non si cancella


def test_file_grandi_con_la_sessione_di_caricamento(cartella, monkeypatch):
    monkeypatch.setattr(graph, "PICCOLO", 1000)
    monkeypatch.setattr(graph, "PEZZO", 320)
    c = _collegamento(cartella, verso=VERSO)
    contenuto = bytes(range(256)) * 10
    _carica(cartella, "Grande.bin", contenuto)
    assert "1 file copiati" in _giro(c)
    assert _sp(c, "Adabox/Grande.bin") == contenuto


# --- nei due versi --------------------------------------------------------------------------------------------------

def test_entrambi_senza_rimbalzi_e_con_il_conflitto(cartella):
    c = _collegamento(cartella, verso=ENTRAMBI)
    qui = _carica(cartella, "Da adabox.txt", b"adabox")
    esito = _giro(c)
    assert "1 file copiati da SharePoint" in esito and "1 file copiati su SharePoint" in esito, esito   # il benvenuto e il nostro
    assert "0 file copiati da SharePoint, 0 file copiati su SharePoint" in _giro(c)
    servizi.nuova_versione(qui, ContentFile(b"modificato qui", name="x.txt"))
    prova.scrivi(c, "Adabox/Da adabox.txt", b"modificato la")
    esito = _giro(c)
    assert "Da guardare: 1 file" in esito
    assert _avvisi(c) == ["«Da adabox.txt» cambiato da entrambe le parti: tenuto quello di SharePoint, quello di "
                          "adabox è tra le versioni precedenti"]
    assert _testo(qui) == b"modificato la" and _sp(c, "Adabox/Da adabox.txt") == b"modificato la"
    with qui.versioni.get(numero=2).file.open("rb") as f:
        assert f.read() == b"modificato qui"                  # niente si perde
    assert "0 file copiati da SharePoint, 0 file copiati su SharePoint" in _giro(c)


def test_entrambi_un_documento_bloccato_non_sovrascrive_sharepoint(cartella):
    """Chi ha bloccato il documento lo cambia, e intanto cambia anche su SharePoint: quello di SharePoint non si
    sovrascrive; dopo lo sblocco arriva, e quello di adabox resta tra le versioni precedenti."""
    c = _collegamento(cartella, verso=ENTRAMBI)
    lucia = User.objects.create_user("lucia", "l@example.com", "x")
    qui = _carica(cartella, "Offerta.txt", b"di partenza")
    _giro(c)
    Documento.objects.filter(pk=qui.pk).update(bloccato_da=lucia)
    qui.refresh_from_db()
    servizi.nuova_versione(qui, ContentFile(b"modificato da lucia", name="x.txt"), lucia)
    prova.scrivi(c, "Adabox/Offerta.txt", b"modificato la")
    _giro(c)
    assert _sp(c, "Adabox/Offerta.txt") == b"modificato la" and _testo(qui) == b"modificato da lucia"
    assert _avvisi(c) == ["«Offerta.txt» cambiato da entrambe le parti, ma è bloccato in adabox da lucia: non va su SharePoint, e "
                          "dopo lo sblocco arriva quello di SharePoint mentre quello di adabox resta tra le versioni precedenti (o in "
                          "una copia, se i Documenti non tengono versioni)"]
    Documento.objects.filter(pk=qui.pk).update(bloccato_da=None)
    _giro(c)
    assert _testo(qui) == b"modificato la" and _sp(c, "Adabox/Offerta.txt") == b"modificato la"
    assert any(_contenuto(v) == b"modificato da lucia" for v in qui.versioni.all())           # niente si perde


def test_un_file_nuovo_con_il_nome_di_un_documento_bloccato_aspetta_lo_sblocco(cartella):
    c = _collegamento(cartella)
    lucia = User.objects.create_user("lucia", "l@example.com", "x")
    doc = _carica(cartella, "Listino.csv", b"di adabox")
    Documento.objects.filter(pk=doc.pk).update(bloccato_da=lucia)
    prova.prepara(c)
    prova.scrivi(c, "Adabox/Listino.csv", b"di sharepoint")
    _giro(c)
    assert _testo(doc) == b"di adabox" and doc.versione == 1 and not FileSharePoint.objects.filter(documento=doc).exists()
    assert _avvisi(c) == ["«Listino.csv»: in adabox c'è un documento con lo stesso nome, bloccato da lucia: il file ne diventa "
                          "una versione nuova dopo lo sblocco"]
    Documento.objects.filter(pk=doc.pk).update(bloccato_da=None)
    _giro(c)
    assert _testo(doc) == b"di sharepoint" and doc.versione == 2


def _contenuto(versione):
    with versione.file.open("rb") as f:
        return f.read()


def test_un_giro_alla_volta(cartella):
    c = _collegamento(cartella)
    assert sincronia._prendi(c.pk)
    assert _giro(c) == "c'è già un giro in corso"


# --- modulo, pagine e permessi --------------------------------------------------------------------------------------

def _utente(azienda, *permessi, nome="prova"):
    """Un utente con i permessi di SharePoint indicati; vede i Documenti (le cartelle senza gruppi)."""
    u = User.objects.create_user(nome, f"{nome}@example.com", "x")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="sharepoint", codename__in=permessi))
    if permessi:
        u.user_permissions.add(Permission.objects.get(content_type__app_label="documenti", codename="view_documento"))
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.save()
    return User.objects.get(pk=u.pk)


def test_si_crea_vero_con_il_segreto_cifrato(client, azienda, cartella):
    client.force_login(_utente(azienda, "view_collegamentosharepoint", "add_collegamentosharepoint"))
    dati = {"nome": "Contratti", "cartella": cartella.pk, "verso": DA, "modalita": "vera", "attivo": "on",
            "sito": "https://azienda.sharepoint.com/sites/Ufficio/SitePages/Home.aspx", "libreria": "", "percorso": "/Contratti/",
            "tenant": "azienda.onmicrosoft.com", "client_id": "app-id", "nuovo_segreto": "S3greto~molto.lungo"}
    risposta = client.post(URL + "nuovo/", dati)
    assert risposta.status_code == 302, risposta.content.decode()[:2000]
    c = CollegamentoSharePoint.objects.get()
    assert c.azienda == azienda and c.sito == "azienda.sharepoint.com/sites/Ufficio" and c.percorso == "Contratti"
    assert c.segreto() == "S3greto~molto.lungo" and "S3greto" not in c.segreto_cifrato
    pagina = client.get(f"{URL}{c.pk}/").content.decode()
    assert "S3greto" not in pagina and "salvato (cifrato)" in pagina


def test_modulo_vero_vuole_le_credenziali_e_niente_sovrapposizioni(azienda, cartella):
    form = CollegamentoForm(data={"nome": "x", "cartella": cartella.pk, "verso": DA, "modalita": "vera", "sito": "example.com"})
    assert not form.is_valid()
    assert {"sito", "tenant", "client_id", "nuovo_segreto"} <= set(form.errors)
    _collegamento(cartella)
    sotto = Cartella.objects.create(azienda=azienda, nome="Sotto", padre=cartella)
    form = CollegamentoForm(data={"nome": "y", "cartella": sotto.pk, "verso": DA, "modalita": "prova"})
    assert not form.is_valid() and "già dentro" in str(form.errors["cartella"])


def test_cambiare_modalita_azzera_la_corrispondenza(cartella):
    c = _collegamento(cartella)
    _giro(c)
    assert FileSharePoint.objects.filter(collegamento=c).exists()
    form = CollegamentoForm(instance=c, data={"nome": c.nome, "cartella": cartella.pk, "verso": DA, "modalita": "vera",
                                              "sito": "azienda.sharepoint.com", "tenant": "azienda.onmicrosoft.com",
                                              "client_id": "app", "nuovo_segreto": "s", "percorso": "Adabox"})
    assert form.is_valid(), form.errors
    form.save()
    assert not FileSharePoint.objects.filter(collegamento=c).exists() and not FileProva.objects.filter(collegamento=c).exists()


def test_passare_al_vero_mette_nel_cestino_i_file_della_prova(client, azienda, cartella):
    c = _collegamento(cartella, verso=ENTRAMBI)
    client.force_login(_utente(azienda, "view_collegamentosharepoint", "change_collegamentosharepoint"))
    client.post(f"{URL}{c.pk}/bottone/simula_nuovo/")                  # Benvenuto.txt e un file simulato
    vero = _carica(cartella, "Vero.txt", b"caricato in adabox")
    _giro(c)
    simulato = Documento.objects.exclude(nome__in=["Benvenuto.txt", "Vero.txt"]).get(cartella=cartella)
    Documento.objects.filter(pk=simulato.pk).update(bloccato_da=User.objects.create_user("lucia", "l@example.com", "x"))
    r = client.post(f"{URL}{c.pk}/modifica/", {
        "nome": c.nome, "cartella": cartella.pk, "verso": ENTRAMBI, "modalita": "vera", "attivo": "on", "sito": "azienda.sharepoint.com",
        "libreria": "", "percorso": "Adabox", "tenant": "azienda.onmicrosoft.com", "client_id": "app", "nuovo_segreto": "s"})
    assert r.status_code == 302, r.content.decode()[:2000]
    assert (f"Nel cestino dei Documenti i file della prova: «Benvenuto.txt». Restano, perché bloccati: «{simulato.nome}»: se non "
            "servono, toglili dopo lo sblocco.") in [str(m) for m in get_messages(r.wsgi_request)]
    assert Documento.objects.get(nome="Benvenuto.txt").cestinato_il is not None
    simulato.refresh_from_db()
    vero.refresh_from_db()
    assert simulato.cestinato_il is None and vero.cestinato_il is None         # bloccato, e caricato in adabox: restano


def test_in_prova_i_documenti_veri_non_vanno_sulla_sharepoint_finta(cartella, monkeypatch):
    monkeypatch.setattr(sincronia, "PROVA_SOLO_I_SUOI_FILE", True)
    c = _collegamento(cartella, verso=ENTRAMBI)
    _carica(cartella, "Vero.txt", b"documento vero")
    esito = _giro(c)
    assert not FileProva.objects.filter(collegamento=c, percorso="Adabox/Vero.txt").exists()
    assert "In prova i documenti veri non vanno sulla SharePoint finta: 1 partiranno con il collegamento vero." in esito
    benvenuto = Documento.objects.get(cartella=cartella, nome="Benvenuto.txt")
    servizi.nuova_versione(benvenuto, ContentFile(b"cambiato in adabox", name="x.txt"))
    _giro(c)
    assert _sp(c, "Adabox/Benvenuto.txt") == b"cambiato in adabox"      # i file della prova sì


def test_da_controllare_nell_elenco(client, azienda, cartella):
    CollegamentoSharePoint.objects.filter(pk=_collegamento(cartella).pk).update(nome="Offerte a posto")
    CollegamentoSharePoint.objects.create(azienda=azienda, nome="Listini rotti", cartella=Cartella.objects.create(azienda=azienda, nome="Listini"),
                                          verso=DA, in_errore=True)
    client.force_login(_utente(azienda, "view_collegamentosharepoint"))
    pagina = client.get(URL).content.decode()
    assert "Da controllare" in pagina and "Offerte a posto" in pagina
    filtrata = client.get(URL + "?f_in_errore=1").content.decode()
    assert "Listini rotti" in filtrata and "Offerte a posto" not in filtrata


def test_l_aiuto_chiede_la_scrittura_solo_ai_versi_che_scrivono(client, azienda, cartella):
    c = _collegamento(cartella)
    CollegamentoSharePoint.objects.filter(pk=c.pk).update(modalita=CollegamentoSharePoint.VERA)
    client.force_login(_utente(azienda, "view_collegamentosharepoint"))
    assert "accesso in lettura (in questo verso adabox legge soltanto) al sito" in client.get(f"{URL}{c.pk}/").content.decode()
    CollegamentoSharePoint.objects.filter(pk=c.pk).update(verso=ENTRAMBI)
    assert "accesso in scrittura al sito" in client.get(f"{URL}{c.pk}/").content.decode()
    aiuto = CollegamentoForm().fields["nuovo_segreto"].help_text
    assert "per «Da SharePoint ad adabox» basta leggere" in aiuto and "Sites.ReadWrite.All)" in aiuto


def test_bottoni_in_prova(client, azienda, cartella):
    c = _collegamento(cartella)
    client.force_login(_utente(azienda, "view_collegamentosharepoint", "change_collegamentosharepoint"))
    pagina = client.get(f"{URL}{c.pk}/").content.decode()
    assert "Simula un file nuovo" in pagina and "Sulla SharePoint finta" in pagina
    base = f"{URL}{c.pk}/bottone/"
    assert "funziona" in client.post(base + "verifica/", follow=True).content.decode()
    assert client.post(base + "simula_nuovo/").status_code == 302
    assert client.post(base + "sincronizza/").status_code == 302    # LAVORI_SINCRONI: il giro gira subito
    assert Lavoro.objects.filter(funzione="sharepoint.sincronia.giro").exists()
    assert Documento.objects.filter(cartella=cartella).count() == 2  # il benvenuto e il file simulato
    assert "modificato" in client.post(base + "simula_modifica/", follow=True).content.decode()
    c.modalita = CollegamentoSharePoint.VERA
    c.save()
    assert "Simula" not in client.get(f"{URL}{c.pk}/").content.decode()


def test_un_altra_azienda_non_vede_i_dati(client, azienda, cartella):
    altra = Azienda.objects.create(nome="Altra azienda")
    _collegamento(cartella)
    estraneo = _collegamento(Cartella.objects.create(azienda=altra, nome="Estranea"))
    estraneo.nome = "ESTRANEO"
    estraneo.save()
    client.force_login(_utente(azienda, "view_collegamentosharepoint"))
    pagina = client.get(URL).content.decode()
    assert "Contratti" in pagina and "ESTRANEO" not in pagina
    assert client.get(f"{URL}{estraneo.pk}/").status_code == 404


def test_senza_permesso_non_si_entra(client, azienda):
    client.force_login(_utente(azienda))
    assert client.get(URL).status_code == 403


def test_nomi_con_cancelletto_non_rimbalzano(cartella):
    c = _collegamento(cartella, verso=ENTRAMBI)
    prova.prepara(c)
    prova.scrivi(c, "Adabox/Offerta #1 al 50%.txt", b"x")
    _giro(c)
    assert "0 file copiati da SharePoint, 0 file copiati su SharePoint" in _giro(c)
    assert FileProva.objects.filter(percorso="Adabox/Offerta #1 al 50%.txt").exists()
