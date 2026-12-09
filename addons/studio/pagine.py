"""Pagine di Studio: elenco delle viste, editor, storico, esportazione e importazione."""
import json
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render

from . import campi, servizi
from .models import Personalizzazione
from core.decoratori import post_con_accesso

LEGGE = "studio.view_personalizzazione"           # elenco, editor in sola lettura, esportazione
PERMESSO = "studio.change_personalizzazione"      # salvare, ripristinare, importare


def _vista(modulo, slug):
    vista = servizi.trova(modulo, slug)
    if vista is None:
        raise Http404("Vista non trovata")
    return vista


@login_required
@permission_required(LEGGE, raise_exception=True)
def indice(request):
    personalizzate = {(p.modulo, p.vista): p for p in Personalizzazione.objects.exclude(dati={})}
    gruppi = [(nome, [(v, personalizzate.get((modulo, v.slug))) for v in viste]) for nome, modulo, viste in servizi.per_app()]
    # le viste con un form personalizzato e dei campi arrivati con un aggiornamento dell'app, da collocare
    da_collocare = {(v.modulo, v.slug) for _, viste in gruppi for v, p in viste if p and campi.campi_nuovi(v, p.dati)}
    return render(request, "studio/indice.html", {"gruppi": gruppi, "scrive": request.user.has_perm(PERMESSO),
                                                  "da_collocare": [f"{m}:{s}" for m, s in da_collocare]})


@login_required
@permission_required(LEGGE, raise_exception=True)
def editor(request, modulo, slug):
    """Chi ha solo LEGGE vede la vista com'è adattata, senza poterla salvare."""
    vista = _vista(modulo, slug)
    scrive = request.user.has_perm(PERMESSO)
    if request.method == "POST" and not scrive:
        raise PermissionDenied
    riga = Personalizzazione.objects.filter(modulo=modulo, vista=slug).first()
    originali = campi.valori_originali(vista)
    problemi = []
    if request.method == "POST":
        try:
            dati = json.loads(request.POST.get("dati", ""))
            if not isinstance(dati, dict):
                raise ValueError
        except ValueError:
            dati, problemi = {}, ["Dati dell'editor non validi."]
        dati = {k: v for k, v in dati.items() if k in originali}
        problemi = problemi or campi.errori(vista, dati)
        if not problemi:
            servizi.salva(vista, {**originali, **dati}, request.user)
            messages.success(request, f"Vista «{vista.verbose_name_plural}» salvata.")
            return redirect("studio:editor", modulo=modulo, slug=slug)
        for p in problemi:
            messages.error(request, p)
    attuali = {**originali, **campi.pulisci(vista, riga.dati if riga else {})}
    disponibili = campi.disponibili(vista, request.user)          # i campi personalizzati che la persona vede
    nomi = dict(disponibili["form"])
    campi_nuovi = [nomi.get(c, c) for c in campi.campi_nuovi(vista, riga.dati if riga else {})]
    stato = {"attuali": attuali, "originali": originali, "disponibili": disponibili,
             "obbligatori": campi.obbligatori(vista), "kanban": bool(vista.kanban_group),
             "form_modificabile": not vista.form_class, "sola_lettura": not scrive,
             "etichette_base": {n: str(vista.etichetta(n)) for n, _ in disponibili["list_display"] + disponibili["form"]
                                if not n.startswith(("@", "prop_"))}}
    return render(request, "studio/editor.html", {
        "vista": vista, "riga": riga, "stato": stato, "versioni": _versioni(riga), "campi_nuovi": campi_nuovi,
        "personalizzata": bool(riga and riga.dati), "url_vista": vista.url("lista"),
    })


def _versioni(riga):
    risultato = []
    for i, v in enumerate(riga.storico if riga else []):
        try:
            quando = datetime.fromisoformat(v.get("quando", ""))
        except ValueError:
            quando = None
        risultato.append({"indice": i, "quando": quando, "utente": v.get("utente", ""), "originale": not v.get("dati")})
    return risultato


@post_con_accesso
@permission_required(PERMESSO, raise_exception=True)
def ripristina(request, modulo, slug):
    vista = _vista(modulo, slug)
    indice = request.POST.get("versione", "")
    try:
        servizi.ripristina(vista, int(indice) if indice.isdigit() else None, request.user)
    except IndexError:
        raise Http404("Versione non trovata")
    messages.success(request, "Versione ripristinata." if indice.isdigit() else "Vista riportata all'originale.")
    return redirect("studio:editor", modulo=modulo, slug=slug)


@login_required
@permission_required(LEGGE, raise_exception=True)
def esporta(request):
    risposta = JsonResponse(servizi.esporta(request.user), json_dumps_params={"ensure_ascii": False, "indent": 2})
    risposta["Content-Disposition"] = 'attachment; filename="studio-personalizzazioni.json"'
    return risposta


@post_con_accesso
@permission_required(PERMESSO, raise_exception=True)
def importa(request):
    file = request.FILES.get("file")
    try:
        contenuto = json.loads(file.read().decode("utf-8")) if file else None
        importate, saltate = servizi.importa(contenuto, request.user)
    except (ValueError, UnicodeDecodeError, ValidationError) as e:
        messages.error(request, f"Importazione non riuscita: {'; '.join(getattr(e, 'messages', [str(e)]))}")
        return redirect("studio:indice")
    messages.success(request, f"Importati: {len(importate)}." + (f" Saltati: {', '.join(saltate)}." if saltate else ""))
    return redirect("studio:indice")
