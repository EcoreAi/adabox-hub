"""Suggerimenti sotto la casella della chat per area di lavoro: una lista per area (anche «Il mio spazio») che il
proprietario cambia, i predefiniti finché l'area non ne ha di suoi, le domande che l'utente fa più spesso nei posti
liberi."""
from datetime import time as ora, timedelta

from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils import timezone

from ai import aree, suggerimenti
from ai.models import Conversazione, MembroArea, MessaggioChat, Pianificata, ProgettoChat, SuggerimentoArea, SuggerimentoNascosto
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


# ---------- le domande che l'utente fa più spesso ----------

def _chiede(utente, area, testo, volte=1, giorni_fa=0, **chat):
    c = Conversazione.objects.create(utente=utente, progetto=area, **chat)
    for _ in range(volte):
        m = MessaggioChat.objects.create(conversazione=c, ruolo=MessaggioChat.UTENTE, testo=testo)
        MessaggioChat.objects.create(conversazione=c, ruolo=MessaggioChat.ASSISTENTE, testo="Risposta.")
        if giorni_fa:
            MessaggioChat.objects.filter(pk=m.pk).update(creato=timezone.now() - timedelta(days=giorni_fa))
    return c


def test_piu_usati_solo_dell_utente_e_ripetuti(a):
    MembroArea.objects.create(progetto=a["area"], utente=a["bruno"])
    _chiede(a["u"], a["area"], "Fatturato di ottobre per cliente?", 2)
    _chiede(a["u"], a["area"], "fatturato di OTTOBRE per cliente")              # stessa domanda normalizzata: 3
    _chiede(a["u"], a["area"], "Domanda fatta una volta")
    _chiede(a["bruno"], a["area"], "Domanda di Bruno", 3)
    _chiede(a["u"], a["area"], "Vecchia domanda", 2, giorni_fa=91)
    _chiede(a["u"], aree.personale(a["u"], a["az"]), "Domanda di un'altra area", 2)
    usati = suggerimenti.piu_usati(a["u"], a["area"])
    assert [v.testo for v in usati] == ["fatturato di OTTOBRE per cliente"]     # il testo dell'ultima volta
    assert usati[0].tipo == "usato" and usati[0].chiave == suggerimenti.chiave("Fatturato di ottobre per cliente")
    assert [v.testo for v in suggerimenti.piu_usati(a["bruno"], a["area"])] == ["Domanda di Bruno"]


def test_piu_usati_in_ordine_di_ripetizioni(s):
    area = aree.personale(s["u"], s["az"])
    _chiede(s["u"], area, "Due volte", 2)
    _chiede(s["u"], area, "Tre volte", 3)
    assert [v.testo for v in suggerimenti.piu_usati(s["u"], area)] == ["Tre volte", "Due volte"]


def test_piu_usati_esclusioni(s):
    area = aree.personale(s["u"], s["az"])
    _chiede(s["u"], area, "Domanda interna", 2, nascosta=True)
    c = _chiede(s["u"], area, "Riepilogo del mattino", 5)
    Pianificata.objects.create(utente=s["u"], azienda=s["az"], nome="Mattino", istruzioni="Riepilogo del mattino",
                               alle=ora(8), conversazione=c)
    _chiede(s["u"], area, "Guarda l'allegato.", 3)
    _chiede(s["u"], area, "x" * 4001, 2)
    assert suggerimenti.piu_usati(s["u"], area) == []


def test_ordine_dei_posti_e_niente_doppioni(s):
    area = aree.personale(s["u"], s["az"])
    _chiede(s["u"], area, "Quanto ho venduto ieri?", 2)
    _chiede(s["u"], area, "riassumi cosa c'è da fare oggi", 2)                  # uguale a un predefinito
    voci = suggerimenti.da_mostrare(s["u"], area)
    assert [v.tipo for v in voci] == ["usato", *["predefinito"] * 4]
    assert voci[0].testo == "Quanto ho venduto ieri?"
    assert [v.tipo for v in suggerimenti.da_mostrare(s["u"], area, con_predefiniti=False)] == ["usato", "usato"]
    suggerimenti.assicura_propri(area)
    voci = suggerimenti.da_mostrare(s["u"], ProgettoChat.objects.get(pk=area.pk))
    assert [v.tipo for v in voci] == [*["area"] * 4, "usato"]                     # propri, poi i più usati


def test_nascosti(s):
    area = aree.personale(s["u"], s["az"])
    _chiede(s["u"], area, "Quanto ho venduto ieri?", 2)
    SuggerimentoNascosto.objects.create(utente=s["u"], area=area, chiave=suggerimenti.chiave("quanto ho venduto ieri"))
    assert suggerimenti.piu_usati(s["u"], area) == []


