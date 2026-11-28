"""Le chat lunghe (revisione del 27/11/2026, pacchetto «Ricordare», prima parte).

- Il riassunto non è mai riuscito: con la protezione dei dati personali accesa la trascrizione intera andava al servizio
  in una sola chiamata, che falliva dopo 30 secondi (3 tentativi veri, 3 falliti); e si riprovava a ogni messaggio.
- Si faceva prima di rispondere (chi scriveva aspettava) e riassumeva tutto fino alla domanda, anche lo scambio appena
  concluso; a chi riassume arrivavano 4.000 caratteri per risultato senza segno del taglio; mancavano preferenze,
  decisioni e allegati; al modello nessuna frase diceva che è una sintesi, all'utente niente.
- La soglia era la stessa per ogni modello: un modello locale da 32.000 token perdeva l'inizio della chat prima.
- Le attività pianificate lavoravano sempre nella stessa chat e si portavano dietro tutte le esecuzioni precedenti."""
import datetime
import re
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.utils import timezone

from ai import motore, pianificate, protezione
from ai.gateway import esecuzione, finto
from ai.models import AnelloCatena, Conversazione, Evento, MemoriaUtente, MessaggioChat, Modello, Pianificata, Profilo, Provider, Turno
from ai.motore import compattazione
from core.models import Azienda


@pytest.fixture
def scena(db, monkeypatch, settings):
    settings.AI_TURNI_SINCRONI = True
    monkeypatch.setattr(esecuzione, "_dormi", lambda s: None)
    provider = Provider.objects.create(nome="Finto", tipo="finto", locale=True)
    m = Modello.objects.create(provider=provider, id_api="finto-1", etichetta="Finto", prezzo_input=Decimal(1), prezzo_output=Decimal(1))
    for compito in ("chat", "titoli", "riassunti", "pianificate"):
        AnelloCatena.objects.create(profilo=Profilo.objects.create(nome=compito, compito=compito), modello=m, ordine=1)
    u = User.objects.create_superuser("anna", "anna@example.com", "x", first_name="Anna")
    return {"u": u, "az": Azienda.objects.get(pk=1), "modello": m}


def _chat(scena):
    return Conversazione.objects.create(utente=scena["u"], titolo="x", titolo_generato=True)


def _turno(scena, domanda, copione, conv, **kw):
    with finto.con_copione(copione) as chiamate:
        t = motore.avvia(conv, domanda, scena["u"], scena["az"], **kw)
        fatte = list(chiamate)
    t.refresh_from_db()
    return t, fatte


def _chat_lunga(scena, monkeypatch, n=4):
    """n scambi, poi una soglia bassa: dal prossimo turno la parte vecchia va riassunta."""
    conv = _chat(scena)
    for i in range(n):
        _turno(scena, f"Domanda {i}", [[f"Risposta {i}: " + "dati " * 200]], conv)
    monkeypatch.setattr(compattazione, "SOGLIA", 3000)
    return conv


RIASSUNTO = "## Intento\nCapire i dati.\n## Dati\nRisposte 0-3."


# ---------- la protezione analizza i testi lunghi a pezzi ----------

@pytest.fixture
def servizio_finto(monkeypatch):
    """Un servizio dei dati personali che trova «Mario Rossi» e annota la lunghezza di ogni testo ricevuto."""
    ricevuti = []

    def analizza(url, testo, esclusi):
        ricevuti.append(len(testo))
        return [(m.start(), m.end(), "FULLNAME") for m in re.finditer(r"Mario Rossi", testo)]
    monkeypatch.setattr(protezione, "_analizza", analizza)
    protezione._cache.clear()
    return ricevuti


def test_un_testo_lungo_va_al_servizio_a_pezzi(servizio_finto):
    testo = "Il cliente Mario Rossi ha pagato la fattura.\n" * 1000                  # 45.000 caratteri
    trovati = protezione.spans("http://pii", testo, ())
    assert len(servizio_finto) > 1 and max(servizio_finto) <= protezione.PEZZO + 2 * protezione.SOVRAPPOSIZIONE
    assert [testo[a:b] for a, b, _ in trovati] == ["Mario Rossi"] * 1000             # tutti, una volta, al posto giusto


