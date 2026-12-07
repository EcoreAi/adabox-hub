"""Chi può che cosa con le regole: «Lavoro» legge, «Responsabile» scrive; chi scrive sceglie solo tra i tipi di record
che vede; alla esecuzione le azioni sui record usano i permessi di chi ha salvato la regola per ultimo."""
import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from django.apps import apps
from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import ValidationError
from django.core.management import call_command

import crm
import fiscale
import helpdesk
import prodotti
from automazioni import catalogo, motore, regole as controlli
from automazioni.models import Esecuzione, Regola
from automazioni.pagine import _dati_costruttore
from contatti.models import Contatto
from core import ruoli
from core.generici import ct_di
from core.models import Azienda, PermessoCampo, Ruolo
from core.registry import modules
from core.registry.groups import crea_gruppi
from helpdesk.models import Ticket


@pytest.fixture
def azienda(db):
    for app in (fiscale, prodotti, helpdesk, crm):
        percorso = Path(app.__file__).parent / "data" / "iniziali.json"
        if percorso.exists():
            call_command("loaddata", str(percorso), verbosity=0)
    return Azienda.objects.get(pk=1)


def _manifest(slug):
    return modules.manifests_attivi()[slug]


def _persona(username, azienda, *gruppi, ruolo=None):
    """Un utente dell'azienda con i gruppi dei moduli (creati dal manifest, come all'installazione)."""
    for slug in {g.split(" / ")[0].lower() for g in gruppi if " / " in g}:
        crea_gruppi(_manifest(slug))
    u = User.objects.create_user(username, f"{username}@x.it", "x", first_name=username.capitalize(), last_name="Rossi")
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.ruolo = ruolo
    u.profilo.save()
    u.groups.add(*Group.objects.filter(name__in=gruppi))
    return User.objects.get(pk=u.pk)                        # senza la cache dei permessi


def _richiesta(utente, azienda):
    return SimpleNamespace(user=utente, azienda=azienda)


def _testi(esecuzione):
    return " · ".join(p["testo"] for p in esecuzione.dettaglio)


def _regola(azienda, evento, azioni, salvata_da, **altri):
    return Regola.objects.create(azienda=azienda, nome="R", evento=evento, azioni=azioni, attiva=altri.pop("attiva", True),
                                 creata_da=altri.pop("creata_da", salvata_da), salvata_da=salvata_da, **altri)


def _codice_di(etichetta_modello):
    return next(c for c, d in catalogo.domini().items() if d.modello.lower() == etichetta_modello)


def _fattura_emessa(azienda, giorni=10):
    import datetime
    from decimal import Decimal

    from django.utils import timezone

    from fatturazione import operazioni
    from fatturazione.models import Fattura, RigaFattura
    from fiscale.models import AliquotaIva, TerminePagamento
    cliente = Contatto.objects.create(azienda=azienda, nome="Bianchi Srl", cliente=True, partita_iva="01114601006",
                                      email="amm@bianchi.it")
    termine, _ = TerminePagamento.objects.get_or_create(nome="Prova a vista", defaults={"rate": [{"giorni": 0, "percentuale": 100}]})
    f = Fattura.objects.create(azienda=azienda, cliente=cliente, termine_pagamento=termine,
                               data=timezone.localdate() - datetime.timedelta(days=giorni))
    RigaFattura.objects.create(fattura=f, descrizione="Lavoro", prezzo=Decimal(100), aliquota=AliquotaIva.objects.get(codice="22"))
    f.ricalcola()
    return operazioni.emetti(f)


# ---------- livelli: «Lavoro» legge, «Responsabile» scrive

def test_il_livello_lavoro_riceve_il_gruppo_di_sola_lettura(db):
    m = _manifest("automazioni")
    crea_gruppi(m)
    assert ruoli.gruppi_per_livello(m, ruoli.LAVORO) == {"Automazioni / Utente"}
    assert ruoli.gruppi_per_livello(m, ruoli.RESPONSABILE) == {"Automazioni / Utente", "Automazioni / Responsabile"}
    assert ruoli.livello_dai_gruppi({"Automazioni / Responsabile"}, m) == ruoli.RESPONSABILE
    codici = {p.codename for p in Permission.objects.filter(group__name="Automazioni / Utente")}
    assert codici == {"view_regola", "view_esecuzione", "view_modelloemail"}
    assert ruoli.viste_di_lettura(m) == {"automazioni.view_regola", "automazioni.view_esecuzione", "core.view_modelloemail"}


