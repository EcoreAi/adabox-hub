"""Piano delle rate (francese, italiano, preammortamento), rigenerazione che tiene le pagate, pagamento con chiusura,
annullamento, estinzione anticipata, abbinamento alla banca, pagine e riepilogo."""
import datetime
from decimal import Decimal

import pytest
from django.apps import apps
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from core.models import Azienda
from finanziamenti import piano
from finanziamenti.models import Finanziamento, RataFinanziamento


def _f(**k):
    dati = dict(azienda=Azienda.objects.get(pk=1), nome="Mutuo", capitale=Decimal("10000"), tasso=Decimal("6"), durata=12,
                periodicita=1, erogato_il=datetime.date(2026, 1, 15), prima_rata=datetime.date(2026, 2, 15))
    dati.update(k)
    f = Finanziamento.objects.create(**dati)
    piano.genera(f)
    return f


@pytest.mark.django_db
def test_francese_rata_costante():
    f = _f()
    rate = list(f.rate.order_by("numero"))
    assert len(rate) == 12 and rate[0].data == datetime.date(2026, 2, 15) and rate[-1].data == datetime.date(2027, 1, 15)
    assert rate[0].quota_interessi == Decimal("50.00")                       # 10.000 × 0,5%
    importi = {r.importo for r in rate[:-1]}
    assert importi == {Decimal("860.66")}                                     # rata costante
    assert sum(r.quota_capitale for r in rate) == Decimal("10000") and rate[-1].debito_residuo == 0


@pytest.mark.django_db
def test_italiano_e_preammortamento_e_tasso_zero():
    f = _f(ammortamento=Finanziamento.ITALIANO, durata=12, periodicita=3, preammortamento=1, spese_rata=Decimal("2"))
    rate = list(f.rate.order_by("numero"))
    assert len(rate) == 4 and rate[1].data == datetime.date(2026, 5, 15)
    assert rate[0].quota_capitale == 0 and rate[0].quota_interessi == Decimal("150.00") and rate[0].importo == Decimal("152.00")
    assert [r.quota_capitale for r in rate[1:]] == [Decimal("3333.33"), Decimal("3333.34"), Decimal("3333.33")]
    zero = _f(tasso=0, durata=3)
    assert [r.importo for r in zero.rate.order_by("numero")] == [Decimal("3333.33"), Decimal("3333.33"), Decimal("3333.34")]


@pytest.mark.django_db
def test_pagamento_rigenerazione_ed_estinzione():
    f = _f()
    prima, seconda = f.rate.order_by("numero")[:2]
    piano.paga(prima, datetime.date(2026, 2, 15))
    assert f.debito_residuo() == Decimal("10000") - prima.quota_capitale
    f.tasso = Decimal("3")
    f.save()
    assert piano.genera(f) == 11                                       # la pagata resta, le altre si ricalcolano
    assert f.rate.get(numero=1).pagata and f.rate.get(numero=2).quota_interessi < seconda.quota_interessi
    rata = piano.estingui(f, datetime.date(2026, 3, 17), Decimal("100"))
    assert f.rate.count() == 2 and rata.numero == 2 and rata.quota_capitale == f.debito_residuo()
    assert rata.quota_interessi > 0 and rata.spese == Decimal("100.00")
    piano.paga(rata, datetime.date(2026, 3, 17))
    f.refresh_from_db()
    assert f.stato == Finanziamento.ESTINTO and f.debito_residuo() == 0
    piano.annulla_pagamento(rata)
    f.refresh_from_db()
    assert f.stato == Finanziamento.ATTIVO
    with pytest.raises(Exception):
        piano.paga(f.rate.get(numero=1), datetime.date(2026, 4, 1))       # già pagata


@pytest.mark.django_db
def test_pagina_paga_con_la_banca_e_dettaglio(client):
    if not apps.is_installed("banca"):
        pytest.skip("Banca non installata")
    from banca.models import Conto, MovimentoBanca
    f = _f()
    rata = f.rate.get(numero=1)
    conto = Conto.objects.create(azienda=f.azienda, nome="Principale", iban="IT60X0542811101000000123456")
    m = MovimentoBanca.objects.create(azienda=f.azienda, conto=conto, data=datetime.date(2026, 2, 16), importo=-rata.importo,
                                      descrizione="Rata mutuo", impronta="x1")
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    r = client.get(f"/finanziamenti/rate/{rata.pk}/paga/")
    assert r.status_code == 200 and "Rata mutuo" in r.content.decode()
    r = client.post(f"/finanziamenti/rate/{rata.pk}/paga/", {"movimento": m.pk, "data": ""})
    rata.refresh_from_db()
    m.refresh_from_db()
    assert rata.pagata and rata.pagata_il == m.data and m.stato == MovimentoBanca.ABBINATO
    piano.annulla_pagamento(rata)
    m.refresh_from_db()
    assert m.stato != MovimentoBanca.ABBINATO
    for url in [f"/finanziamenti/finanziamenti/{f.pk}/", "/finanziamenti/rate/", "/finanziamenti/rate/calendario/",
                f"/finanziamenti/finanziamenti/{f.pk}/estingui/"]:
        assert client.get(url).status_code == 200, url


