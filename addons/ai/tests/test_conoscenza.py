import io
import math
import re
import zlib

import pytest
from django.conf import settings
from django.contrib.auth.models import Group, Permission, User
from django.core.files.base import ContentFile
from django.core.management import call_command

from ai import conoscenza, motore, strumenti
from ai.gateway import finto
from ai.models import AnelloCatena, Conversazione, Evento, Frammento, Modello, Profilo, Provider
from ai.strumenti import conoscenza as strumenti_conoscenza
from core import chatter
from core.models import Azienda

con_documenti = pytest.mark.skipif("documenti" not in settings.ADDONS_ATTIVI, reason="serve l'app documenti")


def vettore_finto(testo):
    """Embedding finto ma "semantico": sinonimi nello stesso cassetto, vettore normalizzato a 256."""
    sinonimi = {"rinnovo": "rinnov", "rinnovato": "rinnov", "rinnova": "rinnov", "proroga": "rinnov",
                "disdetta": "disdett", "recesso": "disdett"}
    v = [0.0] * conoscenza.DIMENSIONI
    for parola in re.findall(r"\w+", testo.lower()):
        v[zlib.crc32(sinonimi.get(parola, parola).encode()) % conoscenza.DIMENSIONI] += 1   # stabile tra processi
    norma = math.sqrt(sum(x * x for x in v)) or 1
    return [x / norma for x in v]


@pytest.fixture
def con_servizio(monkeypatch):
    chiamate = []

    def embedding(testi, tipo="document"):
        chiamate.append((tipo, len(testi)))
        return [vettore_finto(t) for t in testi]
    monkeypatch.setattr(conoscenza, "embedding", embedding)
    monkeypatch.setattr(conoscenza, "url_servizio", lambda: "http://finto")
    return chiamate


@pytest.fixture
def scena(db):
    capo = User.objects.create_superuser("capo", "capo@example.com", "x")
    azienda = Azienda.objects.get(pk=1)
    Azienda.objects.filter(pk=1).update(nome="Alfa Spa")
    bianchi = Azienda.objects.create(nome="Bianchi Srl", citta="Milano")
    chatter.scrivi(bianchi, capo, "Il contratto di manutenzione si rinnova ogni anno a gennaio, salvo disdetta "
                                  "con 60 giorni di preavviso.", tipo="nota")
    chatter.scrivi(bianchi, capo, "Chiamato per la fattura di ottobre.", tipo="nota")
    return {"capo": capo, "azienda": azienda, "bianchi": bianchi}


def _contesto(utente, azienda):
    return strumenti.Contesto(utente=utente, azienda=azienda, conversazione=Conversazione.objects.create(utente=utente))


def test_pezzi_con_sovrapposizione():
    testo = " ".join(f"Frase numero {i} del contratto." for i in range(200))
    parti = conoscenza.pezzi(testo, lunghezza=300, sovrapposizione=50)
    assert len(parti) > 10 and all(len(p) <= 300 for p in parti)
    assert parti[0].endswith(".") and parti[1][:20] in parti[0][-80:]               # tagli a fine frase, sovrapposti
    assert conoscenza.pezzi("") == []


def test_testo_da_file():
    import docx
    from openpyxl import Workbook
    documento = docx.Document()
    documento.add_paragraph("Clausola di rinnovo tacito annuale.")
    buffer = io.BytesIO()
    documento.save(buffer)
    assert "rinnovo tacito" in conoscenza.testo_da_file("contratto.docx", buffer.getvalue())
    libro = Workbook()
    libro.active.append(["Cliente", "Importo"])
    libro.active.append(["Bianchi", 1200])
    buffer = io.BytesIO()
    libro.save(buffer)
    assert "Bianchi | 1200" in conoscenza.testo_da_file("listino.xlsx", buffer.getvalue())
    assert conoscenza.testo_da_file("nota.txt", "Città: Cagliari".encode()) == "Città: Cagliari"
    assert conoscenza.testo_da_file("rotto.pdf", b"non sono un pdf") == ""
    assert conoscenza.testo_da_file("foto.png", b"\x89PNG") == ""


