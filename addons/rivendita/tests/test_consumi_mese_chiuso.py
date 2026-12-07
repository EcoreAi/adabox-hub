"""I consumi AI di un mese chiuso si contano con le condizioni fissate al primo invio dopo la sua fine: un cambio di
ricarico, formula, quote o cambio dollaro → euro fatto dopo non riscrive i suoi importi. Le quantità arrivate in
ritardo aggiornano la riga, sempre con le condizioni fissate. Il mese in corso segue le condizioni di oggi."""
import datetime
import importlib
from decimal import Decimal

import pytest
from django.apps import apps

from core import parametri
from rivendita import servizi
from rivendita.models import ConsumoAI, Istanza, Piano

NOVEMBRE, DICEMBRE, OTTOBRE = datetime.date(2026, 11, 1), datetime.date(2026, 12, 1), datetime.date(2026, 10, 1)


def _voce(mese, fornito, voce):
    return {"mese": f"{mese:%Y-%m}", "costo": str(Decimal(fornito) + Decimal(voce)), "costo_fornito": fornito,
            "costo_voce": voce, "turni": 3, "utenti": 1}


@pytest.fixture
def istanza(db):
    piano = Piano.objects.create(nome="Base", utenti=10, ai_formula="consumo", ai_ricarico=20, ai_quota_istanza=50,
                                 ai_quota_voce=10)
    parametri.scrivi("rivendita.cambio_usd_eur", Decimal("0.90"))
    istanza = Istanza.objects.create(cliente="Rossi Srl", piano=piano, scadenza=datetime.date(2027, 12, 31))
    return Istanza.objects.get(pk=istanza.pk)                      # come la legge l'API: i numeri del piano in Decimal


def _riga(istanza, mese):
    return ConsumoAI.objects.get(istanza=istanza, mese=mese)


@pytest.mark.django_db
def test_il_mese_chiuso_tiene_le_condizioni_fissate_alla_chiusura(istanza):
    # a novembre la riga di novembre segue le condizioni di oggi
    servizi.ricevi_consumi_ai(istanza, [_voce(NOVEMBRE, "10", "13")], oggi=datetime.date(2026, 11, 20))
    novembre = _riga(istanza, NOVEMBRE)
    assert (novembre.importo, novembre.extra_voce, novembre.fissate_il) == (Decimal("10.80"), Decimal("3.24"), None)
    assert (novembre.ricarico, novembre.cambio) == (Decimal("20"), Decimal("0.9"))
    # il primo invio dopo la fine del mese fissa le condizioni di quel momento
    servizi.ricevi_consumi_ai(istanza, [_voce(DICEMBRE, "1", "0"), _voce(NOVEMBRE, "10", "13")],
                              oggi=datetime.date(2026, 12, 1))
    novembre.refresh_from_db()
    assert novembre.fissate_il is not None and novembre.importo == Decimal("10.80")
    fissate_il = novembre.fissate_il
    # poi cambiano ricarico, quote e cambio: il mese in corso li segue, novembre no
    Piano.objects.filter(pk=istanza.piano_id).update(ai_ricarico=50, ai_quota_istanza=80, ai_quota_voce=5)
    parametri.scrivi("rivendita.cambio_usd_eur", Decimal("1.00"))
    istanza = Istanza.objects.get(pk=istanza.pk)
    servizi.ricevi_consumi_ai(istanza, [_voce(DICEMBRE, "10", "6"), _voce(NOVEMBRE, "12", "14")],
                              oggi=datetime.date(2026, 12, 4))
    dicembre, novembre = _riga(istanza, DICEMBRE), _riga(istanza, NOVEMBRE)
    assert (dicembre.importo, dicembre.extra_voce, dicembre.quota, dicembre.quota_voce, dicembre.fissate_il) == (
        Decimal("15.00"), Decimal("1.50"), Decimal("80"), Decimal("5"), None)          # 10 × 1,00 × 1,50 e 1 × 1,00 × 1,50
    # le quantità di novembre arrivate in ritardo si contano con le condizioni fissate: 12 × 0,90 × 1,20 e 4 × 0,90 × 1,20
    assert (novembre.costo_fornito, novembre.costo_voce, novembre.importo, novembre.extra_voce) == (
        Decimal("12"), Decimal("14"), Decimal("12.96"), Decimal("4.32"))
    assert (novembre.formula, novembre.quota, novembre.quota_voce, novembre.ricarico, novembre.cambio) == (
        "consumo", Decimal("50"), Decimal("10"), Decimal("20"), Decimal("0.9"))
    assert novembre.fissate_il == fissate_il
    # anche la formula: passata a «inclusa», a novembre resta da fatturare quello che si fatturava
    Istanza.objects.filter(pk=istanza.pk).update(ai_formula="inclusa")
    servizi.ricevi_consumi_ai(Istanza.objects.get(pk=istanza.pk), [_voce(NOVEMBRE, "12", "14")],
                              oggi=datetime.date(2026, 12, 5))
    novembre.refresh_from_db()
    assert (novembre.formula, novembre.importo) == ("consumo", Decimal("12.96"))


