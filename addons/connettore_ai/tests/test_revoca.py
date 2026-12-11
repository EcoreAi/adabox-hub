"""Un collegamento che la persona non potrebbe più creare si revoca: non riprende da solo quando l'azienda riaccende il
collegamento, quando il permesso torna o quando l'utente si riattiva. Per leggere di nuovo serve un consenso nuovo."""
from django.contrib.auth.models import Permission

from connettore_ai import lavori, oauth, stato
from connettore_ai.models import ChatCollegata, Token
from core import parametri
from core.models import Azienda

from .conftest import CLAUDE, DOCUMENTO_CLAUDE, consenti, persona, rinnova, rpc, scambia

PERMESSO = "add_chatcollegata"


def _revocato():
    return ChatCollegata.objects.get().revocato is not None


def _non_legge_piu(client, token):
    assert rpc(client, token["access_token"], "tools/list").status_code == 401
    assert rinnova(client, DOCUMENTO_CLAUDE, token["refresh_token"]).json()["error"] == "invalid_grant"


def test_spegnere_l_impostazione_revoca_subito(client, collegata, mario, azienda):
    parametri.scrivi("connettore_ai.attivo", False, azienda)
    collegamento = ChatCollegata.objects.get()
    assert collegamento.revocato is not None and collegamento.revocato_da is None and not Token.objects.exists()
    parametri.scrivi("connettore_ai.attivo", True, azienda)          # riaccesa: il collegamento di prima non riprende
    _non_legge_piu(client, collegata)
    client.force_login(mario)
    assert "Nessuna chat collegata" in client.get("/connettore_ai/").content.decode()


def test_togliere_il_valore_dell_azienda_revoca(client, collegata, azienda):
    """Dalla pagina delle impostazioni, spegnere la voce quando di partenza è spenta toglie il valore salvato."""
    parametri.togli("connettore_ai.attivo", azienda)
    assert _revocato()
    parametri.scrivi("connettore_ai.attivo", True, azienda)
    _non_legge_piu(client, collegata)


def test_spegnere_in_un_azienda_non_tocca_le_altre(client, mario, documenti, azienda):
    altra = Azienda.objects.create(nome="Altra Srl")
    parametri.scrivi("connettore_ai.attivo", True, altra)
    mario.profilo.aziende.add(altra)
    for a in (azienda, altra):
        scambia(client, DOCUMENTO_CLAUDE, CLAUDE, consenti(client, mario, DOCUMENTO_CLAUDE, CLAUDE, azienda=str(a.pk)))
    parametri.scrivi("connettore_ai.attivo", False, altra)
    assert ChatCollegata.objects.get(azienda=altra).revocato is not None
    assert ChatCollegata.objects.get(azienda=azienda).revocato is None


def test_permesso_tolto_revoca_alla_prima_richiesta(client, collegata, mario):
    mario.user_permissions.remove(Permission.objects.get(codename=PERMESSO))
    assert rpc(client, collegata["access_token"], "tools/list").status_code == 401
    assert _revocato() and not Token.objects.exists()
    mario.user_permissions.add(Permission.objects.get(codename=PERMESSO))     # il permesso torna: serve un consenso nuovo
    _non_legge_piu(client, collegata)


def test_permesso_tolto_revoca_al_rinnovo(client, collegata, mario):
    mario.user_permissions.remove(Permission.objects.get(codename=PERMESSO))
    r = rinnova(client, DOCUMENTO_CLAUDE, collegata["refresh_token"])
    assert r.status_code == 400 and r.json()["error"] == "invalid_grant"
    assert _revocato() and not Token.objects.exists()
    mario.user_permissions.add(Permission.objects.get(codename=PERMESSO))
    _non_legge_piu(client, collegata)


def test_azienda_tolta_alla_persona_revoca_alla_prima_richiesta(client, collegata, mario, azienda):
    mario.profilo.aziende.clear()
    assert rpc(client, collegata["access_token"], "tools/list").status_code == 401
    assert _revocato()
    mario.profilo.aziende.set([azienda])
    _non_legge_piu(client, collegata)


def test_utente_disattivato_revoca_subito(client, collegata, mario):
    mario.is_active = False
    mario.save()
    assert _revocato() and not Token.objects.exists()
    mario.is_active = True
    mario.save()
    _non_legge_piu(client, collegata)


