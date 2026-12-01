import datetime
import io
import subprocess
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone

import fiscale
import prodotti
from contatti.models import Contatto
from core.models import Azienda
from fatturazione import fatturapa, operazioni
from fatturazione.models import DatiFiscali, Fattura, RigaFattura
from fiscale.models import AliquotaIva, TerminePagamento
from prodotti.models import Prodotto
from sdi import passive, ricezione
from sdi.models import FatturaPassiva, NotificaSdi

NOI = "01234567897"
FORNITORE = "12345678903"


@pytest.fixture
def xml_fornitore(db, settings, tmp_path):
    """Una fattura vera (passa la validazione XSD) emessa da un'altra azienda verso di noi."""
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    for app in (fiscale, prodotti):
        call_command("loaddata", str(Path(app.__file__).parent / "data" / "iniziali.json"), verbosity=0)
    noi = Azienda.objects.get(pk=1)
    noi.partita_iva = NOI
    noi.save()
    fornitore = Azienda.objects.create(nome="Grossista Spa", partita_iva=FORNITORE, indirizzo="Via Po 1", cap="10100",
                                       citta="Torino", provincia="TO")
    DatiFiscali.objects.create(azienda=fornitore, iban="IT60X0542811101000000123456")
    cliente = Contatto.objects.create(azienda=fornitore, nome="Noi Srl", partita_iva=NOI, indirizzo="Via Roma 1",
                                      cap="00100", citta="Roma")
    toner = Prodotto.objects.create(azienda=fornitore, nome="Toner", prezzo_vendita=Decimal("80"))
    libro = Prodotto.objects.create(azienda=fornitore, nome="Manuale", prezzo_vendita=Decimal("30"),
                                    aliquota_iva=AliquotaIva.objects.get(codice="4"))
    f = Fattura.objects.create(azienda=fornitore, cliente=cliente,
                               termine_pagamento=TerminePagamento.objects.get(nome__icontains="30-60"))
    RigaFattura.objects.create(fattura=f, prodotto=toner, quantita=3)
    RigaFattura.objects.create(fattura=f, prodotto=libro)
    f.ricalcola()
    operazioni.emetti(f)
    nome, xml = fatturapa.genera(f)
    return noi, nome, xml, f


def test_ricezione_di_una_fattura(xml_fornitore):
    noi, nome, xml, originale = xml_fornitore
    esito, fattura = ricezione.ricevi(nome, xml)
    assert esito == "passiva" and fattura.azienda == noi
    assert fattura.fornitore.partita_iva == FORNITORE and fattura.fornitore.fornitore
    assert fattura.fornitore.azienda == noi and fattura.fornitore.citta == "Torino"
    assert (fattura.numero, fattura.data) == (originale.numero, originale.data)
    assert (fattura.imponibile, fattura.imposta, fattura.totale) == (originale.imponibile, originale.imposta,
                                                                     originale.totale)
    assert [r.descrizione for r in fattura.righe.all()] == ["Toner", "Manuale"]
    assert {(r.aliquota, r.imposta) for r in fattura.riepilogo.all()} == {(Decimal("22.00"), Decimal("52.80")),
                                                                         (Decimal("4.00"), Decimal("1.20"))}
    scadenze = list(fattura.scadenze.all())
    assert len(scadenze) == 2 and sum(s.importo for s in scadenze) == fattura.totale
    assert scadenze[0].iban == "IT60X0542811101000000123456" and scadenze[0].modalita == "MP12"
    assert ricezione.ricevi(nome, xml)[0] == "doppione" and FatturaPassiva.objects.count() == 1


def test_fornitore_esistente_riusato(xml_fornitore):
    noi, nome, xml, _ = xml_fornitore
    gia = Contatto.objects.create(azienda=noi, nome="Grossista (già in rubrica)", partita_iva=FORNITORE)
    _, fattura = ricezione.ricevi(nome, xml)
    gia.refresh_from_db()
    assert fattura.fornitore == gia and gia.fornitore


