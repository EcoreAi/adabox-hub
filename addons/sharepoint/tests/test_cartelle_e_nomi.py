"""SharePoint con i permessi dei Documenti.

- La «Cartella dei Documenti» di un collegamento si sceglie solo tra le cartelle che chi lo crea vede nei Documenti,
  con tutte le sottocartelle (pagina e Ada); un collegamento su una cartella che non vede tutta non lo modifica, non lo
  sposta, non lo elimina e non ne preme i pulsanti."""
from types import SimpleNamespace

import pytest
from django.apps import apps
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied

from documenti.models import Cartella
from sharepoint.models import CollegamentoSharePoint, FileProva

from .test_sharepoint import DA, URL, VERSO, _collegamento, _utente, azienda, cartella, file_privati  # noqa: F401

pytestmark = pytest.mark.django_db
TUTTI = ("view_collegamentosharepoint", "add_collegamentosharepoint", "change_collegamentosharepoint",
         "delete_collegamentosharepoint", "view_filesharepoint", "delete_filesharepoint")


@pytest.fixture
def scena(azienda):  # noqa: F811
    """Mario è Responsabile di SharePoint ma non dell'ufficio del personale; Lucia lo è di tutti e due."""
    ufficio = Group.objects.create(name="Ufficio del personale")
    aperta = Cartella.objects.create(azienda=azienda, nome="Contratti")
    personale = Cartella.objects.create(azienda=azienda, nome="Personale")
    personale.gruppi_lettura.set([ufficio])
    amministrazione = Cartella.objects.create(azienda=azienda, nome="Amministrazione")
    buste = Cartella.objects.create(azienda=azienda, nome="Buste paga", padre=amministrazione)
    buste.gruppi_lettura.set([ufficio])
    mario = _utente(azienda, *TUTTI, nome="mario")
    lucia = _utente(azienda, *TUTTI, nome="lucia")
    lucia.groups.add(ufficio)
    return SimpleNamespace(aperta=aperta, personale=personale, amministrazione=amministrazione, buste=buste,
                           mario=mario, lucia=User.objects.get(pk=lucia.pk))


def _contesto(utente, azienda):
    from ai import strumenti
    return strumenti.Contesto(utente=utente, azienda=azienda)


# --- quale cartella si collega ----------------------------------------------------------------------------------------

def test_si_collegano_solo_le_cartelle_che_si_vedono_con_le_sottocartelle(client, scena):
    from core.viste import registry
    vista = registry.per_modello(CollegamentoSharePoint)
    richiesta = SimpleNamespace(user=scena.mario, azienda=scena.aperta.azienda)
    scelte = set(vista.get_form_class(richiesta)().fields["cartella"].queryset.values_list("pk", flat=True))
    assert scena.aperta.pk in scelte
    assert not {scena.personale.pk, scena.amministrazione.pk, scena.buste.pk} & scelte    # Amministrazione: le buste paga

    dati = {"nome": "Amministrazione", "cartella": scena.amministrazione.pk, "verso": VERSO, "modalita": "prova",
            "attivo": "on", "percorso": "Adabox"}
    client.force_login(scena.mario)
    for scelta in (scena.amministrazione, scena.personale):
        assert client.post(URL + "nuovo/", {**dati, "cartella": scelta.pk}).status_code == 200      # il form con l'errore
    assert not CollegamentoSharePoint.objects.exists()
    client.force_login(scena.lucia)
    assert client.post(URL + "nuovo/", dati).status_code == 302
    assert CollegamentoSharePoint.objects.get().cartella == scena.amministrazione


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_ada_collega_solo_le_cartelle_che_si_vedono(scena):
    from ai import strumenti
    from ai.strumenti import scritture
    contesto = _contesto(scena.mario, scena.aperta.azienda)
    campi = {"nome": "Buste", "cartella": scena.amministrazione.pk, "verso": VERSO, "modalita": "prova", "attivo": True}
    with pytest.raises(strumenti.ErroreStrumento, match="Dati non validi"):
        scritture.anteprima_crea(contesto, "sharepoint.collegamenti", campi)
    assert scritture.anteprima_crea(contesto, "sharepoint.collegamenti", {**campi, "cartella": scena.aperta.pk})
    c = _collegamento(scena.amministrazione)
    with pytest.raises(PermissionDenied):
        scritture.anteprima_modifica(contesto, "sharepoint.collegamenti", c.pk, {"verso": VERSO})
    with pytest.raises(PermissionDenied):
        scritture.anteprima_modifica(contesto, "sharepoint.collegamenti", c.pk, {"cartella": scena.aperta.pk})
    assert scritture.anteprima_modifica(_contesto(scena.lucia, scena.aperta.azienda), "sharepoint.collegamenti", c.pk,
                                        {"verso": VERSO})


def test_un_collegamento_su_una_cartella_che_non_vede_tutta_si_guarda_soltanto(client, scena):
    c = _collegamento(scena.amministrazione)            # «Da adabox a SharePoint» copierebbe le buste paga
    client.force_login(scena.mario)
    pagina = client.get(f"{URL}{c.pk}/").content.decode()
    assert "Amministrazione" in pagina and "Come funziona" in pagina
    assert f"{URL}{c.pk}/modifica/" not in pagina and f"{URL}{c.pk}/elimina/" not in pagina
    assert f"{URL}{c.pk}/bottone/" not in pagina                    # nessun pulsante
    assert client.get(f"{URL}{c.pk}/modifica/").status_code == 403
    dati = {"nome": c.nome, "cartella": scena.amministrazione.pk, "verso": VERSO, "modalita": "prova", "attivo": "on",
            "percorso": "Adabox"}
    assert client.post(f"{URL}{c.pk}/modifica/", dati).status_code == 403
    assert client.post(f"{URL}{c.pk}/modifica/", {**dati, "verso": DA, "cartella": scena.aperta.pk}).status_code == 403
    for bottone in ("sincronizza", "verifica", "simula_nuovo", "simula_modifica"):
        assert client.post(f"{URL}{c.pk}/bottone/{bottone}/").status_code == 403
    assert client.post(f"{URL}{c.pk}/elimina/").status_code == 403
    c.refresh_from_db()
    assert c.verso == DA and c.cartella == scena.amministrazione and not FileProva.objects.filter(collegamento=c).exists()
    client.force_login(scena.lucia)
    assert client.get(f"{URL}{c.pk}/modifica/").status_code == 200
    assert client.post(f"{URL}{c.pk}/modifica/", dati).status_code == 302
