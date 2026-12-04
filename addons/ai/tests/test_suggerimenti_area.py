"""Suggerimenti sotto la casella della chat per area di lavoro: una lista per area (anche «Il mio spazio») che il
proprietario cambia, i predefiniti finché l'area non ne ha di suoi, le domande che l'utente fa più spesso nei posti
liberi."""
import re
import threading
import time
from datetime import time as ora, timedelta

from django.contrib.auth.models import Permission, User
from django.contrib.auth.views import redirect_to_login
from django.db import connection, transaction
from django.test import Client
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
    """`testo` come prima domanda di `volte` chat nuove dell'area; restituisce l'ultima."""
    for _ in range(volte):
        c = Conversazione.objects.create(utente=utente, progetto=area, **chat)
        m = MessaggioChat.objects.create(conversazione=c, ruolo=MessaggioChat.UTENTE, testo=testo)
        MessaggioChat.objects.create(conversazione=c, ruolo=MessaggioChat.ASSISTENTE, testo="Risposta.")
        if giorni_fa:
            MessaggioChat.objects.filter(pk=m.pk).update(creato=timezone.now() - timedelta(days=giorni_fa))
    return c


def _segue(c, testo):
    """Un messaggio dell'utente più avanti nella chat (una risposta, un seguito)."""
    MessaggioChat.objects.create(conversazione=c, ruolo=MessaggioChat.UTENTE, testo=testo)
    MessaggioChat.objects.create(conversazione=c, ruolo=MessaggioChat.ASSISTENTE, testo="Risposta.")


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


def test_piu_usati_solo_la_prima_domanda_di_ogni_chat(s):
    """Le risposte e i seguiti («sì», «grazie», «e a novembre?») non sono domande da cui partire in una chat nuova."""
    area = aree.personale(s["u"], s["az"])
    for _ in range(3):
        c = _chiede(s["u"], area, "Quanto ho venduto ieri?")
        _segue(c, "Sì")
        _segue(c, "grazie")
    assert [v.testo for v in suggerimenti.piu_usati(s["u"], area)] == ["Quanto ho venduto ieri?"]


def test_piu_usati_senza_le_chat_di_chiedi_ad_ada(s):
    from askada.models import Domanda
    area = aree.personale(s["u"], s["az"])
    for pagina in ("/vendite/ordini/", "/crm/opportunita/"):
        c = _chiede(s["u"], area, "Spiegami questa pagina")
        Domanda.objects.create(utente=s["u"], url=pagina, testo="Spiegami questa pagina", conversazione=c)
    assert suggerimenti.piu_usati(s["u"], area) == []


def test_piu_usati_senza_le_pianificate_anche_eliminate(s):
    from ai.models import Turno
    area = aree.personale(s["u"], s["az"])
    for _ in range(2):                                  # due attività con le stesse istruzioni, poi eliminate
        c = _chiede(s["u"], area, "Riepilogo del mattino")
        Turno.objects.create(conversazione=c, utente=s["u"], azienda=s["az"], compito="pianificate")
    assert suggerimenti.piu_usati(s["u"], area) == []


def test_piu_usati_esclusioni(s):
    area = aree.personale(s["u"], s["az"])
    _chiede(s["u"], area, "Domanda interna", 2, nascosta=True)
    c = _chiede(s["u"], area, "Riepilogo del mattino", 1)
    for _ in range(4):
        _segue(c, "Riepilogo del mattino")
    Pianificata.objects.create(utente=s["u"], azienda=s["az"], nome="Mattino", istruzioni="Riepilogo del mattino",
                               alle=ora(8), conversazione=c)
    _chiede(s["u"], area, "Riepilogo del mattino", 1)   # una volta in una chat qualunque: con la pianificata fanno 1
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


# ---------- finestra «Modifica suggerimenti» ----------

def _titoli(area):
    return list(SuggerimentoArea.objects.filter(area=area).values_list("titolo", flat=True))


def test_elenco_del_proprietario(client, s):
    a = aree.personale(s["u"], s["az"])
    html = client.get(reverse("ai:suggerimenti_area", args=[a.pk])).content.decode()
    assert "Aggiungi suggerimento" in html and "Sono quelli predefiniti" in html
    assert reverse("ai:suggerimenti_elimina", args=[a.pk, "p1"]) in html
    assert reverse("ai:suggerimenti_modifica", args=[a.pk, "p0"]) in html


