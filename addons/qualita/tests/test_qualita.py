from pathlib import Path

import pytest
from django.apps import apps
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.core.management import call_command

import progetti
import qualita
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi
from core.viste import registry
from progetti.models import Compito, FaseCompito, Progetto, Rilascio
from qualita.models import Ambiente, CasoTest, Collaudo, Esecuzione


@pytest.fixture
def scena(db):
    cartella = Path(progetti.__file__).parent
    call_command("loaddata", str(cartella / "data" / "fasi.json"), str(cartella / "data" / "tipi.json"), verbosity=0)
    for app in (progetti, qualita):
        crea_gruppi(manifest.leggi(Path(app.__file__).parent))
    azienda = Azienda.objects.get(pk=1)
    tester = User.objects.create_user("tina", "tina@example.com", "x")
    tester.groups.add(Group.objects.get(name="Qualità / Tester"), Group.objects.get(name="Progetti / Utente"))
    progetto = Progetto.objects.create(azienda=azienda, nome="Gestionale")
    progetto.membri.add(tester)
    rilascio = Rilascio.objects.create(azienda=azienda, progetto=progetto, versione="2.4.0")
    ambiente = Ambiente.objects.create(azienda=azienda, progetto=progetto, nome="Staging",
                                       url="https://staging.example.com", rilascio=rilascio)
    login = CasoTest.objects.create(azienda=azienda, progetto=progetto, area="Accesso", titolo="Login",
                                    passi="Apri la pagina\nInserisci le credenziali\nPremi Entra",
                                    atteso="Si apre la dashboard", priorita=CasoTest.ALTA)
    stampa = CasoTest.objects.create(azienda=azienda, progetto=progetto, area="Ordini", titolo="Stampa ordine",
                                     passi="Apri un ordine\nPremi Stampa", atteso="Si scarica il PDF")
    CasoTest.objects.create(azienda=azienda, progetto=progetto, titolo="Vecchio", passi="x", atteso="y", attivo=False)
    return {"azienda": azienda, "tester": User.objects.get(pk=tester.pk), "progetto": progetto,
            "rilascio": rilascio, "ambiente": ambiente, "login": login, "stampa": stampa}


def test_collaudo_nuovo_con_i_casi_attivi(scena):
    c = Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], nome="Collaudo 2.4.0",
                                rilascio=scena["rilascio"], ambiente=scena["ambiente"])
    assert c.esecuzioni.count() == 2 and c.esito() == "in corso"                     # il caso non attivo no
    nuovo = CasoTest.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], titolo="Logout",
                                    passi="Esci", atteso="Torni al login")
    assert c.aggiungi_casi() == 1 and c.aggiungi_casi() == 0
    assert c.esecuzioni.filter(caso=nuovo).exists()


def test_esecuzione_difetto_ed_esito(client, scena):
    c = Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], nome="Collaudo 2.4.0",
                                rilascio=scena["rilascio"], ambiente=scena["ambiente"])
    client.force_login(scena["tester"])
    pagina = client.get(f"/qualita/collaudi/{c.pk}/esegui/").content.decode()
    assert "Inserisci le credenziali" in pagina and "Si scarica il PDF" in pagina
    login = c.esecuzioni.get(caso=scena["login"])
    stampa = c.esecuzioni.get(caso=scena["stampa"])
    client.post(f"/qualita/collaudi/{c.pk}/esegui/", {"esecuzione": login.pk, "esito": "superato"})
    client.post(f"/qualita/collaudi/{c.pk}/esegui/", {"esecuzione": stampa.pk, "esito": "fallito",
                                                      "note": "Errore 500"})
    stampa.refresh_from_db()
    assert stampa.eseguito_da == scena["tester"] and c.esito() == "fallito"
    assert c.riepilogo()["percentuale"] == 100
    client.post(f"/qualita/collaudi/{c.pk}/esecuzione/{login.pk}/difetto/")
    assert not Compito.objects.exists()                                             # da un caso superato no
    client.post(f"/qualita/collaudi/{c.pk}/esecuzione/{stampa.pk}/difetto/")
    client.post(f"/qualita/collaudi/{c.pk}/esecuzione/{stampa.pk}/difetto/")
    difetto = Compito.objects.get()
    assert difetto.tipo.difetto and difetto.rilascio == scena["rilascio"] and difetto.progetto == scena["progetto"]
    assert "1. Apri un ordine" in difetto.descrizione and "Errore 500" in difetto.descrizione
    assert "Trovato dal collaudo" in client.get(f"/progetti/compiti/{difetto.pk}/").content.decode()
    html = client.get(f"/progetti/rilasci/{scena['rilascio'].pk}/").content.decode()
    assert "Collaudo 2.4.0" in html and "fallito" in html


