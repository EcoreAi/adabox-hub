from pathlib import Path

import pytest
from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import ValidationError
from django.core.management import call_command

import progetti
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi
from progetti.models import Compito, FaseCompito, Progetto

CARTELLA = Path(progetti.__file__).parent


@pytest.fixture
def scena(db):
    call_command("loaddata", str(CARTELLA / "data" / "fasi.json"), verbosity=0)
    crea_gruppi(manifest.leggi(CARTELLA))
    azienda = Azienda.objects.get(pk=1)
    utenti = {}
    for nome in ("capo", "membro", "esterno"):
        u = User.objects.create_user(nome, f"{nome}@example.com", "x")
        u.groups.add(Group.objects.get(name="Progetti / Utente"))
        utenti[nome] = User.objects.get(pk=u.pk)
    sito = Progetto.objects.create(azienda=azienda, nome="Sito", responsabile=utenti["capo"])
    sito.membri.add(utenti["membro"])
    segreto = Progetto.objects.create(azienda=azienda, nome="Segreto", responsabile=utenti["capo"])
    Compito.objects.create(azienda=azienda, progetto=sito, titolo="Home")
    Compito.objects.create(azienda=azienda, progetto=segreto, titolo="Riservato")
    return utenti, sito, segreto


def _titoli(client, url):
    return sorted(str(o) for o, _ in client.get(url).context["righe"])


def test_visibilita_progetti_e_compiti(client, scena):
    utenti, sito, segreto = scena
    client.force_login(utenti["membro"])
    assert _titoli(client, "/progetti/progetti/") == ["Sito"]
    assert _titoli(client, "/progetti/compiti/") == ["Home"]
    assert client.get(f"/progetti/progetti/{segreto.pk}/").status_code == 404
    client.force_login(utenti["esterno"])
    assert _titoli(client, "/progetti/progetti/") == [] and _titoli(client, "/progetti/compiti/") == []
    utenti["esterno"].user_permissions.add(Permission.objects.get(codename="vedi_tutti_progetti"))
    client.force_login(User.objects.get(pk=utenti["esterno"].pk))
    assert _titoli(client, "/progetti/progetti/") == ["Segreto", "Sito"]


def test_compito_assegnato_visibile_anche_fuori_progetto(client, scena):
    utenti, sito, segreto = scena
    riservato = Compito.objects.get(titolo="Riservato")
    riservato.assegnatari.add(utenti["esterno"])
    client.force_login(utenti["esterno"])
    assert _titoli(client, "/progetti/compiti/") == ["Riservato"]


def test_scelte_del_form_compito(client, scena):
    utenti, sito, segreto = scena
    client.force_login(utenti["membro"])
    form = client.get(f"/progetti/compiti/nuovo/?progetto={sito.pk}").context["form"]
    assert list(form.fields["progetto"].queryset) == [sito]
    r = client.post("/progetti/compiti/nuovo/", {"titolo": "Furbo", "progetto": segreto.pk, "fase": 1,
                                                 "priorita": "normale", "ore_previste": "0"})
    assert r.status_code == 200 and not Compito.objects.filter(titolo="Furbo").exists()


def test_padre_dello_stesso_progetto(scena):
    _, sito, segreto = scena
    altro = Compito.objects.get(titolo="Riservato")
    c = Compito(azienda=sito.azienda, progetto=sito, titolo="Figlio", padre=altro)
    with pytest.raises(ValidationError):
        c.full_clean()


def test_sezione_compiti_e_completa(client, scena):
    utenti, sito, _ = scena
    client.force_login(utenti["capo"])
    home = Compito.objects.get(titolo="Home")
    client.post(f"/progetti/compiti/{home.pk}/bottone/completa/")
    home.refresh_from_db()
    assert home.fase.chiusa
    html = client.get(f"/progetti/progetti/{sito.pk}/").content.decode()
    assert "Compiti (1)" in html and "Completati 1 su 1 · 100%" in html


def test_nuovo_progetto_codice_e_responsabile(client, scena):
    utenti, _, _ = scena
    capo = utenti["capo"]
    capo.user_permissions.add(Permission.objects.get(codename="add_progetto"))
    client.force_login(User.objects.get(pk=capo.pk))
    client.post("/progetti/progetti/nuovo/", {"nome": "Nuovo", "stato": "attivo"})
    p = Progetto.objects.get(nome="Nuovo")
    assert p.codice == "PRJ/0001" and p.responsabile == capo


def test_viste(client, scena):
    utenti, _, _ = scena
    client.force_login(utenti["membro"])
    for url in ("/progetti/compiti/kanban/", "/progetti/compiti/calendario/", "/progetti/compiti/grafico/",
                "/progetti/progetti/kanban/"):
        assert client.get(url).status_code == 200, url


