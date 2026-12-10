"""Il client del servizio di previsione e la sua pagina di impostazione."""
import io
import json
import re
import urllib.error
from pathlib import Path

import pytest
from django.contrib.auth.models import User

from core import cifratura, licenza
from previsioni import servizio
from previsioni.models import ServizioPrevisioni

pytestmark = pytest.mark.django_db


class _Risposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _finto(monkeypatch, risposta=None, errore=None):
    viste = []

    def urlopen(richiesta, timeout=None):
        viste.append(richiesta)
        if errore:
            raise errore
        return _Risposta(json.dumps(risposta or {"ok": True}).encode())
    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    return viste


def test_senza_url_il_modulo_non_e_attivo():
    assert servizio.url() == "" and servizio.attivo() is False


def test_con_url_e_licenza_e_attivo(monkeypatch):
    servizio.imposta_url("http://forecast:8080/")
    assert servizio.url() == "http://forecast:8080" and servizio.attivo() is True
    monkeypatch.setattr(licenza, "ammesso", lambda slug: False)
    assert servizio.attivo() is False


def test_la_chiave_va_nell_intestazione_solo_se_c_e(monkeypatch):
    servizio.imposta_url("http://forecast:8080")
    viste = _finto(monkeypatch)
    assert servizio.chiama("/x", {"a": 1}) == {"ok": True}
    assert not viste[-1].has_header("Authorization")
    ServizioPrevisioni.objects.filter(pk=ServizioPrevisioni.corrente().pk).update(chiave_cifrata=cifratura.cifra("abc"))
    servizio.chiama("/x", {"a": 1})
    assert viste[-1].get_header("Authorization") == "Bearer abc"
    assert viste[-1].full_url == "http://forecast:8080/x"


def test_servizio_giu_messaggio_chiaro(monkeypatch):
    servizio.imposta_url("http://forecast:8080")
    _finto(monkeypatch, errore=ConnectionRefusedError("rifiutata"))
    with pytest.raises(servizio.ErrorePrevisione, match="Il servizio di previsione non risponde"):
        servizio.chiama("/x", {})


def test_senza_url_chiama_si_rifiuta():
    with pytest.raises(servizio.ErrorePrevisione, match="non è configurato"):
        servizio.chiama("/x", {})


def test_servizio_che_rifiuta(monkeypatch, caplog):
    """Il corpo della risposta (dettagli interni del servizio) va nel registro, non nel motivo che vede la pagina."""
    servizio.imposta_url("http://forecast:8080")
    _finto(monkeypatch, errore=urllib.error.HTTPError("u", 422, "no", {}, io.BytesIO(b"serie troppo corta in /srv/x")))
    with caplog.at_level("WARNING", logger="previsioni.servizio"):
        with pytest.raises(servizio.ErrorePrevisione) as errore:
            servizio.chiama("/x", {})
    assert str(errore.value) == ("Il servizio di previsione ha rifiutato la richiesta (codice 422): i dettagli sono "
                                 "nel registro del server.")
    assert "serie troppo corta in /srv/x" in caplog.text and "422" in caplog.text


def test_la_pagina_del_servizio_solo_al_global_admin(client):
    normale = User.objects.create_user("norma", "n@example.com", "x")
    client.force_login(normale)
    assert client.get("/previsioni/servizio/").status_code == 403
    capo = User.objects.create_superuser("capo", "capo@example.com", "x")
    client.force_login(capo)
    pagina = client.get("/previsioni/servizio/")
    assert pagina.status_code == 200 and "non impostata" in pagina.content.decode()
    assert client.post("/previsioni/servizio/", {"nuova_chiave": "segretissima"}).status_code == 302
    assert cifratura.decifra(ServizioPrevisioni.corrente().chiave_cifrata) == "segretissima"
    pagina = client.get("/previsioni/servizio/").content.decode()
    assert "segretissima" not in pagina and "impostata" in pagina and "non impostata" not in pagina
    client.post("/previsioni/servizio/", {"togli_chiave": "on"})
    assert ServizioPrevisioni.corrente().chiave_cifrata == ""


