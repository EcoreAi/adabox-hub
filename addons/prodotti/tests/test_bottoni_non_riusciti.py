"""«Genera varianti» senza attributi: in rosso nella pagina, 400 con il motivo dalla API, nessuna variante
(kernel 1.26)."""
from django.contrib.auth.models import User
from django.contrib.messages import get_messages

from core.models import TokenApi
from prodotti.models import Prodotto

from .test_varianti import s  # noqa: F401  (fixture)

MOTIVO = "Aggiungi almeno un attributo con i suoi valori (es. Taglia: S, M, L)."


def test_genera_varianti_senza_attributi_non_riesce(client, s):  # noqa: F811
    felpa = Prodotto.objects.create(azienda=s["azienda"], nome="Felpa", codice="FEL", con_varianti=True)
    root = User.objects.create_superuser("root", "r@x.it", "x")
    client.force_login(root)
    r = client.post(f"/prodotti/prodotti/{felpa.pk}/bottone/genera_varianti/")
    assert r.status_code == 302 and r["Location"] == f"/prodotti/prodotti/{felpa.pk}/"
    assert [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", MOTIVO)]
    _, token = TokenApi.genera(root, "t")
    r = client.post(f"/api/v1/prodotti/prodotti/{felpa.pk}/azioni/genera_varianti/",
                    HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": MOTIVO}
    assert not felpa.varianti.exists()