def test_dopo_l_aggiornamento_chi_ha_lavoro_non_scrive_piu_regole(client, azienda):
    """Prima il livello «Lavoro» riceveva «Automazioni / Responsabile», l'unico gruppo del modulo: l'aggiornamento
    (crea_gruppi, gruppi_del_kernel e applica_a_tutti, come `modulo aggiorna`) lo porta al gruppo di sola lettura."""
    m = _manifest("automazioni")
    lavoro = Ruolo.objects.create(nome="Impiegato", livello_base="lavoro")
    capo = Ruolo.objects.create(nome="Capo", livello_base="responsabile")
    sara = _persona("sara", azienda, "Automazioni / Responsabile", ruolo=lavoro)       # com'era prima
    bruno = _persona("bruno", azienda, ruolo=capo)
    crea_gruppi(m)
    ruoli.gruppi_del_kernel(m)
    ruoli.applica_a_tutti()
    assert set(sara.groups.values_list("name", flat=True)) >= {"Automazioni / Utente"}
    assert not sara.groups.filter(name="Automazioni / Responsabile").exists()
    assert bruno.groups.filter(name="Automazioni / Responsabile").exists()
    sara = User.objects.get(pk=sara.pk)
    assert sara.has_perm("automazioni.view_regola") and sara.has_perm("core.view_modelloemail")
    assert not any(sara.has_perm(f"automazioni.{p}_regola") for p in ("add", "change", "delete"))
    assert not any(sara.has_perm(f"core.{p}_modelloemail") for p in ("add", "change", "delete"))
    regola = _regola(azienda, "ticket.creato", [{"tipo": "nota", "testo": "x"}], bruno)
    client.force_login(sara)
    assert client.get("/automazioni/").status_code == 200
    assert client.get("/automazioni/storico/").status_code == 200
    assert client.get(f"/automazioni/{regola.pk}/").status_code == 200
    assert client.get("/automazioni/nuova/").status_code == 403
    assert client.post(f"/automazioni/{regola.pk}/modifica/", {"nome": "Mia"}).status_code == 403
    assert client.post(f"/automazioni/{regola.pk}/elimina/").status_code == 403
    assert client.post("/automazioni/modelli/helpdesk.valutazione/", {"oggetto": "V", "corpo": "{{ link }}"}).status_code == 403
    assert Regola.objects.filter(pk=regola.pk).exists()


# ---------- tipi di record: solo quelli che chi scrive vede

def test_il_costruttore_offre_solo_i_tipi_che_chi_scrive_vede(client, azienda):
    resp = _persona("resp", azienda, "Automazioni / Responsabile", "Helpdesk / Operatore")
    req = _richiesta(resp, azienda)
    dati = _dati_costruttore(req)
    contratto_lavoro = _codice_di("personale.contrattolavoro")
    assert "ticket" in dati["domini"] and "fattura" not in dati["domini"] and contratto_lavoro not in dati["domini"]
    eventi = {e["codice"] for g in dati["gruppi"] for e in g["eventi"]}
    assert "ticket.creato" in eventi and "fattura.emessa" not in eventi and f"{contratto_lavoro}.modificato" not in eventi
    client.force_login(resp)
    base = {"nome": "Mia", "giorni": "", "condizioni": "[]"}
    r = client.post("/automazioni/nuova/", {**base, "evento": f"{contratto_lavoro}.modificato",
                                            "azioni": json.dumps([{"tipo": "campo", "campo": "retribuzione_annua", "valore": "1"}])})
    assert r.status_code == 200 and "sono record che non vedi" in r.content.decode() and not Regola.objects.exists()
    r = client.post("/automazioni/nuova/", {**base, "evento": "ticket.creato", "azioni": json.dumps([{"tipo": "nota", "testo": "x"}])})
    assert r.status_code == 302 and Regola.objects.get().salvata_da == resp
    assert {v["codice"] for v in client.get("/automazioni/").context["ricette"]} == {"sla", "urgente"}
    assert client.post("/automazioni/pronte/sollecito/").status_code == 404 and Regola.objects.count() == 1


