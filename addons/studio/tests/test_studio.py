import io
import json

import pytest
from django.contrib.contenttypes.models import ContentType

from core.models import Azienda, CampoPersonalizzato
from studio import campi, servizi
from studio.models import Personalizzazione

URL = "/studio/core/aziende/"


@pytest.fixture
def vista(db):
    return servizi.trova("core", "aziende")


def _salva(client, **dati):
    return client.post(URL, {"dati": json.dumps(dati)})


def test_indice_ed_editor(client, superuser, vista):
    html = client.get("/studio/").content.decode()
    assert URL in html
    html = client.get(URL).content.decode()
    assert 'id="studio-stato"' in html and "studio.js" in html


def test_permessi(client, utente, vista):
    client.force_login(utente)
    assert client.get("/studio/").status_code == 403 and client.get(URL).status_code == 403


def test_disponibili_e_obbligatori(vista):
    disp = campi.disponibili(vista)
    colonne = dict(disp["list_display"])
    assert colonne["nome"] == "Nome" and "citta" in colonne and "__str__" in colonne
    assert "attiva" in dict(disp["list_filter"]) and "nome" in dict(disp["search_fields"])
    assert "logo" in dict(disp["form"]) and campi.obbligatori(vista) == ["nome"]


def test_salva_applica_e_tiene_solo_le_differenze(client, superuser, vista):
    originali = campi.valori_originali(vista)
    r = _salva(client, **{**originali, "list_display": ["nome", "email"], "etichette": {"email": "Posta"},
                          "per_page": 20})
    assert r.status_code == 302
    p = Personalizzazione.objects.get()
    assert p.dati == {"list_display": ["nome", "email"], "etichette": {"email": "Posta"}, "per_page": 20}
    assert p.modificato_da.is_superuser
    lista = client.get("/core/aziende/").content.decode()
    assert "Posta" in lista and "Partita IVA" not in lista
    assert "personalizzata" in client.get("/studio/").content.decode()


def test_errori_non_salvano(client, superuser, vista):
    originali = campi.valori_originali(vista)
    r = _salva(client, list_display=[], form_layout=[["X", [["email"]]]], list_filter=["inesistente"])
    html = r.content.decode()
    assert r.status_code == 200 and not Personalizzazione.objects.exists()
    assert "almeno una colonna" in html and "obbligatori: Nome." in html and "«Filtri»" in html and "inesistente" in html
    r = client.post(URL, {"dati": "non json"})
    assert "non validi" in r.content.decode()
    assert originali == campi.valori_originali(vista)


def test_campi_spariti_scartati_a_runtime(vista):
    Personalizzazione.objects.create(modulo="core", vista="aziende",
                                     dati={"list_display": ["nome", "vecchio_campo"], "per_page": 3,
                                           "form_layout": [["A", [["nome", "sparito"]]]], "etichette": {"x": "y"}})
    applicati = servizi.per_vista(vista, None)
    assert applicati == {"list_display": ["nome"], "form_layout": [["A", [["nome"]]]], "etichette": {}}


def test_storico_e_ripristino(client, superuser, vista):
    originali = campi.valori_originali(vista)
    _salva(client, **{**originali, "list_display": ["nome"]})
    _salva(client, **{**originali, "list_display": ["nome", "citta"]})
    p = Personalizzazione.objects.get()
    assert p.dati["list_display"] == ["nome", "citta"] and p.storico[0]["dati"]["list_display"] == ["nome"]
    assert "Ripristina" in client.get(URL).content.decode()
    client.post(f"{URL}ripristina/", {"versione": "0"})
    p.refresh_from_db()
    assert p.dati["list_display"] == ["nome"] and len(p.storico) == 2
    client.post(f"{URL}ripristina/")
    p.refresh_from_db()
    assert p.dati == {} and servizi.per_vista(vista, None) == {}
    assert client.post(f"{URL}ripristina/", {"versione": "99"}).status_code == 404


