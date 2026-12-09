"""La lista «Grafici salvati» con i campi veri del grafico: colonne, filtri, «Raggruppa per» e la scheda «Modifica»."""
import pytest

from grafici.models import Grafico

pytestmark = pytest.mark.django_db
LISTA = "/grafici/salvati/"
SPEC = {"vista": "todo.attivita", "per": "stato"}


def test_lista_senza_la_pagina_che_il_grafico_non_ha(client, superuser):
    """Un grafico sta in quante pagine si vuole (le dispone la pagina): la lista non ha una colonna, un filtro o un
    raggruppamento «Pagina» sempre vuoti."""
    Grafico.objects.create(utente=superuser, titolo="Attività per stato", spec=SPEC)
    html = client.get(LISTA).content.decode()
    assert "Attività per stato" in html and "<th>Pagina</th>" not in html
    assert 'value="tipo">Raggruppa: Tipo' in html and 'value="pagina"' not in html and 'name="f_pagina"' not in html


def test_la_modifica_cambia_titolo_e_ricalcolo_non_il_tipo(client, superuser):
    """La scheda «Modifica» si apre e salva titolo e ricalcolo automatico; il tipo resta: si cambia dalla card o dal
    costruttore, che adattano la query (una previsione su una query da barre romperebbe la pagina)."""
    g = Grafico.objects.create(utente=superuser, titolo="Attività per stato", spec=SPEC)
    r = client.get(f"{LISTA}{g.pk}/modifica/")
    assert r.status_code == 200 and 'name="titolo"' in r.content.decode() and 'name="tipo"' not in r.content.decode()
    dati = {"titolo": "Attività aperte", "aggiorna_ogni": "6", "tipo": "previsione"}
    r = client.post(f"{LISTA}{g.pk}/modifica/", dati)
    g.refresh_from_db()
    assert r.status_code == 302 and (g.titolo, g.aggiorna_ogni, g.tipo) == ("Attività aperte", 6, Grafico.BARRE)
    assert ">Pagina<" not in client.get(f"{LISTA}{g.pk}/").content.decode()


def test_aggiorna_ogni_con_il_tetto_di_720_ore_anche_qui(client, superuser):
    """Il costruttore e la pagina del grafico non vanno oltre un mese (720 ore): nemmeno la scheda «Modifica»."""
    g = Grafico.objects.create(utente=superuser, titolo="Attività per stato", spec=SPEC)
    r = client.post(f"{LISTA}{g.pk}/modifica/", {"titolo": "Attività per stato", "aggiorna_ogni": "1000"})
    g.refresh_from_db()
    assert r.status_code == 200 and "720" in r.content.decode() and g.aggiorna_ogni == 0
    client.post(f"{LISTA}{g.pk}/modifica/", {"titolo": "Attività per stato", "aggiorna_ogni": "720"})
    g.refresh_from_db()
    assert g.aggiorna_ogni == 720


def test_elimina_dalla_scheda_toglie_il_grafico_dalle_pagine(client, superuser):
    """Come «Elimina grafico» nella pagina del grafico: il grafico esce dalla disposizione delle pagine e non resta
    contato nei «N grafici» delle tessere di Statistiche."""
    from grafici.models import Pagina
    from grafici.tests.aiuti import in_pagina
    p = Pagina.objects.create(utente=superuser, titolo="Direzione")
    g = in_pagina(p, utente=superuser, titolo="Attività per stato", spec=SPEC)
    resta = in_pagina(p, utente=superuser, titolo="Altro", spec=SPEC)
    assert client.post(f"{LISTA}{g.pk}/elimina/").status_code == 302
    p.refresh_from_db()
    assert not Grafico.objects.filter(pk=g.pk).exists() and p.id_widget == [resta.id_widget] and p.n_widget == 1
