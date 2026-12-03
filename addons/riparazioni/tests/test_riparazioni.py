"""Garanzie e riparazioni: garanzia dal seriale consegnato, riparazione in garanzia senza preventivo né fattura,
riparazione a pagamento con preventivo, ricambi scaricati e fattura, verifica garanzia. «In garanzia» come lo lascia
il form, ricambi con seriali e lotti, scarico come la spedizione, ricambi bloccati dopo «Pronta» e «Riporta in
lavorazione», fattura annullata o eliminata, IVA della manodopera. Minori: garanzia alla data di ricevuta e ricalcolata,
seriale del prodotto scelto, preventivo e storico, tariffa di partenza, pagamento, menu, eliminazione, pulsanti doppi."""
import datetime
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.contrib.messages import ERROR, SUCCESS, get_messages
from django.core.exceptions import ValidationError

from core import parametri
from magazzino import lotti, operazioni
from magazzino.models import (Consegna, Lotto, Movimento, Ricevimento, RigaConsegna, RigaRicevimento, Tracciamento, Ubicazione,
                              giacenza)
from magazzino.tests.test_magazzino import scena  # noqa: F401
from prodotti.models import ComponenteKit, Prodotto
from riparazioni import servizi
from riparazioni.models import GaranziaProdotto, Riparazione, RigaRicambio


@pytest.fixture
def s(scena):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    Tracciamento.objects.create(prodotto=monitor, tipo=Tracciamento.SERIALE)
    GaranziaProdotto.objects.create(azienda=azienda, prodotto=monitor, mesi=24, mesi_fornitore=12)
    scheda = Prodotto.objects.create(azienda=azienda, nome="Scheda video", prezzo_vendita=Decimal("80"))
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=1, lotti="SN001")
    RigaRicevimento.objects.create(ricevimento=r, prodotto=scheda, quantita=5)
    operazioni.ricevi(r)
    c = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=c, prodotto=monitor, quantita=1, lotti="SN001")
    operazioni.spedisci(c)
    return {"azienda": azienda, "magazzino": magazzino, "cliente": cliente, "monitor": monitor, "scheda": scheda, "consegna": c}


def test_garanzia_dal_seriale(s):
    g = servizi.garanzia(s["azienda"], seriale="SN001")
    assert g["attiva"] and g["consegna"] == s["consegna"] and g["fino_al"].year == s["consegna"].data.year + 2
    assert servizi.garanzia(s["azienda"], seriale="NONC'E") is None


def test_in_garanzia(s):
    r = Riparazione.objects.create(azienda=s["azienda"], cliente=s["cliente"], prodotto=s["monitor"], seriale="SN001", difetto="Non si accende",
                                   magazzino=s["magazzino"], ore=Decimal(1), in_garanzia=True)
    servizi.accetta(r)
    assert r.numero.startswith("RIP/") and r.in_garanzia and r.recupero_fornitore and r.totale == 0
    servizi.preventivo(r)
    assert r.stato == "approvata"
    with pytest.raises(ValidationError):
        servizi.fattura(r)


def test_a_pagamento(client, s):
    r = Riparazione.objects.create(azienda=s["azienda"], cliente=s["cliente"], descrizione_bene="PC del cliente", difetto="Schermo nero",
                                   magazzino=s["magazzino"], ore=Decimal("1.5"), tariffa=Decimal(40))
    servizi.accetta(r)
    RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=1)
    assert not r.in_garanzia and r.totale == Decimal("140.00")
    servizi.preventivo(r)
    servizi.approva(r)
    servizi.avvia(r)
    servizi.pronta(r)
    assert giacenza(s["scheda"]) == 4
    f = servizi.fattura(r)
    assert f.imponibile == Decimal("140.00")
    servizi.riconsegna(r)
    assert r.stato == "riconsegnata"
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert "In garanzia" in client.get("/riparazioni/verifica/?seriale=SN001").content.decode()
    assert "Manodopera" in client.get(f"/riparazioni/riparazioni/{r.pk}/").content.decode()


# ---------- in garanzia: vale il form ----------

def _form_nuova(s, **campi):
    dati = {"cliente": s["cliente"].pk, "ricevuta_il": datetime.date.today().isoformat(), "prodotto": s["monitor"].pk, "seriale": "SN001",
            "difetto": "Schermo rotto: caduto", "magazzino": s["magazzino"].pk, "ore": "1", "tariffa": "40",
            "righe0-TOTAL_FORMS": "0", "righe0-INITIAL_FORMS": "0", "righe0-MIN_NUM_FORMS": "0", "righe0-MAX_NUM_FORMS": "1000"}
    dati.update(campi)
    return dati


