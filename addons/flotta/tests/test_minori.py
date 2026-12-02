"""Parco auto, difetti minori: i km dei costi tornano indietro e finiscono tra i messaggi, «Costi del …» fino a oggi,
contratti che si sovrappongono, scelte solo tra dipendenti attivi e veicoli in uso, «Veicoli assegnati:» solo in uso,
un veicolo con costi o contratti non si elimina."""
import datetime
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from core import chatter
from flotta.models import ContrattoVeicolo, CostoVeicolo, Veicolo, riepilogo_costi
from flotta.tests.test_flotta import OGGI, s  # noqa: F401  (fixture)
from flotta.tests.test_visibilita import scena  # noqa: F401  (fixture)
from personale.models import Dipendente


def _km(v):
    return Veicolo.objects.get(pk=v.pk).km


def _modifiche_km(v):
    return [(m.autore_id, c["prima"], c["dopo"]) for m in chatter.messaggi_di(v).order_by("pk") for c in m.modifiche
            if c["campo"] == "km"]


def test_i_km_di_un_costo_sbagliato_tornano_indietro(client, s):
    """Un costo con i km scritti male alza il veicolo; correggendolo o cancellandolo il veicolo torna ai km di prima
    (o a quelli più alti degli altri costi). Ogni cambio resta tra i messaggi del veicolo, con chi l'ha fatto."""
    v, az = s["v"], s["azienda"]                                  # 10.000 km scritti nel veicolo
    root = User.objects.create_superuser("root", "r@x.it", "x")
    client.force_login(root)
    dati = {"veicolo": v.pk, "data": OGGI.isoformat(), "tipo": "carburante", "importo": "60", "km": "100450"}
    assert client.post("/flotta/costi/nuovo/", dati).status_code == 302
    costo = CostoVeicolo.objects.get()
    assert _km(v) == 100450 and _modifiche_km(v) == [(root.pk, "10000", "100450")]
    assert client.post(f"/flotta/costi/{costo.pk}/modifica/", {**dati, "km": "10450"}).status_code == 302
    assert _km(v) == 10450 and _modifiche_km(v)[-2:] == [(root.pk, "100450", "10000"), (root.pk, "10000", "10450")]
    CostoVeicolo.objects.create(azienda=az, veicolo=v, tipo="pedaggi", importo=Decimal("5"), km=10300)   # non alza
    assert _km(v) == 10450
    assert client.post(f"/flotta/costi/{costo.pk}/elimina/").status_code == 302
    assert _km(v) == 10300                                         # il più alto tra prima (10.000) e gli altri costi
    Veicolo.objects.filter(pk=v.pk).update(km=12000)               # corretti a mano nel veicolo: il costo non li tocca
    altro = CostoVeicolo.objects.create(azienda=az, veicolo=v, tipo="carburante", importo=Decimal("50"), km=12500)
    Veicolo.objects.filter(pk=v.pk).update(km=13000)
    altro.delete()
    assert _km(v) == 13000


def test_costi_del_veicolo_fino_a_oggi(s):
    """Con `fino_al` contano le spese e i canoni caduti fino a quel giorno, non quelli dei mesi dopo."""
    v, az = s["v"], s["azienda"]
    ContrattoVeicolo.objects.create(azienda=az, veicolo=v, dal=datetime.date(2026, 1, 1), al=datetime.date(2026, 12, 31),
                                    canone=Decimal("100"))
    CostoVeicolo.objects.create(azienda=az, veicolo=v, data=datetime.date(2026, 2, 10), tipo="bollo", importo=Decimal("200"))
    CostoVeicolo.objects.create(azienda=az, veicolo=v, data=datetime.date(2026, 6, 1), tipo="altro", importo=Decimal("80"))
    r = riepilogo_costi(v, 2026, fino_al=datetime.date(2026, 3, 15))
    assert (r["costi"], r["canoni"], r["totale"]) == (Decimal("200"), Decimal("300"), Decimal("500"))
    r = riepilogo_costi(v, 2026)                                   # l'anno intero, se lo si chiede
    assert (r["costi"], r["canoni"]) == (Decimal("280"), Decimal("1200"))


def test_la_scheda_dice_fino_a_oggi(client, scena):
    v = scena.v["CC333CC"]
    ContrattoVeicolo.objects.create(azienda=scena.az, veicolo=v, dal=datetime.date(OGGI.year, 1, 1),
                                    al=datetime.date(OGGI.year + 1, 12, 31), canone=Decimal("100"))
    client.force_login(scena.capo)
    pagina = client.get(f"/flotta/veicoli/{v.pk}/").content.decode()
    assert f"Costi del {OGGI.year} fino a oggi" in pagina
    assert f"<small>Canoni</small><strong>{100 * OGGI.month},00 €" in pagina


