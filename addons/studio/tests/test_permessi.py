"""Livelli di Studio: «Lavoro» (e «Sola lettura») vede le viste adattate e i campi personalizzati, solo il
«Responsabile» li cambia, li ripristina e importa le personalizzazioni."""
import io
import json

import pytest
from django.contrib.auth.models import Group, Permission, User
from django.contrib.contenttypes.models import ContentType

from core import ruoli
from core.models import Azienda, CampoPersonalizzato, Ruolo
from core.registry import modules
from core.registry.groups import crea_gruppi
from studio import campi, servizi
from studio.models import Personalizzazione

URL = "/studio/core/aziende/"


@pytest.fixture
def azienda(db):
    return Azienda.objects.get(pk=1)


def _manifest():
    return modules.manifests_attivi()["studio"]


def _persona(username, azienda, *gruppi, ruolo=None):
    crea_gruppi(_manifest())
    u = User.objects.create_user(username, f"{username}@x.it", "x")
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.ruolo = ruolo
    u.profilo.save()
    u.groups.add(*Group.objects.filter(name__in=gruppi))
    return User.objects.get(pk=u.pk)                        # senza la cache dei permessi


def test_il_livello_lavoro_riceve_il_gruppo_di_sola_lettura(db):
    m = _manifest()
    crea_gruppi(m)
    assert ruoli.gruppi_per_livello(m, ruoli.LAVORO) == {"Studio / Utente"}
    assert ruoli.gruppi_per_livello(m, ruoli.RESPONSABILE) == {"Studio / Utente", "Studio / Amministratore"}
    assert ruoli.livello_dai_gruppi({"Studio / Amministratore"}, m) == ruoli.RESPONSABILE
    assert ruoli.livello_dai_gruppi({"Studio / Utente"}, m) == ruoli.LAVORO
    codici = {p.codename for p in Permission.objects.filter(group__name="Studio / Utente")}
    assert codici == {"view_personalizzazione", "view_campopersonalizzato"}
    assert ruoli.viste_di_lettura(m) == {"studio.view_personalizzazione", "core.view_campopersonalizzato"}


def test_dopo_l_aggiornamento_chi_ha_lavoro_vede_e_non_cambia(client, azienda):
    """Prima il livello «Lavoro» riceveva «Studio / Amministratore», l'unico gruppo del modulo: l'aggiornamento
    (crea_gruppi, gruppi_del_kernel e applica_a_tutti, come `modulo aggiorna`) lo porta al gruppo di sola lettura."""
    m = _manifest()
    lavoro = Ruolo.objects.create(nome="Impiegato", livello_base="lavoro")
    capo = Ruolo.objects.create(nome="Capo", livello_base="responsabile")
    sara = _persona("sara", azienda, "Studio / Amministratore", ruolo=lavoro)          # com'era prima
    bruno = _persona("bruno", azienda, ruolo=capo)
    crea_gruppi(m)
    ruoli.gruppi_del_kernel(m)
    ruoli.applica_a_tutti()
    assert set(sara.groups.values_list("name", flat=True)) >= {"Studio / Utente"}
    assert not sara.groups.filter(name="Studio / Amministratore").exists()
    assert bruno.groups.filter(name="Studio / Amministratore").exists()
    sara = User.objects.get(pk=sara.pk)
    assert sara.has_perm("studio.view_personalizzazione") and sara.has_perm("core.view_campopersonalizzato")
    assert not any(sara.has_perm(f"studio.{p}_personalizzazione") for p in ("add", "change", "delete"))
    assert not any(sara.has_perm(f"core.{p}_campopersonalizzato") for p in ("add", "change", "delete"))

    vista = servizi.trova("core", "aziende")
    servizi.salva(vista, {**campi.valori_originali(vista), "list_display": ["nome", "citta"]}, bruno)
    campo = CampoPersonalizzato.objects.create(modello=ContentType.objects.get_for_model(Azienda), nome="settore",
                                               label="Settore")
    client.force_login(sara)
    indice = client.get("/studio/")
    assert indice.status_code == 200 and URL in indice.content.decode()
    assert "studio/importa/" not in indice.content.decode()
    editor = client.get(URL)
    html = editor.content.decode()
    assert editor.status_code == 200 and editor.context["stato"]["sola_lettura"] is True
    assert 'form="studio-form"' not in html and "/ripristina/" not in html
    assert client.post(URL, {"dati": json.dumps({"list_display": ["nome"]})}).status_code == 403
    assert client.post(f"{URL}ripristina/").status_code == 403
    file = io.BytesIO(json.dumps({"formato": "adabox-studio", "personalizzazioni": [], "campi": []}).encode())
    file.name = "studio.json"
    assert client.post("/studio/importa/", {"file": file}).status_code == 403
    assert client.get("/studio/esporta/").status_code == 200                        # l'esportazione legge soltanto
    assert Personalizzazione.objects.get().dati == {"list_display": ["nome", "citta"]}
    assert client.get("/core/campi/").status_code == 200
    assert client.get(f"/core/campi/{campo.pk}/").status_code == 200
    assert client.get("/core/campi/nuovo/").status_code == 403
    assert client.post(f"/core/campi/{campo.pk}/modifica/", {"label": "Altro"}).status_code == 403
    assert client.post(f"/core/campi/{campo.pk}/elimina/").status_code == 403
    assert CampoPersonalizzato.objects.get().label == "Settore"

    client.force_login(bruno)
    editor = client.get(URL)
    assert editor.context["stato"]["sola_lettura"] is False and 'form="studio-form"' in editor.content.decode()
    assert "studio/importa/" in client.get("/studio/").content.decode()
    r = client.post(URL, {"dati": json.dumps({**campi.valori_originali(vista), "list_display": ["nome"]})})
    assert r.status_code == 302 and Personalizzazione.objects.get().dati == {"list_display": ["nome"]}


