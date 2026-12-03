"""Chi decide le note spese e chi le modifica: con «Sola lettura» niente pulsanti, le note degli altri si modificano
solo con «Responsabile», «Da riaddebitare» solo a chi vede tutte le note."""
import datetime
from pathlib import Path

import pytest
from django.apps import apps
from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import PermissionDenied

import spese
from core import ruoli
from core.registry import manifest
from core.registry.groups import crea_gruppi
from spese import dashboard, flusso, riepilogo
from spese.models import NotaSpese
from spese.tests.test_spese import _nota_pronta, scena  # noqa: F401  (fixture)


def _gruppi_spese():
    m = manifest.leggi(Path(spese.__file__).parent)
    crea_gruppi(m)
    ruoli.gruppi_del_kernel(m)
    return {"lettura": Group.objects.get(name=ruoli.nome_lettura(m)),
            "lavoro": Group.objects.get(name="Note spese / Dipendente")}


def _con_livello(utente, gruppo):
    utente.user_permissions.clear()
    utente.groups.set([gruppo])
    return User.objects.get(pk=utente.pk)


def _da_approvare(rf, utente, azienda):
    r = rf.get("/")
    r.user, r.azienda = User.objects.get(pk=utente.pk), azienda
    kpi = dashboard.kpi(r)["kpi"][0]
    assert kpi["etichetta"] == "note spese da approvare"
    voce = riepilogo.voci(r, datetime.datetime.now(datetime.timezone.utc), datetime.date.today())[0]
    return kpi["valore"], voce["numero"]


def test_con_sola_lettura_niente_pulsanti_della_nota(client, rf, scena):
    gruppi = _gruppi_spese()
    capo = _con_livello(scena["capo_u"], gruppi["lettura"])
    nota = _nota_pronta(scena)
    flusso.invia(nota, scena["mario_u"])
    assert not flusso.puo_decidere(capo, nota)
    with pytest.raises(PermissionDenied):
        flusso.decidi(nota, capo, True)
    client.force_login(capo)
    html = client.get(f"/spese/note/{nota.pk}/").content.decode()                # la vede ancora, senza pulsanti
    assert "Trasferta" in html and "bottone/approva/" not in html and "bottone/rifiuta/" not in html
    assert client.post(f"/spese/note/{nota.pk}/bottone/approva/").status_code == 403
    assert client.post(f"/spese/note/{nota.pk}/bottone/rifiuta/").status_code == 403
    assert _da_approvare(rf, capo, scena["azienda"]) == (0, 0)                  # nessun invito a decidere
    mario = _con_livello(scena["mario_u"], gruppi["lettura"])                   # le proprie: né invio né bozza
    bozza = _nota_pronta(scena)
    client.force_login(mario)
    assert "/bottone/invia/" not in client.get(f"/spese/note/{bozza.pk}/").content.decode()
    assert client.post(f"/spese/note/{bozza.pk}/bottone/invia/").status_code == 403
    flusso.decidi(nota, scena["hr_u"], False)
    assert client.post(f"/spese/note/{nota.pk}/bottone/riapri/").status_code == 403
    nota.refresh_from_db()
    bozza.refresh_from_db()
    assert nota.stato == NotaSpese.RIFIUTATA and bozza.stato == NotaSpese.BOZZA


def test_con_lavoro_il_responsabile_approva(client, rf, scena):
    gruppi = _gruppi_spese()
    capo = _con_livello(scena["capo_u"], gruppi["lavoro"])
    nota = _nota_pronta(scena)
    flusso.invia(nota, scena["mario_u"])
    assert _da_approvare(rf, capo, scena["azienda"]) == (1, 1)
    client.force_login(capo)
    assert "/bottone/approva/" in client.get(f"/spese/note/{nota.pk}/").content.decode()
    client.post(f"/spese/note/{nota.pk}/bottone/approva/")
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.APPROVATA and nota.decisa_da == capo


