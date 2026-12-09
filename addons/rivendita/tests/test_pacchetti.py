"""I pacchetti sul portale: una versione già caricata non si sostituisce, le modifiche fatte dal portale al modulo in
vendita restano alla versione dopo, e il file di un pacchetto eliminato se ne va dall'archivio."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse

from core.registry import pacchetti
from core.tests.conftest_aiuti import crea_modulo
from rivendita import servizi
from rivendita.models import ModuloVendibile, Pacchetto
from rivendita.tests.test_portale import _pubblica, portale  # noqa: F401  (fixture)


@pytest.mark.django_db
def test_le_modifiche_del_portale_restano_alla_versione_dopo(portale, tmp_path):  # noqa: F811
    _pubblica(tmp_path, portale, "magia", nav_label="Magia")
    modulo = ModuloVendibile.objects.get(slug="magia")
    assert (modulo.nome, modulo.riassunto, modulo.categoria, modulo.application) == ("Magia", "Modulo magia", "Vendite", True)
    icona_prima = modulo.icona
    ModuloVendibile.objects.filter(pk=modulo.pk).update(nome="Magia e incanti", riassunto="Per i maghi", categoria="Altro",
                                                        application=False)
    _pubblica(tmp_path, portale, "magia", version="1.1.0", nav_label="Magia")
    modulo.refresh_from_db()
    assert (modulo.nome, modulo.riassunto, modulo.categoria, modulo.application) == ("Magia e incanti", "Per i maghi",
                                                                                      "Altro", False)
    assert modulo.icona == icona_prima and modulo.ultimo().versione == "1.1.0"


@pytest.mark.django_db
def test_una_versione_gia_caricata_non_si_sostituisce(client, superuser, portale, tmp_path):  # noqa: F811
    primo = pacchetti.impacchetta(crea_modulo(tmp_path / "a", "alfa", application=True), tmp_path / "d1", portale)
    r = client.post(reverse("rivendita:carica"), {"pacchetto": SimpleUploadedFile(primo.name, primo.read_bytes())})
    pacchetto = Pacchetto.objects.get(modulo__slug="alfa")
    sha, file = pacchetto.sha256, pacchetto.file.name
    # stessa versione, contenuto diverso: rifiutato, il file di prima resta quello che le istanze hanno
    secondo = pacchetti.impacchetta(crea_modulo(tmp_path / "b", "alfa", application=True, summary="altro"), tmp_path / "d2",
                                    portale)
    r = client.post(reverse("rivendita:carica"), {"pacchetto": SimpleUploadedFile(secondo.name, secondo.read_bytes())},
                    follow=True)
    testo = r.content.decode()
    assert "Pacchetto rifiutato" in testo and "è già sul portale" in testo and "alza la versione" in testo
    pacchetto = Pacchetto.objects.get(modulo__slug="alfa")
    assert (pacchetto.sha256, pacchetto.file.name) == (sha, file) and pacchetto.file.storage.exists(file)
    with pytest.raises(servizi.GiaCaricata):
        servizi.pubblica(secondo)


@pytest.mark.django_db
def test_il_comando_non_ricarica_le_versioni_gia_sul_portale(portale, addons_tmp, capsys):  # noqa: F811
    crea_modulo(addons_tmp.dir, "gamma", application=True)
    call_command("rivendita_pubblica", "--tutti")
    sha = Pacchetto.objects.get(modulo__slug="gamma").sha256
    call_command("rivendita_pubblica", "--tutti")                    # rilanciarlo non dà errore e non sostituisce niente
    assert "gamma 1.0.0: già sul portale" in capsys.readouterr().out
    assert Pacchetto.objects.get(modulo__slug="gamma").sha256 == sha


@pytest.mark.django_db
def test_eliminare_un_pacchetto_toglie_il_suo_file(client, superuser, portale, tmp_path,  # noqa: F811
                                                    django_capture_on_commit_callbacks):
    pacchetto = _pubblica(tmp_path, portale, "magia")
    archivio, nome = pacchetto.file.storage, pacchetto.file.name
    assert archivio.exists(nome)
    with django_capture_on_commit_callbacks(execute=True):
        r = client.post(reverse("rivendita:pacchetti_elimina", args=[pacchetto.pk]))
    assert r.status_code == 302 and not Pacchetto.objects.filter(pk=pacchetto.pk).exists()
    assert not archivio.exists(nome)
