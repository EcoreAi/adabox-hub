"""La guida per chi usa l'applicazione: condizioni delle sezioni, markdown, guide visibili, ricerca."""
import pytest
from django.contrib.auth.models import User

from core.guida.condizioni import soddisfa
from core.guida.formato import ContestoGuida, condizioni, filtra, in_testo, rendi, riferimenti
from core.guida.icone import simboli
from core.registry import hooks


def _vero(utente, azienda):
    return True


def _rotta(utente, azienda):
    raise RuntimeError("condizione rotta")


# ---------- condizioni delle sezioni ----------

def test_una_sezione_con_permesso_sparisce_a_chi_non_lo_ha():
    testo = ("# Guida\n\nPer tutti.\n\n## Crea un'area {permesso: ai.add_progettochat}\n\nSolo chi crea.\n\n"
             "## Altro\n\nAncora per tutti.")
    assert filtra(testo, lambda t, v: False) == "# Guida\n\nPer tutti.\n\n## Altro\n\nAncora per tutti."
    assert "## Crea un'area\n\nSolo chi crea." in filtra(testo, lambda t, v: True)


def test_la_sezione_tolta_porta_via_le_sue_sottosezioni():
    testo = "## A {app: grafici}\n\nx\n\n### A1\n\ny\n\n## B\n\nz"
    assert filtra(testo, lambda t, v: False) == "## B\n\nz"


def test_condizioni_elenca_quelle_dei_titoli():
    testo = "# T\n## A {funzione: ai.memoria}\n```\n## {se: finto}\n```\n## B {se: ai.ricerca_web}"
    assert condizioni(testo) == [("funzione", "ai.memoria"), ("se", "ai.ricerca_web")]



def test_piu_condizioni_sullo_stesso_titolo_valgono_tutte():
    testo = "## Memoria {funzione: ai.memoria} {permesso: ai.view_memoriautente}\n\nI ricordi.\n\n## Altro\n\nx"
    assert condizioni(testo) == [("funzione", "ai.memoria"), ("permesso", "ai.view_memoriautente")]
    solo_licenza = filtra(testo, lambda t, v: t == "funzione")
    assert "I ricordi" not in solo_licenza and solo_licenza.startswith("## Altro")
    tutte = filtra(testo, lambda t, v: True)
    assert tutte.startswith("## Memoria\n\nI ricordi.")

@pytest.fixture
def registro_pulito():
    yield
    hooks._condizioni_guida.pop("prova.vero", None)
    hooks._condizioni_guida.pop("prova.rotta", None)


def test_soddisfa(db, monkeypatch, registro_pulito):
    from core.models import Azienda
    azienda = Azienda.objects.get(pk=1)
    semplice = User.objects.create_user("semplice", "s@example.com", "pass12345!")
    capo = User.objects.create_superuser("capo", "c@example.com", "pass12345!")
    hooks.condizione_guida("prova.vero", "core.tests.test_guida._vero")
    hooks.condizione_guida("prova.rotta", "core.tests.test_guida._rotta")

    assert soddisfa("permesso", "ai.add_progettochat", semplice, azienda) is False
    assert soddisfa("permesso", "ai.add_progettochat", capo, azienda) is True
    assert soddisfa("colore", "blu", capo, azienda) is False
    assert soddisfa("app", "nessuna_app", capo, azienda) is False
    assert soddisfa("app", "ai", capo, azienda) is True
    monkeypatch.setattr("core.funzioni.comprese", lambda slug: frozenset())
    assert soddisfa("funzione", "ai.memoria", capo, azienda) is False
    monkeypatch.setattr("core.funzioni.comprese", lambda slug: None)
    assert soddisfa("funzione", "ai.memoria", capo, azienda) is True
    assert soddisfa("se", "prova.vero", capo, azienda) is True
    assert soddisfa("se", "prova.sconosciuta", capo, azienda) is False
    assert soddisfa("se", "prova.rotta", capo, azienda) is False


# ---------- markdown della guida ----------

@pytest.fixture
def contesto_vuoto():
    return ContestoGuida(utente=None, azienda=None, voci={}, guide={}, verifica=lambda t, v: True)


@pytest.fixture
def contesto_con_voci():
    return ContestoGuida(utente=None, azienda=None, voci={"vendite:ordini_lista": ("Ordini clienti", "/vendite/ordini/")},
                         guide={}, verifica=lambda t, v: True, originali={"vendite:ordini_lista": "Ordini"})


