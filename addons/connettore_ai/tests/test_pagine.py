import re
from datetime import timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from connettore_ai import lavori
from connettore_ai.models import ChatCollegata, Chiamata, ClientOAuth, Codice, Token
from core import parametri

from .conftest import (CLAUDE, DOCUMENTO_CLAUDE, MCP, chiama, consenti, persona, richiesta, rpc, scambia,
                       serve_contatti)


def test_indirizzi_alla_radice_dichiarati_dal_modulo():
    assert reverse("connettore_ai_mcp") == "/mcp"
    assert reverse("connettore_ai_metadati_risorsa") == "/.well-known/oauth-protected-resource/mcp"
    assert reverse("connettore_ai_metadati_server") == "/.well-known/oauth-authorization-server"
    assert reverse("connettore_ai:token") == "/connettore_ai/oauth/token"


def test_le_mie_chat_elenco_e_scollega(client, collegata, mario, azienda):
    chiama(client, collegata["access_token"], "data_e_ora")
    client.force_login(mario)
    html = client.get("/connettore_ai/").content.decode()
    assert MCP in html and "Claude" in html and "1 chiamate" in html and "tutte le app che vedi" in html
    assert "connectorUrl=https%3A%2F%2Fhub.esempio.it%2Fmcp" in html                        # il link che apre Claude già compilato
    collegamento = ChatCollegata.objects.get()
    altro = persona("lucia", azienda)
    client.force_login(altro)
    assert "Nessuna chat collegata" in client.get("/connettore_ai/").content.decode()
    assert client.post(f"/connettore_ai/scollega/{collegamento.pk}/").status_code == 404     # non è suo
    client.force_login(mario)
    assert client.get(f"/connettore_ai/scollega/{collegamento.pk}/").status_code == 405
    assert client.post(f"/connettore_ai/scollega/{collegamento.pk}/").status_code == 302
    collegamento.refresh_from_db()
    assert collegamento.revocato is not None and collegamento.revocato_da == mario and not Token.objects.exists()
    assert rpc(client, collegata["access_token"], "tools/list").status_code == 401
    assert "Nessuna chat collegata" in client.get("/connettore_ai/").content.decode()


@serve_contatti
def test_chat_collegate_con_il_nome_delle_app(client, mario, documenti):
    """In «Chat collegate» le app scelte hanno il nome che la persona ha spuntato nel consenso, non lo slug."""
    from core.models import Modulo
    from core.registry import modules
    Modulo.objects.update_or_create(slug="contatti", defaults={"nome": "Contatti", "etichetta": "Rubrica"})   # scelto dall'Admin
    client.force_login(mario)
    consenso = client.get("/connettore_ai/oauth/authorize", richiesta(DOCUMENTO_CLAUDE, CLAUDE)).content.decode()
    nome = next(a["label"] for a in modules.app_visibili(mario) if a["slug"] == "contatti")
    assert nome == "Rubrica" and 'value="contatti"' in consenso and "> Rubrica</label>" in consenso
    codice = consenti(client, mario, DOCUMENTO_CLAUDE, CLAUDE, quali="alcune", app=["contatti"])
    scambia(client, DOCUMENTO_CLAUDE, CLAUDE, codice)
    client.force_login(mario)
    html = client.get("/connettore_ai/").content.decode()
    assert "solo Rubrica" in html and "solo contatti" not in html


def _collegamento(utente, azienda, fornitore, ritorno, nome=""):
    chat = ClientOAuth.objects.create(client_id=f"cai_c_{ClientOAuth.objects.count()}", tipo=ClientOAuth.DCR, nome=nome,
                                      fornitore=fornitore, redirect_uris=[ritorno])
    return ChatCollegata.objects.create(azienda=azienda, utente=utente, client=chat, fornitore=fornitore)


def test_chat_con_un_ritorno_aggiunto_a_mano_o_sul_computer_con_il_loro_nome(client, mario, azienda, superuser):
    """«Chat collegate», il messaggio di «Scollega» e il nome del collegamento dicono il nome dichiarato dal client o, se
    non c'è, il dominio del ritorno aggiunto a mano, e «Programma sul tuo computer» per i programmi locali: mai le voci
    «Altro» e «Programma sul computer» dell'elenco dei fornitori. Per chi guarda i collegamenti degli altri il
    programma locale resta «sul computer di …»."""
    from django.contrib.messages import get_messages
    dominio = _collegamento(mario, azienda, "altro", "https://chat.cliente.it/oauth/cb")
    con_nome = _collegamento(mario, azienda, "altro", "https://altra.example/x/cb", nome="Chat del cliente")
    locale = _collegamento(mario, azienda, "locale", "http://127.0.0.1/callback", nome="Claude Code")
    client.force_login(mario)
    html = client.get("/connettore_ai/").content.decode()
    assert "<strong>chat.cliente.it</strong>" in html and "<strong>Chat del cliente</strong>" in html
    assert "<strong>Programma sul tuo computer</strong> · Claude Code" in html
    assert "<strong>Altro</strong>" not in html and "Programma sul computer" not in html
    assert [str(c) for c in (dominio, con_nome, locale)] == ["chat.cliente.it di mario", "Chat del cliente di mario",
                                                             "Programma sul computer di mario"]
    for collegamento, nome in ((dominio, "chat.cliente.it"), (locale, "Programma sul tuo computer")):
        r = client.post(f"/connettore_ai/scollega/{collegamento.pk}/")
        assert [str(m) for m in get_messages(r.wsgi_request)][-1] == (
            f"Chat «{nome}» scollegata: da adesso non legge più niente. Per pulizia toglila anche dall'elenco dei "
            "connettori della chat.")
    superuser.profilo.aziende.set([azienda])
    superuser.profilo.azienda_predefinita = azienda
    superuser.profilo.save()
    client.force_login(superuser)
    r = client.post(f"/connettore_ai/collegamenti/{con_nome.pk}/bottone/scollega/")
    assert [str(m) for m in get_messages(r.wsgi_request)][-1].startswith("Chat «Chat del cliente di mario» scollegata il ")


