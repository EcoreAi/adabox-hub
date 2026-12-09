"""Wiki: permessi per spazio (aperto, solo membri, chi scrive), versioni e ripristino, [[Titolo]] e citazioni, albero."""
import pytest
from django.contrib.auth.models import Permission, User
from django.core.exceptions import ValidationError

from core.models import Azienda
from wiki import servizi
from wiki.models import MembroWiki, PaginaWiki, SpazioWiki


def _utente(nome):
    u = User.objects.create_user(nome, f"{nome}@x.it", "x")
    u.user_permissions.set(Permission.objects.filter(content_type__app_label="wiki", codename__in=[
        "view_spaziowiki", "view_paginawiki", "add_paginawiki", "change_paginawiki", "view_versionepagina"]))
    return User.objects.get(pk=u.pk)


@pytest.fixture
def s(db):
    azienda = Azienda.objects.get(pk=1)
    anna, luca = _utente("anna"), _utente("luca")
    procedure = SpazioWiki.objects.create(azienda=azienda, nome="Procedure")
    MembroWiki.objects.create(spazio=procedure, utente=anna, ruolo="scrive")
    hr = SpazioWiki.objects.create(azienda=azienda, nome="HR", aperto=False)
    MembroWiki.objects.create(spazio=hr, utente=anna, ruolo="legge")
    ferie = PaginaWiki.objects.create(azienda=azienda, spazio=procedure, titolo="Ferie", testo="Chiedi dal **profilo**. Vedi [[Rimborsi]].")
    riservata = PaginaWiki.objects.create(azienda=azienda, spazio=hr, titolo="Stipendi")
    return {"azienda": azienda, "anna": anna, "luca": luca, "procedure": procedure, "hr": hr, "ferie": ferie, "riservata": riservata}


def test_permessi(client, s):
    client.force_login(s["luca"])
    html = client.get("/wiki/pagine/").content.decode()
    assert "Ferie" in html and "Stipendi" not in html
    assert client.get(f"/wiki/pagine/{s['riservata'].pk}/").status_code == 404
    assert client.get(f"/wiki/pagine/{s['ferie'].pk}/modifica/").status_code == 403       # legge, non scrive
    client.force_login(s["anna"])
    assert client.get(f"/wiki/pagine/{s['riservata'].pk}/").status_code == 200
    assert client.get(f"/wiki/pagine/{s['riservata'].pk}/modifica/").status_code == 403    # membro che legge


def test_versioni_collegamenti_albero(client, s):
    client.force_login(s["anna"])
    p = s["ferie"]
    for testo in ("Prima stesura", "Seconda stesura"):
        client.post(f"/wiki/pagine/{p.pk}/modifica/", {"titolo": "Ferie", "spazio": s["procedure"].pk, "ordine": 10, "testo": testo, "padre": ""})
    assert list(p.versioni.values_list("numero", flat=True)) == [2, 1]
    client.post(f"/wiki/pagine/{p.pk}/versione/1/ripristina/")
    p.refresh_from_db()
    assert p.testo == "Prima stesura" and p.versioni.count() == 3
    rimborsi = PaginaWiki.objects.create(azienda=s["azienda"], spazio=s["procedure"], titolo="Rimborsi", padre=p)
    p.testo = "Vedi [[Rimborsi]] e [[Trasferte]]."
    p.save()
    html = str(servizi.rendi(p))
    assert f"/wiki/pagine/{rimborsi.pk}/" in html and "da scrivere" in html
    assert servizi.citata_da(rimborsi) == [p]
    assert "Pagine qui sotto" in client.get(f"/wiki/pagine/{p.pk}/").content.decode()
    p.padre = rimborsi
    with pytest.raises(ValidationError):
        p.full_clean()


def test_spostando_una_pagina_il_ramo_la_segue(client, s):
    qualita = SpazioWiki.objects.create(azienda=s["azienda"], nome="Qualità", aperto=False)
    MembroWiki.objects.create(spazio=qualita, utente=s["anna"], ruolo="scrive")
    manuale = PaginaWiki.objects.create(azienda=s["azienda"], spazio=s["procedure"], titolo="Manuale")
    capitolo = PaginaWiki.objects.create(azienda=s["azienda"], spazio=s["procedure"], titolo="Capitolo", padre=manuale)
    paragrafo = PaginaWiki.objects.create(azienda=s["azienda"], spazio=s["procedure"], titolo="Paragrafo", padre=capitolo)
    client.force_login(s["anna"])
    r = client.post(f"/wiki/pagine/{manuale.pk}/modifica/", {"titolo": "Manuale", "spazio": qualita.pk, "ordine": 10,
                                                             "testo": "", "padre": ""})
    assert r.status_code == 302
    for p in (manuale, capitolo, paragrafo):
        p.refresh_from_db()
        assert p.spazio == qualita
    assert [x.titolo for x in paragrafo.percorso()] == ["Manuale", "Capitolo"]
    client.force_login(s["luca"])                     # non è membro di «Qualità»: non legge più nessuna delle tre
    for p in (manuale, capitolo, paragrafo):
        assert client.get(f"/wiki/pagine/{p.pk}/").status_code == 404