def test_due_contratti_dello_stesso_veicolo_non_si_sovrappongono(s):
    v, az = s["v"], s["azienda"]
    primo = ContrattoVeicolo.objects.create(azienda=az, veicolo=v, dal=datetime.date(2026, 1, 1),
                                            al=datetime.date(2026, 12, 31), canone=Decimal("100"))
    with pytest.raises(ValidationError) as errore:
        ContrattoVeicolo(azienda=az, veicolo=v, dal=datetime.date(2026, 12, 1), al=datetime.date(2027, 11, 30),
                         canone=Decimal("90")).full_clean()
    assert "dal 01/01/2026 al 31/12/2026" in errore.value.message_dict["dal"][0]
    ContrattoVeicolo(azienda=az, veicolo=v, dal=datetime.date(2027, 1, 1), al=datetime.date(2027, 12, 31),
                     canone=Decimal("90")).full_clean()             # quello dopo sì
    primo.canone = Decimal("110")
    primo.full_clean()                                             # correggere il contratto stesso sì
    altro = Veicolo.objects.create(azienda=az, targa="ZZ000ZZ", modello="Punto")
    ContrattoVeicolo(azienda=az, veicolo=altro, dal=datetime.date(2026, 6, 1), al=datetime.date(2026, 12, 31),
                     canone=Decimal("90")).full_clean()             # un altro veicolo sì


def test_si_scelgono_dipendenti_attivi_e_veicoli_in_uso(client, scena):
    """In «Assegnato a» e in «Chi» solo i dipendenti attivi, in «Veicolo» dei costi solo i veicoli in uso; un record
    che ne ha già uno tiene il suo."""
    Dipendente.objects.filter(pk=scena.schede["bruno"].pk).update(attivo=False)
    Veicolo.objects.filter(pk=scena.v["DD444DD"].pk).update(attivo=False)
    client.force_login(scena.capo)
    form = client.get("/flotta/veicoli/nuovo/").context["form"]
    assert scena.schede["bruno"] not in form.fields["assegnato_a"].queryset
    assert scena.schede["anna"] in form.fields["assegnato_a"].queryset
    form = client.get(f"/flotta/veicoli/{scena.v['BB222BB'].pk}/modifica/").context["form"]
    assert scena.schede["bruno"] in form.fields["assegnato_a"].queryset
    form = client.get("/flotta/costi/nuovo/").context["form"]
    assert scena.v["DD444DD"] not in form.fields["veicolo"].queryset and scena.v["AA111AA"] in form.fields["veicolo"].queryset
    assert scena.schede["bruno"] not in form.fields["dipendente"].queryset
    vecchio = scena.v["DD444DD"].costi.get()
    form = client.get(f"/flotta/costi/{vecchio.pk}/modifica/").context["form"]
    assert scena.v["DD444DD"] in form.fields["veicolo"].queryset
    r = client.post("/flotta/costi/nuovo/", {"veicolo": scena.v["DD444DD"].pk, "data": OGGI.isoformat(),
                                             "tipo": "multa", "importo": "40"})
    assert r.status_code == 200 and "veicolo" in r.context["form"].errors


def test_veicoli_assegnati_solo_quelli_in_uso(client, scena):
    Veicolo.objects.filter(pk=scena.v["AA111AA"].pk).update(attivo=False)
    Veicolo.objects.create(azienda=scena.az, targa="EE555EE", modello="Tipo", assegnato_a=scena.schede["anna"])
    client.force_login(scena.capo)
    pagina = client.get(f"/personale/dipendenti/{scena.schede['anna'].pk}/").content.decode()
    assert "EE555EE" in pagina and "AA111AA" not in pagina


def test_un_veicolo_con_costi_o_contratti_non_si_elimina(client, scena):
    client.force_login(scena.capo)
    v = scena.v["AA111AA"]                                          # ha un costo
    pagina = client.get(f"/flotta/veicoli/{v.pk}/").content.decode()
    assert f"/flotta/veicoli/{v.pk}/elimina/" not in pagina and "non si elimina" in pagina
    assert client.post(f"/flotta/veicoli/{v.pk}/elimina/").status_code == 403
    assert Veicolo.objects.filter(pk=v.pk).exists() and v.costi.exists()
    nuovo = Veicolo.objects.create(azienda=scena.az, targa="FF666FF", modello="Ypsilon")
    ContrattoVeicolo.objects.create(azienda=scena.az, veicolo=nuovo, dal=OGGI, al=OGGI + datetime.timedelta(days=30),
                                    canone=Decimal("100"))
    assert client.post(f"/flotta/veicoli/{nuovo.pk}/elimina/").status_code == 403
    nuovo.contratti.all().delete()
    assert client.post(f"/flotta/veicoli/{nuovo.pk}/elimina/").status_code == 302
    assert not Veicolo.objects.filter(pk=nuovo.pk).exists()
