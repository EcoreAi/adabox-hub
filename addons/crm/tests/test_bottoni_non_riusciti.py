"""«Crea contatto», «Vinta» e «Riassegna nel team» che non riescono: in rosso nella pagina, 400 dalla API, errore per
Ada (kernel 1.27). Prima il motivo arrivava come esito riuscito, in verde e con 200."""
from django.contrib.messages import get_messages

from contatti.models import Contatto
from core.models import TokenApi
from crm.models import FaseCrm, Opportunita

from .test_crm import _opp, commerciale, dati  # noqa: F401  (fixture)


def _messaggi(r):
    return [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)]


def test_crea_contatto_che_non_riesce(client, commerciale):  # noqa: F811
    gia = _opp(nome_contatto="Lead Srl", contatto=Contatto.objects.create(azienda_id=1, nome="Bianchi Spa"))
    r = client.post(f"/crm/opportunita/{gia.pk}/bottone/crea_contatto/")
    assert r.status_code == 302 and _messaggi(r) == [("error", "L'opportunità ha già un contatto.")]
    _, token = TokenApi.genera(commerciale, "t")
    senza_nome = _opp()
    r = client.post(f"/api/v1/crm/opportunita/{senza_nome.pk}/azioni/crea_contatto/",
                    HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": "Indica il nome del contatto del lead."}
    assert Contatto.objects.count() == 1


def test_vinta_senza_fase_di_vittoria(client, commerciale):  # noqa: F811
    FaseCrm.objects.update(vinta=False)
    o = _opp()
    r = client.post(f"/crm/opportunita/{o.pk}/bottone/segna_vinta/")
    assert _messaggi(r) == [("error", "Nessuna fase di vittoria configurata.")]
    o.refresh_from_db()
    assert o.stato == Opportunita.APERTA


def test_riassegna_nel_team_senza_team(client, commerciale):  # noqa: F811
    o = _opp()
    r = client.post("/crm/opportunita/azione/riassegna_nel_team/", {"pk": [o.pk]})
    assert r.status_code == 302 and _messaggi(r) == [("error", "Nessun team di vendita: crealo prima.")]
