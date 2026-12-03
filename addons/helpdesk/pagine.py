"""Pagine pubbliche dell'helpdesk: la valutazione dal link nell'email e la guida online."""
from django.conf import settings
from django.core import signing
from django.db.models import F
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core import attivita, chatter, modelli_email
from core.generici import url_record
from core.models import Azienda, Messaggio, TipoAttivita
import theme

from . import guida as motore
from .lavori import SALE_VALUTAZIONE
from .models import Articolo, CategoriaArticolo, Ticket, Valutazione

GIORNI_VALIDITA = 90


def chi_ha_seguito(ticket):
    """Chi riceve l'attività o l'avviso per un voto: l'assegnatario, se è attivo, altrimenti il primo membro attivo del
    team del ticket. None se non c'è nessuno."""
    if ticket.assegnatario_id and ticket.assegnatario.is_active:
        return ticket.assegnatario
    return ticket.team.membri.filter(is_active=True).order_by("pk").first() if ticket.team_id else None


def _tipo_richiamo():
    """Il tipo dell'attività per richiamare il cliente: «Chiamata», che il kernel crea all'installazione; se è stato
    tolto, il primo tipo; se non ce n'è nessuno, si crea di nuovo «Chiamata»."""
    return (TipoAttivita.objects.filter(nome__iexact="Chiamata").first()
            or TipoAttivita.objects.order_by("ordine", "pk").first()
            or TipoAttivita.objects.create(nome="Chiamata", icona="user", giorni=1, ordine=20))


def _stelle(voto):
    return "★" * voto + "☆" * (5 - voto)


def registra_voto(ticket, valutazione, voto_prima=None):
    """Ogni voto, anche cambiato, lascia una nota nel ticket. Quando il voto diventa basso (1 o 2) chi ha seguito il
    ticket riceve l'attività «Richiama il cliente»; quando diventa buono (4 o 5) riceve un'email. Con 3 niente.
    Restituisce chi ha seguito il ticket, o None."""
    if voto_prima is None:
        testo = f"Valutazione del cliente: {valutazione.stelle}"
    elif voto_prima == valutazione.voto:
        testo = f"Il cliente ha aggiornato la valutazione: {valutazione.stelle}"
    else:
        testo = f"Il cliente ha cambiato la valutazione: da {_stelle(voto_prima)} a {valutazione.stelle}"
    chatter.scrivi(ticket, None, f"{testo}\n{valutazione.commento}".strip(), tipo=Messaggio.NOTA)
    chi = chi_ha_seguito(ticket)
    if chi is None:
        return None
    if valutazione.voto <= 2 and (voto_prima is None or voto_prima > 2):
        attivita.pianifica(ticket, _tipo_richiamo(), chi, riepilogo=f"Richiama il cliente: valutazione {valutazione.voto}/5")
    elif valutazione.voto >= 4 and (voto_prima is None or voto_prima < 4) and chi.email:
        modelli_email.messaggio("helpdesk.voto", ticket.azienda, {
            "ticket": str(ticket), "voto": valutazione.voto, "commento": valutazione.commento,
            "link": f"{settings.SITO_URL}{url_record(ticket) or ''}"}, [chi.email]).send(fail_silently=True)
    return chi


def valuta(request, token):
    try:
        pk = signing.loads(token, salt=SALE_VALUTAZIONE, max_age=GIORNI_VALIDITA * 86400)
    except signing.BadSignature:
        return render(request, "helpdesk/valuta.html", {"scaduto": True}, status=400)
    ticket = get_object_or_404(Ticket, pk=pk)
    theme.per_azienda(request, ticket.azienda)
    esistente = Valutazione.objects.filter(ticket=ticket).first()
    if request.method == "POST":
        voto = request.POST.get("voto", "")
        if voto not in {"1", "2", "3", "4", "5"}:
            return render(request, "helpdesk/valuta.html", {"ticket": ticket, "esistente": esistente, "errore": True, "voti": range(1, 6)})
        voto_prima = esistente.voto if esistente else None
        esistente, _ = Valutazione.objects.update_or_create(ticket=ticket, defaults={
            "voto": int(voto), "commento": request.POST.get("commento", "")[:4000]})
        chi = registra_voto(ticket, esistente, voto_prima)
        return render(request, "helpdesk/valuta.html", {"ticket": ticket, "esistente": esistente, "grazie": True,
                                                        "seguito": chi is not None,
                                                        "avvisato": chi is not None and bool(chi.email)})
    return render(request, "helpdesk/valuta.html", {"ticket": ticket, "esistente": esistente, "voti": range(1, 6)})