def test_indice_incrementale(scena, con_servizio):
    primo = conoscenza.indicizza()
    assert primo["nuovi"] >= 4 and primo["vettori"] == primo["nuovi"]               # record e note, con vettore
    nota = Frammento.objects.get(fonte="nota", testo__contains="disdetta")
    assert nota.object_id == scena["bianchi"].pk and "Nota di capo" in nota.titolo
    assert Frammento.objects.get(fonte="record", object_id=scena["bianchi"].pk).testo.startswith("azienda: Bianchi")
    assert conoscenza.indicizza() == {"nuovi": 0, "aggiornati": 0, "tolti": 0, "vettori": 0}   # nulla di nuovo
    Azienda.objects.filter(pk=scena["bianchi"].pk).update(citta="Roma")
    assert conoscenza.indicizza()["aggiornati"] == 1
    scena["bianchi"].delete()
    assert conoscenza.indicizza()["tolti"] == 3                                     # il record e le sue due note
    assert not any(Frammento.objects.filter(testo__contains="password").values_list("pk", flat=True))


def test_indice_senza_servizio_e_ricerca_per_parole(scena):
    assert conoscenza.indicizza()["vettori"] == 0
    risultati = strumenti_conoscenza.cerca_conoscenza(_contesto(scena["capo"], scena["azienda"]),
                                                      "contratto manutenzione Bianchi")
    assert risultati["ricerca"] == "per parole chiave"
    assert risultati["risultati"][0]["titolo"].startswith("Nota di") and "disdetta" in risultati["risultati"][0][
        "estratto"]
    assert risultati["risultati"][0]["url"] == f"/core/aziende/{scena['bianchi'].pk}/"


def test_ricerca_semantica_trova_i_sinonimi(scena, con_servizio):
    conoscenza.indicizza()
    risultati = strumenti_conoscenza.cerca_conoscenza(_contesto(scena["capo"], scena["azienda"]),
                                                      "quando posso fare recesso dal contratto?")
    assert risultati["ricerca"] == "semantica e per parole chiave"
    assert "disdetta" in risultati["risultati"][0]["estratto"] and risultati["risultati"][0]["n"] == 1
    assert ("query", 1) in con_servizio


def test_solo_quello_che_l_utente_puo_vedere(scena, con_servizio):
    conoscenza.indicizza()
    nessuno = User.objects.create_user("nessuno")
    risultati = strumenti_conoscenza.cerca_conoscenza(_contesto(nessuno, scena["azienda"]), "contratto disdetta")
    assert risultati["risultati"] == [] and "Nessun testo" in risultati["nota"]
    nessuno.user_permissions.add(Permission.objects.get(codename="view_azienda"))
    nessuno = User.objects.get(pk=nessuno.pk)
    assert strumenti_conoscenza.cerca_conoscenza(_contesto(nessuno, scena["azienda"]), "contratto disdetta")[
        "risultati"]
    with pytest.raises(strumenti.ErroreStrumento):
        strumenti_conoscenza.cerca_conoscenza(_contesto(nessuno, scena["azienda"]), "  ")


def test_dal_motore_con_citazioni_e_comando(scena, con_servizio, capsys):
    call_command("ai_indicizza")
    assert "Nell'indice:" in capsys.readouterr().out
    provider = Provider.objects.create(nome="Finto", tipo="finto", locale=True)
    modello = Modello.objects.create(provider=provider, id_api="finto-1", etichetta="Finto")
    AnelloCatena.objects.create(profilo=Profilo.objects.create(nome="Chat", compito="chat"), modello=modello)
    conversazione = Conversazione.objects.create(utente=scena["capo"])
    with finto.con_copione([[("strumento", "cerca_conoscenza", {"domanda": "rinnovo contratto Bianchi"})],
                            ["Si rinnova ogni anno a gennaio [1](/core/aziende/2/)."]]) as chiamate:
        motore.avvia(conversazione, "Cosa dice il contratto di Bianchi sul rinnovo?", scena["capo"], scena["azienda"])
    assert "cerca_conoscenza" in chiamate[0]["strumenti"] and "cerca_conoscenza" in chiamate[0]["sistema"]
    risultato = Evento.objects.get(tipo="strumento").dati["risultati"][0]
    assert not risultato["errore"] and '"n": 1' in risultato["contenuto"] and "cita ogni informazione" in risultato[
        "contenuto"]