def test_prima_modifica_copia_i_predefiniti(client, s):
    a = aree.personale(s["u"], s["az"])
    r = client.post(reverse("ai:suggerimenti_elimina", args=[a.pk, "p1"]), HTTP_HX_REQUEST="true")
    assert r.status_code == 200 and r["HX-Trigger"] == "ai-suggerimenti-cambiati"
    g = suggerimenti.GENERALI
    assert _titoli(a) == [g[0], g[2], g[3]]
    assert "Sono quelli predefiniti" not in r.content.decode()
    assert client.post(reverse("ai:suggerimenti_elimina", args=[a.pk, "p0"])).status_code == 404   # finestra vecchia


def test_aggiungi_modifica_sposta_elimina(client, s):
    a = aree.personale(s["u"], s["az"])
    suggerimenti.assicura_propri(a)
    client.post(reverse("ai:suggerimenti_nuovo", args=[a.pk]), {"titolo": "Offerte", "testo": "Elenca…", "invia_subito": "on"})
    nuovo = SuggerimentoArea.objects.get(area=a, titolo="Offerte")
    assert nuovo.invia_subito and nuovo.ordine == 4
    client.post(reverse("ai:suggerimenti_sposta", args=[a.pk, nuovo.pk]), {"verso": "su"})
    assert _titoli(a)[3] == "Offerte"
    client.post(reverse("ai:suggerimenti_sposta", args=[a.pk, SuggerimentoArea.objects.filter(area=a).first().pk]), {"verso": "su"})
    assert _titoli(a)[0] == suggerimenti.GENERALI[0]                            # il primo non sale oltre
    client.post(reverse("ai:suggerimenti_modifica", args=[a.pk, nuovo.pk]), {"titolo": "  Offerte   aperte ", "testo": "Elenca…"})
    nuovo.refresh_from_db()
    assert nuovo.titolo == "Offerte aperte" and not nuovo.invia_subito
    client.post(reverse("ai:suggerimenti_elimina", args=[a.pk, nuovo.pk]))
    assert not SuggerimentoArea.objects.filter(pk=nuovo.pk).exists()
    assert list(SuggerimentoArea.objects.filter(area=a).values_list("ordine", flat=True)) == [0, 1, 2, 3]


def test_modifica_un_predefinito(client, s):
    a = aree.personale(s["u"], s["az"])
    form = client.get(reverse("ai:suggerimenti_modifica", args=[a.pk, "p2"])).content.decode()
    assert suggerimenti.GENERALI[2] in form and not ProgettoChat.objects.get(pk=a.pk).suggerimenti_propri   # il GET non copia
    client.post(reverse("ai:suggerimenti_modifica", args=[a.pk, "p2"]), {"titolo": "Riepilogo alle 8", "testo": "Ogni mattina…"})
    assert _titoli(a)[2] == "Riepilogo alle 8" and len(_titoli(a)) == 4


def test_limiti(client, s):
    a = aree.personale(s["u"], s["az"])
    suggerimenti.assicura_propri(a)
    url = reverse("ai:suggerimenti_nuovo", args=[a.pk])
    r = client.post(url, {"titolo": "x" * 61, "testo": "t"})
    assert r.status_code == 200 and "60" in r.content.decode() and "HX-Trigger" not in r
    assert "4000" in client.post(url, {"titolo": "t", "testo": "x" * 4001}).content.decode()
    for i in range(4):
        client.post(url, {"titolo": f"S{i}", "testo": "t"})
    assert "Ci sono già 8 suggerimenti" in client.post(url, {"titolo": "Nono", "testo": "t"}).content.decode()
    assert SuggerimentoArea.objects.filter(area=a).count() == 8