def test_in_garanzia_vale_come_la_lascia_il_form(client, s):
    """La consegna propone «In garanzia» nel form; alla creazione vale la spunta del form, anche se la consegna dice
    altro (prima la consegna la sovrascriveva: una caduta diventava una riparazione gratuita)."""
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    proposta = client.get(f"/riparazioni/riparazioni/nuovo/?seriale=SN001&prodotto={s['monitor'].pk}&cliente={s['cliente'].pk}")
    assert proposta.context["form"].initial["in_garanzia"] is True
    vuota = client.get("/riparazioni/riparazioni/nuovo/")
    assert not vuota.context["form"].initial.get("in_garanzia")
    risposta = client.post("/riparazioni/riparazioni/nuovo/", _form_nuova(s))        # spunta tolta: la caduta non è coperta
    r = Riparazione.objects.get()
    assert risposta.status_code == 302 and not r.in_garanzia and not r.recupero_fornitore and r.totale == Decimal("40.00")
    assert r.garanzia_fino_al is not None and r.numero.startswith("RIP/")
    avvisi = [str(m) for m in get_messages(risposta.wsgi_request)]
    assert any("«In garanzia» non è spuntato" in a for a in avvisi)
    servizi.preventivo(r)
    assert r.stato == Riparazione.PREVENTIVO                                     # c'è un preventivo, poi la fattura
    client.post("/riparazioni/riparazioni/nuovo/", _form_nuova(s, in_garanzia="on", seriale="", prodotto=""))
    assert Riparazione.objects.filter(in_garanzia=True).count() == 1             # garanzia commerciale: resta


# ---------- ricambi con seriali e lotti ----------

def _ricevi(s, prodotto, quantita, lotti=""):
    r = Ricevimento.objects.create(azienda=s["azienda"], magazzino=s["magazzino"], fornitore=s["cliente"])
    RigaRicevimento.objects.create(ricevimento=r, prodotto=prodotto, quantita=quantita, lotti=lotti, costo=Decimal("10"))
    operazioni.ricevi(r)


def _in_lavorazione(s, **campi):
    r = Riparazione.objects.create(azienda=s["azienda"], cliente=s["cliente"], descrizione_bene="PC del cliente", difetto="Non parte",
                                   magazzino=s["magazzino"], ore=Decimal(1), **campi)
    servizi.accetta(r)
    servizi.preventivo(r)
    servizi.approva(r)
    servizi.avvia(r)
    return r


def test_ricambio_seguito_per_numero_di_serie(client, s):
    """Sulla riga del ricambio si scrive quale seriale esce: «Pronta» lo scarica. Senza, l'errore arriva come errore e
    dice di scriverlo (prima la riga non aveva dove scriverlo e la riparazione restava bloccata)."""
    alimentatore = Prodotto.objects.create(azienda=s["azienda"], nome="Alimentatore", prezzo_vendita=Decimal("30"))
    Tracciamento.objects.create(prodotto=alimentatore, tipo=Tracciamento.SERIALE)
    _ricevi(s, alimentatore, 2, "AL-1, AL-2")
    r = _in_lavorazione(s)
    riga = RigaRicambio.objects.create(riparazione=r, prodotto=alimentatore, quantita=1)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    risposta = client.post(f"/riparazioni/riparazioni/{r.pk}/bottone/pronta/")
    esiti = [(m.level, str(m)) for m in get_messages(risposta.wsgi_request)]
    assert [livello for livello, _ in esiti] == [ERROR] and "scrivi sulla riga quali escono" in esiti[0][1]
    r.refresh_from_db()
    assert r.stato == Riparazione.LAVORAZIONE
    modifica = client.get(f"/riparazioni/riparazioni/{r.pk}/modifica/").content.decode()
    assert "Lotti o seriali" in modifica and "SN001 oppure L24A:2" in modifica
    riga.lotti = "AL-1, AL-2"                                     # due seriali per una riga da 1: il form lo dice
    with pytest.raises(ValidationError) as errore:
        riga.full_clean()
    assert "lotti" in errore.value.message_dict
    riga.lotti = "AL-2"
    riga.full_clean()
    riga.save()
    risposta = client.post(f"/riparazioni/riparazioni/{r.pk}/bottone/pronta/")
    assert [m.level for m in get_messages(risposta.wsgi_request)] == [SUCCESS]
    r.refresh_from_db()
    assert r.stato == Riparazione.PRONTA
    assert lotti.saldo(Lotto.objects.get(codice="AL-2")) == 0 and lotti.saldo(Lotto.objects.get(codice="AL-1")) == 1


