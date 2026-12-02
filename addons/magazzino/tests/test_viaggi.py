"""Viaggi di consegna: tappe in ordine, partenza che spedisce le consegne aperte con il mezzo come vettore, esiti,
viaggio concluso, foglio di viaggio; colli con imballo sulla consegna."""
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from magazzino import viaggi
from magazzino.models import Collo, Consegna, ModelloImballo, RigaConsegna, TappaViaggio, Viaggio
from magazzino.tests.test_magazzino import scena  # noqa: F401


def test_viaggio(client, scena):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    c1, c2 = (Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente) for _ in range(2))
    for c in (c1, c2):
        RigaConsegna.objects.create(consegna=c, prodotto=monitor, quantita=1)
    v = Viaggio.objects.create(azienda=azienda, magazzino=magazzino, mezzo="Furgone AB123CD")
    assert list(viaggi.consegne_da_caricare(v)) == [c1, c2]
    TappaViaggio.objects.create(viaggio=v, consegna=c2, ordine=1)
    TappaViaggio.objects.create(viaggio=v, consegna=c1, ordine=2)
    assert list(viaggi.consegne_da_caricare(v)) == []
    viaggi.parti(v)
    c1.refresh_from_db()
    assert v.stato == "in_corso" and c1.stato == "fatto" and c1.numero and "AB123CD" in c1.vettore
    with pytest.raises(ValidationError):
        viaggi.parti(v)
    t1, t2 = v.tappe.all()
    assert t1.consegna == c2
    viaggi.esito(t1, True)
    viaggi.esito(t2, False, "cliente assente")
    v.refresh_from_db()
    assert v.stato == "concluso"
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert "cliente assente" in client.get(f"/magazzino/viaggi/{v.pk}/").content.decode()
    assert "Firma e ora" in client.get(f"/magazzino/viaggi/{v.pk}/foglio/").content.decode()


def test_colli(client, scena):  # noqa: F811
    azienda, magazzino, cliente, _, monitor, _ = scena
    scatola = ModelloImballo.objects.create(azienda=azienda, nome="Scatola media", lunghezza=60, larghezza=40, altezza=40, tara=Decimal("0.8"))
    c = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    Collo.objects.create(consegna=c, numero=1, imballo=scatola, peso=Decimal("12.5"), tracciamento="BRT123")
    assert str(scatola) == "Scatola media (60×40×40 cm)"
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert "BRT123" in client.get(f"/magazzino/consegne/{c.pk}/").content.decode()


def _in_viaggio(s, *righe, mezzo="Furgone AB123CD"):
    """Una consegna con le righe date ([(prodotto, quantità, lotti)]) e un'altra, caricate su un viaggio partito."""
    azienda, magazzino, cliente, fornitore, monitor, _ = s
    from magazzino import operazioni
    from magazzino.models import Ricevimento, RigaRicevimento
    c = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente, riferimento="OV/7")
    for prodotto, q, lotti in righe:
        RigaConsegna.objects.create(consegna=c, prodotto=prodotto, quantita=q, lotti=lotti)
    altra = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=1)
    operazioni.ricevi(r)
    RigaConsegna.objects.create(consegna=altra, prodotto=monitor, quantita=1)
    v = Viaggio.objects.create(azienda=azienda, magazzino=magazzino, mezzo=mezzo)
    tappa = TappaViaggio.objects.create(viaggio=v, consegna=c, ordine=1)
    TappaViaggio.objects.create(viaggio=v, consegna=altra, ordine=2)
    viaggi.parti(v)
    return v, tappa


def test_non_consegnata_la_merce_rientra_e_la_consegna_si_rifa(client, scena):  # noqa: F811
    from magazzino import operazioni
    from magazzino.models import Ricevimento, RigaRicevimento, giacenza
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=10)
    operazioni.ricevi(r)
    v, tappa = _in_viaggio(scena, (monitor, 3, ""))
    originale = tappa.consegna
    originale.refresh_from_db()
    ddt = originale.numero
    assert giacenza(monitor) == 7
    viaggi.esito(tappa, False, "cliente assente")
    tappa.refresh_from_db()
    originale.refresh_from_db()
    assert giacenza(monitor) == 10                                     # la merce è tornata in magazzino
    assert originale.numero == ddt and originale.stato == Consegna.ANNULLATO      # il DDT resta, non si fattura due volte
    nuova = tappa.da_rifare
    assert nuova is not None and nuova.stato == Consegna.BOZZA and not nuova.numero and nuova.pk != originale.pk
    assert (nuova.cliente, nuova.riferimento, nuova.vettore) == (cliente, "OV/7", "")
    assert [(r.prodotto, r.quantita) for r in nuova.righe.all()] == [(monitor, 3)]
    prossimo = Viaggio.objects.create(azienda=azienda, magazzino=magazzino, mezzo="Furgone XY")
    assert nuova in viaggi.consegne_da_caricare(prossimo)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert f"/magazzino/consegne/{nuova.pk}/" in client.get(f"/magazzino/viaggi/{v.pk}/").content.decode()


def test_non_consegnata_rientrano_i_componenti_e_i_lotti(scena):  # noqa: F811
    from magazzino import lotti, operazioni
    from magazzino.models import Lotto, Ricevimento, RigaRicevimento, Tracciamento, giacenza
    from prodotti.models import ComponenteKit, Prodotto
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    cavo = Prodotto.objects.create(azienda=azienda, nome="Cavo HDMI")
    Tracciamento.objects.create(prodotto=cavo, tipo=Tracciamento.LOTTO)
    postazione = Prodotto.objects.create(azienda=azienda, nome="Postazione", kit=True)
    ComponenteKit.objects.create(kit=postazione, componente=monitor, quantita=2)
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=4)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=cavo, quantita=5, lotti="C1:5")
    operazioni.ricevi(r)
    v, tappa = _in_viaggio(scena, (postazione, 1, ""), (cavo, 2, "C1:2"))
    assert giacenza(monitor) == 2 and lotti.saldo(Lotto.objects.get(codice="C1")) == 3
    viaggi.esito(tappa, False)
    assert giacenza(monitor) == 4 and lotti.saldo(Lotto.objects.get(codice="C1")) == 5
    assert giacenza(postazione) == 0
    tappa.refresh_from_db()
    assert [(r.prodotto, r.quantita, r.lotti) for r in tappa.da_rifare.righe.all()] == [(postazione, 1, ""), (cavo, 2, "C1:2")]


def test_l_esito_di_una_tappa_si_registra_una_volta(scena):  # noqa: F811
    from magazzino.models import giacenza
    monitor = scena[4]
    v, tappa = _in_viaggio(scena, (monitor, 1, ""))
    viaggi.esito(tappa, False)
    with pytest.raises(ValidationError, match="già"):
        viaggi.esito(tappa, False)
    with pytest.raises(ValidationError, match="già"):
        viaggi.esito(tappa, True)
    # 1 ricevuto, 2 partiti (questa consegna e l'altra), 1 rientrato una volta sola
    assert giacenza(monitor) == 0 and Consegna.objects.filter(stato=Consegna.BOZZA).count() == 1
