"""Che cosa non si elimina sul portale (kernel 1.27, motivo_non_eliminabile: pagina, API e Ada) e «Genera il token»,
che chiede conferma prima di partire."""
import datetime

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse

from ai import strumenti
from ai.strumenti import scritture
from core.models import Messaggio, TokenApi
from rivendita.models import ConsumoAI, Istanza, ModuloVendibile, Pacchetto, Piano, Richiesta, Suite


def _istanza(cliente="Rossi Srl", piano=None, **campi):
    return Istanza.objects.create(cliente=cliente, piano=piano or Piano.objects.get_or_create(nome="Base")[0],
                                  scadenza=datetime.date(2027, 12, 31), **campi)


def _non_si_elimina(client, superuser, vista, obj, *parole, api=True):
    """Pagina «Elimina» (la finestra con il motivo, poi il POST che non elimina), API (409) e Ada: lo stesso motivo."""
    finestra = client.get(reverse(f"rivendita:{vista}_elimina", args=[obj.pk]), HTTP_HX_REQUEST="true")
    motivo = finestra.context["motivo"]
    assert motivo and all(p in motivo for p in parole), motivo
    r = client.post(reverse(f"rivendita:{vista}_elimina", args=[obj.pk]))
    assert r.status_code == 302 and [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)][-1] == ("error", motivo)
    client.get(r.url)                                         # la scheda mostra il messaggio, che così se ne va
    if api:
        _, token = TokenApi.genera(superuser, "t")
        r = client.delete(f"/api/v1/rivendita/{vista}/{obj.pk}/", HTTP_AUTHORIZATION=f"Bearer {token}")
        assert r.status_code == 409 and r.json() == {"detail": motivo}
    with pytest.raises(strumenti.ErroreStrumento) as errore:
        scritture.anteprima_elimina(strumenti.Contesto(utente=superuser), f"rivendita.{vista}", obj.pk)
    assert motivo in str(errore.value)
    assert type(obj).objects.filter(pk=obj.pk).exists()
    return motivo


def _si_elimina(client, vista, obj):
    finestra = client.get(reverse(f"rivendita:{vista}_elimina", args=[obj.pk]), HTTP_HX_REQUEST="true")
    assert finestra.context["motivo"] is None
    client.post(reverse(f"rivendita:{vista}_elimina", args=[obj.pk]))
    assert not type(obj).objects.filter(pk=obj.pk).exists()


@pytest.mark.django_db
def test_un_modulo_in_vendita_che_i_clienti_hanno_non_si_elimina(client, superuser):
    magazzino = ModuloVendibile.objects.create(slug="magazzino", nome="Magazzino")
    piano, suite = Piano.objects.create(nome="Pro"), Suite.objects.create(nome="Logistica", slug="logistica")
    piano.moduli.add(magazzino)
    suite.moduli.add(magazzino)
    rossi, bianchi = _istanza(), _istanza("Bianchi Spa", attiva=False)
    rossi.moduli_extra.add(magazzino)
    bianchi.moduli_extra.add(magazzino)
    _non_si_elimina(client, superuser, "moduli", magazzino, "piano Pro", "suite Logistica", "Rossi Srl", "Bianchi Spa",
                    "«Visibile nel catalogo dei clienti»")
    piano.moduli.remove(magazzino)
    suite.moduli.remove(magazzino)
    rossi.moduli_extra.remove(magazzino)
    motivo = _non_si_elimina(client, superuser, "moduli", magazzino, "Bianchi Spa")      # anche un'istanza spenta
    assert "Pro" not in motivo and "Logistica" not in motivo and "Rossi" not in motivo
    bianchi.moduli_extra.remove(magazzino)
    _si_elimina(client, "moduli", magazzino)


@pytest.mark.django_db
def test_un_modulo_che_serve_a_un_altro_pacchetto_non_si_elimina(client, superuser):
    base, extra = (ModuloVendibile.objects.create(slug=s, nome=s.capitalize()) for s in ("base", "extra"))
    pacchetto = Pacchetto.objects.create(modulo=extra, versione="1.0.0", file="rivendita/pacchetti/extra.zip",
                                         nome_file="extra.zip", sha256="0" * 64, dipendenze=["base"])
    _non_si_elimina(client, superuser, "moduli", base, "Extra")
    Pacchetto.objects.filter(pk=pacchetto.pk).update(pubblicato=False)       # una versione ritirata non conta più
    _si_elimina(client, "moduli", base)


@pytest.mark.django_db
def test_una_suite_comprata_non_si_elimina(client, superuser):
    suite = Suite.objects.create(nome="Vendite", slug="vendite")
    rossi = _istanza()
    rossi.suite.add(suite)
    _non_si_elimina(client, superuser, "suite", suite, "Rossi Srl", "«Suite comprate»")
    rossi.suite.remove(suite)
    _si_elimina(client, "suite", suite)


@pytest.mark.django_db
@pytest.mark.parametrize("con, parole", [("consumi", ["1 mese di consumi AI"]), ("richieste", ["1 richiesta"]),
                                         ("tutti", ["2 mesi di consumi AI", "1 richiesta"])])
def test_un_istanza_con_consumi_o_richieste_non_si_elimina(client, superuser, con, parole):
    rossi = _istanza()
    if con in ("consumi", "tutti"):
        ConsumoAI.objects.create(istanza=rossi, mese=datetime.date(2026, 11, 1))
    if con == "tutti":
        ConsumoAI.objects.create(istanza=rossi, mese=datetime.date(2026, 12, 1))
    if con in ("richieste", "tutti"):
        Richiesta.objects.create(istanza=rossi, slug="magazzino", nome="Magazzino")
    _non_si_elimina(client, superuser, "istanze", rossi, *parole, "«Attiva»", api=False)     # le istanze non hanno API
    assert ConsumoAI.objects.filter(istanza=rossi).exists() or Richiesta.objects.filter(istanza=rossi).exists()


@pytest.mark.django_db
def test_un_istanza_senza_consumi_ne_richieste_si_elimina(client, superuser):
    _si_elimina(client, "istanze", _istanza())


@pytest.mark.django_db
def test_genera_il_token_chiede_conferma(client, superuser):
    rossi = _istanza()
    vecchio = rossi.nuovo_token()
    url = reverse("rivendita:istanze_bottone", args=[rossi.pk, "genera_token"])
    html = client.get(reverse("rivendita:istanze_dettaglio", args=[rossi.pk])).content.decode()
    assert f'href="{url}" hx-get="{url}"' in html and f'<form method="post" action="{url}">' not in html
    finestra = client.get(url, HTTP_HX_REQUEST="true").content.decode()
    assert "smette subito di funzionare" in finestra and "va riconfigurata" in finestra
    assert Istanza.per_token(vecchio) == rossi                              # aprire la finestra non cambia niente
    r = client.post(url, {"testo": "Il server del cliente è stato rifatto."})
    assert [m.level_tag for m in get_messages(r.wsgi_request)] == ["success"] and Istanza.per_token(vecchio) is None
    nota = Messaggio.objects.get(object_id=rossi.pk, content_type__model="istanza", tipo=Messaggio.NOTA)
    assert nota.corpo == ("Generato un token nuovo: quello di prima non vale più. Perché: Il server del cliente è stato "
                          "rifatto.") and nota.autore == superuser
