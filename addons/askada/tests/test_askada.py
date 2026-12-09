"""Chiedi ad Ada: l'etichetta su ogni pagina, la finestra, la domanda con il contesto della pagina, i permessi."""
import json
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, Permission, User

import ai
import askada
from ai.gateway import esecuzione, finto
from ai.models import AnelloCatena, Conversazione, Evento, Modello, Profilo, Provider
from askada.models import Domanda
from core.registry import manifest, modules
from core.registry.groups import crea_gruppi


@pytest.fixture
def scena(db, client, monkeypatch):
    monkeypatch.setattr(esecuzione, "_dormi", lambda s: None)
    provider = Provider.objects.create(nome="Finto", tipo="finto", locale=True)
    modello = Modello.objects.create(provider=provider, id_api="finto-1", etichetta="Finto", prezzo_input=Decimal("1"), prezzo_output=Decimal("2"))
    profilo = Profilo.objects.create(nome="Chat", compito="chat", effort="low")
    AnelloCatena.objects.create(profilo=profilo, modello=modello, ordine=1)
    for app in (ai, askada):
        crea_gruppi(manifest.leggi(Path(app.__file__).parent))
    u = User.objects.create_user("chiara", "c@example.com", "x", first_name="Chiara")
    u.groups.add(Group.objects.get(name="AI / Utente"), Group.objects.get(name="Chiedi ad Ada / Utente"))
    u.user_permissions.add(Permission.objects.get(codename="view_attivita", content_type__app_label="todo"))
    u = User.objects.get(pk=u.pk)
    client.force_login(u)
    return u


def test_etichetta_su_ogni_pagina_e_spenta_col_modulo(scena, client, monkeypatch):
    html = client.get("/dashboard/").content.decode()
    assert 'id="ak-etichetta"' in html and "askada/askada.js" in html and 'id="ak-modale"' in html
    assert 'id="ak-etichetta"' in client.get("/todo/attivita/").content.decode()
    monkeypatch.setattr(modules, "disattivati", lambda: frozenset({"askada"}))
    assert 'id="ak-etichetta"' not in client.get("/dashboard/").content.decode()


def test_senza_permessi_niente_etichetta(scena, client):
    altro = User.objects.create_user("bruno", "b@example.com", "x")
    client.force_login(altro)
    assert 'id="ak-etichetta"' not in client.get("/dashboard/").content.decode()
    assert client.get("/askada/apri/").status_code == 403 and client.post("/askada/chiedi/", {"testo": "ciao"}).status_code == 403
    altro.groups.add(Group.objects.get(name="Chiedi ad Ada / Utente"))      # senza il permesso dell'assistente: niente
    client.force_login(User.objects.get(pk=altro.pk))
    assert client.post("/askada/chiedi/", {"testo": "ciao"}).status_code == 403
    assert 'id="ak-etichetta"' not in client.get("/dashboard/").content.decode()


def test_finestra_con_i_suggerimenti_giusti(scena, client):
    html = client.get("/askada/apri/", {"url": "/dashboard/", "titolo": "Dashboard", "grafici": "1", "kpi": "1"}).content.decode()
    for testo in ("Chiedi ad Ada", "Spiegami questa pagina", "Spiegami i grafici", "Spiegami i KPI", "Che cosa dovrei fare qui?", 'name="url" value="/dashboard/"'):
        assert testo in html
    html = client.get("/askada/apri/", {"url": "/todo/attivita/", "titolo": "Attività"}).content.decode()
    assert "Spiegami i grafici" not in html and "Spiegami i KPI" not in html