def test_ricambio_a_lotti_scritti_sulla_riga(s):
    """Un ricambio a lotti esce dai lotti scritti sulla riga, anche quando quelli non scaduti non bastano."""
    pasta = Prodotto.objects.create(azienda=s["azienda"], nome="Pasta termica", prezzo_vendita=Decimal("5"))
    Tracciamento.objects.create(prodotto=pasta, tipo=Tracciamento.LOTTO, scadenza=True)
    _ricevi(s, pasta, 3, "VECCHIO")
    Lotto.objects.filter(codice="VECCHIO").update(scadenza=datetime.date.today() - datetime.timedelta(days=1))
    r = _in_lavorazione(s)
    riga = RigaRicambio.objects.create(riparazione=r, prodotto=pasta, quantita=2)
    with pytest.raises(ValidationError, match="scrivi i lotti sulla riga"):
        servizi.pronta(r)
    riga.lotti = "VECCHIO"
    riga.save()
    servizi.pronta(r)
    assert lotti.saldo(Lotto.objects.get(codice="VECCHIO")) == 1


# ---------- scarico come la spedizione ----------

def test_pronta_rispetta_le_giacenze_negative_spente(s):
    parametri.scrivi("magazzino.giacenza_negativa", False, s["azienda"])
    r = _in_lavorazione(s)
    RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=6)            # ce ne sono 5
    with pytest.raises(ValidationError, match="Merce insufficiente: Scheda video"):
        servizi.pronta(r)
    r.refresh_from_db()
    assert r.stato == Riparazione.LAVORAZIONE and giacenza(s["scheda"]) == 5


def test_pronta_non_prende_la_merce_in_quarantena(s):
    parametri.scrivi("magazzino.giacenza_negativa", False, s["azienda"])
    ventola = Prodotto.objects.create(azienda=s["azienda"], nome="Ventola", prezzo_vendita=Decimal("12"))
    quarantena = Ubicazione.objects.create(magazzino=s["magazzino"], codice="Q", quarantena=True)
    Movimento.objects.create(azienda=s["azienda"], prodotto=ventola, magazzino=s["magazzino"], ubicazione=quarantena, quantita=4,
                             tipo=Movimento.CARICO)
    r = _in_lavorazione(s)
    RigaRicambio.objects.create(riparazione=r, prodotto=ventola, quantita=1)
    with pytest.raises(ValidationError, match="Merce insufficiente: Ventola"):
        servizi.pronta(r)
    assert giacenza(ventola) == 4


def test_pronta_scarica_i_componenti_del_kit(s):
    cavo = Prodotto.objects.create(azienda=s["azienda"], nome="Cavo SATA")
    kit = Prodotto.objects.create(azienda=s["azienda"], nome="Kit disco", kit=True, prezzo_vendita=Decimal("60"))
    ComponenteKit.objects.create(kit=kit, componente=s["scheda"], quantita=1)
    ComponenteKit.objects.create(kit=kit, componente=cavo, quantita=2)
    _ricevi(s, cavo, 10)
    r = _in_lavorazione(s)
    RigaRicambio.objects.create(riparazione=r, prodotto=kit, quantita=1)
    servizi.pronta(r)
    assert giacenza(s["scheda"]) == 4 and giacenza(cavo) == 8 and not Movimento.objects.filter(prodotto=kit).exists()
    assert "kit Kit disco" in Movimento.objects.get(prodotto=cavo, tipo=Movimento.SCARICO).causale


# ---------- dopo «Pronta» i ricambi si leggono soltanto ----------

def _dati_modifica(r, **campi):
    dati = {"cliente": r.cliente_id, "ricevuta_il": r.ricevuta_il.isoformat(), "prodotto": "", "seriale": "",
            "descrizione_bene": r.descrizione_bene, "difetto": r.difetto, "accessori": "", "tecnico": "", "magazzino": r.magazzino_id,
            "ore": str(r.ore), "tariffa": str(r.tariffa), "diagnosi": "Cambiata la scheda"}
    dati.update(campi)
    return dati


