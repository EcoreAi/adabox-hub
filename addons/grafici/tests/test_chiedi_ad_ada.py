"""«Chiedi ad Ada» nel menu di un grafico apre la finestra di Chiedi ad Ada e ci scrive la domanda: analisi.js aspetta il
campo della domanda nella finestra appena aperta, e il selettore che usa deve trovarlo lì."""
import re

import cssselect2
import pytest
import tinyhtml5
from django.contrib.staticfiles import finders
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_il_selettore_di_analisi_trova_il_campo_della_domanda(client, superuser):
    with open(finders.find("grafici/analisi.js"), encoding="utf-8") as f:
        js = f.read()
    selettore = re.search(r"querySelector\('(#ak-modale [^']+)'\)", js).group(1)
    finestra = client.get(reverse("askada:apri"), {"url": "/grafici/", "titolo": "Statistiche"}).content.decode()
    radice = cssselect2.ElementWrapper.from_html_root(
        tinyhtml5.parse(f'<div id="ak-modale">{finestra}</div>', namespace_html_elements=False))
    trovati = [e.etree_element for e in radice.query_all(selettore)]
    assert [(e.tag, e.get("name")) for e in trovati] == [("textarea", "testo")], selettore
