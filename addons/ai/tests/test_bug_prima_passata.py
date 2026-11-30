"""I difetti della prima passata della revisione del 27/11/2026 (pacchetto 4), più due del rapporto sulla memoria.

Ognuno era riprodotto da un test che passava finché il difetto c'era (mie-prove/test_zz_verifica_*.py): qui sono
rovesciati."""
import datetime
import hashlib
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from ai import guardia, markdown, motore, pianificate, proposte, strumenti
from ai.gateway import finto
from ai.models import Artifact, Conversazione, Evento, MessaggioChat, Modello, Pianificata, ProgettoChat, Proposta, Provider, Turno
from ai.motore import turni
from ai.tests.test_chat_gruppo2 import _utente, s  # noqa: F401  (fixture)


# ---------- rigenera ----------

def test_rigenera_dopo_un_richiamo_torna_al_punto_giusto(s):
    """riparti contava i richiami (eventi dell'utente scritti dal codice) come domande: tornava indietro di uno e
    toglieva dalla storia il turno prima. Con i controlli a fine risposta i richiami sono diventati frequenti."""
    c = Conversazione.objects.create(utente=s["u"], titolo="x")
    t1 = motore.avvia(c, "prima domanda", s["u"], s["az"])
    guardia.richiama_grafico(c, t1)
    Evento.objects.create(conversazione=c, turno=t1, tipo=Evento.ASSISTENTE,
                          dati={"ruolo": "assistente", "blocchi": [{"tipo": "testo", "testo": "risposta rifatta"}]})
    t2 = motore.avvia(c, "seconda domanda", s["u"], s["az"])
    motore.avvia(c, "terza domanda", s["u"], s["az"])
    terza = c.messaggi.filter(ruolo=MessaggioChat.UTENTE).order_by("pk")[2]
    eventi_t2 = Evento.objects.filter(turno=t2).count()
    motore.riparti(c, terza, terza.testo, s["u"], s["az"])
    assert Evento.objects.filter(turno=t2).count() == eventi_t2 and c.messaggi.filter(testo="seconda domanda").exists()


def test_rigenera_rimette_gli_esiti_delle_proposte_e_la_nota_della_pagina(s):
    """Rigenerando, la domanda perdeva l'esito delle modifiche confermate prima (Ada poteva riproporle) e la nota con
    cui era arrivata (in «Chiedi ad Ada» il testo della pagina)."""
    c = Conversazione.objects.create(utente=s["u"], titolo="x")
    with finto.con_copione([[("strumento", "ricorda", {"testo": "Il cliente Delta Srl paga a 60 giorni"})], ["Confermi?"]]):
        motore.avvia(c, "Ricordati di Delta", s["u"], s["az"])
    proposte.conferma(Proposta.objects.get(), s["u"], s["az"])
    motore.avvia(c, "E adesso?", s["u"], s["az"], nota="Pagina aperta: Fattura FT/12")
    domanda = c.messaggi.filter(ruolo=MessaggioChat.UTENTE).order_by("pk")[1]
    motore.riparti(c, domanda, domanda.testo, s["u"], s["az"])
    testo = c.eventi.filter(tipo=Evento.UTENTE).order_by("-pk").first().dati["testo"]
    assert "Ricorda per le prossime chat" in testo and "eseguita" in testo and "Pagina aperta: Fattura FT/12" in testo


# ---------- costi ----------

def test_una_risposta_fermata_viene_addebitata(s, monkeypatch):
    """L'uso arriva solo a fine flusso: una risposta fermata a metà risultava gratis (e fuori dal tetto mensile)."""
    monkeypatch.setattr(turni, "INTERVALLO_SALVATAGGIO", 0)
    c = Conversazione.objects.create(utente=s["u"], titolo="x")

    def risposta(messaggi):
        Turno.objects.filter(conversazione=c, stato=Turno.IN_CORSO).update(richiesta_stop=True)      # l'utente preme Ferma
        return ["Prima parte ", "seconda parte ", "terza parte"]
    with finto.con_copione([risposta]):
        t = motore.avvia(c, "domanda lunga", s["u"], s["az"])
    t.refresh_from_db()
    assert t.stato == Turno.FERMATO and t.costo > 0 and t.uso["input"] > 0 and t.uso["stimato"] == 1


def test_la_cache_a_prezzo_zero_costa_zero():
    m = Modello(prezzo_input=Decimal("2"), prezzo_output=Decimal("10"), prezzo_cache_lettura=Decimal("0"))
    assert m.costo({"cache_lettura": 1_000_000}) == 0
    m.prezzo_cache_lettura = None                                    # prezzo non noto: quello dell'input
    assert m.costo({"cache_lettura": 1_000_000}) == Decimal("2")


# ---------- turni ----------

def test_una_chat_eliminata_mentre_risponde_non_lascia_il_turno_in_corso(s):
    c = Conversazione.objects.create(utente=s["u"], titolo="x")
    pk = c.pk

    def risposta(messaggi):
        Conversazione.objects.filter(pk=pk).delete()
        return ["Risposta che nessuno leggerà"]
    with finto.con_copione([risposta]):
        t = motore.avvia(c, "domanda", s["u"], s["az"])
    assert Turno.objects.get(pk=t.pk).stato != Turno.IN_CORSO