def test_ricambi_bloccati_dopo_pronta_e_riporta_in_lavorazione(client, s):
    """Dopo «Pronta» i ricambi non si cambiano (form, codice, importazione): si riporta la riparazione in lavorazione,
    i ricambi scaricati rientrano con un carico e al nuovo «Pronta» escono di nuovo. Prima una riga aggiunta dopo
    «Pronta» andava in fattura senza uscire dal magazzino."""
    r = _in_lavorazione(s)
    riga = RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=1)
    servizi.pronta(r)
    assert giacenza(s["scheda"]) == 4
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert "righe0-TOTAL_FORMS" not in client.get(f"/riparazioni/riparazioni/{r.pk}/modifica/").content.decode()
    risposta = client.post(f"/riparazioni/riparazioni/{r.pk}/modifica/", _dati_modifica(r, **{
        "righe0-TOTAL_FORMS": "2", "righe0-INITIAL_FORMS": "1", "righe0-MIN_NUM_FORMS": "0", "righe0-MAX_NUM_FORMS": "1000",
        "righe0-0-id": riga.pk, "righe0-0-riparazione": r.pk, "righe0-0-prodotto": s["scheda"].pk, "righe0-0-quantita": "1",
        "righe0-0-DELETE": "on", "righe0-1-riparazione": r.pk, "righe0-1-prodotto": s["scheda"].pk, "righe0-1-quantita": "3"}))
    assert risposta.status_code == 302
    assert list(r.righe.values_list("quantita", flat=True)) == [1]                  # le righe del form non contano
    with pytest.raises(ValidationError, match="Riporta in lavorazione"):
        RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=2)
    with pytest.raises(ValidationError):
        riga.delete()
    assert "riapri" in [n for n, _, _ in client.get(f"/riparazioni/riparazioni/{r.pk}/").context["bottoni"]]
    risposta = client.post(f"/riparazioni/riparazioni/{r.pk}/bottone/riapri/")
    assert [m.level for m in get_messages(risposta.wsgi_request)] == [SUCCESS]
    r.refresh_from_db()
    assert r.stato == Riparazione.LAVORAZIONE and giacenza(s["scheda"]) == 5
    scarico, rientro = Movimento.objects.filter(causale__contains=r.numero).order_by("pk")
    assert scarico.quantita == -1 and rientro.quantita == 1 and rientro.tipo == Movimento.CARICO
    assert rientro.causale == f"Rientro dei ricambi di {r.numero}" and rientro.costo_unitario == scarico.costo_unitario
    RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=2)
    servizi.pronta(r)
    assert giacenza(s["scheda"]) == 2                                                # 1 + 2 ricambi usciti
    f = servizi.fattura(r)
    assert f.righe.filter(prodotto=s["scheda"]).count() == 2
    with pytest.raises(ValidationError, match="fatturata"):
        servizi.riapri(r)                                                            # c'è la fattura in bozza
    f.stato = f.ANNULLATA
    f.save(update_fields=["stato"])
    servizi.riapri(r)
    assert giacenza(s["scheda"]) == 5
    servizi.pronta(r)
    servizi.riconsegna(r)
    with pytest.raises(ValidationError):
        servizi.riapri(r)                                                            # riconsegnata: no


# ---------- la fattura annullata o eliminata ----------

def test_crea_la_fattura_torna_se_la_fattura_e_annullata_o_eliminata(client, s):
    r = _in_lavorazione(s)
    servizi.pronta(r)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))

    def pulsanti():
        risposta = client.get(f"/riparazioni/riparazioni/{r.pk}/")
        return [n for n, _, _ in risposta.context["bottoni"]], risposta.content.decode()

    f = servizi.fattura(r)
    nomi, pagina = pulsanti()
    assert "fattura" not in nomi and f"/fatturazione/fatture/{f.pk}/" in pagina
    f.stato = f.ANNULLATA
    f.save(update_fields=["stato"])
    nomi, pagina = pulsanti()
    assert "fattura" in nomi and "(annullata)" in pagina
    risposta = client.post(f"/riparazioni/riparazioni/{r.pk}/bottone/fattura/")
    r.refresh_from_db()
    nuova = r.fattura_collegata
    assert nuova != f and risposta["Location"] == f"/fatturazione/fatture/{nuova.pk}/"
    nuova.delete()                                                                  # la bozza si elimina
    r.refresh_from_db()
    nomi, pagina = pulsanti()
    assert "fattura" in nomi and "Fattura della riparazione" not in pagina


# ---------- IVA della manodopera ----------

