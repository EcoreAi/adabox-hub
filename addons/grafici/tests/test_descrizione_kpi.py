"""Che cosa calcola un KPI, a parole: il periodo in corso «rispetto a» quello di prima, con la preposizione giusta per
ogni periodo («rispetto a ieri», «rispetto agli stessi giorni del mese scorso»…)."""
import pytest

from core.viste import interroga
from grafici import motore
from grafici.models import Grafico

CASI = {
    "giorno": "count oggi (per scadenza) rispetto a ieri",
    "settimana": "count questa settimana (per scadenza) rispetto agli stessi giorni della settimana scorsa",
    "mese": "count questo mese (per scadenza) rispetto agli stessi giorni del mese scorso",
    "anno": "count quest'anno (per scadenza) rispetto allo stesso periodo dell'anno scorso",
}


def test_ogni_periodo_dei_kpi_ha_la_sua_frase():
    assert set(CASI) == set(interroga.NOMI_PERIODO) == set(motore.PREPOSIZIONI_PERIODO)


@pytest.mark.parametrize("periodo", sorted(CASI))
def test_la_descrizione_del_kpi_dice_rispetto_a_che_cosa(periodo):
    spec = {"vista": "todo.attivita", "data": "scadenza", "periodo": periodo}
    assert motore.descrizione(spec, tipo=Grafico.KPI) == f"{CASI[periodo]} · todo.attivita"


def test_senza_un_periodo_noto_il_confronto_e_con_prima():
    spec = {"vista": "todo.attivita", "data": "scadenza", "periodo": "trimestre"}
    assert motore.descrizione(spec, tipo=Grafico.KPI) == "count nel periodo (per scadenza) rispetto a prima · todo.attivita"
