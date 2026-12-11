"""«Le mie chat AI»: l'indirizzo da incollare nella chat, i collegamenti attivi della persona e il bottone per
scollegarli. I collegamenti sono personali: qui ognuno vede e revoca solo i propri, di tutte le sue aziende.
Poi le pagine del Global Admin, per ciò che vale per tutta l'istanza: le credenziali per Gemini Enterprise e i
programmi e gli indirizzi di ritorno ammessi."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from . import stato
from .models import ChatCollegata, ClientOAuth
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
    messages.success(request, f"Chat «{collegamento.nome_chat}» scollegata: da adesso non legge più niente. "
                              "Per pulizia toglila anche dall'elenco dei connettori della chat.")
    return redirect("connettore_ai:mie")


def _solo_global_admin(request):
    """Le pagine di ciò che vale per tutta l'istanza: solo il Global Admin (stato.global_admin)."""
    if not stato.global_admin(request.user):
        raise PermissionDenied


@login_required
def credenziali(request):
    """Gemini Enterprise non si registra da sé: il Global Admin crea qui identificativo e segreto e li copia nella
    console di Google. Il segreto si vede solo in questa risposta: qui ne resta l'impronta. Valgono per tutte le
    aziende, finché non le revoca."""
    from django.urls import reverse

    from . import clienti
    _solo_global_admin(request)
    contesto = {"indirizzo": stato.risorsa(), "ritorno": clienti.A_MANO["gemini"][1], "ambiti": f"{stato.AMBITO} offline_access",
                "url_autorizza": stato.base() + reverse("connettore_ai:autorizza"),
                "url_token": stato.base() + reverse("connettore_ai:token")}
    if request.method == "POST":
        client, segreto = clienti.crea_a_mano("gemini")
        contesto.update(client=client, segreto=segreto)
    contesto["create"] = (ClientOAuth.objects.filter(tipo=ClientOAuth.A_MANO)
                          .annotate(attivi=Count("collegamenti", filter=Q(collegamenti__revocato__isnull=True))))
    return render(request, "connettore_ai/credenziali.html", contesto)


@post_con_accesso
def revoca_credenziali(request, pk):
    from . import clienti
    _solo_global_admin(request)
    client = get_object_or_404(ClientOAuth, pk=pk, tipo=ClientOAuth.A_MANO)
    scollegate = clienti.revoca_a_mano(client, da=request.user)
    messages.success(request, f"Credenziali {client.client_id} revocate: Gemini Enterprise non le può più usare"
                              + (f", e {scollegate} chat collegate con queste sono scollegate." if scollegate else "."))
    return redirect("connettore_ai:credenziali")


class AmmessiForm(forms.Form):
    client_locali = forms.BooleanField(
        label="Ammetti i programmi sul computer dell'utente (Claude Code, Gemini CLI)", required=False,
        help_text="il ritorno dell'autorizzazione va a http://127.0.0.1 o http://localhost, su qualsiasi porta")
    ritorni_extra = forms.CharField(
        label="Altri indirizzi di ritorno ammessi", required=False,
        help_text="oltre a quelli di Claude, ChatGPT, Gemini e Le Chat: indirizzi https completi separati da spazi; con * in "
                  "fondo vale come inizio. Un indirizzo di ritorno riceve il codice che dà accesso ai dati: aggiungine solo "
                  "di fornitori di cui ti fidi")


@login_required
def ammessi(request):
    """I programmi e gli indirizzi di ritorno ammessi oltre alle chat note: valgono per tutta l'istanza, e li cambia
    solo il Global Admin (non stanno nelle impostazioni del modulo, che cambia anche l'Admin di una sola azienda)."""
    from . import clienti
    _solo_global_admin(request)
    form = AmmessiForm(request.POST or None, initial={k: clienti.impostazione(k) for k in clienti.DELL_ISTANZA})
    if request.method == "POST" and form.is_valid():
        for chiave in clienti.DELL_ISTANZA:
            valore = form.cleaned_data[chiave]
            clienti.imposta(chiave, " ".join(valore.split()) if isinstance(valore, str) else valore)
        # come «Le persone di questa azienda possono collegare…» spenta: ciò che non è più ammesso si scollega subito
        scollegate = clienti.revoca_ritorni_non_ammessi(da=request.user)
        messaggio = "Programmi e indirizzi ammessi salvati: valgono per tutte le aziende."
        if scollegate == 1:
            messaggio += " È scollegata 1 chat collegata con un programma o un indirizzo non più ammesso."
        elif scollegate:
            messaggio += f" Sono scollegate {scollegate} chat collegate con programmi o indirizzi non più ammessi."
        messages.success(request, messaggio)
        return redirect("connettore_ai:ammessi")
    return render(request, "connettore_ai/ammessi.html", {"form": form})
