"""Le pagine pubbliche della prenotazione: scelta del giorno e dell'orario, dati, conferma; annullamento dal link.
Contro i robot: il campo trappola «sito» e al massimo PRENOTAZIONI_ORA tentativi di prenotazione l'ora per indirizzo."""
import datetime
import hashlib

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

import theme

from . import prenotazioni
from .models import Prenotazione, TipoAppuntamento


PRENOTAZIONI_ORA = 10
TROPPE = "Troppe prenotazioni da questo indirizzo: riprova tra un'ora."


def _troppe(request):
    """Conta i tentativi di prenotazione dell'ora per indirizzo (della chiave resta solo un'impronta), come i moduli
    del sito del CRM. L'indirizzo è quello che legge il blocco degli accessi (django-axes): dietro il nginx di AdaBox
    l'ultimo valore di X-Forwarded-For, quello che i client non possono scrivere."""
    from axes.helpers import get_client_ip_address
    ip = get_client_ip_address(request) or request.META.get("REMOTE_ADDR", "") or ""
    chiave = "calendario.prenota:" + hashlib.sha256(ip.encode()).hexdigest()[:32]
    if cache.add(chiave, 1, 3600):
        return False
    try:
        return cache.incr(chiave) > PRENOTAZIONI_ORA
    except ValueError:                                  # scaduta proprio adesso
        cache.set(chiave, 1, 3600)
        return False


def _data(testo):
    try:
        return datetime.date.fromisoformat(testo) if testo else None
    except ValueError:
        return None


def prenota(request, codice):
    tipo = TipoAppuntamento.objects.filter(codice=codice, attivo=True).select_related("azienda").first()
    if tipo is None:
        raise Http404
    theme.per_azienda(request, tipo.azienda)
    errore, stato = "", 200
    if request.method == "POST" and not request.POST.get("sito"):          # «sito» è il campo trappola per i robot
        try:
            inizio = datetime.datetime.fromisoformat(request.POST.get("inizio", ""))
            inizio = inizio if timezone.is_aware(inizio) else timezone.make_aware(inizio)
        except ValueError:
            errore = "Scegli un orario."
        if not errore and _troppe(request):
            errore, stato = TROPPE, 429
        if not errore:
            try:
                p = prenotazioni.prenota(tipo, inizio, request.POST.get("nome", ""), request.POST.get("email", ""),
                                         request.POST.get("telefono", ""), request.POST.get("societa", ""),
                                         request.POST.get("note", ""))
            except ValidationError as e:
                errore = " ".join(e.messages)
            else:
                return render(request, "calendario/prenotata.html", {"p": p, "tipo": tipo, "link": prenotazioni.link(p)})
    tutte = prenotazioni.fasce(tipo)
    giorni = sorted({timezone.localdate(i) for i, _ in tutte})
    scelto = _data(request.GET.get("giorno") or request.POST.get("giorno"))
    if scelto not in giorni:
        scelto = giorni[0] if giorni else None
    orari = [timezone.localtime(i) for i, _ in tutte if timezone.localdate(i) == scelto]
    return render(request, "calendario/prenota.html", {"tipo": tipo, "giorni": giorni, "scelto": scelto, "orari": orari,
                                                        "errore": errore, "dati": request.POST}, status=stato)


def prenotazione(request, token):
    p = prenotazioni.da_token(token)
    if p is None:
        return render(request, "calendario/prenotazione.html", {"invalido": True}, status=400)
    theme.per_azienda(request, p.azienda)
    esito = ""
    passata = p.inizio <= timezone.now()
    if request.method == "POST" and request.POST.get("azione") == "annulla" and p.stato == Prenotazione.CONFERMATA and not passata:
        prenotazioni.annulla(p, da_cliente=True, motivo=request.POST.get("motivo", "").strip()[:500])
        esito = "L'appuntamento è annullato."
    return render(request, "calendario/prenotazione.html", {"p": p, "esito": esito, "passata": passata})
