"""Parco auto, chi vede che cosa: con «Sola lettura» e «Lavoro» i veicoli assegnati alla propria scheda di Personale e
quelli senza «Assegnato a», con i loro costi, ovunque (liste, schede, filtri, esportazioni, riepilogo, scheda del
dipendente, Ada, API); costi registrati solo su quei veicoli. «Responsabile» vede tutto. I canoni solo a chi vede i
contratti."""
import datetime
import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest
from django.apps import apps
from django.contrib.auth.models import Group, Permission, User

import flotta
from core import ruoli
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi
from flotta.models import ContrattoVeicolo, CostoVeicolo, Veicolo
from personale.models import Dipendente

OGGI = datetime.date.today()
UTENTE, RESPONSABILE, LETTURA = "Parco auto / Utente", "Parco auto / Responsabile", "Parco auto / Lettura"


def _utente(nome, *gruppi):
    u = User.objects.create_user(nome, f"{nome}@example.com", "x")
    u.groups.add(*Group.objects.filter(name__in=gruppi))
    u.user_permissions.add(Permission.objects.get(content_type__app_label="personale", codename="view_dipendente"))
    return User.objects.get(pk=u.pk)


@pytest.fixture
def scena(db):
    m = manifest.leggi(Path(flotta.__file__).parent)
    crea_gruppi(m)
    ruoli.gruppi_del_kernel(m)
    az = Azienda.objects.get(pk=1)
    anna, bruno, lia = _utente("anna", UTENTE), _utente("bruno", UTENTE), _utente("lia", LETTURA)
    ugo, capo = _utente("ugo", UTENTE), _utente("capo", UTENTE, RESPONSABILE)        # ugo senza scheda di Personale
    schede = {u.username: Dipendente.objects.create(azienda=az, nome=u.username.title(), cognome="Prova", utente=u)
              for u in (anna, bruno, lia)}
    scadenza = OGGI + datetime.timedelta(days=10)
    veicoli = {}
    for targa, chi in [("AA111AA", "anna"), ("BB222BB", "bruno"), ("CC333CC", None), ("DD444DD", "lia")]:
        veicoli[targa] = Veicolo.objects.create(azienda=az, targa=targa, modello="Panda", assegnato_a=schede.get(chi),
                                                assicurazione_al=scadenza)
        CostoVeicolo.objects.create(azienda=az, veicolo=veicoli[targa], tipo="multa", importo=Decimal("50"),
                                    dipendente=schede.get(chi))
    return SimpleNamespace(az=az, anna=anna, bruno=bruno, lia=lia, ugo=ugo, capo=capo, schede=schede, v=veicoli)


def _targhe(client, url):
    r = client.get(url)
    assert r.status_code == 200
    return {getattr(obj, "targa", None) or obj.veicolo.targa for obj, _ in r.context["righe"]}


@pytest.mark.parametrize("chi, attese", [
    ("anna", {"AA111AA", "CC333CC"}), ("lia", {"DD444DD", "CC333CC"}), ("ugo", {"CC333CC"}),
    ("capo", {"AA111AA", "BB222BB", "CC333CC", "DD444DD"}),
])
def test_liste_schede_ed_esportazioni_solo_dei_veicoli_che_si_vedono(client, scena, chi, attese):
    """«Lavoro» e «Sola lettura» vedono i veicoli assegnati alla propria scheda e quelli senza «Assegnato a», con i
    loro costi; senza una scheda di Personale solo quelli senza «Assegnato a»; «Responsabile» tutti."""
    client.force_login(getattr(scena, chi))
    assert _targhe(client, "/flotta/veicoli/") == attese
    assert _targhe(client, "/flotta/costi/") == attese
    for targa, v in scena.v.items():
        codice = 200 if targa in attese else 404
        assert client.get(f"/flotta/veicoli/{v.pk}/").status_code == codice
        assert client.get(f"/flotta/costi/{v.costi.get().pk}/").status_code == codice
    esportati = client.get("/flotta/costi/esporta/?formato=csv").content.decode()
    assert {t for t in scena.v if t in esportati} == attese
    pivot = client.get("/flotta/costi/pivot/?riga=veicolo").content.decode()
    assert {t for t in scena.v if t in pivot} == attese