def test_un_nome_a_cavallo_di_due_pezzi_si_trova_intero(servizio_finto):
    inizio = protezione.PEZZO - 8                         # lo spazio dentro «Mario Rossi» è l'ultimo prima del taglio
    testo = "x" * (inizio - 1) + " Mario Rossi " + "parola " * 2000
    trovati = protezione.spans("http://pii", testo, ())
    assert len(servizio_finto) > 1 and [testo[a:b] for a, b, _ in trovati] == ["Mario Rossi"]


def test_un_testo_corto_resta_una_chiamata(servizio_finto):
    protezione.spans("http://pii", "Mario Rossi ha chiamato.", ())
    assert servizio_finto == [len("Mario Rossi ha chiamato.")]


# ---------- il riassunto si fa dopo la risposta ----------

def test_il_riassunto_si_fa_dopo_la_risposta_e_lascia_interi_gli_ultimi_scambi(scena, monkeypatch):
    conv = _chat_lunga(scena, monkeypatch)
    t, chiamate = _turno(scena, "Domanda nuova", [["Risposta nuova."], [RIASSUNTO]], conv)
    assert t.testo == "Risposta nuova."
    risposta, riassunto = chiamate
    assert "Domanda 0" in risposta["messaggi"][0]["testo"]                       # la risposta con la storia intera
    assert "Domanda 2" in riassunto["messaggi"][0]["testo"] and "Domanda nuova" not in riassunto["messaggi"][0]["testo"]
    evento = Evento.objects.get(conversazione=conv, tipo=Evento.RIASSUNTO)
    storia = compattazione.messaggi(conv)
    testi = " ".join(m.get("testo", "") for m in storia if m["ruolo"] == "utente")
    assert storia[0]["testo"].startswith("<riassunto della conversazione precedente>") and "Risposte 0-3." in storia[0]["testo"]
    assert "Domanda 3" in testi and "Domanda nuova" in testi and "Domanda 1" not in testi     # gli ultimi due interi
    assert evento.dati["fino_a"] < Evento.objects.get(turno__conversazione=conv, tipo="utente", dati__testo__endswith="Domanda 3").pk


def test_la_prefazione_dice_che_e_una_sintesi_da_rileggere(scena, monkeypatch):
    conv = _chat_lunga(scena, monkeypatch)
    _turno(scena, "Domanda nuova", [["Ok."], [RIASSUNTO]], conv)
    assert "rileggi" in compattazione.messaggi(conv)[0]["testo"].split("</riassunto>", 1)[1].lower()


def test_il_riassunto_in_corso_non_blocca_la_chat(scena):
    conv = _chat(scena)
    Turno.objects.create(conversazione=conv, utente=scena["u"], azienda=scena["az"], compito="riassunti")
    assert motore.in_corso_di(conv) is None
    t, _ = _turno(scena, "Ci sei?", [["Sì."]], conv)
    assert t.testo == "Sì."


def test_dopo_un_riassunto_fallito_non_si_riprova_a_ogni_messaggio(scena, monkeypatch):
    conv = _chat_lunga(scena, monkeypatch)
    _turno(scena, "Domanda nuova", [["Ok."], [("errore", "AUTENTICAZIONE")]], conv)
    assert Turno.objects.filter(conversazione=conv, compito="riassunti", stato=Turno.ERRORE).count() == 1
    _, chiamate = _turno(scena, "E poi?", [["Ok."], [RIASSUNTO]], conv)
    assert len(chiamate) == 1 and Turno.objects.filter(conversazione=conv, compito="riassunti").count() == 1
    monkeypatch.setattr(compattazione, "ATTESA_DOPO_ERRORE", datetime.timedelta(0))
    _turno(scena, "E adesso?", [["Ok."], [RIASSUNTO]], conv)
    assert Evento.objects.filter(conversazione=conv, tipo=Evento.RIASSUNTO).exists()