@pytest.mark.django_db
def test_nuovo_dal_form_genera_il_piano(client):
    from contatti.models import Contatto
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    banca = Contatto.objects.create(azienda=Azienda.objects.get(pk=1), nome="Banca", fornitore=True)
    r = client.post("/finanziamenti/finanziamenti/nuovo/", {
        "nome": "Chirografario", "tipo": "finanziamento", "ente": banca.pk, "capitale": "50000", "tasso": "4.5", "durata": "60",
        "periodicita": "3", "ammortamento": "francese", "erogato_il": "2026-11-01", "prima_rata": "2027-02-01",
        "preammortamento": "0", "spese_rata": "0"})
    assert r.status_code == 302, (r.context.get("form").errors if r.context and r.context.get("form") is not None else r.content.decode()[-3000:])
    f = Finanziamento.objects.get(nome="Chirografario")
    assert f.rate.count() == 20 and RataFinanziamento.objects.filter(azienda=f.azienda).count() == 20


def _con_permessi(nome, *codici):
    from django.contrib.auth.models import Permission
    u = User.objects.create_user(nome, f"{nome}@x.it", "x")
    for codice in codici:
        app, codename = codice.split(".")
        u.user_permissions.add(Permission.objects.get(content_type__app_label=app, codename=codename))
    return User.objects.get(pk=u.pk)


@pytest.mark.django_db
def test_abbinare_alla_banca_vuole_il_permesso_di_abbinare(client):
    """Chi paga le rate e vede i movimenti, ma in Banca non può abbinare, non sceglie il movimento e non toglie
    l'abbinamento fatto da altri annullando il pagamento."""
    if not apps.is_installed("banca"):
        pytest.skip("Banca non installata")
    from banca.models import Abbinamento, Conto, MovimentoBanca
    f = _f()
    prima, seconda = f.rate.get(numero=1), f.rate.get(numero=2)
    conto = Conto.objects.create(azienda=f.azienda, nome="Principale", iban="IT60X0542811101000000123456")
    m1 = MovimentoBanca.objects.create(azienda=f.azienda, conto=conto, data=datetime.date(2026, 2, 16),
                                       importo=-prima.importo, descrizione="Rata mutuo uno", impronta="y1")
    m2 = MovimentoBanca.objects.create(azienda=f.azienda, conto=conto, data=datetime.date(2026, 3, 16),
                                       importo=-seconda.importo, descrizione="Rata mutuo due", impronta="y2")
    piano.paga(prima, None, None, m1)                                   # abbinata da chi può
    u = _con_permessi("rate", "finanziamenti.view_ratafinanziamento", "finanziamenti.change_ratafinanziamento",
                      "finanziamenti.view_finanziamento", "banca.view_movimentobanca")
    u.profilo.aziende.set([f.azienda])
    client.force_login(u)
    assert "Rata mutuo due" not in client.get(f"/finanziamenti/rate/{seconda.pk}/paga/").content.decode()
    client.post(f"/finanziamenti/rate/{seconda.pk}/paga/", {"movimento": m2.pk, "data": "2026-03-16"})
    seconda.refresh_from_db()
    assert seconda.pagata and not Abbinamento.objects.filter(movimento=m2).exists()
    client.post(f"/finanziamenti/rate/{prima.pk}/bottone/annulla_pagamento/")
    prima.refresh_from_db()
    assert prima.pagata and Abbinamento.objects.filter(movimento=m1).exists()


@pytest.mark.django_db
def test_le_rate_si_pagano_in_ordine_e_l_estinzione_non_va_prima_dell_ultima_pagata():
    """Ricalcolo ed estinzione danno per scontato che le rate pagate siano le prime: saltarne una sparpagliava il suo
    capitale sulle altre e ne perdeva gli interessi. E un'estinzione non può cadere prima dell'ultima rata pagata."""
    f = _f()
    prima, seconda, terza = f.rate.order_by("numero")[:3]
    with pytest.raises(ValidationError):
        piano.paga(terza, datetime.date(2026, 4, 15))
    piano.paga(prima, datetime.date(2026, 2, 15))
    piano.paga(seconda, datetime.date(2026, 3, 15))
    with pytest.raises(ValidationError):
        piano.estingui(f, datetime.date(2026, 3, 1))                   # prima della rata pagata il 15/03
    with pytest.raises(ValidationError):
        piano.annulla_pagamento(prima)                                 # si riapre dall'ultima
    piano.annulla_pagamento(seconda)
    assert not f.rate.get(numero=2).pagata