def test_filtro_dei_costi_propone_solo_i_veicoli_che_si_vedono(client, scena):
    """Il filtro della lista dei costi non elenca i veicoli degli altri: con «Lavoro» è «Targa», con le targhe dei
    costi che si vedono; il «Responsabile» ha il filtro «Veicolo» di sempre."""
    client.force_login(scena.anna)
    filtri = {f["campo"]: f for f in client.get("/flotta/costi/").context["filtri"]}
    assert "veicolo" not in filtri
    assert filtri["veicolo__targa"]["label"] == "Targa"
    assert {v for v, _ in filtri["veicolo__targa"]["opzioni"]} == {"AA111AA", "CC333CC"}
    assert _targhe(client, "/flotta/costi/?f_veicolo__targa=CC333CC") == {"CC333CC"}
    client.force_login(scena.capo)
    filtri = {f["campo"]: f for f in client.get("/flotta/costi/").context["filtri"]}
    assert len(filtri["veicolo"]["opzioni"]) == 4 and "veicolo__targa" not in filtri


def test_costi_solo_sui_veicoli_che_si_vedono_e_a_nome_proprio(client, scena):
    """Il form dei costi propone in «Veicolo» solo i veicoli che si vedono e in «Chi» solo sé stessi; un altro veicolo
    o un'altra persona mandati nel POST sono rifiutati."""
    client.force_login(scena.anna)
    form = client.get("/flotta/costi/nuovo/").context["form"]
    assert {v.targa for v in form.fields["veicolo"].queryset} == {"AA111AA", "CC333CC"}
    assert list(form.fields["dipendente"].queryset) == [scena.schede["anna"]]
    dati = {"data": OGGI.isoformat(), "tipo": "carburante", "importo": "60"}
    r = client.post("/flotta/costi/nuovo/", {**dati, "veicolo": scena.v["BB222BB"].pk})
    assert r.status_code == 200 and "veicolo" in r.context["form"].errors
    r = client.post("/flotta/costi/nuovo/", {**dati, "veicolo": scena.v["AA111AA"].pk,
                                             "dipendente": scena.schede["bruno"].pk})
    assert r.status_code == 200 and "dipendente" in r.context["form"].errors
    assert CostoVeicolo.objects.count() == 4
    r = client.post("/flotta/costi/nuovo/", {**dati, "veicolo": scena.v["CC333CC"].pk,
                                             "dipendente": scena.schede["anna"].pk})
    assert r.status_code == 302 and CostoVeicolo.objects.count() == 5
    client.force_login(scena.capo)
    form = client.get("/flotta/costi/nuovo/").context["form"]
    assert form.fields["veicolo"].queryset.count() == 4 and form.fields["dipendente"].queryset.count() == 3


def test_api_come_la_pagina(client, scena):
    """La API legge e scrive con le stesse regole: niente veicoli degli altri, nemmeno per registrarci un costo."""
    from core.models import TokenApi
    _, chiaro = TokenApi.genera(scena.anna, "t")
    auth = {"HTTP_AUTHORIZATION": f"Bearer {chiaro}"}
    r = client.get("/api/v1/flotta/veicoli/", **auth)
    assert {v["targa"] for v in r.json()["results"]} == {"AA111AA", "CC333CC"}
    assert client.get(f"/api/v1/flotta/veicoli/{scena.v['BB222BB'].pk}/", **auth).status_code == 404
    corpo = {"veicolo": scena.v["BB222BB"].pk, "data": OGGI.isoformat(), "tipo": "carburante", "importo": "60"}
    r = client.post("/api/v1/flotta/costi/", json.dumps(corpo), content_type="application/json", **auth)
    assert r.status_code == 422 and CostoVeicolo.objects.count() == 4


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_ada_come_la_pagina(scena):
    """Ada cerca, legge e registra con le regole della vista: i veicoli degli altri non li trova e non ci scrive."""
    from ai import strumenti
    from ai.strumenti import scritture, viste
    contesto = strumenti.Contesto(utente=scena.anna, azienda=scena.az)
    trovati = viste.cerca_record(contesto, "flotta.veicoli", campi=["targa"])
    assert {r["targa"] for r in trovati["risultati"]} == {"AA111AA", "CC333CC"}
    assert viste.cerca_record(contesto, "flotta.costi")["totale"] == 2
    with pytest.raises(strumenti.ErroreStrumento):
        viste.leggi_record(contesto, "flotta.veicoli", scena.v["BB222BB"].pk)
    campi = {"veicolo": scena.v["BB222BB"].pk, "data": OGGI.isoformat(), "tipo": "carburante", "importo": "60"}
    with pytest.raises(strumenti.ErroreStrumento, match="Dati non validi"):
        scritture.anteprima_crea(contesto, "flotta.costi", campi)
    assert scritture.anteprima_crea(contesto, "flotta.costi", {**campi, "veicolo": scena.v["AA111AA"].pk})