def test_html_nel_testo_esce_come_testo(contesto_vuoto):
    html = str(rendi("# T\n\n<script>alert(1)</script> <img src=x onerror=alert(1)>", contesto_vuoto))
    assert "<script>" not in html and "<img src=x" not in html and "&lt;script&gt;" in html


def test_le_pagine_seguono_il_menu_della_persona(contesto_con_voci):
    testo = ("## Le pagine\n\n- [Ordini](url:vendite:ordini_lista): gli ordini.\n"
             "- [Listini](url:vendite:listini_lista): i prezzi.")
    html = str(rendi(testo, contesto_con_voci))
    assert '<a href="/vendite/ordini/">Ordini clienti</a>: gli ordini.' in html
    assert "Listini" not in html


def test_icone_esempi_passi_e_immagini(contesto_vuoto):
    html = str(rendi("1. Premi [[icona ai-stella|la stella]].\n\n> **Esempio.** «Quanto ho fatturato?»\n\n"
                     "![Schema](static:ai/guida/pagina.svg)", contesto_vuoto))
    assert 'class="gd-passi"' in html and 'aria-label="la stella"' in html
    assert 'class="gd-esempio"' in html and 'alt="Schema"' in html


def test_link_sconosciuti_restano_testo(contesto_vuoto):
    html = str(rendi("[a](url:nessuna:vista) [b](javascript:alert(1)) [c](guida:vendite) [d](https://esempio.it)",
                     contesto_vuoto))
    assert html.count("<a ") == 1 and 'target="_blank"' in html


def test_in_testo_per_ada(contesto_con_voci):
    testo = "Vai in [Ordini](url:vendite:ordini_lista) e premi [[icona ai-stella|la stella]]."
    assert in_testo(testo, contesto_con_voci) == "Vai in [Ordini clienti](/vendite/ordini/) e premi la stella."


def test_un_testo_scritto_apposta_resta(contesto_con_voci):
    html = str(rendi("Apri [la lista degli ordini](url:vendite:ordini_lista).", contesto_con_voci))
    assert '<a href="/vendite/ordini/">la lista degli ordini</a>' in html


def test_le_sezioni_nascoste_non_arrivano_ne_alla_pagina_ne_ad_ada():
    contesto = ContestoGuida(utente=None, azienda=None, voci={}, guide={}, verifica=lambda t, v: False)
    testo = "# T\n\nPer tutti.\n\n## Segreta {permesso: x.y}\n\nNon per te."
    assert "Non per te" not in str(rendi(testo, contesto)) and "Non per te" not in in_testo(testo, contesto)


def test_riferimenti():
    r = riferimenti("[a](url:x:y) [[icona icon-lock|lucchetto]] ![s](static:a/b.svg) [g](guida:crm)")
    assert r == {"url": ["x:y"], "icone": ["icon-lock"], "immagini": ["a/b.svg"], "guide": ["crm"]}


def test_simboli_del_tema_e_dei_moduli():
    s = simboli()
    assert "icon-lock" in s and "icon-help" in s and "ai-stella" in s


# ---------- quali guide vede una persona, e la ricerca ----------

from core.guida import fonti  # noqa: E402
from core.guida.cerca import cerca  # noqa: E402

GUIDA_VENDITE = ("# Vendite\n\nGli ordini dei clienti.\n\n## Salvare un grafico\n\nPremi la stella.\n\n"
                 "## Riservata {permesso: vendite.permesso_finto}\n\nSalvare un grafico segreto.")


@pytest.fixture
def guide_finte(tmp_path, monkeypatch):
    kernel, vendite = tmp_path / "core", tmp_path / "vendite"
    kernel.mkdir()
    vendite.mkdir()
    (kernel / "guida.md").write_text("Le basi.\n\n## Entrare\n\nCon la password.")
    (vendite / "guida.md").write_text(GUIDA_VENDITE)
    monkeypatch.setattr(fonti, "_cartelle", lambda: {fonti.KERNEL: kernel, "vendite": vendite})
    fonti.tutte.cache_clear()
    yield
    fonti.tutte.cache_clear()


@pytest.fixture
def capo(db):
    return User.objects.create_superuser("capo", "capo@example.com", "pass12345!")


@pytest.fixture
def semplice(db):
    return User.objects.create_user("semplice", "semplice@example.com", "pass12345!")


