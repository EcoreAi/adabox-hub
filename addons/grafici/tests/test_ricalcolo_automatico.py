"""Il «Ricalcolo automatico»: un tentativo non riuscito lascia ai numeri la loro ora e riprova una scadenza dopo; i
grafici delle persone disattivate non occupano i posti di ogni giro."""
import datetime

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from core.models import Azienda
from core.viste.interroga import ErroreInterrogazione
from grafici import lavori, motore
from grafici.models import Grafico

pytestmark = pytest.mark.django_db
SPEC = {"vista": "todo.attivita", "misura": "count"}


@pytest.fixture
def attivita(db):
    from todo.models import Attivita
    az = Azienda.objects.get(pk=1)
    Attivita.objects.create(azienda=az, titolo="Alfa")
    return az


def test_un_ricalcolo_non_riuscito_non_cambia_l_ora_dei_numeri(superuser, attivita, monkeypatch):
    vecchio = timezone.now() - datetime.timedelta(hours=2)
    g = Grafico.objects.create(utente=superuser, titolo="Quante", tipo="kpi", spec=SPEC, aggiorna_ogni=1,
                               aggiornato=vecchio, azienda_dati=attivita, dati={"valore": 99})

    def guasto(*args, **kwargs):
        raise ErroreInterrogazione("vista sparita")
    monkeypatch.setattr(motore, "dati_di", guasto)
    adesso = timezone.now()
    assert lavori.aggiorna_scaduti() == 0
    g.refresh_from_db()
    assert g.aggiornato == vecchio and g.dati == {"valore": 99} and g.ricalcolo_fallito >= adesso
    assert g not in lavori.scaduti()                                  # riprova una scadenza dopo il tentativo
    assert g in lavori.scaduti(g.ricalcolo_fallito + datetime.timedelta(hours=1))
    monkeypatch.undo()
    assert lavori.aggiorna_scaduti() == 0                             # tornato a posto, aspetta comunque la scadenza
    Grafico.objects.filter(pk=g.pk).update(ricalcolo_fallito=adesso - datetime.timedelta(hours=1))
    assert lavori.aggiorna_scaduti() == 1
    g.refresh_from_db()
    assert g.aggiornato > vecchio and g.dati["valore"] == 1 and g.ricalcolo_fallito is None


def test_i_grafici_delle_persone_disattivate_non_bloccano_il_giro(superuser, attivita, monkeypatch):
    monkeypatch.setattr(lavori, "MAX_PER_GIRO", 2)
    ex = User.objects.create_user("ex", "ex@example.com", "x", is_active=False)
    molto_vecchio = timezone.now() - datetime.timedelta(days=30)
    for i in range(3):                                                # i più vecchi: in testa al giro, prima
        Grafico.objects.create(utente=ex, titolo=f"Suo {i}", tipo="kpi", spec=SPEC, aggiorna_ogni=1, aggiornato=molto_vecchio)
    g = Grafico.objects.create(utente=superuser, titolo="Quante", tipo="kpi", spec=SPEC, aggiorna_ogni=1,
                               aggiornato=timezone.now() - datetime.timedelta(hours=2), azienda_dati=attivita)
    assert lavori.scaduti() == [g]
    assert lavori.aggiorna_scaduti() == 1
    g.refresh_from_db()
    assert g.dati["valore"] == 1