def test_una_regola_su_record_che_non_vedi_non_si_modifica(client, azienda):
    root = User.objects.create_superuser("root", "root@x.it", "x")
    resp = _persona("resp", azienda, "Automazioni / Responsabile", "Helpdesk / Operatore")
    regola = _regola(azienda, "fattura.emessa", [{"tipo": "nota", "testo": "x"}], root, attiva=False)
    client.force_login(resp)
    assert client.get(f"/automazioni/{regola.pk}/modifica/").status_code == 302
    client.post(f"/automazioni/{regola.pk}/modifica/", {"nome": "Mia", "evento": "ticket.creato", "giorni": "", "condizioni": "[]",
                                                        "azioni": json.dumps([{"tipo": "nota", "testo": "y"}])})
    regola.refresh_from_db()
    assert regola.evento == "fattura.emessa" and regola.salvata_da == root


def test_una_regola_su_record_che_non_vedi_non_si_accende_ne_si_prova_ne_si_riprova(client, azienda):
    """Accenderla o riprovarla farebbe agire la regola su record che chi chiede non vede; «Prova» ne mostrerebbe i dati."""
    root = User.objects.create_superuser("root", "root@x.it", "x")
    resp = _persona("resp", azienda, "Automazioni / Responsabile", "Helpdesk / Operatore")
    regola = _regola(azienda, "fattura.scaduta", [{"tipo": "nota", "testo": "x"}], root, attiva=False, giorni=7)
    f = _fattura_emessa(azienda)
    client.force_login(resp)
    assert "record che non vedi" in client.get(f"/automazioni/{regola.pk}/prova/").content.decode()
    client.post(f"/automazioni/{regola.pk}/attiva/", {"esistenti": "si"})
    regola.refresh_from_db()
    assert not regola.attiva
    record, chiave, extra = motore.in_attesa(regola)[0]
    Esecuzione.objects.create(regola=regola, content_type=ct_di(f), object_id=f.pk, nome_record=str(f), chiave=chiave,
                              esito=Esecuzione.SALTATA)
    client.post(f"/automazioni/storico/{regola.esecuzioni.get().pk}/riprova/")
    assert regola.esecuzioni.get().esito == Esecuzione.SALTATA and not regola.esecuzioni.get().dettaglio
    client.post(f"/automazioni/{regola.pk}/disattiva/")                        # spegnerla sì
    assert client.get(f"/automazioni/{regola.pk}/").status_code == 200


@pytest.mark.parametrize("tipo", ["email", "attivita", "nota", "assegna", "campo"])
def test_le_azioni_saltano_se_chi_ha_salvato_non_vede_il_record(azienda, tipo):
    """Una regola salvata quando la persona vedeva i ticket, o scritta prima della correzione: se oggi non li vede,
    l'azione non agisce e lo Storico dice perché."""
    from django.core import mail

    from core.models import AttivitaPianificata, Messaggio, ModelloEmail, TipoAttivita
    senza = _persona("senza", azienda, "Automazioni / Responsabile")                  # niente Helpdesk
    ModelloEmail.objects.create(azienda=azienda, codice="personale.t", nome="T", dominio="ticket", oggetto="O {{ numero }}",
                                corpo="C")
    azioni = {"email": {"tipo": "email", "a": "indirizzo", "indirizzo": "fuori@esempio.it", "modello": "personale.t"},
              "attivita": {"tipo": "attivita", "a": "utente", "utente": senza.pk, "testo": "Guarda {{ numero }}",
                           "tipo_attivita": TipoAttivita.objects.first().pk, "giorni": 0},
              "nota": {"tipo": "nota", "testo": "Nota"},
              "assegna": {"tipo": "assegna", "utente": senza.pk},
              "campo": {"tipo": "campo", "campo": "priorita", "valore": "urgente"}}[tipo]
    regola = _regola(azienda, "ticket.creato", [azioni], senza)
    t = Ticket.objects.create(azienda=azienda, oggetto="Stampa ferma")
    esecuzione = regola.esecuzioni.get()
    t.refresh_from_db()
    assert esecuzione.esito == Esecuzione.SALTATA, _testi(esecuzione)
    assert "Senza Rossi, che ha salvato la regola per ultimo, non può vedere questo record" in _testi(esecuzione)
    assert t.priorita != "urgente" and t.assegnatario is None and not AttivitaPianificata.objects.filter(object_id=t.pk).exists()
    assert not [m for m in mail.outbox if "fuori@esempio.it" in m.to]
    assert not Messaggio.objects.filter(object_id=t.pk, corpo="Nota").exists()