# ---------- attività pianificate ----------

@pytest.fixture
def prima_degli_eventi(s):
    from calendario.models import Evento as Appuntamento
    capo = User.objects.create_superuser("capo", "capo@example.com", "x")             # vede il calendario
    tra_poco = timezone.now() + datetime.timedelta(minutes=20)
    appuntamento = Appuntamento.objects.create(azienda=s["az"], titolo="Riunione", inizio=tra_poco,
                                               fine=tra_poco + datetime.timedelta(hours=1), organizzatore=capo)
    p = Pianificata.objects.create(utente=capo, azienda=s["az"], nome="Prepara", istruzioni="Preparami la riunione",
                                   ricorrenza=Pianificata.EVENTI, minuti_prima=30, in_discuss=False, prossima=timezone.now())
    return p, appuntamento


def test_un_evento_non_preparato_si_riprova(s, prima_degli_eventi):
    """eventi_fatti si segnava prima dell'esecuzione: se era rimandata (chat occupata) o in errore, quell'evento non si
    preparava più."""
    p, appuntamento = prima_degli_eventi
    assert [e["id"] for e in pianificate.eventi_imminenti(p)] == [appuntamento.pk]      # lo vede, e lo segna
    p.eventi_fatti = []
    p.save()
    with finto.con_copione([[("errore", "AUTENTICAZIONE")]]):
        pianificate.esegui_id(p.pk)
    p.refresh_from_db()
    assert appuntamento.pk not in p.eventi_fatti
    with finto.con_copione([["Ecco la riunione."]]):
        pianificate.esegui_id(p.pk)
    p.refresh_from_db()
    assert appuntamento.pk in p.eventi_fatti


def test_una_pianificata_creata_in_un_area_sta_nell_area(s):
    area = ProgettoChat.objects.create(utente=s["u"], azienda=s["az"], nome="Commessa Alfa")
    conv = Conversazione.objects.create(utente=s["u"], titolo="x", progetto=area)
    from ai.strumenti.pianificazioni import costruisci
    p = costruisci(strumenti.Contesto(utente=s["u"], azienda=s["az"], conversazione=conv), nome="Riepilogo",
                   istruzioni="Riepilogo della commessa")
    assert p.progetto == area


# ---------- grafici e tabelle condivisi ----------

def test_un_grafico_condiviso_si_calcola_con_l_azienda_del_grafico(s, client, monkeypatch):
    from ai import artifact as modulo
    a_az, b_az = s["az"], s["altra"]
    conv = Conversazione.objects.create(utente=s["u"], titolo="x")
    art = Artifact.objects.create(conversazione=conv, utente=s["u"], azienda=a_az, tipo="tabella", titolo="Fatturato A",
                                  spec={"tipo": "tabella", "vista": "core.aziende"}, dati={})
    bruno = _utente("bruno", b_az)
    bruno.profilo.aziende.set([a_az, b_az])                          # lavora in A e in B, corrente B
    carlo = _utente("carlo", b_az)                                   # solo in B
    art.condiviso_con.add(bruno, carlo)
    usate = []
    monkeypatch.setattr(modulo, "calcola", lambda spec, contesto: usate.append(contesto.azienda) or {"colonne": [], "righe": []})
    client.force_login(User.objects.get(pk=bruno.pk))
    client.get(reverse("ai:artifact", args=[art.pk]))
    assert usate == [a_az]
    client.force_login(User.objects.get(pk=carlo.pk))
    # chi non lavora nell'azienda del grafico non lo apre proprio (dal 30/11, condivisione.leggibile): nessun calcolo
    assert client.get(reverse("ai:artifact", args=[art.pk])).status_code == 404 and usate == [a_az]


# ---------- strumenti ----------

def test_in_una_chat_limitata_a_un_app_i_documenti_si_leggono(db):
    capo = User.objects.create_superuser("capo", "capo@example.com", "x")
    from core.models import Azienda
    limitata = {x.nome for x in strumenti.disponibili(capo, "vendite", Azienda.objects.first())}
    assert {"cerca_conoscenza", "leggi_documento", "leggi_foglio"} <= limitata


def test_l_impronta_delle_azioni_di_massa_copre_tutti_i_record(monkeypatch):
    """Si concatenavano le impronte e si tagliava a 200 caratteri: valevano solo i primi 10 record."""
    from ai.strumenti import scritture
    stato = {}

    class R:
        def __init__(self, pk):
            self.pk = pk

        def __str__(self):
            return f"R{self.pk}"
    monkeypatch.setattr(scritture, "impronta_record",
                        lambda o: {"hash": hashlib.sha256(f"{o.pk}:{stato.get(o.pk, 'x')}".encode()).hexdigest()[:20]})
    vista = SimpleNamespace(verbose_name="ordine", verbose_name_plural="ordini")
    monkeypatch.setattr(scritture, "_azione", lambda *a: (vista, None, None, [R(i) for i in range(1, 41)],
                                                           SimpleNamespace(rischio="scrittura"), "Conferma"))
    prima = scritture.anteprima_azione(None, "vendite.ordini", "conferma", list(range(1, 41)))["impronta"]
    stato[25] = "cambiato da un collega"
    assert scritture.anteprima_azione(None, "vendite.ordini", "conferma", list(range(1, 41)))["impronta"] != prima