def test_la_manodopera_prende_l_aliquota_del_cliente(s):
    from fatturazione import hooks as fatturazione_hooks
    from fatturazione.models import DichiarazioneIntento
    fatturazione_hooks.posizioni_predefinite()
    from contatti.models import Contatto
    tedesco = Contatto.objects.create(azienda=s["azienda"], nome="GmbH", cliente=True, nazione="DE", partita_iva="DE123456789")
    r = _in_lavorazione(s)
    r.cliente = tedesco
    r.save(update_fields=["cliente"])
    RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=1)
    servizi.pronta(r)
    f = servizi.fattura(r)
    assert f.righe.get(prodotto=s["scheda"]).aliquota.natura == "N3.2"
    assert f.righe.get(prodotto__isnull=True).aliquota.natura == "N2.1"               # servizio a un'impresa UE
    oggi = datetime.date.today()
    DichiarazioneIntento.objects.create(azienda=s["azienda"], cliente=s["cliente"], protocollo="24123456789012345-000001",
                                        data_protocollo=oggi, dal=oggi.replace(month=1, day=1), al=oggi.replace(month=12, day=31),
                                        plafond=Decimal("5000"))
    altra = _in_lavorazione(s)
    servizi.pronta(altra)
    assert servizi.fattura(altra).righe.get().aliquota.natura == "N3.5"


# ---------- minori: garanzia alla data di ricevuta, ricalcolata quando cambiano i dati ----------

def _consegnato_il(s, giorni_fa):
    Consegna.objects.filter(pk=s["consegna"].pk).update(data=datetime.date.today() - datetime.timedelta(days=giorni_fa))


def test_garanzia_alla_data_di_ricevuta_non_a_oggi(s):
    """Una riparazione registrata in ritardo: la garanzia si valuta al giorno in cui il bene è arrivato («Ricevuta il»),
    non a oggi. Prima, con la garanzia scaduta nel frattempo, risultava fuori garanzia e senza recupero dal fornitore."""
    GaranziaProdotto.objects.filter(prodotto=s["monitor"]).update(mesi=24, mesi_fornitore=24)
    _consegnato_il(s, 800)                                                   # 24 mesi sono scaduti da circa 70 giorni
    ricevuta = datetime.date.today() - datetime.timedelta(days=100)          # ancora coperta il giorno dell'arrivo
    assert servizi.garanzia(s["azienda"], seriale="SN001")["attiva"] is False
    assert servizi.garanzia(s["azienda"], seriale="SN001", al=ricevuta)["attiva"] is True
    r = Riparazione.objects.create(azienda=s["azienda"], cliente=s["cliente"], prodotto=s["monitor"], seriale="SN001",
                                   difetto="Non si accende", magazzino=s["magazzino"], ricevuta_il=ricevuta, in_garanzia=True)
    servizi.accetta(r)
    r.refresh_from_db()
    assert r.garanzia_fino_al is not None and r.recupero_fornitore


def test_garanzia_ricalcolata_quando_cambiano_prodotto_e_numero_di_serie(client, s):
    """Correggendo prodotto e numero di serie, «Garanzia fino al» e il recupero dal fornitore seguono la consegna nuova
    (prima restavano quelli calcolati alla creazione) e, se la consegna dice altro, compare l'avviso. «In garanzia»
    resta come lo lascia chi modifica."""
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    client.post("/riparazioni/riparazioni/nuovo/", _form_nuova(s, prodotto="", seriale="", descrizione_bene="Monitor"))
    r = Riparazione.objects.get()
    assert r.garanzia_fino_al is None and not r.in_garanzia
    dati = _dati_modifica(r, prodotto=s["monitor"].pk, seriale="SN001", **{
        "righe0-TOTAL_FORMS": "0", "righe0-INITIAL_FORMS": "0", "righe0-MIN_NUM_FORMS": "0", "righe0-MAX_NUM_FORMS": "1000"})
    risposta = client.post(f"/riparazioni/riparazioni/{r.pk}/modifica/", dati)
    assert risposta.status_code == 302
    r.refresh_from_db()
    assert r.garanzia_fino_al == s["consegna"].data.replace(year=s["consegna"].data.year + 2) and not r.in_garanzia
    assert any("«In garanzia» non è spuntato" in str(m) for m in get_messages(risposta.wsgi_request))
    dati["in_garanzia"] = "on"                                               # solo «In garanzia»: il recupero lo segue
    client.post(f"/riparazioni/riparazioni/{r.pk}/modifica/", dati)
    r.refresh_from_db()
    assert r.in_garanzia and r.recupero_fornitore


