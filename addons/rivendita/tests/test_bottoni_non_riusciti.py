"""«Approva e attiva» di una richiesta per un'app o una suite non più in vendita: in rosso nella pagina, 400 dalla
API (kernel 1.27), la richiesta resta «Nuova». Prima il motivo arrivava come esito riuscito, in verde e con 200."""
import datetime

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from core.models import TokenApi
from rivendita.models import Istanza, Piano, Richiesta


@pytest.mark.django_db
@pytest.mark.parametrize("tipo, motivo", [(Richiesta.INSTALLAZIONE, "Il modulo sparito non è più in vendita."),
                                          (Richiesta.SUITE, "La suite sparito non è più in vendita.")])
def test_approva_quello_che_non_e_piu_in_vendita(client, superuser, tipo, motivo):
    istanza = Istanza.objects.create(cliente="Rossi Srl", piano=Piano.objects.create(nome="Base"),
                                     scadenza=timezone.localdate() + datetime.timedelta(days=365))
    richiesta = Richiesta.objects.create(istanza=istanza, slug="sparito", nome="Sparito", tipo=tipo)
    r = client.post(reverse("rivendita:richieste_bottone", args=[richiesta.pk, "approva"]))
    assert r.status_code == 302 and [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", motivo)]
    _, token = TokenApi.genera(superuser, "t")
    r = client.post(f"/api/v1/rivendita/richieste/{richiesta.pk}/azioni/approva/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert r.status_code == 400 and r.json() == {"detail": motivo}
    richiesta.refresh_from_db()
    assert richiesta.stato == Richiesta.NUOVA and richiesta.decisa_da is None
