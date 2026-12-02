"""Le voci del riepilogo giornaliero: solo ciò che l'utente vede."""
from django.urls import reverse

from core.dashboard import queryset
from core.riepilogo import ATTENZIONE, NOVITA, OGGI, dettagli_di, voce

from . import flusso
from .models import Assenza


def voci(request, dal, oggi):
    assenze = queryset(request, Assenza).select_related("dipendente", "tipo")
    da_approvare = flusso.da_decidere(request.user, assenze.filter(stato=Assenza.RICHIESTA))
    assenti = (assenze.filter(stato=Assenza.APPROVATA, dal__lte=oggi, al__gte=oggi).exclude(tipo__lavoro=True)
               .exclude(dipendente__utente=request.user))                   # lo smart working non è un'assenza
    mie = assenze.filter(dipendente__utente=request.user, decisa_il__gte=dal, stato__in=(Assenza.APPROVATA, Assenza.RIFIUTATA))
    return [
        voce(ATTENZIONE, da_approvare.count(), "richiesta di assenza da approvare", "richieste di assenza da approvare", reverse("personale:assenze_lista"),
             dettagli=dettagli_di(da_approvare, lambda a: f"{a.dipendente} · {a.tipo} dal {a.dal:%d/%m} al {a.al:%d/%m}")),
        voce(OGGI, assenti.count(), "collega assente oggi", "colleghi assenti oggi", reverse("personale:assenze_calendario"), dettagli=dettagli_di(assenti, lambda a: f"{a.dipendente} · {a.tipo}")),
        voce(NOVITA, mie.count(), "tua richiesta di assenza decisa", "tue richieste di assenza decise", reverse("personale:mie"),
             dettagli=dettagli_di(mie, lambda a: f"{a.get_stato_display()} · {a.tipo} dal {a.dal:%d/%m}")),
        _contratti(request, oggi),
        _ferie_vecchie(request, oggi),
    ]


def _contratti(request, oggi):
    """I contratti in scadenza nei prossimi 30 giorni, a chi vede i contratti."""
    from . import contratti
    from .models import ContrattoLavoro
    if not request.user.has_perm("personale.view_contrattolavoro"):
        return voce(ATTENZIONE, 0, "contratto in scadenza", "contratti in scadenza")
    scadono = contratti.in_scadenza(queryset(request, ContrattoLavoro), oggi)
    return voce(ATTENZIONE, len(scadono), "contratto in scadenza", "contratti in scadenza", reverse("personale:contratti_lista"),
                dettagli=[(f"{c.dipendente} · {c.get_tipo_display()} fino al {c.al:%d/%m/%Y}", reverse("personale:contratti_dettaglio", args=[c.pk]))
                          for c in scadono[:5]])


def _ferie_vecchie(request, oggi):
    """All'ufficio del personale: chi ha ferie non godute oltre i 18 mesi dalla fine dell'anno in cui sono maturate
    (saldi.ferie_vecchie). Senza riporto acceso non ce ne sono e non si calcola niente."""
    from . import saldi
    from .models import Dipendente
    nome = "dipendenti con ferie non godute da oltre 18 mesi"
    if not flusso.gestore(request.user):
        return voce(ATTENZIONE, 0, "dipendente con ferie non godute da oltre 18 mesi", nome)
    dipendenti = queryset(request, Dipendente).filter(attivo=True)
    aziende = [a for a in set(dipendenti.values_list("azienda_id", flat=True)) if saldi.ferie_vecchie_possibili(a, oggi)]
    righe = []
    for d in dipendenti.filter(azienda_id__in=aziende).order_by("cognome", "nome"):
        vecchie = saldi.ferie_vecchie(d, oggi)
        if vecchie:
            giorni = sum((v["giorni"] for v in vecchie), 0)
            anni = ", ".join(str(v["anno"]) for v in vecchie)
            righe.append((f"{d} · {giorni.normalize():f} giorni del {anni}",
                          reverse("personale:dipendenti_dettaglio", args=[d.pk])))
    return voce(ATTENZIONE, len(righe), "dipendente con ferie non godute da oltre 18 mesi", nome,
                reverse("personale:dipendenti_lista"), dettagli=righe[:5])
