import datetime
from decimal import Decimal

import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse

from core import parametri
from core.models import Azienda, Parametro
from core.registry import modules
from core.registry.manifest import Manifest

SETTINGS = [
    {"chiave": "giorni", "label": "Giorni di preavviso", "tipo": "intero", "default": 2, "per_azienda": True},
    {"chiave": "soglia", "label": "Soglia", "tipo": "decimale", "default": "1.50"},
    {"chiave": "attivo", "label": "Attivo", "tipo": "booleano", "default": True},
    {"chiave": "dal", "label": "Dal", "tipo": "data"},
    {"chiave": "modo", "label": "Modo", "tipo": "scelta", "scelte": [["a", "A"], ["b", "B"]], "default": "a"},
    {"chiave": "server", "label": "Server", "tipo": "segreto", "per_azienda": True},
]


@pytest.fixture(autouse=True)
def finti(monkeypatch):
    m = Manifest(slug="alfa", percorso=None, name="Alfa", version="1.0.0", min_core="1.0", application=True,
                 menu=[{"label": "Aziende", "url_name": "core:aziende_lista"}], settings=SETTINGS)
    monkeypatch.setattr(modules, "manifests_attivi", lambda: {"alfa": m})


@pytest.fixture
def aziende(db):
    return Azienda.objects.get(pk=1), Azienda.objects.create(nome="Zeta")


def test_default_e_tipi(aziende):
    assert parametri.leggi("alfa.giorni") == 2
    assert parametri.leggi("alfa.soglia") == Decimal("1.50")
    assert parametri.leggi("alfa.attivo") is True
    assert parametri.leggi("alfa.dal") is None
    with pytest.raises(KeyError):
        parametri.leggi("alfa.inesistente")


def test_precedenza_azienda_globale_default(aziende):
    prima, zeta = aziende
    parametri.scrivi("alfa.giorni", 5)                       # globale
    parametri.scrivi("alfa.giorni", 9, azienda=zeta)
    assert parametri.leggi("alfa.giorni", zeta) == 9
    assert parametri.leggi("alfa.giorni", prima) == 5
    assert parametri.leggi("alfa.giorni") == 5


def test_non_per_azienda_scritto_globale(aziende):
    _, zeta = aziende
    parametri.scrivi("alfa.soglia", Decimal("2.25"), azienda=zeta)
    assert Parametro.objects.get(chiave="alfa.soglia").azienda is None
    parametri.scrivi("alfa.dal", datetime.date(2026, 1, 31))
    assert parametri.leggi("alfa.dal", zeta) == datetime.date(2026, 1, 31)


def _utente(client, *codenames):
    u = User.objects.create_user("imp", "imp@example.com", "pass12345!")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="core", codename__in=codenames))
    client.force_login(User.objects.get(pk=u.pk))
    return u


@pytest.mark.django_db
def test_pagina_permessi(client):
    _utente(client)
    assert client.get(reverse("core:impostazioni")).status_code == 403


@pytest.mark.django_db
def test_pagina_salva(client, aziende):
    _utente(client, "change_parametro")
    html = client.get(reverse("core:impostazioni")).content.decode()
    assert 'id="alfa"' in html and "Giorni di preavviso" in html and 'value="2"' in html
    r = client.post(reverse("core:impostazioni"), {"modulo": "alfa", "giorni": "7", "soglia": "3.10",
                                                    "attivo": "", "dal": "2026-11-01", "modo": "b"})
    assert r.status_code == 302 and r["Location"].endswith("#alfa")
    prima, zeta = aziende
    assert parametri.leggi("alfa.giorni", prima) == 7 and parametri.leggi("alfa.giorni", zeta) == 2
    assert parametri.leggi("alfa.attivo") is False and parametri.leggi("alfa.modo") == "b"


@pytest.mark.django_db
def test_pagina_errori_e_modulo_sconosciuto(client):
    _utente(client, "change_parametro")
    r = client.post(reverse("core:impostazioni"), {"modulo": "alfa", "giorni": "x", "soglia": "1", "modo": "a"})
    assert r.status_code == 200 and "ui-field-error" in r.content.decode()
    assert client.post(reverse("core:impostazioni"), {"modulo": "beta"}).status_code == 400


