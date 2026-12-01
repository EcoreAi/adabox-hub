"""Fatturazione a tappe e acconti a corpo, costi esterni dall'analitica, budget e portafoglio."""
import datetime
from decimal import Decimal as D

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from commesse import operazioni
from commesse.models import Condizioni, Tappa
from commesse.tests.test_commesse import scena  # noqa: F401
from fatturazione.models import Fattura


def test_acconti_a_corpo(scena):  # noqa: F811
    c = scena["condizioni"]
    c.tipo, c.importo_corpo = Condizioni.CORPO, D(10000)
    c.save()
    acconto = operazioni.fattura_corpo(scena["progetto"], D(3000))
    assert acconto.imponibile == D(3000) and acconto.righe.get().descrizione.startswith("Acconto")
    assert operazioni.residuo_corpo(scena["progetto"]) == D(7000)
    with pytest.raises(ValidationError, match="Restano da fatturare 7000"):
        operazioni.fattura_corpo(scena["progetto"], D(8000))
    saldo = operazioni.fattura_corpo(scena["progetto"])
    assert saldo.imponibile == D(7000) and saldo.righe.get().descrizione.startswith("Saldo")
    with pytest.raises(ValidationError, match="per intero"):
        operazioni.fattura_corpo(scena["progetto"])
    acconto.stato = Fattura.ANNULLATA
    acconto.save()
    assert operazioni.residuo_corpo(scena["progetto"]) == D(3000)


def test_tappe(client, scena):  # noqa: F811
    c = scena["condizioni"]
    c.tipo, c.importo_corpo = Condizioni.TAPPE, D(10000)
    c.save()
    analisi = Tappa.objects.create(condizioni=c, nome="Analisi", percentuale=D(30))
    rilascio = Tappa.objects.create(condizioni=c, nome="Rilascio", importo=D(7000))
    with pytest.raises(ValidationError):
        Tappa(condizioni=c, nome="Doppia", percentuale=D(10), importo=D(5)).full_clean()
    r = operazioni.redditivita(scena["progetto"])
    assert r["in_attesa"] == D(10000) and [t.nome for t in r["tappe"]] == ["Analisi", "Rilascio"]
    f = operazioni.completa_tappa(analisi)
    analisi.refresh_from_db()
    assert f.imponibile == D(3000) and analisi.fattura == f and analisi.completata_il == datetime.date.today()
    with pytest.raises(ValidationError, match="già"):
        operazioni.completa_tappa(analisi)
    Tappa.objects.create(condizioni=c, nome="Extra", importo=D(500))
    with pytest.raises(ValidationError, match="più del valore"):
        operazioni.completa_tappa(rilascio)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    html = client.get(f"/progetti/progetti/{scena['progetto'].pk}/").content.decode()
    assert "Completata: fattura" in html and "Analisi" in html


def test_costi_esterni_budget_e_portafoglio(client, scena):  # noqa: F811
    from analitica import fonti, operazioni as an
    from analitica.models import Asse, Budget, RigaBudget, Voce
    from contatti.models import Contatto
    from sdi.models import FatturaPassiva, RigaPassiva
    azienda, progetto = scena["azienda"], scena["progetto"]
    asse = Asse.objects.create(azienda=azienda, nome="Commessa")
    voce = Voce.objects.create(azienda=azienda, asse=asse, nome="Portale", progetto_id=progetto.pk)
    fornitore = Contatto.objects.create(azienda=azienda, nome="Studio grafico", fornitore=True)
    fp = FatturaPassiva.objects.create(azienda=azienda, fornitore=fornitore, numero="7", data=datetime.date.today(), totale=D(1220),
                                       imponibile=D(1000), imposta=D(220), stato=FatturaPassiva.REGISTRATA)
    riga = RigaPassiva.objects.create(fattura=fp, descrizione="Grafica", quantita=1, prezzo=1000, importo=D(1000), aliquota=22)
    an.imputa(azienda, fonti.per_chiave("passive"), [riga.pk], voce)
    r = operazioni.redditivita(progetto)
    assert r["esterni"] == D("1000.00") and r["margine"] == r["ricavi"] - r["costo"] - D(1000)
    b = Budget.objects.create(azienda=azienda, voce=voce, dal=datetime.date.today().replace(day=1), al=datetime.date.today().replace(day=28))
    RigaBudget.objects.create(budget=b, categoria="acquisti", importo=D(800))
    assert operazioni.redditivita(progetto)["budget"]["budget"] == b
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    html = client.get("/commesse/portafoglio/").content.decode()
    assert "Portale" in html and "Portafoglio progetti" in html


