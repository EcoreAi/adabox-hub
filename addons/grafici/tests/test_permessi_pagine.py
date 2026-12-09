"""Disporre le pagine di Analisi chiede «grafici.change_pagina»: con «Sola lettura» pagine e grafici si guardano, ma
la loro composizione non cambia, e un POST senza permesso risponde 403 (non la pagina di accesso). Nelle proprie
pagine vanno solo i grafici della propria libreria: uno visto in una pagina condivisa lì non comparirebbe. Le pagine
che Ada crea chiedono il permesso di creare pagine."""
import pytest
from django.contrib.auth.models import Permission, User
from django.contrib.messages import get_messages
from django.urls import reverse

from ai import strumenti
from ai.strumenti import ErroreStrumento
from core.models import Azienda, ProfiloUtente
from grafici import ai as analisi
from grafici.models import Grafico, Pagina
from grafici.tests.aiuti import in_pagina

pytestmark = pytest.mark.django_db
SPEC = {"vista": "todo.attivita", "per": "stato"}
LETTURA = ("view_pagina", "view_grafico")
LAVORO = (*LETTURA, "add_pagina", "change_pagina", "delete_pagina", "add_grafico", "change_grafico", "delete_grafico")


def _persona(nome, *codici):
    u = User.objects.create_user(nome, f"{nome}@example.com", "x")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="grafici", codename__in=codici),
                           Permission.objects.get(content_type__app_label="todo", codename="view_attivita"))
    ProfiloUtente.objects.get_or_create(utente=u)[0].aziende.add(Azienda.objects.get(pk=1))
    return User.objects.get(pk=u.pk)


@pytest.fixture
def azienda(superuser):
    from todo.models import Attivita
    az = Azienda.objects.get(pk=1)
    ProfiloUtente.objects.get_or_create(utente=superuser)[0].aziende.add(az)
    Attivita.objects.create(azienda=az, titolo="Alfa")
    Attivita.objects.create(azienda=az, titolo="Beta", stato=Attivita.FATTA)
    return az


def test_in_quali_pagine_solo_a_chi_dispone_le_pagine(client, superuser, azienda):
    g = Grafico.objects.create(utente=superuser, titolo="Per stato", spec=SPEC)
    lettore = _persona("lia", *LETTURA)
    g.condiviso_con.add(lettore)                                     # nella sua libreria
    sua = Pagina.objects.create(utente=lettore, titolo="Mia")
    client.force_login(lettore)
    html = client.get(reverse("grafici:grafico", args=[g.pk])).content.decode()
    assert 'id="dove"' not in html and "Salva le pagine" not in html
    r = client.post(reverse("grafici:grafico_pagine", args=[g.pk]), {"pagine": [str(sua.pk)]})
    assert r.status_code == 403 and Pagina.objects.get(pk=sua.pk).id_widget == []
    p = Pagina.objects.create(utente=lettore, titolo="Con il grafico", layout={"widget": [{"id": g.id_widget}]})
    html = client.get(reverse("grafici:pagina", args=[p.pk])).content.decode()
    assert f"{reverse('grafici:grafico', args=[g.pk])}#dove" not in html            # «Aggiungi ad altre pagine»
    collega = _persona("leo", *LAVORO)
    g.condiviso_con.add(collega)
    sua = Pagina.objects.create(utente=collega, titolo="Mia")
    client.force_login(collega)
    assert 'id="dove"' in client.get(reverse("grafici:grafico", args=[g.pk])).content.decode()
    assert client.post(reverse("grafici:grafico_pagine", args=[g.pk]), {"pagine": [str(sua.pk)]}).status_code == 302
    assert Pagina.objects.get(pk=sua.pk).id_widget == [g.id_widget]


