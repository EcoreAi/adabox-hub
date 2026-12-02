"""Note spese, difetti minori: la pagina «Rimborso di …» (niente promesse di abbinamenti, motivo vero dell'elenco
vuoto, data del movimento), categorie spente e chilometriche, km e importi delle righe, chi conta tra le note da
approvare, le rimborsate nel riepilogo, l'azienda del dipendente, «Segna rimborsate», le proprie note, l'IVA del
riaddebito e gli importi alla italiana."""
import datetime
from decimal import Decimal

import pytest
from django.apps import apps
from django.contrib.auth.models import Permission, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from core.models import Azienda
from personale.models import Dipendente, Reparto
from spese import dashboard, flusso, riepilogo
from spese.models import CategoriaSpesa, NotaSpese, RigaSpesa
from spese.tests.test_riaddebito import _approvata
from spese.tests.test_spese import OGGI, _form, _nota_pronta, _utente, scena  # noqa: F401  (fixture)


def _con(utente, *codici):
    utente.user_permissions.add(*Permission.objects.filter(codename__in=codici))
    return User.objects.get(pk=utente.pk)


# ---------- la pagina «Rimborso di …»

@pytest.mark.skipif(not apps.is_installed("banca"), reason="serve Banca")
def test_pagina_del_rimborso_dice_il_vero(client, scena):
    """Senza poter abbinare i movimenti la pagina lo dice (non «nessuna uscita negli ultimi 45 giorni»); senza uscite
    adatte dice il periodo vero, da 45 giorni prima a 45 dopo; «Nessuno» non promette un abbinamento che non c'è; con
    un'uscita da scegliere «Rimborsata il» è vuoto, così vale la data del movimento."""
    from banca.models import Conto, MovimentoBanca
    nota = _approvata(scena)
    hr = _con(scena["hr_u"], "view_movimentobanca")
    client.force_login(hr)
    pagina = client.get(f"/spese/rimborso/{nota.pk}/").content.decode()
    assert "per scegliere il movimento serve poter abbinare i movimenti in Banca" in pagina
    assert "negli ultimi 45 giorni" not in pagina and "lo abbino dopo" not in pagina
    hr = _con(hr, "add_abbinamento")
    client.force_login(hr)
    pagina = client.get(f"/spese/rimborso/{nota.pk}/").content.decode()
    dal, al = OGGI - datetime.timedelta(days=45), OGGI + datetime.timedelta(days=45)
    assert f"non c'è un'uscita da abbinare che copra 70,00 € tra il {dal:%d/%m/%Y} e il {al:%d/%m/%Y}" in pagina
    assert f'name="data" value="{OGGI:%Y-%m-%d}"' in pagina                  # niente da scegliere: oggi
    conto = Conto.objects.create(azienda=scena["azienda"], nome="Principale", iban="IT60X0542811101000000123456")
    giorno = OGGI - datetime.timedelta(days=5)
    uscita = MovimentoBanca.objects.create(azienda=scena["azienda"], conto=conto, data=giorno, importo=-nota.totale,
                                           descrizione="Bonifico rimborso", impronta="m")
    pagina = client.get(f"/spese/rimborso/{nota.pk}/").content.decode()
    assert "Bonifico rimborso" in pagina and 'name="data" value=""' in pagina and "lo abbino dopo" not in pagina
    client.post(f"/spese/rimborso/{nota.pk}/", {"movimento": uscita.pk, "data": ""})
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.RIMBORSATA and nota.rimborsata_il == giorno


# ---------- categorie e righe

def test_categoria_spenta_non_si_sceglie_ma_la_riga_la_tiene(client, scena):
    nota = NotaSpese.objects.create(azienda=scena["azienda"], dipendente=scena["mario"], titolo="Vecchia")
    RigaSpesa.objects.create(nota=nota, categoria=scena["altro"], descrizione="Cancelleria", importo=Decimal(10))
    CategoriaSpesa.objects.filter(pk=scena["altro"].pk).update(attiva=False)
    client.force_login(scena["mario_u"])
    nuova = client.get("/spese/note/nuovo/").context["formsets"][0][1].forms[0]
    assert scena["altro"] not in nuova.fields["categoria"].queryset and scena["vitto"] in nuova.fields["categoria"].queryset
    modifica = client.get(f"/spese/note/{nota.pk}/modifica/").context["formsets"][0][1].forms[0]
    assert scena["altro"] in modifica.fields["categoria"].queryset
    r = client.post("/spese/note/nuovo/", _form([{"categoria": scena["altro"].pk, "descrizione": "X", "importo": "5"}]))
    assert r.status_code == 200 and NotaSpese.objects.count() == 1