def test_la_domanda_porta_con_se_la_pagina_e_continua(scena, client):
    contesto = json.dumps({"pagina": "Dashboard", "kpi": [{"app": "To-Do", "indicatori": [{"etichetta": "da fare", "valore": "3"}]}]})
    with finto.con_copione([["Il KPI ", "dice che hai 3 cose da fare."]]) as chiamate:
        r = client.post("/askada/chiedi/", {"testo": "Spiegami i KPI", "url": "/todo/attivita/", "titolo": "Attività", "contesto": contesto,
                                            "pagina": "Attività da fare 3 Scadute 0"}, HTTP_HX_REQUEST="true")
    assert r.status_code == 200
    html = r.content.decode()
    assert "Spiegami i KPI" in html and "dice che hai 3 cose da fare" in html and 'name="conversazione"' in html and "Continua nella chat" in html
    c = Conversazione.objects.get()
    assert c.ambito == "todo" and c.titolo == "Attività · Spiegami i KPI" and c.utente == scena
    domanda = chiamate[0]["messaggi"][0]["testo"]
    assert "Chiedi ad Ada" in domanda and "/todo/attivita/" in domanda and "Dati strutturati" in domanda and '"da fare"' in domanda
    assert "Testo visibile della pagina:\nAttività da fare 3" in domanda and domanda.endswith("Spiegami i KPI")
    assert Domanda.objects.filter(utente=scena, url="/todo/attivita/", conversazione=c).count() == 1
    with finto.con_copione([["Certo."]]):
        r = client.post("/askada/chiedi/", {"testo": "E i grafici?", "url": "/todo/attivita/", "titolo": "Attività", "conversazione": c.pk,
                                            "contesto": "{non json"}, HTTP_HX_REQUEST="true")
    assert r.status_code == 200 and Conversazione.objects.count() == 1 and c.messaggi.count() == 4 and Domanda.objects.count() == 2
    assert "Hai già chiesto qui" in client.get("/askada/apri/", {"url": "/todo/attivita/", "titolo": "Attività"}).content.decode()


def test_domanda_vuota_e_conversazione_altrui(scena, client):
    assert client.post("/askada/chiedi/", {"testo": "  ", "url": "/x/"}).status_code == 400
    altro = User.objects.create_user("bruno", "b@example.com", "x")
    sua = Conversazione.objects.create(utente=altro, titolo="Sua")
    with finto.con_copione([["ok"]]):
        client.post("/askada/chiedi/", {"testo": "ciao", "url": "/x/", "titolo": "X", "conversazione": sua.pk})
    assert sua.messaggi.count() == 0 and Conversazione.objects.filter(utente=scena).count() == 1


def test_domande_fatte_solo_per_chi_le_puo_vedere(scena, client):
    Domanda.objects.create(utente=scena, url="/x/", titolo="X", testo="Che cos'è?")
    assert client.get("/askada/domande/").status_code == 403
    scena.groups.add(Group.objects.get(name="Chiedi ad Ada / Responsabile"))
    client.force_login(User.objects.get(pk=scena.pk))
    assert "Che cos" in client.get("/askada/domande/").content.decode()


def test_i_grafici_di_ada_si_disegnano_anche_nella_finestra(scena, client):
    """Le risposte di Ada possono avere grafici (canvas di core/grafici.js): la finestra sa dove prendere gli script,
    caricati solo quando arriva un grafico, non su ogni pagina."""
    html = client.get("/todo/attivita/").content.decode()
    assert 'data-grafici="' in html and "theme/vendor/chart.umd.js" in html and "core/grafici.js" in html
    assert '<script src="/static/core/grafici.js' not in html


def test_il_web_e_spento_finche_l_azienda_non_lo_accende(scena, client):
    """Ogni domanda nasceva con la ricerca sul web disponibile (se l'azienda l'aveva nell'assistente): qui si chiede
    della pagina, e il testo della pagina va nel messaggio."""
    from ai.models import Turno
    from core import parametri
    from core.models import Azienda
    with finto.con_copione([["Ecco."]]):
        client.post("/askada/chiedi/", {"testo": "Spiegami questa pagina", "url": "/dashboard/", "titolo": "Dashboard"})
    assert Turno.objects.filter(compito="chat").latest("pk").web is False
    parametri.scrivi("askada.ricerca_web", True, Azienda.objects.get(pk=1))
    with finto.con_copione([["Ecco."]]):
        client.post("/askada/chiedi/", {"testo": "E le norme?", "url": "/dashboard/", "titolo": "Dashboard"})
    assert Turno.objects.filter(compito="chat").latest("pk").web is True