@pytest.mark.django_db
def test_un_ricalcolo_non_cancella_la_rata_di_estinzione(client):
    """«Ricalcola il piano», o un cambio delle condizioni, toglievano la rata di estinzione non ancora pagata e
    rimettevano il piano di prima senza dirlo. Ora la rata di estinzione è segnata: finché c'è, il piano non si
    ricalcola e «Annulla l'estinzione» rimette il piano di prima."""
    f = _f()
    piano.paga(f.rate.get(numero=1), datetime.date(2026, 2, 15))
    rata = piano.estingui(f, datetime.date(2026, 3, 17))
    assert rata.estinzione
    with pytest.raises(ValidationError, match="Annulla l'estinzione"):
        piano.genera(f)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    pagina = client.get(f"/finanziamenti/finanziamenti/{f.pk}/").content.decode()
    assert "Annulla l&#x27;estinzione" in pagina or "Annulla l'estinzione" in pagina
    assert "Ricalcola il piano" not in pagina
    client.post(f"/finanziamenti/finanziamenti/{f.pk}/modifica/", {
        "nome": f.nome, "tipo": f.tipo, "capitale": "10000", "tasso": "2", "erogato_il": "2026-01-15", "durata": "12",
        "periodicita": "1", "ammortamento": f.ammortamento, "prima_rata": "2026-02-15", "preammortamento": "0",
        "spese_rata": "0"})
    f.refresh_from_db()
    assert f.tasso == Decimal("2")                                       # le condizioni si salvano…
    assert f.rate.filter(estinzione=True, pagata=False).count() == 1 and f.rate.count() == 2    # …l'estinzione resta
    client.post(f"/finanziamenti/finanziamenti/{f.pk}/bottone/annulla_estinzione/")
    assert not f.rate.filter(estinzione=True).exists() and f.rate.count() == f.numero_rate


@pytest.mark.django_db
def test_la_migrazione_ritrova_le_estinzioni_gia_create():
    """Le estinzioni create prima del campo si riconoscono: rata non pagata con debito residuo zero prima dell'ultima.
    Le rate normali, compresa l'ultima, restano rate normali."""
    import importlib

    from django.apps import apps as registro
    migrazione = importlib.import_module("finanziamenti.migrations.0002_rata_di_estinzione")
    con_estinzione, normale = _f(), _f(nome="Leasing")
    piano.paga(con_estinzione.rate.get(numero=1), datetime.date(2026, 2, 15))
    rata = piano.estingui(con_estinzione, datetime.date(2026, 3, 17))
    type(rata).objects.update(estinzione=False)                          # com'era prima della migrazione
    migrazione.segna_le_estinzioni(registro, None)
    rata.refresh_from_db()
    assert rata.estinzione and not normale.rate.filter(estinzione=True).exists()


@pytest.mark.django_db
def test_paga_ed_estinzione_dall_api_non_dicono_fatto(client):
    """«Paga» e «Estinzione anticipata» portano alla pagina dove si completano: la API rispondeva 302, come se la rata
    fosse pagata. Ora 409 con la pagina; il browser ci va come prima."""
    from core.models import TokenApi
    f = _f()
    rata = f.rate.order_by("numero").first()
    root = User.objects.create_superuser("root", "r@x.it", "x")
    root.profilo.aziende.set([f.azienda])
    _, chiaro = TokenApi.genera(root, "t")
    r = client.post(f"/api/v1/finanziamenti/rate/{rata.pk}/azioni/paga/", HTTP_AUTHORIZATION=f"Bearer {chiaro}")
    assert r.status_code == 409 and f"/finanziamenti/rate/{rata.pk}/paga/" in r.json()["detail"]
    assert f"«Rata 1 di {f}»" in r.json()["detail"]
    r = client.post(f"/api/v1/finanziamenti/finanziamenti/{f.pk}/azioni/estingui/",
                    HTTP_AUTHORIZATION=f"Bearer {chiaro}")
    assert r.status_code == 409 and f"/finanziamenti/finanziamenti/{f.pk}/estingui/" in r.json()["detail"]
    rata.refresh_from_db()
    assert not rata.pagata and not f.rate.filter(estinzione=True).exists()
    client.force_login(root)
    assert client.post(f"/finanziamenti/rate/{rata.pk}/bottone/paga/").url == f"/finanziamenti/rate/{rata.pk}/paga/"
