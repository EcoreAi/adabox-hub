"""Le azioni del primo accesso guidato alla chat: chiudere il benvenuto, i primi passi, i suggerimenti, il giro."""
from django.shortcuts import redirect, render
from django.utils import timezone

from core.decoratori import post_con_accesso

from . import primo_accesso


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
def salta_benvenuto(request):
    s = primo_accesso.stato(request.user)
    s.benvenuto_chiuso = timezone.now()
    s.save(update_fields=["benvenuto_chiuso"])
    if request.headers.get("HX-Request"):
        return render(request, "ai/_saluto.html")
    return redirect("ai:chat")
