"""I campi che Ada, Analisi e i grafici non toccano (core.viste.interroga): i segreti con le loro impronte e i dati
personali tecnici, come l'indirizzo IP di chi ha accettato un preventivo, non si leggono, non si filtrano, non si
sommano, non si raggruppano e non servono a ordinare."""
import os

import pytest
from django.apps import apps
from django.contrib.auth.models import User

from core import registro
from core.models import Azienda
from core.viste import registry
from core.viste.interroga import (
    ESCLUSE, ErroreInterrogazione, _percorso, _proposti, _sensibile, aggrega, campi_leggibili, id_vista, richiesta_di)

pytestmark = pytest.mark.django_db


@pytest.fixture
def request_root():
    azienda = Azienda.objects.get(pk=1)
    root = User.objects.create_superuser("root", "r@example.com", "x")
    root.profilo.aziende.set([azienda])
    return richiesta_di(User.objects.get(pk=root.pk), azienda)


def _vista(nome):
    modulo, _, slug = nome.partition(".")
    if not apps.is_installed(modulo):
        pytest.skip(f"serve {modulo}")
    registry.autodiscover([modulo])
    return next(v for v in registry.viste_di(modulo) if v.slug == slug)


@pytest.mark.parametrize("vista, campo", [
    ("personale.dipendenti", "pin_impronta"),          # impronta del PIN del chiosco
    ("discuss.connessioni", "verifica"),               # token di verifica del webhook di WhatsApp
    ("vendite.ordini", "risposta_ip"),                 # IP da cui il cliente ha accettato il preventivo
    ("vendite.ordini", "risposta_impronta"),           # impronta del documento accettato
    ("banca.movimenti", "impronta"),                   # impronta del movimento, contro i doppioni
    ("connettore_ai.client", "impronta"),              # impronta del segreto del client OAuth
])
def test_segreti_e_dati_personali_tecnici_fuori_dalle_interrogazioni(request_root, vista, campo):
    v = _vista(vista)
    assert campo not in {f.name for f in campi_leggibili(v, request_root)}
    for filtro in (campo, f"{campo}__isnull", f"{campo}__icontains"):
        with pytest.raises(ErroreInterrogazione, match=f"La vista non ha il campo «{campo}»"):
            aggrega(v, request_root, filtri={filtro: "1" if not filtro.endswith("isnull") else False})
    with pytest.raises(ErroreInterrogazione, match=f"La vista non ha il campo «{campo}»"):
        _percorso(v, campo, con_operatore=False)            # misure, raggruppamenti, ordine di Ada


def test_nemmeno_dopo_un_salto_su_una_relazione(request_root):
    """Dalle righe vendute l'IP dell'ordine non si filtra passando per «ordine»; la data dell'ordine sì."""
    righe = _vista("vendite.righe_vendute")
    assert aggrega(righe, request_root, filtri={"ordine__data__gte": "2026-01-01"})["totale"] == 0
    with pytest.raises(ErroreInterrogazione, match="«ordine» non ha il campo «risposta_ip»"):
        aggrega(righe, request_root, filtri={"ordine__risposta_ip__isnull": False})


def test_registro_e_file_della_privacy_tengono_l_ip_ma_non_i_segreti():
    """Le impronte e il token di verifica sono segreti: non entrano nel registro delle modifiche né nel file della
    privacy (stessa regola, SENSIBILE). L'IP dell'accettazione è un dato della persona: lì resta."""
    if not (apps.is_installed("vendite") and apps.is_installed("personale")):
        pytest.skip("serve Vendite e Personale")
    from personale.models import Dipendente
    from vendite.models import OrdineVendita
    assert "pin_impronta" not in {f.name for f in registro._campi(Dipendente)}
    nomi = {f.name for f in registro._campi(OrdineVendita)}
    assert "risposta_ip" in nomi and "risposta_impronta" not in nomi


