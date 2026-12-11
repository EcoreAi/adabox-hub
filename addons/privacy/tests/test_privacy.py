"""LOC-07: consensi con storico, esportazione dei dati di un contatto, anonimizzazione che preserva i documenti fiscali,
regole di conservazione eseguite dal cron, richieste con scadenza a 30 giorni."""
import datetime
import json
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

import privacy
from contatti.models import Contatto, IndirizzoContatto
from core import chatter
from core.models import Azienda, EmailRicevuta, RegistroModifica
from privacy import servizi
from privacy.models import Anonimizzazione, Consenso, Finalita, RegolaConservazione, RichiestaInteressato


@pytest.fixture
def s(db, superuser):
    call_command("loaddata", str(Path(privacy.__file__).parent / "data" / "finalita.json"), verbosity=0)
    az = Azienda.objects.get(pk=1)
    mario = Contatto.objects.create(azienda=az, tipo="persona", nome="Mario Rossi", email="mario@rossi.it", telefono="333 111",
                                    codice_fiscale="RSSMRA80A01H501U", indirizzo="Via Roma 1", citta="Roma", note="cliente storico")
    IndirizzoContatto.objects.create(azienda=az, contatto=mario, tipo="consegna", indirizzo="Via Magazzino 2", citta="Roma")
    return {"az": az, "mario": mario, "news": Finalita.objects.get(pk=1), "io": superuser}


def test_consensi_con_storico(client, s):
    url = reverse("privacy:consenso", args=[s["mario"].pk])
    client.post(url, {"finalita": s["news"].pk, "dato": "1", "fonte": "modulo"})
    assert servizi.ha_consenso(s["mario"], s["news"])
    client.post(url, {"finalita": s["news"].pk, "dato": "0", "fonte": "email"})
    assert not servizi.ha_consenso(s["mario"], s["news"]) and Consenso.objects.count() == 2       # la prova resta
    html = client.get(f"/contatti/contatti/{s['mario'].pk}/").content.decode()
    assert "Comunicazioni commerciali e newsletter" in html and "Revocato il" in html and "Esporta i dati" in html
    assert "consenso" in chatter.messaggi_di(s["mario"]).first().corpo.lower()


def test_esportazione(client, s):
    servizi.registra(s["mario"], s["news"], True, "modulo", s["io"])
    r = client.post(reverse("privacy:esporta", args=[s["mario"].pk]))
    assert r.status_code == 200 and r["Content-Disposition"].endswith('.json"')
    dati = json.loads(r.content)
    assert dati["contatto"]["dati"]["email"] == "mario@rossi.it" and dati["consensi"][0]["dato"] is True
    assert any("Via Magazzino 2" in json.dumps(v) for v in dati["collegati"].values())


def test_anonimizzazione_completa_senza_documenti(client, s):
    mario = s["mario"]
    mario.telefono = "333 999"
    mario.save()                                           # una voce nel registro con i valori vecchi
    servizi.registra(mario, s["news"], True, "modulo", s["io"])
    chatter.scrivi(mario, s["io"], "Mario ha chiamato dal 333 111", tipo="nota")
    assert client.get(reverse("privacy:anonimizza", args=[mario.pk])).status_code == 200
    client.post(reverse("privacy:anonimizza", args=[mario.pk]), {"conferma": "no"})
    assert not Anonimizzazione.objects.exists()
    client.post(reverse("privacy:anonimizza", args=[mario.pk]), {"conferma": "anonimizza"})
    mario.refresh_from_db()
    assert mario.nome.startswith("Contatto anonimizzato") and not mario.email and not mario.codice_fiscale and not mario.attivo
    assert not mario.indirizzi.exists() and not servizi.ha_consenso(mario, s["news"])
    assert not Anonimizzazione.objects.get().parziale
    assert "333" not in json.dumps(list(RegistroModifica.objects.filter(object_id=mario.pk).values_list("modifiche", flat=True)))
    assert all("333 111" not in (m.corpo or "") for m in chatter.messaggi_di(mario))


def _fattura_emessa(s, contatto):
    """Un documento da conservare per legge: con lui l'anonimizzazione è in parte."""
    _servono("fatturazione")
    from fatturazione.models import Fattura
    return Fattura.objects.create(azienda=s["az"], cliente=contatto, numero=f"FT/{contatto.pk}", stato=Fattura.EMESSA)


def test_anonimizzazione_parziale_con_documenti_fiscali(s):
    _servono("fatturazione")
    from fatturazione.models import Fattura
    rossi = Contatto.objects.create(azienda=s["az"], nome="Rossi Srl", partita_iva="12345678903", email="info@rossi.it",
                                    telefono="06 1234", indirizzo="Via Fiscale 3", citta="Roma", cliente=True)
    _fattura_emessa(s, rossi)
    assert servizi.documenti_da_conservare(rossi) == {"fatture": 1}
    esito = servizi.anonimizza(rossi, s["io"])
    rossi.refresh_from_db()
    assert esito.parziale and rossi.nome == "Rossi Srl" and rossi.partita_iva == "12345678903" and rossi.indirizzo == "Via Fiscale 3"
    assert not rossi.email and not rossi.telefono and Fattura.objects.filter(cliente=rossi).exists()
    with pytest.raises(ValueError):
        servizi.anonimizza(rossi, s["io"])


def test_opportunita_perdono_email_e_nome_copiati(s):
    from django.apps import apps
    if not apps.is_installed("crm"):
        pytest.skip("crm non installato")
    from crm.models import FaseCrm, Opportunita
    fase = FaseCrm.objects.first() or FaseCrm.objects.create(nome="Nuova")
    o = Opportunita.objects.create(azienda=s["az"], titolo="Offerta", contatto=s["mario"], nome_contatto="Mario Rossi",
                                   email="mario@rossi.it", fase=fase)
    servizi.anonimizza(s["mario"], s["io"])
    o.refresh_from_db()
    assert o.email == "" and o.nome_contatto == "" and o.titolo == "Offerta"


def test_conservazione_dal_cron(s):
    vecchia = EmailRicevuta.objects.create(message_id="<a@x>", stato=EmailRicevuta.NON_ABBINATA)
    EmailRicevuta.objects.filter(pk=vecchia.pk).update(ricevuta=timezone.now() - datetime.timedelta(days=400))
    nuova = EmailRicevuta.objects.create(message_id="<b@x>", stato=EmailRicevuta.NON_ABBINATA)
    assert servizi.applica_conservazione() == 0                       # senza regole non si cancella niente
    RegolaConservazione.objects.create(chiave="core.email_ricevute", giorni=365)
    assert servizi.applica_conservazione() == 1
    assert list(EmailRicevuta.objects.all()) == [nuova]
    assert RegolaConservazione.objects.get().cancellati == 1


def test_le_regole_si_scelgono_solo_tra_i_dati_dichiarati(client, s):
    html = client.get("/privacy/conservazione/nuovo/").content.decode()
    assert "Email ricevute nella casella delle risposte" in html and "consigliati 365 giorni" in html
    client.post("/privacy/conservazione/nuovo/", {"chiave": "contatti.Contatto", "giorni": 1, "attiva": "on"})
    assert not RegolaConservazione.objects.exists()


def test_richiesta_con_scadenza(s):
    r = RichiestaInteressato.objects.create(azienda=s["az"], richiedente="Mario Rossi", tipo="cancellazione",
                                            ricevuta_il=datetime.date(2026, 11, 1), contatto=s["mario"])
    assert r.scadenza == datetime.date(2026, 12, 1)


def test_anonimizzazione_toglie_l_email_anche_dal_nome_utente_del_portale(s):
    """Il nome utente del portale era l'email della persona: restava nel database dopo l'anonimizzazione."""
    from django.apps import apps
    if not apps.is_installed("portale"):
        pytest.skip("portale non installato")
    from django.contrib.auth.models import User

    from core.generici import ct_di
    from portale.inviti import invita
    from portale.models import AccessoPortale, IdentitaEsterna
    accesso = invita(s["mario"], s["io"])
    utente = accesso.utente
    utente.set_password("la-sua-password")
    utente.save()
    IdentitaEsterna.objects.create(utente=utente, tipo="google", soggetto="g-1", email="mario@rossi.it")
    servizi.anonimizza(s["mario"], s["io"])
    utente.refresh_from_db()
    assert utente.username == f"anonimizzato-{utente.pk}" and not utente.is_active
    assert not (utente.email or utente.first_name or utente.last_name) and not utente.check_password("la-sua-password")
    assert not IdentitaEsterna.objects.filter(utente=utente).exists() and not AccessoPortale.objects.exists()
    registro = RegistroModifica.objects.filter(content_type=ct_di(AccessoPortale)).values_list("oggetto", "modifiche")
    assert registro and "mario@rossi.it" not in json.dumps(list(registro))
    assert not User.objects.filter(username__icontains="mario@rossi.it").exists()
    nuovo = Contatto.objects.create(azienda=s["az"], tipo="persona", nome="Mario Rossi", email="mario@rossi.it")
    assert invita(nuovo, s["io"]).utente_id != utente.pk                      # l'email si invita di nuovo