def test_la_guida_di_un_modulo_spento_o_non_ammesso_non_si_vede(guide_finte, capo, semplice, monkeypatch):
    assert [g.slug for g in fonti.visibili(capo)] == [fonti.KERNEL, "vendite"]
    assert fonti.per("vendite", semplice) is None
    monkeypatch.setattr("core.registry.modules.disattivati", lambda: frozenset({"vendite"}))
    assert [g.slug for g in fonti.visibili(capo)] == [fonti.KERNEL]
    assert fonti.per("vendite", capo) is None


def test_il_kernel_per_tutti_e_niente_per_gli_esterni(guide_finte, semplice):
    from core.models import ProfiloUtente
    assert fonti.visibili(semplice)[0].slug == fonti.KERNEL
    assert fonti.visibili(semplice)[0].titolo == "AdaBox: le basi"
    ProfiloUtente.objects.update_or_create(utente=semplice, defaults={"esterno": True})
    semplice = User.objects.get(pk=semplice.pk)
    assert fonti.visibili(semplice) == []


def test_senza_azienda_corrente_funziona(guide_finte, capo):
    assert fonti.visibili(capo, azienda=None)[0].slug == fonti.KERNEL
    assert "vendite:ordini_lista" in fonti.contesto(capo, azienda=None).voci


def test_il_titolo_in_testa_al_file_non_si_ripete(guide_finte, capo):
    assert fonti.per("vendite", capo).testo.startswith("Gli ordini dei clienti.")


def test_cerca_nelle_sezioni_visibili(guide_finte, semplice, capo):
    guide = list(fonti.tutte().values())
    trovati = cerca(guide, "salvare grafico", fonti.contesto(semplice))
    assert [(t.guida.slug, t.titolo, t.ancora) for t in trovati] == [("vendite", "Salvare un grafico", "salvare-un-grafico")]
    assert "Riservata" in [t.titolo for t in cerca(guide, "salvare grafico", fonti.contesto(capo))]


def test_ricerche_strane_non_rompono(guide_finte, capo):
    guide = list(fonti.tutte().values())
    for q in ("", "a", "(*[", "   ", "il la"):
        assert cerca(guide, q, fonti.contesto(capo)) == []


# ---------- dalla revisione del ramo ----------

def test_icone_e_codice_dentro_le_tabelle(contesto_vuoto):
    html = str(rendi("| Icona | A cosa serve |\n|---|---|\n| [[icona ai-stella|Salva]] | Mette `a|b` nei Preferiti. |",
                     contesto_vuoto))
    assert "[[icona" not in html and 'aria-label="Salva"' in html and "<code>a|b</code>" in html
    riga = html[html.index("<tbody>"):]
    assert riga.count("<td>") == 2


def test_una_voce_che_comincia_con_una_pagina_comune_resta(contesto_vuoto):
    from django.urls import reverse
    testo = "- [Le mie attività](url:core:attivita): le attività assegnate a te.\n- Altro."
    assert f'<a href="{reverse("core:attivita")}">Le mie attività</a>' in str(rendi(testo, contesto_vuoto))
    assert "Le mie attività" in in_testo(testo, contesto_vuoto)


def test_condizioni_scritte_male_nascondono_la_sezione_e_si_vedono():
    from core.guida.condizioni import TIPI
    for titolo in ("## A {permesso ai.x}", "## A { permesso: ai.x }", "## A {permesso: ai.x}.",
                   "## A {permesso: ai.x} (nuova)", "## A {permesso: ai.x"):
        testo = f"{titolo}\n\nsegreto\n\n## B\n\nper tutti"
        assert "segreto" not in filtra(testo, lambda t, v: True), titolo
        assert any(tipo not in TIPI for tipo, _ in condizioni(testo)), titolo


def test_una_funzione_che_non_esiste_non_e_soddisfatta(db, monkeypatch):
    from core.models import Azienda
    capo = User.objects.create_superuser("capo2", "c2@example.com", "pass12345!")
    monkeypatch.setattr("core.funzioni.comprese", lambda slug: None)
    assert soddisfa("funzione", "ai.non_esiste", capo, Azienda.objects.get(pk=1)) is False


