"""La pagina «Guida» e il «?» nella barra in alto."""
import re
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse

from core.guida import fonti

RADICE = Path(settings.BASE_DIR)


def _guide(tmp_path, monkeypatch, con_vendite=True):
    kernel, vendite = tmp_path / "core", tmp_path / "vendite"
    kernel.mkdir()
    vendite.mkdir()
    (kernel / "guida.md").write_text("Le basi di AdaBox.\n\n## Entrare\n\nCon la password.")
    (vendite / "guida.md").write_text("Gli ordini dei clienti.\n\n## Salvare un grafico\n\nPremi la stella.")
    cartelle = {fonti.KERNEL: kernel, **({"vendite": vendite} if con_vendite else {})}
    monkeypatch.setattr(fonti, "_cartelle", lambda: cartelle)
    fonti.tutte.cache_clear()


@pytest.fixture
def guide_finte(tmp_path, monkeypatch):
    _guide(tmp_path, monkeypatch)
    yield
    fonti.tutte.cache_clear()


@pytest.fixture
def guide_senza_vendite(tmp_path, monkeypatch):
    _guide(tmp_path, monkeypatch, con_vendite=False)
    yield
    fonti.tutte.cache_clear()


@pytest.fixture
def capo(db, client):
    client.force_login(User.objects.create_superuser("capo", "capo@example.com", "pass12345!"))
    return client


@pytest.fixture
def semplice(db, client):
    client.force_login(User.objects.create_user("semplice", "semplice@example.com", "pass12345!"))
    return client


def test_la_guida_del_kernel_e_quella_di_un_modulo(guide_finte, capo):
    pagina = capo.get("/guida/")
    assert pagina.status_code == 200 and "Le basi di AdaBox." in pagina.content.decode()
    pagina = capo.get("/guida/vendite/")
    assert pagina.status_code == 200 and "Gli ordini dei clienti." in pagina.content.decode()


def test_guida_non_visibile_404(guide_finte, semplice):
    assert semplice.get("/guida/").status_code == 200
    assert semplice.get("/guida/vendite/").status_code == 404
    assert semplice.get("/guida/non-esiste/").status_code == 404


def test_il_punto_di_domanda_porta_alla_guida_dell_app(guide_finte, capo):
    html = capo.get(reverse("vendite:ordini_lista")).content.decode()
    assert 'href="/guida/vendite/"' in html and 'aria-label="Guida"' in html


def test_senza_guida_il_punto_di_domanda_porta_alla_guida_generale(guide_senza_vendite, capo):
    html = capo.get(reverse("vendite:ordini_lista")).content.decode()
    aiuto = re.search(r'<a [^>]*aria-label="Guida"[^>]*>', html).group(0)
    assert 'href="/guida/"' in aiuto


def test_il_punto_di_domanda_segue_la_barra_e_la_guida_e_anche_nel_menu_del_profilo(guide_finte, capo):
    html = capo.get(reverse("vendite:ordini_lista")).content.decode()
    aiuto = re.search(r'<a [^>]*aria-label="Guida"[^>]*>', html).group(0)
    assert 'title="Guida"' in aiuto and "data-tip" not in aiuto
    menu = html[html.index('id="profile-menu"'):]
    assert re.search(r'<a href="/guida/vendite/"><svg><use href="#icon-help"/></svg> Guida</a>', menu)


def test_ricerca_nella_pagina(guide_finte, capo):
    assert "Scrivi almeno una parola di tre lettere." in capo.get("/guida/?q=a").content.decode()
    assert capo.get("/guida/?q=(*[").status_code == 200
    html = capo.get("/guida/?q=salvare+grafico").content.decode()
    assert 'href="/guida/vendite/#salvare-un-grafico"' in html


def test_chiedi_ad_ada_con_la_domanda_gia_scritta(guide_finte, capo):
    html = capo.get("/guida/?q=salvare+grafico").content.decode()
    assert "/ai/chat/?chiedi=salvare+grafico" in html


def test_nessuno_script_in_linea_nella_guida():
    in_linea = re.compile(r"\son[a-z]+\s*=\s*[\"']", re.IGNORECASE)
    script = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>", re.IGNORECASE)
    for file in (RADICE / "core/templates/core/guida.html", RADICE / "theme/templates/theme/partials/_header.html"):
        testo = file.read_text()
        assert not in_linea.findall(testo) and not script.findall(testo), file