def test_il_webhook_salta_se_chi_ha_salvato_non_vede_il_record(azienda, monkeypatch):
    """Il webhook manda fuori i dati del record: come le altre azioni, solo se chi ha salvato la regola lo vede."""
    import httpx2 as httpx

    from core import rete
    arrivate = []
    monkeypatch.setattr(motore, "HTTP", httpx.Client(transport=httpx.MockTransport(
        lambda r: arrivate.append(r) or httpx.Response(200))))
    monkeypatch.setattr(rete.socket, "getaddrinfo", lambda h, p, **k: [(2, 1, 6, "", ("93.184.216.34", p))])
    senza = _persona("senza", azienda, "Automazioni / Responsabile")                  # niente Helpdesk
    regola = _regola(azienda, "ticket.creato",
                     [{"tipo": "webhook", "url": "https://gestionale.example.com/hook", "segreto": ""}], senza)
    Ticket.objects.create(azienda=azienda, oggetto="Stampa ferma")
    esecuzione = regola.esecuzioni.get()
    assert esecuzione.esito == Esecuzione.SALTATA, _testi(esecuzione)
    assert "Senza Rossi, che ha salvato la regola per ultimo, non può vedere questo record" in _testi(esecuzione)
    assert not arrivate


def test_le_azioni_saltano_se_chi_ha_salvato_non_e_piu_attivo(azienda):
    resp = _persona("resp", azienda, "Automazioni / Responsabile", "Helpdesk / Operatore")
    regola = _regola(azienda, "ticket.creato", [{"tipo": "nota", "testo": "Nota"}], resp)
    Ticket.objects.create(azienda=azienda, oggetto="Uno")
    assert regola.esecuzioni.get().esito == Esecuzione.FATTA
    resp.is_active = False
    resp.save()
    Ticket.objects.create(azienda=azienda, oggetto="Due")
    ultima = regola.esecuzioni.first()
    assert ultima.esito == Esecuzione.SALTATA and "non è più attivo" in _testi(ultima)


def test_assegna_e_campo_vogliono_poter_modificare(azienda):
    """Chi vede i ticket ma non li modifica: la nota sì, l'assegnazione e il campo no."""
    helpdesk_vede = Group.objects.create(name="Solo vedere i ticket")
    helpdesk_vede.permissions.set(Permission.objects.filter(content_type__app_label="helpdesk", codename="view_ticket"))
    lettore = _persona("lettore", azienda, "Automazioni / Responsabile", "Solo vedere i ticket")
    regola = _regola(azienda, "ticket.creato", [{"tipo": "nota", "testo": "Nota"}, {"tipo": "assegna", "utente": lettore.pk},
                                                {"tipo": "campo", "campo": "priorita", "valore": "urgente"}], lettore)
    t = Ticket.objects.create(azienda=azienda, oggetto="Uno")
    e = regola.esecuzioni.get()
    assert [p["esito"] for p in e.dettaglio] == ["fatta", "saltata", "saltata"], _testi(e)
    assert "non può modificare questo record" in e.dettaglio[1]["testo"]
    t.refresh_from_db()
    assert t.assegnatario is None and t.priorita != "urgente"
    with pytest.raises(ValidationError, match="Non puoi assegnare"):
        controlli.pulisci({"nome": "X", "evento": "ticket.creato", "azioni": json.dumps([{"tipo": "assegna", "utente": lettore.pk}])},
                          _richiesta(lettore, azienda))
    with pytest.raises(ValidationError, match="campo"):
        controlli.pulisci({"nome": "X", "evento": "ticket.creato",
                           "azioni": json.dumps([{"tipo": "campo", "campo": "priorita", "valore": "urgente"}])},
                          _richiesta(lettore, azienda))


