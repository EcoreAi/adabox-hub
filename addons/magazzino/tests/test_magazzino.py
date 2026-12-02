from decimal import Decimal
from pathlib import Path

import pytest
from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.utils import timezone

import fiscale
import prodotti
from contatti.models import Contatto
from core import parametri
from core.models import Azienda
from magazzino import hooks, operazioni
from magazzino.models import Consegna, Magazzino, Movimento, Ricevimento, RigaConsegna, RigaRicevimento, giacenza
from prodotti.models import Prodotto


@pytest.fixture
def scena(db):
    for app in (fiscale, prodotti):
        call_command("loaddata", str(Path(app.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    azienda = Azienda.objects.get(pk=1)
    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    import magazzino
    crea_gruppi(manifest.leggi(Path(magazzino.__file__).parent))       # come fa l'installazione, prima dell'hook
    hooks.post_install(None)
    cliente = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", cliente=True)
    fornitore = Contatto.objects.create(azienda=azienda, nome="Grossista Spa", fornitore=True)
    monitor = Prodotto.objects.create(azienda=azienda, nome="Monitor", prezzo_vendita=Decimal("200"), scorta_minima=5)
    corso = Prodotto.objects.create(azienda=azienda, nome="Corso", tipo="servizio")
    return azienda, Magazzino.objects.get(azienda=azienda), cliente, fornitore, monitor, corso


def test_magazzino_predefinito(scena):
    azienda, magazzino, *_ = scena
    assert magazzino.predefinito and Magazzino.predefinito_per(azienda) == magazzino


def test_ricevimento_e_consegna(scena):
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=10)
    operazioni.ricevi(r)
    assert giacenza(monitor) == 10 and r.stato == "fatto"
    with pytest.raises(ValidationError):
        operazioni.ricevi(r)                                           # già ricevuto
    c = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=c, prodotto=monitor, quantita=4)
    operazioni.spedisci(c)
    assert giacenza(monitor, magazzino) == 6 and c.numero == f"DDT/{timezone.localdate().year}/0001"
    assert set(Movimento.objects.values_list("tipo", flat=True)) == {"carico", "scarico"}


def test_giacenza_negativa_vietata(scena):
    azienda, magazzino, cliente, _, monitor, _ = scena
    parametri.scrivi("magazzino.giacenza_negativa", False, azienda)
    c = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=c, prodotto=monitor, quantita=1)
    with pytest.raises(ValidationError, match="insufficiente"):
        operazioni.spedisci(c)
    assert c.stato == "bozza" and not Movimento.objects.exists()


def test_servizi_non_movimentabili(scena):
    azienda, magazzino, _, _, _, corso = scena
    with pytest.raises(ValidationError):
        Movimento(azienda=azienda, magazzino=magazzino, prodotto=corso, quantita=1).full_clean()


def test_rettifica_dalla_vista_e_movimenti_bloccati(client, superuser, scena):
    azienda, magazzino, _, _, monitor, _ = scena
    r = client.post("/magazzino/movimenti/nuovo/", {"prodotto": monitor.pk, "magazzino": magazzino.pk,
                                                    "quantita": "7", "causale": "Inventario"})
    m = Movimento.objects.get()
    assert r.status_code == 302 and m.tipo == "rettifica" and m.utente == superuser
    assert client.get(f"/magazzino/movimenti/{m.pk}/modifica/").status_code == 403


def test_pagina_giacenze_e_scorta(client, superuser, scena):
    azienda, magazzino, _, _, monitor, _ = scena
    Movimento.objects.create(azienda=azienda, magazzino=magazzino, prodotto=monitor, quantita=2)
    html = client.get("/magazzino/giacenze/").content.decode()
    assert "Monitor" in html and "sotto scorta" in html
    assert client.get("/magazzino/giacenze/", {"sotto_scorta": "1"}).context["righe"][0]["totale"] == 2
    schede = {s["slug"]: s for s in client.get("/dashboard/").context["schede"]}
    assert schede["magazzino"]["kpi"][0]["valore"] == 1


