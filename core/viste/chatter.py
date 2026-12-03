"""Pannello del chatter nel dettaglio: messaggi, note, allegati, follower, attività (viste HTMX con fallback)."""
import datetime

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.core.validators import validate_email
from django.utils import timezone
from django.views.decorators.http import require_GET

from core.decoratori import post_con_accesso
from core import allegati, attivita, chatter
from core.generici import ct_di, vista_e_oggetto
from core.models import AttivitaPianificata, Messaggio, TipoAttivita

PER_PAGINA = 20
MAX_ESTERNI = 10


def contesto_chatter(request, vista, obj, pagina=1, errore="", bozza=""):
    pagina_messaggi = Paginator(chatter.messaggi_di(obj), PER_PAGINA).get_page(pagina)
    puo_modificare = vista.has_change_permission(request, obj)
    esterni = chatter.esterni_del_record(obj)
    return {
        "ct": ct_di(obj).pk, "obj": obj, "messaggi": pagina_messaggi,
        "follower": chatter.follower_di(obj), "segue": chatter.segue(obj, request.user),
        "fissati": list(chatter.fissati_di(obj)) if pagina in (1, "1") else [],
        "suggeriti": vista.indirizzi_suggeriti(obj),
        # i messaggi di questo record escono da AdaBox, e chi non può modificarlo scrive solo note interne
        "solo_note": bool(esterni) and not puo_modificare, "esterni": esterni,
        "errore": errore, "bozza": bozza,
        "allegati": allegati.di(obj), "puo_modificare": puo_modificare,
        "attivita": [{"a": a, "stato": attivita.stato(a), "gestibile": attivita.puo_gestire(request, vista, a)}
                     for a in attivita.di(obj)],
        "tipi": TipoAttivita.objects.all(), "oggi": timezone.localdate(),
        "utenti": get_user_model().objects.filter(is_active=True).order_by("first_name", "username"),
    }


def _pannello(request, vista, obj, errore="", bozza=""):
    return render(request, "core/chatter/_pannello.html",
                  {"chatter": contesto_chatter(request, vista, obj, errore=errore, bozza=bozza)})


def _risposta(request, vista, obj, errore="", bozza=""):
    """Il pannello aggiornato (HTMX) o il ritorno al dettaglio; `errore` compare in rosso nel pannello o in cima alla
    pagina, e `bozza` torna nel campo del testo per non perderlo."""
    if request.headers.get("HX-Request"):
        return _pannello(request, vista, obj, errore, bozza)
    if errore:
        messages.error(request, errore)
    return redirect(vista.url("dettaglio", pk=obj.pk))


@require_GET
@login_required
def pannello(request, ct, pk):
    vista, obj = vista_e_oggetto(request, ct, pk, "view")
    return _pannello(request, vista, obj)


@require_GET
@login_required
def altri_messaggi(request, ct, pk):
    vista, obj = vista_e_oggetto(request, ct, pk, "view")
    return render(request, "core/chatter/_messaggi.html",
                  {"chatter": contesto_chatter(request, vista, obj, request.GET.get("p", 1))})


def indirizzi(testo):
    """(validi, scartati) dagli indirizzi separati da virgola, punto e virgola o spazi; doppioni tolti."""
    validi, scartati, visti = [], [], set()
    for pezzo in testo.replace(";", ",").replace("\n", ",").replace(" ", ",").split(","):
        indirizzo = pezzo.strip().strip("<>")
        if not indirizzo or indirizzo.lower() in visti:
            continue
        try:
            validate_email(indirizzo)
        except ValidationError:
            scartati.append(indirizzo)
            continue
        visti.add(indirizzo.lower())
        validi.append(indirizzo)
    return validi, scartati