def test_rimborso_chilometrico_vuole_la_tariffa(scena):
    km = scena["km"]
    km.tariffa_km = Decimal(0)
    with pytest.raises(ValidationError) as errore:
        km.full_clean()
    assert "tariffa_km" in errore.value.message_dict
    km.save()                                                # una categoria già così: la riga non si salva a 0 €
    nota = NotaSpese.objects.create(azienda=scena["azienda"], dipendente=scena["mario"], titolo="X")
    with pytest.raises(ValidationError) as errore:
        RigaSpesa(nota=nota, categoria=km, descrizione="Cliente", km=Decimal(50)).full_clean()
    assert "non ha la tariffa al km" in errore.value.message_dict["categoria"][0]


def test_km_e_importo_dove_contano(client, scena):
    """I km in una categoria non chilometrica e un importo scritto a mano in una chilometrica (diverso da km ×
    tariffa) sono errori, non dati che restano senza contare o che si sovrascrivono in silenzio. Correggendo i km di
    una riga già salvata, l'importo di prima si ricalcola."""
    client.force_login(scena["mario_u"])
    r = client.post("/spese/note/nuovo/", _form([{"categoria": scena["vitto"].pk, "descrizione": "Pranzo",
                                                  "importo": "20", "km": "30"}]))
    assert r.status_code == 200 and not NotaSpese.objects.exists()
    assert "I km contano solo" in r.content.decode()
    r = client.post("/spese/note/nuovo/", _form([{"categoria": scena["km"].pk, "descrizione": "Cliente", "km": "100",
                                                  "importo": "50"}]))
    assert r.status_code == 200 and "km × tariffa (42,00 €)" in r.content.decode() and not NotaSpese.objects.exists()
    r = client.post("/spese/note/nuovo/", _form([{"categoria": scena["km"].pk, "descrizione": "Cliente", "km": "100",
                                                  "importo": "42.00"}]))
    nota = NotaSpese.objects.get()
    riga = nota.righe.get()
    assert r.status_code == 302 and riga.importo == Decimal("42.00")
    dati = {"titolo": nota.titolo, "righe0-TOTAL_FORMS": "1", "righe0-INITIAL_FORMS": "1", "righe0-MIN_NUM_FORMS": "0",
            "righe0-MAX_NUM_FORMS": "1000", "righe0-0-id": riga.pk, "righe0-0-nota": nota.pk, "righe0-0-data": OGGI.isoformat(),
            "righe0-0-categoria": scena["km"].pk, "righe0-0-descrizione": "Cliente", "righe0-0-km": "120",
            "righe0-0-importo": "42.00"}
    assert client.post(f"/spese/note/{nota.pk}/modifica/", dati).status_code == 302
    riga.refresh_from_db()
    assert riga.km == Decimal(120) and riga.importo == Decimal("50.40")


# ---------- chi conta tra le note da approvare

def _da_approvare(rf, utente, azienda):
    r = rf.get("/")
    r.user, r.azienda = User.objects.get(pk=utente.pk), azienda
    voce = riepilogo.voci(r, timezone.now(), OGGI)[0]
    return dashboard.kpi(r)["kpi"][0]["valore"], voce["numero"]


def test_il_responsabile_di_reparto_conta_solo_le_note_che_decide(rf, scena):
    """Una nota di chi ha un responsabile nella scheda la decide lui, non il responsabile del reparto: al reparto
    risulta da approvare solo quella di chi non ha un responsabile nella scheda."""
    capo_reparto_u = _utente("capoparto")
    capo_reparto = Dipendente.objects.create(azienda=scena["azienda"], nome="Rita", cognome="Neri", utente=capo_reparto_u)
    reparto = Reparto.objects.create(azienda=scena["azienda"], nome="Commerciale", responsabile=capo_reparto)
    Dipendente.objects.filter(pk=scena["mario"].pk).update(reparto=reparto)       # ha già il capo nella scheda
    luca_u = _utente("luca")
    luca = Dipendente.objects.create(azienda=scena["azienda"], nome="Luca", cognome="Blu", utente=luca_u, reparto=reparto)
    di_mario = _nota_pronta(scena)
    flusso.invia(di_mario, scena["mario_u"])
    assert not flusso.puo_decidere(capo_reparto_u, NotaSpese.objects.get(pk=di_mario.pk))
    assert _da_approvare(rf, capo_reparto_u, scena["azienda"]) == (0, 0)
    assert _da_approvare(rf, scena["capo_u"], scena["azienda"]) == (1, 1)
    di_luca = NotaSpese.objects.create(azienda=scena["azienda"], dipendente=luca, titolo="Fiera")
    RigaSpesa.objects.create(nota=di_luca, categoria=scena["km"], descrizione="Fiera", km=Decimal(10))
    flusso.invia(di_luca, luca_u)
    assert flusso.puo_decidere(capo_reparto_u, NotaSpese.objects.get(pk=di_luca.pk))
    assert _da_approvare(rf, capo_reparto_u, scena["azienda"]) == (1, 1)