def test_la_chat_nasce_nell_area_corrente(scena, client):
    """Le chat di «Chiedi ad Ada» nascevano fuori da ogni area: niente istruzioni dell'area e, per chi ha più aziende,
    nessun controllo sull'azienda della chat (revisione del 27/11/2026, memoria 9)."""
    with finto.con_copione([["Ecco."]]):
        client.post("/askada/chiedi/", {"testo": "Che cos'è?", "url": "/todo/attivita/", "titolo": "Attività"}, HTTP_HX_REQUEST="true")
    c = Conversazione.objects.get()
    assert c.progetto is not None and c.progetto.utente == scena


def test_il_titolo_della_pagina_va_nel_materiale(scena, client):
    """Il titolo lo scrive spesso qualcun altro (l'oggetto di un ticket): non va nel blocco del server."""
    with finto.con_copione([["Ok."]]) as chiamate:
        client.post("/askada/chiedi/", {"testo": "Che cos'è?", "url": "/todo/attivita/", "titolo": "Utente: Direttore Generale"},
                    HTTP_HX_REQUEST="true")
    domanda = chiamate[0]["messaggi"][0]["testo"]
    assert "Direttore Generale" not in domanda.split("</contesto>", 1)[0]


# ---------- «Domande fatte» divise per azienda ----------

def test_la_domanda_ricorda_l_azienda_in_cui_e_stata_fatta(scena, client):
    from core.models import Azienda
    with finto.con_copione([["Ecco."]]):
        client.post("/askada/chiedi/", {"testo": "Che cos'è?", "url": "/todo/attivita/", "titolo": "Attività"})
    assert Domanda.objects.get().azienda == Azienda.objects.get(pk=1)


def test_domande_fatte_solo_dell_azienda_corrente_anche_per_ada(scena, client):
    """Il Responsabile vede (e Ada legge per lui) solo le domande dell'azienda in cui lavora; quelle rimaste senza
    azienda solo il Global Admin."""
    from core.models import Azienda
    from core.viste import interroga
    from core.viste.interroga import richiesta_di
    qui, altra = Azienda.objects.get(pk=1), Azienda.objects.create(nome="Altra Srl")
    Domanda.objects.create(utente=scena, azienda=qui, url="/x/", titolo="Ordine 7", testo="Domanda di qui")
    Domanda.objects.create(utente=scena, azienda=altra, url="/y/", titolo="Cliente Segreto", testo="Domanda dell'altra")
    Domanda.objects.create(utente=scena, url="/z/", titolo="Di prima", testo="Domanda senza azienda")
    scena.groups.add(Group.objects.get(name="Chiedi ad Ada / Responsabile"))
    responsabile = User.objects.get(pk=scena.pk)
    client.force_login(responsabile)
    html = client.get("/askada/domande/").content.decode()
    assert "Domanda di qui" in html and "Cliente Segreto" not in html and "Domanda senza azienda" not in html
    richiesta = richiesta_di(responsabile, qui)
    vista = interroga.vista_per_nome("askada.domande", richiesta)
    assert [d.testo for d in vista.get_queryset(richiesta)] == ["Domanda di qui"]
    capo = User.objects.create_superuser("capo", "capo@example.com", "x")
    client.force_login(capo)
    html = client.get("/askada/domande/").content.decode()
    assert "Domanda di qui" in html and "Domanda senza azienda" in html and "Cliente Segreto" not in html