# ---------- minori: il seriale del prodotto scelto, e senza seriale noto le consegne del prodotto al cliente ----------

def test_seriale_uguale_su_due_prodotti_e_seriale_sconosciuto(s):
    """Lo stesso codice è il seriale di due prodotti: conta quello del prodotto scelto, con i suoi termini (prima il
    lotto si prendeva a caso tra i due). Un seriale che il magazzino non conosce ripiega sull'ultima consegna del
    prodotto al cliente (prima: nessuna garanzia)."""
    from contatti.models import Contatto
    tablet = Prodotto.objects.create(azienda=s["azienda"], nome="Alfa tablet", prezzo_vendita=Decimal("300"))
    Tracciamento.objects.create(prodotto=tablet, tipo=Tracciamento.SERIALE)
    GaranziaProdotto.objects.create(azienda=s["azienda"], prodotto=tablet, mesi=6)
    _ricevi(s, tablet, 1, "SN001")
    bianchi = Contatto.objects.create(azienda=s["azienda"], nome="Bianchi Snc", cliente=True)
    c = Consegna.objects.create(azienda=s["azienda"], magazzino=s["magazzino"], cliente=bianchi)
    RigaConsegna.objects.create(consegna=c, prodotto=tablet, quantita=1, lotti="SN001")
    operazioni.spedisci(c)
    del_monitor = servizi.garanzia(s["azienda"], s["monitor"], "SN001", s["cliente"])
    del_tablet = servizi.garanzia(s["azienda"], tablet, "SN001", bianchi)
    assert del_monitor["prodotto"] == s["monitor"] and del_monitor["consegna"] == s["consegna"]
    assert del_monitor["fino_al"] == s["consegna"].data.replace(year=s["consegna"].data.year + 2)
    assert del_tablet["prodotto"] == tablet and del_tablet["consegna"] == c
    assert servizi.garanzia(s["azienda"], seriale="SN001")["consegna"] == c       # senza prodotto: la consegna più recente
    ripiego = servizi.garanzia(s["azienda"], s["monitor"], "NON-REGISTRATO", s["cliente"])
    assert ripiego is not None and ripiego["consegna"] == s["consegna"]
    assert servizi.garanzia(s["azienda"], s["monitor"], "NON-REGISTRATO", bianchi) is None     # non l'ha avuto lui
    assert servizi.garanzia(s["azienda"], seriale="NON-REGISTRATO") is None


# ---------- minori: «Preventivo» onesto e i cambi dopo l'approvazione nello storico ----------

def test_preventivo_non_dice_comunicato_e_i_cambi_dopo_restano_nello_storico(client, s):
    """La nota di «Preventivo» non dice più «comunicato al cliente» (AdaBox non manda nulla) e l'importo approvato resta
    nella nota. Ore, tariffa e ricambi cambiati dopo finiscono nei messaggi della scheda, con «Al cliente» di prima e di
    adesso: prima la tariffa e i ricambi cambiavano senza traccia."""
    from core.models import Messaggio
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    r = Riparazione.objects.create(azienda=s["azienda"], cliente=s["cliente"], descrizione_bene="PC", difetto="Schermo nero",
                                   magazzino=s["magazzino"], ore=Decimal("1.5"), tariffa=Decimal(40))
    servizi.accetta(r)
    riga = RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=1)
    risposta = client.post(f"/riparazioni/riparazioni/{r.pk}/bottone/preventivo/")
    conferma = [str(m) for m in get_messages(risposta.wsgi_request)]
    assert conferma == ["Preventivo di 140.00 € registrato: AdaBox non lo manda, comunicalo tu al cliente."]
    r.refresh_from_db()
    servizi.approva(r)
    note = list(Messaggio.objects.filter(object_id=r.pk, tipo="nota").order_by("pk").values_list("corpo", flat=True))
    assert not any("comunicato al cliente" in n for n in note)
    assert note[0].startswith("Preventivo di 140.00 € senza IVA") and note[1] == "Il cliente approva il preventivo: 140.00 € senza IVA."
    r.refresh_from_db()
    client.post(f"/riparazioni/riparazioni/{r.pk}/modifica/", _dati_modifica(r, tariffa="50", **{
        "righe0-TOTAL_FORMS": "1", "righe0-INITIAL_FORMS": "1", "righe0-MIN_NUM_FORMS": "0", "righe0-MAX_NUM_FORMS": "1000",
        "righe0-0-id": riga.pk, "righe0-0-riparazione": r.pk, "righe0-0-prodotto": s["scheda"].pk, "righe0-0-quantita": "2"}))
    tracciati = [c for m in Messaggio.objects.filter(object_id=r.pk, tipo="tracciamento") for c in m.modifiche]
    cambi = {c["label"]: (c["prima"], c["dopo"]) for c in tracciati}
    assert cambi["Tariffa oraria (€)"] == ("40.00", "50.00")
    assert cambi["Ricambi"] == ("Scheda video × 1", "Scheda video × 2")
    assert cambi["Al cliente"] == ("140.00 €", "235.00 €")
    client.post(f"/riparazioni/riparazioni/{r.pk}/modifica/", _dati_modifica(r, tariffa="50.0", ore="1.50", **{
        "righe0-TOTAL_FORMS": "0", "righe0-INITIAL_FORMS": "0", "righe0-MIN_NUM_FORMS": "0", "righe0-MAX_NUM_FORMS": "1000"}))
    assert Messaggio.objects.filter(object_id=r.pk, tipo="tracciamento").count() == 2     # 50 e 50.00: nessun cambio


