"""Odoo: API JSON-2, un account per utente con le sue regole di Odoo, visibilità in adabox per utente, aggancio per
partita IVA e per nome dentro l'azienda, venditore che diventa commerciale."""
import json
from pathlib import Path

import httpx2 as httpx
import pytest
from django.contrib.auth.models import Permission, User
from django.core.management import call_command
from django.test import RequestFactory

import crm
from connettori import riferimenti, sincronia
from connettori.forms import CollegamentoForm
from connettori.models import AccountEsterno, CollegamentoEsterno, RiferimentoEsterno, VisibilitaEsterna
from connettori.sistemi import odoo
from connettori.sistemi import prova_odoo as finto
from connettori.sistemi.base import AZIENDE, OPPORTUNITA, PERSONE, ErroreConnettore, ErroreTemporaneo
from contatti.models import Contatto
from core import cifratura, regole
from core.models import Azienda, Sequenza
from core.viste import registry
from crm.models import Opportunita

pytestmark = pytest.mark.django_db
OD = CollegamentoEsterno.ODOO


def _utente(nome, azienda, *permessi):
    u = User.objects.create_user(nome, f"{nome}@x.it", "x")
    u.user_permissions.set(Permission.objects.filter(codename__in=["view_opportunita", "view_contatto", *permessi]))
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.save()
    return User.objects.get(pk=u.pk)