def test_le_note_degli_altri_le_modifica_solo_il_responsabile_delle_note(client, scena):
    nota = _nota_pronta(scena)                                    # bozza di Mario, il cui responsabile è il capo
    client.force_login(scena["capo_u"])                           # livello «Lavoro»: change e delete
    html = client.get(f"/spese/note/{nota.pk}/").content.decode()
    assert f"/spese/note/{nota.pk}/modifica/" not in html and f"/spese/note/{nota.pk}/elimina/" not in html
    assert client.get(f"/spese/note/{nota.pk}/modifica/").status_code == 403
    assert client.post(f"/spese/note/{nota.pk}/modifica/", {"titolo": "Cambiata"}).status_code == 403
    assert client.post(f"/spese/note/{nota.pk}/elimina/").status_code == 403
    nota.refresh_from_db()
    assert nota.titolo == "Trasferta" and NotaSpese.objects.filter(pk=nota.pk).exists()
    client.force_login(scena["mario_u"])                          # le proprie sì
    assert client.get(f"/spese/note/{nota.pk}/modifica/").status_code == 200
    client.force_login(scena["hr_u"])                             # «Responsabile»: anche quelle degli altri
    assert client.get(f"/spese/note/{nota.pk}/modifica/").status_code == 200


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_ada_non_modifica_le_note_dei_collaboratori(scena):
    from ai import strumenti
    from ai.strumenti import scritture
    nota = _nota_pronta(scena)
    contesto = strumenti.Contesto(utente=scena["capo_u"], azienda=scena["azienda"])
    with pytest.raises(PermissionDenied):
        scritture.modifica_record(contesto, "spese.note", nota.pk, {"titolo": "Cambiata"})
    with pytest.raises(PermissionDenied):
        scritture.elimina_record(contesto, "spese.note", nota.pk)


@pytest.mark.skipif(not apps.is_installed("fatturazione"), reason="serve Fatturazione")
def test_da_riaddebitare_solo_a_chi_vede_tutte_le_note(client, scena):
    from core.registry import modules
    fatture = Permission.objects.get(content_type__app_label="fatturazione", codename="add_fattura")

    def voci(utente):
        utente = User.objects.get(pk=utente.pk)
        app = next((a for a in modules.app_visibili(utente, scena["azienda"]) if a["slug"] == "spese"), {"menu": []})
        return [v["label"] for v in app["menu"]]
    mario = scena["mario_u"]                                       # crea fatture ma vede solo le sue note
    mario.user_permissions.add(fatture)
    client.force_login(mario)
    assert client.get("/spese/riaddebiti/").status_code == 403 and "Da riaddebitare" not in voci(mario)
    hr = scena["hr_u"]                                             # vede tutte le note ma non crea fatture
    client.force_login(hr)
    assert client.get("/spese/riaddebiti/").status_code == 403 and "Da riaddebitare" not in voci(hr)
    hr.user_permissions.add(fatture)
    assert client.get("/spese/riaddebiti/").status_code == 200 and "Da riaddebitare" in voci(hr)


def test_da_riaddebitare_senza_fatturazione_non_compare_neanche_al_superutente(client, scena, monkeypatch):
    """Senza Fatturazione la pagina risponde 404: la voce non compare, nemmeno a chi ha l'accesso tecnico completo."""
    from core.registry import modules
    from spese import riaddebito
    root = User.objects.create_superuser("root", "root@example.com", "x")

    def voci():
        app = next(a for a in modules.app_visibili(User.objects.get(pk=root.pk), scena["azienda"]) if a["slug"] == "spese")
        return [v["label"] for v in app["menu"]]
    monkeypatch.setattr(riaddebito, "disponibile", lambda: False)
    client.force_login(root)
    assert client.get("/spese/riaddebiti/").status_code == 404 and "Da riaddebitare" not in voci()
    monkeypatch.setattr(riaddebito, "disponibile", lambda: True)
    assert "Da riaddebitare" in voci()


def test_nuova_nota_spese_in_tasca_solo_a_chi_la_puo_creare(client, scena):
    """«Nuova nota spese» in «In tasca» compare a chi la pagina la apre: un dipendente attivo dell'azienda (o chi vede
    tutte le note). Chi ha il permesso ma nessuna scheda di dipendente attiva non la vede (prima: pagina 403)."""
    estraneo = User.objects.get(pk=scena["mario_u"].pk)
    client.force_login(estraneo)
    assert "Nuova nota spese" in client.get("/tasca/").content.decode()
    scena["mario"].attivo = False
    scena["mario"].save()
    assert client.get("/spese/note/nuovo/").status_code == 403
    assert "Nuova nota spese" not in client.get("/tasca/").content.decode()
    client.force_login(scena["hr_u"])                                 # «Responsabile»: scrive anche per gli altri
    assert "Nuova nota spese" in client.get("/tasca/").content.decode()
