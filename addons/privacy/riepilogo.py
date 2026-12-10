"""Le voci del riepilogo giornaliero: solo ciò che l'utente vede."""
import datetime

from django.urls import reverse

from core.dashboard import queryset
from core.riepilogo import ATTENZIONE, dettagli_di, voce

from .models import RichiestaInteressato

GIORNI_AVVISO = 7


def voci(request, dal, oggi):
    """Le richieste ancora aperte che scadono entro GIORNI_AVVISO giorni, comprese quelle già scadute."""
    vicine = (queryset(request, RichiestaInteressato)
              .filter(aperta=True, scadenza__lte=oggi + datetime.timedelta(days=GIORNI_AVVISO)).order_by("scadenza", "pk"))
    return [voce(ATTENZIONE, vicine.count(), f"richiesta privacy da evadere entro {GIORNI_AVVISO} giorni",
                 f"richieste privacy da evadere entro {GIORNI_AVVISO} giorni",
                 reverse("privacy:richieste_lista") + "?f_aperta=1", urgente=vicine.filter(scadenza__lt=oggi).exists(),
                 dettagli=dettagli_di(vicine, lambda r: f"{r} · entro il {r.scadenza:%d/%m/%Y}"
                                      + (" (scaduta)" if r.scadenza < oggi else "")))]
