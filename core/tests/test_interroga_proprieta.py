"""Interrogazioni sui campi personalizzati («prop_<nome>»): Ada, Analisi e le chat esterne li filtrano, li raggruppano
e li contano come i campi della vista, ma solo quelli che la persona vede (per tutte le aziende e della sua). Non si
sommano. E l'ordine dei risultati di Ada vale solo per i campi per cui si raggruppa."""
import pytest
from django.apps import apps
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType

from core.models import Azienda, CampoPersonalizzato
from core.viste import registry
from core.viste.interroga import ErroreInterrogazione, aggrega, richiesta_di

pytestmark = pytest.mark.django_db


@pytest.fixture
def scena():
    azienda, altra = Azienda.objects.get(pk=1), Azienda.objects.create(nome="Altra Srl")
    tipo = ContentType.objects.get_for_model(Azienda)
    CampoPersonalizzato.objects.create(modello=tipo, nome="settore", label="Settore", tipo="scelta",
                                       scelte="edile|Edilizia\nlegno|Legno")
    CampoPersonalizzato.objects.create(modello=tipo, nome="dipendenti", label="Dipendenti", tipo="intero")
    CampoPersonalizzato.objects.create(modello=tipo, nome="zona", label="Zona", azienda=altra)    # solo dell'altra
    for nome, valori in (("Uno", {"settore": "edile", "dipendenti": 12}), ("Due", {"settore": "edile", "dipendenti": 3}),
                         ("Tre", {"settore": "legno", "dipendenti": None}), ("Quattro", {"settore": None})):
        Azienda.objects.create(nome=f"PROVA {nome}", proprieta=valori)
    root = User.objects.create_superuser("root", "r@example.com", "x")
    root.profilo.aziende.set([azienda, altra])
    return richiesta_di(User.objects.get(pk=root.pk), azienda)


def _vista():
    return registry.per_modello(Azienda)


def _conta(request, **filtri):
    return aggrega(_vista(), request, filtri={**filtri, "nome__istartswith": "PROVA"})["totale"]


def test_si_filtrano_per_valore_operatore_e_vuoto(scena):
    assert _conta(scena, prop_settore="edile") == 2
    assert _conta(scena, prop_settore__in=["edile", "legno"]) == 3
    assert _conta(scena, prop_dipendenti__gte="10") == 1          # il numero scritto come testo vale lo stesso
    assert _conta(scena, prop_settore__isnull=True) == 1          # «Quattro»: il campo lasciato vuoto
    assert _conta(scena, prop_dipendenti__isnull=True) == 2       # vuoto («Tre») o mai scritto («Quattro»)
    assert _conta(scena, prop_dipendenti__isnull=False) == 2


def test_si_raggruppano_con_i_nomi_delle_scelte(scena):
    r = aggrega(_vista(), scena, per="prop_settore", filtri={"nome__istartswith": "PROVA"})
    assert {g["gruppo"]: g["valore"] for g in r["gruppi"]} == {"Edilizia": 2, "Legno": 1, "—": 1}


def test_solo_quelli_che_la_persona_vede_e_non_si_sommano(scena):
    with pytest.raises(ErroreInterrogazione, match="«prop_zona»"):        # di un'altra azienda
        _conta(scena, prop_zona="nord")
    with pytest.raises(ErroreInterrogazione, match="si contano"):
        aggrega(_vista(), scena, misura="sum:prop_dipendenti")
    with pytest.raises(ErroreInterrogazione, match="si raggruppa per valore"):
        aggrega(_vista(), scena, per="prop_settore:mese")
    altra = richiesta_di(scena.user, Azienda.objects.get(nome="Altra Srl"))
    assert _conta(altra, prop_zona__isnull=True) == 4                  # nell'altra azienda c'è


def test_ada_li_descrive_li_usa_e_ordina_solo_per_i_campi_raggruppabili(scena):
    if not apps.is_installed("ai"):
        pytest.skip("serve l'Assistente AI")
    from ai import strumenti
    from ai.strumenti import viste
    contesto = strumenti.Contesto(utente=scena.user, azienda=scena.azienda)
    descritti = {c["campo"]: c for c in viste.descrivi_vista(contesto, "core.aziende")["campi_personalizzati"]}
    assert set(descritti) == {"prop_settore", "prop_dipendenti"}
    assert descritti["prop_settore"]["scelte"] == {"edile": "Edilizia", "legno": "Legno"}
    r = viste.aggrega_record(contesto, "core.aziende", per="prop_settore", filtri={"nome__istartswith": "PROVA"})
    assert {g["gruppo"]: g["valore"] for g in r["gruppi"]}["Edilizia"] == 2
    r = viste.cerca_record(contesto, "core.aziende", filtri={"nome__istartswith": "PROVA", "prop_dipendenti__gte": 1},
                           ordina="-prop_dipendenti", campi=["nome"])
    assert [x["nome"] for x in r["risultati"]] == ["PROVA Uno", "PROVA Due"]
    with pytest.raises((strumenti.ErroreStrumento, ErroreInterrogazione), match="chiuso_fino_al"):
        viste.cerca_record(contesto, "core.aziende", ordina="chiuso_fino_al")     # campo interno: non si ordina


def test_raggruppati_per_utente_e_per_si_no(scena):
    tipo = ContentType.objects.get_for_model(Azienda)
    CampoPersonalizzato.objects.create(modello=tipo, nome="referente", label="Referente", tipo="utente")
    CampoPersonalizzato.objects.create(modello=tipo, nome="estero", label="Estero", tipo="booleano")
    mario = User.objects.create_user("mario", first_name="Mario", last_name="Rossi")
    for a, (referente, estero) in zip(Azienda.objects.filter(nome__startswith="PROVA").order_by("pk"),
                                      ((mario.pk, True), (mario.pk, False), (None, None), (None, False))):
        a.proprieta = {**a.proprieta, "referente": referente, "estero": estero}
        a.save()
    gruppi = lambda per: {g["gruppo"]: g["valore"] for g in aggrega(                             # noqa: E731
        _vista(), scena, per=per, filtri={"nome__istartswith": "PROVA"})["gruppi"]}
    assert gruppi("prop_referente") == {"Mario Rossi": 2, "—": 2}
    assert gruppi("prop_estero") == {"sì": 1, "no": 2, "—": 1}
    assert _conta(scena, prop_estero="no") == 2 and _conta(scena, prop_referente=str(mario.pk)) == 2
