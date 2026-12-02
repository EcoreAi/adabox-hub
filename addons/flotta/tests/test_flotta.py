"""Parco auto: targa normalizzata, scadenze in arrivo e scadute, costi che aggiornano i km, canoni nell'anno, pagine."""
import datetime
from decimal import Decimal

import pytest
from django.contrib.auth.models import User

from core.models import Azienda
from flotta.models import ContrattoVeicolo, CostoVeicolo, Veicolo, riepilogo_costi
from personale.models import Dipendente

OGGI = datetime.date.today()


@pytest.fixture
def s(db):
    azienda = Azienda.objects.get(pk=1)
    mario = Dipendente.objects.create(azienda=azienda, nome="Mario", cognome="Rossi")
    v = Veicolo(azienda=azienda, targa="ab 123 cd", modello="Panda", assegnato_a=mario, km=10000,
                assicurazione_al=OGGI + datetime.timedelta(days=10), revisione_al=OGGI - datetime.timedelta(days=1), tagliando_km=10300)
    v.full_clean()
    v.save()
    return {"azienda": azienda, "v": v, "mario": mario}


def test_scadenze_costi_canoni(s):
    v = s["v"]
    assert v.targa == "AB123CD"
    nomi = {n: scaduta for n, _, scaduta in v.scadenze()}
    assert nomi == {"Assicurazione": False, "Revisione": True, "Tagliando ai km": False}
    CostoVeicolo.objects.create(azienda=s["azienda"], veicolo=v, tipo="carburante", importo=Decimal("60"), km=10450)
    v.refresh_from_db()
    assert v.km == 10450 and any(n == "Tagliando ai km" and sc for n, _, sc in v.scadenze())
    ContrattoVeicolo.objects.create(azienda=s["azienda"], veicolo=v, dal=datetime.date(OGGI.year, 1, 1), al=datetime.date(OGGI.year + 2, 12, 31),
                                    canone=Decimal("400"))
    r = riepilogo_costi(v)
    assert r["canoni"] == Decimal("4800") and r["totale"] == Decimal("4860")


def test_pagine(client, s):
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    assert "Costi del" in client.get(f"/flotta/veicoli/{s['v'].pk}/").content.decode()
    assert "AB123CD" in client.get(f"/personale/dipendenti/{s['mario'].pk}/").content.decode()
    from flotta.riepilogo import voci
    richiesta = type("R", (), {"user": User.objects.get(username="root"), "azienda": s["azienda"]})()
    assert voci(richiesta, OGGI, OGGI)[0]["numero"] == 3


def test_canoni_un_mese_per_canone_dalla_data_di_inizio(s):
    """Un contratto di 12 mesi che parte il 15 conta 12 canoni, non 13: il canone cade ogni mese nel giorno
    d'inizio (l'ultimo giorno nei mesi più corti) e va nell'anno in cui cade."""
    v, az = s["v"], s["azienda"]
    ContrattoVeicolo.objects.create(azienda=az, veicolo=v, dal=datetime.date(2025, 12, 15), al=datetime.date(2026, 12, 14),
                                    canone=Decimal("100"))
    assert riepilogo_costi(v, 2025)["canoni"] == Decimal("100")
    assert riepilogo_costi(v, 2026)["canoni"] == Decimal("1100")
    ContrattoVeicolo.objects.create(azienda=az, veicolo=v, dal=datetime.date(2027, 1, 31), al=datetime.date(2027, 3, 30),
                                    canone=Decimal("10"))
    assert riepilogo_costi(v, 2027)["canoni"] == Decimal("20")          # 31/01 e 28/02; il 31/03 è dopo la fine
    ContrattoVeicolo.objects.create(azienda=az, veicolo=v, dal=datetime.date(2028, 1, 1), al=datetime.date(2028, 3, 15),
                                    canone=Decimal("1"))
    assert riepilogo_costi(v, 2028)["canoni"] == Decimal("3")           # marzo comincia nel contratto: conta


# ---------- importazione dei veicoli (core.importa)

IMPORTA = "/flotta/veicoli/importa/"


@pytest.fixture
def importatore(client, s, settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))

    def carica(testo):
        from django.core.files.uploadedfile import SimpleUploadedFile
        r = client.post(IMPORTA, {"fase": "carica", "file": SimpleUploadedFile("veicoli.csv", testo.encode())})
        return {f"col_{i}": scelto for i, _, scelto in r.context["intestazioni"]}
    return carica