@con_documenti
def test_documenti_con_le_cartelle_e_lettura(scena, con_servizio, settings, tmp_path):
    from openpyxl import Workbook

    from documenti import servizi
    from documenti.models import Cartella
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    utenti = Group.objects.create(name="Utenti documenti")
    utenti.permissions.set(Permission.objects.filter(content_type__app_label="documenti").exclude(
        codename="vedi_tutte_cartelle"))
    mario = User.objects.create_user("mario", password="x")
    mario.groups.add(utenti)
    pubblica = Cartella.objects.create(azienda=scena["azienda"], nome="Contratti")
    riservata = Cartella.objects.create(azienda=scena["azienda"], nome="Riservata")
    riservata.gruppi_lettura.add(Group.objects.create(name="Capi"))
    testo = ("Contratto Rossi. " * 80 + "Articolo 9: il contratto si proroga di dodici mesi senza comunicazione. ")
    contratto = servizi.carica(pubblica, ContentFile(testo.encode(), name="contratto-rossi.txt"))
    servizi.carica(riservata, ContentFile(b"Stipendi riservati: proroga dei premi.", name="stipendi.txt"))
    libro = Workbook()
    for riga in (["Cliente", "Città", "Fatturato"], ["Rossi", "Cagliari", 1200], ["Bianchi", "Milano", 900]):
        libro.active.append(riga)
    buffer = io.BytesIO()
    libro.save(buffer)
    foglio = servizi.carica(pubblica, ContentFile(buffer.getvalue(), name="clienti.xlsx"))
    conoscenza.indicizza()
    assert Frammento.objects.filter(fonte="documento", object_id=contratto.pk).count() >= 2
    mario = User.objects.get(pk=mario.pk)
    c = _contesto(mario, scena["azienda"])
    trovati = strumenti_conoscenza.cerca_conoscenza(c, "rinnovo del contratto", fonti=["documento"])["risultati"]
    assert trovati and trovati[0]["titolo"].startswith("Documento «contratto-rossi.txt»")
    assert "Articolo 9" in trovati[0]["estratto"] and not any("stipendi" in r["titolo"] for r in trovati)
    pagina = strumenti_conoscenza.leggi_documento(c, contratto.pk)
    assert pagina["pagine"] == 1 and "Articolo 9" in pagina["testo"]
    righe = strumenti_conoscenza.leggi_foglio(c, foglio.pk, testo="cagliari")
    assert righe["colonne"] == ["Cliente", "Città", "Fatturato"] and righe["righe"] == [["Rossi", "Cagliari", 1200]]
    with pytest.raises(strumenti.ErroreStrumento, match="Excel"):
        strumenti_conoscenza.leggi_foglio(c, contratto.pk)


def test_viste_tecniche_fuori_dall_indice(db):
    modelli = {v.opts.label_lower for v, _ in conoscenza._viste_indicizzabili()}
    assert "core.aziende" not in modelli and "core.azienda" in modelli
    assert not modelli & conoscenza.MODELLI_ESCLUSI and not any(m.startswith("ai.") for m in modelli)


def test_quando_tocca_l_indicizzazione_programmata():
    import datetime

    from django.utils import timezone
    adesso = timezone.make_aware(datetime.datetime(2026, 10, 29, 10, 0))
    prima = lambda minuti: adesso - datetime.timedelta(minutes=minuti)          # noqa: E731
    assert conoscenza.dovuta("10m", None, adesso)
    assert not conoscenza.dovuta("10m", prima(5), adesso) and conoscenza.dovuta("10m", prima(10), adesso)
    assert conoscenza.dovuta("10m", prima(9.5), adesso)                                 # tolleranza del controllo
    assert not conoscenza.dovuta("1h", prima(30), adesso) and conoscenza.dovuta("1h", prima(60), adesso)
    assert not conoscenza.dovuta("spento", None, adesso)
    notte = timezone.make_aware(datetime.datetime(2026, 10, 29, 2, 5))
    assert conoscenza.dovuta("notte", timezone.make_aware(datetime.datetime(2026, 10, 28, 2, 3)), notte)
    assert not conoscenza.dovuta("notte", timezone.make_aware(datetime.datetime(2026, 10, 29, 2, 3)), notte)
    assert not conoscenza.dovuta("notte", timezone.make_aware(datetime.datetime(2026, 10, 28, 2, 3)),
                                 timezone.make_aware(datetime.datetime(2026, 10, 29, 1, 50)))


