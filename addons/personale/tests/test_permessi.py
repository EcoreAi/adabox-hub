"""Chi registra le assenze e chi le decide: solo per sé senza «Vede e approva le assenze di tutti», le proprie no
(tranne quando nessun altro può), con «Sola lettura» niente decisioni."""
import datetime
from pathlib import Path

import pytest
from django.apps import apps
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied

import personale
from core import ruoli
from core.models import Messaggio
from core.registry import manifest
from core.registry.groups import crea_gruppi
from personale import dashboard, flusso, riepilogo
from personale.models import Assenza, Dipendente
from personale.tests.test_personale import _utente, scena  # noqa: F401  (fixture)

GIORNO = datetime.date(2099, 3, 2)


def _assenza(s, dipendente, giorno=GIORNO):
    return Assenza.objects.create(azienda=s["azienda"], dipendente=dipendente, tipo=s["ferie"], dal=giorno, al=giorno)


def _richiesta(rf, utente, azienda):
    r = rf.get("/")
    r.user, r.azienda = User.objects.get(pk=utente.pk), azienda
    return r


def _da_approvare(rf, utente, azienda):
    r = _richiesta(rf, utente, azienda)
    kpi = {k["etichetta"]: k["valore"] for k in dashboard.kpi(r)["kpi"]}["richieste da approvare"]
    oggi = datetime.date.today()
    voce = riepilogo.voci(r, datetime.datetime.now(datetime.timezone.utc), oggi)[0]
    return kpi, voce["numero"]


def test_senza_vedere_tutte_le_assenze_si_registrano_solo_le_proprie(client, scena):
    altro = Dipendente.objects.get(utente=scena["altro_u"])
    dati = {"tipo": scena["ferie"].pk, "dal": "2099-03-02", "al": "2099-03-03"}
    client.force_login(scena["mario_u"])
    campo = client.get("/personale/assenze/nuovo/").context["form"].fields["dipendente"]
    assert list(campo.queryset) == [scena["mario"]] and campo.empty_label is None
    r = client.post("/personale/assenze/nuovo/", {**dati, "dipendente": altro.pk})       # a nome di un collega: no
    assert r.status_code == 200 and not Assenza.objects.exists()
    r = client.post("/personale/assenze/nuovo/", {**dati, "dipendente": scena["mario"].pk})
    assert r.status_code == 302 and Assenza.objects.get().dipendente == scena["mario"]
    assert client.get("/personale/assenze/calendario/").context["puo_aggiungere"]
    senza_scheda = _utente("senza")
    client.force_login(senza_scheda)
    assert client.get("/personale/assenze/nuovo/").status_code == 403
    assert not client.get("/personale/assenze/calendario/").context["puo_aggiungere"]
    hr = _utente("hr", "vedi_tutte_assenze")                         # chi gestisce il personale sceglie chiunque
    client.force_login(hr)
    campo = client.get("/personale/assenze/nuovo/").context["form"].fields["dipendente"]
    assert altro in campo.queryset and scena["mario"] in campo.queryset
    r = client.post("/personale/assenze/nuovo/", {**dati, "dal": "2099-04-06", "al": "2099-04-06", "dipendente": altro.pk})
    assert r.status_code == 302 and Assenza.objects.filter(dipendente=altro).exists()