def test_la_soglia_tiene_conto_della_finestra_del_modello(scena):
    t = Turno(modello=scena["modello"])
    assert compattazione.soglia(t) == compattazione.SOGLIA                       # 200.000 token: la soglia fissa
    scena["modello"].contesto = 32_768                                           # un modello locale piccolo
    assert compattazione.soglia(t) < 60_000
    assert compattazione.soglia(Turno()) == compattazione.SOGLIA


def test_chi_riassume_sa_dove_un_risultato_e_tagliato_e_che_cosa_conservare(scena):
    conv = _chat(scena)
    t = Turno.objects.create(conversazione=conv, utente=scena["u"], azienda=scena["az"])
    Evento.objects.create(conversazione=conv, turno=t, tipo=Evento.UTENTE, dati={"ruolo": "utente", "testo": "Leggi"})
    Evento.objects.create(conversazione=conv, turno=t, tipo=Evento.ASSISTENTE, dati={"ruolo": "assistente", "blocchi": [
        {"tipo": "strumento", "id": "a", "nome": "leggi_allegato", "argomenti": {"id": 7}}]})
    ultimo = Evento.objects.create(conversazione=conv, turno=t, tipo=Evento.STRUMENTO, dati={"ruolo": "strumento", "risultati": [
        {"id": "a", "contenuto": "clausola " * 2000 + "PENALE FINALE", "errore": False}]})
    trascrizione = compattazione._trascrizione(conv, ultimo.pk, None)
    assert "PENALE FINALE" not in trascrizione and "tagliato" in trascrizione and "18013" in trascrizione
    for sezione in ("preferenze", "Decisioni", "Allegati"):
        assert sezione in compattazione.SISTEMA


def test_una_trascrizione_troppo_lunga_perde_i_messaggi_vecchi_non_il_riassunto_precedente(scena, monkeypatch):
    conv = _chat(scena)
    t = Turno.objects.create(conversazione=conv, utente=scena["u"], azienda=scena["az"])
    primo = Evento.objects.create(conversazione=conv, turno=t, tipo=Evento.UTENTE, dati={"ruolo": "utente", "testo": "vecchio " * 50})
    prima = Evento.objects.create(conversazione=conv, tipo=Evento.RIASSUNTO, dati={"ruolo": "riassunto", "testo": "RIASSUNTO DI PRIMA", "fino_a": primo.pk})
    for i in range(20):
        ultimo = Evento.objects.create(conversazione=conv, turno=t, tipo=Evento.UTENTE, dati={"ruolo": "utente", "testo": f"Messaggio {i} " + "x" * 300})
    monkeypatch.setattr(compattazione, "MAX_TRASCRIZIONE", 2000)
    trascrizione = compattazione._trascrizione(conv, ultimo.pk, prima)
    assert trascrizione.startswith("Riassunto precedente:\nRIASSUNTO DI PRIMA") and "Messaggio 19" in trascrizione
    assert "Messaggio 0 " not in trascrizione and len(trascrizione) <= 2000 + 400


def test_dopo_il_riassunto_i_ricordi_tornano_al_modello(scena, monkeypatch):
    MemoriaUtente.objects.create(utente=scena["u"], azienda=scena["az"], testo="Dammi sempre del lei")
    conv = _chat_lunga(scena, monkeypatch)
    assert "del lei" in Evento.objects.filter(conversazione=conv, tipo="utente").order_by("pk").first().dati["testo"]
    _turno(scena, "Domanda nuova", [["Ok."], [RIASSUNTO]], conv)
    _, chiamate = _turno(scena, "E poi?", [["Ok."]], conv)
    assert "del lei" in chiamate[0]["messaggi"][-1]["testo"]


def test_la_risposta_dopo_il_riassunto_lo_dice(scena, monkeypatch):
    conv = _chat_lunga(scena, monkeypatch)
    prima, _ = _turno(scena, "Domanda nuova", [["Ok."], [RIASSUNTO]], conv)
    dopo, _ = _turno(scena, "E poi?", [["Ok."]], conv)
    assert not prima.provenienza.get("dal_riassunto") and dopo.provenienza["dal_riassunto"] is True
    assert "Dalla sintesi della chat" in render_to_string("ai/_provenienza.html", {"pv": dopo.provenienza})


