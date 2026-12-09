"""Le istanze sul portale: i widget della Dashboard, la scheda (moduli presenti, piani spenti), il canone e i testi."""
import datetime
from decimal import Decimal

import pytest
from django.utils import timezone

from rivendita import dashboard
from rivendita.models import ConsumoAI, Istanza, Piano


def _istanza(cliente="Rossi Srl", giorni=365, piano=None, **campi):
    return Istanza.objects.create(cliente=cliente, piano=piano or Piano.objects.get_or_create(nome="Base")[0],
                                  scadenza=timezone.localdate() + datetime.timedelta(days=giorni), **campi)


def _kpi(rf, utente):
    richiesta = rf.get("/")
    richiesta.user, richiesta.azienda = utente, None
    return {k["etichetta"]: k["valore"] for k in dashboard.dati(richiesta)["kpi"]}


@pytest.mark.django_db
def test_il_widget_dell_assistente_somma_anche_la_voce_oltre_la_quota(rf, superuser):
    rossi = _istanza()
    ConsumoAI.objects.create(istanza=rossi, mese=timezone.localdate().replace(day=1), importo=Decimal("10.80"),
                             extra_voce=Decimal("3.24"))
    assert _kpi(rf, superuser)["assistente a consumo, mese in corso"].startswith("14,04")


@pytest.mark.django_db
def test_le_licenze_in_scadenza_non_contano_le_gia_scadute(rf, superuser):
    _istanza(giorni=30)
    _istanza("Bianchi Spa", giorni=-10)                      # già scaduta: non è «in scadenza»
    _istanza("Verdi Snc", giorni=200)
    _istanza("Neri Srl", giorni=0)                           # scade oggi: conta
    assert _kpi(rf, superuser)["licenze in scadenza entro 60 giorni"] == 2
