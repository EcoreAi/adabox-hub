"""Chi può fare che cosa: «Sola lettura» legge e basta; la pagina Canali crea solo canali veri, con chi li crea dentro."""
import pytest
from django.contrib.auth.models import Group, Permission, User
from django.urls import reverse

from core import ruoli
from core.registry import modules
from discuss import chiamate, livechat, servizi
from discuss.models import Canale, Chiamata, ConversazioneEsterna, Iscrizione, Messaggio, Reazione, Sportello


def _utente(nome, *permessi):
    u = User.objects.create_user(nome, f"{nome}@example.com", "x", first_name=nome.capitalize())
    u.user_permissions.set(Permission.objects.filter(content_type__app_label="discuss", codename__in=permessi))
    return User.objects.get(pk=u.pk)


def _sola_lettura(nome):
    """Una persona con il livello «Sola lettura» di Discuss: il gruppo che il kernel costruisce per quel livello."""
    manifest = modules.manifests_attivi()["discuss"]
    ruoli.gruppi_del_kernel(manifest)
    u = User.objects.create_user(nome, f"{nome}@example.com", "x", first_name=nome.capitalize())
    u.groups.set(Group.objects.filter(name__in=ruoli.gruppi_per_livello(manifest, ruoli.LETTURA)))
    return User.objects.get(pk=u.pk)


@pytest.fixture
def scena(db):
    anna = _utente("anna", "view_canale", "add_canale", "view_messaggio", "add_messaggio")
    carla = _utente("carla", "view_canale", "add_canale", "view_messaggio", "add_messaggio")
    lia = _sola_lettura("lia")
    assert lia.has_perm("discuss.view_canale") and not lia.has_perm("discuss.add_messaggio")
    privato = servizi.crea_canale("riservato", Canale.PRIVATO, anna, [lia])
    pubblico = servizi.crea_canale("piazza", Canale.PUBBLICO, anna)
    gestito = servizi.crea_canale("suo", Canale.PRIVATO, anna, [lia])
    servizi.cambia_ruolo(gestito, lia, Iscrizione.AMMINISTRATORE)            # amministratrice del canale, ma legge e basta
    m = servizi.invia(privato, anna, "Domanda")
    mio = servizi.invia(privato, lia, "Scritto quando poteva")
    diretto = servizi.diretto([anna, lia])
    sportello = Sportello.objects.create(nome="Assistenza")
    sportello.operatori.add(lia)
    chat = livechat.crea_conversazione(sportello, "Mario", "sito", False).canale
    return {"anna": anna, "carla": carla, "lia": lia, "privato": privato, "pubblico": pubblico, "gestito": gestito,
            "m": m, "mio": mio, "diretto": diretto, "chat": chat}


# (url, dati, controllo che nulla sia cambiato)
AZIONI = {
    "invita": (lambda s: reverse("discuss:invita", args=[s["privato"].pk]), lambda s: {"utenti": [s["carla"].pk]},
               lambda s: not s["privato"].iscrizioni.filter(utente=s["carla"]).exists()),
    "diretto": (lambda s: reverse("discuss:diretto"), lambda s: {"utenti": [s["carla"].pk]},
                lambda s: servizi.diretto([s["lia"], s["carla"]], crea=False) is None),
    "gruppo": (lambda s: reverse("discuss:gruppo", args=[s["diretto"].pk]), lambda s: {"utenti": [s["carla"].pk]},
               lambda s: Canale.objects.filter(tipo=Canale.DIRETTO).count() == 1),
    "entra": (lambda s: reverse("discuss:entra", args=[s["pubblico"].pk]), lambda s: {},
              lambda s: servizi.iscrizione(s["lia"], s["pubblico"]) is None),
    "reazione": (lambda s: reverse("discuss:reazione", args=[s["m"].pk]), lambda s: {"emoji": "👍"},
                 lambda s: not Reazione.objects.exists()),
    "fissa": (lambda s: reverse("discuss:fissa", args=[s["m"].pk]), lambda s: {},
              lambda s: Messaggio.objects.get(pk=s["m"].pk).fissato_il is None),
    "modifica": (lambda s: reverse("discuss:modifica", args=[s["mio"].pk]), lambda s: {"corpo": "Cambiato"},
                 lambda s: Messaggio.objects.get(pk=s["mio"].pk).corpo == "Scritto quando poteva"),
    "chiamata": (lambda s: reverse("discuss:chiama", args=[s["privato"].pk]), lambda s: {"video": "0"},
                 lambda s: not Chiamata.objects.exists()),
    "chiudi la chat": (lambda s: reverse("discuss:lc_chiudi", args=[s["chat"].pk]), lambda s: {},
                       lambda s: not Canale.objects.get(pk=s["chat"].pk).archiviato),
    "prendi in carico": (lambda s: reverse("discuss:lc_assegna", args=[s["chat"].pk]), lambda s: {"utente": s["lia"].pk},
                         lambda s: ConversazioneEsterna.objects.get(canale=s["chat"]).assegnata_a_id is None),
    "impostazioni": (lambda s: reverse("discuss:impostazioni", args=[s["gestito"].pk]),
                     lambda s: {"nome": "rinominato", "tipo": "pubblico"},
                     lambda s: Canale.objects.get(pk=s["gestito"].pk).nome == "suo"),
    "togli": (lambda s: reverse("discuss:togli", args=[s["gestito"].pk]), lambda s: {"utente": s["anna"].pk},
              lambda s: s["gestito"].iscrizioni.filter(utente=s["anna"]).exists()),
}