def test_veicoli_assegnati_nella_scheda_del_dipendente(client, scena):
    """La riga «Veicoli assegnati:» della scheda di un dipendente mostra solo i veicoli che chi guarda vede."""
    client.force_login(scena.anna)
    assert "AA111AA" in client.get(f"/personale/dipendenti/{scena.schede['anna'].pk}/").content.decode()
    pagina = client.get(f"/personale/dipendenti/{scena.schede['bruno'].pk}/").content.decode()
    assert "Veicoli assegnati" not in pagina and "BB222BB" not in pagina
    client.force_login(scena.capo)
    assert "BB222BB" in client.get(f"/personale/dipendenti/{scena.schede['bruno'].pk}/").content.decode()


def test_canoni_e_totale_solo_a_chi_vede_i_contratti(client, scena):
    """La sezione «Costi del …» mostra «Canoni» e «Totale» solo a chi vede i contratti; agli altri le sole spese. I
    canoni sono quelli caduti fino a oggi: uno al mese dal 1° gennaio."""
    v = scena.v["CC333CC"]
    ContrattoVeicolo.objects.create(azienda=scena.az, veicolo=v, dal=datetime.date(OGGI.year, 1, 1),
                                    al=datetime.date(OGGI.year, 12, 31), canone=Decimal("400"))
    canoni = 400 * OGGI.month
    client.force_login(scena.anna)
    pagina = client.get(f"/flotta/veicoli/{v.pk}/").content.decode()
    assert "<small>Spese</small><strong>50,00 €" in pagina
    assert "<small>Canoni</small>" not in pagina and "<small>Totale</small>" not in pagina and f"{canoni}," not in pagina
    client.force_login(scena.capo)
    pagina = client.get(f"/flotta/veicoli/{v.pk}/").content.decode()
    assert f"<small>Canoni</small><strong>{canoni},00 €" in pagina
    assert f"<small>Totale</small><strong>{canoni + 50},00 €" in pagina


@pytest.mark.parametrize("chi, numero", [("anna", 2), ("lia", 2), ("ugo", 1), ("capo", 4)])
def test_scadenze_nel_riepilogo_solo_dei_veicoli_che_si_vedono(scena, chi, numero):
    """Nel riepilogo arrivano le scadenze dei veicoli che si vedono: con «Lavoro» i propri e quelli senza
    assegnatario, al «Responsabile» tutte."""
    from flotta.riepilogo import voci
    richiesta = SimpleNamespace(user=getattr(scena, chi), azienda=scena.az)
    assert voci(richiesta, OGGI, OGGI)[0]["numero"] == numero


def test_importazione_dei_costi_come_il_form(scena):
    """«Importa da CSV o Excel…» dei costi passa dallo stesso form: una riga su un veicolo che non si vede è un
    errore."""
    from core import importa
    from core.viste import registry
    vista = registry.per_modello(CostoVeicolo)
    richiesta = SimpleNamespace(user=scena.anna, azienda=scena.az)
    oggi = OGGI.strftime("%d/%m/%Y")
    file = (["Veicolo", "Data", "Tipo", "Importo"], [["BB222BB · Panda", oggi, "Carburante o ricarica", "60"],
                                                    ["AA111AA · Panda", oggi, "Carburante o ricarica", "60"]],
            ["veicolo", "data", "tipo", "importo"])
    operazioni, errori = importa.valida(vista, richiesta, *file, False)
    assert [e["riga"] for e in errori] == [2] and len(operazioni) == 1


def test_contratti_solo_dei_veicoli_che_si_vedono(client, scena):
    """Chi vede i contratti senza vedere tutti i veicoli (un permesso dato a mano) legge e registra contratti solo dei
    veicoli che vede, e i canoni solo nella loro scheda."""
    for v in scena.v.values():
        ContrattoVeicolo.objects.create(azienda=scena.az, veicolo=v, dal=datetime.date(OGGI.year, 1, 1),
                                        al=datetime.date(OGGI.year, 12, 31), canone=Decimal("100"))
    scena.anna.user_permissions.add(*Permission.objects.filter(
        content_type__app_label="flotta", codename__in=["view_contrattoveicolo", "add_contrattoveicolo"]))
    client.force_login(User.objects.get(pk=scena.anna.pk))
    assert _targhe(client, "/flotta/contratti/") == {"AA111AA", "CC333CC"}
    assert "<small>Canoni</small>" in client.get(f"/flotta/veicoli/{scena.v['CC333CC'].pk}/").content.decode()
    form = client.get("/flotta/contratti/nuovo/").context["form"]
    assert {v.targa for v in form.fields["veicolo"].queryset} == {"AA111AA", "CC333CC"}