def test_chi_e_assegnato_a_un_compito_di_un_altro_progetto_lo_porta_avanti(client, scena):
    """Una persona assegnata a un compito di un progetto di cui non è membro lo vedeva, ma «Salva» falliva: il
    «Progetto» del compito non era tra le scelte. Ora il form tiene il progetto del compito; i nuovi compiti restano
    nei progetti che vede."""
    utenti, sito, segreto = scena
    riservato = Compito.objects.get(titolo="Riservato")
    riservato.assegnatari.add(utenti["esterno"])
    client.force_login(utenti["esterno"])
    form = client.get(f"/progetti/compiti/{riservato.pk}/modifica/").context["form"]
    assert segreto in form.fields["progetto"].queryset
    r = client.post(f"/progetti/compiti/{riservato.pk}/modifica/", {
        "titolo": "Riservato", "progetto": segreto.pk, "fase": riservato.fase_id, "priorita": riservato.priorita,
        "assegnatari": [utenti["esterno"].pk], "descrizione": "fatto il primo pezzo", "ore_previste": "0"})
    assert r.status_code == 302
    riservato.refresh_from_db()
    assert riservato.descrizione == "fatto il primo pezzo"
    nuovo = client.get("/progetti/compiti/nuovo/").context["form"]
    assert segreto not in nuovo.fields["progetto"].queryset


def test_i_pulsanti_del_progetto_seguono_i_permessi(client, scena):
    """«Nuovo compito», «Nuovo sprint» e «Nuovo rilascio» comparivano anche a chi non può crearli (403); e un progetto
    nuovo non aveva la sezione «Pianificazione», quindi nemmeno la scorciatoia per il primo sprint."""
    from django.contrib.auth.models import Permission
    utenti, sito, segreto = scena
    lettore = User.objects.create_user("lettore", "l@example.com", "x")
    lettore.user_permissions.add(*Permission.objects.filter(content_type__app_label="progetti", codename__startswith="view_"))
    sito.membri.add(lettore)
    client.force_login(User.objects.get(pk=lettore.pk))
    html = client.get(f"/progetti/progetti/{sito.pk}/").content.decode()
    assert "Nuovo compito" not in html and "Nuovo sprint" not in html and "Nuovo rilascio" not in html
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    html = client.get(f"/progetti/progetti/{sito.pk}/").content.decode()
    assert "Pianificazione" in html and "Nuovo sprint" in html and "Nuovo compito" in html


def test_segna_come_completato_solo_sui_compiti_aperti(client, scena):
    """«Completato» compariva anche sui compiti già completati e si leggeva come uno stato, non come un'azione."""
    utenti, sito, segreto = scena
    home = Compito.objects.get(titolo="Home")
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert "Segna come completato" in client.get(f"/progetti/compiti/{home.pk}/").content.decode()
    client.post(f"/progetti/compiti/{home.pk}/bottone/completa/")
    home.refresh_from_db()
    assert home.fase.chiusa
    assert "Segna come completato" not in client.get(f"/progetti/compiti/{home.pk}/").content.decode()


def test_il_riepilogo_segnala_i_compiti_assegnati_da_poco_anche_se_creati_prima(scena):
    """«Compiti nuovi assegnati a te» contava i compiti creati dall'ultimo accesso: chi riceveva un compito creato
    tempo fa non lo sapeva mai, perché nessun altro avviso segnala le assegnazioni. Ora conta da quando il compito è
    assegnato alla persona."""
    import datetime

    from django.utils import timezone

    from core.viste.interroga import richiesta_di
    from progetti import riepilogo
    utenti, sito, segreto = scena
    home = Compito.objects.get(titolo="Home")
    Compito.objects.filter(pk=home.pk).update(creato=timezone.now() - datetime.timedelta(days=30))
    dal = timezone.now() - datetime.timedelta(hours=1)
    home.assegnatari.add(utenti["membro"])                         # assegnato adesso, creato un mese fa
    nuovi = riepilogo.voci(richiesta_di(utenti["membro"]), dal, timezone.localdate())[0]
    assert nuovi["numero"] == 1 and nuovi["dettagli"][0][0] == "Home"
    domani = riepilogo.voci(richiesta_di(utenti["membro"]), timezone.now() + datetime.timedelta(minutes=1),
                            timezone.localdate())[0]
    assert domani["numero"] == 0                                    # al prossimo accesso non è più una novità
    assert riepilogo.voci(richiesta_di(utenti["capo"]), dal, timezone.localdate())[0]["numero"] == 0


def test_il_form_del_compito_registra_da_quando_ognuno_e_assegnato(client, scena):
    """Dal form gli assegnatari si salvano come prima; chi c'era già tiene la sua data, chi arriva prende quella di
    oggi."""
    import datetime

    from django.utils import timezone

    from progetti.models import Assegnazione
    utenti, sito, segreto = scena
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    dati = {"titolo": "Menu", "progetto": sito.pk, "fase": 1, "priorita": "normale", "ore_previste": "0",
            "assegnatari": [utenti["membro"].pk]}
    assert client.post("/progetti/compiti/nuovo/", dati).status_code == 302
    menu = Compito.objects.get(titolo="Menu")
    prima = timezone.now() - datetime.timedelta(days=5)
    Assegnazione.objects.filter(compito=menu).update(dal=prima)
    dati["assegnatari"] = [utenti["membro"].pk, utenti["capo"].pk]
    assert client.post(f"/progetti/compiti/{menu.pk}/modifica/", dati).status_code == 302
    date = dict(Assegnazione.objects.filter(compito=menu).values_list("utente__username", "dal"))
    assert set(date) == {"membro", "capo"} and date["membro"] == prima
    assert date["capo"] > timezone.now() - datetime.timedelta(minutes=1)
    assert list(menu.assegnatari.order_by("username").values_list("username", flat=True)) == ["capo", "membro"]
