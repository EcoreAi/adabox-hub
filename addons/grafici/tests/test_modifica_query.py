"""«Modifica la query»: il costruttore riscrive solo ciò che mostra, il resto della specifica resta; e il link c'è solo
dove il costruttore sa riaprire il grafico."""
import json
import re

import pytest
from django.urls import reverse

from core.models import Azienda
from grafici.models import Grafico, Pagina
from grafici.tests.aiuti import in_pagina


def _serie(html, dom):
    m = re.search(rf'<script id="{dom}" type="application/json">(.*?)</script>', html)
    return json.loads(m.group(1)) if m else None


@pytest.fixture
def attivita(db):
    from todo.models import Attivita
    az = Azienda.objects.get(pk=1)
    Attivita.objects.create(azienda=az, titolo="Alfa")
    Attivita.objects.create(azienda=az, titolo="Beta", stato=Attivita.FATTA)
    Attivita.objects.create(azienda=az, titolo="Gamma", stato=Attivita.FATTA)
    return az


# ---------- «Modifica la query» non perde ciò che il costruttore non mostra ----------

DI_ADA = {"vista": "todo.attivita", "misura": "count", "per": "scadenza:mese", "filtri": {"titolo__icontains": "a"},
          "testo": "a", "scelti": {"stato": {"chiave": "fatta", "etichetta": "Fatta"}}, "periodo": "anno", "confronta": True}
FORM = {"vista": "todo.attivita", "per": "scadenza:mese", "misura": "count", "tipo": "linee", "massimo": "30", "titolo": "Fatte",
        "aggiorna_ogni": "0", "q": ""}


@pytest.mark.django_db
def test_salva_le_modifiche_tiene_filtri_ricerca_filtra_periodo_e_confronto(client, superuser, attivita):
    g = Grafico.objects.create(utente=superuser, titolo="Fatte", tipo="linee", spec=dict(DI_ADA), origine="chat")
    html = client.get(reverse("grafici:grafico_costruttore", args=[g.pk])).content.decode()
    assert "Restano anche, senza comparire qui: 1 filtro messo da Ada, la ricerca «a», i filtri scelti con «Filtra» (Stato: Fatta)" in html
    assert "il periodo dell&#x27;anno in corso, a confronto con l&#x27;anno prima." in html
    r = client.post(reverse("grafici:grafico_costruttore", args=[g.pk]), FORM, follow=True)
    g.refresh_from_db()
    assert r.status_code == 200 and g.spec == DI_ADA
    assert not [m for m in r.context["messages"] if m.level_tag == "warning"]
    # anche cambiando ciò che il costruttore mostra (misura, categorie, ordine) il resto resta
    client.post(reverse("grafici:grafico_costruttore", args=[g.pk]), {**FORM, "tipo": "barre"})
    g.refresh_from_db()
    assert g.tipo == "barre" and g.spec == DI_ADA


@pytest.mark.django_db
def test_l_anteprima_della_modifica_calcola_con_i_filtri_che_restano(client, superuser, attivita):
    g = Grafico.objects.create(utente=superuser, titolo="Per stato", spec={"vista": "todo.attivita", "per": "stato",
                                                                         "filtri": {"titolo__icontains": "mm"}, "primi": 5})
    html = client.get(reverse("grafici:grafico_costruttore", args=[g.pk])).content.decode()
    assert _serie(html, "wd-anteprima")["valori"] == [1.0]                        # solo Gamma: il filtro di Ada vale
    assert "solo le prime 5 categorie, le altre in «Altro»" in html
    html = client.get(reverse("grafici:grafico_costruttore", args=[g.pk]) + "?vista=todo.attivita&tipo=barre&per=stato&massimo=30").content.decode()
    assert _serie(html, "wd-anteprima")["valori"] == [1.0]


