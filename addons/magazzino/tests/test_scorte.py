"""Scorte per magazzino e previsto: la pagina Giacenze mostra impegnato, in arrivo e previsto; il riordino guarda il
singolo magazzino dove c'è una scorta per magazzino e crea la richiesta con il magazzino nella riga."""
from decimal import Decimal

import pytest
from django.contrib.auth.models import User

from acquisti import riordino
from magazzino import operazioni
from magazzino.models import Consegna, Magazzino, Ricevimento, RigaConsegna, RigaRicevimento, ScortaMagazzino
from magazzino.tests.test_magazzino import scena  # noqa: F401  (fixture)


@pytest.fixture
def s(scena):  # noqa: F811
    azienda, magazzino, cliente, fornitore, monitor, corso = scena
    negozio = Magazzino.objects.create(azienda=azienda, nome="Negozio")
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=20)
    operazioni.ricevi(r)
    c = Consegna.objects.create(azienda=azienda, magazzino=magazzino, cliente=cliente)
    RigaConsegna.objects.create(consegna=c, prodotto=monitor, quantita=4)
    arrivo = Ricevimento.objects.create(azienda=azienda, magazzino=negozio, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=arrivo, prodotto=monitor, quantita=1)
    return {"azienda": azienda, "magazzino": magazzino, "negozio": negozio, "monitor": monitor, "fornitore": fornitore}


def test_giacenze_con_previsto(client, s):
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    html = client.get("/magazzino/giacenze/").content.decode()
    assert "Previsto" in html and "Impegnato" in html
    from magazzino.pagine import situazione
    richiesta = type("R", (), {"user": User.objects.get(username="root"), "azienda": s["azienda"]})()
    _, righe = situazione(richiesta)
    r = next(x for x in righe if x["prodotto"] == s["monitor"])
    assert (r["totale"], r["impegnato"], r["in_arrivo"], r["previsto"]) == (20, 4, 1, 17)
    ScortaMagazzino.objects.create(azienda=s["azienda"], magazzino=s["negozio"], prodotto=s["monitor"], punto_riordino=3, scorta_obiettivo=5)
    _, righe = situazione(richiesta, solo_sotto_scorta=True)
    assert righe[0]["sotto_magazzino"] == ["Negozio"]                  # nel negozio: 0 + 1 in arrivo < 3


@pytest.mark.parametrize("stato, conta", [("bozza", False), ("da_approvare", False), ("inviato", True)])
def test_in_arrivo_solo_gli_ordini_inviati(s, stato, conta):
    """Nelle Giacenze una richiesta ancora da inviare o da approvare non è merce in arrivo: non fa sembrare coperto il
    prodotto. Il riordino di Acquisti la conta ancora, per non richiedere due volte la stessa merce."""
    from acquisti.models import OrdineAcquisto, RigaAcquisto
    from magazzino.models import impegni_e_arrivi
    from magazzino.pagine import situazione
    ordine = OrdineAcquisto.objects.create(azienda=s["azienda"], fornitore=s["fornitore"], stato=stato)
    RigaAcquisto.objects.create(ordine=ordine, prodotto=s["monitor"], quantita=7)
    richiesta = type("R", (), {"user": User.objects.create_superuser("root", "r@x.it", "x"), "azienda": s["azienda"]})()
    _, righe = situazione(richiesta)
    r = next(x for x in righe if x["prodotto"] == s["monitor"])
    assert r["in_arrivo"] == (1 + 7 if conta else 1)                  # 1 è il ricevimento da ricevere nel negozio
    _, arrivi = impegni_e_arrivi(s["azienda"])
    assert arrivi[(s["monitor"].pk, s["magazzino"].pk)] == 7