# ---------- aziende e persone collegate, dati legati uno a uno, che cosa esce nel file

IBAN = "IT60X0542811101000000123456"


def _servono(*app):
    from django.apps import apps
    mancanti = [a for a in app if not apps.is_installed(a)]
    if mancanti:
        pytest.skip(f"{', '.join(mancanti)} non installato")


@pytest.fixture
def acme(s):
    """Un'azienda con una persona che ci lavora (Acme in «Società») e una società controllata."""
    acme = Contatto.objects.create(azienda=s["az"], tipo="azienda", nome="Acme Srl", email="info@acme.it", telefono="06 555")
    luca = Contatto.objects.create(azienda=s["az"], tipo="persona", nome="Luca Bianchi", societa=acme, email="luca@acme.it",
                                   telefono="06 555 1", cellulare="347 222", codice_fiscale="BNCLCU80A01H501X",
                                   note="preferisce essere chiamato la mattina")
    filiale = Contatto.objects.create(azienda=s["az"], tipo="azienda", nome="Acme Sud Srl", societa=acme, email="sud@acme.it")
    return {"acme": acme, "luca": luca, "filiale": filiale}


def test_anonimizzare_un_azienda_non_tocca_le_persone_collegate(client, s, acme):
    """Le persone che lavorano nell'azienda sono altri interessati: tengono i loro recapiti e restano collegate."""
    html = client.get(reverse("privacy:anonimizza", args=[acme["acme"].pk])).content.decode()
    assert "Le persone collegate" in html
    esito = servizi.anonimizza(acme["acme"], s["io"])
    for chi, email in ((acme["luca"], "luca@acme.it"), (acme["filiale"], "sud@acme.it")):
        chi.refresh_from_db()
        assert chi.email == email and chi.societa_id == acme["acme"].pk and chi.attivo
    assert acme["luca"].telefono == "06 555 1" and acme["luca"].cellulare == "347 222"
    assert not esito.parziale and not any("contatti" in voce for voce in esito.dettagli)
    acme["acme"].refresh_from_db()
    assert acme["acme"].nome.startswith("Contatto anonimizzato") and not acme["acme"].email


def test_anonimizzazione_completa_toglie_i_dati_legati_uno_a_uno(client, s):
    """Coordinate bancarie, condizioni del cliente e del fornitore, posizione fiscale: legati solo al contatto."""
    _servono("distinte", "acquisti", "vendite", "fatturazione")
    from acquisti.models import CondizioniFornitore
    from distinte.models import CoordinateBancarie
    from fatturazione.models import PosizioneContatto, PosizioneFiscale
    from vendite.models import CondizioniCliente
    mario = s["mario"]
    CoordinateBancarie.objects.create(contatto=mario, iban=IBAN, bic="BPMOIT22", banca="Banca di Mario")
    condizioni = CondizioniFornitore.objects.create(azienda=s["az"], fornitore=mario, iban="IT02L1234512345123456789012",
                                                    note="paga solo il venerdì")
    condizioni.iban = IBAN
    condizioni.save()                                      # una voce nel registro con l'IBAN di prima e di adesso
    CondizioniCliente.objects.create(azienda=s["az"], contatto=mario, sconto=5)
    PosizioneContatto.objects.create(azienda=s["az"], contatto=mario,
                                     posizione=PosizioneFiscale.objects.create(nome="Prova anonimizzazione"))
    assert "coordinate bancarie" in client.get(reverse("privacy:anonimizza", args=[mario.pk])).content.decode()
    esito = servizi.anonimizza(mario, s["io"])
    assert not esito.parziale and "coordinate bancarie" in esito.dettagli
    for modello in (CoordinateBancarie, CondizioniFornitore, CondizioniCliente, PosizioneContatto):
        assert not modello.objects.exists(), modello
    registro = json.dumps(list(RegistroModifica.objects.values_list("oggetto", "modifiche")))
    assert IBAN not in registro and "IT02L" not in registro and "Mario" not in registro


def test_anonimizzazione_in_parte_tiene_le_coordinate_bancarie(s):
    """Con documenti da conservare restano, come i dati fiscali: servono per esempio a pagare le fatture aperte."""
    _servono("distinte")
    from distinte.models import CoordinateBancarie
    _fattura_emessa(s, s["mario"])
    CoordinateBancarie.objects.create(contatto=s["mario"], iban=IBAN)
    assert servizi.anonimizza(s["mario"], s["io"]).parziale
    assert CoordinateBancarie.objects.get().iban == IBAN


def test_l_esportazione_comprende_i_dati_legati_uno_a_uno(client, s):
    _servono("distinte", "vendite")
    from distinte.models import CoordinateBancarie
    from vendite.models import CondizioniCliente
    CoordinateBancarie.objects.create(contatto=s["mario"], iban=IBAN, bic="BPMOIT22", banca="Banca di Mario")
    CondizioniCliente.objects.create(azienda=s["az"], contatto=s["mario"], sconto=5)
    dati = json.loads(client.post(reverse("privacy:esporta", args=[s["mario"].pk])).content)
    coordinate = dati["collegati"]["coordinate bancarie"]
    assert [(c["dati"]["iban"], c["dati"]["bic"], c["dati"]["banca"]) for c in coordinate] == [
        (IBAN, "BPMOIT22", "Banca di Mario")]
    assert dati["collegati"]["condizioni di vendita dei clienti"][0]["dati"]["sconto"] == "5.00"


def test_l_esportazione_di_un_azienda_ha_solo_i_nomi_delle_persone_collegate(client, s, acme):
    r = client.post(reverse("privacy:esporta", args=[acme["acme"].pk]))
    dati, testo = json.loads(r.content), r.content.decode()
    assert dati["contatto"]["dati"]["email"] == "info@acme.it"
    assert sorted(dati["persone"]) == ["Acme Sud Srl", "Luca Bianchi"]
    assert "contatti" not in dati["collegati"]
    for di_altri in ("luca@acme.it", "347 222", "BNCLCU80A01H501X", "chiamato la mattina", "sud@acme.it"):
        assert di_altri not in testo
    persona = json.loads(client.post(reverse("privacy:esporta", args=[acme["luca"].pk])).content)
    assert persona["contatto"]["dati"]["email"] == "luca@acme.it" and "info@acme.it" not in json.dumps(persona)


def test_esportare_e_anonimizzare_solo_al_livello_responsabile(db):
    from django.contrib.auth.models import Permission

    from core import ruoli
    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    m = manifest.leggi(Path(privacy.__file__).parent)
    crea_gruppi(m)
    ruoli.gruppi_del_kernel(m)

    def permessi(livello):
        return set(Permission.objects.filter(group__name__in=ruoli.gruppi_per_livello(m, livello))
                   .values_list("codename", flat=True))
    assert not {"esporta_dati", "anonimizza_contatto"} & (permessi(ruoli.LETTURA) | permessi(ruoli.LAVORO))
    assert {"esporta_dati", "anonimizza_contatto"} <= permessi(ruoli.RESPONSABILE)


def test_il_file_comprende_anche_i_record_delle_app_che_chi_esporta_non_vede(client, s):
    """Il file è di tutto ciò che riguarda la persona: per questo lo scarica solo chi ha il permesso di esportare."""
    _servono("crm")
    from django.contrib.auth.models import Permission, User

    from crm.models import FaseCrm, Opportunita
    fase = FaseCrm.objects.first() or FaseCrm.objects.create(nome="Nuova")
    Opportunita.objects.create(azienda=s["az"], titolo="Offerta riservata", contatto=s["mario"], fase=fase)
    responsabile = User.objects.create_user("privacy", password="x")
    responsabile.profilo.aziende.set([s["az"]])
    responsabile.profilo.azienda_predefinita = s["az"]
    responsabile.profilo.save()
    responsabile.user_permissions.add(
        Permission.objects.get(content_type__app_label="privacy", codename="esporta_dati"),
        Permission.objects.get(content_type__app_label="contatti", codename="view_contatto"))
    responsabile = User.objects.get(pk=responsabile.pk)
    assert not responsabile.has_perm("crm.view_opportunita")
    client.force_login(responsabile)
    r = client.post(reverse("privacy:esporta", args=[s["mario"].pk]))
    assert r.status_code == 200 and "Offerta riservata" in r.content.decode()