def test_fattura_non_nostra(xml_fornitore):
    _, nome, xml, _ = xml_fornitore
    altro = xml.replace(f"<IdCodice>{NOI}</IdCodice>".encode(), b"<IdCodice>99999999999</IdCodice>")
    assert ricezione.ricevi(nome, altro)[0] == "ignorato"


def test_p7m(xml_fornitore, tmp_path):
    _, nome, xml, _ = xml_fornitore
    chiave, cert, dati, firmato = (tmp_path / n for n in ("k.pem", "c.pem", "f.xml", "f.xml.p7m"))
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", chiave, "-out", cert,
                    "-subj", "/CN=Prova", "-days", "1"], check=True, capture_output=True)
    dati.write_bytes(xml)
    subprocess.run(["openssl", "cms", "-sign", "-binary", "-nodetach", "-outform", "DER", "-in", dati, "-signer", cert,
                    "-inkey", chiave, "-out", firmato], check=True, capture_output=True)
    esito, fattura = ricezione.ricevi(f"{nome}.p7m", firmato.read_bytes())
    assert esito == "passiva" and fattura.totale > 0 and fattura.nome_file.endswith(".p7m")
    import base64
    FatturaPassiva.objects.all().delete()
    assert ricezione.ricevi(f"{nome}.p7m", base64.b64encode(firmato.read_bytes()))[0] == "passiva"
    with pytest.raises(passive.FatturaNonValida):
        passive.estrai_p7m(b"spazzatura")


def test_metadati_portano_l_identificativo(xml_fornitore):
    _, nome, xml, _ = xml_fornitore
    mt = (f'<?xml version="1.0"?><ns:FileMetadati xmlns:ns="http://ivaservizi.agenziaentrate.gov.it/docs/xsd/'
          f'messaggi/v1.0"><IdentificativoSdI>4455</IdentificativoSdI><NomeFile>{nome}</NomeFile>'
          f'</ns:FileMetadati>').encode()
    _, fattura = ricezione.ricevi(nome, xml)
    ricezione.ricevi(nome.replace(".xml", "_MT_001.xml"), mt)
    fattura.refresh_from_db()
    assert fattura.identificativo_sdi == "4455" and NotificaSdi.objects.get().tipo == "MT"


def test_caricamento_registrazione_pagamento_registro(client, superuser, xml_fornitore):
    noi, nome, xml, _ = xml_fornitore
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr(nome, xml)
    r = client.post("/sdi/carica/", {"file": SimpleUploadedFile("lotto.zip", buffer.getvalue())})
    fattura = FatturaPassiva.objects.get()
    assert "Fattura ricevuta" in r.content.decode() and f"/sdi/passive/{fattura.pk}/" in r.content.decode()
    html = client.get(f"/sdi/passive/{fattura.pk}/").content.decode()
    assert "Toner" in html and "bottone/registra/" in html
    assert client.get(f"/sdi/ricevute/{fattura.pk}/originale/").content == xml
    client.post(f"/sdi/passive/{fattura.pk}/bottone/registra/")
    fattura.refresh_from_db()
    assert fattura.stato == "registrata" and fattura.registrata_il == timezone.localdate()
    oggi = timezone.localdate()
    html = client.get(f"/sdi/registro-acquisti/?anno={oggi.year}&mese={oggi.month}").content.decode()
    assert "Grossista Spa" in html and "240,00" in html
    csv = client.get(f"/sdi/registro-acquisti/?anno={oggi.year}&mese=&formato=csv").content.decode()
    assert csv.count("\n") == 3
    prima, seconda = fattura.scadenze.all()
    client.post(f"/sdi/pagamenti/{prima.pk}/bottone/paga/")
    fattura.refresh_from_db()
    assert not fattura.pagata
    client.post("/sdi/pagamenti/azione/paga_selezionate/", {"pk": [seconda.pk]})
    fattura.refresh_from_db()
    assert fattura.pagata


def test_dashboard(rf, superuser, xml_fornitore):
    from sdi.dashboard import kpi
    noi, nome, xml, _ = xml_fornitore
    ricezione.ricevi(nome, xml)
    richiesta = rf.get("/")
    richiesta.user, richiesta.azienda = superuser, noi
    valori = {k["etichetta"]: k["valore"] for k in kpi(richiesta)["kpi"]}
    assert valori["fatture ricevute da verificare"] == 1 and valori["da pagare ai fornitori"].startswith("324")