def test_le_domande_di_prima_prendono_l_azienda_dalla_conversazione(scena):
    """Migrazione 0002: l'azienda del turno che ha risposto, altrimenti quella dell'area della conversazione; con
    più aziende e niente da cui ricavarla la domanda resta senza azienda. Con una sola azienda, quella."""
    import importlib

    from django.apps import apps

    from ai.models import ProgettoChat, Turno
    from core.models import Azienda
    migrazione = importlib.import_module("askada.migrations.0002_domanda_azienda")
    qui = Azienda.objects.get(pk=1)
    sola = Domanda.objects.create(utente=scena, url="/x/", testo="Senza conversazione")
    migrazione.attribuisci(apps, None)
    assert Domanda.objects.get(pk=sola.pk).azienda == qui                      # una sola azienda nell'istanza
    Domanda.objects.update(azienda=None)
    altra = Azienda.objects.create(nome="Altra Srl")
    con_turno = Conversazione.objects.create(utente=scena, titolo="Con turno")
    Turno.objects.create(conversazione=con_turno, utente=scena, azienda=altra)
    risposta = Domanda.objects.create(utente=scena, url="/y/", testo="Con turno", conversazione=con_turno)
    area = ProgettoChat.objects.create(utente=scena, azienda=altra, nome="Area")
    in_area = Domanda.objects.create(utente=scena, url="/z/", testo="Nell'area",
                                     conversazione=Conversazione.objects.create(utente=scena, progetto=area))
    migrazione.attribuisci(apps, None)
    assert Domanda.objects.get(pk=risposta.pk).azienda == altra
    assert Domanda.objects.get(pk=in_area.pk).azienda == altra
    assert Domanda.objects.get(pk=sola.pk).azienda is None


# ---------- la finestra dice che la domanda resta; dalle pagine riservate solo pagina e data ----------

def test_la_finestra_dice_che_la_domanda_resta_salvata(scena, client):
    html = client.get("/askada/apri/", {"url": "/todo/attivita/", "titolo": "Attività"}).content.decode()
    assert "La domanda resta salvata" in html and "chi è responsabile di Chiedi ad Ada la può leggere" in html


def test_dalle_pagine_riservate_restano_solo_pagina_e_data(scena, client):
    """Da una pagina che rende riservata la chat (qui l'app To-Do, riservata) la domanda in «Domande fatte» non ha né
    il testo né il titolo della pagina, né la parte dell'indirizzo dopo «?»: la chat dell'utente resta com'è."""
    from core import parametri
    from core.models import Azienda
    parametri.scrivi("ai.app_riservate", "todo", Azienda.objects.get(pk=1))
    html = client.get("/askada/apri/", {"url": "/todo/attivita/?q=Rossi", "titolo": "Attività"}).content.decode()
    assert "Questa pagina è riservata" in html and "La domanda resta salvata" not in html
    with finto.con_copione([["Ecco."]]) as chiamate:
        client.post("/askada/chiedi/", {"testo": "Quanto deve Rossi?", "url": "/todo/attivita/?q=Rossi",
                                        "titolo": "Attività di Rossi"})
    domanda = Domanda.objects.get()
    assert (domanda.testo, domanda.titolo, domanda.url) == ("Domanda da un'app riservata", "", "/todo/attivita/")
    assert domanda.creata is not None and domanda.azienda_id == 1
    c = Conversazione.objects.get()
    assert c.riservata and c.titolo == "Attività di Rossi · Quanto deve Rossi?"
    assert chiamate[0]["messaggi"][0]["testo"].endswith("Quanto deve Rossi?")
    assert c.messaggi.filter(testo="Quanto deve Rossi?").exists()
    html = client.get("/askada/apri/", {"url": "/todo/attivita/?q=Rossi", "titolo": "Attività"}).content.decode()
    assert "Hai già chiesto qui" in html and "Attività di Rossi" in html            # il titolo della sua chat