def test_il_lavoro_periodico_revoca_i_collegamenti_non_piu_ammessi(client, collegata, mario, azienda, documenti):
    lucia = persona("lucia", azienda)
    scambia(client, DOCUMENTO_CLAUDE, CLAUDE, consenti(client, lucia, DOCUMENTO_CLAUDE, CLAUDE))
    assert lavori.revoca_non_ammessi() == "0 collegamenti revocati"
    mario.user_permissions.remove(Permission.objects.get(codename=PERMESSO))     # nessuna richiesta intanto
    assert lavori.revoca_non_ammessi() == "1 collegamenti revocati"
    assert ChatCollegata.objects.get(utente=mario).revocato is not None
    assert ChatCollegata.objects.get(utente=lucia).revocato is None
    mario.user_permissions.add(Permission.objects.get(codename=PERMESSO))
    _non_legge_piu(client, collegata)


def test_modulo_spento_o_licenza_scaduta_non_revocano(collegata, monkeypatch, azienda):
    """Valgono per tutta l'istanza e intanto il connettore non risponde: tornati, i collegamenti riprendono. Ciò che
    revoca, invece, revoca anche intanto."""
    monkeypatch.setattr(stato, "spento", lambda: True)
    assert oauth.collegamento_di(collegata["access_token"]) is None
    assert lavori.revoca_non_ammessi() == "0 collegamenti revocati"
    assert not _revocato()
    monkeypatch.setattr(stato, "spento", lambda: False)
    assert oauth.collegamento_di(collegata["access_token"]) is not None
    monkeypatch.setattr(stato, "spento", lambda: True)
    parametri.scrivi("connettore_ai.attivo", False, azienda)
    assert _revocato()


def test_togliere_un_indirizzo_o_i_programmi_locali_scollega_subito(client, mario, azienda, documenti):
    """Salvando «Programmi e indirizzi ammessi» si scollegano subito le chat collegate con un indirizzo tolto da «Altri
    indirizzi di ritorno ammessi» o con un programma sul computer quando non sono più ammessi; il messaggio dice
    quante. Le chat dei fornitori noti e quelle con un indirizzo ancora ammesso restano."""
    from django.contrib.auth.models import User
    from django.contrib.messages import get_messages

    from connettore_ai import clienti
    clienti.imposta("client_locali", True)
    clienti.imposta("ritorni_extra", "https://chat.cliente.it/oauth/cb https://altra.example/x/*")
    token = {}
    for nome, ritorno in (("tolto", "https://chat.cliente.it/oauth/cb"), ("resta", "https://altra.example/x/abc"),
                          ("locale", "http://127.0.0.1:47823/callback")):
        chat, _ = clienti.registra({"client_name": nome, "redirect_uris": [ritorno]})
        token[nome] = scambia(client, chat.client_id, ritorno, consenti(client, mario, chat.client_id, ritorno)).json()
    token["claude"] = scambia(client, DOCUMENTO_CLAUDE, CLAUDE, consenti(client, mario, DOCUMENTO_CLAUDE, CLAUDE)).json()
    admin = User.objects.create_superuser("globale", "globale@example.com", "pass12345!")
    admin.profilo.aziende.set([azienda])
    client.force_login(admin)

    def salva(**dati):
        r = client.post("/connettore_ai/ammessi/", dati)
        assert r.status_code == 302
        return [str(m) for m in get_messages(r.wsgi_request)][-1]

    def attive():
        return set(ChatCollegata.objects.filter(revocato__isnull=True).values_list("client__nome", flat=True))
    assert salva(ritorni_extra="https://altra.example/x/*") == (
        "Programmi e indirizzi ammessi salvati: valgono per tutte le aziende. Sono scollegate 2 chat collegate con "
        "programmi o indirizzi non più ammessi.")
    assert attive() == {"resta", "Claude"}
    tolte = ChatCollegata.objects.filter(client__nome__in=["tolto", "locale"])
    assert all(c.revocato_da == admin for c in tolte) and not Token.objects.filter(collegamento__in=tolte).exists()
    for nome in ("tolto", "locale"):
        assert rpc(client, token[nome]["access_token"], "tools/list").status_code == 401, nome
    assert rpc(client, token["resta"]["access_token"], "tools/list").status_code == 200
    assert salva(ritorni_extra="https://altra.example/x/*") == (
        "Programmi e indirizzi ammessi salvati: valgono per tutte le aziende.")
    assert salva(ritorni_extra="") == ("Programmi e indirizzi ammessi salvati: valgono per tutte le aziende. È scollegata"
                                       " 1 chat collegata con un programma o un indirizzo non più ammesso.")
    assert attive() == {"Claude"}
    assert rpc(client, token["claude"]["access_token"], "tools/list").status_code == 200