def test_colleghi_in_sola_lettura(client, a):
    MembroArea.objects.create(progetto=a["area"], utente=a["bruno"])
    client.force_login(a["bruno"])
    elenco = client.get(reverse("ai:suggerimenti_area", args=[a["area"].pk])).content.decode()
    assert f"Li sceglie {aree.nome(a['u'])}, che ha creato l'area" in elenco and "Aggiungi suggerimento" not in elenco
    for nome, args in (("suggerimenti_nuovo", []), ("suggerimenti_elimina", ["p0"]), ("suggerimenti_sposta", ["p0"]),
                       ("suggerimenti_modifica", ["p0"])):
        assert client.post(reverse(f"ai:{nome}", args=[a["area"].pk, *args]), {"titolo": "x", "testo": "x"}).status_code == 404
    assert client.get(reverse("ai:suggerimenti_nuovo", args=[a["area"].pk])).status_code == 404
    assert not ProgettoChat.objects.get(pk=a["area"].pk).suggerimenti_propri


def test_senza_permesso_di_modifica(client, s):
    a = aree.personale(s["u"], s["az"])
    s["u"].user_permissions.remove(Permission.objects.get(codename="change_progettochat"))
    client.force_login(User.objects.get(pk=s["u"].pk))
    assert "Modifica suggerimenti" not in client.get(reverse("ai:chat")).content.decode()
    assert "Aggiungi suggerimento" not in client.get(reverse("ai:suggerimenti_area", args=[a.pk])).content.decode()
    assert client.post(reverse("ai:suggerimenti_elimina", args=[a.pk, "p0"])).status_code == 404


def test_area_di_altra_azienda_o_membro_tolto(client, a):
    altrove = ProgettoChat.objects.create(utente=a["u"], azienda=a["altra"], nome="Altrove")
    assert client.get(reverse("ai:suggerimenti_area", args=[altrove.pk])).status_code == 404
    assert client.post(reverse("ai:suggerimenti_elimina", args=[altrove.pk, "p0"])).status_code == 404
    client.force_login(a["bruno"])                                   # non (più) membro
    assert client.get(reverse("ai:suggerimenti_area", args=[a["area"].pk])).status_code == 404
    assert client.post(reverse("ai:suggerimenti_nascondi", args=[a["area"].pk]), {"chiave": "x"}).status_code == 404


def test_chiave_di_un_altra_area(client, s):
    a = aree.personale(s["u"], s["az"])
    b = ProgettoChat.objects.create(utente=s["u"], azienda=s["az"], nome="B", suggerimenti_propri=True)
    di_b = SuggerimentoArea.objects.create(area=b, titolo="Di B", testo="Di B")
    suggerimenti.assicura_propri(a)
    assert client.post(reverse("ai:suggerimenti_elimina", args=[a.pk, di_b.pk])).status_code == 404
    assert client.post(reverse("ai:suggerimenti_elimina", args=[a.pk, "zz"])).status_code == 404
    assert SuggerimentoArea.objects.filter(pk=di_b.pk).exists()


def test_piu_usati_nella_finestra_e_non_suggerire_piu(client, a):
    MembroArea.objects.create(progetto=a["area"], utente=a["bruno"])
    client.force_login(a["bruno"])
    _chiede(a["bruno"], a["area"], "Ticket aperti?", 2)
    k = suggerimenti.chiave("Ticket aperti?")
    elenco = client.get(reverse("ai:suggerimenti_area", args=[a["area"].pk])).content.decode()
    assert "Ticket aperti?" in elenco and "Non suggerire più" in elenco and "Fissa" not in elenco   # Bruno non fissa
    r = client.post(reverse("ai:suggerimenti_nascondi", args=[a["area"].pk]), {"chiave": k})
    assert r.status_code == 200 and r["HX-Trigger"] == "ai-suggerimenti-cambiati"
    assert suggerimenti.piu_usati(a["bruno"], a["area"]) == []
    assert "Suggerisci di nuovo le domande nascoste (1)" in r.content.decode()
    client.post(reverse("ai:suggerimenti_ripristina", args=[a["area"].pk]))
    assert len(suggerimenti.piu_usati(a["bruno"], a["area"])) == 1


def test_il_proprietario_puo_fissare(client, s):
    a = aree.personale(s["u"], s["az"])
    _chiede(s["u"], a, "Quanto ho venduto ieri?", 2)
    elenco = client.get(reverse("ai:suggerimenti_area", args=[a.pk])).content.decode()
    k = suggerimenti.chiave("Quanto ho venduto ieri?")
    assert f'{reverse("ai:suggerimenti_nuovo", args=[a.pk])}?usato={k}' in elenco


def test_finestra_nella_pagina(client, s):
    html = client.get(reverse("ai:chat")).content.decode()
    assert 'id="ai-sugg-dialogo"' in html and 'id="ai-sugg-corpo"' in html


