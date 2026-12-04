"""«Prova le chiavi» quando la prova non riesce: in rosso nella pagina (kernel 1.27). Prima il motivo arrivava come
esito riuscito, in verde."""
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.urls import reverse

from banca.models import Aggregatore
from core.models import Azienda


def test_prova_le_chiavi_senza_chiavi(client, db):
    ag = Aggregatore.objects.create(azienda=Azienda.objects.get(pk=1))
    client.force_login(User.objects.create_superuser("root", "r@x.it", "x"))
    r = client.post(reverse("banca:aggregatori_bottone", args=[ag.pk, "prova"]))
    assert r.status_code == 302 and [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [
        ("error", "Prova non riuscita: Mancano Secret ID e Secret Key del servizio.")]
