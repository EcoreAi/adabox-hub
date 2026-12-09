"""Difetti minori delle Automazioni: «Prova» e «Riprova», campi dei testi, cache delle regole accese, giro delle regole
a tempo, permessi della pagina delle regole, regole pronte, tipi nascosti, chiavi che ripartono, record che non si
vedono nello Storico, pulsanti che chiedono un testo."""
import datetime
import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from django.apps import apps
from django.conf import settings
from django.contrib.auth.models import Group, Permission, User
from django.contrib.messages import get_messages
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.utils import timezone

import fiscale
import helpdesk
import prodotti
from automazioni import catalogo, motore, permessi, regole as controlli
from automazioni.models import Esecuzione, Regola
from automazioni.pagine import _dati_costruttore
from automazioni.tests.test_automazioni import _autore, _modello, _regola, _scaduta
from contatti.models import Contatto
from core.generici import ct_di
from core.models import AttivitaPianificata, Azienda, Messaggio, ModelloEmail, TipoAttivita
from core.registry import modules
from core.registry.groups import crea_gruppi
from helpdesk.models import FaseTicket, Ticket
from vendite.models import OrdineVendita

OGGI = timezone.localdate()


@pytest.fixture
def scena(db):
    for app in (fiscale, prodotti, helpdesk):
        percorso = Path(app.__file__).parent / "data" / "iniziali.json"
        if percorso.exists():
            call_command("loaddata", str(percorso), verbosity=0)
    azienda = Azienda.objects.get(pk=1)
    cliente = Contatto.objects.create(azienda=azienda, nome="Rossi Srl", cliente=True, partita_iva="01114601006", email="amm@rossi.it")
    return azienda, cliente


def _richiesta(utente, azienda):
    return SimpleNamespace(user=utente, azienda=azienda)


def _persona(username, azienda, *gruppi):
    """Un utente dell'azienda con i gruppi dati (quelli dei moduli si creano dal manifest, come all'installazione)."""
    for slug in {g.split(" / ")[0].lower() for g in gruppi if " / " in g}:
        crea_gruppi(modules.manifests_attivi()[slug])
    u = User.objects.create_user(username, f"{username}@x.it", "x", first_name=username.capitalize())
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.save()
    u.groups.add(*Group.objects.filter(name__in=gruppi))
    return User.objects.get(pk=u.pk)


def _messaggi(risposta):
    return [str(m) for m in get_messages(risposta.wsgi_request)]


def _eventi(dati):
    return {e["codice"] for g in dati["gruppi"] for e in g["eventi"]}


# ---------- 1. «Prova» su un record per cui le condizioni valgono

def test_la_prova_cerca_un_record_su_cui_le_condizioni_valgono(client, superuser, scena):
    azienda, _ = scena
    urgente = Ticket.objects.create(azienda=azienda, oggetto="Server giù", priorita="urgente")
    Ticket.objects.create(azienda=azienda, oggetto="Stampante ferma", priorita="media")         # l'ultimo
    regola = _regola(azienda, "ticket.creato", [{"tipo": "nota", "testo": "Urgente: {{ numero }}"}], attiva=False,
                     condizioni=[{"campo": "priorita", "op": "uguale", "valore": "urgente"}])
    html = client.get(f"/automazioni/{regola.pk}/prova/").content.decode()
    assert "Server giù" in html and f"Urgente: {urgente.numero}" in html and "Stampante ferma" not in html
    regola.condizioni = [{"campo": "priorita", "op": "uguale", "valore": "bassa"}]
    regola.save()
    html = client.get(f"/automazioni/{regola.pk}/prova/").content.decode()
    assert "Le condizioni non valgono per nessuno degli ultimi 200 record" in html
    assert "Stampante ferma" in html and "le condizioni non valgono. Se valessero, farebbe:" in html


# ---------- 2. «Riprova» rifà solo le azioni non riuscite, nella stessa riga

