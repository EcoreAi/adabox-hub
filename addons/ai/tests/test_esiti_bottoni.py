"""Ada e i bottoni che non riescono, che chiedono un testo, e i record che non si eliminano (kernel 1.26)."""
import pytest
from django.core.exceptions import ValidationError

from ai import strumenti
from ai.models import Proposta
from ai.strumenti import scritture
from core.models import Azienda, Messaggio
from core.viste import azioni, registry

from .test_proposte import _conferma, _risultati, _turno, scena  # noqa: F401  (fixture)


@pytest.fixture
def vista():
    return registry.per_modello(Azienda)


@pytest.mark.parametrize("eccezione", [azioni.NonRiuscito("Manca la partita IVA."),
                                       ValidationError("Manca la partita IVA.")])
def test_bottone_non_riuscito_e_una_proposta_fallita(scena, vista, monkeypatch, eccezione):  # noqa: F811
    beta = scena["beta"]

    def attiva(request, obj):
        obj.attiva = True
        obj.save(update_fields=["attiva"])            # scritto prima dell'errore: la conferma di Ada lo annulla
        raise eccezione
    attiva.short_description = "Attiva"
    monkeypatch.setattr(vista, "attiva", attiva)
    _turno(scena, [("esegui_bottone", {"vista": "core.aziende", "id": beta.pk, "bottone": "attiva"})])
    p = Proposta.objects.get()
    _conferma(scena, p)
    p.refresh_from_db()
    assert p.stato == "fallita" and p.esito == "Non riuscito: Manca la partita IVA."
    assert not Azienda.objects.get(pk=beta.pk).attiva
    assert not Messaggio.objects.filter(object_id=beta.pk, corpo__contains="Tramite l'assistente AI").exists()


def test_bottone_che_chiede_un_testo(scena, vista, monkeypatch):  # noqa: F811
    beta, ricevuti = scena["beta"], []

    def attiva(request, obj):
        ricevuti.append(azioni.testo(request))
        return "Fatto."
    attiva.short_description = "Attiva"
    attiva.chiede_testo = "Perché la riattivi"
    monkeypatch.setattr(vista, "attiva", attiva)
    contesto = strumenti.Contesto(utente=scena["capo"], azienda=scena["azienda"])
    d = strumenti.viste.descrivi_vista(contesto, "core.aziende")
    assert d["bottoni_del_record"] == [{"nome": "attiva", "etichetta": "Attiva", "rischio": "scrittura",
                                        "chiede_testo": "Perché la riattivi"}]
    _turno(scena, [("esegui_bottone", {"vista": "core.aziende", "id": beta.pk, "bottone": "attiva",
                                       "testo": "Ha pagato"})])
    p = Proposta.objects.get()
    assert p.dettagli == [{"campo": "Perché la riattivi", "dopo": "Ha pagato"}]
    _conferma(scena, p)
    p.refresh_from_db()
    assert p.stato == "eseguita" and ricevuti == ["Ha pagato"]
    scritture.esegui_bottone(contesto, "core.aziende", beta.pk, "attiva")          # facoltativo
    assert ricevuti == ["Ha pagato", ""]


def test_testo_a_un_bottone_che_non_lo_chiede(scena):  # noqa: F811
    _turno(scena, [("esegui_bottone", {"vista": "core.aziende", "id": scena["beta"].pk, "bottone": "attiva",
                                       "testo": "Ha pagato"})])
    assert _risultati()[0]["errore"] and "non chiede un testo" in _risultati()[0]["contenuto"]
    assert not Proposta.objects.exists()


def test_motivo_per_cui_non_si_elimina(scena, vista, monkeypatch):  # noqa: F811
    beta = scena["beta"]
    motivo = "Beta ha delle fatture: togli la spunta ad «Attiva»."
    monkeypatch.setattr(vista, "motivo_non_eliminabile", lambda request, obj: motivo)
    _turno(scena, [("elimina_record", {"vista": "core.aziende", "id": beta.pk})])
    assert _risultati()[0]["errore"] and motivo in _risultati()[0]["contenuto"]
    assert "Permesso negato" not in _risultati()[0]["contenuto"] and not Proposta.objects.exists()
    contesto = strumenti.Contesto(utente=scena["capo"], azienda=scena["azienda"])
    with pytest.raises(strumenti.ErroreStrumento, match="togli la spunta"):
        scritture.elimina_record(contesto, "core.aziende", beta.pk)
    assert Azienda.objects.filter(pk=beta.pk).exists()
