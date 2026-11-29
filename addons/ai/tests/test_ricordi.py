"""I ricordi di Ada (revisione del 27/11/2026, pacchetto «Ricordare», seconda parte).

- A voce nessuna proposta si poteva confermare: la pagina vocale non ha il bottone. «Ricordati che…» preparava una
  proposta che restava lì; lo strumento diceva al modello «l'utente la vede sotto la tua risposta».
- Ada sapeva solo aggiungere: non poteva correggere né togliere un ricordo, e lo stesso ricordo si salvava due volte.
- Nel contesto i ricordi non avevano numero né data, e un elenco cambiato non diceva che sostituisce il precedente.
- Un ricordo salvato in una chat riservata finiva ai modelli cloud in tutte le chat dopo.
- Il modello poteva dire «me lo ricorderò» senza chiamare `ricorda` (Mistral nelle sonde del 27/11)."""
import datetime
import re
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from ai import contesto_utente, motore, parla, proposte, riservatezza, strumenti
from ai.gateway import esecuzione, finto
from ai.models import AnelloCatena, Conversazione, Evento, MemoriaUtente, Modello, Profilo, Proposta, Provider
from core.models import Azienda


@pytest.fixture
def scena(db, monkeypatch, settings):
    settings.AI_TURNI_SINCRONI = True
    monkeypatch.setattr(esecuzione, "_dormi", lambda s: None)
    provider = Provider.objects.create(nome="Finto", tipo="finto", locale=True)
    m = Modello.objects.create(provider=provider, id_api="finto-1", etichetta="Finto", prezzo_input=Decimal(1), prezzo_output=Decimal(1))
    for compito in ("chat", "titoli", "voce"):
        AnelloCatena.objects.create(profilo=Profilo.objects.create(nome=compito, compito=compito), modello=m, ordine=1)
    u = User.objects.create_superuser("anna", "anna@example.com", "x", first_name="Anna")
    return {"u": u, "az": Azienda.objects.get(pk=1)}


def _chat(scena, **campi):
    return Conversazione.objects.create(utente=scena["u"], titolo="x", titolo_generato=True, **campi)


def _turno(scena, domanda, copione, conv, **kw):
    with finto.con_copione(copione) as chiamate:
        t = motore.avvia(conv, domanda, scena["u"], scena["az"], **kw)
        fatte = list(chiamate)
    t.refresh_from_db()
    return t, fatte


def _risultati(turno):
    return [r["contenuto"] for ev in Evento.objects.filter(turno=turno, tipo=Evento.STRUMENTO) for r in ev.dati["risultati"]]


def _ctx(scena, conv=None):
    return strumenti.Contesto(utente=scena["u"], azienda=scena["az"], conversazione=conv)


# ---------- a voce: i ricordi si confermano con un «sì» ----------

def test_a_voce_un_ricordo_si_conferma_dicendo_si(scena):
    conv = _chat(scena)
    t, _ = _turno(scena, "Ricordati che Rossi vuole la fattura di carta", [
        [("strumento", "ricorda", {"testo": "Rossi vuole la fattura di carta"})],
        ["Ricorderò che Rossi vuole la fattura di carta: confermi?"]], conv, voce=True)
    risultato, = _risultati(t)
    assert "a voce" in risultato.lower() and "sotto la tua risposta" not in risultato
    assert not MemoriaUtente.objects.exists()
    decise = parla.decidi_a_voce(conv, "Sì, confermo", scena["u"], scena["az"])
    assert [p.stato for p in decise] == [Proposta.ESEGUITA]
    assert list(MemoriaUtente.objects.values_list("testo", flat=True)) == ["Rossi vuole la fattura di carta"]
    t2, chiamate = _turno(scena, "Sì, confermo", [["Fatto."]], conv, voce=True)
    assert "eseguita" in chiamate[0]["messaggi"][-1]["testo"]                # l'esito arriva al modello


def test_a_voce_un_no_annulla_e_un_si_non_vale_per_le_proposte_vecchie(scena):
    conv = _chat(scena)
    _turno(scena, "Ricordati che pago a 60 giorni", [[("strumento", "ricorda", {"testo": "Pago a 60 giorni"})], ["Confermi?"]],
           conv, voce=True)
    assert [p.stato for p in parla.decidi_a_voce(conv, "No, lascia stare", scena["u"], scena["az"])] == [Proposta.ANNULLATA]
    _turno(scena, "Ricordati che firmo io", [[("strumento", "ricorda", {"testo": "Firmo io"})], ["Confermi?"]], conv, voce=True)
    _turno(scena, "Che ore sono?", [["Le 10."]], conv, voce=True)
    assert parla.decidi_a_voce(conv, "Sì", scena["u"], scena["az"]) == []               # era di due turni fa
    assert not MemoriaUtente.objects.exists()