def test_pagine_qui_sotto_e_percorso_solo_degli_spazi_che_si_leggono(client, s):
    """Pagine rimaste in uno spazio diverso da quello della madre (spostate prima che il ramo la seguisse)."""
    from wiki.views import PaginaWikiView
    licenziamento = PaginaWiki.objects.create(azienda=s["azienda"], spazio=s["hr"], titolo="Licenziamento di Rossi",
                                              padre=s["ferie"])
    pubblica = PaginaWiki.objects.create(azienda=s["azienda"], spazio=s["procedure"], titolo="Orari",
                                         padre=s["riservata"])
    client.force_login(s["luca"])
    html = client.get(f"/wiki/pagine/{s['ferie'].pk}/").content.decode()
    assert "Licenziamento di Rossi" not in html and "Pagine qui sotto" not in html
    assert pubblica.percorso() == [] and PaginaWikiView.conoscenza_percorso(None, pubblica) == ["Procedure", "Orari"]
    client.force_login(s["anna"])                     # legge «HR»
    assert "Licenziamento di Rossi" in client.get(f"/wiki/pagine/{s['ferie'].pk}/").content.decode()
    assert licenziamento.spazio == s["hr"]


def test_ripristina_chiede_il_permesso_di_modifica(client, s):
    """Con «Sola lettura» non si modifica dal form, e quindi nemmeno ripristinando una versione."""
    from pathlib import Path

    from django.contrib.auth.models import Group

    import wiki
    from core import ruoli
    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    m = manifest.leggi(Path(wiki.__file__).parent)
    crea_gruppi(m)
    lettore = User.objects.create_user("lettore", password="x")
    lettore.groups.set(Group.objects.filter(name__in=ruoli.gruppi_per_livello(m, ruoli.LETTURA)))
    MembroWiki.objects.create(spazio=s["procedure"], utente=lettore, ruolo="scrive")
    p = s["ferie"]
    for testo in ("Prima stesura", "Seconda stesura"):
        p.testo = testo
        p.save()
        servizi.salva_versione(p, s["anna"])
    client.force_login(lettore)
    assert client.get(f"/wiki/pagine/{p.pk}/modifica/").status_code == 403
    assert client.post(f"/wiki/pagine/{p.pk}/versione/1/ripristina/").status_code == 403
    p.refresh_from_db()
    assert p.testo == "Seconda stesura"
    html = client.get(f"/wiki/pagine/{p.pk}/").content.decode()
    assert "Seconda stesura" in html and "Ripristina" not in html and "Pagina qui sotto" not in html
    client.force_login(s["anna"])
    html = client.get(f"/wiki/pagine/{p.pk}/").content.decode()
    assert "Ripristina" in html and "Pagina qui sotto" in html


def test_l_aiuto_di_tutta_l_azienda_legge_usa_il_nome_del_ruolo():
    assert "«Legge e scrive»" in SpazioWiki._meta.get_field("aperto").help_text


def test_la_migrazione_toglie_la_madre_di_un_altro_spazio(s):
    """Le pagine rimaste in uno spazio con la madre in un altro (spostate prima che il ramo la seguisse) perdono
    «Sotto la pagina» e restano nel loro spazio; le altre non cambiano."""
    import importlib

    from django.apps import apps
    migrazione = importlib.import_module("wiki.migrations.0003_madre_nello_stesso_spazio")
    divisa = PaginaWiki.objects.create(azienda=s["azienda"], spazio=s["hr"], titolo="Licenziamento di Rossi",
                                       padre=s["ferie"])
    giusta = PaginaWiki.objects.create(azienda=s["azienda"], spazio=s["procedure"], titolo="Rimborsi", padre=s["ferie"])
    migrazione.madri_nello_stesso_spazio(apps, None)
    divisa.refresh_from_db()
    giusta.refresh_from_db()
    assert divisa.padre is None and divisa.spazio == s["hr"]
    assert giusta.padre == s["ferie"] and giusta.spazio == s["procedure"]
