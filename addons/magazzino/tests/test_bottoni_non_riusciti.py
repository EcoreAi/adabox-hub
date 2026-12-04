"""I pulsanti del Magazzino che non riescono: in rosso nella pagina, 400 con il motivo dalla API, niente di fatto
(kernel 1.27). Prima il motivo arrivava come esito riuscito: in verde nella pagina e con 200 dalla API."""
from decimal import Decimal

import pytest
from django.contrib.messages import get_messages

from core.models import TokenApi
from core.viste import registry
from magazzino import operazioni, qualita_merce, resi
from magazzino.models import (Consegna, ControlloQualita, CostoAccessorio, NonConformita, PuntoControllo, Reso, Ricevimento,
                              RigaConsegna, RigaRicevimento, Viaggio)
from magazzino.tests.test_magazzino import scena  # noqa: F401  (fixture)


@pytest.fixture
def s(scena):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, _ = scena
    return {"azienda": azienda, "magazzino": magazzino, "cliente": cliente, "fornitore": fornitore, "monitor": monitor}


def _ricevimento(s, quantita=10):
    r = Ricevimento.objects.create(azienda=s["azienda"], magazzino=s["magazzino"], fornitore=s["fornitore"])
    RigaRicevimento.objects.create(ricevimento=r, prodotto=s["monitor"], quantita=quantita, costo=Decimal("100"))
    operazioni.ricevi(r)
    return r


def _consegna(s, spedita=True):
    c = Consegna.objects.create(azienda=s["azienda"], magazzino=s["magazzino"], cliente=s["cliente"])
    RigaConsegna.objects.create(consegna=c, prodotto=s["monitor"], quantita=2)
    if spedita:
        _ricevimento(s)
        operazioni.spedisci(c)
    return c


def _controllo_al_ricevimento(s):
    PuntoControllo.objects.create(azienda=s["azienda"], nome="Imballo", fase=PuntoControllo.RICEVIMENTO)
    _ricevimento(s)
    return ControlloQualita.objects.get()


def _non_conformita(s):
    qualita_merce.registra(_controllo_al_ricevimento(s), ControlloQualita.RESPINTO, nota="scatole bagnate")
    nc = NonConformita.objects.get()
    NonConformita.objects.filter(pk=nc.pk).update(quantita=0)
    return nc


def _controllo_rifatto(s):
    PuntoControllo.objects.create(azienda=s["azienda"], nome="Collaudo finale", fase=PuntoControllo.CONSEGNA)
    _ricevimento(s)
    c = _consegna(s, spedita=False)
    operazioni.segna_pronta(c)
    respinto = ControlloQualita.objects.get(consegna=c)
    qualita_merce.registra(respinto, ControlloQualita.RESPINTO, nota="graffiato")
    qualita_merce.rifai(respinto)
    return respinto


def _costo(s, applicabile):
    costo = CostoAccessorio.objects.create(azienda=s["azienda"], descrizione="Trasporto", importo=Decimal("50"),
                                           criterio="valore")
    if applicabile:
        costo.ricevimenti.add(_ricevimento(s))
    return costo


def _reso_autorizzato(s):
    reso = resi.da_consegna(_consegna(s))
    resi.autorizza(reso)
    return reso


def _superato(s):
    c = _controllo_al_ricevimento(s)
    qualita_merce.registra(c, ControlloQualita.SUPERATO)
    return c


# (slug della vista, bottone, il record, il motivo); quelli «da una pagina aperta prima» hanno il bottone che la
# scheda ormai non mostra più: qualcuno ha già fatto l'operazione da un'altra pagina.
NON_RIUSCITI = {
    "spedisci senza righe": ("consegne", "spedisci",
                             lambda s: Consegna.objects.create(azienda=s["azienda"], magazzino=s["magazzino"],
                                                               cliente=s["cliente"]),
                             "La consegna non ha righe."),
    "ricevi senza righe": ("ricevimenti", "ricevi",
                           lambda s: Ricevimento.objects.create(azienda=s["azienda"], magazzino=s["magazzino"],
                                                                fornitore=s["fornitore"]),
                           "Il ricevimento non ha righe."),
    "autorizza un reso senza righe": ("resi", "autorizza",
                                      lambda s: Reso.objects.create(azienda=s["azienda"], cliente=s["cliente"],
                                                                    magazzino=s["magazzino"]),
                                      "Il reso non ha righe."),
    "nota di credito senza fattura": ("resi", "nota_di_credito", _reso_autorizzato,
                                      "Non trovo la fattura del reso: la nota di credito va fatta a mano dalla fattura."),
    "applica senza ricevimenti": ("accessori", "applica", lambda s: _costo(s, applicabile=False),
                                  "Scegli almeno un ricevimento già ricevuto."),
    "respingi senza note": ("controlli", "respingi", _controllo_al_ricevimento,
                            "Scrivi che cosa non va. (scrivilo nelle note con «Modifica»)"),
    "scarta senza quantità": ("non-conformita", "scarta", _non_conformita,
                              "La quantità della non conformità deve essere positiva."),
    "parti senza tappe": ("viaggi", "parti",
                          lambda s: Viaggio.objects.create(azienda=s["azienda"], magazzino=s["magazzino"], mezzo="Furgone"),
                          "Aggiungi almeno una consegna."),
}
DA_UNA_PAGINA_APERTA_PRIMA = {
    "annulla una consegna spedita": ("consegne", "annulla", _consegna, "Solo una consegna da spedire si annulla."),
    "leggi i codici di una consegna spedita": ("consegne", "leggi_codici", _consegna, "Il documento non è più da evadere."),
    "reso da una consegna non spedita": ("consegne", "reso", lambda s: _consegna(s, spedita=False),
                                         "Il reso si fa da una consegna già spedita."),
    "annulla un ricevimento ricevuto": ("ricevimenti", "annulla", _ricevimento,
                                        "Solo un ricevimento da ricevere si annulla."),
    "annulla un costo non applicato": ("accessori", "annulla", lambda s: _costo(s, applicabile=False),
                                       "Il costo non è applicato."),
    "supera un controllo già superato": ("controlli", "supera", _superato, "Il controllo è già registrato."),
    "rifai un controllo già rifatto": ("controlli", "rifai", _controllo_rifatto, "Il controllo è già stato rifatto."),
}


