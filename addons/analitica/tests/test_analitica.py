"""Analitica: imputazione (sostituire, aggiungere una parte, oltre il 100%), modelli di ripartizione, report per asse con
il non imputato, budget con consuntivo e proiezione, pagine e sezione sui documenti."""
import datetime
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from analitica import fonti, operazioni
from analitica.models import Asse, Budget, Imputazione, ModelloRipartizione, RigaBudget, RigaModello, Voce
from contatti.models import Contatto
from core.models import Azienda
from fatturazione.models import Fattura, RigaFattura

OGGI = datetime.date.today()


@pytest.fixture
def s(db):
    azienda = Azienda.objects.get(pk=1)
    cliente = Contatto.objects.create(azienda=azienda, nome="Rossi", cliente=True)
    f = Fattura.objects.create(azienda=azienda, cliente=cliente, numero="1", data=OGGI)
    r1 = RigaFattura.objects.create(fattura=f, descrizione="Sviluppo", quantita=1, prezzo=Decimal("1000"))
    r2 = RigaFattura.objects.create(fattura=f, descrizione="Hosting", quantita=1, prezzo=Decimal("200"))
    Fattura.objects.filter(pk=f.pk).update(stato=Fattura.EMESSA)
    asse = Asse.objects.create(azienda=azienda, nome="Centro di costo")
    web = Voce.objects.create(azienda=azienda, asse=asse, codice="WEB", nome="Siti")
    infra = Voce.objects.create(azienda=azienda, asse=asse, codice="INF", nome="Infrastruttura")
    return {"azienda": azienda, "f": f, "r1": r1, "r2": r2, "asse": asse, "web": web, "infra": infra, "fonte": fonti.per_chiave("fatture")}


def test_imputa_e_report(s):
    operazioni.imputa(s["azienda"], s["fonte"], [s["r1"].pk], s["web"])
    operazioni.imputa(s["azienda"], s["fonte"], [s["r2"].pk], s["web"], Decimal(50))
    operazioni.imputa(s["azienda"], s["fonte"], [s["r2"].pk], s["infra"], Decimal(30), sostituisci=False)
    with pytest.raises(ValidationError, match="100%"):
        operazioni.imputa(s["azienda"], s["fonte"], [s["r2"].pk], s["infra"], Decimal(60), sostituisci=False)
    r = operazioni.report(s["azienda"], s["asse"])
    per_voce = {x["voce"].codice: x["ricavi"] for x in r["righe"]}
    assert per_voce == {"WEB": Decimal("1100.00"), "INF": Decimal("60.00")}
    assert r["non_imputato"][0]["importo"] == Decimal("40.00")                    # 20% di 200
    operazioni.imputa(s["azienda"], s["fonte"], [s["r2"].pk], s["infra"])        # sostituisce le parti sull'asse
    assert list(Imputazione.objects.filter(id_riga=s["r2"].pk).values_list("voce__codice", "percentuale")) == [("INF", Decimal(100))]


def test_modello(s):
    m = ModelloRipartizione.objects.create(azienda=s["azienda"], nome="Metà e metà")
    RigaModello.objects.create(modello=m, voce=s["web"], percentuale=50)
    RigaModello.objects.create(modello=m, voce=s["infra"], percentuale=50)
    operazioni.applica_modello(s["azienda"], s["fonte"], [s["r1"].pk, s["r2"].pk], m)
    r = operazioni.report(s["azienda"], s["asse"])
    assert {x["voce"].codice: x["ricavi"] for x in r["righe"]} == {"WEB": Decimal("600.00"), "INF": Decimal("600.00")}
    RigaModello.objects.create(modello=m, voce=s["web"], percentuale=10)
    with pytest.raises(ValidationError, match="100"):
        operazioni.applica_modello(s["azienda"], s["fonte"], [s["r1"].pk], m)


def test_budget(s):
    operazioni.imputa(s["azienda"], s["fonte"], [s["r1"].pk, s["r2"].pk], s["web"])
    b = Budget.objects.create(azienda=s["azienda"], voce=s["web"], dal=OGGI - datetime.timedelta(days=9), al=OGGI + datetime.timedelta(days=10))
    RigaBudget.objects.create(budget=b, categoria="ricavi", importo=Decimal("2000"))
    c = operazioni.confronto(b)
    ricavi, = c["righe"]
    assert ricavi["consuntivo"] == Decimal("1200.00") and ricavi["percentuale"] == 60 and ricavi["proiezione"] == Decimal("2400.00")
    assert c["avanzamento"] == 50


