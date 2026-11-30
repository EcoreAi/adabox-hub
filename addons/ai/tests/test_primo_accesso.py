"""Il primo accesso alla Chat AI: stato, arrivo in chat, benvenuto, primi passi, preferenze, suggerimenti, giro."""
import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse

from ai import primo_accesso
from ai.models import Conversazione, Turno

PERMESSI_CHAT = ("view_conversazione", "add_conversazione")


def _utente(username, *codici):
    u = User.objects.create_user(username, f"{username}@example.com", "pass12345!")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="ai", codename__in=codici))
    return User.objects.get(pk=u.pk)


def _risposta(utente):
    c = Conversazione.objects.create(utente=utente, titolo="Prova", titolo_generato=True)
    return Turno.objects.create(conversazione=c, utente=utente, compito="chat", stato=Turno.COMPLETATO, testo="Fatto.")


@pytest.fixture
def lettore(db):
    return _utente("lettore", *PERMESSI_CHAT)


# ---------- stato e arrivo in chat ----------

def test_un_utente_nuovo_ha_tutto_aperto(lettore):
    s = primo_accesso.stato(lettore)
    assert s.benvenuto_chiuso is None and not s.primi_passi_nascosti and s.suggerimenti_visti == []


def test_chi_ha_gia_usato_la_chat_trova_tutto_chiuso(lettore):
    _risposta(lettore)
    s = primo_accesso.stato(lettore)
    assert s.benvenuto_chiuso is not None and s.primi_passi_nascosti
    assert s.suggerimenti_visti == list(primo_accesso.SUGGERIMENTI)


def test_il_benvenuto_si_chiude_alla_prima_risposta(lettore):
    s = primo_accesso.stato(lettore)
    assert primo_accesso.mostra_benvenuto(lettore, s)
    _risposta(lettore)
    assert not primo_accesso.mostra_benvenuto(lettore, s)
    s.refresh_from_db()
    assert s.benvenuto_chiuso is not None


def test_al_primo_login_si_arriva_in_chat(client, lettore):
    client.post(reverse("login"), {"username": "lettore", "password": "pass12345!"})
    risposta = client.get("/")
    assert risposta.status_code == 302 and risposta.url == reverse("ai:chat")


def test_chi_non_ha_la_chat_non_ci_arriva(client, db):
    _utente("senza")
    client.post(reverse("login"), {"username": "senza", "password": "pass12345!"})
    assert client.get("/").url != reverse("ai:chat")


# ---------- il benvenuto ----------

def _benvenuto(html):
    """Solo la sezione del benvenuto (la pagina contiene anche le frasi d'esempio del giro guidato)."""
    inizio = html.index('<section class="ai-benvenuto"')
    return html[inizio:html.index("</section>", inizio)]


@pytest.fixture
def capo(db, client):
    u = User.objects.create_superuser("capo", "capo@example.com", "pass12345!")
    client.force_login(u)
    return u


def test_il_benvenuto_c_e_per_chi_entra_la_prima_volta(client, lettore):
    client.force_login(lettore)
    html = client.get(reverse("ai:chat")).content.decode()
    assert 'class="ai-benvenuto"' in html and "sono Ada." in html and "data-giro-avvia" in html


def test_dopo_salta_il_benvenuto_non_torna(client, lettore):
    client.force_login(lettore)
    assert client.post(reverse("ai:salta_benvenuto")).status_code in (200, 204, 302)
    assert 'class="ai-benvenuto"' not in client.get(reverse("ai:chat")).content.decode()


def test_chi_c_era_gia_non_vede_il_benvenuto(client, lettore):
    _risposta(lettore)
    client.force_login(lettore)
    assert 'class="ai-benvenuto"' not in client.get(reverse("ai:chat")).content.decode()


def test_gli_esempi_vengono_dalle_app_con_dati(client, capo):
    from contatti.models import Contatto
    from core.models import Azienda
    Contatto.objects.create(azienda=Azienda.objects.get(pk=1), nome="Rossi Srl", cliente=True)
    html = _benvenuto(client.get(reverse("ai:chat")).content.decode())
    assert "Quanti clienti abbiamo?" in html and "Che cosa sai fare con i dati di AdaBox?" not in html