def test_esporta_importa(client, superuser, vista):
    tipo = ContentType.objects.get_for_model(Azienda)
    CampoPersonalizzato.objects.create(modello=tipo, nome="settore", label="Settore")
    originali = campi.valori_originali(vista)
    _salva(client, **{**originali, "list_display": ["nome", "prop_settore"]})
    esportato = json.loads(client.get("/studio/esporta/").content)
    assert esportato["formato"] == "adabox-studio" and esportato["campi"][0]["nome"] == "settore"
    Personalizzazione.objects.all().delete()
    CampoPersonalizzato.objects.all().delete()
    esportato["personalizzazioni"].append({"modulo": "nessuno", "vista": "x", "dati": {}})
    file = io.BytesIO(json.dumps(esportato).encode())
    file.name = "studio.json"
    r = client.post("/studio/importa/", {"file": file}, follow=True)
    html = r.content.decode()
    assert "Importati: 2" in html and "vista nessuno:x" in html
    assert Personalizzazione.objects.get().dati == {"list_display": ["nome", "prop_settore"]}
    assert CampoPersonalizzato.objects.get().label == "Settore"
    brutto = io.BytesIO(b'{"formato": "altro"}')
    brutto.name = "x.json"
    assert "non riuscita" in client.post("/studio/importa/", {"file": brutto}, follow=True).content.decode()


def test_form_personalizzato_con_campo_singolo(client, superuser, vista):
    CampoPersonalizzato.objects.create(modello=ContentType.objects.get_for_model(Azienda), nome="settore",
                                       label="Settore")
    originali = campi.valori_originali(vista)
    r = _salva(client, **{**originali, "form_layout": [["Base", [["nome", "prop_settore"]]]]})
    assert r.status_code == 302
    form = client.get("/core/aziende/1/modifica/").content.decode()
    assert 'name="prop_settore"' in form and 'name="telefono"' not in form


def test_dashboard(rf, superuser, vista):
    from studio.dashboard import kpi
    richiesta = rf.get("/")
    richiesta.user = superuser
    assert kpi(richiesta)["kpi"][0]["valore"] == 0


def test_etichette_anche_nei_filtri_nei_raggruppamenti_e_per_ada(rf, superuser, vista):
    """Il nome dato con Studio vale anche nei filtri, in «Raggruppa per» e nella descrizione della vista per Ada."""
    from ai.strumenti.viste import descrivi
    from core.viste import filtri, gruppi
    Personalizzazione.objects.create(modulo="core", vista="aziende", dati={
        "list_group_by": ["attiva"], "etichette": {"attiva": "In uso", "provincia": "Prov."}})
    request = rf.get("/")
    request.user, request.azienda = superuser, Azienda.objects.first()
    v = vista.personalizzata(request)
    assert {s["campo"]: s["label"] for s in filtri.specifiche(v, request)} == {"attiva": "In uso", "provincia": "Prov."}
    assert gruppi.raggruppabili(v) == [("attiva", "In uso")]
    etichette = {c["nome"]: c["etichetta"] for c in descrivi(v, request)["campi"]}
    assert etichette["attiva"] == "In uso" and etichette["nome"] == "nome"


def test_messaggi_dell_editor_con_i_nomi_che_si_vedono(vista):
    """Gli errori dell'editor nominano i riquadri e i campi come li vede la persona, con le etichette date lì."""
    problemi = campi.errori(vista, {"form_layout": [["X", [["email"]]]], "list_display": ["nome", "campo_finto"],
                                    "etichette": {"nome": "Ragione sociale"}})
    assert "Il form deve contenere i campi obbligatori: Ragione sociale." in problemi
    assert "«Colonne»: questi campi qui non si possono usare: campo_finto." in problemi
    assert not any("list_display" in p for p in problemi)


def test_elenco_per_nome_dell_app_ed_etichette_senza_nome_tecnico(client, superuser, vista):
    html = client.get("/studio/").content.decode()
    assert 'ui-card-title">AdaBox<' in html and 'ui-card-title">core<' not in html
    assert 'ui-card-title">Analisi<' in html and 'ui-card-title">grafici<' not in html
    editor = client.get(URL).content.decode()
    assert "<th>Campo</th><th>Etichetta</th></tr>" in editor and "Etichetta originale" not in editor


