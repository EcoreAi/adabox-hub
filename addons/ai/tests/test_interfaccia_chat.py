"""Interfaccia della chat (revisione del 27/11/2026, pacchetto 7).

- 7 gestori e 4 script in linea: con la Content-Security-Policy applicata non girerebbero (il cestino eliminerebbe
  senza chiedere, il lucchetto renderebbe riservata senza chiedere, la tendina «Area» non farebbe nulla).
- La chat non caricava rete.js: un invio fallito non diceva niente.
- Con il processo che rispondeva riavviato, la chat restava su «Sto pensando» per sempre.
- Due Invio di fila nella chat nuova creavano due chat con due risposte pagate.
- I link interni delle risposte, dei grafici e delle tabelle si aprivano in una scheda nuova, senza «Torna alla chat».
- «Rigenera» cancellava subito grafici e proposte della risposta, senza chiedere."""
import datetime
import re
from decimal import Decimal
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.utils import timezone

from ai import markdown
from ai.models import AnelloCatena, Artifact, Conversazione, MessaggioChat, Modello, Profilo, Provider, Turno

RADICE = Path(settings.BASE_DIR)
TEMPLATE = sorted((RADICE / "addons" / "ai" / "templates").rglob("*.html")) + [RADICE / "theme" / "templates" / "theme" / "base.html"]


def test_nessun_gestore_o_script_in_linea():
    in_linea = re.compile(r"\son[a-z]+\s*=\s*[\"']", re.IGNORECASE)
    script = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>", re.IGNORECASE)
    trovati = [f"{p.relative_to(RADICE)}: {m.group(0)}" for p in TEMPLATE for m in [*in_linea.finditer(p.read_text()), *script.finditer(p.read_text())]]
    assert trovati == []


@pytest.fixture
def scena(db, client):
    provider = Provider.objects.create(nome="Finto", tipo="finto", locale=True)
    m = Modello.objects.create(provider=provider, id_api="finto-1", etichetta="Finto", prezzo_input=Decimal(1), prezzo_output=Decimal(1))
    AnelloCatena.objects.create(profilo=Profilo.objects.create(nome="chat", compito="chat"), modello=m, ordine=1)
    u = User.objects.create_superuser("anna", "anna@example.com", "x")
    client.force_login(u)
    return {"u": u, "client": client, "c": Conversazione.objects.create(utente=u, titolo="Prova", titolo_generato=True)}


def test_la_chat_carica_rete_js_e_non_manda_due_volte_lo_stesso_messaggio(scena):
    pagina = scena["client"].get("/ai/chat/").content.decode()
    assert "theme/rete" in pagina
    composer = pagina[pagina.index('class="ai-composer"'):][:600]
    assert 'hx-sync="this:drop"' in composer


def test_una_risposta_rimasta_appesa_si_chiude_e_lo_dice(scena):
    from ai import flusso
    t = Turno.objects.create(conversazione=scena["c"], utente=scena["u"], testo="Sto controllando gli ordini")
    Turno.objects.filter(pk=t.pk).update(battito=timezone.now() - datetime.timedelta(minutes=30))
    eventi, finito = flusso._passo(t.pk, flusso._Stato())
    t.refresh_from_db()
    assert finito and t.stato == Turno.INTERROTTO
    messaggio = MessaggioChat.objects.get(conversazione=scena["c"], ruolo=MessaggioChat.ASSISTENTE)
    assert "Sto controllando gli ordini" in messaggio.testo and "Rigenera" in messaggio.testo


def test_i_link_interni_della_risposta_si_aprono_nella_stessa_finestra_con_torna_alla_chat():
    html = str(markdown.rendi("Vedi l'[ordine 12](/vendite/ordini/12/) e la [guida](https://www.esempio.it/guida).", ritorno=7))
    interno = html[html.index('<a href="/vendite'):].split(">", 1)[0]
    assert 'href="/vendite/ordini/12/?da_chat=7"' in interno and "target" not in interno
    esterno = html[html.index('<a href="https'):].split(">", 1)[0]
    assert 'target="_blank"' in esterno
    assert 'href="/vendite/ordini/12/"' in str(markdown.rendi("[ordine 12](/vendite/ordini/12/)"))   # fuori dalla chat: com'era