def test_un_bottone_non_disponibile_nello_stato_non_si_preme(client, superuser, xml_fornitore):
    """Il pulsante che la pagina non mostra (qui «Contesta» su una fattura già registrata) non si preme neanche con un
    POST costruito a mano: la fattura resta nel registro acquisti."""
    _, nome, xml, _ = xml_fornitore
    _, fattura = ricezione.ricevi(nome, xml)
    passive.registra(fattura)
    assert client.post(f"/sdi/passive/{fattura.pk}/bottone/contesta/").status_code == 403
    fattura.refresh_from_db()
    assert fattura.stato == FatturaPassiva.REGISTRATA


def _lavora_solo_in(utente, azienda, client):
    utente.profilo.aziende.set([azienda])
    utente.profilo.azienda_predefinita = azienda
    utente.profilo.save(update_fields=["azienda_predefinita"])
    sessione = client.session
    sessione["azienda_id"] = azienda.pk
    sessione.save()


def test_carica_non_porta_fatture_in_un_azienda_in_cui_non_si_lavora(client, superuser, xml_fornitore):
    """La fattura è intestata a «Noi», ma chi carica lavora solo nel «Grossista»: non entra in nessuna delle due."""
    _, nome, xml, _ = xml_fornitore
    _lavora_solo_in(superuser, Azienda.objects.get(nome="Grossista Spa"), client)
    r = client.post("/sdi/carica/", {"file": SimpleUploadedFile(nome, xml)})
    assert FatturaPassiva.objects.count() == 0
    assert "in cui non lavori" in r.content.decode()


def test_carica_non_scambia_una_fattura_emessa_per_una_ricevuta(client, superuser, xml_fornitore):
    """Il «Grossista» carica per sbaglio una sua fattura emessa a un cliente che non è un'azienda dell'installazione:
    non diventa una fattura ricevuta da sé stesso."""
    noi, nome, xml, _ = xml_fornitore
    noi.partita_iva = "99999999999"
    noi.save(update_fields=["partita_iva"])
    _lavora_solo_in(superuser, Azienda.objects.get(nome="Grossista Spa"), client)
    r = client.post("/sdi/carica/", {"file": SimpleUploadedFile(nome, xml)})
    assert FatturaPassiva.objects.count() == 0
    assert "emessa da questa azienda" in r.content.decode()


def test_carica_crea_fatture_ricevute_solo_a_chi_puo_aggiungerle(client, xml_fornitore):
    """Il permesso di caricare le notifiche bastava a creare fatture ricevute, senza sdi.add_fatturapassiva. Ora la
    fattura non entra e l'esito lo dice; con il permesso entra. «SDI / Utente» ha il permesso: il livello «Lavoro»
    continua a caricarle."""
    from core.registry import modules
    assert "sdi.add_fatturapassiva" in modules.manifests_attivi()["sdi"].groups["SDI / Utente"]
    from django.contrib.auth.models import Permission, User
    noi, nome, xml, _ = xml_fornitore
    u = User.objects.create_user("notifiche", "n@x.it", "x")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="sdi",
                                                      codename__in=["add_notificasdi", "view_notificasdi",
                                                                    "view_fatturapassiva"]))
    client.force_login(u)
    _lavora_solo_in(u, noi, client)
    r = client.post("/sdi/carica/", {"file": SimpleUploadedFile(nome, xml)})
    assert FatturaPassiva.objects.count() == 0
    assert "permesso di aggiungere fatture ricevute" in r.content.decode()
    u.user_permissions.add(Permission.objects.get(content_type__app_label="sdi", codename="add_fatturapassiva"))
    u = User.objects.get(pk=u.pk)                                           # i permessi si rileggono
    client.force_login(u)
    _lavora_solo_in(u, noi, client)
    client.post("/sdi/carica/", {"file": SimpleUploadedFile(nome, xml)})
    assert FatturaPassiva.objects.count() == 1