def test_per_ambiti(s):
    area = aree.personale(s["u"], s["az"])
    _chiede(s["u"], area, "Quanto ho venduto ieri?", 2)
    dati = suggerimenti.per_ambiti(s["u"], area)
    assert dati[""][0] == {"titolo": "Quanto ho venduto ieri?", "testo": "Quanto ho venduto ieri?", "invia": False, "tipo": "usato"}
    assert [d["testo"] for d in dati["crm"][1:]] == suggerimenti.PER_APP["crm"]
    suggerimenti.assicura_propri(area)
    assert set(suggerimenti.per_ambiti(s["u"], ProgettoChat.objects.get(pk=area.pk))) == {""}   # uguale per ogni app


# ---------- sotto la casella ----------

def test_chat_nuova_mostra_i_suggerimenti_dell_area_corrente(client, s):
    a = ProgettoChat.objects.create(utente=s["u"], azienda=s["az"], nome="A", suggerimenti_propri=True)
    SuggerimentoArea.objects.create(area=a, titolo="Offerte aperte", testo="Elenca le offerte aperte\nper cliente",
                                    invia_subito=True)
    aree.imposta_corrente(s["u"], a)
    html = client.get(reverse("ai:chat")).content.decode()
    assert ">Offerte aperte</button>" in html and 'data-testo="Elenca le offerte aperte\nper cliente"' in html
    assert "data-invia" in html and "Riassumi cosa c" not in html
    assert reverse("ai:suggerimenti_area", args=[a.pk]) in html and "Modifica suggerimenti" in html
    assert f'{reverse("ai:suggerimenti_zona", args=[a.pk])}?pagina=nuova' in html


def test_chat_nuova_senza_lista_propria_mostra_i_predefiniti_e_i_piu_usati(client, s):
    area = aree.personale(s["u"], s["az"])
    _chiede(s["u"], area, "Quanto ho venduto ieri?", 2)
    html = client.get(reverse("ai:chat")).content.decode()
    assert 'class="ai-sugg ai-sugg-usato" data-sugg data-testo="Quanto ho venduto ieri?"' in html
    assert "Quali scadenze ho questa settimana?</button>" in html and "ai-suggerimenti-app" in html


def test_pagina_dell_area_senza_predefiniti(client, s):
    a = ProgettoChat.objects.create(utente=s["u"], azienda=s["az"], nome="A")
    html = client.get(reverse("ai:progetto", args=[a.pk])).content.decode()
    assert "data-sugg " not in html and "Modifica suggerimenti" in html
    assert f'{reverse("ai:suggerimenti_zona", args=[a.pk])}?pagina=area' in html


def test_in_una_conversazione_nessun_suggerimento(client, s):
    c = _chiede(s["u"], aree.personale(s["u"], s["az"]), "Ciao")
    html = client.get(reverse("ai:conversazione", args=[c.pk])).content.decode()
    assert "data-suggerimenti" not in html and "Modifica suggerimenti" not in html


def test_testo_con_html_e_a_capo(client, s):
    a = aree.personale(s["u"], s["az"])
    suggerimenti.assicura_propri(a)
    SuggerimentoArea.objects.create(area=a, titolo='<b>"x"</b>', testo='<script>alert(1)</script>\nriga 2', ordine=9)
    html = client.get(reverse("ai:chat")).content.decode()
    assert "<script>alert(1)" not in html and "&lt;b&gt;&quot;x&quot;&lt;/b&gt;" in html
    assert 'data-testo="&lt;script&gt;alert(1)&lt;/script&gt;\nriga 2"' in html


def test_il_membro_non_vede_modifica(client, a):
    MembroArea.objects.create(progetto=a["area"], utente=a["bruno"])
    aree.imposta_corrente(a["bruno"], a["area"])
    client.force_login(a["bruno"])
    html = client.get(reverse("ai:chat")).content.decode()
    assert "Modifica suggerimenti" not in html and "Suggerimenti dell'area" in html


def test_zona_ricaricata(client, s):
    area = aree.personale(s["u"], s["az"])
    _chiede(s["u"], area, "Quanto ho venduto ieri?", 2)
    nuova = client.get(reverse("ai:suggerimenti_zona", args=[area.pk]), {"pagina": "nuova"}).content.decode()
    assert "Quanto ho venduto ieri?" in nuova and "Quali scadenze ho questa settimana?" in nuova
    nell_area = client.get(reverse("ai:suggerimenti_zona", args=[area.pk]), {"pagina": "area"}).content.decode()
    assert "Quanto ho venduto ieri?" in nell_area and "Quali scadenze ho questa settimana?" not in nell_area
    altra = ProgettoChat.objects.create(utente=User.objects.create_user("zeta"), azienda=s["az"], nome="Non mia")
    assert client.get(reverse("ai:suggerimenti_zona", args=[altra.pk])).status_code == 404
