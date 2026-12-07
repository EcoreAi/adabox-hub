"""«Ripristina» solo nelle schede delle app, dove riporta i widget dell'app: una pagina libera non ha una
disposizione di partenza."""
import pytest
from django.urls import reverse

from core.models import Azienda
from grafici.models import Pagina
from grafici.tests.aiuti import in_pagina


@pytest.fixture
def attivita(db):
    from todo.models import Attivita
    az = Azienda.objects.get(pk=1)
    Attivita.objects.create(azienda=az, titolo="Alfa")
    Attivita.objects.create(azienda=az, titolo="Beta", stato=Attivita.FATTA)
    Attivita.objects.create(azienda=az, titolo="Gamma", stato=Attivita.FATTA)
    return az


@pytest.mark.django_db
def test_ripristina_non_c_e_nelle_pagine_libere(client, superuser, attivita):
    p = Pagina.objects.create(utente=superuser, titolo="Direzione")
    g = in_pagina(p, utente=superuser, titolo="Per stato", spec={"vista": "todo.attivita", "per": "stato"})
    html = client.get(reverse("grafici:pagina", args=[p.pk])).content.decode()
    assert 'id="wd-ripristina"' not in html and "Personalizza" in html
    layout = Pagina.objects.get(pk=p.pk).layout
    assert client.post(reverse("grafici:ripristina", args=[p.pk])).status_code == 403
    assert Pagina.objects.get(pk=p.pk).layout == layout and g.id_widget in Pagina.objects.get(pk=p.pk).id_widget


@pytest.mark.django_db
def test_ripristina_riporta_la_scheda_dell_app_ai_suoi_widget(client, superuser, attivita):
    html = client.get(reverse("grafici:pagina_app", args=["todo"])).content.decode()
    scheda = Pagina.objects.get(utente=superuser, app="todo")
    assert 'id="wd-ripristina"' in html
    scheda.layout = {"widget": [], "nascosti": ["todo:g0"]}
    scheda.save()
    r = client.post(reverse("grafici:ripristina", args=[scheda.pk]))
    assert r.status_code == 302 and r.url == reverse("grafici:pagina_app", args=["todo"])
    assert Pagina.objects.get(pk=scheda.pk).layout == {}