def test_giro_programmato_saltato_o_eseguito(scena):
    from core import lavori, parametri
    parametri.scrivi("ai.intervallo_indice", "1h")
    primo = lavori.accoda("ai.conoscenza.indicizza_cron")
    secondo = lavori.accoda("ai.conoscenza.indicizza_cron")
    assert '"nuovi"' in primo.risultato and secondo.risultato == "saltata: impostazione «1h»"
    parametri.scrivi("ai.intervallo_indice", "spento")
    assert Frammento.objects.exists()


@con_documenti
def test_documenti_indicizzati_subito(scena, settings, tmp_path, django_capture_on_commit_callbacks):
    from core.models import Lavoro
    from documenti import servizi
    from documenti.models import Cartella
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    cartella = Cartella.objects.create(azienda=scena["azienda"], nome="Contratti")

    def frammenti():
        return list(Frammento.objects.filter(fonte="documento").values_list("titolo", flat=True))
    with django_capture_on_commit_callbacks(execute=True):
        d = servizi.carica(cartella, ContentFile(b"Clausola di rinnovo annuale.", name="rinnovo.txt"), scena["capo"])
    assert frammenti() == ["Documento «rinnovo.txt»"]                              # subito, senza il giro programmato
    with django_capture_on_commit_callbacks(execute=True):
        d.nome = "rinnovo-2027.txt"
        d.save()
    assert frammenti() == ["Documento «rinnovo-2027.txt»"]
    with django_capture_on_commit_callbacks(execute=True):
        servizi.cestina([d])
    assert frammenti() == []
    with django_capture_on_commit_callbacks(execute=True):
        servizi.ripristina([d])
    assert frammenti() == ["Documento «rinnovo-2027.txt»"]
    d.refresh_from_db()
    servizi.cestina([d])
    d.refresh_from_db()
    servizi.elimina([d])
    assert frammenti() == []
    settings.LAVORI_SINCRONI = False                                                # in coda una volta sola
    conoscenza.accoda_documento(99)
    conoscenza.accoda_documento(99)
    assert Lavoro.objects.filter(funzione="ai.conoscenza.indicizza_documento", stato="in_coda").count() == 1


def test_un_file_di_testo_utf16_si_legge_senza_caratteri_nulli():
    """Postgres non salva i caratteri nulli: un .txt in UTF-16 fermava l'indicizzazione a quel documento, a ogni giro."""
    pagine, esito = conoscenza.estrai("nota.txt", "Sconto del 10%".encode("utf-16-le"))
    assert esito == "ok" and "\x00" not in pagine[0][1] and pagine[0][1] == "Sconto del 10%"


# ---------- parole ridotte alla radice e vettori in memoria ----------

def test_radici_come_la_full_text_di_postgres():
    """Stesse radici di `ts_lexize('italian_stem', …)` di PostgreSQL (Snowball): verificate su ~7000 parole."""
    from ai.radici import parole, radice
    attese = {"fattura": "fattur", "fatture": "fattur", "fatturazione": "fattur", "rinnovo": "rinnov",
              "rinnovare": "rinnov", "rinnovi": "rinnov", "perché": "perc", "perche": "perc", "città": "citt",
              "velocemente": "veloc", "possibilità": "possibil", "tecnologie": "tecnolog", "mangiarlo": "mang",
              "dicendolo": "dic", "aiuole": "aiuol", "qualunque": "qualunqu"}
    assert {p: radice(p) for p in attese} == attese
    assert parole("Il ticket TK/2026/00114: l'OCR della firma digitale, P00013, e-mail.") == {
        "ticket", "tk/2026/00114", "ocr", "firm", "digital", "p00013", "e-mail", "mail"}