# ---------- minori: la tariffa di partenza è un'impostazione dell'azienda ----------

def test_tariffa_di_partenza_dalle_impostazioni(client, s):
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert client.get("/riparazioni/riparazioni/nuovo/").context["form"].initial["tariffa"] == Decimal("40")
    parametri.scrivi("riparazioni.tariffa_oraria", Decimal("55"), s["azienda"])
    form = client.get("/riparazioni/riparazioni/nuovo/").context["form"]
    assert form.initial["tariffa"] == Decimal("55") and 'value="55"' in str(form["tariffa"])
    r = _in_lavorazione(s)
    assert client.get(f"/riparazioni/riparazioni/{r.pk}/modifica/").context["form"]["tariffa"].value() == Decimal("40.00")


# ---------- minori: il «Pagamento» della fattura ----------

def test_la_fattura_prende_il_pagamento_dell_ultima_fattura_del_cliente(s):
    from fatturazione.models import Fattura
    from fiscale.models import TerminePagamento
    trenta = TerminePagamento.objects.create(nome="Prova riparazioni 45 giorni", rate=[{"giorni": 45, "percentuale": 100}])
    r = _in_lavorazione(s)
    servizi.pronta(r)
    senza = servizi.fattura(r)
    assert senza.termine_pagamento is None                                     # nessuna fattura emessa al cliente
    Fattura.objects.create(azienda=s["azienda"], cliente=s["cliente"], termine_pagamento=trenta, stato=Fattura.EMESSA)
    altra = _in_lavorazione(s)
    servizi.pronta(altra)
    assert servizi.fattura(altra).termine_pagamento == trenta


# ---------- minori: «Garanzie dei prodotti» nel menu di chi le può leggere ----------

def _con_gruppo(nome_utente, *gruppi):
    from pathlib import Path

    from django.contrib.auth.models import Group

    import riparazioni
    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    from core.ruoli import gruppi_del_kernel
    letto = manifest.leggi(Path(riparazioni.__file__).parent)
    crea_gruppi(letto)
    gruppi_del_kernel(letto)
    utente = User.objects.create_user(nome_utente, f"{nome_utente}@example.com", "x")
    utente.groups.add(*[Group.objects.get(name=g) for g in gruppi])
    return User.objects.get(pk=utente.pk)


def test_garanzie_dei_prodotti_nel_menu_di_lavoro_e_sola_lettura(s):
    """«Lavoro» e «Sola lettura» leggono le garanzie dei prodotti: ora le trovano nel menu (prima solo con il permesso
    di cambiarle)."""
    from core.registry import modules
    for utente in (_con_gruppo("tecnico", "Riparazioni / Tecnico"), _con_gruppo("lettore", "Riparazioni / Lettura")):
        voci = {v["label"] for a in modules.app_visibili(utente) if a["slug"] == "riparazioni" for v in a["menu"]}
        assert "Garanzie dei prodotti" in voci, utente


# ---------- minori: una riparazione «Pronta» o fatturata non si elimina ----------