def test_senza_dati_gli_esempi_sono_domande_sulla_guida(client, capo):
    html = _benvenuto(client.get(reverse("ai:chat")).content.decode())
    assert "Che cosa sai fare con i dati di AdaBox?" in html and "Quanto abbiamo fatturato" not in html


def test_il_lettore_non_ha_l_esempio_della_pianificata(client, lettore, db):
    client.force_login(lettore)
    assert "riepilogo della settimana" not in client.get(reverse("ai:chat")).content.decode()
    capo = User.objects.create_superuser("capo2", "capo2@example.com", "pass12345!")
    client.force_login(capo)
    assert "riepilogo della settimana" in client.get(reverse("ai:chat")).content.decode()


# ---------- primi passi ----------

def _richiesta(utente):
    from types import SimpleNamespace
    return SimpleNamespace(user=utente)


def test_i_primi_passi_si_spuntano_dai_dati(db):
    from grafici.models import Grafico

    from ai.models import Artifact, MemoriaUtente, ProgettoChat
    from core.models import Azienda
    capo = User.objects.create_superuser("capo3", "capo3@example.com", "pass12345!")
    s = primo_accesso.stato(capo)
    passi = primo_accesso.primi_passi(_richiesta(capo), s)
    assert [p.chiave for p in passi] == ["domanda", "stella", "dashboard", "area", "preferenze"]
    assert not any(p.fatto for p in passi)
    t = _risposta(capo)
    Artifact.objects.create(conversazione=t.conversazione, turno=t, utente=capo, tipo="grafico", titolo="V", spec={}, dati={}, salvato=True)
    Grafico.objects.create(utente=capo, titolo="Vendite")
    ProgettoChat.objects.create(utente=capo, azienda=Azienda.objects.get(pk=1), nome="Offerte")
    MemoriaUtente.objects.create(utente=capo, azienda=Azienda.objects.get(pk=1), testo="Dammi del tu.")
    assert all(p.fatto for p in primo_accesso.primi_passi(_richiesta(capo), s))


def test_il_lettore_ha_solo_i_passi_che_puo_fare(lettore):
    passi = primo_accesso.primi_passi(_richiesta(lettore), primo_accesso.stato(lettore))
    assert [p.chiave for p in passi] == ["domanda", "stella", "preferenze"]
    assert passi[-1].titolo == "Le tue impostazioni"


def test_nascondi_toglie_la_lista(client, lettore):
    client.force_login(lettore)
    html = client.get(reverse("ai:chat")).content.decode()
    assert 'data-contenuto="primi-passi"' in html and "data-apri-primi-passi" in html
    client.post(reverse("ai:nascondi_primi_passi"))
    assert 'data-contenuto="primi-passi"' not in client.get(reverse("ai:chat")).content.decode()


def test_finiti_si_vedono_una_volta(lettore):
    s = primo_accesso.stato(lettore)
    fatti = [primo_accesso.Passo("domanda", "Fai la prima domanda", True, "")]
    assert primo_accesso.lista_visibile(s, fatti) is True
    assert primo_accesso.lista_visibile(s, fatti) is False


def test_chi_c_era_gia_non_li_vede(client, lettore):
    _risposta(lettore)
    client.force_login(lettore)
    assert 'data-contenuto="primi-passi"' not in client.get(reverse("ai:chat")).content.decode()


def test_la_lista_si_puo_riavere_dalla_guida(client, lettore):
    client.force_login(lettore)
    client.post(reverse("ai:nascondi_primi_passi"))
    html = client.get(reverse("ai:chat") + "?primi_passi=1").content.decode()
    assert 'data-contenuto="primi-passi"' in html and "Rimetti nella barra" in html
    client.post(reverse("ai:mostra_primi_passi"))
    assert 'data-contenuto="primi-passi"' in client.get(reverse("ai:chat")).content.decode()


# ---------- le tue preferenze ----------

PERMESSI_MEMORIA = (*PERMESSI_CHAT, "view_memoriautente", "add_memoriautente")