def test_una_fattura_in_bozza_non_fa_calare_i_ricavi(scena):  # noqa: F811
    """Le ore messe in una bozza uscivano da «da fatturare» ma non entravano nel fatturato, che conta le emesse: tra
    «Crea la fattura in bozza» ed «Emetti» ricavi e margine calavano, anche sotto zero. Lo stesso per una tappa."""
    from commesse.tests.test_commesse import _ore
    from fatturazione import operazioni as fatture
    _ore(scena, scena["anna"], 10)                                           # 10 h a 80 €/h
    assert operazioni.redditivita(scena["progetto"])["ricavi"] == D(800)
    bozza = operazioni.fattura_ore(scena["progetto"])
    r = operazioni.redditivita(scena["progetto"])
    assert r["ricavi"] == D(800) and r["fatturato"] == 0 and r["in_attesa"] == D(800)
    fatture.emetti(bozza)
    r = operazioni.redditivita(scena["progetto"])
    assert r["ricavi"] == D(800) and r["fatturato"] == D(800) and r["in_attesa"] == 0
    c = scena["condizioni"]
    c.tipo, c.importo_corpo = Condizioni.TAPPE, D(10000)
    c.save()
    analisi = Tappa.objects.create(condizioni=c, nome="Analisi", percentuale=D(30))
    Tappa.objects.create(condizioni=c, nome="Rilascio", percentuale=D(70))
    prima = operazioni.redditivita(scena["progetto"])["ricavi"]
    operazioni.completa_tappa(analisi)                                       # fattura in bozza
    assert operazioni.redditivita(scena["progetto"])["ricavi"] == prima


def test_a_corpo_i_ricavi_contano_anche_cio_che_resta_da_fatturare(client, scena):  # noqa: F811
    """A corpo i ricavi erano solo il fatturato, a tappe anche le tappe da fatturare: due progetti dello stesso valore
    appena partiti avevano uno il margine negativo e l'altro il valore intero. Ora a corpo conta anche il residuo."""
    c = scena["condizioni"]
    c.tipo, c.importo_corpo = Condizioni.CORPO, D(10000)
    c.save()
    r = operazioni.redditivita(scena["progetto"])
    assert r["ricavi"] == D(10000) and r["in_attesa"] == D(10000)
    operazioni.fattura_corpo(scena["progetto"], D(3000))                     # acconto, in bozza
    r = operazioni.redditivita(scena["progetto"])
    assert r["ricavi"] == D(10000) and r["in_attesa"] == D(10000)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    html = client.get(f"/progetti/progetti/{scena['progetto'].pk}/").content.decode()
    assert "Da fatturare 10000,00 €" in html and "(0 h)" not in html     # a corpo niente ore da fatturare


def test_niente_fatture_da_zero_o_negative(scena):  # noqa: F811
    """Una tappa in percentuale con «Importo a corpo» a 0 valeva 0 e «Completata: fattura» creava una fattura da 0 €;
    importi negativi passavano sia nelle tappe sia nell'importo a corpo."""
    c = scena["condizioni"]
    with pytest.raises(ValidationError):
        Tappa(condizioni=c, nome="Negativa", importo=D(-100)).full_clean()
    with pytest.raises(ValidationError):
        Tappa(condizioni=c, nome="Zero", importo=D(0)).full_clean()
    c.importo_corpo = D(-1)
    with pytest.raises(ValidationError):
        c.full_clean()
    c.tipo, c.importo_corpo = Condizioni.CORPO, D(0)
    with pytest.raises(ValidationError, match="valore del progetto"):
        c.full_clean()
    c.tipo = Condizioni.TAPPE
    c.save()
    zero = Tappa.objects.create(condizioni=c, nome="Analisi", percentuale=D(30))      # 30% di 0
    with pytest.raises(ValidationError, match="0"):
        operazioni.completa_tappa(zero)
    assert not Fattura.objects.exists()


def test_le_tappe_oltre_il_valore_si_fermano_quando_si_salvano(client, scena):  # noqa: F811
    """La somma delle tappe si controllava solo fatturando, e da lì bloccava ogni tappa: ora si controlla quando si
    salvano le condizioni."""
    c = scena["condizioni"]
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    dati = {"progetto": scena["progetto"].pk, "tipo": "tappe", "tariffa": "0", "importo_corpo": "10000",
            "righe0-TOTAL_FORMS": "0", "righe0-INITIAL_FORMS": "0",
            "righe1-TOTAL_FORMS": "2", "righe1-INITIAL_FORMS": "0",
            "righe1-0-nome": "Analisi", "righe1-0-percentuale": "60",
            "righe1-1-nome": "Rilascio", "righe1-1-importo": "5000"}
    r = client.post(f"/commesse/condizioni/{c.pk}/modifica/", dati)
    assert r.status_code == 200 and "più del valore del progetto" in r.content.decode()
    assert not Tappa.objects.exists()
    dati["righe1-1-importo"] = "4000"
    assert client.post(f"/commesse/condizioni/{c.pk}/modifica/", dati).status_code == 302
    assert Tappa.objects.count() == 2
