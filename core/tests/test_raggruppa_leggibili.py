"""Raggruppare (il «per» di aggrega, i KPI, il pivot, quindi Ada, Analisi, le misure e le chat esterne) solo per i
campi che la vista mostra: quelli di campi_leggibili più quelli che la vista propone da sé (filtri, «Raggruppa per»,
assi). I valori del raggruppamento diventano i nomi dei gruppi: un campo interno si leggerebbe così."""
import datetime

import pytest
from django.apps import apps
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType

from core.models import Azienda, CampoPersonalizzato
from core.viste import registry
from core.viste.interroga import ErroreInterrogazione, aggrega, kpi, richiesta_di

pytestmark = pytest.mark.django_db


@pytest.fixture
def request_root():
    azienda = Azienda.objects.get(pk=1)
    Azienda.objects.filter(pk=azienda.pk).update(chiuso_fino_al=datetime.date(2026, 3, 31), provincia="MI")
    root = User.objects.create_superuser("root", "r@example.com", "x")
    root.profilo.aziende.set([azienda])
    return richiesta_di(User.objects.get(pk=root.pk), azienda)


def _gruppi(vista, request, per):
    return {g["gruppo"] for g in aggrega(vista, request, per=per)["gruppi"]}


def test_non_si_raggruppa_per_un_campo_interno(request_root):
    """«Periodo chiuso fino al» delle aziende non è modificabile né mostrato dalla vista: non si raggruppa per lui, né
    nel «per», né come data di un KPI. Per un campo che la vista mostra si raggruppa come prima."""
    aziende = registry.per_modello(Azienda)
    assert _gruppi(aziende, request_root, "provincia") == {"MI"}
    for per in ("chiuso_fino_al", "chiuso_fino_al:mese"):
        with pytest.raises(ErroreInterrogazione, match="Non si raggruppa per «chiuso_fino_al»"):
            aggrega(aziende, request_root, per=per)
    with pytest.raises(ErroreInterrogazione, match="chiuso_fino_al"):
        kpi({"vista": "core.aziende", "data": "chiuso_fino_al"}, request_root)


def test_dopo_un_salto_conta_la_vista_del_modello_collegato(request_root):
    """Dalla vista dei campi personalizzati: dell'azienda collegata si raggruppa per ciò che la vista delle aziende
    mostra; del modello (ContentType, senza una vista) solo per il record stesso."""
    tipo = ContentType.objects.get_for_model(Azienda)
    CampoPersonalizzato.objects.create(modello=tipo, nome="zona", label="Zona", azienda=request_root.azienda)
    campi = registry.per_modello(CampoPersonalizzato)
    assert _gruppi(campi, request_root, "azienda__nome") == {str(request_root.azienda.nome)}
    assert _gruppi(campi, request_root, "modello") == {str(tipo)}
    with pytest.raises(ErroreInterrogazione, match="«chiuso_fino_al» non è tra i campi che «aziende» mostra"):
        aggrega(campi, request_root, per="azienda__chiuso_fino_al")
    with pytest.raises(ErroreInterrogazione, match="di «modello» si usa il nome"):
        aggrega(campi, request_root, per="modello__app_label")


def test_un_filtro_della_vista_su_una_relazione_inversa_resta_raggruppabile(request_root):
    """I segmenti di un contatto sono una relazione inversa (non tra i campi leggibili), ma la lista dei contatti li
    propone come filtro: «contatti per segmento» si chiede ancora."""
    if not apps.is_installed("contatti"):
        pytest.skip("serve Contatti")
    from contatti.models import Contatto, Segmento
    c = Contatto.objects.create(azienda=request_root.azienda, nome="Acme")
    s = Segmento.objects.create(azienda=request_root.azienda, nome="Grandi clienti")
    s.membri.add(c)
    assert _gruppi(registry.per_modello(Contatto), request_root, "segmenti") == {"Grandi clienti"}


def test_ada_riceve_il_motivo(request_root):
    if not apps.is_installed("ai"):
        pytest.skip("serve l'Assistente AI")
    from ai import strumenti
    from ai.strumenti import viste
    contesto = strumenti.Contesto(utente=request_root.user, azienda=request_root.azienda)
    with pytest.raises(strumenti.ErroreStrumento, match="non è tra i campi che la vista mostra"):
        viste.aggrega_record(contesto, "core.aziende", per="chiuso_fino_al")
    assert viste.aggrega_record(contesto, "core.aziende", per="provincia")["gruppi"] == [{"gruppo": "MI", "valore": 1}]
