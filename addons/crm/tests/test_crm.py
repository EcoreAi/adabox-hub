import json
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, User
from django.core.management import call_command

import crm
from contatti.models import Contatto
from core import chatter, parametri
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi
from crm.models import FaseCrm, Opportunita

CARTELLA = Path(crm.__file__).parent


@pytest.fixture
def dati(db):
    call_command("loaddata", str(CARTELLA / "data" / "iniziali.json"), verbosity=0)
    crea_gruppi(manifest.leggi(CARTELLA))


@pytest.fixture
def commerciale(dati, client):
    u = User.objects.create_user("sara", "sara@example.com", "x")
    u.groups.add(Group.objects.get(name="CRM / Commerciale"))
    u = User.objects.get(pk=u.pk)
    client.force_login(u)
    return u


def _fase(nome):
    return FaseCrm.objects.get(nome=nome)


def _opp(**kw):
    return Opportunita.objects.create(azienda=Azienda.objects.get(pk=1), **{"titolo": "Offerta", **kw})


def test_fase_iniziale_e_probabilita(dati):
    o = _opp()
    assert o.fase.nome == "Nuova" and o.stato == "aperta"
    o.fase = _fase("Proposta")
    o.save()
    assert o.probabilita == 60


def test_fase_vinta_e_ritorno(dati):
    o = _opp()
    o.fase = _fase("Vinta")
    o.save()
    assert (o.stato, o.probabilita) == ("vinta", 100) and o.chiusa_il
    o.fase = _fase("Negoziazione")
    o.save()
    assert o.stato == "aperta" and o.chiusa_il is None and o.probabilita == 80


def test_parametro_disattiva_la_probabilita(dati):
    parametri.scrivi("crm.probabilita_dalla_fase", False)
    o = _opp(probabilita=42)
    o.fase = _fase("Proposta")
    o.save()
    assert o.probabilita == 42


def test_kanban_sposta_nella_fase_vinta(client, commerciale):
    o = _opp()
    r = client.post(f"/crm/opportunita/{o.pk}/sposta/", {"valore": str(_fase("Vinta").pk)}, HTTP_HX_REQUEST="true")
    assert r.status_code == 204
    o.refresh_from_db()
    assert (o.stato, o.probabilita) == ("vinta", 100)                  # update_fields esteso dal save
    assert any(c["campo"] == "fase" for c in chatter.messaggi_di(o).first().modifiche)


def test_bottoni(client, commerciale):
    o = _opp(nome_contatto="Lead Srl", email="lead@srl.it")
    client.post(f"/crm/opportunita/{o.pk}/bottone/crea_contatto/")
    o.refresh_from_db()
    assert o.contatto.nome == "Lead Srl" and o.contatto.email == "lead@srl.it" and o.contatto.cliente
    client.post(f"/crm/opportunita/{o.pk}/bottone/segna_persa/")
    o.refresh_from_db()
    assert (o.stato, o.probabilita) == ("persa", 0)
    client.post(f"/crm/opportunita/{o.pk}/bottone/riapri/")
    o.refresh_from_db()
    assert o.stato == "aperta"
    client.post(f"/crm/opportunita/{o.pk}/bottone/segna_vinta/")
    o.refresh_from_db()
    assert o.stato == "vinta" and o.fase.vinta


def test_assegna_a_me_e_totali(client, commerciale):
    a, b = _opp(titolo="A", valore_atteso=Decimal("1000")), _opp(titolo="B", valore_atteso=Decimal("250.50"))
    client.post("/crm/opportunita/azione/assegna_a_me/", {"pk": [a.pk, b.pk]})
    assert set(Opportunita.objects.values_list("commerciale", flat=True)) == {commerciale.pk}
    r = client.get("/crm/opportunita/")
    assert "1.250,50" in r.content.decode()


def test_viste(client, commerciale):
    _opp(valore_atteso=Decimal("500"))
    for url in ("/crm/opportunita/kanban/", "/crm/opportunita/grafico/?misura=sum:valore_atteso",
                "/crm/opportunita/calendario/"):
        assert client.get(url).status_code == 200, url


def test_contatti_di_altre_aziende_non_selezionabili(client, commerciale):
    zeta = Azienda.objects.create(nome="Zeta")
    estraneo = Contatto.objects.create(azienda=zeta, nome="Estraneo")
    mio = Contatto.objects.create(azienda=Azienda.objects.get(pk=1), nome="Mio")
    scelte = list(client.get("/crm/opportunita/nuovo/").context["form"].fields["contatto"].queryset)
    assert mio in scelte and estraneo not in scelte


def test_demo_coerente():
    demo = json.loads((CARTELLA / "data" / "demo.json").read_text())
    assert len(demo) == 6 and all(r["fields"]["contatto"] is None for r in demo)


def _opportunita_kanban(commerciale, **extra):
    from core.models import Azienda
    return Opportunita.objects.create(azienda=Azienda.objects.get(pk=1), titolo=extra.pop("titolo", "Sito nuovo"), commerciale=commerciale,
                                      valore_atteso=1000, probabilita=50, **extra)