def _admin(client):
    """Un Admin dell'azienda: cambia le impostazioni dei moduli e ha tutti i permessi di Previsioni, ma non è Global
    Admin."""
    from django.contrib.auth.models import Permission

    from core.models import Azienda
    azienda = Azienda.objects.get(pk=1)
    u = User.objects.create_user("admin", "admin@example.com", "x")
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.save()
    u.user_permissions.add(Permission.objects.get(content_type__app_label="core", codename="change_parametro"),
                           *Permission.objects.filter(content_type__app_label="previsioni"))
    client.force_login(u)
    return u


def test_l_indirizzo_del_servizio_lo_cambia_solo_il_global_admin(client):
    """L'indirizzo vale per tutta l'installazione e il server ci manda la chiave: non sta nelle Impostazioni dei moduli
    (le cambia anche l'Admin di un'azienda) ma nella pagina del servizio, solo del Global Admin."""
    servizio.imposta_url("http://adabox-forecast-1:8080")
    _admin(client)
    impostazioni = client.get("/impostazioni/").content.decode()
    assert "URL del servizio di previsione" not in impostazioni and "adabox-forecast-1" not in impostazioni
    client.post("/impostazioni/", {"modulo": "previsioni", "url_servizio": "http://altrove.example:9000"})
    assert client.get("/previsioni/servizio/").status_code == 403
    assert client.post("/previsioni/servizio/", {"url": "http://altrove.example:9000"}).status_code == 403
    assert servizio.url() == "http://adabox-forecast-1:8080"
    client.force_login(User.objects.create_superuser("capo", "capo@example.com", "x"))
    pagina = client.get("/previsioni/servizio/").content.decode()
    assert 'value="http://adabox-forecast-1:8080"' in pagina and "Si cambia dalle" not in pagina
    assert client.post("/previsioni/servizio/", {"url": "https://previsioni.example.com/"}).status_code == 302
    assert servizio.url() == "https://previsioni.example.com" and servizio.attivo()
    client.post("/previsioni/servizio/", {"url": ""})
    assert servizio.url() == "" and not servizio.attivo()


@pytest.mark.parametrize("indirizzo", ["forecast:8080", "ftp://forecast:8080", "http://", "http://forecast:porta",
                                       "http://utente:segreto@forecast:8080"])
def test_l_indirizzo_del_servizio_deve_essere_http_o_https_senza_credenziali(client, indirizzo):
    servizio.imposta_url("http://adabox-forecast-1:8080")
    client.force_login(User.objects.create_superuser("capo", "capo@example.com", "x"))
    risposta = client.post("/previsioni/servizio/", {"url": indirizzo})
    assert risposta.status_code == 200 and "errorlist" in risposta.content.decode()
    assert servizio.url() == "http://adabox-forecast-1:8080"


@pytest.mark.parametrize("indirizzo, con_chiave, in_chiaro", [
    ("http://previsioni.example.com:8080", True, True),
    ("http://8.8.8.8:8080", True, True),
    ("http://previsioni.example.com:8080", False, False),           # senza chiave non c'è niente da proteggere
    ("https://previsioni.example.com", True, False),
    ("http://adabox-forecast-1:8080", True, False),                 # il container accanto all'istanza
    ("http://localhost:8080", True, False),
    ("http://10.0.0.5:8080", True, False),
    ("http://192.168.1.20:8080", True, False),
    ("http://[::1]:8080", True, False),
    ("http://forecast.internal:8080", True, False),
])
def test_chiave_in_chiaro_solo_con_http_fuori_dalla_rete_interna(indirizzo, con_chiave, in_chiaro):
    assert servizio.chiave_in_chiaro(indirizzo, "cifrata" if con_chiave else "") is in_chiaro


