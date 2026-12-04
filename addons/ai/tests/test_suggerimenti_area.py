"""Suggerimenti sotto la casella della chat per area di lavoro: una lista per area (anche «Il mio spazio») che il
proprietario cambia, i predefiniti finché l'area non ne ha di suoi, le domande che l'utente fa più spesso nei posti
liberi."""
from django.contrib.auth.models import Permission, User

from ai import aree, suggerimenti
from ai.models import ProgettoChat, SuggerimentoArea
from ai.tests.test_chat_gruppo2 import s  # noqa: F401  (fixture)
from core.models import Azienda

import pytest


def _utente(nome, azienda):
    u = User.objects.create_user(nome, password="x", first_name=nome.capitalize())
    u.user_permissions.set(Permission.objects.filter(content_type__app_label="ai"))
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.save()
    return User.objects.get(pk=u.pk)


@pytest.fixture
def a(s, client):
    """Un'area di Anna che si può condividere con Bruno (stessa azienda)."""
    bruno = _utente("bruno", s["az"])
    fuori = _utente("carla", Azienda.objects.create(nome="Terza"))
    area = ProgettoChat.objects.create(utente=s["u"], azienda=s["az"], nome="Offerta Rossi")
    return {**s, "bruno": bruno, "fuori": fuori, "area": area}


# ---------- lista dell'area e predefiniti ----------

def test_normalizza_e_titolo():
    assert suggerimenti.normalizza("  Quali SCADENZE,   ho?? ") == "quali scadenze ho"
    assert suggerimenti.chiave("Quali scadenze ho?") == suggerimenti.chiave("quali  scadenze ho")
    lungo = "Prepara il riepilogo delle offerte aperte per cliente con importo e data di scadenza prevista"
    t = suggerimenti.titolo_da(lungo)
    assert len(t) <= 60 and t.endswith("…") and lungo.startswith(t[:-1].rstrip())
    assert suggerimenti.titolo_da("Breve\n  domanda") == "Breve domanda"


def test_area_senza_lista_propria_mostra_i_predefiniti(s):
    area = aree.personale(s["u"], s["az"])
    assert [v.titolo for v in suggerimenti.da_mostrare(s["u"], area)] == suggerimenti.GENERALI
    assert [v.testo for v in suggerimenti.da_mostrare(s["u"], area, "crm")] == suggerimenti.PER_APP["crm"]
    assert suggerimenti.da_mostrare(s["u"], area, con_predefiniti=False) == []


def test_lista_propria_al_posto_dei_predefiniti_e_aree_separate(s):
    a = ProgettoChat.objects.create(utente=s["u"], azienda=s["az"], nome="A", suggerimenti_propri=True)
    b = ProgettoChat.objects.create(utente=s["u"], azienda=s["az"], nome="B")
    SuggerimentoArea.objects.create(area=a, titolo="Offerte aperte", testo="Elenca le offerte aperte…", ordine=0)
    voci = suggerimenti.da_mostrare(s["u"], a, "crm")
    assert [(v.titolo, v.tipo) for v in voci] == [("Offerte aperte", "area")]       # niente predefiniti, né per app
    assert [v.titolo for v in suggerimenti.da_mostrare(s["u"], b)] == suggerimenti.GENERALI


def test_copia_una_volta_sola(s):
    area = aree.personale(s["u"], s["az"])
    pk = suggerimenti.assicura_propri(area)
    assert len(pk) == 4 and list(area.suggerimenti.values_list("titolo", flat=True)) == suggerimenti.GENERALI
    assert area.suggerimenti_propri
    assert suggerimenti.assicura_propri(ProgettoChat.objects.get(pk=area.pk)) == []
    assert area.suggerimenti.count() == 4


def test_al_massimo_otto(s):
    area = ProgettoChat.objects.create(utente=s["u"], azienda=s["az"], nome="A", suggerimenti_propri=True)
    for i in range(10):
        SuggerimentoArea.objects.create(area=area, titolo=f"S{i}", testo=f"S{i}", ordine=i)
    assert len(suggerimenti.da_mostrare(s["u"], area)) == 8