@pytest.mark.django_db
def test_cambiare_vista_o_raggruppamento_toglie_solo_cio_che_non_vale_piu_e_lo_dice(client, superuser, attivita):
    g = Grafico.objects.create(utente=superuser, titolo="Fatte", tipo="linee", spec={**DI_ADA, "primi": 5}, origine="chat")
    r = client.post(reverse("grafici:grafico_costruttore", args=[g.pk]), {**FORM, "per": "stato", "tipo": "barre"}, follow=True)
    g.refresh_from_db()
    assert g.spec == {"vista": "todo.attivita", "misura": "count", "per": "stato", "filtri": {"titolo__icontains": "a"}, "testo": "a",
                      "scelti": {"stato": {"chiave": "fatta", "etichetta": "Fatta"}}, "primi": 5}
    avvisi = [str(m) for m in r.context["messages"] if m.level_tag == "warning"]
    assert avvisi == ["Tolti perché non valgono più senza un raggruppamento per data: il periodo scelto con i pulsanti e il "
                      "confronto con l'anno prima."]
    r = client.post(reverse("grafici:grafico_costruttore", args=[g.pk]),
                    {"vista": "core.aziende", "per": "provincia", "misura": "count", "tipo": "barre", "massimo": "30", "titolo": "Aziende"},
                    follow=True)
    g.refresh_from_db()
    assert g.spec == {"vista": "core.aziende", "misura": "count", "per": "provincia", "primi": 5}
    avvisi = [str(m) for m in r.context["messages"] if m.level_tag == "warning"]
    assert avvisi == ["Tolti perché non valgono più con un'altra vista: i filtri messi da Ada, la ricerca e i filtri scelti con «Filtra»."]


@pytest.mark.django_db
def test_da_grafico_a_kpi_i_filtri_scelti_restano_come_filtri_della_query(client, superuser, attivita):
    g = Grafico.objects.create(utente=superuser, titolo="Fatte", tipo="barre", spec={
        "vista": "todo.attivita", "misura": "count", "per": "stato", "scelti": {"stato": {"chiave": "fatta", "etichetta": "Fatta"}}})
    client.post(reverse("grafici:grafico_costruttore", args=[g.pk]),
                {"vista": "todo.attivita", "misura": "count", "tipo": "kpi", "data": "", "periodo": "mese", "titolo": "Fatte"})
    g.refresh_from_db()
    assert g.tipo == "kpi" and g.spec == {"vista": "todo.attivita", "misura": "count", "filtri": {"stato": "fatta"}}
    assert g.dati["valore"] == 2


# ---------- «Modifica la query» solo dove il costruttore sa riaprire il grafico ----------

@pytest.mark.django_db
@pytest.mark.parametrize("tipo, spec", [
    ("barre", {"misura_aziendale": "fatturazione.fatturato", "per": "mese", "periodo": "anno"}),
    ("kpi", {"misura_aziendale": "fatturazione.fatturato", "periodo": "mese"}),
    ("tabella", {"vista": "todo.attivita", "campi": ["titolo"], "limite": 10}),
])
def test_modifica_la_query_non_compare_se_il_costruttore_non_sa_riaprire_il_grafico(client, superuser, attivita, tipo, spec):
    p = Pagina.objects.create(utente=superuser, titolo="Direzione")
    g = in_pagina(p, utente=superuser, titolo="Di Ada", tipo=tipo, spec=spec, origine="chat")
    link = reverse("grafici:grafico_costruttore", args=[g.pk])
    assert not g.modificabile
    assert link not in client.get(reverse("grafici:pagina", args=[p.pk])).content.decode()
    html = client.get(reverse("grafici:grafico", args=[g.pk])).content.decode()
    assert link not in html and "Impostazioni" in html
    r = client.get(link, follow=True)                    # dall'indirizzo: alla pagina del grafico, non a un costruttore vuoto
    assert r.redirect_chain[-1][0] == reverse("grafici:grafico", args=[g.pk])
    assert "non si apre nel costruttore" in r.content.decode()
    assert client.post(link, {**FORM, "tipo": "barre"}).status_code == 302 and Grafico.objects.get(pk=g.pk).spec == spec


@pytest.mark.django_db
def test_modifica_la_query_resta_per_i_grafici_su_una_vista(client, superuser, attivita):
    p = Pagina.objects.create(utente=superuser, titolo="Direzione")
    g = in_pagina(p, utente=superuser, titolo="Per stato", spec={"vista": "todo.attivita", "per": "stato"})
    link = reverse("grafici:grafico_costruttore", args=[g.pk])
    assert g.modificabile and link in client.get(reverse("grafici:pagina", args=[p.pk])).content.decode()
    assert link in client.get(reverse("grafici:grafico", args=[g.pk])).content.decode()
