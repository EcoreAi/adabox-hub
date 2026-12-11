"""Le richieste sul portale: non si modificano né si eliminano (si rifiutano), i pulsanti chiedono conferma, «Approva e
attiva» vuole un pacchetto pubblicato, e una suite non più nel catalogo o un modulo su misura si segnano rifiutati, così
l'istanza chiude la richiesta."""
import datetime

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from core import licenza
from core.models import Messaggio, RichiestaModulo, TokenApi
from core.registry import sincronia
from rivendita.models import Istanza, ModuloVendibile, Pacchetto, Piano, Richiesta, Suite
from rivendita.tests.test_portale import _post, _pubblica, portale, scena  # noqa: F401  (fixture)


def _richiesta(tipo=Richiesta.INSTALLAZIONE, slug="magazzino", nome="Magazzino"):
    istanza = Istanza.objects.create(cliente="Rossi Srl", piano=Piano.objects.get_or_create(nome="Base")[0],
                                     scadenza=timezone.localdate() + datetime.timedelta(days=365))
    return Richiesta.objects.create(istanza=istanza, slug=slug, nome=nome, tipo=tipo)


@pytest.mark.django_db
def test_una_richiesta_non_ha_modifica_ma_ha_i_pulsanti(client, superuser):
    richiesta = _richiesta()
    html = client.get(reverse("rivendita:richieste_dettaglio", args=[richiesta.pk])).content.decode()
    assert reverse("rivendita:richieste_modifica", args=[richiesta.pk]) not in html
    assert "Approva e attiva" in html and "Rifiuta" in html                    # i pulsanti restano
    assert client.get(reverse("rivendita:richieste_modifica", args=[richiesta.pk])).status_code == 403


@pytest.mark.django_db
def test_una_richiesta_non_si_elimina(client, superuser):
    richiesta = _richiesta()
    html = client.get(reverse("rivendita:richieste_dettaglio", args=[richiesta.pk])).content.decode()
    assert reverse("rivendita:richieste_elimina", args=[richiesta.pk]) not in html
    assert client.post(reverse("rivendita:richieste_elimina", args=[richiesta.pk])).status_code == 403
    _, token = TokenApi.genera(superuser, "t")
    assert client.delete(f"/api/v1/rivendita/richieste/{richiesta.pk}/", HTTP_AUTHORIZATION=f"Bearer {token}").status_code == 403
    assert Richiesta.objects.filter(pk=richiesta.pk).exists()


@pytest.mark.django_db
@pytest.mark.parametrize("tipo, bottone, parole", [
    (Richiesta.INSTALLAZIONE, "approva", "entra subito nella licenza"),
    (Richiesta.DEMO, "gestita", "La richiesta di demo si chiude"),
    (Richiesta.INSTALLAZIONE, "rifiuta", "si chiude come rifiutata")])
def test_i_pulsanti_chiedono_conferma(client, superuser, portale, tmp_path, tipo, bottone, parole):  # noqa: F811
    _pubblica(tmp_path, portale, "magazzino")
    richiesta = _richiesta(tipo)
    url = reverse("rivendita:richieste_bottone", args=[richiesta.pk, bottone])
    html = client.get(reverse("rivendita:richieste_dettaglio", args=[richiesta.pk])).content.decode()
    assert f'href="{url}" hx-get="{url}"' in html and f'<form method="post" action="{url}">' not in html
    assert parole in client.get(url, HTTP_HX_REQUEST="true").content.decode()
    richiesta.refresh_from_db()
    assert richiesta.stato == Richiesta.NUOVA                                 # aprire la finestra non decide niente
    r = client.post(url, {"testo": "Sentito al telefono."})
    assert [m.level_tag for m in get_messages(r.wsgi_request)] == ["success"]
    richiesta.refresh_from_db()
    assert richiesta.stato != Richiesta.NUOVA
    nota = Messaggio.objects.get(object_id=richiesta.pk, content_type__model="richiesta", tipo=Messaggio.NOTA)
    assert nota.corpo.endswith("Nota: Sentito al telefono.") and nota.autore == superuser


@pytest.mark.django_db
def test_approva_e_attiva_vuole_un_pacchetto_pubblicato(client, superuser, portale, tmp_path):  # noqa: F811
    richiesta = _richiesta()
    ModuloVendibile.objects.create(slug="magazzino", nome="Magazzino")       # in vendita, ma senza pacchetti
    url = reverse("rivendita:richieste_bottone", args=[richiesta.pk, "approva"])
    r = client.post(url)
    [(livello, testo)] = [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]
    assert livello == "error" and testo.startswith("Magazzino non ha un pacchetto pubblicato")
    pacchetto = _pubblica(tmp_path, portale, "magazzino")
    Pacchetto.objects.filter(pk=pacchetto.pk).update(pubblicato=False)        # una versione ritirata non basta
    client.post(url)
    richiesta.refresh_from_db()
    assert richiesta.stato == Richiesta.NUOVA and not richiesta.istanza.moduli_extra.exists()
    Pacchetto.objects.filter(pk=pacchetto.pk).update(pubblicato=True)
    client.post(url)
    richiesta.refresh_from_db()
    assert richiesta.stato == Richiesta.APPROVATA and richiesta.istanza.moduli_extra.filter(slug="magazzino").exists()


