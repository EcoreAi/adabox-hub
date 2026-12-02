"""Le voci del riepilogo giornaliero: solo ciò che l'utente vede."""
import datetime

from django.urls import reverse
from django.utils.formats import date_format

from core.dashboard import queryset
from core.riepilogo import ATTENZIONE, voce

from .models import RigaOre


def _in_ferie(utente, giorno):
    """Vero se quel giorno la persona era assente tutto il giorno, con un'assenza approvata (app Personale). Un tipo di
    assenza che è lavoro (smart working, trasferta) non conta: quel giorno le ore si registrano."""
    from django.apps import apps
    if not apps.is_installed("personale"):
        return False
    from personale.models import Assenza
    return Assenza.objects.filter(dipendente__utente=utente, stato=Assenza.APPROVATA, dal__lte=giorno, al__gte=giorno,
                                  ore__isnull=True, tipo__lavoro=False).exists()


def voci(request, dal, oggi):
    """Chi registra le ore di solito e nell'ultimo giorno lavorativo non l'ha fatto: un promemoria, non un rimprovero.
    Salta sabato, domenica e festività (core.calendario) e i giorni di assenza approvata (non lo smart working)."""
    from core.calendario import lavorativo
    mie = queryset(request, RigaOre).filter(utente=request.user)
    ieri = oggi - datetime.timedelta(days=1)
    while not lavorativo(ieri):
        ieri -= datetime.timedelta(days=1)
    abituale = mie.filter(data__gte=oggi - datetime.timedelta(days=30), data__lt=ieri).exists()
    manca = abituale and not mie.filter(data=ieri).exists() and not _in_ferie(request.user, ieri)
    return [voce(ATTENZIONE, int(manca), "", url=reverse("timesheet:settimana"), nome="giorno lavorativo senza ore registrate",
                 testo=f"{date_format(ieri, 'l j F').capitalize()}: non hai registrato ore")]