def test_pagina_quando_l_azienda_non_ha_acceso(client, mario, azienda):
    parametri.scrivi("connettore_ai.attivo", False, azienda)
    client.force_login(mario)
    html = client.get("/connettore_ai/").content.decode()
    assert "non ha acceso" in html and MCP not in html
    # la scheda delle impostazioni ha il nome del modulo (core.views.impostazioni), non quello del menu
    from core.registry import modules
    assert f"«Impostazioni», scheda «{modules.manifests_attivi()['connettore_ai'].name}»" in html
    assert "Chat AI esterne." not in html
    senza = User.objects.create_user("ospite", "o@example.com", "pass12345!")
    client.force_login(senza)
    assert client.get("/connettore_ai/").status_code == 403


def test_elenchi_dell_amministratore_in_sola_lettura(client, collegata, superuser, azienda):
    chiama(client, collegata["access_token"], "data_e_ora")
    superuser.profilo.aziende.set([azienda])
    superuser.profilo.azienda_predefinita = azienda
    superuser.profilo.save()
    client.force_login(superuser)
    collegamento = ChatCollegata.objects.get()
    for percorso in ("/connettore_ai/collegamenti/", "/connettore_ai/chiamate/", "/connettore_ai/client/",
                     f"/connettore_ai/collegamenti/{collegamento.pk}/", f"/connettore_ai/chiamate/{Chiamata.objects.get().pk}/"):
        assert client.get(percorso).status_code == 200, percorso
    assert client.get("/connettore_ai/collegamenti/nuovo/").status_code in (403, 404)
    assert client.post(f"/connettore_ai/collegamenti/{collegamento.pk}/bottone/scollega/").status_code == 302
    collegamento.refresh_from_db()
    assert collegamento.revocato_da == superuser
    assert rpc(client, collegata["access_token"], "tools/list").status_code == 401


def test_ultimo_uso_della_chat_conosciuta_a_ogni_lettura(client, collegata):
    """«Ultimo uso» di «Chat conosciute» segue le letture delle chat collegate, non solo i collegamenti nuovi."""
    due_giorni_fa = timezone.now() - timedelta(days=2)
    ClientOAuth.objects.update(ultimo_uso=due_giorni_fa)
    ChatCollegata.objects.update(ultimo_uso=due_giorni_fa)
    assert rpc(client, collegata["access_token"], "tools/list").status_code == 200
    assert ClientOAuth.objects.get().ultimo_uso > timezone.now() - timedelta(minutes=1)
    assert ChatCollegata.objects.get().ultimo_uso > timezone.now() - timedelta(minutes=1)


def test_chiamate_con_il_titolo_dello_strumento(client, collegata, superuser, azienda):
    """In «Chiamate» lo strumento ha il titolo che mostra la chat, nella lista e nella scheda."""
    chiama(client, collegata["access_token"], "data_e_ora")
    superuser.profilo.aziende.set([azienda])
    superuser.profilo.azienda_predefinita = azienda
    superuser.profilo.save()
    client.force_login(superuser)
    for percorso in ("/connettore_ai/chiamate/", f"/connettore_ai/chiamate/{Chiamata.objects.get().pk}/"):
        html = re.sub(r"<select.*?</select>", "", client.get(percorso).content.decode(), flags=re.S)   # filtri a parte
        assert "Data e ora" in html and ">data_e_ora<" not in html, percorso


def test_le_viste_del_connettore_non_arrivano_alle_chat(client, collegata, mario):
    from django.contrib.auth.models import Permission
    mario.user_permissions.add(*Permission.objects.filter(content_type__app_label="connettore_ai"))
    testo = chiama(client, collegata["access_token"], "elenco_viste")["content"][0]["text"]
    assert "connettore_ai" not in testo


def test_pulizia(collegata, mario, azienda):
    adesso = timezone.now()
    collegamento = ChatCollegata.objects.get()
    client_usato = collegamento.client
    mai_usato = ClientOAuth.objects.create(client_id="cai_c_vecchio", tipo=ClientOAuth.DCR, redirect_uris=[CLAUDE])
    recente = ClientOAuth.objects.create(client_id="cai_c_recente", tipo=ClientOAuth.DCR, redirect_uris=[CLAUDE])
    ClientOAuth.objects.filter(pk=mai_usato.pk).update(creato=adesso - timedelta(days=30))
    Codice.objects.update(scade=adesso - timedelta(days=2))
    Chiamata.objects.create(collegamento=collegamento, azienda=azienda, utente=mario, strumento="x", esito=Chiamata.FATTA)
    Chiamata.objects.update(creato=adesso - timedelta(days=400))
    lavori.pulisci()
    assert not Codice.objects.exists() and not Chiamata.objects.exists()
    assert set(ClientOAuth.objects.values_list("pk", flat=True)) == {client_usato.pk, recente.pk}
    assert ChatCollegata.objects.get().attivo and Token.objects.count() == 2
    # 90 giorni senza uso: i token scadono, il collegamento resta nello storico come scollegato
    Token.objects.update(scade=adesso - timedelta(seconds=1))
    ChatCollegata.objects.update(creato=adesso - timedelta(days=91))
    assert lavori.pulisci() == "1 collegamenti scaduti"
    assert not Token.objects.exists() and not ChatCollegata.objects.get().attivo
