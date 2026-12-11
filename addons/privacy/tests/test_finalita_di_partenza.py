"""Le tre finalità di partenza nascono con l'installazione; gli aggiornamenti non le rimettono come nel file."""
import pytest

from core.management.commands import modulo_applica as applica
from privacy.models import Finalita

pytestmark = pytest.mark.django_db

DI_PARTENZA = {"Comunicazioni commerciali e newsletter", "Profilazione", "Comunicazione a partner"}


@pytest.fixture
def comando(monkeypatch):
    """Il vero `modulo applica` di Privacy, senza le migrazioni (lo schema del database di prova c'è già)."""
    monkeypatch.setattr(applica.Command, "_migra", lambda self, slug, *destinazione: None)
    return applica.Command()


def test_l_installazione_crea_le_tre_finalita_di_partenza(comando):
    assert not Finalita.objects.exists()
    comando._installa("privacy", demo=False)
    assert set(Finalita.objects.values_list("nome", flat=True)) == DI_PARTENZA
    assert set(Finalita.objects.values_list("base_giuridica", "attiva")) == {("consenso", True)}


def test_un_aggiornamento_non_rimette_le_finalita_cambiate_dal_global_admin(comando):
    comando._installa("privacy", demo=False)
    Finalita.objects.filter(nome="Profilazione").update(attiva=False, descrizione="Non la facciamo.")
    Finalita.objects.filter(nome="Comunicazione a partner").update(base_giuridica="interesse")
    Finalita.objects.filter(nome="Comunicazioni commerciali e newsletter").update(nome="Newsletter mensile")

    comando._aggiorna("privacy")

    profilazione = Finalita.objects.get(nome="Profilazione")
    assert (profilazione.attiva, profilazione.descrizione) == (False, "Non la facciamo.")
    assert Finalita.objects.get(nome="Comunicazione a partner").base_giuridica == "interesse"
    assert set(Finalita.objects.values_list("nome", flat=True)) == {
        "Newsletter mensile", "Profilazione", "Comunicazione a partner"}


def test_reinstallare_con_i_dati_rimasti_non_rimette_ne_raddoppia_le_finalita(comando):
    comando._installa("privacy", demo=False)
    Finalita.objects.filter(nome="Profilazione").update(attiva=False)
    Finalita.objects.filter(nome="Comunicazione a partner").delete()

    comando._disinstalla("privacy", elimina_dati=False)
    comando._installa("privacy", demo=False)

    assert set(Finalita.objects.values_list("nome", "attiva")) == {
        ("Comunicazioni commerciali e newsletter", True), ("Profilazione", False)}