def test_riordino_per_magazzino(client, s):
    ScortaMagazzino.objects.create(azienda=s["azienda"], magazzino=s["negozio"], prodotto=s["monitor"], punto_riordino=3, scorta_obiettivo=5)
    ScortaMagazzino.objects.create(azienda=s["azienda"], magazzino=s["magazzino"], prodotto=s["monitor"], punto_riordino=10, scorta_obiettivo=30)
    voci = riordino.proposte(s["azienda"])
    assert [(v["magazzino"].nome, v["previsto"], v["quantita"]) for v in voci] == [("Negozio", Decimal(1), Decimal(4))]   # la sede ne ha 16
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert "in Negozio" in client.get("/acquisti/riordino/").content.decode()
    voci[0]["fornitore"] = s["fornitore"]
    ordine, = riordino.crea_richieste(s["azienda"], voci)
    assert "per Negozio" in ordine.righe.get().descrizione


def test_barra_sotto_scorta_nel_grafico(scena, superuser):  # noqa: F811
    """T53: sotto il punto di riordino (10) ma sopra la scorta minima (2), la barra vale i pezzi mancanti, non 0."""
    from core import misure
    from core.viste.interroga import richiesta_di
    from magazzino.dashboard import kpi
    azienda, magazzino, _, fornitore, monitor, _ = scena
    monitor.scorta_minima = 2
    monitor.save()
    ScortaMagazzino.objects.create(azienda=azienda, magazzino=magazzino, prodotto=monitor, punto_riordino=10, scorta_obiettivo=20)
    r = Ricevimento.objects.create(azienda=azienda, magazzino=magazzino, fornitore=fornitore)
    RigaRicevimento.objects.create(ricevimento=r, prodotto=monitor, quantita=5)
    operazioni.ricevi(r)
    richiesta = richiesta_di(superuser)
    assert misure.calcola("magazzino.sotto_scorta", richiesta)["gruppi"][0]["valore"] == 5     # anche per Ada
    dati = kpi(richiesta)
    assert dati["kpi"][0]["valore"] == 1
    assert dati["grafici"][0]["dati"] == [("Monitor", 5.0)]            # 10 - 5


def test_chi_lavora_in_magazzino_vede_le_stesse_soglie(client, s):
    """Le soglie «Riordina sotto» si leggevano con i permessi di chi guarda: «Magazzino / Operatore» (il livello «Lavoro»)
    non ha il permesso di vedere le scorte per magazzino e trovava meno prodotti sotto scorta del responsabile."""
    from pathlib import Path

    from django.contrib.auth.models import Group

    import magazzino
    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    from magazzino.pagine import situazione
    crea_gruppi(manifest.leggi(Path(magazzino.__file__).parent))
    ScortaMagazzino.objects.create(azienda=s["azienda"], magazzino=s["negozio"], prodotto=s["monitor"], punto_riordino=3, scorta_obiettivo=5)
    operatore = User.objects.create_user("op", "op@x.it", "x")
    from django.contrib.auth.models import Permission
    operatore.groups.add(Group.objects.get(name="Magazzino / Operatore"))
    operatore.user_permissions.add(Permission.objects.get(codename="view_prodotto"))      # dal ruolo dei Prodotti
    operatore.profilo.aziende.set([s["azienda"]])
    operatore = User.objects.get(pk=operatore.pk)
    assert not operatore.has_perm("magazzino.view_scortamagazzino")
    richiesta = type("R", (), {"user": operatore, "azienda": s["azienda"]})()
    _, righe = situazione(richiesta, solo_sotto_scorta=True)
    assert [r["sotto_magazzino"] for r in righe] == [["Negozio"]]
    lettore = User.objects.create_user("lettore", "l@x.it", "x")             # «Rettifica» solo a chi può rettificare
    lettore.user_permissions.add(*Permission.objects.filter(codename__in=["view_movimento", "view_prodotto"]))
    lettore.profilo.aziende.set([s["azienda"]])
    client.force_login(User.objects.get(pk=lettore.pk))
    pagina = client.get("/magazzino/giacenze/").content.decode()
    assert "Giacenze" in pagina and "Rettifica</a>" not in pagina