@pytest.mark.parametrize("nome", list(AZIONI))
def test_sola_lettura_non_cambia_niente(client, scena, nome):
    url, dati, invariato = AZIONI[nome]
    client.force_login(scena["lia"])
    r = client.post(url(scena), dati(scena))
    assert r.status_code == 403
    assert invariato(scena)


def test_sola_lettura_non_apre_messaggi_diretti_nuovi_ma_legge_quelli_che_ha(client, scena):
    client.force_login(scena["lia"])
    r = client.get(reverse("discuss:con", args=["carla"]), follow=True)
    assert servizi.diretto([scena["lia"], scena["carla"]], crea=False) is None
    assert "per cominciarne uno serve poter scrivere messaggi" in r.content.decode()
    r = client.get(reverse("discuss:con", args=["anna"]))
    assert r.url == reverse("discuss:canale", args=[scena["diretto"].pk])


def test_sola_lettura_non_vede_i_pulsanti_che_non_puo_usare(client, scena):
    client.force_login(scena["lia"])
    html = client.get(reverse("discuss:canale", args=[scena["privato"].pk])).content.decode()
    for testo in ("Chiamata audio", "Videochiamata", "data-reagisci", "Fissa nel canale", "Crea attività o record…",
                  reverse("discuss:modifica", args=[scena["mio"].pk]), "Nuovo messaggio diretto"):
        assert testo not in html, testo
    assert "Domanda" in html                                                     # legge
    info = client.get(reverse("discuss:info", args=[scena["privato"].pk])).content.decode()
    assert "Aggiungi persone" not in info and "Le tue notifiche" in info
    assert "Crea un gruppo con altre persone" not in client.get(reverse("discuss:info", args=[scena["diretto"].pk])).content.decode()
    assert "Impostazioni del canale" not in client.get(reverse("discuss:info", args=[scena["gestito"].pk])).content.decode()
    html = client.get(reverse("discuss:canale", args=[scena["pubblico"].pk])).content.decode()
    assert "Non fai parte di questo canale." in html and "Entra nel canale" not in html
    html = client.get(reverse("discuss:canale", args=[scena["chat"].pk])).content.decode()
    assert "Chiudi la chat" not in html and "Prendi in carico" not in html and "Da prendere in carico" in html


def test_sola_lettura_legge_nel_campo_in_basso_che_non_scrive_per_il_livello(client, scena):
    client.force_login(scena["lia"])
    html = client.get(reverse("discuss:canale", args=[scena["privato"].pk])).content.decode()
    assert "Con il tuo livello in Discuss leggi le conversazioni ma non scrivi." in html
    assert "In questo canale scrivono amministratori" not in html                 # il canale non è gestito


def test_chi_scrive_vede_ancora_i_pulsanti(client, scena):
    client.force_login(scena["anna"])
    html = client.get(reverse("discuss:canale", args=[scena["privato"].pk])).content.decode()
    for testo in ("Chiamata audio", "data-reagisci", "Fissa nel canale", "Crea attività o record…", "Nuovo messaggio diretto"):
        assert testo in html, testo
    assert "Aggiungi persone" in client.get(reverse("discuss:info", args=[scena["privato"].pk])).content.decode()
    assert client.post(reverse("discuss:reazione", args=[scena["m"].pk]), {"emoji": "👍"}).status_code == 200
    assert client.post(reverse("discuss:invita", args=[scena["privato"].pk]), {"utenti": [scena["carla"].pk]}).status_code == 302
    assert scena["privato"].iscrizioni.filter(utente=scena["carla"]).exists()


def test_sola_lettura_ascolta_una_chiamata_ma_non_entra_nel_canale(client, scena):
    c = chiamate.avvia(scena["pubblico"], scena["anna"], video=False)
    client.force_login(scena["lia"])
    assert client.post(reverse("discuss:chiamata_entra", args=[c.token])).status_code == 200
    assert servizi.iscrizione(scena["lia"], scena["pubblico"]) is None