@pytest.fixture
def s(db):
    call_command("loaddata", str(Path(crm.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    azienda = Azienda.objects.get(pk=1)
    Sequenza.objects.get_or_create(codice="contatti.contatto", azienda=azienda, defaults={"formato": "C{numero:05d}"})
    c = CollegamentoEsterno.objects.create(azienda=azienda, sistema=OD, comanda=CollegamentoEsterno.ESTERNO, per_utente=True)
    mario, lucia, capo = _utente("mario", azienda), _utente("lucia", azienda), _utente("capo", azienda)
    conti = {}
    for u, uid in ((mario, 28), (lucia, 29)):
        conti[u.username] = AccountEsterno.objects.create(collegamento=c, utente=u, id_utente_esterno=str(uid),
                                                          chiave_cifrata=cifratura.cifra(finto.chiave(uid)))
    verdi = finto.scrivi(c, {"name": "Verdi Srl", "vat": "IT01234567897", "city": "Bergamo"}, "38", AZIENDE)
    anna = finto.scrivi(c, {"name": "Anna Verdi", "email": "anna@verdi.it", "parent_id": 38, "function": "Acquisti"}, "39", PERSONE)
    finto.scrivi(c, {"name": "Impianto (di Mario)", "expected_revenue": 12500.0, "stage_id": 2, "user_id": 28, "partner_id": 39}, "1", OPPORTUNITA)
    finto.scrivi(c, {"name": "Manutenzione (di Lucia)", "expected_revenue": 3000.0, "stage_id": 1, "user_id": 29, "partner_id": 38}, "2", OPPORTUNITA)
    finto.scrivi(c, {"name": "Persa (di Lucia)", "stage_id": 3, "user_id": 29, "partner_id": 38, "perso": True}, "3", OPPORTUNITA)
    return {"azienda": azienda, "c": c, "mario": mario, "lucia": lucia, "capo": capo, "conti": conti, "verdi": verdi, "anna": anna}


def _giro(s, *chi):
    for nome in chi:
        assert "Creati" in sincronia.giro_account(s["conti"][nome].pk), nome


def _vede(utente, azienda, modello=Opportunita):
    request = RequestFactory().get("/")
    request.user, request.azienda = utente, azienda
    return set(registry.per_modello(modello).get_queryset(request).values_list("titolo" if modello is Opportunita else "nome", flat=True))


# --- il client ---------------------------------------------------------------------------------------------------------

def test_chiamate_json2_con_bearer_e_database():
    viste = []

    def gestore(r):
        viste.append(r)
        return httpx.Response(200, json={"uid": 7})
    assert odoo.Odoo("https://acme.odoo.com", "acme", "chiave", transport=httpx.MockTransport(gestore)).utente() == "7"
    r = viste[0]
    assert str(r.url) == "https://acme.odoo.com/json/2/res.users/context_get"
    assert r.headers["Authorization"] == "bearer chiave" and r.headers["X-Odoo-Database"] == "acme" and json.loads(r.content) == {}


@pytest.mark.parametrize("stato,corpo,messaggio", [
    (401, {"name": "werkzeug.exceptions.Unauthorized"}, "chiave API"),
    (403, {"name": "odoo.exceptions.AccessError", "message": "Aiaiai! record segreti"}, "nega l'accesso"),
    (404, {"name": "werkzeug.exceptions.NotFound"}, "non conosce"),
])
def test_errori_di_odoo(stato, corpo, messaggio):
    sistema = odoo.Odoo("https://acme.odoo.com", "", "k", transport=httpx.MockTransport(lambda r: httpx.Response(stato, json=corpo)))
    with pytest.raises(ErroreConnettore, match=messaggio):
        sistema.utente()


@pytest.mark.parametrize("stato,esito", [(401, True), (200, True), (404, "non risponde l'API di Odoo 19"),
                                         (500, "Odoo risponde 500: controlla"), (503, ErroreTemporaneo)])
def test_risponde_guarda_l_indirizzo_senza_chiave(stato, esito):
    viste = []

    def gestore(r):
        viste.append(r)
        return httpx.Response(stato, json={})
    sistema = odoo.Odoo("https://acme.odoo.com", "acme", "", transport=httpx.MockTransport(gestore))
    if esito is True:
        assert sistema.risponde() is True
    elif esito is ErroreTemporaneo:
        with pytest.raises(ErroreTemporaneo):
            sistema.risponde()
    else:
        with pytest.raises(ErroreConnettore, match=esito):
            sistema.risponde()
    assert str(viste[0].url) == "https://acme.odoo.com/json/2/res.users/context_get"


def test_i_campi_vuoti_di_odoo_non_diventano_false():
    dati = odoo.Odoo("https://x", "", "k").in_adabox(AZIENDE, {"name": "Verdi", "phone": False, "vat": "IT01234567897", "city": False})
    assert dati == {"nome": "Verdi", "partita_iva": "IT01234567897"}


# --- un account per utente e la visibilità -------------------------------------------------------------------------------

def test_ognuno_vede_in_adabox_cio_che_vede_in_odoo(s):
    _giro(s, "mario", "lucia")
    assert Opportunita.objects.count() == 3                                     # un record solo anche se lo vedono in due
    assert _vede(s["mario"], s["azienda"]) == {"Impianto (di Mario)"}
    assert _vede(s["lucia"], s["azienda"]) == {"Impianto (di Mario)", "Manutenzione (di Lucia)", "Persa (di Lucia)"}
    assert _vede(s["capo"], s["azienda"]) == set()                              # senza account non vede i dati di Odoo
    Opportunita.objects.create(azienda=s["azienda"], titolo="Nata in adabox")
    assert _vede(s["capo"], s["azienda"]) == {"Nata in adabox"}                  # le altre seguono le regole di sempre
    capo = User.objects.get(pk=s["capo"].pk)
    capo.user_permissions.add(Permission.objects.get(codename="vede_tutti_i_dati_esterni"))
    assert len(_vede(User.objects.get(pk=capo.pk), s["azienda"])) == 4


def test_venditore_commerciale_persa_e_cliente(s):
    _giro(s, "mario", "lucia")
    mia = Opportunita.objects.get(titolo="Impianto (di Mario)")
    ditta = Contatto.objects.get(tipo=Contatto.AZIENDA)
    assert mia.commerciale == s["mario"] and mia.contatto == ditta and mia.fase.nome == "Proposta"           # «Qualified» 50%: la più vicina è 60%
    assert Opportunita.objects.get(titolo="Persa (di Lucia)").stato == Opportunita.PERSA
    assert Opportunita.objects.get(titolo="Manutenzione (di Lucia)").commerciale == s["lucia"]
    anna = Contatto.objects.get(tipo=Contatto.PERSONA)
    assert anna.societa == ditta and anna.ruolo == "Acquisti" and anna.partita_iva == ""         # la partita IVA ereditata no
    assert ditta.partita_iva == "01234567897" and ditta.nazione == "IT"
    assert not Contatto.objects.filter(nome__in=["Mario Venditore", "Lucia Responsabile", "Azienda dell'istanza"]).exists()


def test_la_visibilita_segue_odoo_quando_cambia(s):
    _giro(s, "mario")
    assert _vede(s["mario"], s["azienda"]) == {"Impianto (di Mario)"}
    finto.scrivi(s["c"], {"user_id": 29}, "1", OPPORTUNITA)                         # riassegnata a Lucia in Odoo
    assert "non più visibili 1" in sincronia.giro_account(s["conti"]["mario"].pk)
    assert _vede(s["mario"], s["azienda"]) == set()
    assert not VisibilitaEsterna.objects.filter(utente=s["mario"]).filter(riferimento__content_type__model="opportunita").exists()


@pytest.mark.parametrize("come", ["spento", "senza ogni utente con la sua chiave", "eliminato"])
def test_i_dati_per_utente_restano_nascosti_quando_il_collegamento_si_ferma(s, come):
    """Spegnere il collegamento, togliere «Ogni utente con la sua chiave» o eliminarlo non allarga la visibilità:
    ognuno continua a vedere solo i record arrivati da Odoo che vedeva, finché esiste il loro collegamento esterno."""
    _giro(s, "mario", "lucia")
    assert not RiferimentoEsterno.objects.filter(sistema=OD, per_utente=False).exists()
    if come == "spento":
        CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(attivo=False)
    elif come == "eliminato":
        s["c"].delete()
        assert not AccountEsterno.objects.exists() and RiferimentoEsterno.objects.filter(sistema=OD).exists()
    else:
        CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(per_utente=False)
    tutte = {"Impianto (di Mario)", "Manutenzione (di Lucia)", "Persa (di Lucia)"}
    assert _vede(s["capo"], s["azienda"]) == set()
    assert not _vede(s["capo"], s["azienda"], Contatto) & {"Verdi Srl", "Anna Verdi"}
    assert _vede(s["mario"], s["azienda"]) == {"Impianto (di Mario)"}
    assert _vede(s["lucia"], s["azienda"]) == tutte
    RiferimentoEsterno.objects.filter(sistema=OD, content_type__model="opportunita", id_esterno="2").delete()
    assert _vede(s["capo"], s["azienda"]) == {"Manutenzione (di Lucia)"}          # senza collegamento esterno: regole di sempre


def test_scollegare_toglie_la_visibilita_solo_a_chi_scollega(client, s):
    _giro(s, "mario", "lucia")
    client.force_login(s["mario"])
    client.post(f"/connettori/account/{s['conti']['mario'].pk}/scollega/")
    assert not AccountEsterno.objects.filter(utente=s["mario"]).exists()
    assert _vede(s["mario"], s["azienda"]) == set()
    assert len(_vede(s["lucia"], s["azienda"])) == 3


def test_azienda_agganciata_per_partita_iva_e_persona_per_nome_nell_azienda(s):
    gia = Contatto.objects.create(azienda=s["azienda"], codice="C1", nome="Verdi S.r.l.", tipo=Contatto.AZIENDA, partita_iva="01234567897")
    anna = Contatto.objects.create(azienda=s["azienda"], codice="C2", nome="anna verdi", tipo=Contatto.PERSONA, societa=gia)
    omonima = Contatto.objects.create(azienda=s["azienda"], codice="C3", nome="Anna Verdi", tipo=Contatto.PERSONA)   # senza azienda: non è lei
    finto.scrivi(s["c"], {"email": False}, "39", PERSONE)
    _giro(s, "lucia")
    assert Contatto.objects.filter(tipo=Contatto.AZIENDA).count() == 1
    assert riferimenti.id_esterno(gia, OD) == sincronia.chiave_azienda("38")
    assert riferimenti.id_esterno(anna, OD) == "39" and riferimenti.id_esterno(omonima, OD) is None


def test_stessa_partita_iva_su_due_contatti_non_si_sceglie(s):
    for i in (1, 2):
        Contatto.objects.create(azienda=s["azienda"], codice=f"C{i}", nome=f"Verdi {i}", tipo=Contatto.AZIENDA, partita_iva="01234567897")
    testo = sincronia.giro_account(s["conti"]["lucia"].pk)
    assert "saltate 1" in testo and Contatto.objects.filter(tipo=Contatto.AZIENDA).count() == 2


def test_un_errore_temporaneo_non_chiede_di_ricollegare_l_account(s, monkeypatch):
    monkeypatch.setattr(odoo.Odoo, "modificati", lambda *a, **k: (_ for _ in ()).throw(ErroreTemporaneo("Odoo risponde 503")))
    with pytest.raises(ErroreTemporaneo):
        sincronia.giro_account(s["conti"]["mario"].pk)
    conto = AccountEsterno.objects.get(pk=s["conti"]["mario"].pk)
    assert not conto.in_errore and conto.ultimo_esito == "Odoo risponde 503, si riprova più tardi"


def test_il_cron_accoda_un_giro_per_account(s):
    from core.models import Lavoro
    Lavoro.objects.all().delete()
    sincronia.giro_di_tutti()
    assert Lavoro.objects.filter(funzione="connettori.sincronia.giro_account").count() == 2
    assert not Lavoro.objects.filter(funzione="connettori.sincronia.giro").exists()


def test_un_filtro_rotto_nasconde_tutto(s, monkeypatch):
    def rotto(vista, request, qs):
        raise RuntimeError("boom")
    monkeypatch.setattr(regole, "_FILTRI", [*regole._FILTRI, rotto])
    Opportunita.objects.create(azienda=s["azienda"], titolo="Nata in adabox")
    assert _vede(s["capo"], s["azienda"]) == set()


# --- pagine e modulo -----------------------------------------------------------------------------------------------------

def test_ognuno_collega_il_suo_account_dalla_pagina(client, s):
    nuovo = _utente("nuovo", s["azienda"])
    client.force_login(nuovo)
    assert "Odoo" in client.get("/connettori/account/").content.decode()
    client.post(f"/connettori/account/{s['c'].pk}/collega/", {"chiave": "sbagliata"})
    assert not AccountEsterno.objects.filter(utente=nuovo).exists()
    client.post(f"/connettori/account/{s['c'].pk}/collega/", {"chiave": finto.chiave(28)})          # l'account di Mario
    assert not AccountEsterno.objects.filter(utente=nuovo).exists()
    client.post(f"/connettori/account/{s['c'].pk}/collega/", {"chiave": finto.chiave(2)})
    voce = AccountEsterno.objects.get(utente=nuovo)
    assert voce.id_utente_esterno == "2" and voce.chiave() == finto.chiave(2) and finto.chiave(2) not in voce.chiave_cifrata
    assert "Collegato" in client.get("/connettori/account/").content.decode()
    client.post(f"/connettori/account/{voce.pk}/scollega/")
    assert not AccountEsterno.objects.filter(utente=nuovo).exists()


def test_il_modulo_controlla_odoo_e_il_per_utente():
    base = {"modalita": "vera", "attivo": "on", "aziende": "on", "opportunita": "on"}
    f = CollegamentoForm(data={**base, "sistema": "hubspot", "comanda": "esterno", "per_utente": "on", "nuovo_token": "t"})
    assert "per_utente" in f.errors
    f = CollegamentoForm(data={**base, "sistema": OD, "comanda": "adabox", "per_utente": "on", "indirizzo": "https://acme.odoo.com"})
    assert "comanda" in f.errors
    f = CollegamentoForm(data={**base, "sistema": OD, "comanda": "esterno", "indirizzo": "http://acme.odoo.com:8069"})
    assert "indirizzo" in f.errors and "nuovo_token" in f.errors
    f = CollegamentoForm(data={**base, "sistema": OD, "comanda": "esterno", "per_utente": "on", "indirizzo": "https://acme.odoo.com/", "database": "acme"})
    assert f.is_valid(), f.errors
    assert f.cleaned_data["indirizzo"] == "https://acme.odoo.com"


# --- da adabox a Odoo, con la chiave di chi salva --------------------------------------------------------------------

def _salva(capture, utente, funzione):
    from core import registro
    with capture(execute=True), registro.origine("ui", utente):
        return funzione()


def test_la_modifica_in_adabox_torna_in_odoo_con_la_chiave_di_chi_salva(s, django_capture_on_commit_callbacks):
    from connettori.models import RecordProva
    CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(scrive_da_adabox=True)
    _giro(s, "mario", "lucia")
    mia = Opportunita.objects.get(titolo="Impianto (di Mario)")

    def cambia():
        mia.titolo = "Impianto Verdi, seconda offerta"
        mia.save()
    _salva(django_capture_on_commit_callbacks, s["mario"], cambia)
    assert RecordProva.objects.get(collegamento=s["c"], tipo=OPPORTUNITA, id_esterno="1").proprieta["name"] == "Impianto Verdi, seconda offerta"
    assert "Impianto Verdi, seconda offerta" in _vede(s["mario"], s["azienda"])


def test_odoo_rifiuta_e_il_record_lo_dice(s, django_capture_on_commit_callbacks):
    from connettori.models import RecordProva
    from core.models import Messaggio
    CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(scrive_da_adabox=True)
    _giro(s, "lucia")
    sua = Opportunita.objects.get(titolo="Manutenzione (di Lucia)")

    def cambia():
        sua.titolo = "Tentativo di Mario"
        sua.save()
    _salva(django_capture_on_commit_callbacks, s["mario"], cambia)                  # in Odoo Mario non la vede
    assert RecordProva.objects.get(collegamento=s["c"], tipo=OPPORTUNITA, id_esterno="2").proprieta["name"] == "Manutenzione (di Lucia)"
    nota = Messaggio.objects.get(object_id=sua.pk, content_type__model="opportunita", tipo=Messaggio.SISTEMA)
    assert "Non scritto in Odoo" in nota.corpo and "mario" in nota.corpo
    assert not AccountEsterno.objects.get(pk=s["conti"]["mario"].pk).in_errore     # la chiave è buona: è il record a non essere suo


def test_senza_account_o_senza_utente_non_si_scrive(s, django_capture_on_commit_callbacks):
    from connettori.models import RecordProva
    from core.models import Lavoro
    CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(scrive_da_adabox=True)
    _giro(s, "lucia")
    sua = Opportunita.objects.get(titolo="Manutenzione (di Lucia)")
    Lavoro.objects.all().delete()

    def cambia(titolo):
        def f():
            sua.titolo = titolo
            sua.save()
        return f
    _salva(django_capture_on_commit_callbacks, s["capo"], cambia("Dal capo"))       # nessun account
    with django_capture_on_commit_callbacks(execute=True):                          # lavoro di sistema: nessun utente
        cambia("Dal sistema")()
    assert RecordProva.objects.get(collegamento=s["c"], tipo=OPPORTUNITA, id_esterno="2").proprieta["name"] == "Manutenzione (di Lucia)"
    assert Lavoro.objects.filter(funzione="connettori.sincronia.scrivi_opportunita").count() == 1     # solo quello del capo, saltato


def test_senza_account_o_da_un_lavoro_il_record_dice_che_non_e_passato(s, django_capture_on_commit_callbacks):
    from core.models import Messaggio
    CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(scrive_da_adabox=True)
    _giro(s, "lucia")
    sua = Opportunita.objects.get(titolo="Manutenzione (di Lucia)")

    def cambia(titolo):
        def f():
            sua.titolo = titolo
            sua.save()
        return f

    def note():
        return list(Messaggio.objects.filter(object_id=sua.pk, content_type__model="opportunita", tipo=Messaggio.SISTEMA,
                                             corpo__startswith="Non scritto").values_list("corpo", flat=True))
    _salva(django_capture_on_commit_callbacks, s["capo"], cambia("Dal capo"))
    assert note() == ["Non scritto in Odoo: capo non ha collegato il suo account in «I miei account esterni»."]
    for titolo in ("Dal sistema", "Ancora dal sistema"):                         # la stessa nota una volta sola
        with django_capture_on_commit_callbacks(execute=True):
            cambia(titolo)()
    assert note()[0] == "Non scritto in Odoo: l'ha salvato un lavoro automatico, che non ha la chiave di un utente."
    assert len(note()) == 2


def test_cio_che_nasce_in_adabox_resta_di_tutti_anche_dopo_odoo(s, django_capture_on_commit_callbacks):
    """Scritto in Odoo con la chiave di chi salva, un contatto nato in adabox segue le regole di sempre: lo vedono
    anche i colleghi, prima e dopo che torna dal giro."""
    CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(scrive_da_adabox=True)
    ditta = _salva(django_capture_on_commit_callbacks, s["mario"], lambda: Contatto.objects.create(
        azienda=s["azienda"], codice="C10", nome="Bianchi Srl", tipo=Contatto.AZIENDA, partita_iva="00743110157"))
    _salva(django_capture_on_commit_callbacks, s["mario"], lambda: Contatto.objects.create(
        azienda=s["azienda"], codice="C11", nome="Paolo Bianchi", tipo=Contatto.PERSONA, email="paolo@bianchi.it", societa=ditta))
    nati = {"Bianchi Srl", "Paolo Bianchi"}
    assert nati <= _vede(s["lucia"], s["azienda"], Contatto) and nati <= _vede(s["capo"], s["azienda"], Contatto)
    assert RiferimentoEsterno.objects.filter(sistema=OD, nato_in_adabox=True, per_utente=False).count() == 2
    _giro(s, "mario", "lucia")
    capo = _vede(s["capo"], s["azienda"], Contatto)
    assert nati <= capo and not {"Verdi Srl", "Anna Verdi"} & capo           # quelli arrivati da Odoo restano per utente
    assert not RiferimentoEsterno.objects.filter(sistema=OD, nato_in_adabox=True, per_utente=True).exists()


def test_azienda_creata_in_adabox_va_in_odoo_e_resta_visibile(s, django_capture_on_commit_callbacks):
    from connettori.models import RecordProva
    CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(scrive_da_adabox=True)
    nuova = _salva(django_capture_on_commit_callbacks, s["mario"], lambda: Contatto.objects.create(
        azienda=s["azienda"], codice="C9", nome="Neri Spa", tipo=Contatto.AZIENDA, partita_iva="01234567897"))
    assert RecordProva.objects.filter(collegamento=s["c"], tipo=AZIENDE).count() == 1    # stessa partita IVA di Verdi: la stessa azienda, niente doppioni
    assert riferimenti.id_esterno(nuova, OD) == sincronia.chiave_azienda("38")
    altra = _salva(django_capture_on_commit_callbacks, s["mario"], lambda: Contatto.objects.create(
        azienda=s["azienda"], codice="C10", nome="Bianchi Srl", tipo=Contatto.AZIENDA, partita_iva="00743110157"))
    in_odoo = RecordProva.objects.get(collegamento=s["c"], tipo=AZIENDE, proprieta__name="Bianchi Srl")
    assert in_odoo.proprieta["vat"] == "IT00743110157"
    assert {"Bianchi Srl", "Neri Spa"} <= _vede(s["mario"], s["azienda"], Contatto) and riferimenti.id_esterno(altra, OD)


def test_scrive_da_adabox_solo_per_utente():
    f = CollegamentoForm(data={"sistema": OD, "modalita": "prova", "comanda": "esterno", "attivo": "on", "scrive_da_adabox": "on"})
    assert "scrive_da_adabox" in f.errors


# --- calendario ------------------------------------------------------------------------------------------------------

def test_gli_appuntamenti_di_odoo_arrivano_nel_calendario(s):
    import datetime

    from calendario.models import Evento
    from connettori.sistemi.base import EVENTI
    from django.utils import timezone
    CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(calendario=True)
    finto.scrivi(s["c"], {"name": "Visita da Verdi", "start": "2026-11-20 09:00:00", "stop": "2026-11-20 10:30:00", "location": "Bergamo",
                          "description": "<div><p>Portare il <b>catalogo</b></p><br><strong>Organizzato da</strong><br>Mario Venditore</div>",
                          "user_id": 28, "partner_ids": [36, 37, 39]}, "1", EVENTI)
    finto.scrivi(s["c"], {"name": "Fiera", "allday": True, "start_date": "2026-12-01", "stop_date": "2026-12-02", "start": "2026-12-01 08:00:00",
                          "stop": "2026-12-02 18:00:00", "user_id": 29, "partner_ids": [37], "privacy": "private"}, "2", EVENTI)
    assert "appuntamenti: creati 2" in sincronia.giro_account(s["conti"]["mario"].pk)
    visita, fiera = Evento.objects.get(titolo="Visita da Verdi"), Evento.objects.get(titolo="Fiera")
    assert visita.inizio == datetime.datetime(2026, 11, 20, 9, 0, tzinfo=datetime.timezone.utc) and visita.luogo == "Bergamo"
    assert visita.descrizione == "Portare il catalogo" and visita.promemoria == 0                   # il blocco di Odoo tolto
    assert visita.organizzatore == s["mario"] and list(visita.partecipanti.all()) == [s["lucia"]]
    assert [c.nome for c in visita.contatti.all()] == ["Anna Verdi"]
    assert fiera.tutto_il_giorno and fiera.privato and fiera.organizzatore == s["lucia"]
    assert timezone.localtime(fiera.inizio).date() == datetime.date(2026, 12, 1) and timezone.localtime(fiera.fine).date() == datetime.date(2026, 12, 2)
    assert "appuntamenti: creati 0, aggiornati 0, uguali 2" in sincronia.giro_account(s["conti"]["mario"].pk)        # rileggere non cambia
    request = RequestFactory().get("/")
    request.user, request.azienda = s["capo"], s["azienda"]
    assert not registry.per_modello(Evento).get_queryset(request).exists()                         # senza account non li vede
    request.user = s["mario"]
    assert registry.per_modello(Evento).get_queryset(request).filter(titolo="Visita da Verdi").exists()


def test_il_calendario_solo_da_odoo():
    f = CollegamentoForm(data={"sistema": "hubspot", "modalita": "prova", "comanda": "esterno", "attivo": "on", "calendario": "on"})
    assert "calendario" in f.errors


# --- ordini di vendita -------------------------------------------------------------------------------------------------

@pytest.fixture
def ordini(s):
    from connettori.sistemi.base import ORDINI
    import fiscale
    from connettori.sistemi.prova_odoo import PRODOTTI, RIGHE
    import prodotti
    call_command("loaddata", str(Path(fiscale.__file__).parent / "data" / "iniziali.json"), verbosity=0)      # le aliquote IVA
    call_command("loaddata", str(Path(prodotti.__file__).parent / "data" / "iniziali.json"), verbosity=0)     # le unità di misura
    CollegamentoEsterno.objects.filter(pk=s["c"].pk).update(ordini=True)
    finto.scrivi(s["c"], {"default_code": "VLV-1", "barcode": "8000000000017", "name": "Valvola", "list_price": 120.0, "type": "consu", "taxes_id": [1]}, "8", PRODOTTI)
    finto.scrivi(s["c"], {"default_code": "INST", "barcode": False, "name": "Installazione", "list_price": 300.0, "type": "service", "taxes_id": [1]}, "9", PRODOTTI)
    finto.scrivi(s["c"], {"name": "S00001", "state": "sale", "date_order": "2026-11-11 14:54:11", "validity_date": "2026-12-11", "partner_id": 39,
                          "user_id": 28, "client_order_ref": "ODA 77", "opportunity_id": 1}, "1", ORDINI)
    finto.scrivi(s["c"], {"name": "S00002", "state": "draft", "date_order": "2026-11-12 09:00:00", "partner_id": 38, "user_id": 29}, "2", ORDINI)
    righe = [(1, {"order_id": 1, "sequence": 10, "display_type": False, "product_id": 8, "name": "Valvola", "product_uom_qty": 2.0, "price_unit": 120.0,
                  "discount": 10.0, "tax_ids": [1, 103]}),
             (2, {"order_id": 1, "sequence": 20, "display_type": "line_section", "product_id": False, "name": "Servizi", "product_uom_qty": 0.0,
                  "price_unit": 0.0, "discount": 0.0, "tax_ids": []}),
             (3, {"order_id": 1, "sequence": 30, "display_type": False, "product_id": 9, "name": "Installazione", "product_uom_qty": 1.0, "price_unit": 300.0,
                  "discount": 0.0, "tax_ids": [9, 95]}),
             (4, {"order_id": 2, "sequence": 10, "display_type": False, "product_id": 8, "name": "Valvola", "product_uom_qty": 1.0, "price_unit": 120.0,
                  "discount": 0.0, "tax_ids": [1]})]
    for i, dati in righe:
        finto.scrivi(s["c"], dati, str(i), RIGHE)
    return s


def test_gli_ordini_di_odoo_arrivano_con_righe_prodotti_e_aliquote(ordini):
    from decimal import Decimal

    from fiscale.models import AliquotaIva
    from prodotti.models import Prodotto
    from vendite.models import OrdineVendita
    s = ordini
    AliquotaIva.objects.get_or_create(codice="N3.1", defaults={"descrizione": "Non imponibile esportazioni", "percentuale": 0, "natura": "N3.1"})
    gia = Prodotto.objects.create(azienda=s["azienda"], codice="VLV-1", nome="Valvola ottone")         # c'è già: si riusa
    testo = sincronia.giro_account(s["conti"]["mario"].pk)
    assert "ordini di vendita: creati 1" in testo, testo
    o = OrdineVendita.objects.get(numero="S00001")
    assert o.stato == OrdineVendita.CONFERMATO and o.numero_ordine == "S00001" and o.riferimento_cliente == "ODA 77"
    assert o.cliente.nome == "Verdi Srl" and o.commerciale == s["mario"] and o.opportunita_id == Opportunita.objects.get(titolo="Impianto (di Mario)").pk
    righe = list(o.righe.order_by("pk"))
    assert [r.descrizione for r in righe] == ["Valvola", "Servizi", "Installazione"]
    assert righe[0].prodotto == gia and righe[0].sconto == Decimal("10") and righe[0].aliquota.codice == "22"        # non l'INPS al 4%
    assert righe[1].prodotto is None and righe[1].importo == 0
    assert righe[2].prodotto.codice == "INST" and righe[2].prodotto.tipo == Prodotto.SERVIZIO and righe[2].aliquota.codice == "N3.1"
    assert o.imponibile == Decimal("516.00") and o.totale == Decimal("563.52")                 # 216 + 300, IVA 22% solo sulla valvola
    assert "uguali 1" in sincronia.giro_account(s["conti"]["mario"].pk).split("ordini di vendita")[1]


def test_un_ordine_di_odoo_non_si_modifica_non_si_fattura_non_si_consegna(client, ordini):
    from django.core.exceptions import ValidationError

    from core import esterni
    from fatturazione import operazioni
    from magazzino import collegamenti
    from magazzino.models import Consegna
    from vendite.models import OrdineVendita
    s = ordini
    sincronia.giro_account(s["conti"]["mario"].pk)
    o = OrdineVendita.objects.get(numero="S00001")
    assert esterni.gestito_da(o) == "Odoo"
    with pytest.raises(ValidationError, match="Odoo"):
        operazioni.da_ordine(o)
    assert collegamenti.consegna_da_ordine(OrdineVendita, o) is None and not Consegna.objects.exists()
    vista = registry.per_modello(OrdineVendita)
    request = RequestFactory().get("/")
    root = User.objects.create_superuser("root", "root@x.it", "x")
    root.profilo.aziende.set([s["azienda"]])
    root.profilo.azienda_predefinita = s["azienda"]
    root.profilo.save()
    request.user, request.azienda = root, s["azienda"]
    assert not vista.has_change_permission(request, o) and not vista.has_delete_permission(request, o) and vista.get_buttons(request, o) == []
    client.force_login(root)
    pagina = client.get(f"/vendite/ordini/{o.pk}/").content.decode()
    assert "arriva da Odoo" in pagina
    propria = OrdineVendita.objects.create(azienda=s["azienda"], cliente=o.cliente)
    assert esterni.gestito_da(propria) is None and vista.has_change_permission(request, propria)


def test_ognuno_vede_i_suoi_ordini_ma_i_prodotti_sono_di_tutti(ordini):
    from prodotti.models import Prodotto
    from vendite.models import OrdineVendita
    s = ordini
    sincronia.giro_account(s["conti"]["mario"].pk)
    sincronia.giro_account(s["conti"]["lucia"].pk)

    def numeri(utente, modello=OrdineVendita, campo="numero"):
        request = RequestFactory().get("/")
        request.user, request.azienda = utente, s["azienda"]
        return set(registry.per_modello(modello).get_queryset(request).values_list(campo, flat=True))
    assert numeri(s["mario"]) == {"S00001"} and numeri(s["lucia"]) == {"S00001", "S00002"}
    assert {"VLV-1", "INST"} <= numeri(s["capo"], Prodotto, "codice")                          # il catalogo non è filtrato
