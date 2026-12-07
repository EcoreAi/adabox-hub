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