# ---------- «Salva come suggerimento dell'area» e «Fissa» ----------

def test_salva_come_suggerimento_da_un_messaggio(client, s):
    a = aree.personale(s["u"], s["az"])
    c = _chiede(s["u"], a, "Prepara il riepilogo delle offerte aperte per cliente con importo e scadenza")
    m = c.messaggi.filter(ruolo=MessaggioChat.UTENTE).get()
    url = reverse("ai:suggerimenti_nuovo", args=[a.pk])
    pagina = client.get(reverse("ai:conversazione", args=[c.pk])).content.decode()
    assert f"{url}?messaggio={m.pk}" in pagina and "Salva come suggerimento" in pagina
    assert pagina.count("Salva come suggerimento") == 1                          # solo sui messaggi dell'utente
    form = client.get(url, {"messaggio": m.pk}).content.decode()
    assert m.testo in form and f'value="{suggerimenti.titolo_da(m.testo)}"' in form
    client.post(url, {"titolo": "Offerte aperte", "testo": m.testo})
    assert SuggerimentoArea.objects.filter(area=a, titolo="Offerte aperte", testo=m.testo).exists()


def test_salva_come_suggerimento_dopo_l_invio(client, s, settings):
    settings.AI_TURNI_SINCRONI = True
    a = aree.personale(s["u"], s["az"])
    c = _chiede(s["u"], a, "Prima domanda")
    r = client.post(reverse("ai:invia_conversazione", args=[c.pk]), {"testo": "Seconda domanda"}, HTTP_HX_REQUEST="true")
    nuovo = MessaggioChat.objects.get(testo="Seconda domanda")
    assert f'{reverse("ai:suggerimenti_nuovo", args=[a.pk])}?messaggio={nuovo.pk}' in r.content.decode()


def test_niente_bottone_per_il_membro_e_messaggi_altrui_404(client, a):
    MembroArea.objects.create(progetto=a["area"], utente=a["bruno"])
    c = _chiede(a["bruno"], a["area"], "Domanda di Bruno")
    client.force_login(a["bruno"])
    assert "Salva come suggerimento" not in client.get(reverse("ai:conversazione", args=[c.pk])).content.decode()
    client.force_login(a["u"])                                       # il proprietario non prende i messaggi di Bruno
    m = c.messaggi.filter(ruolo=MessaggioChat.UTENTE).get()
    assert client.get(reverse("ai:suggerimenti_nuovo", args=[a["area"].pk]), {"messaggio": m.pk}).status_code == 404
    risposta = c.messaggi.filter(ruolo=MessaggioChat.ASSISTENTE).get()
    mia = _chiede(a["u"], a["area"], "Mia")
    altra_area = _chiede(a["u"], aree.personale(a["u"], a["az"]), "Di un'altra area").messaggi.first()
    for pk in (risposta.pk, altra_area.pk, "x"):
        assert client.get(reverse("ai:suggerimenti_nuovo", args=[a["area"].pk]), {"messaggio": pk}).status_code == 404
    assert client.get(reverse("ai:suggerimenti_nuovo", args=[a["area"].pk]), {"messaggio": mia.messaggi.first().pk}).status_code == 200


def test_fissa_un_piu_usato(client, s):
    a = aree.personale(s["u"], s["az"])
    _chiede(s["u"], a, "Quanto ho venduto ieri?", 2)
    k = suggerimenti.chiave("Quanto ho venduto ieri?")
    url = reverse("ai:suggerimenti_nuovo", args=[a.pk])
    assert "Quanto ho venduto ieri?" in client.get(url, {"usato": k}).content.decode()
    assert client.get(url, {"usato": "0" * 64}).status_code == 404
    client.post(url, {"titolo": "Vendite di ieri", "testo": "Quanto ho venduto ieri?"})
    voci = suggerimenti.da_mostrare(s["u"], ProgettoChat.objects.get(pk=a.pk))
    assert [v.titolo for v in voci if v.tipo == "area"][-1] == "Vendite di ieri"
    assert all(v.tipo != "usato" for v in voci)                      # non compare due volte


# ---------- senza aree di lavoro, nella pagina dell'area, a sessione scaduta, «Ripristina i predefiniti», due schede ----------