def test_non_si_elimina_dopo_pronta_con_fattura_o_con_ricambi_scaricati(client, s):
    """Dopo «Pronta» i movimenti dei ricambi resterebbero senza la riparazione e si perderebbe il legame con la fattura:
    non si elimina, e la scheda dice perché. «Elimina» ripete il motivo, la API risponde 409 con lo stesso motivo
    (prima: permesso negato, senza motivo, anche per Ada). Prima di «Pronta», senza movimenti, si elimina."""
    from core.models import TokenApi
    root = User.objects.create_superuser("root", "r@x.it", "x")
    client.force_login(root)
    _, token = TokenApi.genera(root, "t")
    nuova = _in_lavorazione(s)
    assert client.get(f"/riparazioni/riparazioni/{nuova.pk}/").context["puo_eliminare"]
    r = _in_lavorazione(s)
    RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=1)
    servizi.pronta(r)
    motivo = ("Questa riparazione non si elimina: è «Pronta». Dopo «Pronta», con una fattura o con i ricambi usciti dal "
              "magazzino una riparazione resta, perché i movimenti di magazzino e la fattura portano a lei.")
    pagina = client.get(f"/riparazioni/riparazioni/{r.pk}/")
    assert pagina.context["puo_eliminare"] and motivo in pagina.content.decode()            # l'avviso nella scheda
    finestra = client.get(f"/riparazioni/riparazioni/{r.pk}/elimina/", HTTP_HX_REQUEST="true").content.decode()
    assert motivo in finestra and "hx-post" not in finestra
    risposta = client.post(f"/riparazioni/riparazioni/{r.pk}/elimina/", follow=True)
    assert risposta.redirect_chain == [(f"/riparazioni/riparazioni/{r.pk}/", 302)]
    assert [(m.level_tag, str(m)) for m in risposta.context["messages"]] == [("error", motivo)]
    risposta = client.delete(f"/api/v1/riparazioni/riparazioni/{r.pk}/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert risposta.status_code == 409 and risposta.json() == {"detail": motivo}
    servizi.riapri(r)                                                          # di nuovo in lavorazione, ma i movimenti ci sono
    assert "i suoi ricambi sono già usciti dal magazzino" in client.get(f"/riparazioni/riparazioni/{r.pk}/").content.decode()
    risposta = client.delete(f"/api/v1/riparazioni/riparazioni/{r.pk}/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert risposta.status_code == 409 and "i suoi ricambi sono già usciti dal magazzino" in risposta.json()["detail"]
    assert Riparazione.objects.filter(pk=r.pk).exists()
    client.post(f"/riparazioni/riparazioni/{nuova.pk}/elimina/")
    assert not Riparazione.objects.filter(pk=nuova.pk).exists()


# ---------- difetti nuovi: link alla fattura, fattura eliminata, due «Pronta» insieme ----------

def test_link_alla_fattura_solo_a_chi_vede_le_fatture(client, s):
    """Chi non vede le fatture non ha il link «Fattura della riparazione», che lo porterebbe a un accesso negato."""
    r = _in_lavorazione(s)
    servizi.pronta(r)
    f = servizi.fattura(r)
    tecnico = _con_gruppo("tecnico", "Riparazioni / Tecnico")
    client.force_login(tecnico)
    pagina = client.get(f"/riparazioni/riparazioni/{r.pk}/").content.decode()
    assert f"/fatturazione/fatture/{f.pk}/" not in pagina and "Riparazione fatturata" in pagina
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert f"/fatturazione/fatture/{f.pk}/" in client.get(f"/riparazioni/riparazioni/{r.pk}/").content.decode()


def test_la_fattura_eliminata_si_scollega_dalla_riparazione(s):
    """Eliminando la bozza, la riparazione non tiene il suo numero: non può finire a indicare un'altra fattura."""
    r = _in_lavorazione(s)
    servizi.pronta(r)
    servizi.fattura(r).delete()
    r.refresh_from_db()
    assert r.fattura_id is None


def test_due_pulsanti_premuti_insieme_non_passano_tutti_e_due(s):
    """Due pagine aperte sulla stessa riparazione: il secondo «Pronta» (o «Crea la fattura») rilegge la riparazione e si
    ferma. Prima passava il controllo con lo stato vecchio, riscriveva la nota e poteva fare una seconda fattura."""
    r = _in_lavorazione(s)
    RigaRicambio.objects.create(riparazione=r, prodotto=s["scheda"], quantita=1)
    vecchia = Riparazione.objects.get(pk=r.pk)
    servizi.pronta(r)
    with pytest.raises(ValidationError, match="Prima avvia la lavorazione"):
        servizi.pronta(vecchia)
    assert giacenza(s["scheda"]) == 4
    vecchia = Riparazione.objects.get(pk=r.pk)
    servizi.fattura(r)
    with pytest.raises(ValidationError, match="già fatturata"):
        servizi.fattura(vecchia)