# ---------- le rimborsate nel riepilogo

def test_nel_riepilogo_conta_quando_il_rimborso_e_registrato(rf, scena):
    """Un rimborso registrato dopo l'ultimo accesso compare anche con una data passata (quella del movimento); uno
    registrato prima non ricompare, anche se la sua data è futura."""
    nota = _approvata(scena)
    accesso = timezone.now() - datetime.timedelta(hours=1)
    flusso.rimborsa(nota, scena["hr_u"], OGGI - datetime.timedelta(days=10))
    r = rf.get("/")
    r.user, r.azienda = User.objects.get(pk=scena["mario_u"].pk), scena["azienda"]
    assert riepilogo.voci(r, accesso, OGGI)[1]["numero"] == 1
    NotaSpese.objects.filter(pk=nota.pk).update(rimborsata_il=OGGI + datetime.timedelta(days=5),
                                                rimborso_registrato_il=timezone.now() - datetime.timedelta(days=2))
    assert riepilogo.voci(r, accesso, OGGI)[1]["numero"] == 0


# ---------- l'azienda del dipendente

def test_una_nota_nasce_solo_nell_azienda_della_propria_scheda(client, scena):
    altra = Azienda.objects.create(nome="Seconda Srl")
    mario = scena["mario_u"]
    mario.profilo.aziende.add(altra)
    mario.profilo.azienda_predefinita = altra
    mario.profilo.save()
    client.force_login(User.objects.get(pk=mario.pk))
    assert client.get("/spese/note/nuovo/").status_code == 403
    r = client.post("/spese/note/nuovo/", _form([{"categoria": scena["km"].pk, "descrizione": "X", "km": "10"}]))
    assert r.status_code == 403 and not NotaSpese.objects.exists()


# ---------- «Segna rimborsate» e le proprie note

def test_segna_rimborsate_solo_a_chi_rimborsa_e_dice_che_cosa_salta(client, scena):
    from core.viste import registry
    vista = registry.per_modello(NotaSpese)
    richiesta = type("R", (), {"user": scena["mario_u"], "azienda": scena["azienda"]})()
    assert "rimborsa_selezionate" not in [n for n, _ in vista.get_actions(richiesta)]
    richiesta.user = scena["hr_u"]
    assert "rimborsa_selezionate" in [n for n, _ in vista.get_actions(richiesta)]
    approvata, bozza = _approvata(scena), _nota_pronta(scena)
    client.force_login(scena["mario_u"])
    assert client.post("/spese/note/azione/rimborsa_selezionate/", {"pk": [approvata.pk]}).status_code == 403
    client.force_login(scena["hr_u"])
    r = client.post("/spese/note/azione/rimborsa_selezionate/", {"pk": [approvata.pk, bozza.pk]}, follow=True)
    testo = r.content.decode()
    assert "Note rimborsate: 1, con la data di oggi, senza movimento della banca e senza cassa." in testo
    assert "Non approvate, restano come sono: 1." in testo
    assert NotaSpese.objects.get(pk=approvata.pk).stato == NotaSpese.RIMBORSATA


def _nota_di_hr(scena):
    hr = scena["hr_u"]
    scheda = Dipendente.objects.create(azienda=scena["azienda"], nome="Ugo", cognome="Verdi", utente=hr,
                                       responsabile=scena["mario"].responsabile)
    nota = NotaSpese.objects.create(azienda=scena["azienda"], dipendente=scheda, titolo="Corso")
    RigaSpesa.objects.create(nota=nota, categoria=scena["km"], descrizione="Corso", km=Decimal(10))
    flusso.invia(nota, hr)
    flusso.decidi(nota, scena["capo_u"], True)
    return NotaSpese.objects.get(pk=nota.pk)


