"""Esportazione CSV ed Excel con i campi personalizzati: escono quelli messi tra le colonne (con Studio) e quelli con
«Mostra nella lista», con la loro etichetta e i valori leggibili (numeri e date restano tali in Excel)."""
import csv
import io

import pytest
from django.contrib.contenttypes.models import ContentType
from openpyxl import load_workbook

from core.models import Azienda, CampoPersonalizzato

pytestmark = pytest.mark.django_db
URL = "/core/aziende/esporta/"


@pytest.fixture
def campi(db):
    tipo = ContentType.objects.get_for_model(Azienda)
    CampoPersonalizzato.objects.create(modello=tipo, nome="settore", label="Settore", tipo="scelta",
                                       scelte="edile|Edilizia\nlegno|Legno", in_lista=True)
    CampoPersonalizzato.objects.create(modello=tipo, nome="dipendenti", label="Dipendenti", tipo="intero")
    CampoPersonalizzato.objects.create(modello=tipo, nome="nota", label="Nota interna")       # non tra le colonne
    from studio.models import Personalizzazione
    Personalizzazione.objects.create(modulo="core", vista="aziende", dati={"list_display": ["nome", "prop_dipendenti"]})
    Azienda.objects.create(nome="Rossi Srl", proprieta={"settore": "edile", "dipendenti": 12, "nota": "segreta"})


def _csv(r):
    return list(csv.reader(io.StringIO(r.content.decode("utf-8")[1:]), delimiter=";"))


def test_csv_con_i_campi_personalizzati_delle_colonne(client, superuser, campi):
    righe = _csv(client.get(URL, {"formato": "csv", "q": "Rossi"}))
    assert righe[0] == ["ID", "Nome", "Dipendenti", "Settore"]
    assert righe[1][1:] == ["Rossi Srl", "12", "Edilizia"]


def test_excel_tiene_i_numeri(client, superuser, campi):
    foglio = load_workbook(io.BytesIO(client.get(URL, {"formato": "xlsx", "q": "Rossi"}).content)).active
    assert [c.value for c in foglio[1]] == ["ID", "Nome", "Dipendenti", "Settore"]
    assert [c.value for c in foglio[2]][1:] == ["Rossi Srl", 12, "Edilizia"]


def test_anche_nel_lavoro_in_background(superuser, campi, settings, tmp_path):
    """L'esportazione grande, che parte da un lavoro, ha le stesse colonne della pagina (con quelle di Studio)."""
    from core import esporta
    from core.models import Allegato
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    pk = esporta.in_background("core", "aziende", superuser.pk, Azienda.objects.first().pk, "q=Rossi", "csv", None)
    with Allegato.objects.get(pk=pk).file.open("rb") as f:
        righe = list(csv.reader(io.StringIO(f.read().decode("utf-8")[1:]), delimiter=";"))
    assert righe[0] == ["ID", "Nome", "Dipendenti", "Settore"] and righe[1][1:] == ["Rossi Srl", "12", "Edilizia"]