SENZA_AREE = frozenset({"memoria", "pianificate"})


def _testo(html):
    """Il testo che si legge: senza script, tag e attributi (gli indirizzi contengono /area/, i campi textarea)."""
    return re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", " ", html, flags=re.S))


def test_senza_aree_di_lavoro_i_testi_non_parlano_di_area(client, s, monkeypatch):
    monkeypatch.setattr("core.funzioni.comprese", lambda slug: SENZA_AREE if slug == "ai" else None)
    a = aree.personale(s["u"], s["az"])
    _chiede(s["u"], a, "Quanto ho venduto ieri?", 2)
    for url in (reverse("ai:suggerimenti_area", args=[a.pk]), reverse("ai:suggerimenti_zona", args=[a.pk]),
                reverse("ai:suggerimenti_nuovo", args=[a.pk]), reverse("ai:suggerimenti_modifica", args=[a.pk, "p0"])):
        testo = _testo(client.get(url).content.decode())
        assert not re.search(r"\barea\b", testo, re.I), (url, testo)
    conversazione = client.get(reverse("ai:conversazione", args=[_chiede(s["u"], a, "Altra").pk])).content.decode()
    assert "Salva come suggerimento" in conversazione and "chat nuova nell'area" not in conversazione
    s["u"].user_permissions.remove(Permission.objects.get(codename="change_progettochat"))
    client.force_login(User.objects.get(pk=s["u"].pk))
    chat = client.get(reverse("ai:chat")).content.decode()
    assert reverse("ai:suggerimenti_area", args=[a.pk]) in chat and "Suggerimenti dell'area" not in chat


def test_nella_propria_area_senza_permesso_non_li_sceglie_un_altro(client, s):
    a = aree.personale(s["u"], s["az"])
    s["u"].user_permissions.remove(Permission.objects.get(codename="change_progettochat"))
    client.force_login(User.objects.get(pk=s["u"].pk))
    assert "Li sceglie" not in client.get(reverse("ai:suggerimenti_area", args=[a.pk])).content.decode()


def test_nella_pagina_dell_area_la_finestra_dice_dove_compaiono_i_predefiniti(client, a):
    area, nota = a["area"], "non in questa pagina"
    pagina = client.get(reverse("ai:progetto", args=[area.pk])).content.decode()
    assert f'{reverse("ai:suggerimenti_area", args=[area.pk])}?pagina=area' in pagina
    assert re.search(r'<dialog[^>]*id="ai-sugg-dialogo"[^>]*hx-vals=\'\{"pagina": "area"\}\'', pagina)
    assert 'hx-vals=\'{"pagina": "area"}\'' not in client.get(reverse("ai:chat")).content.decode()
    assert nota in client.get(reverse("ai:suggerimenti_area", args=[area.pk]), {"pagina": "area"}).content.decode()
    assert nota not in client.get(reverse("ai:suggerimenti_area", args=[area.pk])).content.decode()
    assert nota in client.post(reverse("ai:suggerimenti_ripristina", args=[area.pk]), {"pagina": "area"}).content.decode()
    MembroArea.objects.create(progetto=area, utente=a["bruno"])
    client.force_login(a["bruno"])                                   # anche il collega sa perché qui non le vede
    assert nota in client.get(reverse("ai:suggerimenti_area", args=[area.pk]), {"pagina": "area"}).content.decode()


def test_a_sessione_scaduta_la_finestra_manda_la_pagina_al_login(client, s):
    a = aree.personale(s["u"], s["az"])
    client.logout()
    chat = reverse("ai:chat")
    for metodo, url in (("get", reverse("ai:suggerimenti_area", args=[a.pk])),
                        ("get", reverse("ai:suggerimenti_zona", args=[a.pk])),
                        ("get", reverse("ai:suggerimenti_nuovo", args=[a.pk])),
                        ("post", reverse("ai:suggerimenti_nuovo", args=[a.pk])),
                        ("get", reverse("ai:suggerimenti_modifica", args=[a.pk, "p0"])),
                        ("post", reverse("ai:suggerimenti_modifica", args=[a.pk, "p0"]))):
        r = getattr(client, metodo)(url, HTTP_HX_REQUEST="true", HTTP_REFERER=f"http://testserver{chat}")
        assert (r.status_code, r.get("HX-Redirect")) == (204, redirect_to_login(chat)["Location"]), (metodo, url)
    r = client.get(reverse("ai:suggerimenti_nuovo", args=[a.pk]))   # aperta da sola: al login, poi non nel pezzo di pagina
    assert (r.status_code, r["Location"]) == (302, redirect_to_login("/")["Location"])