def test_le_proprie_note_le_rimborsa_un_altro(client, scena):
    """Chi ha «Responsabile» non segna rimborsate le proprie note se c'è un altro che può farlo: niente pulsante,
    pagina 403, le righe selezionate le salta."""
    nota = _nota_di_hr(scena)
    collega = _utente("hr2", "vedi_tutte_note")
    hr = scena["hr_u"]
    assert not flusso.puo_rimborsare(hr, nota) and flusso.puo_rimborsare(collega, nota)
    with pytest.raises(PermissionDenied):
        flusso.rimborsa(nota, hr)
    client.force_login(hr)
    assert "/bottone/rimborsa/" not in client.get(f"/spese/note/{nota.pk}/").content.decode()
    assert client.post(f"/spese/note/{nota.pk}/bottone/rimborsa/").status_code == 403
    assert client.get(f"/spese/rimborso/{nota.pk}/").status_code == 403
    r = client.post("/spese/note/azione/rimborsa_selezionate/", {"pk": [nota.pk]}, follow=True)
    assert "Tue, le rimborsa un altro: 1." in r.content.decode()
    assert NotaSpese.objects.get(pk=nota.pk).stato == NotaSpese.APPROVATA
    client.force_login(collega)
    client.post(f"/spese/note/{nota.pk}/bottone/rimborsa/")
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.RIMBORSATA


def test_le_proprie_note_se_nessun_altro_puo_e_resta_scritto(scena):
    from core import chatter
    nota = _nota_di_hr(scena)                          # nell'azienda nessun altro ha «Responsabile» delle Note spese
    assert flusso.puo_rimborsare(scena["hr_u"], nota)
    flusso.rimborsa(nota, scena["hr_u"])
    nota.refresh_from_db()
    assert nota.stato == NotaSpese.RIMBORSATA
    assert any(flusso.DA_SOLO in m.corpo for m in chatter.messaggi_di(nota))


# ---------- IVA del riaddebito e importi alla italiana

@pytest.mark.skipif(not apps.is_installed("fatturazione"), reason="serve Fatturazione")
def test_riaddebito_scorpora_l_iva_dagli_importi(scena):
    """L'importo della spesa è IVA compresa: nella fattura il prezzo è senza IVA e il totale torna all'importo."""
    from contatti.models import Contatto
    from fiscale.models import AliquotaIva
    from spese import riaddebito
    iva = AliquotaIva.objects.filter(codice="22").first() or AliquotaIva.objects.create(
        codice="22", descrizione="IVA 22%", percentuale=Decimal(22))
    rossi = Contatto.objects.create(azienda=scena["azienda"], nome="Rossi Srl")
    _approvata(scena, rossi)
    (riga,) = riaddebito.da_riaddebitare(scena["azienda"])
    f = riaddebito.fattura(scena["azienda"], rossi, [riga.pk])
    (rf,) = f.righe.all()
    assert rf.aliquota == iva and rf.prezzo == Decimal("32.7869") and rf.importo == Decimal("32.79")
    f.refresh_from_db()
    assert f.totale == Decimal("40.00")


def test_importi_alla_italiana_nei_messaggi_e_negli_errori(scena):
    from core import chatter
    nota = NotaSpese.objects.create(azienda=scena["azienda"], dipendente=scena["mario"], titolo="Fiera")
    RigaSpesa.objects.create(nota=nota, categoria=scena["km"], descrizione="Fiera", km=Decimal(2500))   # 1.050,00 €
    flusso.invia(nota, scena["mario_u"])
    assert any("1.050,00 €" in m.corpo for m in chatter.messaggi_di(nota))
    with pytest.raises(ValidationError, match="Oltre il limite di 40,00 €"):
        RigaSpesa(nota=nota, categoria=scena["vitto"], descrizione="Cena", importo=Decimal(55)).full_clean()


@pytest.mark.skipif(not apps.is_installed("analitica"), reason="serve Analitica")
def test_imputa_dalla_nota_copre_tutti_i_giorni_delle_spese(client, scena):
    """«Imputa» dalla scheda della nota apre «Imputa le righe» dal giorno della prima spesa a quello dell'ultima."""
    nota = NotaSpese.objects.create(azienda=scena["azienda"], dipendente=scena["mario"], titolo="Trasferta")
    prima, ultima = OGGI - datetime.timedelta(days=3), OGGI
    RigaSpesa.objects.create(nota=nota, data=ultima, categoria=scena["km"], descrizione="Ritorno", km=Decimal(10))
    RigaSpesa.objects.create(nota=nota, data=prima, categoria=scena["km"], descrizione="Andata", km=Decimal(10))
    NotaSpese.objects.filter(pk=nota.pk).update(stato=NotaSpese.APPROVATA)
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    pagina = client.get(f"/spese/note/{nota.pk}/").content.decode()
    assert f"fonte=spese&amp;dal={prima.isoformat()}&amp;al={ultima.isoformat()}" in pagina