def azienda_guida(request):
    """L'azienda della guida online: quella dell'indirizzo (`?azienda=…`), altrimenti la prima attiva. Ogni azienda
    ha la sua guida, con i suoi articoli e la sua grafica."""
    attive = Azienda.objects.filter(attiva=True).order_by("pk")
    scelta = request.GET.get("azienda", "").strip()
    if not scelta:
        return attive.first()
    azienda = attive.filter(pk=scelta).first() if scelta.isdigit() else None
    if azienda is None:
        raise Http404
    return azienda


def url_guida(azienda):
    """L'indirizzo completo della guida online di un'azienda, da dare ai clienti."""
    return f"{settings.SITO_URL}{reverse('helpdesk:guida')}?azienda={azienda.pk}"


def _visibili(azienda=None):
    articoli = Articolo.objects.filter(pubblicato=True, pubblico=True)
    return articoli.filter(azienda=azienda) if azienda is not None else articoli


def guida(request):
    azienda = azienda_guida(request)
    theme.per_azienda(request, azienda)
    testo = request.GET.get("q", "").strip()
    return render(request, "helpdesk/guida.html", {**contesto_guida(_visibili(azienda) if azienda else Articolo.objects.none(),
                                                                    testo), "azienda_guida": azienda})


def contesto_guida(articoli, testo):
    if testo:
        return {"q": testo, "risultati": motore.cerca(articoli, testo, 30)}
    categorie = (CategoriaArticolo.objects.filter(articoli__in=articoli).distinct()
                 .prefetch_related("articoli"))
    per_categoria = [{"categoria": c, "articoli": [a for a in c.articoli.all() if a in articoli]} for c in categorie]
    return {"q": "", "categorie": per_categoria, "senza": articoli.filter(categoria=None),
            "popolari": articoli.order_by("-visite")[:5]}


def articolo(request, pk):
    voce = get_object_or_404(_visibili(), pk=pk)
    theme.per_azienda(request, voce.azienda)
    Articolo.objects.filter(pk=pk).update(visite=F("visite") + 1)
    indietro = f"{reverse('helpdesk:guida')}?azienda={voce.azienda_id}"
    return render(request, "helpdesk/articolo.html", {"articolo": voce, "utile_url": reverse("helpdesk:guida_utile", args=[pk]),
                                                      "indietro": indietro, "voto_dato": _voto_dato(request, pk)})


def _voto_dato(request, pk):
    return pk in request.session.get("guida_voti", [])


def registra_utilita(request, articoli, pk):
    """Un voto per sessione: si conta quanto serve l'articolo, non chi l'ha letto."""
    voce = get_object_or_404(articoli, pk=pk)
    if not _voto_dato(request, pk):
        campo = "utile_si" if request.POST.get("utile") == "si" else "utile_no"
        Articolo.objects.filter(pk=voce.pk).update(**{campo: F(campo) + 1})
        request.session["guida_voti"] = [*request.session.get("guida_voti", []), pk]
    return voce


@require_POST
def guida_utile(request, pk):
    registra_utilita(request, _visibili(), pk)
    return redirect("helpdesk:guida_articolo", pk=pk)


def guida_cerca(request):
    azienda = azienda_guida(request)
    articoli = _visibili(azienda) if azienda else Articolo.objects.none()
    return JsonResponse({"articoli": [{"titolo": a.titolo, "url": reverse("helpdesk:guida_articolo", args=[a.pk])}
                                      for a in motore.cerca(articoli, request.GET.get("q", ""))]})