@pytest.mark.django_db
def test_una_suite_non_piu_nel_catalogo_si_segna_rifiutata_e_l_istanza_la_chiude(client, scena):  # noqa: F811
    istanza, token = scena
    Suite.objects.create(nome="Nascosta", slug="nascosta", in_catalogo=False)
    nascosta = RichiestaModulo.objects.create(slug="nascosta", nome="Nascosta", tipo=RichiestaModulo.SUITE)
    sparita = RichiestaModulo.objects.create(slug="sparita", nome="Sparita", tipo=RichiestaModulo.SUITE)
    risposta = _post(client, token, sincronia._rapporto()).json()
    assert sorted(risposta["ricevute"]) == sorted([nascosta.pk, sparita.pk])
    assert risposta["suite_rifiutate"] == ["nascosta", "sparita"]
    assert sorted(Richiesta.objects.filter(stato=Richiesta.RIFIUTATA).values_list("nome", flat=True)) == ["Nascosta",
                                                                                                           "Sparita"]
    sincronia._aggiorna_richieste(licenza.leggi(sincronia._verifica(risposta)[0]), risposta)
    assert set(RichiestaModulo.objects.values_list("stato", flat=True)) == {RichiestaModulo.RIFIUTATA}


@pytest.mark.django_db
@pytest.mark.parametrize("tipo", [RichiestaModulo.INSTALLAZIONE, RichiestaModulo.DEMO])
def test_un_modulo_su_misura_si_segna_rifiutato_e_l_istanza_lo_chiude(client, scena, portale, tmp_path, tipo):  # noqa: F811
    """Un modulo su misura non si chiede: il portale conferma la richiesta come ricevuta, la segna rifiutata e l'istanza
    la chiude, invece di rimandarla a ogni sincronizzazione."""
    istanza, token = scena
    _pubblica(tmp_path, portale, "bolle_rossi", su_misura=True)
    chiesta = RichiestaModulo.objects.create(slug="bolle_rossi", nome="Bolle", tipo=tipo)
    risposta = _post(client, token, sincronia._rapporto()).json()
    assert risposta["ricevute"] == [chiesta.pk]
    assert risposta["demo_rifiutate" if tipo == RichiestaModulo.DEMO else "rifiutate"] == ["bolle_rossi"]
    richiesta = Richiesta.objects.get(slug="bolle_rossi")
    assert richiesta.stato == Richiesta.RIFIUTATA and richiesta.decisa_il is not None and richiesta.tipo == tipo
    assert Messaggio.objects.filter(object_id=richiesta.pk, content_type__model="richiesta", tipo=Messaggio.SISTEMA,
                                    corpo__startswith="Rifiutata dal portale: il modulo è su misura").exists()
    assert not istanza.moduli_extra.exists()
    RichiestaModulo.objects.filter(pk__in=risposta["ricevute"]).update(consegnata=True)
    sincronia._aggiorna_richieste(licenza.leggi(sincronia._verifica(risposta)[0]), risposta)
    chiesta.refresh_from_db()
    assert chiesta.stato == RichiestaModulo.RIFIUTATA and chiesta.consegnata


def _sincronizza(client, token):
    """Un giro dell'istanza verso il portale, senza la rete: rapporto, risposta, esito delle richieste."""
    risposta = _post(client, token, sincronia._rapporto()).json()
    RichiestaModulo.objects.filter(pk__in=risposta["ricevute"]).update(consegnata=True)
    sincronia._aggiorna_richieste(licenza.leggi(sincronia._verifica(risposta)[0]), risposta)
    return risposta


@pytest.mark.django_db
@pytest.mark.parametrize("bottone, esito", [("gestita", RichiestaModulo.EVASA), ("rifiuta", RichiestaModulo.RIFIUTATA)])
def test_la_demo_decisa_si_chiude_sull_istanza_che_ne_puo_chiedere_un_altra(client, superuser, scena, bottone, esito):  # noqa: F811
    istanza, token = scena
    demo = RichiestaModulo.objects.create(slug="premium", nome="Premium", tipo=RichiestaModulo.DEMO)
    assert _sincronizza(client, token)["demo_gestite"] == []
    richiesta = Richiesta.objects.get(tipo=Richiesta.DEMO)
    demo.refresh_from_db()
    assert demo.stato == RichiestaModulo.INVIATA and demo.consegnata             # in attesa: il portale non ha deciso
    client.post(reverse("rivendita:richieste_bottone", args=[richiesta.pk, bottone]))
    _sincronizza(client, token)
    demo.refresh_from_db()
    assert demo.stato == esito
    # il cliente ne chiede un'altra: sul portale arriva come nuova, e sull'istanza resta aperta
    seconda = RichiestaModulo.objects.create(slug="premium", nome="Premium", tipo=RichiestaModulo.DEMO)
    risposta = _sincronizza(client, token)
    assert "premium" not in risposta["demo_gestite"] + risposta["demo_rifiutate"]
    assert Richiesta.objects.filter(tipo=Richiesta.DEMO, stato=Richiesta.NUOVA).count() == 1
    seconda.refresh_from_db()
    assert seconda.stato == RichiestaModulo.INVIATA


@pytest.mark.django_db
def test_un_installazione_rifiutata_non_chiude_la_demo_chiesta_dopo(client, superuser, scena):  # noqa: F811
    istanza, token = scena
    Richiesta.objects.create(istanza=istanza, slug="premium", nome="Premium", stato=Richiesta.RIFIUTATA)
    demo = RichiestaModulo.objects.create(slug="premium", nome="Premium", tipo=RichiestaModulo.DEMO)
    assert _sincronizza(client, token)["rifiutate"] == ["premium"]
    demo.refresh_from_db()
    assert demo.stato == RichiestaModulo.INVIATA