def test_bottone_spedisci_e_ddt(client, superuser, scena):
    azienda, magazzino, cliente, _, monitor, _ = scena
    c = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=c, prodotto=monitor, quantita=1)
    client.post(f"/magazzino/consegne/{c.pk}/bottone/spedisci/")
    c.refresh_from_db()
    assert c.stato == "fatto" and client.get(f"/magazzino/consegne/{c.pk}/modifica/").status_code == 403
    html = client.get(f"/magazzino/consegne/{c.pk}/stampa/0/", {"html": 1}).content.decode()
    assert "Documento di trasporto DDT/" in html and "Rossi Srl" in html


@pytest.mark.skipif(not apps.is_installed("vendite"), reason="serve vendite")
def test_ordine_confermato_crea_la_consegna(client, superuser, scena):
    from vendite.models import OrdineVendita, RigaVendita
    azienda, _, cliente, _, monitor, corso = scena
    o = OrdineVendita.objects.create(azienda=azienda, cliente=cliente)
    RigaVendita.objects.create(ordine=o, prodotto=monitor, quantita=3)
    RigaVendita.objects.create(ordine=o, prodotto=corso, quantita=1)
    o.ricalcola()
    client.post(f"/vendite/ordini/{o.pk}/bottone/conferma/")
    c = Consegna.objects.get()
    assert c.cliente == cliente and c.riferimento.startswith("OV/")
    assert [(r.prodotto, r.quantita) for r in c.righe.all()] == [(monitor, Decimal("3.000"))]   # niente servizi
    assert f"/magazzino/consegne/{c.pk}/" in client.get(f"/vendite/ordini/{o.pk}/").content.decode()


def test_demo(scena):
    from prodotti import hooks as hp
    hp.demo(None)
    hooks.demo(None)
    hooks.demo(None)
    assert Movimento.objects.filter(causale="Inventario iniziale").count() == Prodotto.objects.filter(tipo="bene").count()


def test_demo_crea_consegne_e_ricevimenti_degli_ordini_confermati(scena):
    """Il ponte nei dati demo: in qualunque ordine si installino le app, gli ordini confermati hanno i documenti."""
    if not (apps.is_installed("vendite") and apps.is_installed("acquisti")):
        pytest.skip("servono vendite e acquisti")
    from acquisti import hooks as ha
    from magazzino import collegamenti
    from prodotti import hooks as hp
    from vendite import hooks as hv
    hp.demo(None)
    hv.demo(None)                                     # emette il segnale: consegne create subito
    ha.demo(None)
    assert Consegna.objects.count() == 2 and Ricevimento.objects.count() == 1
    Consegna.objects.all().delete()                   # come se il magazzino fosse arrivato dopo
    hooks.demo(None)
    assert Consegna.objects.count() == 2 and collegamenti.recupera_ordini(scena[0]) == 0


def _annulla(client, percorso, obj):
    client.post(f"/{percorso}/{obj.pk}/bottone/annulla/")
    obj.refresh_from_db()


def test_annullo_ordine_vendita_e_consegne(client, superuser, scena):
    from magazzino import collegamenti
    from vendite.models import OrdineVendita, RigaVendita
    azienda, _, cliente, _, monitor, _ = scena

    def ordine(numero):
        o = OrdineVendita.objects.create(azienda=azienda, cliente=cliente, stato=OrdineVendita.CONFERMATO,
                                         numero_ordine=numero)
        RigaVendita.objects.create(ordine=o, prodotto=monitor, quantita=Decimal(1))
        return o, collegamenti.consegna_da_ordine(OrdineVendita, o)

    primo, consegna = ordine("SO/1")
    _annulla(client, "vendite/ordini", primo)
    consegna.refresh_from_db()
    assert primo.stato == OrdineVendita.ANNULLATO and consegna.stato == Consegna.ANNULLATO

    secondo, spedita = ordine("SO/2")
    operazioni.spedisci(spedita)
    _annulla(client, "vendite/ordini", secondo)
    spedita.refresh_from_db()
    assert secondo.stato == OrdineVendita.CONFERMATO and spedita.stato == Consegna.FATTO


