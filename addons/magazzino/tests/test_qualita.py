"""Controlli qualità: merce in quarantena al ricevimento (non spedibile), superato la libera, respinto apre la non
conformità del fornitore; controllo obbligatorio prima della spedizione."""
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from core import parametri
from magazzino import operazioni, qualita_merce
from magazzino.models import (Consegna, ControlloQualita, NonConformita, PuntoControllo, Ricevimento, RigaConsegna, RigaRicevimento,
                              giacenza, in_quarantena)
from magazzino.tests.test_magazzino import scena  # noqa: F401


def _ricevi(s, q=10):
    azienda, magazzino, cliente, fornitore, monitor, _ = s
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=q, costo=Decimal("100"))
    operazioni.ricevi(r)
    return r


def test_quarantena_e_superato(scena):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    parametri.scrivi("magazzino.giacenza_negativa", False, azienda)
    PuntoControllo.objects.create(azienda=azienda, nome="Schermo integro", prodotto=monitor)
    r = _ricevi(scena)
    c = ControlloQualita.objects.get()
    assert c.ricevimento == r and in_quarantena(monitor) == 10 and giacenza(monitor) == 10
    consegna = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=consegna, prodotto=monitor, quantita=1)
    with pytest.raises(ValidationError, match="insufficiente"):
        operazioni.spedisci(consegna)                                     # in quarantena non si spedisce
    qualita_merce.registra(c, ControlloQualita.SUPERATO)
    assert in_quarantena(monitor) == 0 and giacenza(monitor) == 10
    operazioni.spedisci(consegna)


def test_respinto(scena):  # noqa: F811
    azienda, *_ = scena
    PuntoControllo.objects.create(azienda=azienda, nome="Imballo", fase="ricevimento")
    _ricevi(scena)
    c = ControlloQualita.objects.get()
    with pytest.raises(ValidationError):
        qualita_merce.registra(c, ControlloQualita.RESPINTO)               # serve il motivo
    qualita_merce.registra(c, ControlloQualita.RESPINTO, nota="scatole bagnate")
    nc = NonConformita.objects.get()
    assert nc.fornitore == scena[3] and nc.quantita == 10 and in_quarantena(scena[4]) == 10


def test_controllo_prima_della_spedizione(client, scena):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    _ricevi(scena)
    PuntoControllo.objects.create(azienda=azienda, nome="Collaudo finale", fase="consegna", prodotto=monitor)
    consegna = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=consegna, prodotto=monitor, quantita=1)
    with pytest.raises(ValidationError, match="Collaudo finale"):
        operazioni.spedisci(consegna)
    operazioni.segna_pronta(consegna)                                     # i controlli nascono con la consegna pronta
    c = ControlloQualita.objects.get(consegna=consegna)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    client.post(f"/magazzino/controlli/{c.pk}/bottone/supera/")
    operazioni.spedisci(consegna)
    assert consegna.stato == "fatto"


def test_i_controlli_prima_della_spedizione_restano_se_il_viaggio_non_parte(scena):  # noqa: F811
    """Spedendo da un viaggio (o dalla lettura codici) i controlli nascevano dentro la spedizione e, quando questa si
    fermava proprio per i controlli mancanti, sparivano con lei: il messaggio citava controlli che non c'erano."""
    from magazzino import viaggi
    from magazzino.models import TappaViaggio, Viaggio
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    _ricevi(scena)
    PuntoControllo.objects.create(azienda=azienda, nome="Collaudo finale", fase="consegna", prodotto=monitor)
    consegna = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=consegna, prodotto=monitor, quantita=1)
    v = Viaggio.objects.create(azienda=azienda, magazzino=magazzino, mezzo="Furgone")
    TappaViaggio.objects.create(viaggio=v, consegna=consegna, ordine=1)
    with pytest.raises(ValidationError, match="Collaudo finale"):
        viaggi.parti(v)
    assert ControlloQualita.objects.filter(consegna=consegna, esito=ControlloQualita.DA_FARE).count() == 1


def test_un_controllo_prima_della_spedizione_respinto_si_rifa(client, scena):  # noqa: F811
    """Respinto il controllo, la consegna non poteva più partire: il controllo non si modifica né si rifà. Ora «Rifai il
    controllo» ne crea uno nuovo da fare (il respinto resta nello storico) e, superato, la consegna parte."""
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    _ricevi(scena)
    PuntoControllo.objects.create(azienda=azienda, nome="Collaudo finale", fase="consegna", prodotto=monitor)
    consegna = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=consegna, prodotto=monitor, quantita=1)
    operazioni.segna_pronta(consegna)
    primo = ControlloQualita.objects.get(consegna=consegna)
    qualita_merce.registra(primo, ControlloQualita.RESPINTO, nota="Graffio sul monitor")
    with pytest.raises(ValidationError, match="Rifai il controllo"):
        operazioni.spedisci(consegna)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    pagina = client.get(f"/magazzino/controlli/{primo.pk}/").content.decode()
    assert "Rifai il controllo" in pagina and "quarantena" not in pagina
    client.post(f"/magazzino/controlli/{primo.pk}/bottone/rifai/")
    nuovo = ControlloQualita.objects.filter(consegna=consegna).exclude(pk=primo.pk).get()
    assert nuovo.esito == ControlloQualita.DA_FARE
    client.post(f"/magazzino/controlli/{nuovo.pk}/bottone/supera/")
    operazioni.spedisci(consegna)
    assert consegna.stato == "fatto"