@pytest.fixture
def con_due_aziende(db):
    from core.models import Azienda
    u = _utente("marta", *PERMESSI_MEMORIA)
    seconda = Azienda.objects.create(nome="Seconda Srl", partita_iva="09999999999", attiva=True)
    u.profilo.aziende.set([Azienda.objects.get(pk=1), seconda])
    return u, [Azienda.objects.get(pk=1), seconda]


def _testi(utente, azienda):
    from ai.models import MemoriaUtente
    return set(MemoriaUtente.objects.filter(utente=utente, azienda=azienda).values_list("testo", flat=True))


def test_le_preferenze_diventano_ricordi_in_ogni_azienda(con_due_aziende):
    from ai import preferenze
    u, aziende = con_due_aziende
    preferenze.salva(u, primo_accesso.stato(u), "acquisti", "brevi", "tu")
    for a in aziende:
        assert _testi(u, a) == {"Mi occupo di: acquisti.", "Voglio risposte brevi e dirette.", "Dammi del tu."}


def test_salvare_di_nuovo_sostituisce_i_ricordi_del_pannello(con_due_aziende):
    from ai import preferenze
    u, aziende = con_due_aziende
    s = primo_accesso.stato(u)
    preferenze.salva(u, s, "acquisti", "brevi", "tu")
    preferenze.salva(u, s, "", "dettagliate", "lei")
    assert _testi(u, aziende[1]) == {"Voglio risposte dettagliate.", "Dammi del lei."}


def test_i_ricordi_scritti_a_mano_restano(con_due_aziende):
    from ai import preferenze
    from ai.models import MemoriaUtente
    u, aziende = con_due_aziende
    MemoriaUtente.objects.create(utente=u, azienda=aziende[0], testo="Lavoro a Cagliari.")
    MemoriaUtente.objects.create(utente=u, azienda=aziende[0], testo="Dammi del tu.")
    s = primo_accesso.stato(u)
    preferenze.salva(u, s, "", "brevi", "tu")
    preferenze.salva(u, s, "", "brevi", "tu")
    testi = list(MemoriaUtente.objects.filter(utente=u, azienda=aziende[0]).values_list("testo", flat=True))
    assert "Lavoro a Cagliari." in testi and testi.count("Dammi del tu.") == 1


def test_senza_memoria_solo_i_collegamenti(client, lettore):
    client.force_login(lettore)
    html = client.get(reverse("ai:preferenze")).content.decode()
    assert "Ti do del tu o del lei?" not in html and "Verifica in due passaggi" in html
    client.post(reverse("ai:preferenze"))
    lettore.refresh_from_db()
    assert primo_accesso.stato(lettore).preferenze_fatte is not None


def test_la_pagina_riapre_con_le_risposte_date(client, con_due_aziende):
    u, _ = con_due_aziende
    client.force_login(u)
    risposta = client.post(reverse("ai:preferenze"), {"occupazione": "vendite", "risposte": "spiegate", "tu_lei": "lei"})
    assert risposta.status_code == 302
    html = client.get(reverse("ai:preferenze")).content.decode()
    assert 'value="lei" checked' in html and 'value="spiegate" checked' in html and 'value="vendite"' in html


# ---------- suggerimenti al momento giusto ----------

def _risposta_con_grafico(utente, conversazione=None):
    from ai.models import Artifact, MessaggioChat
    c = conversazione or Conversazione.objects.create(utente=utente, titolo="Prova", titolo_generato=True)
    t = Turno.objects.create(conversazione=c, utente=utente, compito="chat", stato=Turno.COMPLETATO, testo="Ecco il grafico.")
    MessaggioChat.objects.create(conversazione=c, ruolo=MessaggioChat.UTENTE, testo="Fammi un grafico")
    m = MessaggioChat.objects.create(conversazione=c, ruolo=MessaggioChat.ASSISTENTE, testo="Ecco il grafico.", turno=t)
    Artifact.objects.create(conversazione=c, turno=t, utente=utente, tipo="grafico", titolo="Vendite", spec={}, dati={})
    return c, m


def test_sotto_il_primo_grafico_il_suggerimento_della_stella(client, lettore):
    primo_accesso.stato(lettore)                                     # entrato prima di avere risposte: è nuovo
    c, _ = _risposta_con_grafico(lettore)
    client.force_login(lettore)
    html = client.get(reverse("ai:conversazione", args=[c.pk])).content.decode()
    assert html.count('class="ai-suggerimento"') == 1 and "Salvalo con la stella" in html