def test_collaudo_concluso_non_si_modifica_e_altri_progetti_invisibili(client, scena):
    c = Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], nome="C1")
    root = User.objects.create_superuser("root", "r@example.com", "x")
    client.force_login(root)
    client.post(f"/qualita/collaudi/{c.pk}/bottone/concludi/")
    c.refresh_from_db()
    assert c.stato == Collaudo.CONCLUSO
    client.force_login(scena["tester"])
    e = c.esecuzioni.first()
    assert client.post(f"/qualita/collaudi/{c.pk}/esegui/", {"esecuzione": e.pk, "esito": "superato"}).status_code == 403
    segreto = Progetto.objects.create(azienda=scena["azienda"], nome="Segreto")
    altro = Collaudo.objects.create(azienda=scena["azienda"], progetto=segreto, nome="Riservato")
    assert client.get(f"/qualita/collaudi/{altro.pk}/esegui/").status_code == 404
    assert "Riservato" not in client.get("/qualita/collaudi/").content.decode()


def test_viste(client, scena):
    client.force_login(User.objects.create_superuser("root", "r@example.com", "x"))
    for url in ("/qualita/collaudi/", "/qualita/collaudi/kanban/", "/qualita/casi/", "/qualita/ambienti/",
                "/qualita/collaudi/nuovo/"):
        assert client.get(url).status_code == 200, url
    assert Esecuzione.objects.count() == 0


def _collaudo_con_esiti(scena, concluso=False):
    c = Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], nome="Collaudo 2.4.0")
    c.esecuzioni.filter(caso=scena["login"]).update(esito=Esecuzione.SUPERATO)
    c.esecuzioni.filter(caso=scena["stampa"]).update(esito=Esecuzione.SUPERATO)
    if concluso:
        Collaudo.objects.filter(pk=c.pk).update(stato=Collaudo.CONCLUSO)
        c.refresh_from_db()
    return c


def test_caso_usato_in_un_collaudo_non_si_elimina(client, scena):
    """Eliminare un caso portava via i suoi esiti da tutti i collaudi, anche conclusi: ora si toglie «attivo»."""
    from django.db.models import RestrictedError

    from core.models import TokenApi
    c = _collaudo_con_esiti(scena, concluso=True)
    assert c.esito() == "superato"
    root = User.objects.create_superuser("root", "r@example.com", "x")
    client.force_login(root)
    login = scena["login"]
    html = client.get(f"/qualita/casi/{login.pk}/").content.decode()
    assert "Questo caso non si elimina: è in 1 collaudo" in html and "togli la spunta ad «Attivo»" in html
    assert f"/qualita/casi/{login.pk}/elimina/" not in html
    assert client.get(f"/qualita/casi/{login.pk}/elimina/").status_code == 403
    assert client.post(f"/qualita/casi/{login.pk}/elimina/").status_code == 403
    _, token = TokenApi.genera(root, "t")
    assert client.delete(f"/api/v1/qualita/casi/{login.pk}/", HTTP_AUTHORIZATION=f"Bearer {token}").status_code == 403
    with pytest.raises(RestrictedError):                       # anche fuori dalle pagine: il database lo impedisce
        login.delete()
    assert CasoTest.objects.filter(pk=login.pk).exists() and c.esito() == "superato" and c.riepilogo()["totale"] == 2
    vecchio = CasoTest.objects.get(titolo="Vecchio")           # in nessun collaudo: si elimina
    assert "Questo caso non si elimina" not in client.get(f"/qualita/casi/{vecchio.pk}/").content.decode()
    assert client.post(f"/qualita/casi/{vecchio.pk}/elimina/").status_code == 302
    assert not CasoTest.objects.filter(pk=vecchio.pk).exists()


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_ada_non_elimina_un_caso_usato(scena):
    from ai import strumenti
    from ai.strumenti import scritture
    _collaudo_con_esiti(scena)
    contesto = strumenti.Contesto(utente=User.objects.create_superuser("root", "r@example.com", "x"),
                                  azienda=scena["azienda"])
    with pytest.raises(PermissionDenied):
        scritture.anteprima_elimina(contesto, "qualita.casi", scena["login"].pk)
    with pytest.raises(PermissionDenied):
        scritture.elimina_record(contesto, "qualita.casi", scena["login"].pk)
    assert CasoTest.objects.filter(pk=scena["login"].pk).exists()
    assert "si toglie «attivo»" in registry.per_modello(CasoTest).ai_descrizione