# I campi interni (non modificabili e non mostrati dalla vista) che le interrogazioni accettano ancora nei filtri e
# nelle misure, decisi uno per uno: totali che la scheda mostra tra i suoi totali, date tecniche, id di record
# collegati, segni di avvisi già mandati. Il loro valore si legge già nella scheda o non dice niente di riservato, e
# alcuni servono alle misure aziendali e alle previsioni pronte (imponibile, incassato, quantita_base). Un campo
# interno nuovo va deciso: vedi test_ogni_campo_interno_e_deciso.
CAMPI_INTERNI_DECISI = {
    "core.aziende": {"chiuso_fino_al"},
    "todo.attivita": {"assegnata_da", "assegnata_il", "creato_da"},
    "contatti.segmenti": {"membri"},
    "calendario.eventi": {"promemoria_inviato", "sequenza", "uid"},
    "calendario.prenotazioni": {"annullata_il", "creata_il", "opportunita_id", "promemoria_inviato"},
    "crm.opportunita": {"chiusa_il", "creata_il", "punteggio_fattori", "punteggio_il"},
    "helpdesk.ticket": {"sla_avvisato", "sla_scaduto_avvisato"},
    "helpdesk.articoli": {"autore"},
    "progetti.progetti": {"budget_avvisato"},
    "timesheet.ore": {"approvata_da", "approvata_il"},
    "vendite.ordini": {"imponibile", "imposta", "opportunita_id", "risposta", "risposta_il", "risposta_motivo",
                       "risposta_nome"},
    "vendite.righe_vendute": {"quantita_base", "scelta"},
    "vendite.provvigioni": {"incasso_id"},
    "acquisti.ordini": {"gara", "imponibile", "imposta", "ordine_gruppo_id", "ordine_vendita_id", "spedito_il"},
    "magazzino.lotti": {"creato"},
    "magazzino.movimenti": {"content_type", "costo_fissato", "object_id", "utente", "valore"},
    "magazzino.consegne": {"origine_id", "origine_tipo"},
    "magazzino.ricevimenti": {"origine_id", "origine_tipo"},
    "magazzino.resi": {"fattura_id", "nota_credito_id"},
    "fatturazione.fatture": {"bollo", "dichiarazione_intento", "imponibile", "imposta", "progressivo_invio",
                             "ritenute"},
    "fatturazione.scadenze": {"incassato"},
    "fatturazione.incassi": {"creato"},
    "fatturazione.dati": {"progressivo_invio"},
    "fatturazione.crediti": {"creato", "utente"},
    "documenti.condivisioni": {"revocata"},
    "documenti.spazi": {"creato"},
    "discuss.canali": {"gruppo", "livechat", "origine"},
    "discuss.sportelli": {"spazi_wiki"},
    "discuss.conoscenza": {"pagina_wiki"},
    "discuss.connessioni": {"creata", "sandbox_guasto", "ultimo_errore"},
    "discuss.modelliwa": {"motivo"},
    "sdi.trasmissioni": {"creata"},
    "sdi.passive": {"aliquota_ritenuta", "base_ritenuta", "causale_ritenuta", "contributo_cassa", "ritenuta",
                    "ritenuta_letta", "tipo_ritenuta"},
    "spese.note": {"rimborso_registrato_il"},
    "assistenza.contratti": {"monte_avvisato"},
    "ricorrenti.canoni": {"avviso_per"},
    "banca.movimenti": {"codice_studio", "regola"},
    "banca.aggregatori": {"creato"},
    "grafici.salvati": {"creato", "modificato"},
    "rivendita.istanze": {"moduli_presenti"},
    "rivendita.richieste": {"id_remoto"},
    "rivendita.moduli": {"icona"},
    "connettori.webhook": {"creato"},
    "connettori.consegne": {"azienda", "uid"},
    "connettori.riferimenti": {"per_utente"},
    "connettori.collegamenti": {"accesso_scade", "cursore", "cursori", "in_errore"},
    "pagamenti.fornitori": {"creato"},
    "cassa.movimenti": {"creato", "id_documento", "tipo_documento"},
    "flotta.costi": {"km_veicolo_prima"},
    "riparazioni.riparazioni": {"fattura_id"},
    "finanziamenti.rate": {"estinzione"},
    "posta.caselle_utenti": {"accesso_scade", "ambiti", "collegata_il", "cursore_calendario", "cursore_posta"},
    "sharepoint.collegamenti": {"accesso_scade", "cartella_id_esterna", "creato", "drive_id", "in_corso_dal",
                                "in_errore"},
    "sharepoint.file": {"percorso_adabox"},
}
DA_FARE = ("Per ognuno decidi: se è un segreto o un dato personale tecnico, rendilo sensibile (un nome che "
           "SENSIBILE o PERSONALE_TECNICO di core/viste/interroga.py prendono); se chi usa l'app deve vederlo, "
           "mostralo nella vista (list_display o readonly_fields); se il suo valore si vede già altrove (un totale "
           "della scheda, una data tecnica, un id), aggiungilo a CAMPI_INTERNI_DECISI in "
           "core/tests/test_campi_interni.py.")


