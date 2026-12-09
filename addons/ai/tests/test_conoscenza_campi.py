"""I campi che l'indice della conoscenza tiene: solo quelli che Ada può leggere (core.viste.interroga.campi_leggibili:
né segreti con le loro impronte, né campi interni), senza l'IBAN; dopo l'aggiornamento i frammenti già fatti si
ricalcolano da soli."""
import pytest
from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from ai import conoscenza, hooks
from ai.models import Frammento
from core.models import Azienda, Lavoro, Modulo
from core.viste.interroga import campi_leggibili, id_vista

pytestmark = pytest.mark.django_db


def _indicizzati():
    return {id_vista(v): {f.name for f in campi} for v, campi in conoscenza._viste_indicizzabili()}


def test_l_indice_tiene_solo_i_campi_che_ada_legge():
    """Ogni campo indicizzato è tra quelli che Ada legge con cerca_record e leggi_record: la ricerca nella conoscenza
    non restituisce nell'estratto un campo che le altre letture non danno."""
    fuori = {}
    for vista, campi in conoscenza._viste_indicizzabili():
        leggibili = {f.name for f in campi_leggibili(vista.personalizzata(None))}     # con le colonne di Studio
        if (troppi := {f.name for f in campi} - leggibili):
            fuori[id_vista(vista)] = sorted(troppi)
    assert not fuori, f"Campi nell'indice che Ada non legge: {fuori}"


@pytest.mark.parametrize("vista, campo", [
    ("personale.dipendenti", "pin_impronta"),          # impronta del PIN del chiosco
    ("discuss.connessioni", "verifica"),               # token di verifica del webhook di WhatsApp
    ("vendite.ordini", "risposta_impronta"),           # impronta del documento accettato
    ("banca.movimenti", "impronta"),                   # impronta del movimento, contro i doppioni
    ("vendite.ordini", "risposta_motivo"),             # interno: né modificabile né mostrato dalla vista
    ("sharepoint.file", "percorso_adabox"),            # interno
    ("fatturazione.dati", "iban"),                     # l'IBAN resta fuori dall'indice, come prima
])
def test_segreti_campi_interni_e_iban_fuori_dall_indice(vista, campo):
    if not apps.is_installed(vista.partition(".")[0]):
        pytest.skip(f"serve {vista.partition('.')[0]}")
    indicizzati = _indicizzati()
    assert campo not in indicizzati.get(vista, set())


def test_l_indice_segue_le_colonne_di_studio():
    """Ada legge con la vista personalizzata in Studio (per tutte le aziende): un campo non modificabile che Studio
    toglie dalla lista non lo legge più, e neanche l'indice lo tiene."""
    for app in ("banca", "studio"):
        if not apps.is_installed(app):
            pytest.skip(f"serve {app}")
    from core.viste import registry
    from studio.models import Personalizzazione
    vista = next(v for v in registry.viste_di("banca") if v.slug == "movimenti")
    assert "categoria" in _indicizzati()["banca.movimenti"]
    Personalizzazione.objects.create(modulo="banca", vista="movimenti",
                                     dati={"list_display": [c for c in vista.list_display if c != "categoria"]})
    assert "categoria" not in {f.name for f in campi_leggibili(vista.personalizzata(None))}
    assert "categoria" not in _indicizzati()["banca.movimenti"]
    assert next(v for v, _ in conoscenza._viste_indicizzabili() if id_vista(v) == "banca.movimenti") is vista


def test_i_campi_di_testo_mostrati_restano():
    if not apps.is_installed("personale"):
        pytest.skip("serve personale")
    assert {"nome", "cognome", "ruolo", "badge"} <= _indicizzati()["personale.dipendenti"]


def _dipendente(nome, impronta=""):
    from personale.models import Dipendente
    d = Dipendente.objects.create(azienda=Azienda.objects.get(pk=1), nome=nome, cognome="Rossi", ruolo="Magazziniere")
    Dipendente.objects.filter(pk=d.pk).update(pin_impronta=impronta)
    return Dipendente.objects.get(pk=d.pk)


def _frammento(obj):
    return Frammento.objects.get(fonte=Frammento.RECORD, content_type=ContentType.objects.get_for_model(obj),
                                 object_id=obj.pk)


def test_l_impronta_del_pin_non_entra_nel_testo_dei_frammenti():
    if not apps.is_installed("personale"):
        pytest.skip("serve personale")
    mario = _dipendente("Mario", "a1b2c3d4e5f60718293a4b5c6d7e8f90")
    conoscenza.indicizza([Frammento.RECORD], limite_secondi=0)
    testo = _frammento(mario).testo
    assert "Magazziniere" in testo and "a1b2c3d4e5f6" not in testo


def test_dopo_l_aggiornamento_i_frammenti_gia_fatti_si_ricalcolano():
    """L'aggiornamento mette in coda il ricalcolo dei frammenti dei record: quello con un campo ora escluso cambia
    testo e il suo vettore si rifà, gli altri tengono il vettore; nessun frammento nuovo (anche con l'indicizzazione
    programmata spenta)."""
    if not apps.is_installed("personale"):
        pytest.skip("serve personale")
    mario, anna = _dipendente("Mario", "a1b2c3d4e5f60718293a4b5c6d7e8f90"), _dipendente("Anna")
    conoscenza.indicizza([Frammento.RECORD], limite_secondi=0)
    vecchio = _frammento(mario)                        # il testo com'era con la regola di prima
    testo = vecchio.testo + "\nPIN: a1b2c3d4e5f60718293a4b5c6d7e8f90"
    Frammento.objects.filter(pk=vecchio.pk).update(testo=testo, impronta=conoscenza._impronta(vecchio.titolo + "\n" + testo))
    Frammento.objects.update(vettore=conoscenza._binario([0.0] * conoscenza.DIMENSIONI))
    luca = _dipendente("Luca")                          # dopo l'ultimo giro: nell'indice non c'è
    riga = Modulo.objects.get_or_create(slug="ai", defaults={"nome": "Assistente AI"})[0]

    hooks.post_upgrade(riga, "1.77.3")
    lavoro = Lavoro.objects.get(funzione="ai.conoscenza.riallinea_record", stato=Lavoro.IN_CODA)
    Lavoro.objects.filter(pk=lavoro.pk).update(esegui_dopo=timezone.now())
    from core import lavori
    assert lavori.esegui_uno().stato == Lavoro.FATTO

    nuovo = _frammento(mario)
    assert "a1b2c3d4e5f6" not in nuovo.testo and "Magazziniere" in nuovo.testo and nuovo.vettore is None
    assert _frammento(anna).vettore is not None
    assert not Frammento.objects.filter(content_type=ContentType.objects.get_for_model(luca), object_id=luca.pk).exists()
    hooks.post_upgrade(riga, "1.77.4")                  # già fatto: non si rimette in coda
    assert Lavoro.objects.filter(funzione="ai.conoscenza.riallinea_record").count() == 1