def test_a_voce_le_altre_modifiche_si_confermano_nella_chat(scena):
    conv = _chat(scena)
    t, _ = _turno(scena, "Crea l'azienda Prova", [
        [("strumento", "crea_record", {"vista": "core.aziende", "campi": {"nome": "Prova"}})], ["La trovi nella chat."]],
        conv, voce=True)
    risultato, = _risultati(t)
    assert "nella chat" in risultato and "sotto la tua risposta" not in risultato
    assert parla.decidi_a_voce(conv, "Sì", scena["u"], scena["az"]) == []               # una scrittura vera: non a voce
    assert Proposta.objects.get().stato == Proposta.IN_ATTESA


def test_la_pagina_vocale_conferma_prima_di_rispondere(client, scena, monkeypatch):
    from django.urls import reverse
    conv = _chat(scena)
    _turno(scena, "Ricordati che firmo io", [[("strumento", "ricorda", {"testo": "Firmo io"})], ["Confermi?"]], conv, voce=True)
    monkeypatch.setattr(parla, "disponibile", lambda azienda: True)
    client.force_login(scena["u"])
    with finto.con_copione([["Fatto."]]):
        r = client.post(reverse("ai:parla_chiedi"), {"testo": "Sì", "conversazione": conv.pk})
    assert r.status_code == 200 and MemoriaUtente.objects.filter(testo="Firmo io").exists()


# ---------- correggere, togliere, niente doppioni ----------

def test_un_ricordo_si_corregge_e_si_toglie_con_conferma(scena):
    voce = MemoriaUtente.objects.create(utente=scena["u"], azienda=scena["az"], testo="Firma Giulia")
    conv = _chat(scena)
    t, _ = _turno(scena, "Ora firma Marco", [[("strumento", "correggi_ricordo", {"id": voce.pk, "testo": "Firma Marco"})], ["Ok."]], conv)
    p = Proposta.objects.get(strumento="correggi_ricordo")
    assert {"campo": "Da ricordare", "prima": "Firma Giulia", "dopo": "Firma Marco"} in p.dettagli
    proposte.conferma(p, scena["u"], scena["az"])
    voce.refresh_from_db()
    assert voce.testo == "Firma Marco"
    _turno(scena, "Dimenticalo", [[("strumento", "dimentica_ricordo", {"id": voce.pk})], ["Ok."]], conv)
    proposte.conferma(Proposta.objects.get(strumento="dimentica_ricordo"), scena["u"], scena["az"])
    assert not MemoriaUtente.objects.exists()


def test_i_ricordi_degli_altri_non_si_toccano(scena):
    altro = User.objects.create_user("bruno")
    suo = MemoriaUtente.objects.create(utente=altro, azienda=scena["az"], testo="Il mio segreto")
    from ai.strumenti import memoria
    for strumento, argomenti in ((memoria.anteprima_correggi, {"testo": "x"}), (memoria.anteprima_dimentica, {})):
        with pytest.raises(strumenti.ErroreStrumento, match="Nessun ricordo"):
            strumento(_ctx(scena), id=suo.pk, **argomenti)


def test_lo_stesso_ricordo_non_si_salva_due_volte(scena):
    from ai.strumenti import memoria
    gia = MemoriaUtente.objects.create(utente=scena["u"], azienda=scena["az"], testo="Dammi del lei")
    with pytest.raises(strumenti.ErroreStrumento, match=f"già.*n. {gia.pk}"):
        memoria.anteprima_ricorda(_ctx(scena), testo="  dammi DEL lei ")


# ---------- che cosa vede il modello ----------

def test_nel_contesto_i_ricordi_hanno_numero_e_data_e_un_elenco_cambiato_lo_dice(scena):
    voce = MemoriaUtente.objects.create(utente=scena["u"], azienda=scena["az"], testo="Dammi del lei")
    conv = _chat(scena)
    _, chiamate = _turno(scena, "Ciao", [["Ciao."]], conv)
    contesto = chiamate[0]["messaggi"][-1]["testo"]
    assert f"n. {voce.pk}" in contesto and timezone.localdate().strftime("%d/%m/%Y") in contesto
    assert "sostituisce" not in contesto
    voce.testo = "Dammi del tu"
    voce.save()
    _, chiamate = _turno(scena, "E adesso?", [["Ok."]], conv)
    assert "sostituisce" in chiamate[0]["messaggi"][-1]["testo"] and "Dammi del tu" in chiamate[0]["messaggi"][-1]["testo"]
    _, chiamate = _turno(scena, "Ancora?", [["Ok."]], conv)
    assert "Dammi del tu" not in chiamate[0]["messaggi"][-1]["testo"]                  # uguale: non si ripete


def test_in_una_chat_riservata_non_si_scrivono_ricordi(scena):
    conv = _chat(scena, riservata=True)
    ammessi = {s.nome: s for s in strumenti.disponibili(scena["u"], "", scena["az"])}
    restano = riservatezza.senza_uscite(ammessi, conv)
    assert "ricorda" in ammessi and "ricorda" not in restano and "correggi_ricordo" not in restano
    assert "dimentica_ricordo" in restano                                       # togliere un ricordo non porta fuori niente