def test_riprova_rifa_solo_le_azioni_non_riuscite(client, superuser, scena):
    azienda, cliente = scena
    _modello(azienda)
    f = _scaduta(azienda, cliente)
    sara = User.objects.create_user("sara", "sara@x.it", "x", is_active=False)
    email = {"tipo": "email", "a": "cliente", "modello": "personale.a"}
    attivita = {"tipo": "attivita", "a": "utente", "utente": sara.pk, "testo": "Chiamare {{ cliente }}",
                "tipo_attivita": TipoAttivita.objects.first().pk}
    regola = _regola(azienda, "fattura.scaduta", [email, attivita], giorni=7)
    record, chiave, extra = motore.in_attesa(regola)[0]
    esecuzione = motore.applica(regola, record, chiave, extra)
    assert [p["esito"] for p in esecuzione.dettaglio] == ["fatta", "saltata"]
    partite = len(mail.outbox)
    sara.is_active = True
    sara.save()
    regola.azioni = [attivita, email]                   # anche con le azioni in un altro ordine l'email non riparte
    regola.save()
    r = client.post(f"/automazioni/storico/{esecuzione.pk}/riprova/")
    assert len(mail.outbox) == partite
    assert AttivitaPianificata.objects.filter(object_id=f.pk, assegnatario=sara).count() == 1
    rifatta = Esecuzione.objects.get()
    assert rifatta.pk == esecuzione.pk and rifatta.esito == Esecuzione.FATTA and rifatta.chiave == chiave
    assert _messaggi(r) == ["Rifatte le azioni non riuscite: fatta."]


def test_riprova_quando_le_condizioni_non_valgono_piu_lascia_la_riga(client, superuser, scena):
    azienda, cliente = scena
    cliente.email = ""
    cliente.save()
    _modello(azienda)
    _scaduta(azienda, cliente)
    regola = _regola(azienda, "fattura.scaduta", [{"tipo": "email", "a": "cliente", "modello": "personale.a"}], giorni=7)
    record, chiave, extra = motore.in_attesa(regola)[0]
    esecuzione = motore.applica(regola, record, chiave, extra)
    assert esecuzione.esito == Esecuzione.SALTATA
    regola.condizioni = [{"campo": "totale", "op": "maggiore", "valore": "100000"}]
    regola.save()
    r = client.post(f"/automazioni/storico/{esecuzione.pk}/riprova/")
    resta = Esecuzione.objects.filter(pk=esecuzione.pk).first()
    assert resta is not None and resta.esito == Esecuzione.SALTATA and resta.dettaglio == esecuzione.dettaglio
    assert _messaggi(r) == ["Le condizioni della regola non valgono più per questo record: nessuna azione."]


def test_riprova_dopo_aver_spostato_la_regola_su_un_altro_tipo_di_record(client, superuser, scena):
    azienda, _ = scena
    regola = _regola(azienda, "ticket.creato", [{"tipo": "assegna", "utente": 99999}])        # salta: la persona non c'è
    Ticket.objects.create(azienda=azienda, oggetto="Stampa ferma")
    esecuzione = regola.esecuzioni.get()
    assert esecuzione.esito == Esecuzione.SALTATA
    regola.evento, regola.attiva = "fattura.emessa", False                                    # il «Quando» cambiato
    regola.condizioni, regola.azioni = [{"campo": "totale", "op": "maggiore", "valore": "1"}], [{"tipo": "nota", "testo": "y"}]
    regola.save()
    r = client.post(f"/automazioni/storico/{esecuzione.pk}/riprova/")
    assert r.status_code == 302 and Esecuzione.objects.get().dettaglio == esecuzione.dettaglio
    assert _messaggi(r) == ["La regola ora scatta su un altro tipo di record: nessuna azione."]


# ---------- 3. {{ azienda }}, {{ marchio }} e {{ sito }} in tutti i testi

def test_azienda_marchio_e_sito_nei_testi_delle_azioni(scena):
    import theme
    azienda, _ = scena
    _regola(azienda, "ticket.creato", [
        {"tipo": "nota", "testo": "Per {{ azienda }} da {{ marchio }} su {{ sito }}"},
        {"tipo": "attivita", "a": "utente", "utente": _autore().pk, "testo": "Guarda per {{ azienda }}",
         "tipo_attivita": TipoAttivita.objects.first().pk},
        {"tipo": "campo", "campo": "oggetto", "valore": "{{ oggetto_ticket }} ({{ azienda }})"}])
    t = Ticket.objects.create(azienda=azienda, oggetto="Server giù")
    assert Messaggio.objects.filter(object_id=t.pk, corpo=f"Per {azienda} da {theme.marchio(azienda)} su {settings.SITO_URL}").exists()
    assert AttivitaPianificata.objects.get(object_id=t.pk).riepilogo == f"Guarda per {azienda}"
    t.refresh_from_db()
    assert t.oggetto == f"Server giù ({azienda})"