# ---------- cambia un campo: mai lo stato, mai un record bloccato

def test_cambia_un_campo_non_offre_lo_stato_ne_i_campi_in_sola_lettura():
    for codice in ("opportunita", "attivita", "v_magazzino_reso"):
        assert "stato" not in [m[0] for m in catalogo.modificabili(catalogo.domini()[codice])], codice
    sprint = catalogo.domini()[_codice_di("progetti.sprint")]
    vista = catalogo.vista_di(sprint)
    assert not {m[0] for m in catalogo.modificabili(sprint)} & set(vista.readonly_fields)
    movimento = catalogo.domini()[_codice_di("magazzino.movimento")]
    assert "tipo" not in [m[0] for m in catalogo.modificabili(movimento)]          # non è nel form della vista


def test_lo_stato_non_si_accetta_e_non_si_scrive(azienda):
    from crm.models import Opportunita
    root = User.objects.create_superuser("root", "root@x.it", "x")
    with pytest.raises(ValidationError, match="campo"):
        controlli.pulisci({"nome": "X", "evento": "opportunita.creata",
                           "azioni": json.dumps([{"tipo": "campo", "campo": "stato", "valore": "vinta"}])}, _richiesta(root, azienda))
    regola = _regola(azienda, "opportunita.creata", [{"tipo": "campo", "campo": "stato", "valore": "vinta"}], root)  # salvata prima
    o = Opportunita.objects.create(azienda=azienda, titolo="Sito")
    o.refresh_from_db()
    e = regola.esecuzioni.get()
    assert o.stato == Opportunita.APERTA and e.esito == Esecuzione.SALTATA and "non si può più cambiare" in _testi(e)


def test_cambia_un_campo_non_scrive_su_una_fattura_emessa(azienda):
    root = User.objects.create_superuser("root", "root@x.it", "x")
    regola = _regola(azienda, "fattura.emessa", [{"tipo": "campo", "campo": "causale", "valore": "Cambiata"}], root)
    f = _fattura_emessa(azienda)
    f.refresh_from_db()
    e = regola.esecuzioni.get()
    assert f.causale != "Cambiata" and e.esito == Esecuzione.SALTATA
    assert "non si modifica più dalla sua scheda" in _testi(e)


def test_cambia_un_campo_rispetta_i_campi_in_sola_lettura_del_ruolo(azienda):
    ruolo = Ruolo.objects.create(nome="Operatore senza priorità", livello_base="lavoro")
    resp = _persona("resp", azienda, "Automazioni / Responsabile", "Helpdesk / Operatore", ruolo=ruolo)
    PermessoCampo.objects.create(vista="helpdesk.ticket", campo="priorita", ruolo=ruolo, livello=PermessoCampo.SOLA_LETTURA)
    assert "priorita" not in [m["nome"] for m in _dati_costruttore(_richiesta(resp, azienda))["domini"]["ticket"]["modificabili"]]
    regola = _regola(azienda, "ticket.creato", [{"tipo": "campo", "campo": "priorita", "valore": "urgente"}], resp)
    t = Ticket.objects.create(azienda=azienda, oggetto="Uno")
    t.refresh_from_db()
    e = regola.esecuzioni.get()
    assert t.priorita != "urgente" and e.esito == Esecuzione.SALTATA and "in sola lettura" in _testi(e)


# ---------- premi un bottone: chi ha salvato per ultimo, pulsanti ammessi nello stato