def test_registra_comunque_ha_il_suo_permesso_e_la_registrata_non_si_elimina(client, xml_fornitore):
    """«Registra comunque» non dipende dal permesso di eliminare, e una fattura registrata non si elimina: sparirebbe
    dal registro acquisti con scadenze e pagamenti."""
    from django.contrib.auth.models import Permission, User
    noi, nome, xml, _ = xml_fornitore
    _, fattura = ricezione.ricevi(nome, xml)
    u = User.objects.create_user("acquisti", "a@x.it", "x")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="sdi", codename__in=[
        "view_fatturapassiva", "change_fatturapassiva", "delete_fatturapassiva"]))
    u.profilo.aziende.set([noi])
    client.force_login(User.objects.get(pk=u.pk))
    assert "Registra comunque" not in client.get(f"/sdi/passive/{fattura.pk}/").content.decode()
    u.user_permissions.add(Permission.objects.get(content_type__app_label="sdi", codename="registra_comunque"))
    client.force_login(User.objects.get(pk=u.pk))
    assert "Registra comunque" in client.get(f"/sdi/passive/{fattura.pk}/").content.decode()
    passive.registra(fattura)
    client.post(f"/sdi/passive/{fattura.pk}/elimina/")
    assert FatturaPassiva.objects.filter(pk=fattura.pk).exists()


def test_le_note_di_credito_ricevute_non_sono_debiti_e_conta_il_residuo(rf, superuser, xml_fornitore):
    """Una nota di credito del fornitore arriva con una scadenza, ma non è da pagare: fuori da «Da pagare», dal numero
    della Dashboard, dal riepilogo e dalle proposte della Banca. E un pagamento in parte abbassa ciò che resta."""
    from banca import abbina
    from sdi.dashboard import kpi
    from sdi.riepilogo import voci
    noi, nome, xml, _ = xml_fornitore
    _, fattura = ricezione.ricevi(nome, xml)
    prima = fattura.scadenze.order_by("data").first()
    passive.paga(prima, timezone.localdate(), Decimal("100"))
    nota = FatturaPassiva.objects.create(azienda=noi, fornitore=fattura.fornitore, tipo_documento="TD04", numero="NC9",
                                         data=fattura.data, totale=Decimal("50"), nome_file="nc.xml")
    nota.scadenze.create(data=timezone.localdate() - datetime.timedelta(days=3), importo=Decimal("50"))
    richiesta = rf.get("/")
    richiesta.user, richiesta.azienda = superuser, noi
    attesi = fattura.totale - Decimal("100")
    valore = {k["etichetta"]: k["valore"] for k in kpi(richiesta)["kpi"]}["da pagare ai fornitori"]
    assert valore.startswith(f"{attesi:.2f}".replace(".", ",").split(",")[0])
    scaduti = next(v for v in voci(richiesta, timezone.localdate(), timezone.localdate())
                   if v["nome"] == "pagamenti a fornitori scaduti")
    assert scaduti["numero"] == 0                                      # la nota scaduta da 3 giorni non è da pagare
    assert all(s.fattura_id != nota.pk for s in abbina.aperte_passive(noi))
    from core.viste import registry
    from sdi.models import ScadenzaPassiva
    vista = registry.per_modello(ScadenzaPassiva)
    assert not vista.get_queryset(richiesta).filter(fattura=nota).exists()


def test_le_righe_di_una_fattura_ricevuta_non_si_modificano(client, superuser, xml_fornitore):
    """Le righe vengono dall'XML del fornitore: «Modifica» cambia le note, non le righe (che non ricalcolano i totali e
    servono al confronto con gli ordini e all'analitica)."""
    from sdi.models import RigaPassiva
    _, nome, xml, _ = xml_fornitore
    _, fattura = ricezione.ricevi(nome, xml)
    riga = fattura.righe.order_by("pk").first()
    dati = {"note": "controllata", "righe0-TOTAL_FORMS": "1", "righe0-INITIAL_FORMS": "1", "righe0-0-id": riga.pk,
            "righe0-0-fattura": fattura.pk, "righe0-0-descrizione": "Cambiata a mano", "righe0-0-quantita": "1",
            "righe0-0-prezzo": "1", "righe0-0-importo": "1", "righe0-0-aliquota": "22"}
    client.post(f"/sdi/passive/{fattura.pk}/modifica/", dati)
    fattura.refresh_from_db()
    assert fattura.note == "controllata"
    assert RigaPassiva.objects.get(pk=riga.pk).descrizione == "Toner"
    assert "Cambiata a mano" not in client.get(f"/sdi/passive/{fattura.pk}/modifica/").content.decode()
    assert 'name="righe0-TOTAL_FORMS"' not in client.get(f"/sdi/passive/{fattura.pk}/modifica/").content.decode()