def test_grafici_e_tabelle_si_aprono_nella_stessa_finestra():
    for nome in ("_elenco_artifact.html", "_artifact_tabella.html", "_albero_voce.html", "chat.html"):
        testo = (RADICE / "addons" / "ai" / "templates" / "ai" / nome).read_text()
        assert not re.search(r"""ai:artifact[^>]*target="_blank"|link \}\}" target="_blank"|chiave == "artifact" %\} target""", testo), nome


def test_rigenera_chiede_conferma_se_la_risposta_ha_grafici(scena):
    t = Turno.objects.create(conversazione=scena["c"], utente=scena["u"], stato=Turno.COMPLETATO, testo="Ecco il grafico.")
    MessaggioChat.objects.create(conversazione=scena["c"], ruolo=MessaggioChat.UTENTE, testo="Fammi un grafico")
    MessaggioChat.objects.create(conversazione=scena["c"], ruolo=MessaggioChat.ASSISTENTE, testo="Ecco il grafico.", turno=t)
    Artifact.objects.create(conversazione=scena["c"], turno=t, utente=scena["u"], tipo="grafico", titolo="Vendite", spec={}, dati={})
    pagina = scena["client"].get(f"/ai/chat/{scena['c'].pk}/").content.decode()
    rigenera = pagina[pagina.index('class="ai-rigenera"'):][:400]
    assert "data-conferma" in rigenera


# ---------- dalla revisione del diff ----------

def test_un_link_con_le_virgolette_non_esce_dall_indirizzo():
    html = str(markdown.rendi('[x](/a"onmouseover="alert(document.cookie"x)', ritorno=7))
    assert 'onmouseover="' not in html


def test_la_fonte_citata_si_apre_anche_con_torna_alla_chat():
    from ai.pagine import _senza_ritorno
    assert _senza_ritorno("/documenti/5/?da_chat=7") == "/documenti/5/"
    assert _senza_ritorno("/vendite/ordini/?f_stato=a&da_chat=7") == "/vendite/ordini/?f_stato=a"
    assert _senza_ritorno("/vendite/ordini/?da_chat=7&f_stato=a") == "/vendite/ordini/?f_stato=a"


def test_un_titolo_interrotto_non_aggiunge_avvisi_a_una_risposta_finita(scena):
    from ai import motore
    t = Turno.objects.create(conversazione=scena["c"], utente=scena["u"], compito="titoli")
    Turno.objects.filter(pk=t.pk).update(battito=timezone.now() - datetime.timedelta(minutes=30))
    motore.segna_interrotti(scena["c"])
    assert not MessaggioChat.objects.filter(conversazione=scena["c"]).exists()


def test_l_avviso_di_una_risposta_appesa_compare_una_volta_sola(scena):
    from ai import motore
    t = Turno.objects.create(conversazione=scena["c"], utente=scena["u"], testo="Parziale")
    Turno.objects.filter(pk=t.pk).update(battito=timezone.now() - datetime.timedelta(minutes=30))
    vecchio = Turno.objects.get(pk=t.pk)
    motore.segna_interrotti(scena["c"])
    Turno.objects.filter(pk=t.pk).update(stato=Turno.IN_CORSO)          # un secondo chiamante l'aveva letto prima
    Turno.objects.filter(pk=t.pk).update(stato=Turno.INTERROTTO)
    from ai.motore import turni
    qs_vecchio = [vecchio]
    for x in qs_vecchio:                                                # rifà il giro con la copia letta prima
        assert not Turno.objects.filter(pk=x.pk, stato=Turno.IN_CORSO).update(stato=Turno.INTERROTTO)
    assert MessaggioChat.objects.filter(conversazione=scena["c"]).count() == 1


def test_larghezza_e_app_ricordate_prima_che_la_pagina_si_disegni(scena):
    """Ricaricando la chat, per un attimo si vedeva la colonna stretta e le icone delle app aperte: la larghezza scelta e
    le icone nascoste le rimetteva chat.js, che parte dopo il disegno. Uno script sincrono nel <head> le rimette prima."""
    html = scena["client"].get("/ai/chat/").content.decode()
    testa = html[:html.index("</head>")]
    tag = re.search(r'<script src="[^"]*ai/chat_avvio\.js[^"]*"[^>]*>', testa)
    assert tag and "defer" not in tag.group(0) and "async" not in tag.group(0)
    css = (RADICE / "addons" / "ai" / "static" / "ai" / "chat.css").read_text()
    assert "html[data-ai-ambiti-nascosti] .ai-ambiti-griglia" in css and "var(--ai-larghezza-salvata" in css