def _premi(client, utente, slug, nome, obj):
    """Il bottone dalla pagina e dalla API: (risposta della pagina, risposta della API)."""
    pagina = client.post(f"/magazzino/{slug}/{obj.pk}/bottone/{nome}/")
    _, token = TokenApi.genera(utente, "t")
    api = client.post(f"/api/v1/magazzino/{slug}/{obj.pk}/azioni/{nome}/", HTTP_AUTHORIZATION=f"Bearer {token}")
    return pagina, api


def _non_riuscito(pagina, api, slug, obj, motivo):
    assert pagina.status_code == 302 and pagina["Location"] == f"/magazzino/{slug}/{obj.pk}/"
    assert [(m.level_tag, str(m)) for m in get_messages(pagina.wsgi_request)] == [("error", motivo)]
    assert api.status_code == 400 and api.json() == {"detail": motivo}


@pytest.mark.parametrize("caso", NON_RIUSCITI)
def test_bottone_non_riuscito(client, superuser, s, caso):
    slug, nome, crea, motivo = NON_RIUSCITI[caso]
    obj = crea(s)
    prima = type(obj).objects.filter(pk=obj.pk).values().get()
    pagina, api = _premi(client, superuser, slug, nome, obj)
    _non_riuscito(pagina, api, slug, obj, motivo)
    assert type(obj).objects.filter(pk=obj.pk).values().get() == prima                    # niente di fatto


@pytest.mark.parametrize("caso", DA_UNA_PAGINA_APERTA_PRIMA)
def test_bottone_da_una_pagina_aperta_prima(client, superuser, s, monkeypatch, caso):
    slug, nome, crea, motivo = DA_UNA_PAGINA_APERTA_PRIMA[caso]
    obj = crea(s)
    vista = registry.per_modello(type(obj))
    monkeypatch.setattr(vista, "get_buttons", lambda request, o: [(nome, vista.etichetta_metodo(nome))])
    prima = type(obj).objects.filter(pk=obj.pk).values().get()
    pagina, api = _premi(client, superuser, slug, nome, obj)
    _non_riuscito(pagina, api, slug, obj, motivo)
    assert type(obj).objects.filter(pk=obj.pk).values().get() == prima


def test_fattura_differita_non_riuscita(client, superuser, s):
    """L'azione dalla lista, su una consegna non ancora spedita: in rosso, e nessuna fattura."""
    from fatturazione.models import Fattura
    c = _consegna(s, spedita=False)
    r = client.post("/magazzino/consegne/azione/fattura_differita/", {"pk": [c.pk]})
    assert r.status_code == 302 and r["Location"] == "/magazzino/consegne/"
    assert [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [
        ("error", "Si fatturano solo le consegne già spedite, con il DDT.")]
    assert not Fattura.objects.exists()


def test_respingi_con_le_note_non_ripete_il_suggerimento(client, superuser, s, monkeypatch):
    """Il suggerimento di scrivere le note è solo per chi non le ha scritte."""
    c = _superato(s)
    vista = registry.per_modello(ControlloQualita)
    monkeypatch.setattr(vista, "get_buttons", lambda request, o: [("respingi", "Respinto")])
    ControlloQualita.objects.filter(pk=c.pk).update(nota="scatole bagnate")
    pagina, api = _premi(client, superuser, "controlli", "respingi", c)
    _non_riuscito(pagina, api, "controlli", c, "Il controllo è già registrato.")