def test_pagine(client, s):
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    html = client.get("/analitica/imputa/?fonte=fatture").content.decode()
    assert "Sviluppo" in html and "Hosting" in html
    client.post("/analitica/imputa/", {"fonte": "fatture", "riga": [s["r1"].pk], "voce": s["web"].pk, "percentuale": "100"})
    assert Imputazione.objects.get().voce == s["web"]
    assert "Siti" in client.get(f"/fatturazione/fatture/{s['f'].pk}/").content.decode()
    html = client.get(f"/analitica/report/?asse={s['asse'].pk}").content.decode()
    assert "1000,00" in html or "1.000,00" in html
    assert "Margine" in client.get(f"/analitica/report/?asse={s['asse'].pk}&formato=csv").content.decode("utf-8-sig")
    client.post("/analitica/imputa/", {"fonte": "fatture", "riga": [s["r1"].pk], "azione": "togli", "asse": s["asse"].pk})
    assert not Imputazione.objects.exists()
    b = Budget.objects.create(azienda=s["azienda"], voce=s["web"], dal=OGGI, al=OGGI)
    assert "Previsto e consuntivo" in client.get(f"/analitica/budget/{b.pk}/").content.decode()


def test_togliere_e_sostituire_vogliono_i_permessi_di_eliminare_e_modificare(client, s):
    """Chi può solo aggiungere imputazioni mette su una voce le righe libere, ma non toglie né sostituisce quelle fatte."""
    from django.contrib.auth.models import Permission
    u = User.objects.create_user("imputa", "i@x.it", "x")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="analitica", codename__startswith="view_"),
                           Permission.objects.get(codename="add_imputazione"),
                           *Permission.objects.filter(content_type__app_label="fatturazione", codename__startswith="view_"))
    client.force_login(User.objects.get(pk=u.pk))
    client.post("/analitica/imputa/", {"fonte": "fatture", "riga": [s["r1"].pk], "voce": s["web"].pk, "percentuale": "100"})
    assert Imputazione.objects.get().voce == s["web"]                     # riga libera: si imputa
    client.post("/analitica/imputa/", {"fonte": "fatture", "riga": [s["r1"].pk], "azione": "togli", "asse": s["asse"].pk})
    client.post("/analitica/imputa/", {"fonte": "fatture", "riga": [s["r1"].pk], "voce": s["infra"].pk, "percentuale": "100"})
    assert list(Imputazione.objects.values_list("voce", flat=True)) == [s["web"].pk]


def test_le_autofatture_non_sono_ricavi(s):
    """Un'autofattura (TD16–TD21, TD27, TD28) è un acquisto, non una vendita: fuori dai ricavi dell'analitica, come dal
    fatturato della Fatturazione."""
    auto = Fattura.objects.create(azienda=s["azienda"], cliente=s["f"].cliente, numero="AF1", data=OGGI, tipo="TD17")
    riga = RigaFattura.objects.create(fattura=auto, descrizione="Servizio estero", quantita=1, prezzo=Decimal("500"))
    Fattura.objects.filter(pk=auto.pk).update(stato=Fattura.EMESSA)
    assert not s["fonte"].righe(s["azienda"]).filter(pk=riga.pk).exists()
    assert fonti.documento_e_righe(Fattura.objects.get(pk=auto.pk)) == (None, [])    # niente sezione «Analitica» nella scheda


def test_il_modello_di_ripartizione_si_controlla_quando_si_salva(client, s):
    """Voci di assi diversi, percentuali oltre il 100% o negative: il modello non si salva (prima si scopriva solo
    applicandolo, e un 120% + -20% passava e creava imputazioni negative)."""
    altro = Asse.objects.create(azienda=s["azienda"], nome="Commessa")
    rossi = Voce.objects.create(azienda=s["azienda"], asse=altro, codice="C12", nome="Rossi")
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))

    def salva(nome, *righe):
        dati = {"nome": nome, "righe0-TOTAL_FORMS": str(len(righe)), "righe0-INITIAL_FORMS": "0"}
        for i, (voce, perc) in enumerate(righe):
            dati |= {f"righe0-{i}-voce": voce.pk, f"righe0-{i}-percentuale": perc}
        client.post("/analitica/modelli/nuovo/", dati)
        return ModelloRipartizione.objects.filter(nome=nome).exists()
    assert not salva("Due assi", (s["web"], "50"), (rossi, "50"))
    assert not salva("Oltre", (s["web"], "120"), (s["infra"], "-20"))
    assert salva("Giusto", (s["web"], "60"), (s["infra"], "40"))
    m = ModelloRipartizione.objects.create(azienda=s["azienda"], nome="Scritto a mano")
    RigaModello.objects.create(modello=m, voce=s["web"], percentuale=120)
    RigaModello.objects.create(modello=m, voce=s["infra"], percentuale=-20)
    with pytest.raises(ValidationError):
        operazioni.applica_modello(s["azienda"], s["fonte"], [s["r1"].pk], m)