# ---------- attività pianificate: ogni esecuzione da capo ----------

def test_ogni_esecuzione_di_una_pianificata_riparte_da_capo(scena):
    p = Pianificata.objects.create(utente=scena["u"], azienda=scena["az"], nome="Ordini", istruzioni="Elenca gli ordini aperti",
                                   ricorrenza="giorni", alle=datetime.time(8, 0), giorni="0,1,2,3,4,5,6", in_discuss=False,
                                   prossima=timezone.now())
    with finto.con_copione([["RISPOSTA DI IERI: nessun ordine."]]):
        pianificate.esegui(p)
    with finto.con_copione([["Oggi nessun ordine."]]) as chiamate:
        t = pianificate.esegui(p)
        messaggi = chiamate[0]["messaggi"]
    assert len(messaggi) == 1 and "RISPOSTA DI IERI" not in str(messaggi) and "Elenca gli ordini aperti" in messaggi[0]["testo"]
    t.refresh_from_db()
    assert not t.provenienza.get("dal_riassunto")
    assert MessaggioChat.objects.filter(conversazione=p.conversazione).count() == 4          # nella chat si vedono tutte


# ---------- il riassunto gira accanto ai messaggi successivi (revisione del diff) ----------

def test_il_riassunto_non_salva_segnaposto_suoi(scena, monkeypatch):
    """Il riassunto gira accanto al messaggio successivo: se salvasse la sua mappa dei segnaposto potrebbe cancellare
    quella del turno che intanto è partito (lo stesso [FULLNAME_2] a due persone). Usa la mappa della chat senza
    salvarla e restituisce il riassunto in chiaro. Caso vero: la chat risponde con un modello locale (niente
    mascheratura), il riassunto lo fa un modello cloud."""
    from core import parametri
    parametri.scrivi("ai.url_pii", "http://pii-finto:5005")
    monkeypatch.setattr(protezione, "_analizza", lambda url, testo, esclusi: [
        (m.start(), m.end(), "FULLNAME") for m in re.finditer(r"Bianchi", testo)])
    protezione._cache.clear()
    cloud = Modello.objects.create(provider=Provider.objects.create(nome="Cloud", tipo="finto", locale=False),
                                   id_api="cloud-1", etichetta="Cloud")
    AnelloCatena.objects.filter(profilo__compito="riassunti").update(modello=cloud)
    conv = _chat_lunga(scena, monkeypatch)
    primo = Evento.objects.filter(conversazione=conv, tipo=Evento.UTENTE).order_by("pk").first()
    primo.dati = {**primo.dati, "testo": primo.dati["testo"] + " Ha chiamato Bianchi."}     # nella parte da riassumere
    primo.save()
    Conversazione.objects.filter(pk=conv.pk).update(segnaposto={"[FULLNAME_1]": "Rossi"})
    conv.refresh_from_db()
    _, chiamate = _turno(scena, "Novità?", [["Ok."], ["## Dati\nIl cliente [FULLNAME_2] ha chiamato."]], conv)
    assert "Bianchi" not in chiamate[1]["messaggi"][0]["testo"]                       # al cloud mascherato
    conv.refresh_from_db()
    assert conv.segnaposto == {"[FULLNAME_1]": "Rossi"}
    assert "Bianchi" in Evento.objects.get(conversazione=conv, tipo=Evento.RIASSUNTO).dati["testo"]   # in chiaro


def test_un_riassunto_di_messaggi_tolti_con_rigenera_non_si_salva(scena, monkeypatch):
    conv = _chat_lunga(scena, monkeypatch)

    def intanto_rigenera(messaggi):                           # l'utente riparte da un messaggio vecchio
        Evento.objects.filter(conversazione=conv, pk__gt=Evento.objects.filter(conversazione=conv).order_by("pk").first().pk).delete()
        return [RIASSUNTO]
    _turno(scena, "Domanda nuova", [["Ok."], intanto_rigenera], conv)
    assert not Evento.objects.filter(conversazione=conv, tipo=Evento.RIASSUNTO).exists()


