"""Velocità (revisione del 27/11/2026, pacchetto 6).

- La protezione dei dati personali analizzava in fila ogni testo, anche i risultati che sono solo struttura (elenco
  delle viste, delle app: metà del testo analizzato), circa mezzo secondo ogni 1.000 caratteri prima di ogni passo; e
  dopo un riavvio o su un altro processo rianalizzava tutta la storia (25 s con 50.000 caratteri).
- Un modello zitto si aspettava fino a 10 minuti, con tre tentativi, e Stop non faceva nulla finché non arrivava testo.
- Su Claude la conversazione non entrava nella cache: ogni passo ripagava tutta la storia.
- Ritrovare una vista per nome costava circa 184 query (si personalizzavano e controllavano tutte le viste di tutte le app).
- Il servizio del flusso non chiudeva le connessioni vecchie: dopo una caduta del database restava rotto."""
import threading
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext

from ai import motore, protezione, strumenti
from ai.gateway import esecuzione, finto
from ai.models import AnelloCatena, Conversazione, Evento, MessaggioChat, Modello, Profilo, Provider, Turno
from core.models import Azienda


@pytest.fixture
def servizio(monkeypatch):
    analizzati = []

    def analizza(url, testo, esclusi):
        analizzati.append(testo)
        return []
    monkeypatch.setattr(protezione, "_analizza", analizza)
    protezione._cache.clear()
    return analizzati


def _richiesta(*messaggi):
    return {"sistema": "s", "messaggi": list(messaggi)}


# ---------- protezione dei dati personali ----------

def test_i_risultati_di_sola_struttura_non_vanno_al_servizio(db, servizio):
    p = protezione.Protezione(None, url="http://pii", esclusi=())
    p.richiesta(_richiesta(
        {"ruolo": "utente", "testo": "Quante viste ci sono?"},
        {"ruolo": "assistente", "blocchi": [{"tipo": "strumento", "id": "a", "nome": "elenco_viste", "argomenti": {}},
                                            {"tipo": "strumento", "id": "b", "nome": "cerca_record", "argomenti": {}}]},
        {"ruolo": "strumento", "risultati": [{"id": "a", "contenuto": "VISTE: contatti.contatti, vendite.ordini"},
                                             {"id": "b", "contenuto": "Mario Rossi, via Roma 1"}]}), True)
    assert "VISTE: contatti.contatti, vendite.ordini" not in servizio and "Mario Rossi, via Roma 1" in servizio


def test_i_testi_nuovi_si_analizzano_insieme(db, monkeypatch):
    """Due risultati nuovi dello stesso passo: prima uno dopo l'altro. Con una barriera da due, in fila si bloccherebbe."""
    barriera = threading.Barrier(2, timeout=5)

    def analizza(url, testo, esclusi):
        barriera.wait()
        return []
    monkeypatch.setattr(protezione, "_analizza", analizza)
    protezione._cache.clear()
    p = protezione.Protezione(None, url="http://pii", esclusi=())
    p.richiesta(_richiesta({"ruolo": "utente", "testo": "Primo testo da analizzare"},
                           {"ruolo": "utente", "testo": "Secondo testo da analizzare"}), True)


def test_l_analisi_resta_anche_dopo_un_riavvio(db, servizio):
    lungo = "Il cliente ha chiamato per l'ordine. " * 40                     # oltre i 500 caratteri
    protezione.Protezione(None, url="http://pii", esclusi=()).richiesta(_richiesta({"ruolo": "utente", "testo": lungo}), True)
    assert servizio == [lungo]
    protezione._cache.clear()                                               # un altro processo, o dopo un riavvio
    protezione.Protezione(None, url="http://pii", esclusi=()).richiesta(_richiesta({"ruolo": "utente", "testo": lungo}), True)
    assert servizio == [lungo]                                              # dal database, non di nuovo dal servizio


# ---------- modelli muti e Stop ----------

@pytest.fixture
def scena(db, monkeypatch, settings):
    settings.AI_TURNI_SINCRONI = True
    monkeypatch.setattr(esecuzione, "_dormi", lambda s: None)
    provider = Provider.objects.create(nome="Finto", tipo="finto", locale=True)
    profilo = Profilo.objects.create(nome="chat", compito="chat")
    for ordine, id_api in enumerate(("finto-muto", "finto-riserva"), 1):
        m = Modello.objects.create(provider=provider, id_api=id_api, etichetta=id_api, prezzo_input=Decimal(1), prezzo_output=Decimal(1))
        AnelloCatena.objects.create(profilo=profilo, modello=m, ordine=ordine)
    u = User.objects.create_superuser("anna", "anna@example.com", "x")
    return {"u": u, "az": Azienda.objects.get(pk=1), "c": Conversazione.objects.create(utente=u, titolo="x", titolo_generato=True)}


def test_un_modello_muto_passa_subito_alla_riserva(scena):
    with finto.con_copione([[("errore", "SILENZIO")], ["Eccomi."]]) as chiamate:
        t = motore.avvia(scena["c"], "Ciao", scena["u"], scena["az"])
        modelli = [c["modello"] for c in chiamate]
    t.refresh_from_db()
    assert t.testo == "Eccomi." and modelli == ["finto-muto", "finto-riserva"]          # niente tre tentativi