def test_le_pagine_valgono_anche_per_ada_e_per_la_ricerca(contesto_con_voci, tmp_path):
    testo = ("## Le pagine\n\n- [Ordini](url:vendite:ordini_lista): gli ordini\n  dei clienti.\n"
             "- [Listini](url:vendite:listini_lista): i prezzi\n  riservati.\n\n"
             "## Passi\n\n1. [Listini](url:vendite:listini_lista): numerato nascosto.\n2. Fine.")
    per_ada = in_testo(testo, contesto_con_voci)
    assert "riservati" not in per_ada and "Listini" not in per_ada and "numerato nascosto" not in per_ada
    assert "[Ordini clienti](/vendite/ordini/)" in per_ada and "dei clienti." in per_ada
    file = tmp_path / "guida.md"
    file.write_text(testo)
    guida = fonti.Guida("vendite", "Vendite", "Vendite", file)
    assert cerca([guida], "prezzi riservati", contesto_con_voci) == []
    estratto = cerca([guida], "ordini clienti", contesto_con_voci)[0].estratto
    assert "Ordini clienti" in estratto and "Listini" not in estratto


def test_un_nome_del_menu_con_parentesi_resta_intero(contesto_vuoto):
    contesto = ContestoGuida(utente=None, azienda=None, voci={"vendite:ordini_lista": ("Ordini [B2B] *nuovi*", "/vendite/ordini/")},
                             guide={}, verifica=lambda t, v: True)
    html = str(rendi("- [Ordini](url:vendite:ordini_lista): gli ordini.", contesto))
    assert '<a href="/vendite/ordini/">Ordini [B2B] *nuovi*</a>: gli ordini.' in html


def test_cerca_anche_nei_titoli_di_quarto_livello_e_nell_introduzione(contesto_vuoto, tmp_path):
    file = tmp_path / "guida.md"
    file.write_text("Ada risponde con i dati dell'azienda.\n\n## Le icone\n\n### Nel campo\n\nTesto.\n\n"
                    "#### Ricerca sul web\n\nSpenta di solito.\n\n```\n## Finto\n```\n\n## Finto\n\nVero.")
    guida = fonti.Guida("ai", "Chat AI", "", file)
    trovati = cerca([guida], "ricerca web", contesto_vuoto)
    assert [(t.titolo, t.ancora) for t in trovati] == [("Ricerca sul web", "ricerca-sul-web")]
    assert [(t.titolo, t.ancora) for t in cerca([guida], "risponde azienda", contesto_vuoto)] == [("Chat AI", "")]
    finti = [(t.titolo, t.ancora) for t in cerca([guida], "finto vero", contesto_vuoto)]
    assert finti[0] == ("Finto", "finto") and ("Finto", "finto-2") not in finti


def test_un_link_al_menu_puo_avere_una_query(contesto_con_voci):
    testo = "Rifai il [giro](url:vendite:ordini_lista?giro=1)."
    assert '<a href="/vendite/ordini/?giro=1">giro</a>' in str(rendi(testo, contesto_con_voci))
    assert in_testo(testo, contesto_con_voci) == "Rifai il [giro](/vendite/ordini/?giro=1)."
    assert riferimenti(testo)["url"] == ["vendite:ordini_lista"]


def test_la_guida_anche_a_chi_usa_il_modulo_senza_vederne_il_menu(tmp_path, monkeypatch, semplice, client):
    """Un permesso del modulo senza voci di menu (il pulsante «Chiedi ad Ada») o una voce del menu del profilo
    («I miei account esterni» di Connettori) bastano per la guida del modulo: nella pagina Guida e per Ada."""
    from django.contrib.auth.models import Permission
    cartelle = {}
    for slug, testo in ((fonti.KERNEL, "Le basi."), ("askada", "Le domande ad Ada."), ("connettori", "Gli account.")):
        cartelle[slug] = tmp_path / slug
        cartelle[slug].mkdir()
        (cartelle[slug] / "guida.md").write_text(testo)
    monkeypatch.setattr(fonti, "_cartelle", lambda: cartelle)
    fonti.tutte.cache_clear()
    try:
        assert [g.slug for g in fonti.visibili(semplice)] == [fonti.KERNEL, "connettori"]
        semplice.user_permissions.add(Permission.objects.get(content_type__app_label="askada", codename="add_domanda"))
        semplice = User.objects.get(pk=semplice.pk)
        assert [g.slug for g in fonti.visibili(semplice)] == [fonti.KERNEL, "askada", "connettori"]
        assert fonti.per("askada", semplice).titolo == "Chiedi ad Ada"
        client.force_login(semplice)
        assert "Le domande ad Ada." in client.get("/guida/askada/").content.decode()
        monkeypatch.setattr("core.registry.modules.disattivati", lambda: frozenset({"askada", "connettori"}))
        assert [g.slug for g in fonti.visibili(semplice)] == [fonti.KERNEL]
    finally:
        fonti.tutte.cache_clear()
