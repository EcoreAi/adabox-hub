"""Le istanze sul portale: i widget della Dashboard, la scheda (moduli presenti, piani spenti), il canone e i testi."""
import datetime
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from core import licenza, parametri
from core.registry import sincronia
from rivendita import dashboard
from rivendita.models import ConsumoAI, Istanza, Piano
from rivendita.tests.test_portale import _post, portale, scena  # noqa: F401  (fixture)


def _istanza(cliente="Rossi Srl", giorni=365, piano=None, **campi):
    return Istanza.objects.create(cliente=cliente, piano=piano or Piano.objects.get_or_create(nome="Base")[0],
                                  scadenza=timezone.localdate() + datetime.timedelta(days=giorni), **campi)


def _kpi(rf, utente):
    richiesta = rf.get("/")
    richiesta.user, richiesta.azienda = utente, None
    return {k["etichetta"]: k["valore"] for k in dashboard.dati(richiesta)["kpi"]}


@pytest.mark.django_db
def test_il_widget_dell_assistente_somma_anche_la_voce_oltre_la_quota(rf, superuser):
    rossi = _istanza()
    ConsumoAI.objects.create(istanza=rossi, mese=timezone.localdate().replace(day=1), importo=Decimal("10.80"),
                             extra_voce=Decimal("3.24"))
    assert _kpi(rf, superuser)["assistente a consumo, mese in corso"].startswith("14,04")


@pytest.mark.django_db
def test_le_licenze_in_scadenza_non_contano_le_gia_scadute(rf, superuser):
    _istanza(giorni=30)
    _istanza("Bianchi Spa", giorni=-10)                      # già scaduta: non è «in scadenza»
    _istanza("Verdi Snc", giorni=200)
    _istanza("Neri Srl", giorni=0)                           # scade oggi: conta
    assert _kpi(rf, superuser)["licenze in scadenza entro 60 giorni"] == 2


@pytest.mark.django_db
def test_la_scheda_mostra_i_moduli_presenti_in_sola_lettura(client, superuser):
    rossi = _istanza(moduli_presenti={"crm": "1.2.0", "ai": "1.77.6"})
    html = client.get(reverse("rivendita:istanze_dettaglio", args=[rossi.pk])).content.decode()
    assert "Moduli presenti" in html and "ai 1.77.6, crm 1.2.0" in html
    form = client.get(reverse("rivendita:istanze_modifica", args=[rossi.pk])).context["form"]
    assert "moduli_presenti" not in form.fields
    assert "Moduli presenti" in client.get(reverse("rivendita:istanze_dettaglio", args=[_istanza("Bianchi").pk])).content.decode()


@pytest.mark.django_db
def test_un_piano_spento_non_si_sceglie_ma_chi_lo_ha_lo_tiene(client, superuser):
    base, vecchio = Piano.objects.create(nome="Base"), Piano.objects.create(nome="Vecchio", attivo=False)
    scelte = client.get(reverse("rivendita:istanze_nuovo")).context["form"].fields["piano"].queryset
    assert base in scelte and vecchio not in scelte
    rossi = _istanza(piano=vecchio)
    form = client.get(reverse("rivendita:istanze_modifica", args=[rossi.pk])).context["form"]
    assert vecchio in form.fields["piano"].queryset                           # il valore che ha già resta
    dati = {"cliente": "Rossi Srl", "piano": vecchio.pk, "scadenza": "31/12/2027", "grazia_giorni": 30, "attiva": "on",
            "ospitata": "on"}
    r = client.post(reverse("rivendita:istanze_modifica", args=[rossi.pk]), {**dati, "note": "rinnovata"})
    rossi.refresh_from_db()
    assert r.status_code == 302 and rossi.note == "rinnovata" and rossi.piano == vecchio
    bianchi = _istanza("Bianchi Spa", piano=base)
    r = client.post(reverse("rivendita:istanze_modifica", args=[bianchi.pk]), {**dati, "cliente": "Bianchi Spa"})
    bianchi.refresh_from_db()
    assert r.status_code == 200 and "piano" in r.context["form"].errors and bianchi.piano == base


@pytest.mark.django_db
def test_la_licenza_dice_chi_vende_se_l_impostazione_c_e(client, scena):  # noqa: F811
    istanza, token = scena

    def in_licenza():
        dati = _post(client, token).json()
        return dati["licenza"].get("fornitore"), licenza.leggi(sincronia._verifica(dati)[0]).fornitore

    assert in_licenza() == (None, "")                         # vuota: la licenza resta com'era, l'istanza dice «il tuo fornitore»
    parametri.scrivi("rivendita.fornitore", "  Rossi Informatica ")
    assert in_licenza() == ("Rossi Informatica", "Rossi Informatica")


@pytest.mark.django_db
def test_il_canone_non_conta_due_volte_un_modulo_che_l_istanza_ha_gia():
    from rivendita.models import ModuloVendibile, Suite
    crm, magazzino, premium = (ModuloVendibile.objects.create(slug=s, nome=s, prezzo_mese=p)
                               for s, p in (("crm", 10), ("magazzino", 20), ("premium", 15)))
    piano = Piano.objects.create(nome="Base", prezzo_mese=99)
    piano.moduli.add(crm)
    suite = Suite.objects.create(nome="Logistica", slug="logistica", prezzo_mese=40)
    suite.moduli.add(magazzino)
    rossi = _istanza(piano=piano)
    rossi.suite.add(suite)
    rossi.moduli_extra.add(crm, magazzino, premium)             # crm dal piano, magazzino dalla suite: solo premium in più
    assert Istanza.objects.get(pk=rossi.pk).canone_mese() == 99 + 40 + 15
    rossi.suite.remove(suite)                                    # senza la suite il magazzino è davvero in più
    assert Istanza.objects.get(pk=rossi.pk).canone_mese() == 99 + 15 + 20


@pytest.mark.django_db
def test_niente_nomi_tecnici_della_configurazione(client, superuser):
    from django.contrib.messages import get_messages

    from rivendita.models import ModuloVendibile
    rossi = _istanza()
    r = client.post(reverse("rivendita:istanze_bottone", args=[rossi.pk, "genera_token"]))
    [messaggio] = [str(m) for m in get_messages(r.wsgi_request)]
    assert "consegnalo a chi configura l'istanza del cliente" in messaggio and "LICENZA_TOKEN" not in messaggio
    modulo = ModuloVendibile.objects.create(slug="magia", nome="Magia")
    html = client.get(reverse("rivendita:moduli_modifica", args=[modulo.pk])).content.decode()
    assert "il link generale alla demo del portale" in html and "RIVENDITA_URL_DEMO" not in html