def test_kanban_ricco_mostra_urgenza_etichette_e_totali(client, commerciale):
    import datetime

    from django.utils import timezone

    from crm.models import EtichettaCrm
    oggi = timezone.localdate()
    scaduta = _opportunita_kanban(commerciale, titolo="Scaduta", chiusura_prevista=oggi - datetime.timedelta(days=1), priorita=2)
    scaduta.etichette.add(EtichettaCrm.objects.update_or_create(nome="Rinnovo", defaults={"colore": "viola"})[0])
    _opportunita_kanban(commerciale, titolo="Vicina", chiusura_prevista=oggi + datetime.timedelta(days=3))
    _opportunita_kanban(commerciale, titolo="Lontana", chiusura_prevista=oggi + datetime.timedelta(days=30))
    _opportunita_kanban(commerciale, titolo="Senza")
    _opportunita_kanban(commerciale, titolo="Persa", stato=Opportunita.PERSA)
    client.force_login(commerciale)
    html = client.get("/crm/opportunita/kanban/").content.decode()
    for classe in ("is-accento-rosso", "is-accento-arancio", "is-accento-verde", "is-accento-grigio", "ui-tinta-viola"):
        assert classe in html
    assert "Scaduta il " in html and "Senza data di chiusura" in html and "Persa" in html and "Priorità: Alta" in html
    assert "4.000 € · ponderato 2.000 €" in html      # quella persa non conta


def test_kanban_ricco_non_fa_una_query_per_scheda(client, commerciale, django_assert_max_num_queries):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    client.force_login(commerciale)
    _opportunita_kanban(commerciale)
    with CaptureQueriesContext(connection) as una:
        client.get("/crm/opportunita/kanban/")
    for i in range(6):
        _opportunita_kanban(commerciale, titolo=f"Altra {i}")
    with django_assert_max_num_queries(len(una)):
        client.get("/crm/opportunita/kanban/")


def test_colori_iniziali_delle_fasi(dati):
    from crm.models import FaseCrm
    assert FaseCrm.objects.get(vinta=True).colore == "verde"
    colori = list(FaseCrm.objects.filter(vinta=False).values_list("colore", flat=True))
    assert len(set(colori)) == len(colori)


def test_aggiornare_il_modulo_non_cancella_i_colori_scelti(dati):
    from crm.models import EtichettaCrm
    FaseCrm.objects.filter(vinta=True).update(colore="rosa")
    EtichettaCrm.objects.filter(nome="Rinnovo").update(colore="indaco")
    call_command("loaddata", str(CARTELLA / "data" / "iniziali.json"), verbosity=0)
    assert FaseCrm.objects.get(vinta=True).colore == "rosa"
    assert EtichettaCrm.objects.get(nome="Rinnovo").colore == "indaco"


# ---------- trovati scrivendo la guida del CRM ----------

def test_persa_funziona_anche_su_un_opportunita_vinta(client, commerciale):
    """«Persa» lasciava l'opportunità nella fase di vittoria: al salvataggio applica_fase la rimetteva vinta."""
    from django.utils import timezone
    o = _opp(fase=FaseCrm.objects.filter(vinta=True).first())
    assert o.stato == "vinta"
    client.post(f"/crm/opportunita/{o.pk}/bottone/segna_persa/")
    o.refresh_from_db()
    assert (o.stato, o.probabilita, o.chiusa_il) == ("persa", 0, timezone.localdate()) and not o.fase.vinta


def test_vinta_dopo_persa_ha_la_data_di_oggi_e_niente_motivo(client, commerciale):
    """«Vinta» su un'opportunità persa teneva la data di chiusura e il motivo della perdita."""
    import datetime

    from django.utils import timezone

    from crm.models import MotivoPerdita
    motivo = MotivoPerdita.objects.first() or MotivoPerdita.objects.create(nome="Prezzo troppo alto")
    o = _opp()
    Opportunita.objects.filter(pk=o.pk).update(stato="persa", probabilita=0, chiusa_il=datetime.date(2026, 1, 15), motivo_perdita=motivo)
    client.post(f"/crm/opportunita/{o.pk}/bottone/segna_vinta/")
    o.refresh_from_db()
    assert (o.stato, o.chiusa_il, o.motivo_perdita) == ("vinta", timezone.localdate(), None)


def test_etichette_e_motivi_di_perdita_hanno_la_loro_voce_di_menu(dati):
    """Le pagine c'erano, ma senza voce di menu non si trovavano: chi configura il CRM non sapeva dove cambiarle."""
    from core.registry import modules
    responsabile = User.objects.create_user("capo", "capo@example.com", "x")
    responsabile.groups.add(Group.objects.get(name="CRM / Responsabile"))
    responsabile = User.objects.get(pk=responsabile.pk)
    voci = {v["label"]: v["url"] for a in modules.app_visibili(responsabile) if a["slug"] == "crm" for v in a["menu"]}
    assert voci.get("Etichette") == "/crm/etichette/" and voci.get("Motivi di perdita") == "/crm/motivi/"
    commerciale = User.objects.create_user("sara2", "sara2@example.com", "x")
    commerciale.groups.add(Group.objects.get(name="CRM / Commerciale"))
    commerciale = User.objects.get(pk=commerciale.pk)
    voci = {v["label"] for a in modules.app_visibili(commerciale) if a["slug"] == "crm" for v in a["menu"]}
    assert not {"Etichette", "Motivi di perdita"} & voci