def test_sola_lettura_non_trascrive_i_vocali(client, scena, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from core.models import Lavoro, Parametro
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    Parametro.objects.update_or_create(chiave="discuss.url_trascrizione", azienda=None, defaults={"valore": "http://finto:8000"})
    vocale = servizi.invia(scena["privato"], scena["anna"], "", [SimpleUploadedFile("messaggio-vocale-1.webm", b"audio",
                                                                                    content_type="audio/webm")])
    client.force_login(scena["lia"])
    assert "Trascrivi" not in client.get(reverse("discuss:canale", args=[scena["privato"].pk])).content.decode()
    assert client.post(reverse("discuss:trascrivi", args=[vocale.pk])).status_code == 403
    assert Messaggio.objects.get(pk=vocale.pk).trascrizione_stato == ""
    assert not Lavoro.objects.filter(funzione="discuss.ia.trascrivi_messaggio").exists()


def test_gli_ospiti_li_fa_entrare_solo_chi_scrive_ed_e_nella_chiamata(client, scena):
    from django.test import Client

    from discuss.models import Partecipante
    c = chiamate.avvia(scena["privato"], scena["anna"], video=False)
    ospiti, ammetti = reverse("discuss:chiamata_ospiti", args=[c.token]), reverse("discuss:chiamata_ammetti", args=[c.token])
    client.force_login(scena["anna"])
    assert client.post(ospiti, {"si": "1"}).status_code == 403                # la pagina aperta non basta: bisogna esserci
    client.post(reverse("discuss:chiamata_entra", args=[c.token]))
    assert client.post(ospiti, {"si": "1"}).json() == {"ospiti": True}
    giulia = Client().post(reverse("discuss:chiamata_entra", args=[c.token]), {"nome": "Giulia"}).json()
    client.force_login(scena["lia"])
    pagina = client.get(reverse("discuss:chiamata", args=[c.token])).content.decode()
    assert 'data-ammette="0"' in pagina and "Ospiti esterni" not in pagina
    client.post(reverse("discuss:chiamata_entra", args=[c.token]))            # ascolta, ma non apre la porta
    assert client.post(ammetti, {"id": giulia["io"], "si": "1"}).status_code == 403
    assert client.post(ospiti, {"si": "0"}).status_code == 403
    assert not Partecipante.objects.get(pk=giulia["io"]).ammesso and Chiamata.objects.get(pk=c.pk).ospiti_ammessi


# --- la pagina Canali ---

@pytest.fixture
def responsabile(db):
    return _utente("rita", "view_canale", "add_canale", "change_canale", "delete_canale", "view_messaggio", "add_messaggio")


def test_canali_nuovo_solo_tipi_veri_e_chi_crea_ne_e_amministratore(client, responsabile):
    client.force_login(responsabile)
    html = client.get(reverse("discuss:canali_nuovo")).content.decode()
    assert 'value="privato"' in html and 'value="diretto"' not in html
    r = client.post(reverse("discuss:canali_nuovo"), {"nome": "diretto finto", "tipo": Canale.DIRETTO})
    assert r.status_code == 200 and not Canale.objects.exists()
    r = client.post(reverse("discuss:canali_nuovo"), {"nome": "progetti", "tipo": Canale.PRIVATO})
    canale = Canale.objects.get(nome="progetti")
    assert r.status_code == 302 and canale.creato_da == responsabile
    assert servizi.iscrizione(responsabile, canale).ruolo == Iscrizione.AMMINISTRATORE
    assert client.get(reverse("discuss:canale", args=[canale.pk])).status_code == 200      # privato, ma lo apre


def test_canali_il_tipo_non_cambia_dopo(client, responsabile):
    canale = servizi.crea_canale("riservato", Canale.PRIVATO, responsabile)
    client.force_login(responsabile)
    for tipo in (Canale.PUBBLICO, Canale.DIRETTO):
        client.post(reverse("discuss:canali_modifica", args=[canale.pk]), {"nome": "riservato 2", "tipo": tipo})
        canale.refresh_from_db()
        assert canale.tipo == Canale.PRIVATO and canale.nome == "riservato 2"


def test_le_chat_con_i_clienti_non_sono_tra_i_canali_e_restano_private(client, responsabile):
    sportello = Sportello.objects.create(nome="Assistenza")
    sportello.operatori.add(responsabile)
    chat = livechat.crea_conversazione(sportello, "Mario Rossi", "sito", False).canale
    servizi.crea_canale("piazza", Canale.PUBBLICO, responsabile)
    client.force_login(responsabile)
    elenco = client.get(reverse("discuss:canali_lista")).content.decode()
    assert "piazza" in elenco and "Mario Rossi" not in elenco
    assert client.get(reverse("discuss:canali_modifica", args=[chat.pk])).status_code == 404
    # nemmeno dalle impostazioni nella conversazione una chat con un cliente diventa pubblica
    assert "Pubblico: chiunque può entrare" not in client.get(reverse("discuss:info", args=[chat.pk])).content.decode()
    client.post(reverse("discuss:impostazioni", args=[chat.pk]), {"nome": chat.nome, "tipo": Canale.PUBBLICO})
    chat.refresh_from_db()
    assert chat.tipo == Canale.PRIVATO
