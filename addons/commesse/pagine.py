"""Dalle ore alla fattura: l'elenco dei progetti con ore aperte, la scelta delle righe, le ore dal ticket."""
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from core.decoratori import post_con_accesso
from core.dashboard import queryset
from fatturazione.models import Fattura
from helpdesk.models import Ticket
from progetti.models import Progetto
from timesheet.models import RigaOre

from . import operazioni
from .models import Condizioni, FatturaProgetto


PORTAFOGLIO_MASSIMO = 150             # oltre, la pagina diventerebbe lenta: lo dice, invece di tagliare in silenzio


def _progetto(request, pk):
    return get_object_or_404(queryset(request, Progetto), pk=pk)


@login_required
@permission_required("commesse.view_condizioni", raise_exception=True)
def da_fatturare(request):
    aperti = RigaOre.objects.filter(azienda=request.azienda, fatturabile=True, bloccata=False).values_list("progetto", flat=True)
    schede = []
    for progetto in queryset(request, Progetto).filter(pk__in=set(aperti)).select_related("cliente"):
        voci = operazioni.da_fatturare(progetto)
        if voci:
            schede.append({"progetto": progetto, "ore": sum(v["ore"] for v in voci), "importo": sum(v["importo"] for v in voci),
                           "senza_tariffa": any(not v["tariffa"] for v in voci)})
    return render(request, "commesse/da_fatturare.html", {"schede": sorted(schede, key=lambda s: -s["importo"]),
                                                          "totale": sum((s["importo"] for s in schede), Decimal(0))})


@login_required
@permission_required("fatturazione.add_fattura", raise_exception=True)
def fattura_ore(request, pk):
    progetto = _progetto(request, pk)
    if request.method == "POST":
        scelte = [int(p) for p in request.POST.getlist("riga") if p.isdigit()]
        try:
            fattura = operazioni.fattura_ore(progetto, scelte)
        except ValidationError as e:
            messages.error(request, " ".join(e.messages))
            return redirect("commesse:fattura_ore", pk=pk)
        messages.success(request, f"{fattura} creata: controllala ed emettila.")
        return redirect("fatturazione:fatture_dettaglio", pk=fattura.pk)
    return render(request, "commesse/fattura_ore.html", {"progetto": progetto, "voci": operazioni.da_fatturare(progetto),
                                                         "condizioni": operazioni.condizioni_di(progetto)})


@post_con_accesso
@permission_required("fatturazione.add_fattura", raise_exception=True)
def fattura_corpo(request, pk):
    from decimal import Decimal, InvalidOperation
    try:
        testo = (request.POST.get("importo") or "").replace(",", ".").strip()
        fattura = operazioni.fattura_corpo(_progetto(request, pk), Decimal(testo) if testo else None)
    except InvalidOperation:
        messages.error(request, "Scrivi l'importo dell'acconto con i numeri.")
        return redirect("progetti:progetti_dettaglio", pk=pk)
    except ValidationError as e:
        messages.error(request, " ".join(e.messages))
        return redirect("progetti:progetti_dettaglio", pk=pk)
    messages.success(request, f"{fattura} creata: controllala ed emettila.")
    return redirect("fatturazione:fatture_dettaglio", pk=fattura.pk)


@login_required
@permission_required("commesse.view_condizioni", raise_exception=True)
def condizioni_progetto(request, pk):
    """Dal progetto alle sue condizioni, che nascono qui la prima volta, se chi apre le può scrivere."""
    progetto = _progetto(request, pk)
    condizioni = operazioni.condizioni_di(progetto)
    if condizioni.pk is None:
        if not request.user.has_perm("commesse.add_condizioni"):
            messages.info(request, "Il progetto non ha ancora condizioni: si fattura «A ore», senza tariffa.")
            return redirect("progetti:progetti_dettaglio", pk=pk)
        condizioni = operazioni.crea_condizioni(progetto)
    return redirect("commesse:condizioni_dettaglio", pk=condizioni.pk)


@post_con_accesso
@permission_required("commesse.change_condizioni", raise_exception=True)
def collega_fattura(request, pk):
    progetto = _progetto(request, pk)
    fattura = get_object_or_404(queryset(request, Fattura), pk=request.POST.get("fattura") or 0)
    gia = FatturaProgetto.objects.filter(fattura=fattura).exclude(progetto=progetto).select_related("progetto").first()
    # gli stessi controlli dell'elenco «Collega al progetto», ripetuti qui: una richiesta fatta a mano non li salta
    if fattura.cliente_id != progetto.cliente_id or fattura.stato != Fattura.EMESSA or fattura.tipo == Fattura.NOTA_CREDITO:
        messages.error(request, f"{fattura} non si collega: dev'essere una fattura emessa al cliente del progetto.")
    elif gia:
        messages.error(request, f"{fattura} conta già per il progetto «{gia.progetto}».")
    else:
        FatturaProgetto.objects.get_or_create(fattura=fattura, defaults={"progetto": progetto})
        messages.success(request, f"{fattura} conta tra i ricavi del progetto.")
    return redirect("progetti:progetti_dettaglio", pk=pk)


@post_con_accesso
@permission_required("timesheet.add_rigaore", raise_exception=True)
def ore_ticket(request, pk):
    ticket = get_object_or_404(queryset(request, Ticket), pk=pk)
    try:
        ore = Decimal(request.POST.get("ore", "").replace(",", "."))
        operazioni.registra_su_ticket(ticket, request.user, ore, request.POST.get("descrizione", "")[:250])
    except InvalidOperation:
        messages.error(request, "Indica le ore con un numero, es. 1,5.")
    except ValidationError as e:
        messages.error(request, " ".join(e.messages))
    else:
        messages.success(request, f"Registrate {ore} ore su {ticket.numero}.")
    prossima = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(prossima, {request.get_host()}, request.is_secure()):
        return redirect(prossima)
    return redirect("helpdesk:ticket_dettaglio", pk=pk)



@post_con_accesso
@permission_required("fatturazione.add_fattura", raise_exception=True)
def completa_tappa(request, pk):
    from .models import Tappa
    tappa = get_object_or_404(Tappa.objects.select_related("condizioni__progetto"), pk=pk, condizioni__azienda=request.azienda)
    _progetto(request, tappa.condizioni.progetto_id)          # solo nei progetti che la persona vede, come le altre
    try:
        fattura = operazioni.completa_tappa(tappa, request.user)
    except ValidationError as e:
        messages.error(request, " ".join(e.messages))
        return redirect("progetti:progetti_dettaglio", pk=tappa.condizioni.progetto_id)
    messages.success(request, f"Tappa completata: {fattura} in bozza, controllala ed emettila.")
    return redirect("fatturazione:fatture_dettaglio", pk=fattura.pk)


@login_required
@permission_required("commesse.view_condizioni", raise_exception=True)
def portafoglio(request):
    """Tutti i progetti aperti: ricavi, costi, margine e budget a colpo d'occhio."""
    from progetti.models import Progetto
    progetti = queryset(request, Progetto).select_related("cliente").order_by("nome")
    if request.GET.get("tutti") != "1":
        progetti = progetti.exclude(stato=Progetto.CHIUSO)
    massimo = PORTAFOGLIO_MASSIMO
    scelti = list(progetti[:massimo + 1])
    righe, totale = operazioni.portafoglio(request.azienda, scelti[:massimo])
    return render(request, "commesse/portafoglio.html", {"righe": righe, "totale": totale, "tutti": request.GET.get("tutti") == "1",
                                                         "tagliato": len(scelti) > massimo, "massimo": massimo})