# ---------- 4. i campi della scadenza solo con gli eventi sulle scadenze

def test_i_campi_della_scadenza_solo_con_gli_eventi_sulle_scadenze(client, superuser, scena):
    azienda, _ = scena
    req = _richiesta(superuser, azienda)
    for azione in ({"tipo": "nota", "testo": "Scade il {{ scadenza }}"},
                   {"tipo": "campo", "campo": "note", "valore": "{{ giorni_ritardo }} giorni"}):
        with pytest.raises(ValidationError, match="resta vuoto"):
            controlli.pulisci({"nome": "X", "evento": "fattura.emessa", "azioni": json.dumps([azione])}, req)
        assert controlli.pulisci({"nome": "X", "evento": "fattura.scaduta", "giorni": "7", "azioni": json.dumps([azione])}, req)
    _modello(azienda)                                   # usa {{ importo_scadenza }}
    email = json.dumps([{"tipo": "email", "a": "cliente", "modello": "personale.a"}])
    with pytest.raises(ValidationError, match="Il modello «Prova» usa .* resta vuoto"):
        controlli.pulisci({"nome": "X", "evento": "fattura.incassata", "azioni": email}, req)
    assert controlli.pulisci({"nome": "X", "evento": "fattura.in_scadenza", "giorni": "3", "azioni": email}, req)
    html = client.get("/automazioni/modelli/personale.a/").content.decode()
    assert "«Data della scadenza», «Importo della scadenza», «Giorni di ritardo» si riempiono solo con" in html
    fattura = catalogo.domini()["fattura"]
    assert "scadenza" not in catalogo.campi(fattura, "fattura.emessa") and "scadenza" in catalogo.campi(fattura, "fattura.scaduta")
    campi = {c["nome"]: c["eventi"] for c in _dati_costruttore(req)["domini"]["fattura"]["campi"]}
    assert set(campi["giorni_ritardo"]) == {"fattura.scaduta", "fattura.in_scadenza"} and campi["documento"] == []


# ---------- 6. una regola salvata in un altro processo vale entro pochi secondi

def test_una_regola_salvata_in_un_altro_processo_vale_entro_pochi_secondi(scena, monkeypatch):
    azienda, _ = scena
    monkeypatch.setattr(motore, "_attivi", {})
    assert motore._codici_attivi(azienda.pk) == set()
    # come se la salvasse un altro worker: qui non arriva il segnale che svuota la cache
    Regola.objects.bulk_create([Regola(azienda=azienda, nome="Altrove", evento="ticket.creato", attiva=True,
                                       azioni=[{"tipo": "nota", "testo": "x"}], salvata_da=_autore())])
    assert motore._codici_attivi(azienda.pk) == set()
    adesso = motore.monotonic()
    monkeypatch.setattr(motore, "monotonic", lambda: adesso + 10)
    assert motore._codici_attivi(azienda.pk) == {"ticket.creato"}


# ---------- 7. un record che dà errore non annulla il giro delle regole a tempo

def test_un_record_che_da_errore_non_annulla_il_giro(scena, monkeypatch):
    azienda, cliente = scena
    _modello(azienda)
    buona, rotta = _scaduta(azienda, cliente), _scaduta(azienda, cliente)
    fattura = catalogo.domini()["fattura"]
    valori = fattura.valori
    monkeypatch.setattr(fattura, "valori", lambda f: 1 / 0 if f.pk == rotta.pk else valori(f))
    regola = _regola(azienda, "fattura.scaduta", [{"tipo": "email", "a": "cliente", "modello": "personale.a"}], giorni=7)
    giorno = timezone.localtime().replace(hour=9)
    monkeypatch.setattr(motore.timezone, "localtime", lambda *a: giorno)
    prima = len(mail.outbox)
    motore.controlla_tempo()
    motore.controlla_tempo()                            # il giro dopo non rimanda l'email a chi l'ha già avuta
    assert len(mail.outbox) == prima + 1
    assert regola.esecuzioni.get(object_id=buona.pk).esito == Esecuzione.FATTA
    errore = regola.esecuzioni.get(object_id=rotta.pk)
    assert errore.esito == Esecuzione.ERRORE and errore.dettaglio[0]["testo"].startswith("Errore: ")


