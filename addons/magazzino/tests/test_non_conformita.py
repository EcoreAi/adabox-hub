"""Non conformità: la merce respinta in quarantena si rende al fornitore (il reso preleva dalla quarantena, la merce
buona resta), si scarta o si accetta comunque; ogni azione chiude la non conformità una volta sola."""
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from core import parametri
from magazzino import operazioni, qualita_merce
from magazzino.models import (Consegna, ControlloQualita, Movimento, NonConformita, PuntoControllo, Ricevimento, RigaConsegna,
                              RigaRicevimento, Tracciamento, Ubicazione, giacenza, in_quarantena)
from magazzino.tests.test_magazzino import scena  # noqa: F401


def _ricevi(s, q, lotti=""):
    azienda, magazzino, cliente, fornitore, monitor, _ = s
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=q, costo=Decimal("100"), lotti=lotti)
    operazioni.ricevi(r)
    return r


@pytest.fixture
def respinta(scena):  # noqa: F811
    """5 monitor buoni in giacenza, poi 10 respinti al controllo: in quarantena, con la non conformità aperta."""
    azienda, magazzino, *_ = scena
    parametri.scrivi("magazzino.giacenza_negativa", False, azienda)
    _ricevi(scena, 5)
    PuntoControllo.objects.create(azienda=azienda, nome="Schermo integro", prodotto=scena[4])
    _ricevi(scena, 10)
    qualita_merce.registra(ControlloQualita.objects.get(), ControlloQualita.RESPINTO, nota="schermi rigati")
    return NonConformita.objects.get()


def test_rendi_al_fornitore_preleva_dalla_quarantena(scena, respinta):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    reso = qualita_merce.rendi(respinta)
    respinta.refresh_from_db()
    assert respinta.stato == NonConformita.CHIUSA and "reso" in respinta.soluzione.lower() and respinta.consegna_reso == reso
    assert reso.cliente == fornitore and reso.causale_trasporto == "reso" and reso.stato == Consegna.BOZZA
    riga = reso.righe.get()
    assert riga.prodotto == monitor and riga.quantita == 10 and riga.ubicazione.quarantena
    operazioni.spedisci(reso)                                     # giacenze negative spente: la merce è in quarantena
    assert in_quarantena(monitor) == 0 and giacenza(monitor) == 5
    assert giacenza(monitor, magazzino, Ubicazione.predefinita_di(magazzino)) == 5      # la merce buona non si tocca


def test_rendi_al_fornitore_il_lotto_respinto(scena):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    Tracciamento.objects.create(prodotto=monitor, tipo=Tracciamento.LOTTO)
    _ricevi(scena, 5, "BUONO:5")
    PuntoControllo.objects.create(azienda=azienda, nome="Schermo integro", prodotto=monitor)
    _ricevi(scena, 4, "RIGATO:4")
    qualita_merce.registra(ControlloQualita.objects.get(), ControlloQualita.RESPINTO, nota="rigati")
    reso = qualita_merce.rendi(NonConformita.objects.get())
    operazioni.spedisci(reso)
    usciti = Movimento.objects.filter(quantita__lt=0, tipo=Movimento.SCARICO)
    assert [(m.lotto.codice, m.quantita, m.ubicazione.quarantena) for m in usciti] == [("RIGATO", -4, True)]


def test_il_reso_dalla_quarantena_non_aspetta_i_controlli_prima_della_spedizione(scena, respinta):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    PuntoControllo.objects.create(azienda=azienda, nome="Collaudo finale", fase="consegna", prodotto=monitor)
    reso = qualita_merce.rendi(respinta)
    assert qualita_merce.mancanti_per_spedire(reso) == []         # merce difettosa che torna indietro: niente collaudo
    operazioni.spedisci(reso)
    assert in_quarantena(monitor) == 0