def test_ripristina_i_predefiniti(client, a):
    area = a["area"]
    suggerimenti.assicura_propri(area)
    SuggerimentoArea.objects.filter(area=area).delete()
    SuggerimentoArea.objects.create(area=area, titolo="Mio", testo="Mio")
    url = reverse("ai:suggerimenti_predefiniti", args=[area.pk])
    elenco = client.get(reverse("ai:suggerimenti_area", args=[area.pk])).content.decode()
    assert url in elenco and "Ripristina i predefiniti" in elenco
    assert client.get(url).status_code == 405
    r = client.post(url, HTTP_HX_REQUEST="true")
    assert r.status_code == 200 and r["HX-Trigger"] == "ai-suggerimenti-cambiati"
    area.refresh_from_db()
    assert not area.suggerimenti_propri and not area.suggerimenti.exists()
    assert "Sono quelli predefiniti" in r.content.decode() and url not in r.content.decode()
    assert [v.titolo for v in suggerimenti.da_mostrare(a["u"], area)] == suggerimenti.GENERALI


def test_ripristina_i_predefiniti_solo_il_proprietario(client, a):
    area = a["area"]
    suggerimenti.assicura_propri(area)
    MembroArea.objects.create(progetto=area, utente=a["bruno"])
    client.force_login(a["bruno"])
    assert "Ripristina i predefiniti" not in client.get(reverse("ai:suggerimenti_area", args=[area.pk])).content.decode()
    assert client.post(reverse("ai:suggerimenti_predefiniti", args=[area.pk])).status_code == 404
    assert ProgettoChat.objects.get(pk=area.pk).suggerimenti_propri


@pytest.mark.postgres
@pytest.mark.django_db(transaction=True)
def test_due_schede_insieme_non_superano_il_massimo():
    """Una richiesta che aggiunge l'ottavo è a metà (riga dell'area bloccata, ottavo inserito, non ancora confermato)
    quando arriva quella di un'altra scheda: deve aspettare e trovare la lista piena, non contarne 7 e arrivare a 9."""
    azienda = Azienda.objects.create(nome="Concorrenza")         # i test transazionali svuotano le tabelle
    anna = _utente("anna", azienda)
    area = ProgettoChat.objects.create(utente=anna, azienda=azienda, nome="A", suggerimenti_propri=True)
    for i in range(suggerimenti.MAX_PROPRI - 1):
        SuggerimentoArea.objects.create(area=area, titolo=f"S{i}", testo=f"S{i}", ordine=i)
    bloccata, conferma, esiti = threading.Event(), threading.Event(), {}

    def prima_scheda():
        try:
            with transaction.atomic():
                ProgettoChat.objects.select_for_update().get(pk=area.pk)
                SuggerimentoArea.objects.create(area=area, titolo="Ottavo", testo="Ottavo", ordine=7)
                bloccata.set()
                conferma.wait(10)
        finally:
            connection.close()

    def seconda_scheda():
        try:
            c = Client()
            c.force_login(anna)
            esiti["r"] = c.post(reverse("ai:suggerimenti_nuovo", args=[area.pk]), {"titolo": "Nono", "testo": "Nono"})
        finally:
            connection.close()

    prima = threading.Thread(target=prima_scheda)
    prima.start()
    assert bloccata.wait(10)
    seconda = threading.Thread(target=seconda_scheda)
    seconda.start()
    fine = time.monotonic() + 10                                  # finché la seconda non aspetta un lock
    while seconda.is_alive() and time.monotonic() < fine:
        with connection.cursor() as cur:
            cur.execute("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' AND datname = current_database()")
            if cur.fetchone()[0]:
                break
        time.sleep(0.05)
    conferma.set()
    prima.join()
    seconda.join()
    assert SuggerimentoArea.objects.filter(area=area).count() == suggerimenti.MAX_PROPRI
    assert "Ci sono già 8 suggerimenti" in esiti["r"].content.decode()
