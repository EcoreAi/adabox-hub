"""Controlli a fine risposta (revisione del 27/11/2026, pacchetto «Non inventare», seconda parte).

- In chat scritta non c'era il richiamo per le cifre senza letture (solo a voce e nelle pianificate), e dappertutto
  bastava una chiamata, anche fallita, per spegnerlo.
- Nelle pianificate valevano come «letti» i numeri delle esecuzioni dei giorni prima (stessa chat).
- Il chip delle fonti era verde anche sulle risposte sbagliate; i numeri non trovati si vedevano solo passando col
  mouse (su telefono mai); «senza fonti» era grigio; a voce compariva «Verificata».
- Classifiche e totali costruiti leggendo i record uno per uno passavano senza avviso.
- I link composti dal modello non si controllavano: alcuni portavano a «pagina non trovata» o a un elenco non filtrato.
- Nell'email e in Discuss delle pianificate arrivava solo il testo, senza i numeri da controllare."""
import datetime
import json
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.template.loader import render_to_string
from django.utils import timezone

from ai import markdown, motore, pianificate
from ai.gateway import esecuzione, finto
from ai.models import AnelloCatena, Conversazione, Evento, Modello, Pianificata, Profilo, Provider
from core.models import Azienda


@pytest.fixture
def scena(db, client, monkeypatch, settings):
    settings.AI_TURNI_SINCRONI = True
    # orologio fermo (come in test_guardia): l'ora del contesto non deve coincidere con le cifre delle risposte di prova
    monkeypatch.setattr(timezone, "now", lambda: datetime.datetime(2026, 11, 23, 8, 7, tzinfo=datetime.timezone.utc))
    monkeypatch.setattr(esecuzione, "_dormi", lambda s: None)
    provider = Provider.objects.create(nome="Finto", tipo="finto", locale=True)
    m = Modello.objects.create(provider=provider, id_api="finto-1", etichetta="Finto", prezzo_input=Decimal(1), prezzo_output=Decimal(1))
    for compito in ("chat", "titoli", "pianificate"):
        AnelloCatena.objects.create(profilo=Profilo.objects.create(nome=compito, compito=compito), modello=m, ordine=1)
    u = User.objects.create_superuser("anna", "anna@example.com", "x", first_name="Anna")
    client.force_login(u)
    return {"u": u, "az": Azienda.objects.get(pk=1), "client": client}


def _chat(scena):
    return Conversazione.objects.create(utente=scena["u"], titolo="x", titolo_generato=True)


def _turno(scena, domanda, copione, conv=None, **kw):
    with finto.con_copione(copione + [["Titolo"]] * 2):
        t = motore.avvia(conv or _chat(scena), domanda, scena["u"], scena["az"], **kw)
    t.refresh_from_db()
    return t


def _richiami(turno):
    return list(Evento.objects.filter(turno=turno, tipo=Evento.UTENTE, dati__richiamo=True).values_list("dati__testo", flat=True))


def _etichette(pv):
    return render_to_string("ai/_provenienza.html", {"pv": pv})


# ---------- richiamo anche in chat, solo con letture riuscite ----------

def test_in_chat_le_cifre_senza_letture_si_rifanno(scena):
    t = _turno(scena, "Quanto abbiamo fatturato?", [
        ["Avete fatturato 487.320,50 € con 132 fatture."],                        # inventato: nessuno strumento
        ["Non l'ho ancora letto: chiedimelo e lo calcolo con le misure."]])
    assert t.testo == "Non l'ho ancora letto: chiedimelo e lo calcolo con le misure."
    richiamo, = _richiami(t)
    assert "487.320,50" in richiamo and "conoscenza generale" in richiamo


def test_in_chat_se_resta_senza_letture_l_avviso_e_l_etichetta_gialla(scena):
    inventata = "Avete fatturato 487.320,50 € con 132 fatture."
    t = _turno(scena, "Quanto abbiamo fatturato?", [[inventata], [inventata]])
    assert t.testo == inventata                                               # in chat l'avviso è l'etichetta, non il testo
    assert t.provenienza["esito"] == "senza fonti" and t.provenienza["non_verificati"] == ["487.320,50", "132"]
    html = _etichette(t.provenienza)
    assert "Nessun dato letto: numeri non verificati" in html and "is-avviso" in html
    assert "487.320,50, 132" in html.split("<summary", 1)[1]                  # i numeri si leggono aprendo, non col mouse