def test_la_pagina_avvisa_se_la_chiave_viaggia_in_chiaro(client):
    client.force_login(User.objects.create_superuser("capo", "capo@example.com", "x"))
    client.post("/previsioni/servizio/", {"url": "http://previsioni.example.com:8080", "nuova_chiave": "abc"})
    assert "La chiave viaggia in chiaro" in client.get("/previsioni/servizio/").content.decode()
    client.post("/previsioni/servizio/", {"url": "https://previsioni.example.com"})
    assert "La chiave viaggia in chiaro" not in client.get("/previsioni/servizio/").content.decode()
    assert ServizioPrevisioni.corrente().chiave == "abc"                 # la chiave resta se non la si cambia


def test_l_indirizzo_salvato_nelle_impostazioni_passa_alla_pagina_del_servizio(db):
    """Migrazione 0007: l'indirizzo che stava nelle impostazioni del modulo si copia nella riga del servizio e
    l'impostazione si toglie; all'indietro torna dov'era."""
    import importlib

    from django.apps import apps

    from core.models import Parametro
    migrazione = importlib.import_module("previsioni.migrations.0007_url_nel_servizio")
    migrazione.sposta_url(apps, None)                                   # niente da spostare: nessun effetto
    assert servizio.url() == ""
    Parametro.objects.create(chiave="previsioni.url_servizio", valore=" http://adabox-forecast-1:8080 ")
    migrazione.sposta_url(apps, None)
    assert servizio.url() == "http://adabox-forecast-1:8080"
    assert not Parametro.objects.filter(chiave="previsioni.url_servizio").exists()
    migrazione.rimetti_url(apps, None)
    assert Parametro.objects.get(chiave="previsioni.url_servizio", azienda__isnull=True).valore == \
        "http://adabox-forecast-1:8080"


def test_dentro_una_richiesta_web_si_aspetta_meno_del_worker(monkeypatch):
    """Ruling 27: 25 s per le chiamate fatte dentro una richiesta web (gunicorn ferma il worker a 60 s), 120 s nei
    lavori in background (la notte, «Aggiorna»)."""
    servizio.imposta_url("http://forecast:8080")
    attese = []

    def urlopen(richiesta, timeout=None):
        attese.append(timeout)
        return _Risposta(b'{"ok": true}')
    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    servizio.chiama("/x", {})
    assert attese == [25]                                              # una pagina, Analisi, Ada: dentro la richiesta
    with servizio.in_lavoro():
        servizio.chiama("/x", {})
    servizio.chiama("/x", {})
    assert attese == [25, 120, 25]


AVVIO = Path(__file__).resolve().parents[3] / "deploy" / "entrypoint.sh"


@pytest.mark.skipif(not AVVIO.exists(), reason="senza deploy/ (collaudo del modulo da solo)")
def test_l_attesa_delle_pagine_sta_sotto_il_timeout_di_gunicorn():
    assert servizio.TIMEOUT_WEB < int(re.search(r"--timeout (\d+)", AVVIO.read_text()).group(1))


def test_la_pagina_del_servizio_si_raggiunge_dal_menu_del_profilo_del_global_admin():
    """Il link alla pagina del servizio (chiave API) sta nel menu del profilo, solo per il Global Admin: il
    Responsabile delle previsioni non ha il permesso della voce (la pagina gli risponderebbe 403)."""
    from pathlib import Path as P

    import previsioni
    from core.registry import groups, manifest, modules
    capo = User.objects.create_superuser("capo", "capo@example.com", "x")
    assert "/previsioni/servizio/" in [v["url"] for v in modules.voci_profilo(capo)]
    groups.crea_gruppi(manifest.leggi(P(previsioni.__file__).parent))
    responsabile = User.objects.create_user("resp", "resp@example.com", "x")
    from django.contrib.auth.models import Group
    responsabile.groups.add(Group.objects.get(name="Previsioni / Responsabile"))
    responsabile = User.objects.get(pk=responsabile.pk)
    assert responsabile.has_perm("previsioni.change_previsionearticolo")
    assert "/previsioni/servizio/" not in [v["url"] for v in modules.voci_profilo(responsabile)]
