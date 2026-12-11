"""I pulsanti dei collegamenti a SharePoint che non riescono («Verifica il collegamento», «Sincronizza ora», «Simula un
file nuovo su SharePoint», «Simula una modifica su SharePoint»): in rosso nella pagina (kernel 1.27). Prima il motivo
arrivava come esito riuscito, in verde."""
import pytest
from django.contrib.messages import get_messages

from core.viste import registry
from core.viste.azioni import NonRiuscito
from sharepoint.models import CollegamentoSharePoint

from .test_sharepoint import (URL, _collegamento, _utente, azienda, cartella, file_privati,  # noqa: F401  (fixture)
                              prova_come_trasporto)

pytestmark = pytest.mark.django_db
PERMESSI = ("view_collegamentosharepoint", "change_collegamentosharepoint")


@pytest.mark.parametrize("nome, campi, motivo", [
    ("verifica", {"modalita": CollegamentoSharePoint.VERA},
     "Mancano tenant, client id o client secret: inseriscili nel collegamento."),
    ("sincronizza", {"attivo": False}, "Il collegamento è spento."),
    ("simula_modifica", {}, "Nessun file da modificare."),             # sulla SharePoint finta non c'è ancora niente
])
def test_pulsanti_che_non_riescono(client, azienda, cartella, nome, campi, motivo):  # noqa: F811
    c = _collegamento(cartella)
    CollegamentoSharePoint.objects.filter(pk=c.pk).update(**campi)
    client.force_login(_utente(azienda, *PERMESSI))
    r = client.post(f"{URL}{c.pk}/bottone/{nome}/")
    assert r.status_code == 302 and [(m.level_tag, str(m)) for m in get_messages(r.wsgi_request)] == [("error", motivo)]


def test_simula_fuori_prova_non_riesce(rf, azienda, cartella):  # noqa: F811
    """Fuori prova la scheda non mostra «Simula…», ma la pagina può essere vecchia."""
    c = _collegamento(cartella)
    c.modalita = CollegamentoSharePoint.VERA
    richiesta = rf.post("/")
    richiesta.user = _utente(azienda, *PERMESSI)
    with pytest.raises(NonRiuscito, match="Solo in prova."):
        registry.per_modello(CollegamentoSharePoint).simula_nuovo(richiesta, c)