@pytest.mark.django_db
def test_un_mese_chiuso_che_arriva_la_prima_volta_nasce_con_le_condizioni_fissate(istanza):
    servizi.ricevi_consumi_ai(istanza, [_voce(NOVEMBRE, "10", "0")], oggi=datetime.date(2026, 12, 2))
    novembre = _riga(istanza, NOVEMBRE)
    assert novembre.fissate_il is not None and novembre.importo == Decimal("10.80")
    Piano.objects.filter(pk=istanza.piano_id).update(ai_ricarico=50)
    servizi.ricevi_consumi_ai(Istanza.objects.get(pk=istanza.pk), [_voce(NOVEMBRE, "10", "0")],
                              oggi=datetime.date(2026, 12, 3))
    novembre.refresh_from_db()
    assert novembre.importo == Decimal("10.80") and novembre.ricarico == Decimal("20")


@pytest.mark.django_db
def test_la_migrazione_fissa_i_mesi_gia_chiusi_con_i_valori_di_adesso(istanza):
    Istanza.objects.filter(pk=istanza.pk).update(ai_ricarico=30)              # l'istanza ha un ricarico suo
    righe = {mese: ConsumoAI.objects.create(istanza=istanza, mese=mese, formula="consumo", costo_fornito=10,
                                            importo=Decimal(importo))
             for mese, importo in ((OTTOBRE, "9.00"), (NOVEMBRE, "11.70"), (DICEMBRE, "2.34"))}
    migrazione = importlib.import_module("rivendita.migrations.0008_condizioni_fissate_dei_consumi")
    migrazione.fissa_i_mesi_chiusi(apps, None, oggi=datetime.date(2026, 12, 4))
    for riga in righe.values():
        riga.refresh_from_db()
    ottobre, novembre, dicembre = righe[OTTOBRE], righe[NOVEMBRE], righe[DICEMBRE]
    # i mesi chiusi si fissano con i valori che hanno, senza ricalcoli
    assert ottobre.fissate_il is not None and novembre.fissate_il is not None and dicembre.fissate_il is None
    assert (ottobre.importo, novembre.importo, dicembre.importo) == (Decimal("9.00"), Decimal("11.70"), Decimal("2.34"))
    # novembre e dicembre le istanze li mandano ancora: tengono ricarico e cambio di oggi, con cui sono stati contati
    assert (novembre.ricarico, novembre.cambio, dicembre.ricarico, dicembre.cambio) == (
        Decimal("30"), Decimal("0.9"), Decimal("30"), Decimal("0.9"))
    assert (ottobre.ricarico, ottobre.cambio) == (None, None)               # non si sa più con quali: non si ricalcola
    # un ritardo di novembre dopo la migrazione cambia solo le quantità
    Istanza.objects.filter(pk=istanza.pk).update(ai_ricarico=60)
    servizi.ricevi_consumi_ai(Istanza.objects.get(pk=istanza.pk), [_voce(NOVEMBRE, "20", "0")],
                              oggi=datetime.date(2026, 12, 4))
    novembre.refresh_from_db()
    assert novembre.importo == Decimal("23.40")                               # 20 × 0,90 × 1,30