# ---------- 9. «Nuova regola» e «Regole pronte» con i permessi che servono

def test_nuova_regola_e_regole_pronte_con_i_permessi_che_servono(client, scena):
    azienda, _ = scena
    casi = [("cambia", ["view_regola", "change_regola"], False, False),
            ("crea", ["view_regola", "add_regola"], False, True),
            ("tutto", ["view_regola", "add_regola", "change_regola"], True, True)]
    for nome, codici, nuova, pronte in casi:
        gruppo = Group.objects.create(name=f"Regole: {nome}")
        gruppo.permissions.set(Permission.objects.filter(content_type__app_label="automazioni", codename__in=codici))
        client.force_login(_persona(nome, azienda, gruppo.name, "Helpdesk / Operatore"))
        html = client.get("/automazioni/").content.decode()
        assert ('href="/automazioni/nuova/"' in html) == nuova, nome
        assert ("Usa questa" in html) == pronte, nome


# ---------- 10. «Usa questa» riusa i modelli della regola pronta

def test_usa_questa_riusa_i_modelli_della_regola_pronta(client, superuser, scena):
    azienda, _ = scena
    for _ in range(2):
        assert client.post("/automazioni/pronte/sollecito/").status_code == 302
    assert ModelloEmail.objects.filter(azienda=azienda, nome="Sollecito gentile").count() == 1
    assert len({r.azioni[0]["modello"] for r in Regola.objects.all()}) == 1
    # creato da una «Usa questa» di prima, con il codice a caso (e poi cambiato dall'azienda): si riusa quello
    vecchio = ModelloEmail.objects.create(azienda=azienda, codice="personale.0123456789ab", nome="Sollecito deciso",
                                          dominio="fattura", oggetto="Mio", corpo="Mio {{ documento }}")
    assert client.post("/automazioni/pronte/sollecito_deciso/").status_code == 302
    assert Regola.objects.get(nome="Secondo sollecito dopo 30 giorni").azioni[0]["modello"] == vecchio.codice
    assert ModelloEmail.objects.filter(azienda=azienda, nome="Sollecito deciso").count() == 1


# ---------- 11. plurale di «accese»

def test_una_regola_accesa(client, superuser, scena):
    azienda, _ = scena
    _regola(azienda, "ticket.creato", [{"tipo": "nota", "testo": "x"}])
    _regola(azienda, "ticket.chiuso", [{"tipo": "nota", "testo": "x"}], attiva=False)
    assert "1 regola accesa su 2" in client.get("/automazioni/").content.decode()


# ---------- 12 e nuovi 3. tipi tecnici e doppioni fuori dal «Quando», le regole già salvate funzionano