def test_eliminare_progetto_o_collaudo_porta_via_le_esecuzioni(client, scena):
    c = _collaudo_con_esiti(scena, concluso=True)
    root = User.objects.create_superuser("root", "r@example.com", "x")
    client.force_login(root)
    assert client.post(f"/qualita/collaudi/{c.pk}/elimina/").status_code == 302
    assert not Esecuzione.objects.exists() and CasoTest.objects.filter(pk=scena["login"].pk).exists()
    _collaudo_con_esiti(scena)
    assert client.post(f"/progetti/progetti/{scena['progetto'].pk}/elimina/").status_code == 302
    assert not Progetto.objects.filter(pk=scena["progetto"].pk).exists()
    assert not (Collaudo.objects.exists() or CasoTest.objects.exists() or Esecuzione.objects.exists())


def test_collaudo_concluso_non_si_modifica_piu(client, scena):
    from core.models import TokenApi
    c = _collaudo_con_esiti(scena, concluso=True)
    root = User.objects.create_superuser("root", "r@example.com", "x")
    client.force_login(root)
    assert f"/qualita/collaudi/{c.pk}/modifica/" not in client.get(f"/qualita/collaudi/{c.pk}/").content.decode()
    assert client.get(f"/qualita/collaudi/{c.pk}/modifica/").status_code == 403
    assert client.post(f"/qualita/collaudi/{c.pk}/modifica/", {"nome": "Rinominato", "progetto": scena["progetto"].pk}
                       ).status_code == 403
    assert client.post(f"/qualita/collaudi/{c.pk}/sposta/", {"valore": "aperto"}).status_code == 403
    _, token = TokenApi.genera(root, "t")
    r = client.patch(f"/api/v1/qualita/collaudi/{c.pk}/", '{"nome": "Rinominato"}', content_type="application/json",
                     HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 403
    c.refresh_from_db()
    assert c.nome == "Collaudo 2.4.0" and c.stato == Collaudo.CONCLUSO
    aperto = Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], nome="Aperto")
    assert client.post(f"/qualita/collaudi/{aperto.pk}/sposta/", {"valore": "concluso"}).status_code == 403
    assert client.post(f"/qualita/collaudi/{aperto.pk}/modifica/", {"nome": "Aperto 2", "progetto": scena["progetto"].pk}
                       ).status_code == 302


def test_progetto_del_collaudo_non_si_cambia_se_ha_esiti(client, scena):
    """Cambiando progetto le esecuzioni restavano sui casi del progetto di prima, visibili ai membri del nuovo."""
    c = Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], nome="Collaudo 2.4.0")
    altro = Progetto.objects.create(azienda=scena["azienda"], nome="Sito")
    nuovo_caso = CasoTest.objects.create(azienda=scena["azienda"], progetto=altro, titolo="Home", passi="Apri",
                                         atteso="Si vede")
    root = User.objects.create_superuser("root", "r@example.com", "x")
    client.force_login(root)
    c.esecuzioni.filter(caso=scena["login"]).update(note="Lento ad aprire")         # una nota conta come esito
    r = client.post(f"/qualita/collaudi/{c.pk}/modifica/", {"nome": c.nome, "progetto": altro.pk})
    assert r.status_code == 200 and "Il collaudo ha già degli esiti: il progetto non si cambia." in r.content.decode()
    c.refresh_from_db()
    assert c.progetto == scena["progetto"] and c.esecuzioni.count() == 2
    c.esecuzioni.update(note="")                                                     # senza esiti: si cambia
    assert client.post(f"/qualita/collaudi/{c.pk}/modifica/", {"nome": c.nome, "progetto": altro.pk}).status_code == 302
    c.refresh_from_db()
    assert c.progetto == altro and list(c.esecuzioni.values_list("caso", flat=True)) == [nuovo_caso.pk]