def test_in_chat_numeri_piccoli_orari_e_saluti_non_fanno_richiamo(scena):
    for domanda, risposta in (("Ciao", "Ciao Anna! Ecco 3 cose che posso fare."), ("A che ora?", "Alle 13:30."),
                              ("Che anno è?", "È il 2026.")):
        t = _turno(scena, domanda, [[risposta]])
        assert t.testo == risposta and not _richiami(t)


def test_all_ultimo_passo_la_risposta_resta_e_lo_dice_l_etichetta(scena, monkeypatch):
    """Il richiamo all'ultimo passo cancellava la risposta e restava solo «Mi fermo qui: troppi passi»."""
    from ai.motore import turni
    monkeypatch.setattr(turni, "MAX_PASSI", 1)
    inventata = "Avete fatturato 487.320,50 € con 132 fatture."
    t = _turno(scena, "Quanto abbiamo fatturato?", [[inventata]])
    assert t.testo == inventata and not _richiami(t) and t.provenienza["esito"] == "senza fonti"


def test_circa_vale_come_nella_provenienza(scena, monkeypatch):
    """La guardia e l'etichetta devono dire la stessa cosa: «circa 20.000 €» con 20.350 letto prima non è inventato."""
    _sonda(monkeypatch, {"totale": 20350})
    conv = _chat_con_lettura(scena, monkeypatch)
    t = _turno(scena, "E quanto era?", [["Circa 20.000 €."]], conv=conv)
    assert t.testo == "Circa 20.000 €." and not _richiami(t)


def test_una_chiamata_fallita_non_conta_come_lettura(scena):
    for a_voce in (False, True):
        t = _turno(scena, "Quanto abbiamo fatturato quest'anno?", [
            [("strumento", "cerca_record", {"vista": "fatturazione.inesistente"})],      # va in errore
            ["Quest'anno avete fatturato 612.400 euro."],
            ["Non riesco a leggere il fatturato adesso."]], voce=a_voce)
        assert t.testo == "Non riesco a leggere il fatturato adesso." and len(_richiami(t)) == 1


def _sonda(monkeypatch, risultato):
    """Uno strumento di lettura finto, con il risultato dato."""
    from ai import strumenti as s
    from ai.strumenti import registro
    monkeypatch.setitem(registro._registro, "sonda", s.Strumento("sonda", "prova", {"type": "object", "properties": {}},
                                                                 lambda contesto: risultato))


def test_pianificate_contano_solo_le_letture_dell_esecuzione(scena, monkeypatch):
    """Il giorno dopo, stessi numeri senza leggere niente: prima valevano come letti (la chat è la stessa)."""
    _sonda(monkeypatch, {"totale": 12345.67, "fatture": 23})
    conv = _chat(scena)
    numeri = "Oggi avete fatturato 12.345,67 € con 23 fatture."
    ieri = _turno(scena, "Fatturato di oggi", [[("strumento", "sonda", {})], [numeri]], conv=conv, compito="pianificate")
    assert not _richiami(ieri) and ieri.provenienza["esito"] == "verificato"
    oggi = _turno(scena, "Fatturato di oggi", [[numeri], [numeri]], conv=conv, compito="pianificate")
    assert len(_richiami(oggi)) == 1 and oggi.provenienza["esito"] == "senza fonti"
    # in chat invece la domanda di seguito vale: «e il totale?» dopo averlo letto
    seguito = _turno(scena, "E il totale?", [["Il totale è 12.345,67 €."]], conv=_chat_con_lettura(scena, monkeypatch))
    assert not _richiami(seguito)


def _chat_con_lettura(scena, monkeypatch):
    conv = _chat(scena)
    _turno(scena, "Fatturato?", [[("strumento", "sonda", {})], ["Letto."]], conv=conv)
    return conv


# ---------- etichette oneste ----------

def _pv(**kw):
    base = {"esito": "verificato", "letture": 1, "letture_web": 0, "pii": 0, "riservata": False, "non_verificati": [],
            "n_non_verificati": 0, "fonti": [{"origine": "gestionale", "titolo": "Fatture", "dettaglio": "totali", "url": ""}]}
    return {**base, **kw}


def test_il_chip_delle_fonti_non_e_mai_verde():
    html = _etichette(_pv())
    assert "1 fonte letta" in html and "is-ok" not in html
    html = _etichette(_pv(fonti=_pv()["fonti"] * 3, numeri=[{"etichetta": "Fatturato", "valore": 10, "unita": "€",
                                                              "valore_testo": "10 €", "periodo": "", "definizione": "x", "url": ""}]))
    assert "3 fonti lette" in html and "1 numero usato" in html and "is-ok" not in html


