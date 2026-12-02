"""FIN-24: spese riaddebitate al cliente con una fattura in bozza, ricevuta dalla fotocamera, rimborso abbinato al
movimento bancario che lo paga."""
from decimal import Decimal

import pytest
from django.apps import apps
from django.contrib.auth.models import Permission

from contatti.models import Contatto
from spese import flusso, riaddebito
from spese.models import NotaSpese, RigaSpesa
from spese.tests.test_spese import OGGI, _form, scena  # noqa: F401  (fixture)


def _approvata(s, cliente=None):
    s["vitto"].ricevuta_obbligatoria = False
    s["vitto"].save()
    nota = NotaSpese.objects.create(azienda=s["azienda"], dipendente=s["mario"], titolo="Cliente Rossi")
    RigaSpesa.objects.create(nota=nota, data=OGGI, categoria=s["vitto"], descrizione="Pranzo", importo=Decimal("40"), cliente=cliente)
    RigaSpesa.objects.create(nota=nota, data=OGGI, categoria=s["vitto"], descrizione="Cena interna", importo=Decimal("30"))
    flusso.invia(nota, s["mario_u"])
    flusso.decidi(nota, s["capo_u"], True)
    return NotaSpese.objects.get(pk=nota.pk)


def test_la_ricevuta_propone_la_fotocamera_e_il_cliente(client, scena):
    client.force_login(scena["mario_u"])
    html = client.get("/spese/note/nuovo/").content.decode()
    assert 'accept="image/*,application/pdf"' in html and 'name="righe0-0-cliente"' in html


@pytest.mark.skipif(not apps.is_installed("fatturazione"), reason="serve Fatturazione")
def test_riaddebito_in_fattura_e_ritorno_se_annullata(client, scena):
    from fatturazione.models import Fattura
    rossi = Contatto.objects.create(nome="Rossi Srl", **({"azienda": scena["azienda"]} if any(f.name == "azienda" for f in Contatto._meta.fields) else {}))
    nota = _approvata(scena, rossi)
    (riga,) = riaddebito.da_riaddebitare(scena["azienda"])
    assert riga.descrizione == "Pranzo"                                  # solo quella con il cliente
    scena["hr_u"].user_permissions.add(*Permission.objects.filter(content_type__app_label="fatturazione"))
    client.force_login(scena["hr_u"])
    pagina = client.get("/spese/riaddebiti/").content.decode()
    assert "Rossi Srl" in pagina and "Pranzo" in pagina and "Cena interna" not in pagina
    r = client.post("/spese/riaddebiti/", {"cliente": rossi.pk, "riga": [riga.pk]})
    f = Fattura.objects.get(cliente=rossi)
    assert r.url.endswith(f"/{f.pk}/") and f.stato == Fattura.BOZZA
    assert [(x.descrizione.startswith("Spesa del"), x.prezzo) for x in f.righe.all()] == [(True, Decimal("40.00"))]
    assert RigaSpesa.objects.get(pk=riga.pk).riaddebitata_in == f.pk and not riaddebito.da_riaddebitare(scena["azienda"])
    f.delete()                                                           # la fattura non c'è più: torna da riaddebitare
    assert RigaSpesa.objects.get(pk=riga.pk).riaddebitata_in is None


@pytest.mark.skipif(not apps.is_installed("banca"), reason="serve Banca")
def test_rimborso_abbinato_al_movimento(client, scena):
    from banca import abbina
    from banca.models import Conto, MovimentoBanca
    nota = _approvata(scena)
    conto = Conto.objects.create(azienda=scena["azienda"], nome="Principale", iban="IT60X0542811101000000123456")
    giusto = MovimentoBanca.objects.create(azienda=scena["azienda"], conto=conto, data=OGGI, importo=-nota.totale,
                                           descrizione="Bonifico rimborso Rossi", impronta="a")
    MovimentoBanca.objects.create(azienda=scena["azienda"], conto=conto, data=OGGI, importo=Decimal("-5"), impronta="b")  # troppo piccolo
    scena["hr_u"].user_permissions.add(*Permission.objects.filter(content_type__app_label="banca", codename__in=["view_movimentobanca", "add_abbinamento"]))
    client.force_login(scena["hr_u"])
    pagina = client.get(f"/spese/rimborso/{nota.pk}/").content.decode()
    assert "Bonifico rimborso Rossi" in pagina and "-5,00" not in pagina and "-5.00" not in pagina and "checked" in pagina
    client.post(f"/spese/rimborso/{nota.pk}/", {"movimento": giusto.pk, "data": ""})
    nota.refresh_from_db()
    giusto.refresh_from_db()
    assert nota.stato == NotaSpese.RIMBORSATA and nota.rimborsata_il == OGGI and giusto.stato == MovimentoBanca.ABBINATO
    assert riaddebito.pagamento_di(nota) == giusto
    assert "Rimborso pagato con il movimento" in client.get(f"/spese/note/{nota.pk}/").content.decode()
    abbina.annulla(abbina.abbinamenti_di(nota).get())                    # dalla banca si toglie l'abbinamento
    giusto.refresh_from_db()
    assert giusto.stato == MovimentoBanca.DA_ABBINARE