@pytest.mark.django_db
def test_link_impostazioni_nella_barra_dell_app(client):
    u = _utente(client, "change_parametro")
    app = modules.app_visibili(User.objects.get(pk=u.pk))[0]
    assert app["settings_url"] == "/impostazioni/#alfa"


@pytest.mark.django_db
def test_pagina_indice_per_argomento_e_in_ordine_alfabetico(client, monkeypatch):
    def man(slug, nome, categoria):
        return Manifest(slug=slug, percorso=None, name=nome, version="1.0.0", min_core="1.0", application=True,
                        category=categoria, summary=f"Sommario di {nome}", settings=[SETTINGS[1]])
    finti = {"zeta": man("zeta", "Zeta", "Vendite"), "beta": man("beta", "Beta", "Contabilità"),
             "alfa": man("alfa", "Alfa", "Vendite"), "nuova": man("nuova", "Nuova", "Categoria mai vista")}
    monkeypatch.setattr(modules, "manifests_attivi", lambda: finti)
    _utente(client, "change_parametro")
    html = client.get(reverse("core:impostazioni")).content.decode()
    inizio = html.index('id="imp-voci"')
    indice = html[inizio:html.index("</nav>", inizio)]
    posizioni = [indice.index(t) for t in ("Generali", "Vendite e clienti", 'data-sezione="alfa"', 'data-sezione="zeta"',
                                           "Amministrazione", 'data-sezione="beta"', "Altre app", 'data-sezione="nuova"')]
    assert posizioni == sorted(posizioni)
    assert 'id="imp-cerca"' in html and "core/impostazioni.js" in html and "Sommario di Beta" in html
    # le sezioni seguono lo stesso ordine dell'indice
    assert html.index('id="alfa"') < html.index('id="zeta"') < html.index('id="beta"') < html.index('id="nuova"')


@pytest.mark.django_db
def test_dopo_un_errore_si_riapre_la_sezione_inviata(client):
    _utente(client, "change_parametro")
    r = client.post(reverse("core:impostazioni"), {"modulo": "alfa", "giorni": "x", "soglia": "1", "modo": "a"})
    assert 'data-aperta="alfa"' in r.content.decode()
    assert "data-aperta" not in client.get(reverse("core:impostazioni")).content.decode()


def test_segreto_cifrato_nel_database(aziende):
    prima, _ = aziende
    parametri.scrivi("alfa.server", "smtps://utente:password@smtp.esempio.it:465", azienda=prima)
    salvato = Parametro.objects.get(chiave="alfa.server").valore
    assert "password" not in salvato
    assert parametri.leggi("alfa.server", prima) == "smtps://utente:password@smtp.esempio.it:465"


def test_segreto_scritto_in_chiaro_prima_si_legge_ancora(aziende):
    prima, _ = aziende
    Parametro.objects.create(chiave="alfa.server", azienda=prima, valore="smtps://vecchio:pw@smtp.esempio.it:465")
    assert parametri.leggi("alfa.server", prima) == "smtps://vecchio:pw@smtp.esempio.it:465"


@pytest.mark.django_db
def test_segreto_non_si_rilegge_nella_pagina_e_vuoto_resta(client, aziende):
    prima, _ = aziende
    _utente(client, "change_parametro")
    parametri.scrivi("alfa.server", "smtps://utente:password@smtp.esempio.it:465", azienda=prima)
    html = client.get(reverse("core:impostazioni")).content.decode()
    assert "password@smtp" not in html and 'type="password"' in html
    dati = {"modulo": "alfa", "giorni": "2", "soglia": "1.50", "attivo": "on", "dal": "2026-11-01", "modo": "a"}
    assert client.post(reverse("core:impostazioni"), {**dati, "server": ""}).status_code == 302
    client.post(reverse("core:impostazioni"), {**dati, "server": ""})
    assert parametri.leggi("alfa.server", prima) == "smtps://utente:password@smtp.esempio.it:465"
    client.post(reverse("core:impostazioni"), {**dati, "server": "smtps://nuovo:altra@smtp.esempio.it:465"})
    assert parametri.leggi("alfa.server", prima) == "smtps://nuovo:altra@smtp.esempio.it:465"