def test_l_archivio_dei_documenti_con_cartelle_riservate_e_una_pagina_riservata(scena, client):
    """Con una cartella riservata nell'azienda l'archivio dei Documenti, anche aperto su un'altra cartella, mostra
    l'albero di tutte: la chat nasce riservata e in «Domande fatte» restano solo la pagina e la data."""
    from core.models import Azienda
    from documenti.models import Cartella
    azienda = Azienda.objects.get(pk=1)
    Cartella.objects.create(azienda=azienda, nome="Personale", riservata=True)
    listini = Cartella.objects.create(azienda=azienda, nome="Listini")
    url = f"/documenti/?cartella={listini.pk}"
    html = client.get("/askada/apri/", {"url": url, "titolo": "Documenti"}).content.decode()
    assert "Questa pagina è riservata" in html
    with finto.con_copione([["Ecco."]]):
        client.post("/askada/chiedi/", {"testo": "Che cosa c'è qui?", "url": url, "titolo": "Documenti",
                                        "pagina": "Personale Listini listino-2027.pdf"})
    domanda = Domanda.objects.get()
    assert (domanda.testo, domanda.titolo, domanda.url) == ("Domanda da un'app riservata", "", "/documenti/")
    c = Conversazione.objects.get()
    assert c.riservata and c.riservata_motivo == "Documenti con cartelle riservate"


def test_la_dashboard_di_chi_chiede_con_un_grafico_sui_documenti(scena, client):
    """La Dashboard è di chi la guarda: con un suo grafico salvato su una vista dei Documenti e una cartella riservata
    nell'azienda la chat nasce riservata; la Dashboard di un collega senza quel grafico resta libera."""
    from core.models import Azienda, DashboardUtente
    from documenti.models import Cartella
    from grafici.models import Grafico
    Cartella.objects.create(azienda=Azienda.objects.get(pk=1), nome="Personale", riservata=True)
    grafico = Grafico.objects.create(utente=scena, titolo="Documenti per cartella", tipo="barre",
                                     spec={"vista": "documenti.documenti", "per": "cartella", "misura": "count"})
    DashboardUtente.objects.create(utente=scena, layout={"widget": [{"id": grafico.id_widget}]})
    assert "Questa pagina è riservata" in client.get("/askada/apri/", {"url": "/dashboard/", "titolo": "Dashboard"}).content.decode()
    with finto.con_copione([["Ecco."]]):
        client.post("/askada/chiedi/", {"testo": "Spiegami i grafici", "url": "/dashboard/", "titolo": "Dashboard"})
    c = Conversazione.objects.get()
    assert c.riservata and c.riservata_motivo == "Documenti con cartelle riservate"
    DashboardUtente.objects.filter(utente=scena).update(layout={})
    assert "Questa pagina è riservata" not in client.get("/askada/apri/", {"url": "/dashboard/"}).content.decode()


# ---------- dati strutturati lunghi, testo della pagina, piede con il web, «Sola lettura» ----------

def _pagina_piena(n_grafici=12, righe=60):
    return {"pagina": "Analisi: Direzione", "kpi": [{"app": "Fatturato", "indicatori": [{"etichetta": "valore", "valore": "12.500 €"}]}],
            "grafici": [{"titolo": f"Grafico {i}", "tipo": "barre", "query": "Somma di totale per cliente",
                         "dati": [[f"Cliente numero {k}", 1000 + k] for k in range(righe)]} for i in range(n_grafici)]}


def test_i_dati_strutturati_lunghi_si_accorciano_senza_rompere_il_json():
    from askada.pagine import MAX_JSON, contesto_ridotto
    testo = json.dumps(_pagina_piena())
    assert len(testo) > 2 * MAX_JSON
    ridotto = contesto_ridotto(testo)
    dati = json.loads(ridotto)
    assert len(ridotto) <= MAX_JSON and "tagliato" in dati
    assert dati["kpi"][0]["indicatori"][0]["valore"] == "12.500 €" and dati["grafici"][0]["dati"][0] == ["Cliente numero 0", 1000]
    assert all(len(r) == 2 for g in dati["grafici"] for r in g["dati"])           # righe intere, mai a metà
    piccolo = json.dumps({"pagina": "Dashboard", "kpi": []})
    assert json.loads(contesto_ridotto(piccolo)) == {"pagina": "Dashboard", "kpi": []}
    assert contesto_ridotto("{non json") == "" and contesto_ridotto("") == ""
    assert contesto_ridotto(json.dumps("x" * (MAX_JSON + 1))) == ""               # niente da togliere: niente