def test_un_indirizzo_tra_parentesi_angolari_diventa_un_link_giusto():
    html = str(markdown.rendi("Vedi <https://www.agenziaentrate.gov.it/portale/> per i dettagli"))
    assert 'href="https://www.agenziaentrate.gov.it/portale/"' in html and "&gt" not in html and "&lt" not in html


def test_leggi_pagina_legge_cio_che_sta_in_un_form():
    """Molti siti (ASP.NET) mettono tutta la pagina dentro un <form>: leggi_pagina non leggeva niente."""
    from ai.strumenti import web
    lettore = web._SoloTesto()
    lettore.feed('<html><head><title>Comune</title></head><body><form id="form1"><h1>Orari</h1>'
                 '<select><option>Scegli un ufficio</option></select><p>Aperto dalle 9 alle 12</p></form></body></html>')
    testo = " ".join(lettore.pezzi)
    assert "Orari" in testo and "Aperto dalle 9 alle 12" in testo and "Scegli un ufficio" not in testo


# ---------- dalla revisione del diff ----------

def test_la_stima_di_una_risposta_fermata_non_conta_le_immagini_come_testo():
    """Le immagini viaggiano in base64: contarle come testo addebitava centinaia di migliaia di token."""
    richiesta = [{"ruolo": "utente", "testo": "Che cosa c'è nella foto?", "immagini_dati": [{"dati": "A" * 2_000_000}]}]
    stima = turni._stima_fermata("Sei Ada.", richiesta, [{"nome": "x", "descrizione": "y", "schema": {}}], "Vedo un")
    assert stima["input"] < 3000 and stima["cache_lettura"] > 0 and stima["output"] >= 1 and stima["stimato"] == 1


def test_una_chat_eliminata_non_lascia_il_testo_nel_turno(s):
    """Eliminando una chat i turni restano come righe di costo, senza testo: chiudendo il turno lo si riscriveva."""
    c = Conversazione.objects.create(utente=s["u"], titolo="x")
    pk = c.pk

    def risposta(messaggi):
        Conversazione.objects.filter(pk=pk).delete()
        return ["Un segreto che nessuno leggerà"]
    with finto.con_copione([risposta]):
        t = motore.avvia(c, "domanda", s["u"], s["az"])
    t = Turno.objects.get(pk=t.pk)
    assert t.testo == "" and t.conversazione_id is None


def test_rigenerare_in_una_chat_pianificata_non_rimette_la_nota_della_pianificata(s):
    p = Pianificata.objects.create(utente=s["u"], azienda=s["az"], nome="Ordini", istruzioni="Elenca gli ordini",
                                   ricorrenza="giorni", alle=datetime.time(8, 0), giorni="0", in_discuss=False,
                                   prossima=timezone.now())
    with finto.con_copione([["Nessun ordine."]]):
        pianificate.esegui(p)
    domanda = p.conversazione.messaggi.filter(ruolo=MessaggioChat.UTENTE).first()
    with finto.con_copione([["Nessun ordine."]]):
        motore.riparti(p.conversazione, domanda, domanda.testo, s["u"], s["az"])
    testo = p.conversazione.eventi.filter(tipo=Evento.UTENTE).order_by("-pk").first().dati["testo"]
    assert "Esecuzione pianificata" not in testo                    # chi rigenera è lì: non è un'esecuzione da sola


def test_rigenerare_una_ricerca_rimette_gli_esiti(s):
    from ai import ricerca
    c = Conversazione.objects.create(utente=s["u"], titolo="x")
    with finto.con_copione([[("strumento", "ricorda", {"testo": "Il cliente Delta Srl paga a 60 giorni"})], ["Confermi?"]]):
        motore.avvia(c, "Ricordati di Delta", s["u"], s["az"])
    proposte.conferma(Proposta.objects.get(), s["u"], s["az"])
    motore.avvia(c, "Cerca le novità", s["u"], s["az"], compito="ricerca", nota=ricerca.ISTRUZIONI)
    domanda = c.messaggi.filter(ruolo=MessaggioChat.UTENTE).order_by("pk")[1]
    motore.riparti(c, domanda, domanda.testo, s["u"], s["az"])
    assert "eseguita" in c.eventi.filter(tipo=Evento.UTENTE).order_by("-pk").first().dati["testo"]


def test_un_evento_resta_da_preparare_anche_se_l_esecuzione_va_in_eccezione(s, prima_degli_eventi, monkeypatch):
    p, appuntamento = prima_degli_eventi

    def rotto(*a, **k):
        raise RuntimeError("database occupato")
    monkeypatch.setattr(motore, "avvia", rotto)
    with pytest.raises(RuntimeError):
        pianificate.esegui_id(p.pk)
    p.refresh_from_db()
    assert appuntamento.pk not in p.eventi_fatti