def test_ho_capito_non_lo_fa_tornare(client, lettore):
    primo_accesso.stato(lettore)
    c, _ = _risposta_con_grafico(lettore)
    client.force_login(lettore)
    client.post(reverse("ai:suggerimento_visto", args=["grafico"]))
    assert 'class="ai-suggerimento"' not in client.get(reverse("ai:conversazione", args=[c.pk])).content.decode()


def test_solo_sull_ultima_risposta(client, lettore):
    primo_accesso.stato(lettore)
    c, primo = _risposta_con_grafico(lettore)
    _, ultimo = _risposta_con_grafico(lettore, c)
    client.force_login(lettore)
    html = client.get(reverse("ai:conversazione", args=[c.pk])).content.decode()
    assert html.count('class="ai-suggerimento"') == 1
    assert html.index('class="ai-suggerimento"') > html.index(f'data-messaggio="{ultimo.pk}"')


def test_chi_c_era_gia_non_vede_suggerimenti(client, lettore):
    c, _ = _risposta_con_grafico(lettore)                           # risposte prima del primo accesso: c'era già
    client.force_login(lettore)
    assert 'class="ai-suggerimento"' not in client.get(reverse("ai:conversazione", args=[c.pk])).content.decode()


# ---------- giro guidato ----------

def test_le_tappe_seguono_la_persona(lettore):
    from types import SimpleNamespace

    from ai import giro
    from core.models import Azienda
    azienda = Azienda.objects.get(pk=1)
    tappe = giro.passi(SimpleNamespace(user=lettore, azienda=azienda), con_aree=False)
    assert [t["chiave"] for t in tappe] == ["campo", "pulsanti", "fonti", "grafici", "preferiti"]
    assert "Salva in Analisi" not in [v["nome"] for t in tappe for v in t["voci"]]
    capo = User.objects.create_superuser("capo4", "capo4@example.com", "pass12345!")
    tappe = giro.passi(SimpleNamespace(user=capo, azienda=azienda), con_aree=True)
    assert [t["chiave"] for t in tappe][-1] == "aree"
    assert "Salva in Analisi" in [v["nome"] for t in tappe for v in t["voci"]]


def test_con_giro_1_la_chat_parte_con_il_giro(client, lettore):
    import re
    client.force_login(lettore)
    radice = re.compile(r'<div class="ai-chat[^>]*>')
    html = client.get(reverse("ai:chat") + "?giro=1").content.decode()
    assert re.search(r"\sdata-giro\b", radice.search(html).group(0))
    assert 'id="ai-giro"' in html and 'id="ai-giro-esempio"' in html and "ai/giro.js" in html
    senza = client.get(reverse("ai:chat")).content.decode()
    assert not re.search(r"\sdata-giro\b", radice.search(senza).group(0))


def test_il_giro_visto_si_registra(client, lettore):
    client.force_login(lettore)
    assert client.post(reverse("ai:giro_visto")).status_code == 204
    lettore.refresh_from_db()
    assert primo_accesso.stato(lettore).giro_visto is not None


# ---------- dalla revisione del ramo ----------

def test_dal_sito_al_login_e_poi_in_chat(client, lettore):
    """Chi apre l'indirizzo dell'hub va al login con next=/: è la prima pagina, non un link preciso. Anche se chi
    amministra ha scelto per lei un'altra prima pagina, la prima volta arriva nella chat."""
    lettore.profilo.prima_pagina = "core:dashboard"
    lettore.profilo.save()
    risposta = client.get("/")
    assert risposta.status_code == 302 and "next=/" in risposta.url
    client.post(reverse("login") + "?next=/", {"username": "lettore", "password": "pass12345!", "next": "/"})
    assert client.get("/").url == reverse("ai:chat")


def _tappe_della_pagina(html):
    import json
    import re
    return json.loads(re.search(r'<script id="ai-giro" type="application/json">(.*?)</script>', html, re.S).group(1))["passi"]