def test_il_silenzio_del_fornitore_diventa_silenzio(db):
    import httpx2

    from ai.gateway import openai_compat

    def muto(richiesta):
        raise httpx2.ReadTimeout("nessun byte", request=richiesta)
    m = Modello(provider=Provider(tipo="openai_compat", base_url="http://modello.example/v1"), id_api="x")
    with pytest.raises(esecuzione.ErroreModello) as errore:
        list(openai_compat.flusso(m, "k", sistema="s", messaggi=[{"ruolo": "utente", "testo": "ciao"}],
                                  http_client=httpx2.Client(transport=httpx2.MockTransport(muto))))
    assert errore.value.codice == "SILENZIO" and not errore.value.riprovabile


def test_lo_stop_vale_anche_quando_il_modello_tace(scena):
    """Il modello non scrive niente e l'utente preme Stop: prima lo stop si guardava solo all'arrivo del testo. Ora
    il gateway lo guarda prima di provare un altro modello."""
    def muto(messaggi):
        Turno.objects.filter(conversazione=scena["c"], stato=Turno.IN_CORSO).update(richiesta_stop=True)
        return [("errore", "SILENZIO")]
    with finto.con_copione([muto, ["Non dovrebbe arrivare."]]) as chiamate:
        t = motore.avvia(scena["c"], "Domanda", scena["u"], scena["az"])
        modelli = [c["modello"] for c in chiamate]
    t.refresh_from_db()
    assert t.stato == Turno.FERMATO and modelli == ["finto-muto"] and "interrotta" in t.testo


def test_un_modello_locale_ha_tutto_il_tempo_che_gli_serve(db, monkeypatch):
    import httpx2

    from ai.gateway import openai_compat
    usati = []

    class Client(httpx2.Client):
        def __init__(self, *a, timeout=None, **k):
            usati.append(timeout.read)
            super().__init__(*a, timeout=timeout, transport=httpx2.MockTransport(lambda r: httpx2.Response(500)), **k)
    monkeypatch.setattr(openai_compat.httpx2, "Client", Client)
    for locale in (True, False):
        m = Modello(provider=Provider(tipo="openai_compat", base_url="http://modello.example/v1", locale=locale), id_api="x")
        with pytest.raises(esecuzione.ErroreModello):
            list(openai_compat.flusso(m, "k", sistema="s", messaggi=[{"ruolo": "utente", "testo": "ciao"}]))
    assert usati[0] > usati[1] and usati[1] >= 60


def test_gli_id_ripetuti_non_fanno_saltare_la_protezione(db, servizio):
    """Un fornitore senza id manda chiamata_0 a ogni passo: un elenco unico prendeva il risultato di cerca_record per
    quello di elenco_viste e non lo mascherava."""
    p = protezione.Protezione(None, url="http://pii", esclusi=())
    p.richiesta(_richiesta(
        {"ruolo": "utente", "testo": "Chi è?"},
        {"ruolo": "assistente", "blocchi": [{"tipo": "strumento", "id": "chiamata_0", "nome": "cerca_record", "argomenti": {}}]},
        {"ruolo": "strumento", "risultati": [{"id": "chiamata_0", "contenuto": "Mario Rossi, via Roma 1"}]},
        {"ruolo": "assistente", "blocchi": [{"tipo": "strumento", "id": "chiamata_0", "nome": "elenco_viste", "argomenti": {}}]},
        {"ruolo": "strumento", "risultati": [{"id": "chiamata_0", "contenuto": "VISTE: contatti.contatti"}]}), True)
    assert "Mario Rossi, via Roma 1" in servizio and "VISTE: contatti.contatti" not in servizio


# ---------- cache di Claude ----------

def test_su_claude_la_conversazione_entra_nella_cache():
    from ai.gateway import anthropic_api
    messaggi = anthropic_api._messaggi([{"ruolo": "utente", "testo": "Ciao"},
                                        {"ruolo": "assistente", "blocchi": [{"tipo": "testo", "testo": "Ciao!"}]},
                                        {"ruolo": "utente", "testo": "Quanto abbiamo fatturato?"}])
    ultimo = messaggi[-1]["content"]
    assert isinstance(ultimo, list) and ultimo[-1].get("cache_control") == {"type": "ephemeral"}
    assert sum(1 for m in messaggi if isinstance(m["content"], list) for b in m["content"] if "cache_control" in b) == 1


# ---------- viste e flusso ----------

def test_trovare_una_vista_non_scorre_tutte_le_app(db):
    from ai.strumenti import viste
    capo = User.objects.create_superuser("capo", "capo@example.com", "x")
    contesto = strumenti.Contesto(utente=capo, azienda=Azienda.objects.get(pk=1))
    viste.vista_per(contesto, "contatti.contatti")                          # cache e registro caricati
    with CaptureQueriesContext(connection) as query:
        assert viste.id_vista(viste.vista_per(contesto, "contatti.contatti")) == "contatti.contatti"
    assert len(query) <= 25
    with pytest.raises(strumenti.ErroreStrumento):
        viste.vista_per(contesto, "inesistente.vista")


def test_il_flusso_riapre_una_connessione_rotta(db, monkeypatch):
    from django.db import OperationalError

    from ai import flusso
    letture, chiuse = [], []
    vera = flusso.Turno.objects.filter

    def filtro(*a, **k):
        letture.append(1)
        if len(letture) == 1:
            raise OperationalError("server closed the connection unexpectedly")
        return vera(*a, **k)
    monkeypatch.setattr(flusso.Turno.objects, "filter", filtro)
    monkeypatch.setattr(flusso.connection, "close", lambda: chiuse.append(1))
    eventi, finito = flusso._passo(999999, flusso._Stato())
    assert finito and chiuse == [1] and len(letture) == 2
