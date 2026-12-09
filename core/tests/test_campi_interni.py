"""I campi che Ada, Analisi e i grafici non toccano (core.viste.interroga): i segreti con le loro impronte e i dati
personali tecnici, come l'indirizzo IP di chi ha accettato un preventivo, non si leggono, non si filtrano, non si
sommano, non si raggruppano e non servono a ordinare."""
import pytest
from django.apps import apps
from django.contrib.auth.models import User

from core import registro
from core.models import Azienda
from core.viste import registry
from core.viste.interroga import ErroreInterrogazione, _percorso, aggrega, campi_leggibili, richiesta_di

pytestmark = pytest.mark.django_db


@pytest.fixture
def request_root():
    azienda = Azienda.objects.get(pk=1)
    root = User.objects.create_superuser("root", "r@example.com", "x")
    root.profilo.aziende.set([azienda])
    return richiesta_di(User.objects.get(pk=root.pk), azienda)


def _vista(nome):
    modulo, _, slug = nome.partition(".")
    if not apps.is_installed(modulo):
        pytest.skip(f"serve {modulo}")
    registry.autodiscover([modulo])
    return next(v for v in registry.viste_di(modulo) if v.slug == slug)


@pytest.mark.parametrize("vista, campo", [
    ("personale.dipendenti", "pin_impronta"),          # impronta del PIN del chiosco
    ("discuss.connessioni", "verifica"),               # token di verifica del webhook di WhatsApp
    ("vendite.ordini", "risposta_ip"),                 # IP da cui il cliente ha accettato il preventivo
    ("vendite.ordini", "risposta_impronta"),           # impronta del documento accettato
    ("banca.movimenti", "impronta"),                   # impronta del movimento, contro i doppioni
    ("connettore_ai.client", "impronta"),              # impronta del segreto del client OAuth
])
def test_segreti_e_dati_personali_tecnici_fuori_dalle_interrogazioni(request_root, vista, campo):
    v = _vista(vista)
    assert campo not in {f.name for f in campi_leggibili(v, request_root)}
    for filtro in (campo, f"{campo}__isnull", f"{campo}__icontains"):
        with pytest.raises(ErroreInterrogazione, match=f"La vista non ha il campo «{campo}»"):
            aggrega(v, request_root, filtri={filtro: "1" if not filtro.endswith("isnull") else False})
    with pytest.raises(ErroreInterrogazione, match=f"La vista non ha il campo «{campo}»"):
        _percorso(v, campo, con_operatore=False)            # misure, raggruppamenti, ordine di Ada


def test_nemmeno_dopo_un_salto_su_una_relazione(request_root):
    """Dalle righe vendute l'IP dell'ordine non si filtra passando per «ordine»; la data dell'ordine sì."""
    righe = _vista("vendite.righe_vendute")
    assert aggrega(righe, request_root, filtri={"ordine__data__gte": "2026-01-01"})["totale"] == 0
    with pytest.raises(ErroreInterrogazione, match="«ordine» non ha il campo «risposta_ip»"):
        aggrega(righe, request_root, filtri={"ordine__risposta_ip__isnull": False})


def test_registro_e_file_della_privacy_tengono_l_ip_ma_non_i_segreti():
    """Le impronte e il token di verifica sono segreti: non entrano nel registro delle modifiche né nel file della
    privacy (stessa regola, SENSIBILE). L'IP dell'accettazione è un dato della persona: lì resta."""
    if not (apps.is_installed("vendite") and apps.is_installed("personale")):
        pytest.skip("serve Vendite e Personale")
    from personale.models import Dipendente
    from vendite.models import OrdineVendita
    assert "pin_impronta" not in {f.name for f in registro._campi(Dipendente)}
    nomi = {f.name for f in registro._campi(OrdineVendita)}
    assert "risposta_ip" in nomi and "risposta_impronta" not in nomi