def test_anche_la_api_registra_solo_le_proprie(client, scena):
    from core.models import TokenApi
    altro = Dipendente.objects.get(utente=scena["altro_u"])
    _, chiaro = TokenApi.genera(scena["mario_u"], "t")
    dati = {"tipo": scena["ferie"].pk, "dal": "2099-03-02", "al": "2099-03-03"}
    r = client.post("/api/v1/personale/assenze/", {**dati, "dipendente": altro.pk}, content_type="application/json",
                    HTTP_AUTHORIZATION=f"Bearer {chiaro}")
    assert r.status_code == 422 and not Assenza.objects.exists()
    r = client.post("/api/v1/personale/assenze/", {**dati, "dipendente": scena["mario"].pk},
                    content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {chiaro}")
    assert r.status_code == 201 and Assenza.objects.get().dipendente == scena["mario"]


def test_save_model_rifiuta_un_altro_dipendente(rf, scena):
    from core.viste import registry
    altro = Dipendente.objects.get(utente=scena["altro_u"])
    vista = registry.per_modello(Assenza)
    a = Assenza(dipendente=altro, tipo=scena["ferie"], dal=GIORNO, al=GIORNO)
    with pytest.raises(PermissionDenied):                     # un form diverso che lascia passare il collega
        vista.save_model(_richiesta(rf, scena["mario_u"], scena["azienda"]), a, None, change=False)
    assert not Assenza.objects.exists()


@pytest.mark.skipif(not apps.is_installed("ai"), reason="serve l'Assistente AI")
def test_ada_registra_solo_le_proprie(scena):
    from ai import strumenti
    from ai.strumenti import scritture
    altro = Dipendente.objects.get(utente=scena["altro_u"])
    contesto = strumenti.Contesto(utente=scena["mario_u"], azienda=scena["azienda"])
    campi = {"tipo": scena["ferie"].pk, "dal": "2099-03-02", "al": "2099-03-03"}
    with pytest.raises(strumenti.ErroreStrumento, match="Dati non validi"):
        scritture.crea_record(contesto, "personale.assenze", {**campi, "dipendente": altro.pk})
    scritture.crea_record(contesto, "personale.assenze", campi)          # senza dipendente: il proprio
    assert Assenza.objects.get().dipendente == scena["mario"]


def test_chi_vede_tutte_le_assenze_non_decide_le_proprie_se_altri_possono(client, rf, scena):
    hr = _utente("hr", "vedi_tutte_assenze", "change_assenza")
    mia = Dipendente.objects.create(azienda=scena["azienda"], nome="Giulia", cognome="Bianchi", utente=hr)
    hr2 = _utente("hr2", "vedi_tutte_assenze")
    a = _assenza(scena, mia)
    assert not flusso.puo_decidere(hr, a) and flusso.puo_decidere(hr2, a)
    with pytest.raises(PermissionDenied):
        flusso.decidi(a, hr, True)
    client.force_login(hr)
    assert "bottone/approva/" not in client.get(f"/personale/assenze/{a.pk}/").content.decode()
    assert client.post(f"/personale/assenze/{a.pk}/bottone/approva/").status_code == 403
    assert client.post(f"/personale/assenze/{a.pk}/bottone/rifiuta/").status_code == 403
    di_mario = _assenza(scena, scena["mario"])
    client.post("/personale/assenze/azione/approva_selezionate/", {"pk": [a.pk, di_mario.pk]})
    a.refresh_from_db()
    di_mario.refresh_from_db()
    assert a.stato == Assenza.RICHIESTA and di_mario.stato == Assenza.APPROVATA      # le altre sì
    assert _da_approvare(rf, hr, scena["azienda"]) == (0, 0) and _da_approvare(rf, hr2, scena["azienda"]) == (1, 1)
    root = User.objects.create_superuser("root", "root@example.com", "x")             # il superutente come lui
    di_root = _assenza(scena, Dipendente.objects.create(azienda=scena["azienda"], nome="R", cognome="Oot", utente=root))
    assert not flusso.puo_decidere(root, di_root) and flusso.puo_decidere(hr, di_root)


def test_le_proprie_le_decide_solo_se_nessun_altro_puo(rf, scena):
    hr = _utente("hr", "vedi_tutte_assenze")
    mia = Dipendente.objects.create(azienda=scena["azienda"], nome="Giulia", cognome="Bianchi", utente=hr)
    a = _assenza(scena, mia)
    assert not User.objects.filter(is_superuser=True).exists()
    assert flusso.puo_decidere(hr, a)                          # nessun responsabile, nessun altro che gestisce
    assert _da_approvare(rf, hr, scena["azienda"]) == (1, 1)
    hr2 = _utente("hr2", "vedi_tutte_assenze")
    assert not flusso.puo_decidere(hr, a)
    hr2.is_active = False                                       # disattivato: non conta
    hr2.save()
    assert flusso.puo_decidere(hr, a)
    hr2.is_active = True
    hr2.save()
    hr2.profilo.aziende.clear()                                 # senza accesso all'azienda: non conta
    assert flusso.puo_decidere(hr, a)
    hr2.profilo.aziende.add(scena["azienda"])
    hr2.profilo.esterno = True                                  # un cliente del portale: non conta
    hr2.profilo.save()
    assert flusso.puo_decidere(hr, a)
    hr2.delete()
    mia.responsabile = scena["capo"]                            # un responsabile nella scheda decide lui
    mia.save()
    assert not flusso.puo_decidere(hr, a) and flusso.puo_decidere(scena["capo_u"], a)
    flusso.decidi(a, scena["capo_u"], True)
    assert a.stato == Assenza.APPROVATA and a.decisa_da == scena["capo_u"]
    mia.responsabile = None
    mia.save()
    b = _assenza(scena, mia, GIORNO + datetime.timedelta(days=7))
    flusso.decidi(b, hr, True)                                  # nessun altro: decide lui, e resta scritto
    assert b.stato == Assenza.APPROVATA and b.decisa_da == hr
    assert Messaggio.objects.filter(object_id=b.pk, corpo__contains="nessun altro poteva farlo").exists()
    assert not Messaggio.objects.filter(object_id=a.pk, corpo__contains="nessun altro poteva farlo").exists()


def _gruppi_personale():
    m = manifest.leggi(Path(personale.__file__).parent)
    crea_gruppi(m)
    ruoli.gruppi_del_kernel(m)
    return {"lettura": Group.objects.get(name=ruoli.nome_lettura(m)),
            "lavoro": Group.objects.get(name="Personale / Dipendente")}


def test_con_sola_lettura_il_responsabile_non_decide(client, rf, scena):
    gruppi = _gruppi_personale()
    capo = scena["capo_u"]
    capo.user_permissions.clear()
    capo.groups.set([gruppi["lettura"]])
    capo = User.objects.get(pk=capo.pk)
    a = _assenza(scena, scena["mario"])
    assert not flusso.puo_decidere(capo, a)
    with pytest.raises(PermissionDenied):
        flusso.decidi(a, capo, True)
    client.force_login(capo)
    assert "bottone/approva/" not in client.get(f"/personale/assenze/{a.pk}/").content.decode()
    assert client.post(f"/personale/assenze/{a.pk}/bottone/approva/").status_code == 403
    assert client.post(f"/personale/assenze/{a.pk}/bottone/rifiuta/").status_code == 403
    assert "approva_selezionate" not in client.get("/personale/assenze/").content.decode()
    client.post("/personale/assenze/azione/approva_selezionate/", {"pk": [a.pk]})
    a.refresh_from_db()
    assert a.stato == Assenza.RICHIESTA
    assert _da_approvare(rf, capo, scena["azienda"]) == (0, 0)          # nessun invito a decidere
    capo.groups.set([gruppi["lavoro"]])                                   # con «Lavoro» decide
    capo = User.objects.get(pk=capo.pk)
    assert _da_approvare(rf, capo, scena["azienda"]) == (1, 1)
    assert "bottone/approva/" in client.get(f"/personale/assenze/{a.pk}/").content.decode()
    client.post(f"/personale/assenze/{a.pk}/bottone/approva/")
    a.refresh_from_db()
    assert a.stato == Assenza.APPROVATA and a.decisa_da == capo
