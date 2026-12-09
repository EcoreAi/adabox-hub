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
