"""Attività pianificate e web (decisione del 29/11/2026): di default niente ricerca né lettura di pagine web.

Un'attività gira senza che nessuno la guardi: non deve uscire sul web da sola, dove un testo letto può dirle che cosa
fare. Chi la vuole (le notizie del settore, i prezzi di un fornitore) la accende nell'attività; Ada, quando la prepara
dalla chat, la accende solo se le istruzioni lo chiedono, e la proposta lo dice."""
import pytest
from django.urls import reverse

from ai import pianificate
from ai.gateway import finto
from ai.strumenti import Contesto, disponibili
from ai.strumenti.pianificazioni import anteprima_crea, costruisci
from ai.tests.test_pianificate import _pianificata, scena  # noqa: F401  (fixture)


@pytest.fixture
def web_acceso(db):
    """La ricerca sul web accesa per l'azienda, con i parametri veri (il turno intero legge anche gli altri)."""
    from core import parametri
    parametri.scrivi("ai.url_ricerca_web", "http://searxng:8080")
    parametri.scrivi("ai.ricerca_web", True)


def _strumenti_di(p):
    with finto.con_copione([["Fatto."]]) as chiamate:
        pianificate.esegui(p)
        return chiamate[0]["strumenti"]


def test_di_default_una_pianificata_non_ha_gli_strumenti_del_web(scena, web_acceso):
    p = _pianificata(scena)
    assert p.web is False
    strumenti = _strumenti_di(p)
    assert "cerca_web" not in strumenti and "leggi_pagina" not in strumenti and "cerca_record" in strumenti


def test_con_il_web_acceso_nell_attivita_li_ha(scena, web_acceso):
    strumenti = _strumenti_di(_pianificata(scena, web=True))
    assert "cerca_web" in strumenti and "leggi_pagina" in strumenti


def test_ada_lo_accende_solo_se_lo_chiede_e_la_proposta_lo_dice(scena):
    contesto = Contesto(utente=scena["capo"], azienda=scena["azienda"])
    assert costruisci(contesto, nome="Notizie", istruzioni="Le notizie del settore").web is False
    assert costruisci(contesto, nome="Notizie", istruzioni="Le notizie del settore", web=True).web is True
    dettagli = anteprima_crea(contesto, nome="Notizie", istruzioni="Le notizie del settore", web=True)["dettagli"]
    assert {"campo": "Ricerca sul web", "dopo": "sì"} in dettagli
    assert {"campo": "Ricerca sul web", "dopo": "no"} in anteprima_crea(contesto, nome="N", istruzioni="I")["dettagli"]
    definizione = {s.nome: s for s in disponibili(scena["capo"])}["crea_pianificata"].definizione()
    assert "web" in definizione["schema"]["properties"]


def test_il_form_ha_la_casella(scena):
    pagina = scena["client"].get(reverse("ai:pianificate_nuovo")).content.decode()
    assert 'name="web"' in pagina and "cercare sul web" in pagina