def test_la_merce_in_quarantena_esce_solo_con_un_reso(scena, respinta):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    parametri.scrivi("magazzino.giacenza_negativa", True, azienda)
    vendita = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=vendita, prodotto=monitor, quantita=2, ubicazione=Ubicazione.objects.get(quarantena=True))
    with pytest.raises(ValidationError, match="quarantena"):
        operazioni.spedisci(vendita)
    assert in_quarantena(monitor) == 10


def test_scarta(scena, respinta):  # noqa: F811
    monitor = scena[4]
    qualita_merce.scarta(respinta)
    respinta.refresh_from_db()
    assert respinta.stato == NonConformita.CHIUSA and "scartat" in respinta.soluzione.lower()
    assert in_quarantena(monitor) == 0 and giacenza(monitor) == 5


def test_accetta_comunque(scena, respinta):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    qualita_merce.accetta(respinta)
    respinta.refresh_from_db()
    assert respinta.stato == NonConformita.CHIUSA and "accettat" in respinta.soluzione.lower()
    assert in_quarantena(monitor) == 0 and giacenza(monitor, magazzino, Ubicazione.predefinita_di(magazzino)) == 15


def test_una_non_conformita_chiusa_non_rifa_l_azione(scena, respinta):  # noqa: F811
    qualita_merce.accetta(respinta)
    for azione in (qualita_merce.accetta, qualita_merce.scarta, qualita_merce.rendi):
        with pytest.raises(ValidationError, match="chiusa"):
            azione(respinta)
    assert giacenza(scena[4]) == 15 and not Consegna.objects.exists()


def test_due_non_conformita_sulla_stessa_merce(scena):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    for nome in ("Schermo integro", "Imballo integro"):
        PuntoControllo.objects.create(azienda=azienda, nome=nome, prodotto=monitor)
    _ricevi(scena, 10)
    for c in ControlloQualita.objects.all():
        qualita_merce.registra(c, ControlloQualita.RESPINTO, nota="no")
    prima, seconda = NonConformita.objects.order_by("pk")
    qualita_merce.scarta(prima)
    with pytest.raises(ValidationError, match="quarantena"):
        qualita_merce.scarta(seconda)                              # la merce non c'è più: non si scarica due volte
    assert giacenza(monitor) == 0


def test_bottoni_della_non_conformita(client, scena, respinta):  # noqa: F811
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    pagina = client.get(f"/magazzino/non-conformita/{respinta.pk}/").content.decode()
    for etichetta in ("Rendi al fornitore", "Scarta", "Accetta comunque"):
        assert etichetta in pagina
    risposta = client.post(f"/magazzino/non-conformita/{respinta.pk}/bottone/rendi/")
    reso = Consegna.objects.get()
    assert risposta.status_code == 302 and risposta.url.endswith(f"/magazzino/consegne/{reso.pk}/")
    pagina = client.get(f"/magazzino/non-conformita/{respinta.pk}/").content.decode()
    assert "bottone/accetta" not in pagina
    assert client.post(f"/magazzino/non-conformita/{respinta.pk}/bottone/scarta/").status_code == 403
    assert in_quarantena(scena[4]) == 10


def test_i_bottoni_chiedono_i_permessi_dei_movimenti(client, scena, respinta):  # noqa: F811
    from django.contrib.auth.models import Permission
    utente = User.objects.create_user("qualita", "q@x.it", "x")
    utente.user_permissions.add(*Permission.objects.filter(codename__in=["view_nonconformita", "change_nonconformita"]))
    utente.profilo.aziende.set([scena[0]])
    client.force_login(User.objects.get(pk=utente.pk))
    pagina = client.get(f"/magazzino/non-conformita/{respinta.pk}/").content.decode()
    assert "bottone/scarta" not in pagina and "bottone/rendi" not in pagina and "bottone/accetta" not in pagina
    assert client.post(f"/magazzino/non-conformita/{respinta.pk}/bottone/scarta/").status_code == 403
    assert in_quarantena(scena[4]) == 10