def test_la_dashboard_mostra_i_numeri_a_chi_legge(rf, azienda):
    from studio.dashboard import kpi
    richiesta = rf.get("/")
    richiesta.user = _persona("sara", azienda, "Studio / Utente")
    assert [k["etichetta"] for k in kpi(richiesta)["kpi"]] == ["viste personalizzate", "campi personalizzati"]
    richiesta.user = _persona("ugo", azienda)
    assert kpi(richiesta)["kpi"] == []


def test_editor_e_dashboard_con_i_campi_personalizzati_delle_proprie_aziende(client, rf, azienda):
    """Come «Campi personalizzati»: chi non è Global Admin trova tra i campi da collocare e conta nella Dashboard solo i
    campi per tutte le aziende e quelli delle aziende in cui lavora. Un campo di un'altra azienda già messo nella vista
    (da un Global Admin) resta quando salva: le viste adattate valgono per tutte le aziende."""
    altra = Azienda.objects.create(nome="Estranea Spa")
    tipo = ContentType.objects.get_for_model(Azienda)
    CampoPersonalizzato.objects.create(modello=tipo, nome="settore", label="Settore di tutti")
    CampoPersonalizzato.objects.create(modello=tipo, nome="zona", label="Zona della mia", azienda=azienda)
    CampoPersonalizzato.objects.create(modello=tipo, nome="riservato", label="Campo riservato altrui", azienda=altra)
    vista = servizi.trova("core", "aziende")
    root = User.objects.create_superuser("root", "root@x.it", "x")
    servizi.salva(vista, {**campi.valori_originali(vista), "list_display": ["nome", "prop_riservato"]}, root)
    bruno = _persona("bruno", azienda, "Studio / Utente", "Studio / Amministratore")

    client.force_login(bruno)
    editor = client.get(URL)
    disponibili = editor.context["stato"]["disponibili"]
    for attributo in ("list_display", "form"):
        prop = {n: e for n, e in disponibili[attributo] if n.startswith("prop_")}
        assert prop == {"prop_settore": "Settore di tutti", "prop_zona": "Zona della mia"}
    assert "Campo riservato altrui" not in editor.content.decode()
    r = client.post(URL, {"dati": json.dumps(editor.context["stato"]["attuali"])})
    assert r.status_code == 302 and Personalizzazione.objects.get().dati == {"list_display": ["nome", "prop_riservato"]}

    from studio.dashboard import kpi
    richiesta = rf.get("/")
    richiesta.user = bruno
    assert kpi(richiesta)["kpi"][1] == {"valore": 2, "etichetta": "campi personalizzati"}
    richiesta.user = root
    assert kpi(richiesta)["kpi"][1]["valore"] == 3
    client.force_login(root)
    prop = {n for n, _ in client.get(URL).context["stato"]["disponibili"]["list_display"] if n.startswith("prop_")}
    assert prop == {"prop_settore", "prop_zona", "prop_riservato"}
    CampoPersonalizzato.objects.exclude(nome="riservato").delete()       # restano solo campi di un'altra azienda
    client.force_login(bruno)
    form = dict(client.get(URL).context["stato"]["disponibili"]["form"])
    assert form["@proprieta"] == "Tutti i campi personalizzati" and not any(n.startswith("prop_") for n in form)