def test_il_file_ha_anche_i_campi_che_non_si_scrivono_a_mano(client, s):
    """Codice, classe, scadenze, numeri, stati e totali sono dati del record anche se non compaiono nel form."""
    Contatto.objects.filter(pk=s["mario"].pk).update(codice="CLI-0042", classe_abc="A")
    RichiestaInteressato.objects.create(azienda=s["az"], richiedente="Mario Rossi", tipo="accesso",
                                        ricevuta_il=datetime.date(2026, 11, 1), contatto=s["mario"])
    dati = json.loads(client.post(reverse("privacy:esporta", args=[s["mario"].pk])).content)
    assert (dati["contatto"]["dati"]["codice"], dati["contatto"]["dati"]["classe_abc"]) == ("CLI-0042", "A")
    assert dati["collegati"]["richieste degli interessati"][0]["dati"]["scadenza"] == "2026-12-01"


# ---------- relazioni nascoste, registro degli indirizzi, nomi accanto ai collegamenti

def test_ogni_relazione_nascosta_verso_il_contatto_e_decisa():
    """Le chiavi esterne con related_name="+" non compaiono in `_meta.related_objects`: una nuova va decisa in servizi
    (nel file e tolta come le altre, trattata a parte o esclusa), altrimenti si esporterebbe senza che nessuno l'abbia
    guardata."""
    from django.apps import apps
    nascoste = {servizi._chiave(rel) for rel in servizi._relazioni(Contatto) if rel.hidden}
    assert nascoste - servizi.NASCOSTE_DECISE == set()
    for chiave in servizi.NASCOSTE_DECISE:                 # e l'elenco non tiene relazioni che non ci sono più
        app, modello, campo = chiave.split(".")
        if apps.is_installed(app):
            assert chiave in nascoste, chiave


def _domanda(accesso, testo):
    from discuss.models import DomandaPortale, Sportello
    sportello = Sportello.objects.first() or Sportello.objects.create(nome="Assistenza")
    return DomandaPortale.objects.create(sportello=sportello, utente=accesso.utente, cliente=accesso.cliente, domanda=testo,
                                         risposta="Risposta dell'assistente")


@pytest.mark.parametrize("in_parte", [False, True])
def test_le_domande_al_portale_sono_della_persona_che_le_ha_fatte(client, s, acme, in_parte):
    """Nel file della persona, anche quelle fatte come persona di un'azienda (il «cliente» della domanda è l'azienda);
    non nel file dell'azienda. L'anonimizzazione le cancella, anche in parte: non sono documenti da conservare."""
    _servono("discuss", "portale")
    from discuss.models import DomandaPortale
    from portale.inviti import invita
    from portale.models import AccessoPortale
    di_mario = _domanda(invita(s["mario"], s["io"]), "Quando arriva il mio ordine?")
    di_luca = _domanda(invita(acme["luca"], s["io"]), "Avete la fattura di Acme?")
    assert di_luca.cliente == acme["acme"]

    def domande(contatto):
        dati = json.loads(client.post(reverse("privacy:esporta", args=[contatto.pk])).content)
        return [d["dati"]["domanda"] for d in dati["collegati"].get("domande dal portale", [])]
    assert domande(s["mario"]) == ["Quando arriva il mio ordine?"]
    assert domande(acme["luca"]) == ["Avete la fattura di Acme?"]
    assert domande(acme["acme"]) == []                      # sono di Luca: un altro interessato
    AccessoPortale.objects.filter(contatto=s["mario"]).delete()
    assert domande(s["mario"]) == ["Quando arriva il mio ordine?"]      # resta sua anche senza più l'accesso
    if in_parte:
        _fattura_emessa(s, s["mario"])
        _fattura_emessa(s, acme["luca"])
    servizi.anonimizza(acme["acme"], s["io"])
    assert DomandaPortale.objects.filter(pk=di_luca.pk).exists()
    assert servizi.anonimizza(s["mario"], s["io"]).parziale == in_parte
    assert servizi.anonimizza(acme["luca"], s["io"]).parziale == in_parte
    assert not DomandaPortale.objects.exists()


@pytest.mark.parametrize("in_parte", [False, True])
def test_consegne_dirette_al_contatto(client, s, in_parte):
    """Gli ordini ai fornitori che spediscono al contatto non escono nel suo file (sono documenti del fornitore, con i
    prezzi d'acquisto). L'anonimizzazione svuota l'indirizzo copiato; in parte restano solo la sede e gli indirizzi di
    fatturazione, che restano anche nella scheda, come negli ordini e nelle consegne del contatto. L'ordine di vendita
    da solo non la rende in parte: non è un documento da conservare."""
    _servono("acquisti", "vendite")
    from acquisti.models import OrdineAcquisto
    from acquisti.triangolazione import _indirizzo
    from vendite.models import OrdineVendita
    mario, az = s["mario"], s["az"]
    fornitore = Contatto.objects.create(azienda=az, nome="Fornitore Spa", fornitore=True)
    cantiere = IndirizzoContatto.objects.create(azienda=az, contatto=mario, tipo="consegna", indirizzo="Via Lontana 9",
                                                citta="Bari")
    fatture = IndirizzoContatto.objects.create(azienda=az, contatto=mario, tipo="fatturazione", indirizzo="Via Conti 4",
                                               citta="Roma")
    vendita = OrdineVendita.objects.create(azienda=az, cliente=mario)
    ordini = {}
    for nome, indirizzo in (("sede", None), ("cantiere", cantiere), ("fatture", fatture)):
        vendita.indirizzo_consegna = indirizzo
        ordini[nome] = OrdineAcquisto.objects.create(azienda=az, fornitore=fornitore, consegna_a=mario,
                                                     indirizzo_consegna=_indirizzo(vendita))
    assert "Via Roma 1" in ordini["sede"].indirizzo_consegna and "Via Lontana 9" in ordini["cantiere"].indirizzo_consegna
    dati = json.loads(client.post(reverse("privacy:esporta", args=[mario.pk])).content)
    assert "ordini ai fornitori" not in dati["collegati"]
    if in_parte:
        _fattura_emessa(s, mario)
    assert servizi.anonimizza(mario, s["io"]).parziale == in_parte
    for nome, ordine in ordini.items():
        ordine.refresh_from_db()
        assert ordine.consegna_a_id == mario.pk
        resta = in_parte and nome in ("sede", "fatture")
        assert bool(ordine.indirizzo_consegna) == resta, nome