def test_il_bottone_usa_chi_ha_salvato_la_regola_per_ultimo(client, azienda):
    """Una regola scritta da un amministratore e poi salvata da un altro gira con i permessi di quest'ultimo."""
    root = User.objects.create_superuser("root", "root@x.it", "x")
    vede = Group.objects.create(name="Vede e cambia i ticket")
    vede.permissions.set(Permission.objects.filter(content_type__app_label="helpdesk",
                                                   codename__in=["view_ticket", "change_ticket"]))
    resp = _persona("resp", azienda, "Automazioni / Responsabile", "Vede e cambia i ticket")
    client.force_login(root)
    dati = {"nome": "Prendi", "evento": "ticket.creato", "giorni": "", "condizioni": "[]",
            "azioni": json.dumps([{"tipo": "bottone", "bottone": "prendi_in_carico"}])}
    assert client.post("/automazioni/nuova/", dati).status_code == 302
    regola = Regola.objects.get()
    assert regola.creata_da == root == regola.salvata_da
    client.force_login(resp)
    assert client.post(f"/automazioni/{regola.pk}/modifica/", {**dati, "nome": "Prendi in carico"}).status_code == 302
    regola.refresh_from_db()
    assert regola.creata_da == root and regola.salvata_da == resp
    regola.attiva = True
    regola.save()
    # da qui il ruolo perde il permesso del pulsante: la regola non gira più con quelli dell'amministratore
    vede.permissions.set(Permission.objects.filter(content_type__app_label="helpdesk", codename="view_ticket"))
    t = Ticket.objects.create(azienda=azienda, oggetto="Uno")
    t.refresh_from_db()
    e = regola.esecuzioni.get()
    assert t.assegnatario is None and e.esito == Esecuzione.SALTATA, _testi(e)
    assert "Resp Rossi, che ha salvato la regola per ultimo, non ha il permesso di «Prendi in carico»" in _testi(e)


def test_il_bottone_non_offerto_non_si_salva(client, azienda):
    vede = Group.objects.create(name="Vede i ticket")
    vede.permissions.set(Permission.objects.filter(content_type__app_label="helpdesk", codename="view_ticket"))
    lettore = _persona("lettore", azienda, "Automazioni / Responsabile", "Vede i ticket")
    assert _dati_costruttore(_richiesta(lettore, azienda))["domini"]["ticket"]["bottoni"] == []
    with pytest.raises(ValidationError, match="bottone"):
        controlli.pulisci({"nome": "X", "evento": "ticket.creato", "azioni": json.dumps([{"tipo": "bottone", "bottone": "risolvi"}])},
                          _richiesta(lettore, azienda))


def test_il_bottone_solo_se_la_scheda_lo_offre_in_quello_stato(azienda):
    """«Emetti» su una fattura già emessa non c'è più; «Invia per email», che la scheda di una fattura emessa offre,
    si preme anche se la fattura non si modifica più."""
    from django.core import mail
    root = User.objects.create_superuser("root", "root@x.it", "x")
    regola = _regola(azienda, "fattura.scaduta", [{"tipo": "bottone", "bottone": "emetti"}, {"tipo": "bottone", "bottone": "invia"}],
                     root, giorni=7)
    f = _fattura_emessa(azienda)
    record, chiave, extra = motore.in_attesa(regola)[0]
    assert record == f
    e = motore.applica(regola, record, chiave, extra)
    assert [p["esito"] for p in e.dettaglio] == ["saltata", "fatta"], _testi(e)
    assert "«Emetti» non si può premere su questo record adesso" in _testi(e)
    assert any("amm@bianchi.it" in m.to for m in mail.outbox)


# ---------- chi ha salvato per ultimo: le regole di prima partono da chi le ha create

def test_la_migrazione_parte_da_chi_ha_creato_la_regola(azienda):
    root = User.objects.create_superuser("root", "root@x.it", "x")
    vecchia = Regola.objects.create(azienda=azienda, nome="Vecchia", evento="ticket.creato", azioni=[], creata_da=root)
    orfana = Regola.objects.create(azienda=azienda, nome="Orfana", evento="ticket.creato", azioni=[])
    migrazione = importlib.import_module("automazioni.migrations.0002_salvata_da")
    migrazione.da_chi_le_ha_create(apps, None)
    vecchia.refresh_from_db()
    orfana.refresh_from_db()
    assert vecchia.salvata_da == root and orfana.salvata_da is None