def test_un_riassunto_arrivato_a_turno_in_corso_vale_dal_turno_dopo(scena, monkeypatch):
    conv = _chat_lunga(scena, monkeypatch)
    t = Turno.objects.create(conversazione=conv, utente=scena["u"], azienda=scena["az"])
    domanda = Evento.objects.create(conversazione=conv, turno=t, tipo=Evento.UTENTE, dati={"ruolo": "utente", "testo": "In corso"})
    Evento.objects.create(conversazione=conv, tipo=Evento.RIASSUNTO, dati={"ruolo": "riassunto", "testo": RIASSUNTO, "fino_a": domanda.pk - 1})
    assert "Domanda 0" in compattazione.messaggi(conv, turno=t)[0]["testo"]               # la storia del turno non cambia
    assert compattazione.messaggi(conv)[0]["testo"].startswith("<riassunto")              # dal prossimo sì


def test_la_soglia_di_una_chat_riservata_guarda_i_modelli_locali(scena):
    piccolo = Modello.objects.create(provider=Provider.objects.create(nome="Ollama", tipo="finto", locale=True),
                                     id_api="locale-piccolo", etichetta="Piccolo", contesto=32_768)
    conv = Conversazione.objects.create(utente=scena["u"], titolo="x", titolo_generato=True, riservata=True)
    Provider.objects.filter(pk=scena["modello"].provider_id).update(locale=False)
    t = Turno(conversazione=conv, modello=scena["modello"])
    assert compattazione.soglia(t) == int(piccolo.contesto * compattazione.CARATTERI_PER_TOKEN_DI_FINESTRA)


def test_una_parte_vecchia_troppo_lunga_si_riassume_a_rate_senza_perdere_niente(scena, monkeypatch):
    conv = _chat_lunga(scena, monkeypatch, n=6)
    monkeypatch.setattr(compattazione, "MAX_TRASCRIZIONE", 2500)
    _, chiamate = _turno(scena, "Domanda nuova", [["Ok."], [RIASSUNTO]], conv)
    trascrizione = chiamate[1]["messaggi"][0]["testo"]
    assert "Domanda 0" in trascrizione and "non inclusi" not in trascrizione                 # dall'inizio, intera
    evento = Evento.objects.get(conversazione=conv, tipo=Evento.RIASSUNTO)
    storia = " ".join(m.get("testo", "") for m in compattazione.messaggi(conv) if m["ruolo"] == "utente")
    assert "Domanda 4" in storia                                    # il resto arriva al modello finché non tocca a lui
    assert evento.dati["fino_a"] < Evento.objects.get(tipo="utente", turno__conversazione=conv, dati__testo__endswith="Domanda 4").pk


def test_un_errore_imprevisto_chiude_il_turno_del_riassunto(scena, monkeypatch):
    conv = _chat_lunga(scena, monkeypatch)
    monkeypatch.setattr(compattazione, "_trascrizione", lambda *a: 1 / 0)
    _turno(scena, "Domanda nuova", [["Ok."]], conv)
    assert Turno.objects.get(conversazione=conv, compito="riassunti").stato == Turno.ERRORE


def test_un_dato_a_cavallo_del_taglio_si_maschera_tutto(monkeypatch):
    """Senza spazi vicino al taglio (un CSV, un JSON, una chiave) si taglia a metà: i due pezzi trovavano due tratti
    accavallati dello stesso dato e la mascheratura teneva il primo, lasciando in chiaro la coda."""
    monkeypatch.setattr(protezione, "_analizza", lambda url, testo, esclusi: [
        (m.start(), m.end(), "SECRET") for m in re.finditer(r"\d{15,}", testo)])
    protezione._cache.clear()
    segreto = "7" * (protezione.SOVRAPPOSIZIONE + 300)             # più lungo della sovrapposizione
    testo = "x" * (protezione.PEZZO - 10) + segreto + "y" * 8000
    mascherato, _ = protezione.maschera_testo(testo, protezione.Vault(), "http://pii", ())
    assert "7" not in mascherato and mascherato.count("[SECRET_1]") == 1
