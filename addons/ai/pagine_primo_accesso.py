"""Le azioni del primo accesso guidato alla chat: chiudere il benvenuto, i primi passi, i suggerimenti, il giro."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone

from core.decoratori import post_con_accesso

from . import preferenze as pref
from . import primo_accesso


@login_required
def preferenze(request):
    """«Le tue preferenze»: con la memoria diventano ricordi in tutte le aziende; senza, solo i collegamenti al profilo."""
    from core.azienda import consentite
    s = primo_accesso.stato(request.user)
    con_memoria = primo_accesso.con_memoria(request.user)
    if request.method == "POST":
        if con_memoria:
            risposte = request.POST.get("risposte", "") if request.POST.get("risposte") in dict(pref.RISPOSTE) else ""
            tu_lei = request.POST.get("tu_lei", "") if request.POST.get("tu_lei") in dict(pref.TU_LEI) else ""
            pref.salva(request.user, s, request.POST.get("occupazione", ""), risposte, tu_lei)
            if consentite(request.user):
                messages.success(request, "Fatto: Ada se lo ricorderà. Lo ritrovi in «Memoria».")
            else:
                messages.warning(request, "Non lavori ancora per nessuna azienda: i ricordi di Ada sono per azienda, per ora non si salvano.")
        else:
            s.preferenze_fatte = timezone.now()
            s.save(update_fields=["preferenze_fatte"])
        return redirect("ai:chat")
    return render(request, "ai/preferenze.html", {
        "con_memoria": con_memoria, "attuali": s.preferenze or {}, "scelte_risposte": pref.RISPOSTE,
        "scelte_tu_lei": pref.TU_LEI, "piu_aziende": len(consentite(request.user)) > 1,
    })


@post_con_accesso
def nascondi_primi_passi(request):
    s = primo_accesso.stato(request.user)
    s.primi_passi_nascosti = True
    s.save(update_fields=["primi_passi_nascosti"])
    return redirect("ai:chat")


@post_con_accesso
def mostra_primi_passi(request):
    s = primo_accesso.stato(request.user)
    s.primi_passi_nascosti = False
    s.primi_passi_finiti = None
    s.save(update_fields=["primi_passi_nascosti", "primi_passi_finiti"])
    return redirect("ai:chat")


@post_con_accesso
def suggerimento_visto(request, chiave):
    primo_accesso.segna_visto(request.user, chiave)
    if request.headers.get("HX-Request"):
        return HttpResponse("")
    da_dove = request.META.get("HTTP_REFERER", "")
    return redirect(da_dove if url_has_allowed_host_and_scheme(da_dove, allowed_hosts={request.get_host()}) else "ai:chat")


@post_con_accesso
def giro_visto(request):
    s = primo_accesso.stato(request.user)
    s.giro_visto = timezone.now()
    s.save(update_fields=["giro_visto"])
    return HttpResponse(status=204)


@post_con_accesso
def salta_benvenuto(request):
    s = primo_accesso.stato(request.user)
    s.benvenuto_chiuso = timezone.now()
    s.save(update_fields=["benvenuto_chiuso"])
    if request.headers.get("HX-Request"):
        return render(request, "ai/_saluto.html")
    return redirect("ai:chat")