def test_i_numeri_non_trovati_si_vedono_aprendo_l_etichetta():
    html = _etichette(_pv(esito="parziale", non_verificati=["15", "99.754"], n_non_verificati=2))
    giallo = html.split("2 numeri non trovati nei dati letti", 1)
    assert len(giallo) == 2 and "is-avviso" in giallo[0].rsplit("<summary", 1)[1]
    assert "15, 99.754" in giallo[1]                                          # nella scheda, non solo nel title


def test_a_voce_non_si_dice_piu_verificata():
    parla = (Path(__file__).resolve().parents[1] / "static" / "ai" / "parla.js").read_text()
    assert "Verificata" not in parla


def test_la_pianificata_consegna_i_numeri_da_controllare(scena):
    """Una lettura che non c'entra e poi cifre inventate: l'email arrivava pulita."""
    p = Pianificata.objects.create(utente=scena["u"], azienda=scena["az"], nome="Fatturato del giorno",
                                   istruzioni="Dimmi il fatturato di oggi", ricorrenza="giorni", alle=datetime.time(8, 0),
                                   giorni="0,1,2,3,4,5,6", in_discuss=False, per_email=True, prossima=timezone.now())
    with finto.con_copione([[("strumento", "cerca_record", {"vista": "core.aziende"})],
                            ["Oggi avete fatturato 12.345,67 € con 23 fatture."], ["Titolo"]]):
        t = pianificate.esegui(p)
    t.refresh_from_db()
    assert t.provenienza["esito"] == "parziale"
    corpo = mail.outbox[-1].body
    assert "Da controllare" in corpo and "12.345,67" in corpo.split("Da controllare", 1)[1]


# ---------- letture una per una ----------

@pytest.fixture
def tre_contatti(scena):
    from contatti.models import Contatto
    return [Contatto.objects.create(azienda=scena["az"], nome=n).pk for n in ("Rossi Srl", "Bianchi Spa", "Verdi Snc")]


def _leggi_tre(pks):
    return [("strumento", "leggi_record", {"vista": "contatti.contatti", "id": pk}) for pk in pks]


CLASSIFICA = "Classifica per fatturato: Rossi Srl 12.500 €, Bianchi Spa 8.300 €, Verdi Snc 4.100 €."


def test_classifica_da_record_letti_uno_per_uno_si_rifa(scena, tre_contatti):
    t = _turno(scena, "Chi fattura di più?", [
        _leggi_tre(tre_contatti), [CLASSIFICA],
        [("strumento", "aggrega_record", {"vista": "contatti.contatti", "per": "nome"})], ["Non ho il fatturato per contatto."]])
    richiamo, = _richiami(t)
    assert "uno per uno" in richiamo and "aggrega_record" in richiamo
    assert t.testo == "Non ho il fatturato per contatto." and "una_per_una" not in t.provenienza


def test_se_insiste_l_etichetta_lo_dice(scena, tre_contatti):
    t = _turno(scena, "Chi fattura di più?", [_leggi_tre(tre_contatti), [CLASSIFICA], [CLASSIFICA]])
    assert len(_richiami(t)) == 1 and t.testo == CLASSIFICA
    assert t.provenienza["una_per_una"] == {"letti": 3, "vista": "Contatti"}
    assert "Costruita leggendo 3 record uno per uno" in _etichette(t.provenienza)
    a_voce = _turno(scena, "Chi fattura di più?", [_leggi_tre(tre_contatti), [CLASSIFICA], [CLASSIFICA]], voce=True)
    assert "uno per uno" in a_voce.testo.split(CLASSIFICA, 1)[1]              # a voce nessuno vede l'etichetta: si dice


def test_argomenti_strani_non_rompono_il_turno(scena):
    """Gli argomenti li scrive il modello: una vista che non è una stringa non deve far finire il turno in errore."""
    from ai import guardia
    conv = _chat(scena)
    t = _turno(scena, "x", [["Ok."]], conv=conv)
    blocchi = [{"tipo": "strumento", "id": str(i), "nome": "leggi_record", "argomenti": {"vista": ["contatti.contatti"], "id": i}}
               for i in range(3)]
    Evento.objects.create(conversazione=conv, turno=t, tipo=Evento.ASSISTENTE, dati={"ruolo": "assistente", "blocchi": blocchi})
    Evento.objects.create(conversazione=conv, turno=t, tipo=Evento.STRUMENTO, dati={"ruolo": "strumento", "risultati": [
        {"id": str(i), "contenuto": "{}", "errore": False} for i in range(3)]})
    assert guardia.una_per_una(t, "In totale 12.500 €.") is None