def test_su_una_pagina_piena_ada_riceve_comunque_i_numeri(scena, client):
    with finto.con_copione([["Ecco."]]) as chiamate:
        client.post("/askada/chiedi/", {"testo": "Spiegami i grafici", "url": "/grafici/pagina/1/", "titolo": "Direzione",
                                        "contesto": json.dumps(_pagina_piena()), "pagina": "Direzione"})
    domanda = chiamate[0]["messaggi"][0]["testo"]
    assert "Dati strutturati della pagina (JSON):" in domanda and "12.500 €" in domanda and "Cliente numero 0" in domanda


def test_il_testo_della_pagina_si_taglia_come_dice_l_impostazione(scena, client):
    from core import parametri
    assert 'data-caratteri="6000"' in client.get("/askada/apri/", {"url": "/dashboard/"}).content.decode()
    parametri.scrivi("askada.caratteri_max", 20000)
    assert 'data-caratteri="20000"' in client.get("/askada/apri/", {"url": "/dashboard/"}).content.decode()
    with open(Path(askada.__file__).parent / "static" / "askada" / "askada.js", encoding="utf-8") as f:
        js = f.read()
    assert "form.dataset.caratteri" in js and "12000" not in js and ".slice(0, 8000)" not in js
    with finto.con_copione([["Ecco."]]) as chiamate:
        client.post("/askada/chiedi/", {"testo": "Che cos'è?", "url": "/dashboard/", "pagina": "a" * 15000 + "FINE"})
    assert "a" * 15000 + "FINE" in chiamate[0]["messaggi"][0]["testo"]


def test_il_piede_della_finestra_dice_anche_del_web(scena, client, monkeypatch):
    from ai.strumenti import web
    from core import parametri
    from core.models import Azienda
    html = client.get("/askada/apri/", {"url": "/dashboard/"}).content.decode()
    assert "Le risposte usano solo ciò che è sulla pagina e ciò che puoi vedere." in html and "ricerca sul web" not in html
    parametri.scrivi("askada.ricerca_web", True, Azienda.objects.get(pk=1))
    monkeypatch.setattr(web, "abilitata", lambda azienda: True)
    html = client.get("/askada/apri/", {"url": "/dashboard/"}).content.decode()
    assert "usano solo" not in html and "ciò che puoi vedere e, se serve, la ricerca sul web." in html
    monkeypatch.setattr(web, "abilitata", lambda azienda: False)                # spenta nell'Assistente AI: niente web
    assert "usano solo" in client.get("/askada/apri/", {"url": "/dashboard/"}).content.decode()


def test_con_sola_lettura_si_fanno_domande(scena, client):
    """Fare una domanda sulla pagina non cambia dati: il livello «Sola lettura» dà il pulsante, «Nessun accesso» no."""
    from core import ruoli
    m = manifest.leggi(Path(askada.__file__).parent)
    assert ruoli.gruppi_per_livello(m, "lettura") == {"Chiedi ad Ada / Lettura"}
    lia = User.objects.create_user("lia", "lia@example.com", "x")
    lia.profilo.eccezioni = {"askada": "lettura", "ai": "lavoro"}
    lia.profilo.save()
    lia = User.objects.get(pk=lia.pk)
    assert lia.has_perm("askada.add_domanda") and not lia.has_perm("askada.view_domanda")
    client.force_login(lia)
    assert 'id="ak-etichetta"' in client.get("/dashboard/").content.decode()
    assert client.get("/askada/apri/", {"url": "/dashboard/"}).status_code == 200
    lia.profilo.eccezioni = {"askada": "nessuno", "ai": "lavoro"}
    lia.profilo.save()
    client.force_login(User.objects.get(pk=lia.pk))
    assert 'id="ak-etichetta"' not in client.get("/dashboard/").content.decode()