def test_il_giro_del_lettore_non_ha_le_aree_nella_pagina_vera(client, lettore):
    client.force_login(lettore)
    tappe = _tappe_della_pagina(client.get(reverse("ai:chat") + "?giro=1").content.decode())
    assert "aree" not in [t["chiave"] for t in tappe]
    assert "Salva in Analisi" not in {v["nome"] for t in tappe for v in t["voci"]}


def test_senza_grafici_in_licenza_niente_esempio_del_grafico(client, capo, monkeypatch):
    from contatti.models import Contatto
    from core.models import Azienda
    Contatto.objects.create(azienda=Azienda.objects.get(pk=1), nome="Rossi Srl", cliente=True)
    monkeypatch.setattr("core.funzioni.comprese", lambda slug: frozenset({"memoria", "pianificate", "aree_di_lavoro"}) if slug == "ai" else None)
    html = _benvenuto(client.get(reverse("ai:chat")).content.decode())
    assert "Fammi un grafico" not in html and "Quanti clienti abbiamo?" in html


def test_il_lettore_senza_dati_non_ha_la_domanda_sul_primo_cliente(client, lettore):
    client.force_login(lettore)
    html = _benvenuto(client.get(reverse("ai:chat")).content.decode())
    assert "Come inserisco il primo cliente?" not in html and "Che cosa sai fare con i dati di AdaBox?" in html


def test_nessun_suggerimento_fuori_dalla_chat(client, lettore):
    """«Chiedi ad Ada» mostra le risposte nella pagina di un'app con lo stesso flusso: lì «Ho capito» ricaricherebbe la
    pagina e farebbe perdere ciò che si stava scrivendo."""
    from django.test import RequestFactory

    from ai.models import MessaggioChat
    primo_accesso.stato(lettore)
    c, m = _risposta_con_grafico(lettore)
    richiesta = RequestFactory().get(reverse("ai:flusso", args=[m.turno_id]), HTTP_REFERER="http://testserver/vendite/ordini/3/modifica/")
    richiesta.user = lettore
    from django.urls import resolve
    richiesta.resolver_match = resolve(richiesta.path)
    assert primo_accesso.suggerimento(richiesta, MessaggioChat.objects.get(pk=m.pk)) is None
    richiesta = RequestFactory().get(reverse("ai:flusso", args=[m.turno_id]), HTTP_REFERER=f"http://testserver/ai/chat/{c.pk}/")
    richiesta.user = lettore
    richiesta.resolver_match = resolve(richiesta.path)
    assert primo_accesso.suggerimento(richiesta, MessaggioChat.objects.get(pk=m.pk)) is not None


def test_un_ricordo_corretto_a_mano_non_si_cancella(con_due_aziende):
    from ai import preferenze
    from ai.models import MemoriaUtente
    u, aziende = con_due_aziende
    s = primo_accesso.stato(u)
    preferenze.salva(u, s, "acquisti", "brevi", "tu")
    MemoriaUtente.objects.filter(utente=u, azienda=aziende[0], testo="Mi occupo di: acquisti.").update(
        testo="Mi occupo degli acquisti di materie prime e dei rapporti con i fornitori esteri.")
    preferenze.salva(u, primo_accesso.stato(u), "acquisti", "brevi", "lei")
    testi = _testi(u, aziende[0])
    assert "Mi occupo degli acquisti di materie prime e dei rapporti con i fornitori esteri." in testi
    assert "Dammi del lei." in testi and "Dammi del tu." not in testi


def test_mostra_di_nuovo_apre_la_lista(client, lettore):
    client.force_login(lettore)
    client.post(reverse("ai:nascondi_primi_passi"))
    assert 'data-apri-primi-passi="forza"' in client.get(reverse("ai:chat") + "?primi_passi=1").content.decode()


def test_i_primi_passi_non_si_calcolano_per_chi_li_ha_chiusi(client, lettore, monkeypatch):
    _risposta(lettore)                                               # c'era già: lista chiusa per sempre
    client.force_login(lettore)
    monkeypatch.setattr(primo_accesso, "primi_passi", lambda *a: (_ for _ in ()).throw(AssertionError("calcolati")))
    assert client.get(reverse("ai:chat")).status_code == 200
