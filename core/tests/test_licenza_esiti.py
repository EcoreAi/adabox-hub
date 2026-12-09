"""Sull'istanza del cliente: l'esito delle richieste che arriva dal portale (una demo gestita o rifiutata si chiude e si
può chiedere di nuovo) e il messaggio della licenza scaduta, che nomina chi l'ha venduta se la licenza lo dice."""
import datetime
import json

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.urls import reverse
from django.utils import timezone

from core import applicazioni, licenza
from core.models import RichiestaModulo
from core.registry import pacchetti, sincronia

CATALOGO = {"istanza": "abc", "moduli": [], "disponibili": [{"slug": "magia", "nome": "Magia", "riassunto": "Fa magie"}]}


@pytest.fixture
def chiave(settings):
    privata = Ed25519PrivateKey.generate()
    settings.MODULI_CHIAVI_FIDATE = [pacchetti.pubblica_b64(privata)]
    settings.LICENZA_OBBLIGATORIA = True
    return privata


def _file(chiave, giorni=100, grazia=30, **altro):
    scadenza = timezone.localdate() + datetime.timedelta(days=giorni)
    return json.dumps(licenza.firma({"cliente": "Rossi Srl", "istanza": "abc", "piano": "Base", "moduli": ["todo"],
                                     "utenti": 0, "scadenza": scadenza.isoformat(), "grazia_giorni": grazia,
                                     "emessa": "2026-11-04T10:00:00", **altro}, chiave))


def _demo_chiesta():
    return next(v for v in applicazioni.voci() if v["slug"] == "magia")["demo_chiesta"]


@pytest.mark.django_db
@pytest.mark.parametrize("lista, esito", [("demo_gestite", RichiestaModulo.EVASA),
                                          ("demo_rifiutate", RichiestaModulo.RIFIUTATA)])
def test_la_demo_chiusa_dal_portale_si_chiede_di_nuovo(client, superuser, chiave, lista, esito):
    stato = licenza.salva(_file(chiave), catalogo=CATALOGO)
    assert client.post(reverse("core:applicazioni_richiedi"), {"slug": "magia", "tipo": "demo"}).status_code == 302
    demo = RichiestaModulo.objects.get()
    sincronia._aggiorna_richieste(stato, {"rifiutate": ["magia"]})     # un'installazione rifiutata non la chiude
    demo.refresh_from_db()
    assert demo.stato == RichiestaModulo.INVIATA and _demo_chiesta()
    assert client.post(reverse("core:applicazioni_richiedi"), {"slug": "magia", "tipo": "demo"}).status_code == 404
    sincronia._aggiorna_richieste(stato, {lista: ["magia"]})
    demo.refresh_from_db()
    assert demo.stato == esito and not _demo_chiesta()
    assert "Richiedi una demo" in client.get(reverse("core:applicazioni")).content.decode()
    assert client.post(reverse("core:applicazioni_richiedi"), {"slug": "magia", "tipo": "demo"}).status_code == 302
    assert RichiestaModulo.objects.filter(tipo="demo", stato=RichiestaModulo.INVIATA).count() == 1 and _demo_chiesta()


@pytest.mark.django_db
@pytest.mark.parametrize("altro, chi", [({}, "il tuo fornitore"), ({"fornitore": "Rossi Informatica"}, "Rossi Informatica")])
def test_la_licenza_scaduta_nomina_chi_l_ha_venduta_se_lo_sa(client, superuser, chiave, altro, chi):
    licenza.salva(_file(chiave, giorni=-40, grazia=30, **altro))
    assert licenza.bloccata() and licenza.attuale().fornitore == altro.get("fornitore", "")
    avviso = licenza.avviso()
    assert avviso.endswith(f"Contatta {chi} per rinnovarla.") and "ICHNOBYTE" not in avviso
    r = client.post(reverse("core:dashboard"))
    pagina = r.content.decode()
    assert r.status_code == 403 and f"Contatta {chi} per rinnovarla." in pagina and "Contatta ICHNOBYTE" not in pagina