def test_record_letti_senza_totali_niente_richiamo(scena, tre_contatti):
    t = _turno(scena, "Dammi i tre contatti", [_leggi_tre(tre_contatti), ["Rossi Srl, Bianchi Spa e Verdi Snc: tutti di Milano."]])
    assert not _richiami(t) and "una_per_una" not in t.provenienza


# ---------- link ----------

def test_i_link_inventati_che_non_portano_da_nessuna_parte_restano_testo(scena, tre_contatti):
    risposta = ("Vedi i [preventivi](/vendite/preventivi/?f_stato=bozza), l'[ordine di Rossi](/vendite/ordini/99999/), "
                "le [note da approvare](/spese/note/?stato=inviata), le [società](/contatti/contatti/?f_tipo=societa), "
                "[Rossi Srl](/contatti/contatti/{pk}/), i [clienti](/contatti/contatti/?f_cliente=1&q=Rossi) e "
                "le [aziende](/contatti/contatti/?f_tipo=azienda).").format(pk=tre_contatti[0])
    t = _turno(scena, "Dove li vedo?", [[risposta]])
    assert "[preventivi]" not in t.testo and "preventivi" in t.testo                       # pagina inesistente
    assert "[ordine di Rossi]" not in t.testo and "ordine di Rossi" in t.testo             # record inesistente
    assert "[note da approvare]" not in t.testo                                            # filtro che la lista non ha
    assert "[società]" not in t.testo                                                      # valore che il filtro non ha
    assert f"[Rossi Srl](/contatti/contatti/{tre_contatti[0]}/)" in t.testo                # questi esistono
    assert "[clienti](/contatti/contatti/?f_cliente=1&q=Rossi)" in t.testo
    assert "[aziende](/contatti/contatti/?f_tipo=azienda)" in t.testo


def test_i_link_che_si_aprono_restano_anche_senza_barra_finale_o_con_i_filtri_di_studio(scena, tre_contatti, monkeypatch):
    """Senza la barra finale Django reindirizza (APPEND_SLASH); i filtri aggiunti con Studio la lista li ha."""
    from core.viste import personalizza
    monkeypatch.setattr(personalizza, "_funzioni", [
        lambda vista, request: {"list_filter": [*vista.list_filter, "citta"]} if vista.slug == "contatti" else {}])
    risposta = (f"Vedi [Rossi Srl](/contatti/contatti/{tre_contatti[0]}) e i [contatti di Milano](/contatti/contatti/?f_citta=Milano), "
                "le [aziende](/contatti/contatti/?f_tipo=azienda&q=Rossi%20Srl).")
    t = _turno(scena, "Dove?", [[risposta]])
    assert t.testo == risposta


def test_un_pezzo_di_un_link_restituito_non_vale_come_restituito():
    from ai import link_risposta
    assert link_risposta._comparso("/vendite/ordini/5/", '{"url": "/vendite/ordini/5/"}')
    assert not link_risposta._comparso("/ordini/5/", '{"url": "/acquisti/ordini/5/"}')


def test_i_link_restituiti_dagli_strumenti_non_si_toccano(scena, monkeypatch):
    _sonda(monkeypatch, {"url": "/contatti/contatti/424242/"})
    t = _turno(scena, "Apri", [[("strumento", "sonda", {})], ["Ecco [il contatto](/contatti/contatti/424242/)."]])
    assert "[il contatto](/contatti/contatti/424242/)" in t.testo


def test_il_link_con_lo_spazio_si_vede_come_link():
    assert '<a href="/contatti/contatti/"' in str(markdown.rendi("Vedi [i contatti]( /contatti/contatti/)."))
    assert "( /contatti" not in str(markdown.rendi("Vedi [i contatti]( /contatti/contatti/)."))


def test_il_controllo_dei_link_vede_anche_quelli_con_lo_spazio(scena):
    t = _turno(scena, "Dove?", [["Vedi [l'ordine]( /vendite/ordini/99999/)."]])
    assert "[l'ordine]" not in t.testo and "l'ordine" in t.testo
    assert json.dumps(t.provenienza)                                                       # la provenienza c'è lo stesso
