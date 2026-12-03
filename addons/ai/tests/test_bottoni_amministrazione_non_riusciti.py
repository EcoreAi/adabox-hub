"""«Leggi gli strumenti dal server» (server MCP) e «Prova il servizio» (servizi voce) quando non riescono: in rosso
nella pagina (kernel 1.27). Prima il motivo arrivava come esito riuscito, in verde."""
from django.contrib.messages import get_messages
from django.urls import reverse

from ai import voce
from ai.models import ServizioVoce

from .test_mcp import s  # noqa: F401  (fixture)


def _messaggi(r):
    return [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]


def test_leggi_gli_strumenti_da_un_server_che_non_risponde(s, client):  # noqa: F811
    s["finto"].stato = 500
    r = client.post(reverse("ai:mcp_bottone", args=[s["server"].pk, "leggi_strumenti"]))
    [(livello, testo)] = _messaggi(r)
    assert r.status_code == 302 and livello == "error" and testo.startswith("Strumenti non letti: ")
    s["server"].refresh_from_db()
    assert s["server"].ultimo_errore and s["server"].strumenti == []


def test_prova_del_servizio_voce_che_non_riesce(s, client, monkeypatch):  # noqa: F811
    servizio = ServizioVoce.objects.create(nome="Cloud", tipo="openai", azienda=s["az"])

    def rifiuta(*a, **k):
        raise voce.ErroreVoce("la chiave non è valida")
    monkeypatch.setattr(voce, "sintetizza", rifiuta)
    r = client.post(reverse("ai:voce_bottone", args=[servizio.pk, "prova"]))
    assert r.status_code == 302 and _messaggi(r) == [("error", "Prova non riuscita: la chiave non è valida")]