def test_il_movimento_lo_sceglie_chi_in_banca_puo_abbinare(client, scena):
    from banca.models import Conto, MovimentoBanca
    nota = _approvata(scena)
    conto = Conto.objects.create(azienda=scena["azienda"], nome="Principale", iban="IT60X0542811101000000123456")
    MovimentoBanca.objects.create(azienda=scena["azienda"], conto=conto, data=OGGI, importo=-nota.totale,
                                  descrizione="Bonifico rimborso Rossi", impronta="a")
    scena["hr_u"].user_permissions.add(Permission.objects.get(codename="view_movimentobanca"))   # vede, non abbina
    client.force_login(scena["hr_u"])
    assert "Bonifico rimborso Rossi" not in client.get(f"/spese/rimborso/{nota.pk}/").content.decode()


def _nella_azienda(scena, utente, *codici):
    utente.user_permissions.add(*Permission.objects.filter(codename__in=codici))
    utente.profilo.aziende.set([scena["azienda"]])
    utente.profilo.azienda_predefinita = scena["azienda"]
    utente.profilo.save()
    return type(utente).objects.get(pk=utente.pk)


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_segna_rimborsata_da_ada_non_dice_fatto_se_resta_la_pagina(scena):
    from ai import strumenti
    from ai.strumenti import scritture
    nota = _approvata(scena)
    hr = _nella_azienda(scena, scena["hr_u"], "view_movimentobanca")
    with pytest.raises(strumenti.ErroreStrumento, match="Rimborso di") as errore:
        scritture.esegui_bottone(strumenti.Contesto(utente=hr, azienda=scena["azienda"]), "spese.note", nota.pk, "rimborsa")
    assert f"/spese/rimborso/{nota.pk}/" in str(errore.value) and "Fatto" not in str(errore.value)
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.APPROVATA


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_segna_rimborsata_da_ada_senza_scelte_rimborsa(scena):
    from ai import strumenti
    from ai.strumenti import scritture
    nota = _approvata(scena)
    hr = _nella_azienda(scena, scena["hr_u"])                  # né banca né cassa: niente da scegliere
    esito = scritture.esegui_bottone(strumenti.Contesto(utente=hr, azienda=scena["azienda"]), "spese.note", nota.pk, "rimborsa")
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.RIMBORSATA and "rimborsata" in esito["esito"]


def test_segna_rimborsata_dall_api_non_dice_fatto_se_resta_la_pagina(client, scena):
    from core.models import TokenApi
    nota = _approvata(scena)
    hr = _nella_azienda(scena, scena["hr_u"], "view_movimentobanca")
    _, chiaro = TokenApi.genera(hr, "t")
    r = client.post(f"/api/v1/spese/note/{nota.pk}/azioni/rimborsa/", HTTP_AUTHORIZATION=f"Bearer {chiaro}")
    assert r.status_code == 409 and f"/spese/rimborso/{nota.pk}/" in r.json()["detail"]
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.APPROVATA


@pytest.mark.skipif(not apps.is_installed("cassa"), reason="serve Cassa")
def test_rimborso_in_contanti_anche_senza_banca(client, scena, monkeypatch):
    import datetime
    from cassa.models import Cassa, MovimentoCassa
    cassa = Cassa.objects.create(azienda=scena["azienda"], nome="Cassa sede", saldo_iniziale=Decimal("100.00"),
                                 dal=OGGI - datetime.timedelta(days=10), predefinita=True)
    nota = _approvata(scena)
    hr = _nella_azienda(scena, scena["hr_u"], "add_movimentocassa")             # senza i permessi di Banca
    client.force_login(hr)
    r = client.post(f"/spese/note/{nota.pk}/bottone/rimborsa/")
    assert r.status_code == 302 and r.url == f"/spese/rimborso/{nota.pk}/"
    assert NotaSpese.objects.get(pk=nota.pk).stato == NotaSpese.APPROVATA
    pagina = client.get(r.url).content.decode()
    assert "Pagata in contanti" in pagina and "Movimento bancario" not in pagina
    client.post(r.url, {"cassa": cassa.pk, "data": ""})
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.RIMBORSATA and MovimentoCassa.objects.get().importo == -nota.totale
    altra = _approvata(scena)                                    # senza l'app Banca, anche con i suoi permessi
    monkeypatch.setattr(riaddebito, "banca_disponibile", lambda: False)
    hr = _nella_azienda(scena, hr, "view_movimentobanca", "add_abbinamento")
    client.force_login(hr)
    assert client.post(f"/spese/note/{altra.pk}/bottone/rimborsa/").url == f"/spese/rimborso/{altra.pk}/"
    pagina = client.get(f"/spese/rimborso/{altra.pk}/").content.decode()
    assert "Pagata in contanti" in pagina and "Movimento bancario" not in pagina