@post_con_accesso
def scrivi(request, ct, pk):
    """Nota interna o messaggio, con allegati. Per una nota basta poter vedere il record, e anche per un messaggio
    che resta ai follower. Un messaggio che esce da AdaBox, agli indirizzi esterni del record
    (ModelView.destinatari_esterni) o a quelli scelti in «Anche a», richiede di poter modificare il record."""
    vista, obj = vista_e_oggetto(request, ct, pk, "view")
    corpo = request.POST.get("corpo", "").strip()
    tipo = Messaggio.NOTA if request.POST.get("tipo") == "nota" else Messaggio.MESSAGGIO
    esterni = []
    scelti = ",".join(request.POST.getlist("a")).strip(", ")
    if tipo == Messaggio.MESSAGGIO and (scelti or chatter.esterni_del_record(obj)) \
            and not vista.has_change_permission(request, obj):
        if scelti:                                  # «Anche a» non compare a chi non può modificare il record
            raise PermissionDenied
        return _risposta(request, vista, obj, bozza=corpo, errore=(
            f"Il messaggio arriverebbe anche a {', '.join(chatter.esterni_del_record(obj))}: per scrivere fuori da "
            "AdaBox serve poter modificare la scheda. Scrivilo come «Nota interna» per i colleghi."))
    if tipo == Messaggio.MESSAGGIO and scelti:
        esterni, scartati = indirizzi(scelti)
        if scartati or len(esterni) > MAX_ESTERNI:
            return _risposta(request, vista, obj, bozza=corpo, errore=(
                f"Indirizzi non validi: {', '.join(scartati)}." if scartati
                else f"Al massimo {MAX_ESTERNI} indirizzi esterni per messaggio."))
    file = []
    for f in request.FILES.getlist("file"):
        try:
            file.append(allegati.salva(obj, f, request.user))
        except allegati.AllegatoNonValido as e:
            messages.error(request, str(e))
    if corpo or file:
        chatter.scrivi(obj, request.user, corpo, tipo, allegati=file, destinatari=esterni)
    else:
        messages.warning(request, "Scrivi un testo o allega un file.")
    return _risposta(request, vista, obj)


@post_con_accesso
def fissa(request, pk):
    """Fissa in cima (o rimette al suo posto) un messaggio o una nota: serve poter modificare il record."""
    m = get_object_or_404(Messaggio, pk=pk, tipo__in=(Messaggio.NOTA, Messaggio.MESSAGGIO))
    vista, obj = vista_e_oggetto(request, m.content_type_id, m.object_id, "change")
    chatter.fissa(m, request.POST.get("azione") != "togli")
    return _risposta(request, vista, obj)


@post_con_accesso
def segui(request, ct, pk):
    vista, obj = vista_e_oggetto(request, ct, pk, "view")
    if request.POST.get("azione") == "smetti":
        chatter.smetti(obj, request.user)
    else:
        chatter.segui(obj, request.user)
    return _risposta(request, vista, obj)


@post_con_accesso
def pianifica(request, ct, pk):
    vista, obj = vista_e_oggetto(request, ct, pk, "change")
    tipo = TipoAttivita.objects.filter(pk=request.POST.get("tipo") or 0).first()
    assegnatario = get_user_model().objects.filter(pk=request.POST.get("assegnatario") or request.user.pk,
                                                   is_active=True).first()
    try:
        scadenza = datetime.date.fromisoformat(request.POST["scadenza"]) if request.POST.get("scadenza") else None
    except ValueError:
        scadenza = None
    if tipo is None or assegnatario is None:
        messages.error(request, "Indica tipo e assegnatario dell'attività.")
    else:
        attivita.pianifica(obj, tipo, assegnatario, scadenza, request.POST.get("riepilogo", "").strip()[:200],
                           request.POST.get("nota", "").strip(), creato_da=request.user)
    return _risposta(request, vista, obj)


def _gestisci(request, pk):
    a = get_object_or_404(AttivitaPianificata, pk=pk)
    vista, obj = vista_e_oggetto(request, a.content_type_id, a.object_id, "view")
    if not attivita.puo_gestire(request, vista, a):
        raise PermissionDenied
    return a, vista, obj


@post_con_accesso
def attivita_fatta(request, pk):
    a, vista, obj = _gestisci(request, pk)
    attivita.segna_fatta(a, request.user, request.POST.get("esito", ""))
    return _dopo_attivita(request, vista, obj)


@post_con_accesso
def attivita_annulla(request, pk):
    a, vista, obj = _gestisci(request, pk)
    a.delete()
    return _dopo_attivita(request, vista, obj)


def _dopo_attivita(request, vista, obj):
    if request.POST.get("da") == "mie":
        return redirect("core:attivita")
    return _risposta(request, vista, obj)