def test_import_senza_colonne_usa_i_predefiniti(client, importatore):
    """Senza le colonne «In uso», «Possesso» e «Chilometri» il veicolo nuovo prende i valori di partenza del modello,
    come dal form: in uso, di proprietà, 0 km. Prima nasceva non in uso (o la riga si fermava su possesso e km)."""
    mappa = importatore("Targa;Marca e modello\nzz 999 zz;Punto\n")
    r = client.post(IMPORTA, {"fase": "prova", **mappa})
    assert (r.context["n_errori"], r.context["nuovi"]) == (0, 1)
    assert client.post(IMPORTA, {"fase": "importa", **mappa}).status_code == 302
    v = Veicolo.objects.get(targa="ZZ999ZZ")
    assert (v.attivo, v.tipo_possesso, v.km) == (True, Veicolo.PROPRIETA, 0)


def test_import_aggiorna_la_targa_scritta_diversamente(client, importatore, s):
    """«ab 123 cd» è la AB123CD che c'è già: con «Aggiorna» la si aggiorna, non si prova a crearne un'altra."""
    mappa = importatore("Targa;Marca e modello;Possesso;Chilometri\nab 123 cd;Panda 4x4;Di proprietà;12000\n")
    r = client.post(IMPORTA, {"fase": "prova", "aggiorna": "1", **mappa})
    assert (r.context["n_errori"], r.context["nuovi"], r.context["aggiornati"]) == (0, 0, 1)
    assert client.post(IMPORTA, {"fase": "importa", "aggiorna": "1", **mappa}).status_code == 302
    v = Veicolo.objects.get()
    assert (v.pk, v.targa, v.modello, v.km) == (s["v"].pk, "AB123CD", "Panda 4x4", 12000)


def test_import_targa_doppia_si_ferma_alla_prova(client, importatore, s):
    """Una targa già presente (senza «Aggiorna») o ripetuta nel file: la prova a secco lo dice e «Importa» non salva
    nulla, senza errore 500."""
    mappa = importatore("Targa;Marca e modello;Possesso;Chilometri\nAB 123 CD;Altra Panda;Leasing;0\nzz 1;Punto;Leasing;0\n"
                        "ZZ1;Tipo;Leasing;0\n")
    r = client.post(IMPORTA, {"fase": "prova", **mappa})
    assert r.context["n_errori"] == 2
    assert {e["riga"] for e in r.context["errori"]} == {2, 4}
    assert "riga 3" in next(e["messaggio"] for e in r.context["errori"] if e["riga"] == 4)
    r = client.post(IMPORTA, {"fase": "importa", **mappa})
    assert r.status_code == 200 and r.context["n_errori"] == 2
    assert list(Veicolo.objects.values_list("targa", flat=True)) == ["AB123CD"]
    mappa = importatore("Targa;Marca e modello;Possesso;Chilometri\nzz 1;Punto;Leasing;0\nZZ1;Tipo;Leasing;0\n")
    r = client.post(IMPORTA, {"fase": "prova", "aggiorna": "1", **mappa})        # nuova e ripetuta, anche con «Aggiorna»
    assert [e["riga"] for e in r.context["errori"]] == [3]


def test_import_un_vincolo_violato_al_salvataggio_non_da_500(s, monkeypatch):
    """Se il database rifiuta una riga che la prova aveva accettato (per esempio un veicolo con la stessa targa salvato
    nel frattempo), l'importazione si annulla con un errore sulla riga, non con un errore 500."""
    from types import SimpleNamespace

    from core import importa
    from core.viste import registry
    vista = registry.per_modello(Veicolo)
    richiesta = SimpleNamespace(user=User.objects.create_superuser("root", "r@x.it", "x"), azienda=s["azienda"])
    file = (["Targa", "Marca e modello", "Possesso", "Chilometri", "In uso"], [["ZZ1", "Punto", "Di proprietà", "0", "sì"]],
            ["targa", "modello", "tipo_possesso", "km", "attivo"])
    operazioni, errori = importa.valida(vista, richiesta, *file, False)
    assert errori == [] and len(operazioni) == 1
    Veicolo.objects.create(azienda=s["azienda"], targa="ZZ1", modello="Arrivata prima")
    monkeypatch.setattr(importa, "valida", lambda *a, **k: (operazioni, []))
    nuovi, aggiornati, errori = importa.esegui(vista, richiesta, *file, False)
    assert (nuovi, aggiornati) == (0, 0) and [e["riga"] for e in errori] == [2]
    assert Veicolo.objects.filter(targa="ZZ1").count() == 1