def _note(scena, *testi):
    for testo in testi:
        chatter.scrivi(scena["bianchi"], scena["capo"], testo, tipo="nota")


def test_le_altre_forme_della_parola_si_trovano(scena):
    """«fatture» trova la nota sulla «fattura»: prima si confrontavano le parole intere e non trovava nulla."""
    conoscenza.indicizza()
    trovati = conoscenza.cerca("fatture", scena["capo"], scena["azienda"], fonti=["nota"])
    assert [f.testo for f, _ in trovati] == ["Chiamato per la fattura di ottobre."]
    parole = Frammento.objects.get(testo="Chiamato per la fattura di ottobre.").parole
    assert {" chiam ", " fattur ", " ottobr "} <= {f" {p} " for p in parole.split()} and parole.startswith(" ")


def test_i_codici_si_cercano_interi(scena):
    """«OV/2026/0040» non trova chi ha solo «2026» e «0040» sparsi: prima contavano come due parole su due."""
    _note(scena, "Spedito l'ordine OV/2026/0040 al cliente.", "Nel 2026 abbiamo venduto 0040 pezzi di ricambio.")
    conoscenza.indicizza()
    trovati = conoscenza.cerca("OV/2026/0040", scena["capo"], scena["azienda"], fonti=["nota"])
    assert [f.testo for f, _ in trovati] == ["Spedito l'ordine OV/2026/0040 al cliente."]


def test_vettori_in_memoria_seguono_l_indice(scena, con_servizio):
    conoscenza.indicizza()
    domanda = "proroga del contratto"
    assert "disdetta" in conoscenza.cerca(domanda, scena["capo"], scena["azienda"])[0][0].testo
    _note(scena, "La proroga del contratto di assistenza va firmata entro marzo.")
    conoscenza.indicizza()                                                          # nuovo frammento con vettore
    assert "entro marzo" in conoscenza.cerca(domanda, scena["capo"], scena["azienda"])[0][0].testo
    nota = Frammento.objects.get(testo__contains="entro marzo")
    Frammento.objects.filter(pk=nota.pk).update(testo="Pranzo di Natale il 20 dicembre.", impronta="")
    conoscenza.indicizza()                                                          # testo cambiato: vettore rifatto
    risultati = conoscenza.cerca(domanda, scena["capo"], scena["azienda"])
    assert "entro marzo" in risultati[0][0].testo and len({f.pk for f, _ in risultati}) == len(risultati)


def test_numpy_o_python_stessa_classifica(scena, con_servizio, monkeypatch):
    pytest.importorskip("numpy")                    # nell'immagine c'è (requirements-documenti), nella CI no
    _note(scena, "Il rinnovo dei server è previsto a febbraio.", "Fattura di novembre pagata con bonifico.")
    conoscenza.indicizza()
    def classifica():
        righe, con_vettori = conoscenza._classifica("rinnovo contratto fattura", scena["azienda"], None, None, None)
        assert con_vettori
        return righe
    con_numpy = classifica()
    monkeypatch.setattr(conoscenza, "numpy", None)
    conoscenza.svuota_memoria()
    senza = classifica()
    assert [pk for pk, _ in senza] == [pk for pk, _ in con_numpy] and len(con_numpy) >= 4
    assert all(abs(a - b) < 1e-6 for (_, a), (_, b) in zip(senza, con_numpy))     # float32 contro float64


# ---------- campi strutturati: data, cliente o fornitore, tipo di documento ----------