def test_annullo_ordine_acquisto_e_ricevimenti(client, superuser, scena):
    from acquisti.models import OrdineAcquisto, RigaAcquisto
    from magazzino import collegamenti
    azienda, _, _, fornitore, monitor, _ = scena

    def ordine():
        o = OrdineAcquisto.objects.create(azienda=azienda, fornitore=fornitore, stato=OrdineAcquisto.CONFERMATO)
        RigaAcquisto.objects.create(ordine=o, prodotto=monitor, quantita=Decimal(1))
        return o, collegamenti.ricevimento_da_ordine(OrdineAcquisto, o)

    primo, ricevimento = ordine()
    _annulla(client, "acquisti/ordini", primo)
    ricevimento.refresh_from_db()
    assert primo.stato == OrdineAcquisto.ANNULLATO and ricevimento.stato == Ricevimento.ANNULLATO

    secondo, ricevuto = ordine()
    operazioni.ricevi(ricevuto)
    _annulla(client, "acquisti/ordini", secondo)
    ricevuto.refresh_from_db()
    assert secondo.stato == OrdineAcquisto.CONFERMATO and ricevuto.stato == Ricevimento.FATTO


def test_dettagli_del_magazzino(client, scena, monkeypatch):
    """Più magazzini potevano essere «Predefinito» (i documenti andavano al primo creato); il kanban delle consegne
    diceva «Annullato» per una consegna annullata; il CSV del valore dava errore 500 senza la Fatturazione; l'aiuto di
    «Predefinita» diceva che le uscite partono da lì, mentre partono da dove ce n'è di più."""
    from django.contrib.auth.models import User

    from magazzino import pagine
    from magazzino.models import Magazzino, Ubicazione
    from magazzino.views import ConsegnaView
    azienda, magazzino, cliente, *_ = scena
    Magazzino.objects.filter(pk=magazzino.pk).update(predefinito=True)
    secondo = Magazzino.objects.create(azienda=azienda, nome="Secondo", predefinito=True)
    assert list(Magazzino.objects.filter(azienda=azienda, predefinito=True)) == [secondo]
    c = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente, stato="annullato")
    assert "Annullata" in str(ConsegnaView.kanban_scheda(None, None, c))
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    monkeypatch.setattr(pagine, "_csv_disponibile", lambda: False)
    assert client.get("/magazzino/valore/?formato=csv").status_code == 200
    assert "di più" in Ubicazione._meta.get_field("predefinita").help_text


def test_inventario_tappe_e_tracciamento(client, scena):
    """Un inventario in conta si spostava su un altro magazzino senza rifotografare le righe; nelle tappe di un viaggio
    si sceglievano anche consegne spedite o già su un altro viaggio; la casella «con scadenza» del tracciamento si
    salvava ma non faceva nulla."""
    from django.contrib.auth.models import User

    from magazzino.models import Inventario, TappaViaggio, Viaggio
    azienda, magazzino, cliente, *_ = scena
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    inv = Inventario.objects.create(azienda=azienda, magazzino=magazzino)
    form = client.get(f"/magazzino/inventari/{inv.pk}/modifica/").context["form"]
    assert form.fields["magazzino"].disabled
    aperta = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    spedita = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente, stato="fatto")
    altrove = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    TappaViaggio.objects.create(viaggio=Viaggio.objects.create(azienda=azienda, magazzino=magazzino, mezzo="Furgone 1"),
                                consegna=altrove, ordine=1)
    v = Viaggio.objects.create(azienda=azienda, magazzino=magazzino, mezzo="Furgone 2")
    fs = client.get(f"/magazzino/viaggi/{v.pk}/modifica/").context["formsets"][0][1]
    scelte = set(fs.empty_form.fields["consegna"].queryset)
    assert aperta in scelte and spedita not in scelte and altrove not in scelte
    from prodotti.models import Prodotto
    p = Prodotto.objects.create(azienda=azienda, nome="Latte")
    assert "con scadenza" not in client.get(f"/prodotti/prodotti/{p.pk}/").content.decode()
