"""Le voci del riepilogo giornaliero: solo ciò che l'utente vede."""
from django.urls import reverse

from core.dashboard import queryset
from core.riepilogo import ATTENZIONE, NOVITA, dettagli_di, voce
from core.viste.gruppi import numero

from . import flusso
from .models import NotaSpese


def voci(request, dal, oggi):
    note = queryset(request, NotaSpese).select_related("dipendente")
    lista = reverse("spese:note_lista")
    da_approvare = flusso.da_approvare(request.user, note)       # solo quelle che decide lui (come i pulsanti)
    # rimborsate dall'ultimo accesso: conta quando il rimborso è stato registrato, non «Rimborsata il», che può essere
    # una data passata (quella del movimento della banca) o futura
    rimborsate = note.filter(dipendente__utente=request.user, stato=NotaSpese.RIMBORSATA, rimborso_registrato_il__gte=dal)
    return [
        voce(ATTENZIONE, da_approvare.count(), "nota spese da approvare", "note spese da approvare", lista + "?f_stato=inviata",
             dettagli=dettagli_di(da_approvare, lambda n: f"{n.titolo} · {n.dipendente} · {numero(n.totale)} €")),
        voce(NOVITA, rimborsate.count(), "tua nota spese rimborsata", "tue note spese rimborsate", lista, dettagli=dettagli_di(rimborsate, lambda n: f"{n.titolo} · {numero(n.totale)} €")),
    ]