def test_le_note_di_credito_dei_fornitori_oltre_i_costi_non_diventano_un_costo(s):
    from sdi.models import FatturaPassiva, RigaPassiva
    fornitore = Contatto.objects.create(azienda=s["azienda"], nome="Bianchi", fornitore=True)
    nota = FatturaPassiva.objects.create(azienda=s["azienda"], fornitore=fornitore, tipo_documento="TD04", numero="NC1",
                                         data=OGGI, totale=Decimal("100"), nome_file="nc.xml", stato="registrata")
    riga = RigaPassiva.objects.create(fattura=nota, descrizione="Reso", quantita=1, prezzo=Decimal("100"),
                                      importo=Decimal("100"))
    operazioni.imputa(s["azienda"], fonti.per_chiave("passive"), [riga.pk], s["web"])
    assert operazioni.consuntivo(s["web"], OGGI.replace(day=1), OGGI)[RigaBudget.ACQUISTI] == Decimal("-100.00")


def test_testi_e_link_dell_analitica(client, s):
    """«Progetto» mostrava un numero; «Solo da imputare» nascondeva le righe imputate su un altro asse e il link del
    report non diceva quale asse e periodo; «Imputa» delle schede non portava al documento; «crea il primo» compariva
    a chi non può creare assi."""
    from django.apps import apps
    from django.contrib.auth.models import Permission
    root = User.objects.create_superuser("root", "r@x.it", "x")
    client.force_login(root)
    if apps.is_installed("progetti"):
        from progetti.models import Progetto
        p = Progetto.objects.create(azienda=s["azienda"], nome="Sito Rossi")
        Voce.objects.filter(pk=s["web"].pk).update(progetto_id=p.pk)
        assert "Sito Rossi" in client.get(f"/analitica/voci/{s['web'].pk}/").content.decode()
    altro = Asse.objects.create(azienda=s["azienda"], nome="Commessa")
    operazioni.imputa(s["azienda"], s["fonte"], [s["r1"].pk], s["web"])        # r1 sul centro di costo, non sulla commessa
    dal = OGGI.replace(day=1).isoformat()
    html = client.get(f"/analitica/imputa/?fonte=fatture&senza=1&asse={altro.pk}&dal={dal}").content.decode()
    assert "Sviluppo" in html and "Hosting" in html
    report = client.get(f"/analitica/report/?asse={altro.pk}").content.decode()
    assert f"asse={altro.pk}" in report and "fonte=fatture" in report
    scheda = client.get(f"/fatturazione/fatture/{s['f'].pk}/").content.decode()
    assert f"dal={s['f'].data.isoformat()}" in scheda
    Imputazione.objects.all().delete()
    Asse.objects.all().delete()
    lettore = User.objects.create_user("lettore", "l@x.it", "x")
    lettore.user_permissions.add(*Permission.objects.filter(content_type__app_label="analitica", codename__startswith="view_"))
    client.force_login(User.objects.get(pk=lettore.pk))
    assert "crea il primo" not in client.get("/analitica/report/").content.decode()


def test_contano_solo_le_fatture_ricevute_registrate(client, s):
    """Le fatture ricevute «Da verificare» entravano nei costi prima di essere controllate. Ora contano da registrate, e
    la scheda di una non ancora registrata dice quando si potrà imputare invece di offrire «Imputa»."""
    from sdi.models import FatturaPassiva, RigaPassiva
    fornitore = Contatto.objects.create(azienda=s["azienda"], nome="Bianchi", fornitore=True)
    nuova = FatturaPassiva.objects.create(azienda=s["azienda"], fornitore=fornitore, tipo_documento="TD01", numero="F7",
                                          data=OGGI, totale=Decimal("50"), nome_file="f7.xml")
    riga = RigaPassiva.objects.create(fattura=nuova, descrizione="Consulenza", quantita=1, prezzo=Decimal("50"),
                                      importo=Decimal("50"))
    passive = fonti.per_chiave("passive")
    assert not passive.righe(s["azienda"]).filter(pk=riga.pk).exists()
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    scheda = client.get(f"/sdi/passive/{nuova.pk}/").content.decode()
    assert "si imputa quando è registrata" in scheda and "fonte=passive" not in scheda
    FatturaPassiva.objects.filter(pk=nuova.pk).update(stato=FatturaPassiva.REGISTRATA)
    assert passive.righe(s["azienda"]).filter(pk=riga.pk).exists()
    assert "fonte=passive" in client.get(f"/sdi/passive/{nuova.pk}/").content.decode()


def test_la_voce_assi_si_vede_con_il_permesso_di_lettura():
    """La voce di menu «Assi» chiedeva il permesso di modifica: «Analitica / Lettura» non la trovava nel menu."""
    from core.registry import modules
    voce = next(v for v in modules.manifests_attivi()["analitica"].menu if v["label"] == "Assi")
    assert voce["permission"] == "analitica.view_asse"
