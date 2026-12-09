"""«Le mie chat AI»: l'indirizzo da incollare nella chat, i collegamenti attivi della persona e il bottone per
scollegarli. I collegamenti sono personali: qui ognuno vede e revoca solo i propri, di tutte le sue aziende."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from . import stato
from .models import ChatCollegata
from core.decoratori import post_con_accesso


def nomi_app():
    """{slug: nome} delle app installate, come le chiama la pagina del consenso (anche con il nome scelto dall'Admin)."""
    from core.registry import modules
    etichette = modules.etichette()
    return {slug: etichette.get(slug) or m.name for slug, m in modules.manifests_attivi().items()}


@login_required
@permission_required(stato.PERMESSO, raise_exception=True)
def mie(request):
    from core.registry import modules
    collegabili = stato.aziende_collegabili(request.user)
    collegamenti = list(ChatCollegata.objects.filter(utente=request.user, revocato__isnull=True, azienda__in=collegabili)
                        .select_related("client", "azienda").annotate(n_chiamate=Count("chiamate")))
    nomi = nomi_app()
    for c in collegamenti:
        c.nomi_app = [nomi.get(slug, slug) for slug in c.app]
    return render(request, "connettore_ai/mie.html", {
        "indirizzo": stato.risorsa(), "collegabili": collegabili, "collegamenti": collegamenti,
        "spento": stato.spento(), "in_chiaro": stato.base().startswith("http://"),
        "scheda_impostazioni": modules.manifests_attivi()["connettore_ai"].name})


@post_con_accesso
def scollega(request, pk):
    collegamento = get_object_or_404(ChatCollegata, pk=pk, utente=request.user)
    collegamento.revoca(da=request.user)
    messages.success(request, f"{collegamento.get_fornitore_display()} scollegata: da adesso non legge più niente. "
                              "Per pulizia toglila anche dall'elenco dei connettori della chat.")
    return redirect("connettore_ai:mie")


@login_required
@permission_required("connettore_ai.add_clientoauth", raise_exception=True)
def credenziali(request):
    """Gemini Enterprise non si registra da sé: un amministratore crea qui identificativo e segreto e li copia nella
    console di Google. Il segreto si vede solo in questa risposta: qui ne resta l'impronta."""
    from django.urls import reverse

    from . import clienti
    contesto = {"indirizzo": stato.risorsa(), "ritorno": clienti.A_MANO["gemini"][1], "ambiti": f"{stato.AMBITO} offline_access",
                "url_autorizza": stato.base() + reverse("connettore_ai:autorizza"),
                "url_token": stato.base() + reverse("connettore_ai:token")}
    if request.method == "POST":
        client, segreto = clienti.crea_a_mano("gemini")
        contesto.update(client=client, segreto=segreto)
    return render(request, "connettore_ai/credenziali.html", contesto)