def test_i_tipi_tecnici_e_i_doppioni_non_sono_nel_quando(superuser, scena):
    from assistenza.models import Contratto, PoliticaSLA
    from documenti.models import QuotaUtente
    azienda, cliente = scena
    req = _richiesta(superuser, azienda)
    dati = _dati_costruttore(req)
    eventi = _eventi(dati)
    assert not {"v_connettori_consegnawebhook.creato", "v_documenti_quotautente.creato", "v_assistenza_contratto.creato"} & eventi
    assert {"contratto.in_scadenza", "v_contatti_contatto.creato"} <= eventi
    assert "Contratti" not in [g["nome"] for g in dati["gruppi"]]
    nota = json.dumps([{"tipo": "nota", "testo": "x"}])
    with pytest.raises(ValidationError, match="Scegli quando"):
        controlli.pulisci({"nome": "X", "evento": "v_documenti_quotautente.creato", "azioni": nota}, req)
    # una regola salvata prima su un tipo nascosto si cambia ancora e continua a funzionare
    assert controlli.pulisci({"nome": "X", "evento": "v_documenti_quotautente.creato", "azioni": nota}, req,
                             prima="v_documenti_quotautente.creato")
    assert "v_documenti_quotautente.creato" in _eventi(_dati_costruttore(req, tieni="v_documenti_quotautente.creato"))
    quota = _regola(azienda, "v_documenti_quotautente.creato", [{"tipo": "nota", "testo": "Quota"}])
    contratti = _regola(azienda, "v_assistenza_contratto.creato", [{"tipo": "nota", "testo": "Contratto"}])
    QuotaUtente.objects.create(azienda=azienda, utente=superuser, quota_mb=100)
    Contratto.objects.create(azienda=azienda, nome="Premium", cliente=cliente, politica=PoliticaSLA.objects.create(nome="Base"))
    assert quota.esecuzioni.get().esito == Esecuzione.FATTA and contratti.esecuzioni.get().esito == Esecuzione.FATTA
    for etichetta in catalogo.TECNICI:                  # l'elenco non ha nomi sbagliati
        assert any(d.modello.lower() == etichetta and d.nascosto for d in catalogo.domini().values()), etichetta


# ---------- 13. un ticket riaperto e un preventivo rimandato ripartono

def test_un_ticket_riaperto_riparte(scena):
    azienda, _ = scena
    t = Ticket.objects.create(azienda=azienda, oggetto="Stampa ferma")
    Ticket.objects.filter(pk=t.pk).update(creato=timezone.now() - datetime.timedelta(days=10))
    regola = _regola(azienda, "ticket.aperto_da", [{"tipo": "nota", "testo": "Ancora aperto"}], giorni=5)
    [(record, chiave, extra)] = motore.in_attesa(regola)
    assert chiave == "aperto"
    motore.applica(regola, record, chiave, extra)
    assert motore.in_attesa(regola) == []
    t.refresh_from_db()
    t.fase = FaseTicket.objects.filter(chiusa=True).first()
    t.save()
    t.fase = FaseTicket.objects.filter(chiusa=False).first()
    t.save()
    assert motore.in_attesa(regola) == []                     # riaperto adesso: i giorni ripartono da qui
    quando = timezone.now() - datetime.timedelta(days=6)
    Ticket.objects.filter(pk=t.pk).update(riaperto_il=quando)
    [(record, chiave, extra)] = motore.in_attesa(regola)
    assert chiave == catalogo.chiave_aperto(Ticket.objects.get(pk=t.pk).riaperto_il) != "aperto"


def test_un_preventivo_rimandato_con_una_data_nuova_riparte(scena):
    azienda, cliente = scena
    o = OrdineVendita.objects.create(azienda=azienda, cliente=cliente, stato=OrdineVendita.INVIATO,
                                     data=OGGI - datetime.timedelta(days=10))
    regola = _regola(azienda, "ordine.senza_risposta", [{"tipo": "nota", "testo": "Richiamare"}], giorni=7)
    [(record, chiave, extra)] = motore.in_attesa(regola)
    assert chiave == f"r{o.data:%Y%m%d}"
    motore.applica(regola, record, chiave, extra)
    assert motore.in_attesa(regola) == []
    OrdineVendita.objects.filter(pk=o.pk).update(data=OGGI - datetime.timedelta(days=8))
    assert len(motore.in_attesa(regola)) == 1