@pytest.mark.parametrize("in_parte", [False, True])
def test_la_frase_della_triangolazione_esce_dalle_note_per_il_fornitore(s, acme, in_parte):
    """La triangolazione scrive nelle «Note per il fornitore» a chi e dove spedire: con l'indirizzo copiato si toglie
    anche quella frase, con il nome che la persona aveva prima (qui con la sua società, che l'anonimizzazione toglie).
    Il resto della nota, scritto a mano, resta; in parte restano la sede e la sua frase, come l'indirizzo."""
    _servono("acquisti", "vendite", "magazzino")
    import fiscale
    import prodotti
    from acquisti.models import OrdineAcquisto, VoceListino
    from magazzino.models import Magazzino
    from prodotti.models import Prodotto
    from vendite import operazioni as vendite
    from vendite.models import OrdineVendita, RigaVendita
    for app in (fiscale, prodotti):
        call_command("loaddata", str(Path(app.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    luca, az = acme["luca"], s["az"]
    Contatto.objects.filter(pk=luca.pk).update(indirizzo="Via Acme 1", citta="Roma")
    luca.refresh_from_db()
    Magazzino.objects.get_or_create(azienda=az, nome="Sede", defaults={"predefinito": True})
    fornitore = Contatto.objects.create(azienda=az, nome="Fornitore Spa", fornitore=True)
    stampante = Prodotto.objects.create(azienda=az, nome="Stampante", prezzo_vendita=Decimal("500"))
    VoceListino.objects.create(azienda=az, fornitore=fornitore, prodotto=stampante, prezzo=Decimal("300"))
    cantiere = IndirizzoContatto.objects.create(azienda=az, contatto=luca, tipo="consegna", indirizzo="Via Lontana 9",
                                                citta="Bari")
    ordini = {}
    for nome, indirizzo in (("cantiere", cantiere), ("sede", None)):
        vendita = OrdineVendita.objects.create(azienda=az, cliente=luca, indirizzo_consegna=indirizzo)
        RigaVendita.objects.create(ordine=vendita, prodotto=stampante, quantita=1, diretta=True)
        vendita.ricalcola()
        vendite.conferma(vendita)
        ordine = OrdineAcquisto.objects.get(ordine_vendita_id=vendita.pk)
        assert ordine.note.startswith("Spedire direttamente a Luca Bianchi (Acme Srl): ")
        assert vendita.numero_ordine in ordine.note
        OrdineAcquisto.objects.filter(pk=ordine.pk).update(note=f"Imballo rinforzato.\n{ordine.note}\nChiamare prima.")
        ordini[nome] = ordine
    if in_parte:
        _fattura_emessa(s, luca)
    assert servizi.anonimizza(luca, s["io"]).parziale == in_parte
    for nome, ordine in ordini.items():
        ordine.refresh_from_db()
        resta = in_parte and nome == "sede"
        assert ("Luca Bianchi" in ordine.note) == resta and ("Via Acme 1" in ordine.note) == resta, nome
        assert "Via Lontana" not in ordine.note and "Bari" not in ordine.note
        assert ordine.note.startswith("Imballo rinforzato.") and ordine.note.endswith("Chiamare prima."), ordine.note
        if not resta:
            assert ordine.note == "Imballo rinforzato.\nChiamare prima."


@pytest.mark.parametrize("in_parte", [False, True])
def test_il_registro_degli_indirizzi_cancellati_non_li_tiene_piu(s, in_parte):
    """Come per i record legati uno a uno: chi si cancella perde anche i valori di prima nel registro; in parte gli
    indirizzi di fatturazione restano, con il loro registro."""
    from core.generici import ct_di
    consegna = s["mario"].indirizzi.get()
    consegna.indirizzo = "Via Magazzino 3"
    consegna.save()
    fatture = IndirizzoContatto.objects.create(azienda=s["az"], contatto=s["mario"], tipo="fatturazione",
                                               indirizzo="Via Conti 4", citta="Roma")
    if in_parte:
        _fattura_emessa(s, s["mario"])

    def registro(indirizzo):
        righe = RegistroModifica.objects.filter(content_type=ct_di(IndirizzoContatto), object_id=indirizzo.pk)
        return json.dumps(list(righe.values_list("oggetto", "modifiche")))
    assert "Via Magazzino 2" in registro(consegna) and "Via Conti 4" in registro(fatture)
    assert servizi.anonimizza(s["mario"], s["io"]).parziale == in_parte
    assert "Magazzino" not in registro(consegna) and "Via Magazzino" not in json.dumps(
        list(RegistroModifica.objects.values_list("oggetto", "modifiche")))
    assert ("Via Conti 4" in registro(fatture)) == in_parte


def test_nel_file_accanto_ai_collegamenti_c_e_il_nome(client, s, acme):
    """Il numero di un record collegato non dice niente a chi riceve il file: accanto c'è il nome. Per gli utenti di
    AdaBox resta solo il numero, perché il loro nome è un dato di altri."""
    luca = acme["luca"]
    Contatto.objects.filter(pk=luca.pk).update(responsabile=s["io"])
    IndirizzoContatto.objects.create(azienda=s["az"], contatto=luca, tipo="consegna", indirizzo="Via Acme 1", citta="Roma")
    dati = json.loads(client.post(reverse("privacy:esporta", args=[luca.pk])).content)
    anagrafica = dati["contatto"]["dati"]
    assert anagrafica["societa"] == {"id": acme["acme"].pk, "descrizione": "Acme Srl"}
    assert anagrafica["azienda"] == {"id": s["az"].pk, "descrizione": str(s["az"])}
    assert anagrafica["responsabile"] == s["io"].pk
    indirizzo, = dati["collegati"]["indirizzi"]
    assert indirizzo["dati"]["contatto"] == {"id": luca.pk, "descrizione": str(luca)}
    assert s["io"].username not in json.dumps(dati)


def test_il_file_ha_i_segmenti_in_cui_il_contatto_e_aggiunto_o_escluso_a_mano(client, s):
    from contatti.models import Segmento
    clienti = Segmento.objects.create(azienda=s["az"], nome="Clienti di Roma")
    newsletter = Segmento.objects.create(azienda=s["az"], nome="Newsletter")
    clienti.aggiunti.add(s["mario"])
    newsletter.esclusi.add(s["mario"])
    collegati = json.loads(client.post(reverse("privacy:esporta", args=[s["mario"].pk])).content)["collegati"]
    assert [r["descrizione"] for r in collegati["segmenti (aggiunti a mano)"]] == ["Clienti di Roma"]
    assert [r["descrizione"] for r in collegati["segmenti (esclusi a mano)"]] == ["Newsletter"]


def test_il_file_ha_i_molti_a_molti_dei_record(client, s, acme):
    """Le categorie del contatto e gli altri molti a molti dei record escono come liste di collegamenti, con il nome.
    Degli utenti di AdaBox solo il numero; degli altri contatti (gli altri partecipanti a un evento, i fornitori di
    una gara, i membri di un segmento) niente: sono dati di altri."""
    _servono("calendario", "acquisti", "crm")
    from django.contrib.auth.models import User

    from acquisti.models import Gara
    from calendario.models import Evento
    from contatti.models import Categoria, Segmento
    from crm.models import EtichettaCrm, FaseCrm, Opportunita
    mario, luca = s["mario"], acme["luca"]
    vip, fiere = Categoria.objects.create(nome="VIP"), Categoria.objects.create(nome="Visitatori fiere")
    mario.categorie.set([vip, fiere])
    collega = User.objects.create_user("collega.riservato", password="x")
    inizio = timezone.now()
    evento = Evento.objects.create(azienda=s["az"], titolo="Incontro", inizio=inizio, fine=inizio)
    evento.partecipanti.set([s["io"], collega])
    evento.contatti.set([mario, luca])
    mario.fornitore = luca.fornitore = True
    mario.save()
    luca.save()
    gara = Gara.objects.create(azienda=s["az"], titolo="Stampanti")
    gara.fornitori.set([mario, luca])
    segmento = Segmento.objects.create(azienda=s["az"], nome="Clienti di Roma")
    segmento.aggiunti.add(mario, luca)
    caldo = EtichettaCrm.objects.create(nome="Caldo")
    o = Opportunita.objects.create(azienda=s["az"], titolo="Offerta", contatto=mario,
                                   fase=FaseCrm.objects.first() or FaseCrm.objects.create(nome="Nuova"))
    o.etichette.set([caldo])
    r = client.post(reverse("privacy:esporta", args=[mario.pk]))
    dati, testo = json.loads(r.content), r.content.decode()
    assert dati["contatto"]["dati"]["categorie"] == [{"id": vip.pk, "descrizione": "VIP"},
                                                     {"id": fiere.pk, "descrizione": "Visitatori fiere"}]
    lui = [{"id": mario.pk, "descrizione": "Mario Rossi"}]
    evento_nel_file, = dati["collegati"]["eventi"]
    assert evento_nel_file["dati"]["partecipanti"] == sorted([s["io"].pk, collega.pk])
    assert evento_nel_file["dati"]["contatti"] == lui
    assert dati["collegati"]["gare"][0]["dati"]["fornitori"] == lui
    assert dati["collegati"]["segmenti (aggiunti a mano)"][0]["dati"]["aggiunti"] == lui
    assert dati["collegati"]["segmenti (aggiunti a mano)"][0]["dati"]["esclusi"] == []
    assert dati["collegati"]["opportunità"][0]["dati"]["etichette"] == [{"id": caldo.pk, "descrizione": "Caldo"}]
    for di_altri in ("Luca Bianchi", "collega.riservato", s["io"].username):
        assert di_altri not in testo


def test_le_domande_rimaste_da_anonimizzazioni_di_prima_si_cancellano(s, acme):
    """Prima della 1.0.4 l'anonimizzazione toglieva l'accesso al portale ma non le domande all'assistente: una
    migrazione di Discuss le cancella. Solo quelle degli utenti anonimizzati: un utente sospeso o rimasto senza accesso
    le tiene. Si può rifare."""
    _servono("discuss", "portale")
    import importlib

    from django.contrib.auth.models import User
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    from discuss.models import DomandaPortale
    from portale.inviti import invita, sospendi
    from portale.models import AccessoPortale
    nome = "0018_domande_portale_degli_anonimizzati"
    migrazione = importlib.import_module(f"discuss.migrations.{nome}")
    apps = MigrationExecutor(connection).loader.project_state(("discuss", nome)).apps      # i modelli della migrazione
    di_luca = _domanda(invita(acme["luca"], s["io"]), "Avete la fattura di Acme?")
    di_mario = _domanda(invita(s["mario"], s["io"]), "Quando arriva il mio ordine?")
    anna = Contatto.objects.create(azienda=s["az"], tipo="persona", nome="Anna Verdi", email="anna@verdi.it")
    sospesa = invita(anna, s["io"])
    di_anna = _domanda(sospesa, "Posso pagare a rate?")
    sospendi(sospesa)
    rimasta = _domanda(invita(acme["filiale"], s["io"]), "Orari del magazzino?")
    AccessoPortale.objects.filter(contatto=acme["filiale"]).delete()           # senza accesso: non anonimizzata
    falso = User.objects.create_user("anonimizzato-1", is_active=False)       # il numero non è il suo
    falso.profilo.esterno = True
    falso.profilo.save()
    di_falso = DomandaPortale.objects.create(sportello=di_luca.sportello, utente=falso, cliente=s["mario"], domanda="?")
    servizi._anonimizza_portale(acme["luca"], [])                    # come l'anonimizzazione prima della 1.0.4
    servizi._anonimizza_portale(s["mario"], [])
    migrazione.cancella(apps, None)
    assert set(DomandaPortale.objects.all()) == {di_anna, rimasta, di_falso}
    migrazione.cancella(apps, None)                                   # la seconda volta non trova niente
    assert DomandaPortale.objects.count() == 3


# ---------- assistente del portale: domande senza risposta e chat di Ada; il registro delle modifiche del portale

def test_le_domande_senza_risposta_dal_portale_seguono_le_domande(client, s, acme, monkeypatch):
    """Quando l'assistente del portale non sa rispondere scrive anche una domanda senza risposta per lo staff, con il
    nome del cliente e la domanda: esce nel file della persona con le sue domande e l'anonimizzazione la cancella con
    loro. Restano quelle di altre persone, anche della stessa azienda con la stessa domanda, e quelle del sito."""
    _servono("discuss", "portale")
    from discuss import ia, portale_assistente
    from discuss.assistente_sito import MARCATORE
    from discuss.models import DomandaSenzaRisposta, Sportello
    from portale.inviti import invita
    monkeypatch.setattr("ai.conoscenza.embedding", lambda testi, tipo="document": None)
    monkeypatch.setattr(ia, "genera", lambda *a, **k: MARCATORE)
    sportello = Sportello.objects.create(nome="Assistenza", modalita=Sportello.AI, portale=True, azienda=s["az"])
    marta = Contatto.objects.create(azienda=s["az"], tipo="persona", nome="Marta Neri", societa=acme["acme"],
                                    email="marta@acme.it")
    accessi = {chi: invita(c, s["io"]) for chi, c in (("mario", s["mario"]), ("luca", acme["luca"]), ("marta", marta))}

    def chiedi(chi, testo):
        portale_assistente.rispondi(accessi[chi], testo)
        return DomandaSenzaRisposta.objects.order_by("pk").last()
    del_sito = DomandaSenzaRisposta.objects.create(sportello=sportello, testo="Mi fate uno sconto?")
    di_mario = chiedi("mario", "Mi fate uno sconto?")
    di_luca = chiedi("luca", "Orari del magazzino?")
    di_marta = chiedi("marta", "Orari del magazzino?")              # stesso testo di Luca: «[portale, Acme Srl] …»
    assert di_luca.testo == di_marta.testo == "[portale, Acme Srl] Orari del magazzino?"

    def nel_file(contatto):
        dati = json.loads(client.post(reverse("privacy:esporta", args=[contatto.pk])).content)
        return [(d["id"], d["dati"]["testo"]) for d in dati["collegati"].get("domande senza risposta", [])]
    assert nel_file(s["mario"]) == [(di_mario.pk, "[portale, Mario Rossi] Mi fate uno sconto?")]
    assert nel_file(acme["luca"]) == [(di_luca.pk, di_luca.testo)]
    assert nel_file(marta) == [(di_marta.pk, di_marta.testo)]
    assert nel_file(acme["acme"]) == []                             # sono delle persone: altri interessati
    assert "domande senza risposta" in servizi.anonimizza(s["mario"], s["io"]).dettagli
    servizi.anonimizza(acme["luca"], s["io"])
    assert set(DomandaSenzaRisposta.objects.all()) == {del_sito, di_marta}


def test_le_risposte_dell_assistente_del_portale_nelle_chat_di_ada_si_cancellano(s):
    """Le risposte dell'assistente del portale restano anche nelle chat nascoste di Ada dell'utente del portale
    (discuss.ia.genera): l'anonimizzazione le cancella, e i turni restano solo come costo, senza testo. Le chat degli
    utenti interni non si toccano, neanche con lo stesso titolo."""
    _servono("ai", "discuss", "portale")
    from ai.models import Conversazione, Turno
    from discuss.portale_assistente import CHAT
    from portale.inviti import invita
    utente = invita(s["mario"], s["io"]).utente
    del_portale = Conversazione.objects.create(utente=utente, nascosta=True, titolo=f"{CHAT}Assistenza")
    turno = Turno.objects.create(conversazione=del_portale, utente=utente, azienda=s["az"], stato=Turno.COMPLETATO,
                                 testo="Mario, la fattura FT/7 di 1.200 euro scade il 31.", costo=Decimal("0.0123"))
    interna = Conversazione.objects.create(utente=s["io"], nascosta=True, titolo=f"{CHAT}Assistenza")
    turno_interno = Turno.objects.create(conversazione=interna, utente=s["io"], azienda=s["az"], testo="Per Mario Rossi…")
    esito = servizi.anonimizza(s["mario"], s["io"])
    assert not Conversazione.objects.filter(pk=del_portale.pk).exists()
    turno.refresh_from_db()
    assert turno.testo == "" and turno.costo == Decimal("0.0123")          # resta il costo, per i tetti di spesa
    assert "Mario" not in json.dumps(list(Turno.objects.filter(utente=utente).values()), default=str)
    assert Conversazione.objects.filter(pk=interna.pk).exists()
    turno_interno.refresh_from_db()
    assert turno_interno.testo == "Per Mario Rossi…"
    assert "risposte dell'assistente del portale nelle chat di Ada" in esito.dettagli


def test_nel_registro_delle_modifiche_l_utente_del_portale_non_e_piu_la_sua_email(s):
    """Il registro scrive come autore il nome utente, che per il portale era l'email: dopo l'anonimizzazione le righe
    scritte da quell'utente portano il nome utente nuovo. Quelle degli altri utenti restano come sono."""
    _servono("portale", "vendite")
    from core import registro
    from portale.inviti import invita
    from vendite.models import OrdineVendita
    utente = invita(s["mario"], s["io"]).utente
    with registro.origine("ui", utente=s["io"]):
        ordine = OrdineVendita.objects.create(azienda=s["az"], cliente=s["mario"])
    with registro.origine("ui", utente=utente):                   # per esempio dal portale
        ordine.note = "Va bene, confermo."
        ordine.save()
    assert RegistroModifica.objects.filter(utente=utente, utente_nome="mario@rossi.it").exists()
    servizi.anonimizza(s["mario"], s["io"])
    assert set(RegistroModifica.objects.filter(utente=utente).values_list("utente_nome", flat=True)) == {
        f"anonimizzato-{utente.pk}"}
    assert not RegistroModifica.objects.filter(utente_nome__icontains="mario@rossi.it").exists()
    assert RegistroModifica.objects.filter(utente=s["io"], utente_nome=s["io"].username).exists()


def test_l_utente_del_portale_si_anonimizza_anche_con_l_accesso_gia_eliminato(client, s, acme):
    """L'accesso eliminato prima («Elimina» in «Accessi al portale», da Ada o dalla API) lascia l'utente esterno
    disattivato ma con la sua email come nome utente, quello che un nuovo invito riprenderebbe: l'anonimizzazione lo
    trova lo stesso e lo tratta come l'utente di un accesso. Sono della persona anche le domande che ha fatto come
    persona di un'azienda, nel file e nella cancellazione, e le righe del registro dell'accesso eliminato."""
    _servono("ai", "discuss", "portale")
    from django.contrib.auth.models import User

    from ai.models import Conversazione
    from core.generici import ct_di
    from discuss.models import DomandaPortale
    from discuss.portale_assistente import CHAT
    from portale.inviti import invita
    from portale.models import AccessoPortale, IdentitaEsterna
    accesso = invita(acme["luca"], s["io"])
    utente = accesso.utente
    utente.set_password("la-sua-password")
    utente.save()
    IdentitaEsterna.objects.create(utente=utente, tipo="google", soggetto="g-2", email="luca@acme.it")
    domanda = _domanda(accesso, "Avete la fattura di Acme?")                # il cliente della domanda è Acme
    chat = Conversazione.objects.create(utente=utente, nascosta=True, titolo=f"{CHAT}Assistenza")
    accesso.delete()
    utente.refresh_from_db()
    assert not utente.is_active and utente.username == "luca@acme.it"      # portale.segnali: solo disattivato
    dati = json.loads(client.post(reverse("privacy:esporta", args=[acme["luca"].pk])).content)
    assert [d["dati"]["domanda"] for d in dati["collegati"].get("domande dal portale", [])] == ["Avete la fattura di Acme?"]
    esito = servizi.anonimizza(acme["luca"], s["io"])
    utente.refresh_from_db()
    assert utente.username == f"anonimizzato-{utente.pk}" and not utente.is_active
    assert not (utente.email or utente.first_name or utente.last_name) and not utente.check_password("la-sua-password")
    assert not IdentitaEsterna.objects.filter(utente=utente).exists()
    assert not Conversazione.objects.filter(pk=chat.pk).exists()
    assert not DomandaPortale.objects.filter(pk=domanda.pk).exists()
    registro = list(RegistroModifica.objects.filter(content_type=ct_di(AccessoPortale)).values_list("oggetto", "modifiche"))
    assert registro and "luca@acme.it" not in json.dumps(registro)
    assert not User.objects.filter(username__icontains="luca@acme.it").exists()
    assert "utente del portale rimasto senza accesso" in esito.dettagli


def test_senza_accesso_e_con_un_altra_email_conta_chi_ha_fatto_le_domande(s):
    """L'email del contatto è cambiata dopo che l'accesso è stato eliminato: per una persona senza azienda le domande
    al portale con lei come cliente dicono che l'utente rimasto senza accesso è il suo."""
    _servono("discuss", "portale")
    from portale.inviti import invita
    accesso = invita(s["mario"], s["io"])
    utente = accesso.utente
    _domanda(accesso, "Quando arriva il mio ordine?")
    accesso.delete()
    s["mario"].email = "mario.rossi@altro.it"
    s["mario"].save()
    servizi.anonimizza(s["mario"], s["io"])
    utente.refresh_from_db()
    assert utente.username == f"anonimizzato-{utente.pk}" and not utente.email


def test_senza_accesso_non_si_toccano_gli_utenti_degli_altri(s, acme):
    """Anonimizzando un'azienda non si toccano gli utenti rimasti senza accesso delle sue persone, anche se hanno fatto
    domande con lei come cliente: sono altri interessati. Mai un utente interno, anche con l'email del contatto come
    nome utente."""
    _servono("discuss", "portale")
    from django.contrib.auth.models import User
    from portale.inviti import invita
    accesso = invita(acme["luca"], s["io"])
    di_luca = accesso.utente
    _domanda(accesso, "Avete la fattura di Acme?")
    accesso.delete()
    collega = User.objects.create_user("info@acme.it", "info@acme.it", "x", first_name="Ufficio", is_staff=True)
    servizi.anonimizza(acme["acme"], s["io"])
    di_luca.refresh_from_db()
    collega.refresh_from_db()
    assert di_luca.username == "luca@acme.it" and di_luca.email == "luca@acme.it"
    assert collega.username == "info@acme.it" and collega.email == "info@acme.it" and collega.is_active


# ---------- copie dell'identità, «Codice» e «Tipo», documenti da conservare, pagina dell'anonimizzazione

def test_l_anonimizzazione_toglie_le_copie_dell_identita_nei_record_collegati(s):
    """Nelle prenotazioni nome, email, telefono e azienda; nelle richieste «Chi la fa»; nei consensi le note. Le copie
    obbligatorie prendono il nome che resta al contatto. I testi liberi (note della prenotazione, oggetto e descrizione
    dei ticket) restano."""
    _servono("calendario", "helpdesk")
    from calendario.models import Prenotazione, TipoAppuntamento
    from helpdesk.models import FaseTicket, Ticket
    mario, az = s["mario"], s["az"]
    tipo = TipoAppuntamento.objects.create(azienda=az, nome="Consulenza", codice="consulenza-privacy")
    inizio = timezone.now()
    prenotazione = Prenotazione.objects.create(azienda=az, tipo=tipo, inizio=inizio, fine=inizio, nome="Mario Rossi",
                                               email="mario@rossi.it", telefono="333 111", societa="Rossi Srl",
                                               note="porta i documenti", contatto=mario)
    richiesta = RichiestaInteressato.objects.create(azienda=az, richiedente="Mario Rossi, mario@rossi.it",
                                                    tipo="cancellazione", contatto=mario)
    servizi.registra(mario, s["news"], True, "email", s["io"], note="email di Mario Rossi del 3 novembre")
    ticket = Ticket.objects.create(azienda=az, oggetto="Problema di Mario Rossi", descrizione="Chiamare Mario",
                                   contatto=mario, email_cliente="mario@rossi.it",
                                   fase=FaseTicket.objects.first() or FaseTicket.objects.create(nome="Nuovo"))
    esito = servizi.anonimizza(mario, s["io"])
    mario.refresh_from_db()
    prenotazione.refresh_from_db()
    richiesta.refresh_from_db()
    ticket.refresh_from_db()
    assert (prenotazione.nome, prenotazione.email, prenotazione.telefono, prenotazione.societa) == (mario.nome, "", "", "")
    assert prenotazione.note == "porta i documenti"
    assert richiesta.richiedente == mario.nome and mario.nome.startswith("Contatto anonimizzato")
    assert not Consenso.objects.filter(contatto=mario, note__icontains="Mario").exists()
    assert "note dei consensi" in esito.dettagli
    assert Consenso.objects.filter(contatto=mario, note="revocato con l'anonimizzazione").exists()
    assert ticket.email_cliente == "" and ticket.oggetto == "Problema di Mario Rossi" and ticket.descrizione == "Chiamare Mario"


def _prenota(s):
    """Una prenotazione dalla pagina pubblica, con l'email di Mario: l'evento lo scrive calendario.prenotazioni."""
    from django.contrib.auth.models import User

    from calendario import prenotazioni
    from calendario.models import OrarioAppuntamento, TipoAppuntamento
    tipo = TipoAppuntamento.objects.create(azienda=s["az"], nome="Consulenza", codice="consulenza-privacy", durata=30,
                                           pausa=0, preavviso=0, giorni_avanti=14, luogo="Sede")
    tipo.operatori.add(User.objects.create_user("anna.privacy", "anna@example.com", "x"))
    OrarioAppuntamento.objects.create(tipo=tipo, giorno=0, dalle=datetime.time(9), alle=datetime.time(11))
    oggi = timezone.localdate()
    lunedi = oggi + datetime.timedelta(days=7 - oggi.weekday())
    inizio = timezone.make_aware(datetime.datetime.combine(lunedi, datetime.time(9)))
    p = prenotazioni.prenota(tipo, inizio, "Mario Rossi", "mario@rossi.it", "333 111", "Rossi Srl", "porta i documenti")
    assert p.contatto == s["mario"]
    return p


@pytest.mark.parametrize("in_parte", [False, True])
def test_l_evento_di_una_prenotazione_perde_nome_e_recapiti(s, in_parte):
    """Titolo e descrizione dell'evento nato da una prenotazione si riscrivono come li scrive la prenotazione, con i
    valori che le restano: il nome che resta al contatto, senza email, telefono e azienda; le note restano, come nella
    prenotazione. Il registro delle modifiche dell'evento non tiene più titolo e descrizione di prima."""
    _servono("calendario")
    from core.generici import ct_di
    evento = _prenota(s).evento
    assert evento.descrizione == ("Prenotato da Mario Rossi <mario@rossi.it>, tel. 333 111\nAzienda: Rossi Srl\n"
                                  "porta i documenti")
    evento.titolo, evento.luogo = "Consulenza: Mario Rossi, richiamare al 333 111", "Sala 2"
    evento.save()
    if in_parte:
        _fattura_emessa(s, s["mario"])
    assert servizi.anonimizza(s["mario"], s["io"]).parziale == in_parte
    s["mario"].refresh_from_db()
    evento.refresh_from_db()
    nome = s["mario"].nome
    assert nome.startswith("Contatto anonimizzato") != in_parte
    assert (evento.titolo, evento.descrizione) == (f"Consulenza: {nome}", f"Prenotato da {nome}\nporta i documenti")
    registro = RegistroModifica.objects.filter(content_type=ct_di(evento), object_id=evento.pk)
    assert registro.count() == 2 and {r.oggetto for r in registro} == {evento.titolo}
    modifiche = json.dumps(list(registro.values_list("modifiche", flat=True)))
    assert "333" not in modifiche and "richiamare" not in modifiche and "Sala 2" in modifiche


def test_il_registro_dei_consensi_e_delle_copie_non_tiene_il_nome_di_prima(s):
    """Nel registro delle modifiche dei consensi del contatto, delle prenotazioni e delle richieste che lo citano il
    nome del record diventa quello di adesso, e spariscono i valori di prima dei campi puliti e dei campi che
    mostrano il nome di allora (il contatto, l'evento di una prenotazione annullata); le altre voci restano."""
    _servono("calendario")
    from calendario import prenotazioni
    from core.generici import ct_di
    mario, az = s["mario"], s["az"]
    prenotazione = _prenota(s)
    prenotazione.telefono, prenotazione.note = "333 222", "porta i documenti e il contratto"
    prenotazione.save()
    prenotazioni.annulla(prenotazione)                    # nel registro «evento»: «Consulenza: Mario Rossi»
    richiesta = RichiestaInteressato.objects.create(azienda=az, richiedente="Mario Rossi", tipo="accesso")
    richiesta.richiedente, richiesta.contatto, richiesta.esito = "Mario Rossi, mario@rossi.it", mario, "dati inviati"
    richiesta.save()
    consenso = servizi.registra(mario, s["news"], True, "email", s["io"], note="email di Mario Rossi del 3 novembre")

    def registro(obj):
        return RegistroModifica.objects.filter(content_type=ct_di(obj), object_id=obj.pk)
    assert all("Mario Rossi" in r.oggetto for obj in (prenotazione, richiesta, consenso) for r in registro(obj))
    servizi.anonimizza(mario, s["io"])
    for obj, restano in ((prenotazione, ("porta i documenti e il contratto", "Annullata")),
                         (richiesta, ("dati inviati",)), (consenso, ())):
        obj.refresh_from_db()
        righe = registro(obj)
        assert righe.exists() and {r.oggetto for r in righe} == {str(obj)}, obj
        modifiche = json.dumps(list(righe.values_list("modifiche", flat=True)))
        assert "Mario" not in modifiche and "rossi" not in modifiche and "333" not in modifiche, modifiche
        assert all(resta in modifiche for resta in restano), modifiche
    assert str(consenso).startswith("Contatto anonimizzato")


def test_l_anonimizzazione_completa_tiene_codice_e_tipo(s):
    """«Codice» e «Tipo» non sono dati della persona: senza il tipo il contatto non sarebbe più né azienda né persona."""
    Contatto.objects.filter(pk=s["mario"].pk).update(codice="CLI-0042")
    s["mario"].refresh_from_db()
    assert not servizi.anonimizza(s["mario"], s["io"]).parziale
    s["mario"].refresh_from_db()
    assert (s["mario"].codice, s["mario"].tipo) == ("CLI-0042", "persona")


@pytest.mark.parametrize("documento, in_parte", [
    ("preventivo", False), ("fattura in bozza", False), ("fattura emessa", True), ("consegna da spedire", False),
    ("consegna spedita", True), ("fattura ricevuta", True)])
def test_da_conservare_per_legge_solo_i_documenti_emessi(s, documento, in_parte):
    """Un preventivo, una bozza o una consegna non ancora spedita non tengono i dati fiscali del contatto: restano, ma
    l'anonimizzazione è completa."""
    _servono("vendite", "fatturazione", "magazzino", "sdi")
    from fatturazione.models import Fattura
    from magazzino.models import Consegna, Magazzino
    from sdi.models import FatturaPassiva
    from vendite.models import OrdineVendita
    mario, az = s["mario"], s["az"]
    if documento == "preventivo":
        OrdineVendita.objects.create(azienda=az, cliente=mario)
    elif documento.startswith("fattura "):
        if documento == "fattura ricevuta":
            FatturaPassiva.objects.create(azienda=az, fornitore=mario, numero="7", data=datetime.date(2026, 11, 2))
        else:
            Fattura.objects.create(azienda=az, cliente=mario, stato=Fattura.EMESSA if in_parte else Fattura.BOZZA)
    else:
        magazzino, _ = Magazzino.objects.get_or_create(azienda=az, nome="Sede", defaults={"predefinito": True})
        Consegna.objects.create(azienda=az, magazzino=magazzino, cliente=mario,
                                stato=Consegna.FATTO if in_parte else Consegna.BOZZA)
    assert bool(servizi.documenti_da_conservare(mario)) == in_parte
    assert servizi.anonimizza(mario, s["io"]).parziale == in_parte
    mario.refresh_from_db()
    assert (mario.codice_fiscale == "RSSMRA80A01H501U") == in_parte


def test_ogni_relazione_protect_verso_il_contatto_e_decisa():
    """Una relazione PROTECT nuova verso il contatto va decisa: documento da conservare per legge o no."""
    from django.apps import apps
    protect = {servizi._chiave(rel) for rel in servizi._relazioni(Contatto)
               if getattr(rel, "on_delete", None) is servizi.models.PROTECT}
    assert protect - set(servizi.DA_CONSERVARE) - servizi.NON_DA_CONSERVARE == set()
    assert not set(servizi.DA_CONSERVARE) & servizi.NON_DA_CONSERVARE
    for chiave in {*servizi.DA_CONSERVARE, *servizi.NON_DA_CONSERVARE}:
        if apps.is_installed(chiave.split(".")[0]):
            assert chiave in protect, chiave


def test_la_pagina_dell_anonimizzazione_dice_che_cosa_resta_e_che_cosa_si_tocca(client, s):
    html = client.get(reverse("privacy:anonimizza", args=[s["mario"].pk])).content.decode()
    for frase in ("Restano</strong> «Codice», «Tipo»", "dalle gare dei fornitori, che cambiano anche per gli altri",
                  "«Chi la fa» nelle richieste degli interessati", "le note dei consensi",
                  "preventivi, ordini, contratti, riparazioni, finanziamenti",
                  "anche nel titolo e nella descrizione degli eventi del calendario nati da loro",
                  "nel registro delle modifiche dei consensi, delle prenotazioni, delle richieste e di quegli eventi"):
        assert frase in html, frase
    assert "titolo e descrizione degli eventi del calendario" not in html


# ---------- richieste aperte, riepilogo, conservazione da «Evasa il»

def test_le_richieste_aperte_stanno_in_cima_e_si_filtrano(client, s):
    """L'ordine non dipende da dove il database mette le date vuote (in fondo su Postgres): conta «Aperta»."""
    az = s["az"]
    evasa = RichiestaInteressato.objects.create(azienda=az, richiedente="Lucia Chiusi", tipo="accesso",
                                                ricevuta_il=datetime.date(2026, 10, 1), evasa_il=datetime.date(2026, 10, 5))
    aperta = RichiestaInteressato.objects.create(azienda=az, richiedente="Paolo Attesi", tipo="accesso",
                                                 ricevuta_il=datetime.date(2026, 11, 1))
    assert (evasa.aperta, aperta.aperta) == (False, True)
    primo = RichiestaInteressato._meta.ordering[0]
    assert not RichiestaInteressato._meta.get_field(primo.lstrip("-")).null
    assert list(RichiestaInteressato.objects.all()) == [aperta, evasa]
    html = client.get("/privacy/richieste/?f_aperta=1").content.decode()
    assert "Paolo Attesi" in html and "Lucia Chiusi" not in html
    aperta.evasa_il = datetime.date(2026, 11, 3)
    aperta.save(update_fields=["evasa_il"])
    aperta.refresh_from_db()
    assert not aperta.aperta


def test_nel_riepilogo_le_richieste_vicine_alla_scadenza(rf, s):
    from privacy import riepilogo
    az, oggi = s["az"], datetime.date(2026, 12, 9)
    for richiedente, ricevuta, evasa in (("Scaduta", datetime.date(2026, 11, 1), None),
                                         ("Fra 5 giorni", datetime.date(2026, 11, 14), None),
                                         ("Fra 20 giorni", datetime.date(2026, 11, 29), None),
                                         ("Evasa", datetime.date(2026, 11, 1), datetime.date(2026, 11, 20))):
        RichiestaInteressato.objects.create(azienda=az, richiedente=richiedente, tipo="accesso", ricevuta_il=ricevuta,
                                            evasa_il=evasa)
    r = rf.get("/")
    r.user, r.azienda = s["io"], az
    voce, = riepilogo.voci(r, timezone.now(), oggi)
    assert voce["numero"] == 2 and voce["urgente"] and voce["url"].endswith("?f_aperta=1")
    assert [t for t, _ in voce["dettagli"]] == ["Accesso ai dati · Scaduta · entro il 01/12/2026 (scaduta)",
                                                "Accesso ai dati · Fra 5 giorni · entro il 14/12/2026"]


def test_la_regola_delle_richieste_evase_conta_da_evasa_il(s):
    az, oggi = s["az"], timezone.localdate()
    vecchia = RichiestaInteressato.objects.create(azienda=az, richiedente="Evasa tanto tempo fa", tipo="accesso",
                                                  ricevuta_il=oggi - datetime.timedelta(days=400),
                                                  evasa_il=oggi - datetime.timedelta(days=370))
    in_ritardo = RichiestaInteressato.objects.create(azienda=az, richiedente="Evasa da poco", tipo="accesso",
                                                     ricevuta_il=oggi - datetime.timedelta(days=400),
                                                     evasa_il=oggi - datetime.timedelta(days=10))
    RegolaConservazione.objects.create(chiave="privacy.richieste", giorni=365)
    assert servizi.applica_conservazione() == 1
    assert list(RichiestaInteressato.objects.all()) == [in_ritardo] and vecchia.pk


# ---------- consensi da «Nuovo», finalità e regole solo del Global Admin, finalità senza consenso

def test_un_consenso_da_nuovo_scrive_nel_chatter_e_non_accetta_finalita_spente_ne_anonimizzati(client, s):
    mario, news = s["mario"], s["news"]
    dati = {"contatto": mario.pk, "finalita": news.pk, "dato": "on", "fonte": "email", "il": "2026-11-30T10:00",
            "note": "risposta alla email del 30"}
    assert client.post("/privacy/consensi/nuovo/", dati).status_code == 302
    assert servizi.ha_consenso(mario, news)
    assert chatter.messaggi_di(mario).first().corpo == "Consenso «Comunicazioni commerciali e newsletter» dato (email)."
    Finalita.objects.filter(pk=news.pk).update(attiva=False)
    assert client.post("/privacy/consensi/nuovo/", dati).status_code == 200
    anna = Contatto.objects.create(azienda=s["az"], tipo="persona", nome="Anna Verdi", email="anna@verdi.it")
    servizi.anonimizza(anna, s["io"])
    profilazione = Finalita.objects.get(pk=2)
    assert client.post("/privacy/consensi/nuovo/", {**dati, "contatto": anna.pk, "finalita": profilazione.pk}).status_code == 200
    assert Consenso.objects.filter(contatto=mario).count() == 1 and not Consenso.objects.filter(contatto=anna, dato=True).exists()


def test_finalita_e_regole_di_conservazione_le_cambia_solo_il_global_admin(client, s):
    """Valgono per tutte le aziende: il Responsabile di Privacy le legge, non le crea, cambia o elimina."""
    from django.contrib.auth.models import Group, User

    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    crea_gruppi(manifest.leggi(Path(privacy.__file__).parent))
    regola = RegolaConservazione.objects.create(chiave="core.lavori", giorni=90)
    responsabile = User.objects.create_user("resp.privacy", password="x")
    responsabile.groups.add(Group.objects.get(name="Privacy / Responsabile"))
    responsabile.profilo.aziende.set([s["az"]])
    responsabile.profilo.azienda_predefinita = s["az"]
    responsabile.profilo.save()
    client.force_login(responsabile)
    for lista in ("/privacy/finalita/", "/privacy/conservazione/"):
        r = client.get(lista)
        assert r.status_code == 200 and f'href="{lista}nuovo/"' not in r.content.decode()
    for url in ("/privacy/finalita/nuovo/", f"/privacy/finalita/{s['news'].pk}/modifica/", "/privacy/conservazione/nuovo/",
                f"/privacy/conservazione/{regola.pk}/modifica/"):
        assert client.get(url).status_code == 403, url
    assert client.post("/privacy/finalita/nuovo/", {"nome": "Sondaggi", "base_giuridica": "consenso", "attiva": "on"}).status_code == 403
    assert not Finalita.objects.filter(nome="Sondaggi").exists()
    client.force_login(s["io"])
    assert client.post("/privacy/finalita/nuovo/", {"nome": "Sondaggi", "base_giuridica": "consenso", "attiva": "on"}).status_code == 302


def test_le_finalita_che_non_chiedono_il_consenso_non_si_registrano_dalla_scheda(client, s):
    Finalita.objects.create(nome="Fatturazione", base_giuridica="contratto")
    Finalita.objects.create(nome="Conservazione delle fatture", base_giuridica="obbligo")
    html = client.get(f"/contatti/contatti/{s['mario'].pk}/").content.decode()
    assert html.count("non serve il consenso") == 2 and html.count(">non chiesto<") == 3
    assert html.count(reverse("privacy:consenso", args=[s["mario"].pk])) == 3       # solo le tre con il consenso


def test_le_finalita_che_non_chiedono_il_consenso_si_registrano_da_nuovo_da_ada_e_dalla_api(client, s):
    """Scelta: da «Nuovo», da Ada e dalla API una registrazione per «Esecuzione di un contratto» o «Obbligo di legge» si
    fa, come prova scritta (per esempio di un'informativa consegnata); solo la scheda non ha «Registra»."""
    from django.apps import apps

    from core.models import TokenApi
    mario = s["mario"]
    contratto = Finalita.objects.create(nome="Fatturazione", base_giuridica="contratto")
    obbligo = Finalita.objects.create(nome="Conservazione delle fatture", base_giuridica="obbligo")
    dati = {"contatto": mario.pk, "finalita": contratto.pk, "dato": "on", "fonte": "persona", "il": "2026-12-01T10:00",
            "note": "informativa consegnata"}
    assert client.post("/privacy/consensi/nuovo/", dati).status_code == 302
    _, token = TokenApi.genera(s["io"], "t")
    r = client.post("/api/v1/privacy/consensi/", json.dumps({**dati, "finalita": obbligo.pk, "dato": True}),
                    content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 201, r.content
    registrate = {contratto.pk, obbligo.pk}
    if apps.is_installed("ai"):
        from ai import strumenti
        from ai.strumenti import scritture
        contesto = strumenti.Contesto(utente=s["io"], azienda=s["az"])
        scritture.crea_record(contesto, "privacy.consensi", {**dati, "dato": True, "note": "informativa letta ad Ada"})
        assert Consenso.objects.filter(finalita=contratto, note="informativa letta ad Ada").exists()
    assert set(Consenso.objects.filter(contatto=mario, dato=True).values_list("finalita", flat=True)) == registrate
    assert chatter.messaggi_di(mario).filter(corpo="Consenso «Conservazione delle fatture» dato (di persona).").exists()


# ---------- esportazione

def test_l_esportazione_parte_solo_da_un_post(client, s):
    url = reverse("privacy:esporta", args=[s["mario"].pk])
    assert client.get(url).status_code == 405
    assert not chatter.messaggi_di(s["mario"]).filter(corpo__startswith="Dati del contatto esportati").exists()
    html = client.get(f"/contatti/contatti/{s['mario'].pk}/").content.decode()
    assert f'<form method="post" action="{url}"' in html
    assert client.post(url).status_code == 200
    assert chatter.messaggi_di(s["mario"]).filter(corpo__startswith="Dati del contatto esportati").exists()


def test_il_file_dice_quali_elenchi_sono_troncati(client, s, monkeypatch):
    monkeypatch.setattr(servizi, "LIMITE", 2)
    for via in ("Via Uno 1", "Via Due 2"):
        IndirizzoContatto.objects.create(azienda=s["az"], contatto=s["mario"], tipo="consegna", indirizzo=via)
    chatter.scrivi(s["mario"], s["io"], "Una nota", tipo="nota")
    dati = json.loads(client.post(reverse("privacy:esporta", args=[s["mario"].pk])).content)
    assert dati["elenchi_troncati"] == {"indirizzi": "solo i primi 2 di 3"}
    assert len(dati["collegati"]["indirizzi"]) == 2 and len(dati["messaggi"]) == 1
    chatter.scrivi(s["mario"], s["io"], "Un'altra nota", tipo="nota")
    chatter.scrivi(s["mario"], s["io"], "La terza", tipo="nota")
    dati = json.loads(client.post(reverse("privacy:esporta", args=[s["mario"].pk])).content)
    assert dati["elenchi_troncati"]["messaggi"].startswith("solo i primi 2 di ")
    assert list(dati)[:2] == ["esportato_il", "elenchi_troncati"]