def test_esporta_importa_collegamenti_e_campi_di_una_sola_azienda(client, superuser, vista, utente):
    tipo = ContentType.objects.get_for_model(Azienda)
    azienda = Azienda.objects.get(pk=1)
    Azienda.objects.filter(pk=1).update(partita_iva="01234567890")
    CampoPersonalizzato.objects.create(modello=tipo, nome="capogruppo", label="Capogruppo", tipo="record", collega_a=tipo)
    CampoPersonalizzato.objects.create(modello=tipo, nome="zona", label="Zona", azienda=azienda)
    esportato = json.loads(client.get("/studio/esporta/").content)
    per_nome = {c["nome"]: c for c in esportato["campi"]}
    assert per_nome["capogruppo"]["collega_a"] == "core.azienda" and per_nome["capogruppo"]["azienda"] is None
    assert per_nome["zona"]["azienda"] == {"nome": azienda.nome, "partita_iva": "01234567890"}
    utente.profilo.aziende.set([Azienda.objects.create(nome="Altra")])           # non lavora nell'azienda 1
    assert "zona" not in {c["nome"] for c in servizi.esporta(utente)["campi"]}
    CampoPersonalizzato.objects.all().delete()
    esportato["campi"] += [{"modello": "core.azienda", "nome": "x", "label": "X", "tipo": "record", "collega_a": "nessuna.cosa"},
                           {"modello": "core.azienda", "nome": "y", "label": "Y", "azienda": {"nome": "Mai vista", "partita_iva": ""}}]
    importate, saltate = servizi.importa(esportato, superuser)
    assert CampoPersonalizzato.objects.get(nome="capogruppo").collega_a == tipo
    assert CampoPersonalizzato.objects.get(nome="zona").azienda == azienda
    assert any("nessuna.cosa" in s for s in saltate) and any("«Mai vista»" in s for s in saltate)
    assert not CampoPersonalizzato.objects.filter(nome__in=["x", "y"]).exists()


def test_campo_nuovo_del_modulo_compare_in_fondo_al_form_personalizzato(client, superuser, vista):
    """Un form personalizzato salvato quando il modulo non aveva ancora «telefono» (lo dice l'elenco dei campi del
    modulo salvato insieme): «telefono» compare in fondo, in «Campi nuovi»; «città», tolta apposta, resta tolta."""
    originali = campi.valori_originali(vista)
    tutti = campi.campi_del_form(vista)
    Personalizzazione.objects.create(modulo="core", vista="aziende", dati={
        "form_layout": [["Base", [["nome", "email"]]]], campi.CAMPI_DEL_MODULO: [c for c in tutti if c != "telefono"]})
    applicati = servizi.per_vista(vista, None)
    assert applicati["form_layout"] == [["Base", [["nome", "email"]]], ["Campi nuovi", [["telefono"]]]]
    form = client.get("/core/aziende/1/modifica/").content.decode()
    assert 'name="telefono"' in form and 'name="citta"' not in form
    assert "«Campi nuovi»: Telefono." in client.get(URL).content.decode()
    assert "campi nuovi" in client.get("/studio/").content.decode()
    _salva(client, **{**originali, "form_layout": applicati["form_layout"]})       # collocato e salvato dall'editor
    p = Personalizzazione.objects.get()
    assert p.dati[campi.CAMPI_DEL_MODULO] == tutti and not campi.campi_nuovi(vista, p.dati)


def test_un_campo_obbligatorio_che_manca_si_aggiunge_sempre(vista):
    """Anche in una personalizzazione salvata prima dell'elenco dei campi del modulo: senza, il salvataggio dei record
    non riuscirebbe."""
    Personalizzazione.objects.create(modulo="core", vista="aziende", dati={"form_layout": [["Base", [["email"]]]]})
    assert servizi.per_vista(vista, None)["form_layout"] == [["Base", [["email"]]], ["Campi nuovi", [["nome"]]]]