def test_la_migrazione_da_alle_esecuzioni_di_prima_la_chiave_nuova(scena):
    azienda, cliente = scena
    migrazione = importlib.import_module("automazioni.migrations.0003_chiavi_che_ripartono")
    o = OrdineVendita.objects.create(azienda=azienda, cliente=cliente, stato=OrdineVendita.INVIATO,
                                     data=OGGI - datetime.timedelta(days=10))
    preventivo = _regola(azienda, "ordine.senza_risposta", [{"tipo": "nota", "testo": "Richiamare"}], giorni=7)
    Esecuzione.objects.create(regola=preventivo, content_type=ct_di(o), object_id=o.pk, nome_record=str(o), chiave="risposta")
    aperti = _regola(azienda, "ticket.aperto_da", [{"tipo": "nota", "testo": "Ancora aperto"}], giorni=5)
    adesso = timezone.now()
    mai, dopo, prima = (Ticket.objects.create(azienda=azienda, oggetto=n) for n in ("Mai riaperto", "Riaperto", "Riaperto dopo"))
    Ticket.objects.filter(pk=dopo.pk).update(riaperto_il=adesso - datetime.timedelta(days=3))     # la riga è venuta dopo
    Ticket.objects.filter(pk=prima.pk).update(riaperto_il=adesso - datetime.timedelta(days=1))    # la riga è venuta prima
    for t in (mai, dopo, prima):
        Esecuzione.objects.create(regola=aperti, content_type=ct_di(t), object_id=t.pk, nome_record=str(t), chiave="aperto")
    Esecuzione.objects.filter(object_id=prima.pk, regola=aperti).update(creata=adesso - datetime.timedelta(days=2))
    migrazione.chiavi_nuove(apps, None)
    assert preventivo.esecuzioni.get().chiave == f"r{o.data:%Y%m%d}"
    chiavi = dict(aperti.esecuzioni.values_list("object_id", "chiave"))
    assert chiavi[mai.pk] == "aperto" and chiavi[prima.pk] == "aperto"
    assert chiavi[dopo.pk] == catalogo.chiave_aperto(Ticket.objects.get(pk=dopo.pk).riaperto_il)


# ---------- nuovi 2. nello Storico nome e link solo dei record che si vedono

def test_storico_ultime_esecuzioni_e_attese_nascondono_i_record_che_non_vedi(client, scena):
    azienda, _ = scena
    regola = _regola(azienda, "ticket.creato", [{"tipo": "nota", "testo": "Nota su {{ oggetto_ticket }}"}])
    Ticket.objects.create(azienda=azienda, oggetto="Server giù")
    vecchio = Ticket.objects.create(azienda=azienda, oggetto="Rete lenta")
    Ticket.objects.filter(pk=vecchio.pk).update(creato=timezone.now() - datetime.timedelta(days=10))
    aperti = _regola(azienda, "ticket.aperto_da", [{"tipo": "nota", "testo": "Ancora aperto"}], giorni=5, attiva=False)
    client.force_login(_persona("senza", azienda, "Automazioni / Responsabile"))                  # niente Helpdesk
    for url in ("/automazioni/storico/", f"/automazioni/{regola.pk}/", f"/automazioni/{aperti.pk}/"):
        html = client.get(url).content.decode()
        assert "Server giù" not in html and "Rete lenta" not in html and "un record che non puoi vedere" in html, url
        assert "/helpdesk/" not in html, url
    assert "Riprova" not in client.get("/automazioni/storico/").content.decode()
    client.force_login(_persona("operatore", azienda, "Automazioni / Responsabile", "Helpdesk / Operatore"))
    html = client.get("/automazioni/storico/").content.decode()
    assert "Nota su Server giù" in html and "un record che non puoi vedere" not in html
    assert "Rete lenta" in client.get(f"/automazioni/{aperti.pk}/").content.decode()


# ---------- nuovi 4. «Premi un bottone» senza i pulsanti che chiedono un testo

def test_premi_un_bottone_non_offre_i_pulsanti_che_chiedono_un_testo(superuser, scena):
    azienda, _ = scena
    req = _richiesta(superuser, azienda)
    note = catalogo.domini()["v_spese_notaspese"]
    assert "rifiuta" in dict(catalogo.bottoni(note))                # nella scheda c'è, con la richiesta del motivo
    offerti = dict(permessi.bottoni(note, req))
    assert "rifiuta" not in offerti and "approva" in offerti
    assert "rifiuta" not in {b["nome"] for b in _dati_costruttore(req)["domini"]["v_spese_notaspese"]["bottoni"]}
    with pytest.raises(ValidationError, match="bottone"):
        controlli.pulisci({"nome": "X", "evento": "v_spese_notaspese.creato",
                           "azioni": json.dumps([{"tipo": "bottone", "bottone": "rifiuta"}])}, req)