@pytest.fixture
def clienti(scena):
    import datetime

    from contatti.models import Contatto
    from progetti.models import Compito, FaseCompito, Progetto
    az = scena["azienda"]
    fase = FaseCompito.objects.first() or FaseCompito.objects.create(nome="Da fare")
    rossi = Contatto.objects.create(azienda=az, nome="Rossi Srl")
    mario = Contatto.objects.create(azienda=az, nome="Mario Bianco", tipo=Contatto.PERSONA, societa=rossi)
    verdi = Contatto.objects.create(azienda=az, nome="Verdi Spa")
    sito = Progetto.objects.create(azienda=az, nome="Sito vetrina Rossi", cliente=rossi, inizio=datetime.date(2026, 3, 1),
                                   descrizione="Rifacimento del sito con il catalogo dei prodotti.")
    assistenza = Progetto.objects.create(azienda=az, nome="Sito assistenza Mario", cliente=mario,
                                         inizio=datetime.date(2026, 5, 4), descrizione="Sito per prenotare l'assistenza.")
    altro = Progetto.objects.create(azienda=az, nome="Sito vetrina Verdi", cliente=verdi, inizio=datetime.date(2026, 3, 9),
                                    descrizione="Rifacimento del sito con il catalogo dei prodotti.")
    pagina = Compito.objects.create(azienda=az, progetto=sito, titolo="Pagina del catalogo", fase=fase,
                                    scadenza=datetime.date(2026, 4, 10))
    chatter.scrivi(sito, scena["capo"], "Il cliente vuole il catalogo del sito entro aprile.", tipo="nota")
    return {**scena, "rossi": rossi, "mario": mario, "verdi": verdi, "sito": sito, "assistenza": assistenza,
            "altro": altro, "pagina": pagina}


def _frammento(obj, fonte="record"):
    from django.contrib.contenttypes.models import ContentType
    return Frammento.objects.get(fonte=fonte, content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk)


def test_campi_strutturati_nei_frammenti(clienti):
    """La data del record (calendario, raggruppamento, «inizio»), della nota; il cliente diretto, a un passo (il
    compito è del cliente del progetto), del contatto stesso."""
    import datetime

    from django.utils import timezone
    conoscenza.indicizza()
    sito, pagina = _frammento(clienti["sito"]), _frammento(clienti["pagina"])
    assert (sito.data, sito.contatto_id) == (datetime.date(2026, 3, 1), clienti["rossi"].pk)
    assert (pagina.data, pagina.contatto_id) == (datetime.date(2026, 4, 10), clienti["rossi"].pk)
    assert _frammento(clienti["mario"]).contatto_id == clienti["mario"].pk
    nota = _frammento(clienti["sito"], fonte="nota")
    assert (nota.data, nota.contatto_id) == (timezone.localdate(), clienti["rossi"].pk)
    assert _frammento(clienti["bianchi"]).contatto_id is None and sito.tipo_documento == ""


def test_il_cliente_si_trova_anche_a_due_passi(db):
    """L'incasso non ha il cliente: ci si arriva da scadenza → fattura → cliente, anche se prima vengono collegamenti
    facoltativi vuoti (la nota di credito, il credito)."""
    from contatti.models import Contatto
    from fatturazione.models import Fattura, Incasso, Scadenza
    assert ("scadenza", "fattura", "cliente") in conoscenza._al_contatto(Incasso, Contatto)
    assert conoscenza._contatto_di(Incasso(scadenza=Scadenza(fattura=Fattura(cliente_id=7)))) == 7
    assert conoscenza._contatto_di(Incasso(scadenza=Scadenza(fattura=Fattura()))) is None


def test_cambia_solo_il_cliente_il_vettore_resta(clienti, con_servizio):
    conoscenza.indicizza()
    clienti["sito"].cliente = clienti["verdi"]
    clienti["sito"].save()
    conti = conoscenza.indicizza()
    assert conti["aggiornati"] >= 3 and conti["vettori"] == 0                     # progetto, compito e nota
    assert _frammento(clienti["sito"]).contatto_id == clienti["verdi"].pk
    assert _frammento(clienti["sito"]).vettore is not None
    assert conoscenza.indicizza()["aggiornati"] == 0


def _cerca(clienti, **filtri):
    risultato = strumenti_conoscenza.cerca_conoscenza(_contesto(clienti["capo"], clienti["azienda"]),
                                                      "rifacimento del sito con il catalogo", fonti=["record", "nota"],
                                                      limite=15, **filtri)
    return {r["titolo"] for r in risultato["risultati"]}, risultato