def test_promettere_di_ricordare_senza_ricorda_si_rifa(scena):
    conv = _chat(scena)
    t, _ = _turno(scena, "Dammi sempre del lei", [["Va bene, me lo ricorderò."],
                                                [("strumento", "ricorda", {"testo": "Dammi del lei"})], ["Confermi?"]], conv)
    richiamo = Evento.objects.get(turno=t, dati__richiamo=True).dati["testo"]
    assert "ricorda" in richiamo and Proposta.objects.filter(strumento="ricorda").exists()
    t, _ = _turno(scena, "Ricordati del lei", [[("strumento", "ricorda", {"testo": "Del lei, sempre"})], ["Lo ricorderò, confermi?"]], conv)
    assert not Evento.objects.filter(turno=t, dati__richiamo=True).exists()           # l'ha proposto: va bene


def test_il_prompt_dice_come_usare_la_memoria(db):
    from ai.motore import prompt
    sistema = prompt.sistema(None)
    assert "ricorda" in sistema and "correggi_ricordo" in sistema and "me lo ricorderò" in sistema


# ---------- dalla revisione del diff ----------

def _ricordo_a_voce(scena, conv, testo="Firmo io"):
    _turno(scena, f"Ricordati che {testo}", [[("strumento", "ricorda", {"testo": testo})], ["Confermi?"]], conv, voce=True)


@pytest.mark.parametrize("risposta", ["Si può scrivere invece che la vuole via PEC?", "Ok, ma cambia il testo",
                                      "No, aspetta, salvalo", "Sì ma prima dimmi gli appuntamenti"])
def test_solo_un_si_o_un_no_secco_decide(scena, risposta):
    conv = _chat(scena)
    _ricordo_a_voce(scena, conv)
    assert parla.decidi_a_voce(conv, risposta, scena["u"], scena["az"]) == []
    assert Proposta.objects.get().stato == Proposta.IN_ATTESA


def test_un_si_secco_con_qualche_parola_in_piu_vale(scena):
    conv = _chat(scena)
    _ricordo_a_voce(scena, conv)
    assert [p.stato for p in parla.decidi_a_voce(conv, "Sì sì, va bene, grazie!", scena["u"], scena["az"])] == [Proposta.ESEGUITA]


def test_un_si_a_voce_non_conferma_una_proposta_della_chat_scritta(scena):
    conv = _chat(scena)
    _turno(scena, "Ricordati che firmo io", [[("strumento", "ricorda", {"testo": "Firmo io"})], ["Confermi?"]], conv)
    assert parla.decidi_a_voce(conv, "Sì", scena["u"], scena["az"]) == []


def test_un_si_in_un_altra_azienda_non_rompe_la_pagina(scena):
    conv = _chat(scena)
    _ricordo_a_voce(scena, conv)
    altra = Azienda.objects.create(nome="Altra")
    assert parla.decidi_a_voce(conv, "Sì", scena["u"], altra) == []
    assert Proposta.objects.get().stato == Proposta.IN_ATTESA


def test_dopo_la_conferma_me_lo_ricordero_non_fa_scattare_il_richiamo(scena):
    conv = _chat(scena)
    _ricordo_a_voce(scena, conv)
    parla.decidi_a_voce(conv, "Sì", scena["u"], scena["az"])
    t, _ = _turno(scena, "Sì", [["Fatto, me lo ricorderò."]], conv, voce=True)
    assert t.testo == "Fatto, me lo ricorderò." and not Evento.objects.filter(turno=t, dati__richiamo=True).exists()


def test_frasi_normali_non_sono_promesse_di_ricordare(scena):
    conv = _chat(scena)
    for frase in ("Ho preso nota dell'appuntamento di domani.", "Terrò presente il budget nel calcolo."):
        t, _ = _turno(scena, "Ok", [[frase]], conv)
        assert t.testo == frase and not Evento.objects.filter(turno=t, dati__richiamo=True).exists()
    t, _ = _turno(scena, "Scadenze", [["Me lo ricorderò: le scadenze sono due."]], _chat(scena), compito="pianificate")
    assert not Evento.objects.filter(turno=t, dati__richiamo=True).exists()           # nelle pianificate nessuno conferma


def test_dopo_l_aggiornamento_l_elenco_non_risulta_cambiato_se_cambia_solo_il_formato(scena):
    MemoriaUtente.objects.create(utente=scena["u"], azienda=scena["az"], testo="Dammi del lei")
    conv = _chat(scena)
    t = motore.avvia(conv, "Ciao", scena["u"], scena["az"])
    evento = Evento.objects.filter(conversazione=conv, tipo=Evento.UTENTE).order_by("pk").first()
    vecchio = evento.dati["testo"]                                    # com'era scritto prima: senza numero né data
    evento.dati = {**evento.dati, "testo": re.sub(r"- \(n\. \d+, [\d/]+\) ", "- ", vecchio)}
    evento.save()
    _, chiamate = _turno(scena, "E poi?", [["Ok."]], conv)
    contesto = chiamate[0]["messaggi"][-1]["testo"]
    assert "Dammi del lei" in contesto and "sono cambiati" not in contesto           # di nuovo, con il numero, senza allarme