def _viste_interrogate():
    """(moduli, viste) che Ada, Analisi e i grafici interrogano (per_assistente), nei moduli dei test (ADDONS_FORCE)."""
    from django.conf import settings
    forzati = {s.strip() for s in os.environ.get("ADDONS_FORCE", "").split(",") if s.strip()}
    moduli = ["core", *[m for m in settings.ADDONS_ATTIVI if m in forzati and m not in ESCLUSE]]
    registry.autodiscover(moduli)
    return moduli, [v for m in moduli for v in registry.viste_di(m) if getattr(v, "per_assistente", True)]


def _interni():
    """{vista: campi interni}, con i moduli guardati."""
    moduli, viste = _viste_interrogate()
    trovati = {}
    for v in viste:
        mostrati = {f.name for f in campi_leggibili(v)} | _proposti(v)
        # i molti a molti in avanti (membri di un segmento) si filtrano come gli altri campi: con Django 6.1 non sono
        # più «concrete» (column None), quindi vanno presi anche con many_to_many, come fa campi_leggibili
        campi = {f.name for f in v.opts.get_fields() if (f.concrete or f.many_to_many) and not f.auto_created
                 and not f.primary_key and f.name != "proprieta" and not _sensibile(f) and f.name not in mostrati}
        if campi:
            trovati[id_vista(v)] = campi
    return trovati, moduli


def test_ogni_campo_interno_e_deciso():
    """Un campo interno resta filtrabile e sommabile da Ada, Analisi e grafici anche se la vista non lo mostra: con un
    filtro che lascia un solo record se ne legge il valore. Ogni campo interno è quindi deciso qui; uno nuovo, o uno
    che non è più interno, fa fallire il test."""
    trovati, moduli = _interni()
    nuovi = {v: sorted(c - CAMPI_INTERNI_DECISI.get(v, set())) for v, c in trovati.items()
             if c - CAMPI_INTERNI_DECISI.get(v, set())}
    assert not nuovi, f"Campi interni nuovi, filtrabili e sommabili ma non mostrati dalla vista: {nuovi}. {DA_FARE}"
    vecchi = {v: sorted(c - trovati.get(v, set())) for v, c in CAMPI_INTERNI_DECISI.items()
              if v.split(".")[0] in moduli and c - trovati.get(v, set())}
    assert not vecchi, (f"Campi in CAMPI_INTERNI_DECISI che non sono più interni (ora mostrati, sensibili o tolti): "
                        f"{vecchi}. Toglili dall'elenco.")


# I campi che la regola dei campi sensibili prende anche se la vista li mostra o li fa scrivere, decisi: la chiave
# del widget di assistenza e il Secret ID dell'aggregatore bancario sono credenziali; la chiave di una regola di
# conservazione è il nome dei dati («fatture»), che Ada non usa per filtrare né raggruppare.
SENSIBILI_MOSTRATI_DECISI = {
    "assistenza.supporto": {"chiave"},
    "banca.aggregatori": {"secret_id"},
    "privacy.conservazione": {"chiave"},
}


def test_un_campo_mostrato_non_e_sensibile_per_sbaglio():
    """La regola dei campi sensibili va per nome («impronta», «ip», «chiave»…): un campo che la vista mostra o fa
    scrivere e che la regola prende sparisce da Ada, Analisi e grafici. Ogni caso è deciso qui."""
    trovati = {}
    for v in _viste_interrogate()[1]:
        mostrati = set(v.readonly_fields) | set(v.list_display) | set(v.search_fields or ()) | _proposti(v)
        campi = {f.name for f in v.opts.get_fields() if (f.concrete or f.many_to_many) and _sensibile(f)
                 and (getattr(f, "editable", True) or f.name in mostrati)}
        nuovi = campi - SENSIBILI_MOSTRATI_DECISI.get(id_vista(v), set())
        if nuovi:
            trovati[id_vista(v)] = sorted(nuovi)
    assert not trovati, (
        f"La regola dei campi sensibili prende campi che la vista mostra o fa scrivere: {trovati}. Se non sono segreti "
        "né dati personali tecnici, cambia il nome del campo o restringi SENSIBILE / PERSONALE_TECNICO di "
        "core/viste/interroga.py; se lo sono, toglili dalla vista; se va bene così, aggiungili a "
        "SENSIBILI_MOSTRATI_DECISI in core/tests/test_campi_interni.py.")
