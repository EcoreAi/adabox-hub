"""I suggerimenti sotto la casella della chat, per area di lavoro (ai.suggerimenti): la zona che si ricarica dopo ogni
modifica e la finestra «Modifica suggerimenti». Li vede e li usa chi vede l'area; li cambia chi l'ha creata. Le
domande più usate sono di ognuno: chiunque vede l'area può dire «Non suggerire più» alle sue.

Ogni modifica della lista blocca prima la riga dell'area (`_bloccata`): due schede che aggiungono insieme non la
portano oltre MAX_PROPRI, e «Ripristina i predefiniti» non lascia indietro una riga aggiunta nello stesso momento."""
import re
from functools import wraps

from django.contrib.auth.decorators import permission_required
from django.contrib.auth.views import redirect_to_login
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render

from core.decoratori import pagina_di_ritorno, post_con_accesso

from . import aree, suggerimenti
from .forms import SuggerimentoForm
from .models import MessaggioChat, ProgettoChat, SuggerimentoArea, SuggerimentoNascosto

CAMBIATI = "ai-suggerimenti-cambiati"          # la zona sotto la casella lo ascolta e si ricarica
PIENA = (f"Ci sono già {suggerimenti.MAX_PROPRI} suggerimenti, il massimo: togline uno prima di aggiungerne "
         "un altro.")


def _con_accesso(vista):
    """Come `login_required`, ma a sessione scaduta va al login la pagina intera (con HTMX: 204 e `HX-Redirect`, non
    la pagina di accesso dentro la finestra), e dopo l'accesso si torna alla pagina da cui si veniva: questi sono
    pezzi della finestra, che aperti da soli non hanno né menu né stili."""
    @wraps(vista)
    def avvolta(request, *args, **kwargs):
        if request.user.is_authenticated:
            return vista(request, *args, **kwargs)
        login = redirect_to_login(pagina_di_ritorno(request))
        if request.headers.get("HX-Request"):
            return HttpResponse(status=204, headers={"HX-Redirect": login["Location"]})
        return login
    return avvolta


def _bloccata(area):
    """L'area riletta con la sua riga bloccata fino alla fine della transazione (su SQLite basta la prima scrittura,
    che prende già il database)."""
    return ProgettoChat.objects.select_for_update().get(pk=area.pk)


def _area_visibile(request, pk):
    area = aree.visibile(request.user, getattr(request, "azienda", None), pk)
    if area is None:
        raise Http404
    return area


def _area_gestita(request, pk):
    area = aree.gestita(request.user, getattr(request, "azienda", None), pk)
    if area is None or not suggerimenti.gestisce(request.user, area):
        raise Http404
    return area


def _predefinito(area, chiave):
    """L'indice del predefinito generale `p<n>`, o None se la chiave non è di un predefinito. Una `p<n>` quando la
    lista è già dell'area viene da una finestra vecchia: 404."""
    if not (m := re.fullmatch(r"p(\d+)", chiave)):
        return None
    n = int(m.group(1))
    if area.suggerimenti_propri or n >= len(suggerimenti.GENERALI):
        raise Http404
    return n


def _riga(area, chiave):
    """La riga della lista dell'area per `chiave` (un pk dell'area, o `p<n>`): un predefinito diventa una riga
    dell'area adesso, con tutti gli altri (prima modifica). Va chiamata dentro una transazione."""
    n = _predefinito(area, chiave)
    if n is not None:
        creati = suggerimenti.assicura_propri(area)
        if not creati:                                    # un'altra richiesta l'ha appena copiata
            raise Http404
        return SuggerimentoArea.objects.get(pk=creati[n])
    if not chiave.isdigit():
        raise Http404
    return get_object_or_404(SuggerimentoArea, pk=chiave, area=area)


def _rinumera(area):
    for i, riga in enumerate(SuggerimentoArea.objects.filter(area=area).order_by("ordine", "pk")):
        if riga.ordine != i:
            SuggerimentoArea.objects.filter(pk=riga.pk).update(ordine=i)


def _elenco(request, area, cambiato=False):
    """La finestra con la lista dell'area e le domande più usate dall'utente; dopo una modifica avvisa la zona."""
    voci = suggerimenti.dell_area(area)
    presenti = {suggerimenti.chiave(v.testo) for v in voci}
    gestisce = suggerimenti.gestisce(request.user, area)
    # aperta dalla pagina dell'area (`pagina=area`, anche dalle richieste fatte dentro la finestra: hx-vals del
    # dialogo), dove i predefiniti non compaiono: la finestra lo dice
    pagina = request.GET.get("pagina") or request.POST.get("pagina")
    risposta = render(request, "ai/_suggerimenti_area.html", {
        "area": area, "voci": voci, "gestisce": gestisce, "proprietario": aree.nome(area.utente),
        "propria": area.utente_id == request.user.pk, "pagina_area": pagina == "area",
        "pieno": area.suggerimenti_propri and len(voci) >= suggerimenti.MAX_PROPRI,
        "usati": [u for u in suggerimenti.piu_usati(request.user, area) if u.chiave not in presenti],
        "nascosti": SuggerimentoNascosto.objects.filter(utente=request.user, area=area).count(),
        "max_visibili": suggerimenti.MAX_VISIBILI, "max_propri": suggerimenti.MAX_PROPRI,
        "min_ripetizioni": suggerimenti.MIN_RIPETIZIONI, "giorni": suggerimenti.GIORNI_PIU_USATI,
    })
    if cambiato:
        risposta["HX-Trigger"] = CAMBIATI
    return risposta