@pytest.mark.django_db
def test_salvare_la_pagina_scrive_solo_le_voci_cambiate(client, aziende, monkeypatch):
    """Le voci non toccate non diventano valori salvati: un valore di partenza nuovo del modulo arriva anche a chi ha
    salvato la scheda (prima si scrivevano tutte, con i valori di partenza di allora)."""
    prima, _ = aziende
    _utente(client, "change_parametro")
    parametri.scrivi("alfa.soglia", Decimal("1.50"))         # salvato dal kernel di prima, uguale a quello di partenza
    # cambiati solo i giorni e «Dal» (una data senza valore di partenza, da scrivere): soglia, attivo e modo restano
    # quelli di partenza, senza un valore salvato (la soglia salvata uguale si toglie)
    dati = {"modulo": "alfa", "giorni": "7", "soglia": "1.50", "attivo": "on", "dal": "2026-11-01", "modo": "a",
            "server": ""}
    assert client.post(reverse("core:impostazioni"), dati).status_code == 302
    assert sorted(Parametro.objects.values_list("chiave", flat=True)) == ["alfa.dal", "alfa.giorni"]
    assert parametri.leggi("alfa.giorni", prima) == 7
    monkeypatch.setitem(SETTINGS[4], "default", "b")                     # una versione nuova cambia il valore di partenza
    assert parametri.leggi("alfa.modo", prima) == "b"


@pytest.mark.django_db
def test_riportata_al_valore_ereditato_la_voce_torna_a_seguirlo(client, aziende):
    prima, zeta = aziende
    _utente(client, "change_parametro")
    parametri.scrivi("alfa.giorni", 9, azienda=prima)
    dati = {"modulo": "alfa", "giorni": "2", "soglia": "1.50", "attivo": "on", "dal": "2026-11-01", "modo": "a",
            "server": ""}
    assert client.post(reverse("core:impostazioni"), dati).status_code == 302
    assert not Parametro.objects.filter(chiave="alfa.giorni").exists()      # 2 è quello di partenza: niente valore salvato
    parametri.scrivi("alfa.giorni", 5)                                       # con un valore globale…
    parametri.scrivi("alfa.giorni", 9, azienda=prima)
    client.post(reverse("core:impostazioni"), {**dati, "giorni": "5"})       # …tornare a quello lo segue
    assert list(Parametro.objects.filter(chiave="alfa.giorni").values_list("azienda", flat=True)) == [None]
    assert parametri.leggi("alfa.giorni", prima) == 5 and parametri.leggi("alfa.giorni", zeta) == 5


@pytest.mark.django_db
def test_minimo_e_massimo_degli_interi_e_testo_lungo(client, aziende, monkeypatch):
    voci = [{"chiave": "giorni", "label": "Giorni", "tipo": "intero", "default": 30, "min": 1, "max": 3650},
            {"chiave": "testo", "label": "Informativa", "tipo": "testo_lungo", "default": "Riga uno.\nRiga due."}]
    m = Manifest(slug="alfa", percorso=None, name="Alfa", version="1.0.0", min_core="1.0", application=True,
                 menu=[{"label": "Aziende", "url_name": "core:aziende_lista"}], settings=voci)
    monkeypatch.setattr(modules, "manifests_attivi", lambda: {"alfa": m})
    _utente(client, "change_parametro")
    html = client.get(reverse("core:impostazioni")).content.decode()
    assert '<textarea name="testo"' in html and 'min="1"' in html and 'max="3650"' in html
    for sbagliato in ("0", "-5", "999999999"):
        r = client.post(reverse("core:impostazioni"), {"modulo": "alfa", "giorni": sbagliato, "testo": "x"})
        assert r.status_code == 200 and "ui-field-error" in r.content.decode()
    assert not Parametro.objects.exists()
    # il browser manda gli a capo come \r\n: il testo non toccato resta quello di partenza, e non si salva
    client.post(reverse("core:impostazioni"), {"modulo": "alfa", "giorni": "10", "testo": "Riga uno.\r\nRiga due."})
    assert list(Parametro.objects.values_list("chiave", flat=True)) == ["alfa.giorni"]
    client.post(reverse("core:impostazioni"), {"modulo": "alfa", "giorni": "10", "testo": "Nuova.\r\nSeconda riga."})
    assert parametri.leggi("alfa.testo") == "Nuova.\nSeconda riga."