def test_contestata_si_rimette_da_verificare(client, superuser, xml_fornitore):
    _, nome, xml, _ = xml_fornitore
    _, fattura = ricezione.ricevi(nome, xml)
    client.post(f"/sdi/passive/{fattura.pk}/bottone/contesta/")
    client.post(f"/sdi/passive/{fattura.pk}/bottone/riapri/")
    fattura.refresh_from_db()
    assert fattura.stato == FatturaPassiva.DA_VERIFICARE


def test_un_pagamento_si_annulla_anche_a_scadenza_pagata_e_il_periodo_chiuso_non_da_errore(client, superuser,
                                                                                          xml_fornitore):
    """Una scadenza pagata del tutto non aveva più pulsanti, e la pagina con «Annulla» era raggiungibile solo da lì;
    annullare un pagamento nel periodo chiuso dava errore 500."""
    noi, nome, xml, _ = xml_fornitore
    _, fattura = ricezione.ricevi(nome, xml)
    s = fattura.scadenze.order_by("data").first()
    client.post(f"/sdi/pagamenti/{s.pk}/bottone/paga/")
    s.refresh_from_db()
    assert s.pagata and "Vedi o annulla i pagamenti" in client.get(f"/sdi/pagamenti/{s.pk}/").content.decode()
    assert client.post(f"/sdi/pagamenti/{s.pk}/bottone/pagamenti/").url == f"/sdi/pagamenti/{s.pk}/registra/"
    pagamento = s.pagamenti.get()
    Azienda.objects.filter(pk=noi.pk).update(chiuso_fino_al=pagamento.data)
    r = client.post(f"/sdi/pagamenti/{s.pk}/registra/", {"annulla": pagamento.pk}, follow=True)
    assert r.status_code == 200 and "periodo è chiuso" in r.content.decode()
    Azienda.objects.filter(pk=noi.pk).update(chiuso_fino_al=None)
    client.post(f"/sdi/pagamenti/{s.pk}/registra/", {"annulla": pagamento.pk})
    s.refresh_from_db()
    assert not s.pagata


def test_totali_e_grafico_delle_ricevute_sottraggono_le_note_di_credito(db):
    """La colonna «Totale» mostrava la nota di credito in negativo, ma i totali della lista e il grafico la sommavano:
    100 di fattura e 30 di nota di credito facevano 130 invece di 70."""
    from django.contrib.auth.models import User

    from core.viste import gruppi, interroga
    from core.viste.grafico import dati
    noi = Azienda.objects.get(pk=1)
    fornitore = Contatto.objects.create(azienda=noi, nome="Bianchi", fornitore=True)
    for tipo, numero, totale in (("TD01", "F1", "100"), ("TD04", "NC1", "30")):
        FatturaPassiva.objects.create(azienda=noi, fornitore=fornitore, tipo_documento=tipo, numero=numero,
                                      data=datetime.date(2026, 11, 2), totale=Decimal(totale),
                                      imponibile=Decimal(totale), nome_file=f"{numero}.xml")
    req = interroga.richiesta_di(User.objects.create_superuser("root", "r@x.it", "x"))
    vista = interroga.vista_per_nome("sdi.passive", req)
    qs = vista.get_queryset(req)
    assert gruppi.totali(vista, qs)["totale"] == gruppi.numero(Decimal("70.00"))
    assert dati(vista, qs, "sum:totale", "fornitore") == [("Bianchi", Decimal("70.00"))]