def _iniziale(request, area):
    """Il form di un suggerimento nuovo già riempito: da un messaggio mandato dall'utente in una sua chat dell'area
    («Salva come suggerimento», `?messaggio=`) o da una sua domanda frequente («Fissa», `?usato=`)."""
    if (pk := request.GET.get("messaggio")) is not None:
        if not pk.isdigit():
            raise Http404
        testo = get_object_or_404(MessaggioChat, pk=pk, ruolo=MessaggioChat.UTENTE, conversazione__utente=request.user,
                                  conversazione__progetto=area, conversazione__nascosta=False).testo.strip()
    elif (k := request.GET.get("usato")) is not None:
        testo = next((u.testo for u in suggerimenti.piu_usati(request.user, area) if u.chiave == k), None)
        if testo is None:
            raise Http404
    else:
        return {}
    return {"titolo": suggerimenti.titolo_da(testo), "testo": testo}


def _form(request, area, form, azione, nuovo):
    return render(request, "ai/_suggerimento_form.html", {"area": area, "form": form, "azione": azione, "nuovo": nuovo})


@_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def zona(request, pk):
    """La zona sotto la casella, di nuovo, dopo una modifica: nella chat nuova (`?pagina=nuova`, con i predefiniti) o
    nella pagina dell'area (`?pagina=area`)."""
    area = _area_visibile(request, pk)
    z = suggerimenti.zona(request.user, area, con_predefiniti=request.GET.get("pagina") != "area")
    return render(request, "ai/_suggerimenti_zona_dentro.html", {"z": z})


@_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def elenco(request, pk):
    return _elenco(request, _area_visibile(request, pk))


@_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def nuovo(request, pk):
    area = _area_gestita(request, pk)
    azione = request.path
    if request.method != "POST":
        return _form(request, area, SuggerimentoForm(initial=_iniziale(request, area)), azione, True)
    form = SuggerimentoForm(request.POST)
    if not form.is_valid():
        return _form(request, area, form, azione, True)
    with transaction.atomic():
        area = _bloccata(area)
        suggerimenti.assicura_propri(area)
        quanti = SuggerimentoArea.objects.filter(area=area).count()
        if quanti >= suggerimenti.MAX_PROPRI:
            form.add_error(None, PIENA)
            return _form(request, area, form, azione, True)
        form.instance.area, form.instance.ordine = area, quanti
        form.save()
    return _elenco(request, area, cambiato=True)


@_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def modifica(request, pk, chiave):
    area = _area_gestita(request, pk)
    azione = request.path
    n = _predefinito(area, chiave)
    riga = None
    if n is None:
        if not chiave.isdigit():
            raise Http404
        riga = get_object_or_404(SuggerimentoArea, pk=chiave, area=area)
    if request.method != "POST":                     # un predefinito si mostra senza copiarlo: il GET non cambia niente
        testo = suggerimenti.GENERALI[n] if riga is None else ""
        form = SuggerimentoForm(instance=riga) if riga else SuggerimentoForm(initial={"titolo": testo, "testo": testo})
        return _form(request, area, form, azione, False)
    form = SuggerimentoForm(request.POST)
    if not form.is_valid():
        return _form(request, area, form, azione, False)
    with transaction.atomic():
        area = _bloccata(area)
        riga = _riga(area, chiave)
        riga.titolo, riga.testo = form.cleaned_data["titolo"], form.cleaned_data["testo"]
        riga.invia_subito = form.cleaned_data["invia_subito"]
        riga.save(update_fields=["titolo", "testo", "invia_subito"])
    return _elenco(request, area, cambiato=True)


@post_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def elimina(request, pk, chiave):
    area = _area_gestita(request, pk)
    with transaction.atomic():
        area = _bloccata(area)
        _riga(area, chiave).delete()
        _rinumera(area)
    return _elenco(request, area, cambiato=True)


@post_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def sposta(request, pk, chiave):
    """Su o giù di un posto (`verso`); il primo non sale e l'ultimo non scende."""
    area = _area_gestita(request, pk)
    with transaction.atomic():
        area = _bloccata(area)
        riga = _riga(area, chiave)
        righe = list(SuggerimentoArea.objects.filter(area=area).order_by("ordine", "pk"))
        i = next(i for i, r in enumerate(righe) if r.pk == riga.pk)
        j = i - 1 if request.POST.get("verso") == "su" else i + 1
        if 0 <= j < len(righe):
            righe[i], righe[j] = righe[j], righe[i]
            for posto, r in enumerate(righe):
                if r.ordine != posto:
                    SuggerimentoArea.objects.filter(pk=r.pk).update(ordine=posto)
    return _elenco(request, area, cambiato=True)


@post_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def predefiniti(request, pk):
    """«Ripristina i predefiniti»: la lista dell'area si cancella e tornano le domande predefinite, come prima della
    prima modifica (anche quelle per app)."""
    area = _area_gestita(request, pk)
    with transaction.atomic():
        area = _bloccata(area)
        SuggerimentoArea.objects.filter(area=area).delete()
        ProgettoChat.objects.filter(pk=area.pk).update(suggerimenti_propri=False)
        area.suggerimenti_propri = False
    return _elenco(request, area, cambiato=True)


@post_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def nascondi(request, pk):
    """«Non suggerire più» una delle proprie domande frequenti in quest'area (vale solo per chi lo chiede)."""
    area = _area_visibile(request, pk)
    chiave = request.POST.get("chiave", "")
    if not re.fullmatch(r"[0-9a-f]{64}", chiave):
        raise Http404
    SuggerimentoNascosto.objects.get_or_create(utente=request.user, area=area, chiave=chiave)
    return _elenco(request, area, cambiato=True)


@post_con_accesso
@permission_required("ai.view_conversazione", raise_exception=True)
def ripristina(request, pk):
    area = _area_visibile(request, pk)
    SuggerimentoNascosto.objects.filter(utente=request.user, area=area).delete()
    return _elenco(request, area, cambiato=True)