@pytest.mark.parametrize("con_numpy", [True, False])
def test_filtri_per_cliente_e_periodo(clienti, con_servizio, monkeypatch, con_numpy):
    if con_numpy:
        pytest.importorskip("numpy")
    else:
        monkeypatch.setattr(conoscenza, "numpy", None)
    conoscenza.svuota_memoria()
    conoscenza.indicizza()
    tutti, _ = _cerca(clienti)
    assert "Progetto «Sito vetrina Verdi»" in tutti
    rossi, risultato = _cerca(clienti, cliente="Rossi Srl")                       # con le persone della Rossi Srl
    assert {"Progetto «Sito vetrina Rossi»", "Progetto «Sito assistenza Mario»", "Compito «Pagina del catalogo»"} <= rossi
    assert not any("Verdi" in t for t in rossi) and risultato["filtri"]["cliente"] == "Rossi Srl (1 contatto)"
    marzo, risultato = _cerca(clienti, dal="2026-03-01", al="2026-03-31")
    assert {"Progetto «Sito vetrina Rossi»", "Progetto «Sito vetrina Verdi»"} <= marzo
    assert not marzo & {"Compito «Pagina del catalogo»", "Progetto «Sito assistenza Mario»"}
    assert {r["data"] for r in risultato["risultati"]} <= {"2026-03-01", "2026-03-09"}
    insieme, _ = _cerca(clienti, cliente=str(clienti["verdi"].pk), dal="2026-03-01", al="2026-03-31")
    assert insieme == {"Progetto «Sito vetrina Verdi»"}
    vuoto = _cerca(clienti, cliente="Verdi", dal="2027-01-01")[1]
    assert vuoto["risultati"] == [] and "con questi filtri" in vuoto["nota"] and vuoto["filtri"]["dal"] == "2027-01-01"


def test_filtri_sbagliati(clienti):
    for filtri, errore in (({"dal": "marzo"}, "AAAA-MM-GG"), ({"dal": "2026-04-01", "al": "2026-03-01"}, "dopo"),
                           ({"cliente": "Nessuno Srl"}, "Nessun cliente")):
        with pytest.raises(strumenti.ErroreStrumento, match=errore):
            _cerca(clienti, **filtri)
    nessuno = User.objects.create_user("nessuno")
    nessuno.user_permissions.add(Permission.objects.get(codename="view_progetto"))
    with pytest.raises(strumenti.ErroreStrumento, match="vedere i Contatti"):    # i nomi dei contatti restano coperti
        strumenti_conoscenza.cerca_conoscenza(_contesto(User.objects.get(pk=nessuno.pk), clienti["azienda"]),
                                              "sito", cliente="Rossi")


@con_documenti
def test_documenti_per_cartella_tag_e_cliente(clienti, con_servizio, settings, tmp_path):
    from django.contrib.contenttypes.models import ContentType
    from django.utils import timezone

    from documenti import servizi
    from documenti.models import Cartella, Tag
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    contratti = Cartella.objects.create(azienda=clienti["azienda"], nome="Contratti")
    clienti_cartella = Cartella.objects.create(azienda=clienti["azienda"], nome="Clienti", padre=contratti)
    altri = Cartella.objects.create(azienda=clienti["azienda"], nome="Varie")
    progetto = ContentType.objects.get_for_model(clienti["sito"])
    firmato = servizi.carica(clienti_cartella, ContentFile(b"Il contratto del sito si rinnova ogni anno.", name="sito.txt"),
                             content_type=progetto, object_id=clienti["sito"].pk)
    firmato.tag.add(Tag.objects.create(nome="firmato"))
    servizi.carica(altri, ContentFile(b"Appunti: il contratto del sito va rinnovato.", name="appunti.txt"))
    conoscenza.indicizza()
    pezzo = Frammento.objects.filter(fonte="documento", object_id=firmato.pk).first()
    assert pezzo.tipo_documento == "Contratti / Clienti · firmato" and pezzo.contatto_id == clienti["rossi"].pk
    assert pezzo.data == timezone.localdate()
    c = _contesto(clienti["capo"], clienti["azienda"])
    for filtri in ({"tipo_documento": "contratti"}, {"tipo_documento": "FIRMATO"}, {"cliente": "Rossi Srl"}):
        trovati = strumenti_conoscenza.cerca_conoscenza(c, "rinnovo del contratto del sito", fonti=["documento"], **filtri)
        assert [r["titolo"] for r in trovati["risultati"]] == ["Documento «sito.txt»"], filtri