def test_un_grafico_visto_in_una_pagina_condivisa_non_va_nelle_proprie(client, superuser, azienda):
    condivisa = Pagina.objects.create(utente=superuser, titolo="Direzione", condivisa=True)
    g = in_pagina(condivisa, utente=superuser, titolo="Per stato", spec=SPEC)
    collega = _persona("leo", *LAVORO)
    sua = Pagina.objects.create(utente=collega, titolo="Mia")
    client.force_login(collega)
    html = client.get(reverse("grafici:grafico", args=[g.pk])).content.decode()
    assert "Per stato" in html and 'id="dove"' not in html
    assert f"{reverse('grafici:grafico', args=[g.pk])}#dove" not in client.get(
        reverse("grafici:pagina", args=[condivisa.pk])).content.decode()
    assert client.post(reverse("grafici:grafico_pagine", args=[g.pk]), {"pagine": [str(sua.pk)]}).status_code == 403
    assert Pagina.objects.get(pk=sua.pk).id_widget == []
    g.condiviso_con.add(collega)                                     # condiviso con lui: ora è nella sua libreria
    assert client.post(reverse("grafici:grafico_pagine", args=[g.pk]), {"pagine": [str(sua.pk)]}).status_code == 302
    assert f'id="an-widget-{g.pk}"' in client.get(reverse("grafici:pagina", args=[sua.pk])).content.decode()


def test_sola_lettura_non_vede_i_comandi_per_disporre_e_i_post_danno_403(client, azienda):
    lettore = _persona("lia", *LETTURA)
    client.force_login(lettore)
    r = client.get(reverse("grafici:pagina_app", args=["todo"]))
    html = r.content.decode()
    assert r.status_code == 200 and "Aggiorna" in html
    for testo in ('id="wd-aggiungi"', 'id="wd-modifica"', 'id="wd-griglia"', "Altre azioni sulla pagina",
                  "Nascondi questa scheda"):
        assert testo not in html, testo
    scheda = Pagina.objects.get(utente=lettore, app="todo")
    for url in (reverse("grafici:layout_app", args=["todo"]), reverse("grafici:nascondi_app", args=["todo"]),
                reverse("grafici:modifica", args=[scheda.pk]), reverse("grafici:ripristina", args=[scheda.pk]),
                reverse("grafici:nuova")):
        assert client.post(url, {"titolo": "X"}).status_code == 403, url
    scheda.refresh_from_db()
    assert not scheda.nascosta and scheda.layout == {}
    client.force_login(_persona("leo", *LAVORO))
    html = client.get(reverse("grafici:pagina_app", args=["todo"])).content.decode()
    assert 'id="wd-aggiungi"' in html and 'id="wd-modifica"' in html and "Nascondi questa scheda" in html


def test_nascondere_una_scheda_dice_dove_rimetterla(client, superuser, azienda):
    r = client.post(reverse("grafici:nascondi_app", args=["todo"]))
    testi = [str(m) for m in get_messages(r.wsgi_request)]
    assert testi == ["Scheda «To-Do» nascosta: per rimetterla, in Statistiche, «Schede delle app», premi «Mostra»."]
    html = client.get(reverse("grafici:pagine")).content.decode()
    assert "Schede delle app" in html and "<span>Mostra</span>" in html


def test_ada_crea_una_pagina_solo_con_il_permesso_di_crearla(azienda):
    utente = _persona("gino", *(c for c in LAVORO if c != "add_pagina"))
    ctx = strumenti.Contesto(utente=utente, azienda=azienda)
    pezzi = [{"tipo": "kpi", "vista": "todo.attivita"}, {"tipo": "barre", "vista": "todo.attivita", "per": "stato"}]
    with pytest.raises(ErroreStrumento, match="creare pagine"):
        analisi.anteprima_crea_dashboard(ctx, "Attività", pezzi)
    with pytest.raises(ErroreStrumento, match="creare pagine"):
        analisi.crea_dashboard(ctx, "Attività", pezzi)
    for pagina in ("Nuova di zecca", "nuova"):
        with pytest.raises(ErroreStrumento, match="creare pagine"):
            analisi.anteprima_salva(ctx, vista="todo.attivita", per="stato", pagina=pagina)
        with pytest.raises(ErroreStrumento, match="creare pagine"):
            analisi.salva_grafico(ctx, vista="todo.attivita", per="stato", pagina=pagina)
    assert not Pagina.objects.filter(utente=utente).exists() and not Grafico.objects.filter(utente=utente).exists()
    Pagina.objects.create(utente=utente, titolo="Mia")                # in una pagina che ha già, o in libreria, sì
    assert "Dove" in str(analisi.anteprima_salva(ctx, vista="todo.attivita", per="stato", pagina="Mia"))
    assert "nella pagina «Mia»" in analisi.salva_grafico(ctx, vista="todo.attivita", per="stato", pagina="Mia")["esito"]
    assert "in libreria" in analisi.salva_grafico(ctx, vista="todo.attivita", per="stato")["esito"]
