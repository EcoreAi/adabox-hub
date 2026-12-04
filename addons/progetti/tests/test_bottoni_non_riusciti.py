"""«Avvia lo sprint», «Chiudi lo sprint», «Rilascia» e «Segna come completato» che non riescono: in rosso nella pagina,
400 dalla API, errore per Ada (kernel 1.27). Prima il motivo arrivava come esito riuscito, in verde e con 200."""
import datetime

import pytest
from django.contrib.messages import get_messages

from core.models import TokenApi
from core.viste import registry
from core.viste.azioni import NonRiuscito
from progetti.models import Compito, FaseCompito, Rilascio, Sprint

from .test_sviluppo import _compito, scena  # noqa: F401  (fixture)


def _messaggi(r):
    return [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]


def _sprint(scena, nome, **campi):  # noqa: F811
    return Sprint.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], nome=nome,
                                 inizio=datetime.date(2026, 11, 2), fine=datetime.date(2026, 11, 13), **campi)


def test_avvia_con_un_altro_sprint_in_corso(client, scena):  # noqa: F811
    _sprint(scena, "Sprint 1", stato=Sprint.ATTIVO)
    s2 = _sprint(scena, "Sprint 2")
    client.force_login(scena["capo"])
    r = client.post(f"/progetti/sprint/{s2.pk}/bottone/avvia/")
    motivo = "«Sprint 1» è ancora in corso: chiudilo prima di avviare questo."
    assert r.status_code == 302 and _messaggi(r) == [("error", motivo)]
    _, token = TokenApi.genera(scena["capo"], "t")
    r = client.post(f"/api/v1/progetti/sprint/{s2.pk}/azioni/avvia/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": motivo}
    s2.refresh_from_db()
    assert s2.stato == Sprint.PIANIFICATO


def test_completa_un_compito_bloccato_o_senza_fase_di_completamento(client, scena):  # noqa: F811
    api = _compito(scena, "API ordini")
    ui = _compito(scena, "Schermata ordini")
    ui.bloccato_da.add(api)
    client.force_login(scena["capo"])
    r = client.post(f"/progetti/compiti/{ui.pk}/bottone/completa/")
    assert _messaggi(r) == [("error", "Prima vanno completati: «API ordini».")]
    _, token = TokenApi.genera(scena["capo"], "t")
    r = client.post(f"/api/v1/progetti/compiti/{ui.pk}/azioni/completa/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": "Prima vanno completati: «API ordini»."}
    FaseCompito.objects.update(chiusa=False)
    client.cookies.pop("messages", None)                     # il messaggio di prima non è stato letto da una pagina
    r = client.post(f"/progetti/compiti/{api.pk}/bottone/completa/")
    assert _messaggi(r) == [("error", "Nessuna fase di completamento configurata.")]
    assert not Compito.objects.filter(fase__chiusa=True).exists()


@pytest.mark.parametrize("modello, nome, stato, motivo", [
    (Sprint, "avvia", Sprint.ATTIVO, "Lo sprint non è pianificato."),
    (Sprint, "chiudi", Sprint.PIANIFICATO, "Lo sprint non è in corso."),
    (Rilascio, "rilascia", Rilascio.RILASCIATO, "Il rilascio è già pubblicato."),
])
def test_fuori_stato_non_riesce(rf, scena, modello, nome, stato, motivo):  # noqa: F811
    """La scheda non mostra il pulsante fuori stato, ma due persone possono premerlo insieme."""
    if modello is Sprint:
        obj = _sprint(scena, "Sprint 1", stato=stato)
    else:
        obj = Rilascio.objects.create(azienda=scena["azienda"], progetto=scena["progetto"], versione="2.4.0", stato=stato)
    richiesta = rf.post("/")
    richiesta.user = scena["capo"]
    with pytest.raises(NonRiuscito, match=motivo):
        getattr(registry.per_modello(modello), nome)(richiesta, obj)
    vecchio = obj.stato
    obj.refresh_from_db()
    assert obj.stato == vecchio
