from django.core.exceptions import PermissionDenied

from core import cifratura
from core.viste import Inline, ModelView, register
from core.viste.azioni import NonRiuscito

from .forms import AssistenteForm, ChiaveAziendaForm, PianificataForm, ProgettoChatForm, ProviderForm, ServerMCPForm, ServizioVoceForm
from .models import (AnelloCatena, Assistente, ChiaveAzienda, IndiceDocumento, Modello, OblioDocumento, Pianificata, Profilo, Proposta, Provider, MemoriaUtente, ProgettoChat, ServerMCP, ServizioVoce, StrumentoSpento,
                     ValutazioneRisposta, Turno)


def _riservato(request, provider):
    """Un provider fornito con il piano, con i suoi modelli e i loro prezzi, lo cambia solo il Global Admin: la chiave
    non è del cliente, e chi ne cambiasse l'URL se la farebbe mandare."""
    return provider is not None and provider.gestito and not request.user.is_superuser


def _senza_gestiti(base):
    """Sottoclasse del form in cui il provider si sceglie solo tra quelli non forniti con il piano."""
    def __init__(self, *args, **kwargs):
        base.__init__(self, *args, **kwargs)
        self.fields["provider"].queryset = self.fields["provider"].queryset.filter(gestito=False)
    return type(base)(base.__name__, (base,), {"__init__": __init__, "__module__": base.__module__})



class _DelleSueAziende:
    """Le pagine di amministrazione dell'assistente valgono per tutte le aziende (tra_aziende) solo per il Global Admin;
    chi amministra l'assistente in un'azienda vede le sue. Le voci di tutta l'istanza (azienda vuota) le vede se
    `globali`, ma non le cambia. Prima Registro modifiche, Consumi, chiavi, profili e servizi voce erano aperti su tutte
    le aziende (revisione del 27/11/2026, sicurezza 8)."""
    globali = True

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        from django.db.models import Q

        from core.azienda import consentite
        filtro = Q(azienda__in=consentite(request.user))
        return qs.filter(filtro | Q(azienda__isnull=True) if self.globali else filtro)

    def _di_tutti(self, request, obj):
        return obj is not None and getattr(obj, "azienda_id", 0) is None and not request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return not self._di_tutti(request, obj) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not self._di_tutti(request, obj) and super().has_delete_permission(request, obj)

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None or request.user.is_superuser or "azienda" not in getattr(base, "base_fields", {}):
            return base
        from core.azienda import consentite
        aziende = [a.pk for a in consentite(request.user)]

        class SoloLeSue(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                campo = self.fields.get("azienda")
                if campo is not None:
                    campo.queryset = campo.queryset.filter(pk__in=aziende)
                    campo.required = True
        return SoloLeSue

@register
class ProviderView(ModelView):
    model = Provider
    api = False                   # contiene segreti o credenziali: niente API
    slug = "provider"
    list_display = ["nome", "tipo", "chiave", "locale", "gestito", "attivo"]
    form_class = ProviderForm
    form_layout = [("Provider", [("nome", "tipo"), "base_url", ("nuova_chiave", "togli_chiave"), ("locale", "attivo"), "gestito"])]

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None:
            return base
        return type("ProviderFormUtente", (base,), {"global_admin": request.user.is_superuser})

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and not _riservato(request, obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and not _riservato(request, obj)

    def save_model(self, request, obj, form, change):
        """L'ultimo controllo, qualunque sia la strada (pagina, API, importazione, assistente): chi non è Global Admin
        non crea un provider fornito con il piano e non tocca uno che lo è."""
        if not request.user.is_superuser and (obj.gestito or (change and Provider.objects.filter(pk=obj.pk, gestito=True).exists())):
            raise PermissionDenied
        super().save_model(request, obj, form, change)

    def layout_dettaglio(self):
        """Nella scheda niente campi del form per la chiave: la chiave mascherata e i modelli stanno nella sezione sotto."""
        via = {"nuova_chiave", "togli_chiave"}
        return [(t, [r for r in ([c for c in riga if c not in via] if isinstance(riga, (list, tuple)) else ([] if riga in via else [riga])
                                 for riga in righe) if r]) for t, righe in super().layout_dettaglio()]

    def col_chiave(self, obj):
        if obj.gestito:
            return "del piano" if obj.chiave_cifrata else "—"     # non è dell'azienda: nemmeno le ultime cifre
        try:
            return cifratura.mascherato(cifratura.decifra(obj.chiave_cifrata)) or "—"
        except cifratura.SegretoIlleggibile:
            return "illeggibile"
    col_chiave.short_description = "Chiave"


@register
class ChiaveAziendaView(_DelleSueAziende, ModelView):
    model = ChiaveAzienda
    api = False                   # contiene segreti o credenziali: niente API
    tra_aziende = True
    slug = "chiavi"
    list_display = ["provider", "azienda", "chiave"]
    form_class = ChiaveAziendaForm
    form_layout = [("Chiave dell'azienda", [("provider", "azienda"), "chiave"])]

    def get_form_class(self, request=None):
        return _senza_gestiti(super().get_form_class(request))     # su un provider fornito con il piano non varrebbe

    def col_chiave(self, obj):
        try:
            return cifratura.mascherato(cifratura.decifra(obj.chiave_cifrata))
        except cifratura.SegretoIlleggibile:
            return "illeggibile"
    col_chiave.short_description = "Chiave"


@register
class ModelloView(ModelView):
    model = Modello
    slug = "modelli"
    list_display = ["etichetta", "provider", "id_api", "contesto", "prezzo_input", "prezzo_output", "livello_chat", "attivo"]
    list_filter = ["provider", "attivo", "residenza_ue"]
    search_fields = ["etichetta", "id_api"]
    form_layout = [("Modello", [("provider", "id_api"), "etichetta", ("contesto", "max_output")]),
                   ("Prezzi in dollari per milione di token", [("prezzo_input", "prezzo_output"),
                                                               ("prezzo_cache_scrittura", "prezzo_cache_lettura")]),
                   ("Capacità", [("strumenti", "visione", "ragionamento"), ("residenza_ue", "attivo")]),
                   ("Nella chat", [("livello_chat", "sceglibile")])]

    # i modelli di un provider fornito con il piano: i prezzi fanno il costo che conta sulla quota e si fattura
    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        return base if request is None or request.user.is_superuser else _senza_gestiti(base)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and not (obj is not None and _riservato(request, obj.provider))

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and not (obj is not None and _riservato(request, obj.provider))

    def save_model(self, request, obj, form, change):
        prima = Modello.objects.filter(pk=obj.pk).select_related("provider").first() if change else None
        if _riservato(request, obj.provider) or (prima is not None and _riservato(request, prima.provider)):
            raise PermissionDenied
        super().save_model(request, obj, form, change)


@register
class ProfiloView(_DelleSueAziende, ModelView):
    model = Profilo
    tra_aziende = True
    slug = "profili"
    list_display = ["nome", "compito", "app", "azienda", "effort", "catena_modelli", "attivo"]
    list_filter = ["compito", "attivo"]
    form_layout = [("Profilo", [("nome", "compito"), ("app", "azienda"), ("effort", "max_token"), "attivo"])]
    inlines = [Inline(AnelloCatena, "profilo", ["modello", "ordine"], titolo="Catena dei modelli (in ordine)")]

    def col_catena_modelli(self, obj):
        return " → ".join(a.modello.etichetta for a in obj.catena.select_related("modello")) or "—"
    col_catena_modelli.short_description = "Catena"


@register
class ConsumiView(_DelleSueAziende, ModelView):
    """Ogni chiamata ai modelli (turni della chat, titoli, pianificate): token, costo, esito."""
    globali = False
    model = Turno
    storico = False
    tra_aziende = True
    slug = "consumi"
    verbose_name_plural = "consumi"
    list_display = ["iniziato", "utente", "azienda", "compito", "modello", "passi", "costo", "costo_fornito", "protetti", "stato"]
    list_filter = ["compito", "stato", "modello", "azienda", "iniziato"]
    # non nel testo delle risposte: le chat sono di chi le scrive, e chi guarda i consumi di tutti con una ricerca
    # saprebbe chi ha parlato di che cosa
    search_fields = ["utente__username", "errore"]
    form_layout = [("Turno", [("iniziato", "finito"), ("utente", "azienda"), ("compito", "modello"),
                              ("stato", "passi"), ("costo", "costo_fornito"), "uso", "errore"])]
    readonly_fields = ["iniziato", "finito", "utente", "azienda", "compito", "modello", "stato", "passi", "costo",
                       "costo_fornito", "uso", "errore"]
    list_group_by = ["iniziato:mese", "utente", "modello", "compito", "azienda"]
    list_sum = ["costo", "costo_fornito"]
    graph = {"tipi": ["barre", "linee", "torta"], "misure": ["sum:costo", "sum:costo_fornito", "count"],
             "per": ["iniziato:mese", "utente", "modello", "compito"]}

    def col_costo(self, obj):
        return f"{obj.costo:.4f} $"
    col_costo.short_description = "Costo"

    def col_costo_fornito(self, obj):
        return f"{obj.costo_fornito:.4f} $" if obj.costo_fornito else "—"
    col_costo_fornito.short_description = "Sul piano"

    def col_protetti(self, obj):
        return (obj.provenienza or {}).get("pii") or "—"
    col_protetti.short_description = "Dati protetti"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False                     # sono i costi del mese: su di loro si calcolano quote, tetto e fatture


@register
class PianificataView(ModelView):
    funzione = "pianificate"
    """Le attività che l'assistente esegue da solo: ognuno vede le proprie, gli amministratori tutte."""
    model = Pianificata
    tra_aziende = True
    slug = "pianificate"
    list_display = ["nome", "quando", "attiva", "prossima", "esito"]
    list_filter = ["attiva", "ricorrenza"]
    search_fields = ["nome", "istruzioni"]
    form_class = PianificataForm
    form_layout = [("Attività", ["nome", "istruzioni", ("ambito", "progetto"), "web"]),
                   ("Quando", [("ricorrenza", "alle"), "giorni", ("giorno_mese", "ogni_ore", "minuti_prima")]),
                   ("Risultato (sempre anche nella sua chat)", [("in_discuss", "per_email"), "attiva"])]
    readonly_fields = ["utente", "prossima", "ultima", "esito", "errori", "conversazione"]
    buttons = ["esegui_ora", "sospendi", "riattiva"]

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None:
            return base
        from . import aree
        progetti = aree.visibili(request.user, getattr(request, "azienda", None))
        return type("PianificataFormUtente", (base,), {"progetti_utente": progetti})

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(utente=request.user)

    def save_model(self, request, obj, form, change):
        from .pianificate import calcola_prossima
        if not change:
            obj.utente, obj.azienda = request.user, getattr(request, "azienda", None)
        obj.prossima = calcola_prossima(obj) if obj.attiva else None
        if obj.attiva:
            obj.errori = 0
        super().save_model(request, obj, form, change)

    def col_quando(self, obj):
        return obj.frequenza()
    col_quando.short_description = "Quando"

    def col_conversazione(self, obj):
        from django.urls import reverse
        from django.utils.html import format_html
        if not obj.conversazione_id:
            return "—"
        return format_html('<a href="{}">Apri la chat dei risultati</a>', reverse("ai:conversazione",
                                                                                   args=[obj.conversazione_id]))
    col_conversazione.short_description = "Risultati"

    def get_buttons(self, request, obj):
        nascosto = "sospendi" if not obj.attiva else "riattiva"
        return [(n, e) for n, e in super().get_buttons(request, obj) if n != nascosto]

    def esegui_ora(self, request, obj):
        from core import lavori
        lavori.accoda("ai.pianificate.esegui_id", pianificata_id=obj.pk, utente=request.user)
        return "Esecuzione avviata: il risultato arriva nella chat dei risultati tra poco."
    esegui_ora.short_description = "Esegui ora"

    def sospendi(self, request, obj):
        obj.attiva, obj.prossima = False, None
        obj.save(update_fields=["attiva", "prossima"])
        return f"«{obj}» sospesa."
    sospendi.short_description = "Sospendi"

    def riattiva(self, request, obj):
        from .pianificate import calcola_prossima
        obj.attiva, obj.errori, obj.prossima = True, 0, calcola_prossima(obj)
        obj.save(update_fields=["attiva", "errori", "prossima"])
        return f"«{obj}» riattivata: prossima esecuzione {obj.frequenza()}."
    riattiva.short_description = "Riattiva"


@register
class RegistroModificheView(_DelleSueAziende, ModelView):
    funzione = "scritture"
    """Registro delle modifiche proposte dall'assistente: chi, cosa, quando, esito (solo lettura)."""
    globali = False
    model = Proposta
    storico = False
    tra_aziende = True
    slug = "registro"
    verbose_name = "modifica dell'assistente"
    verbose_name_plural = "registro delle modifiche"
    list_display = ["creata", "utente", "azienda", "titolo", "rischio", "stato", "decisa"]
    list_filter = ["stato", "rischio", "utente", "azienda", "creata"]
    search_fields = ["titolo", "esito", "utente__username"]
    list_group_by = ["stato", "utente", "creata:mese"]
    form_layout = [("Proposta", [("creata", "decisa"), ("utente", "azienda"), "titolo", ("rischio", "stato"),
                                 "strumento", "argomenti", "dettagli", "riepilogo", "esito", "url"])]
    readonly_fields = ["creata", "decisa", "utente", "azienda", "titolo", "rischio", "stato", "strumento", "argomenti",
                       "dettagli", "riepilogo", "esito", "url"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@register
class AssistenteView(ModelView):
    funzione = "assistenti"
    """Assistenti configurabili: istruzioni, strumenti e modello propri; quello di un'app risponde nelle chat
    limitate a quell'app e fa da esperto per gli altri."""
    model = Assistente
    slug = "assistenti"
    list_display = ["nome", "app", "predefinito", "profilo", "n_strumenti", "attivo"]
    list_filter = ["attivo", "app"]
    search_fields = ["nome", "descrizione", "istruzioni"]
    form_class = AssistenteForm
    form_layout = [("Assistente", [("nome", "app"), "descrizione", ("predefinito", "attivo"), "istruzioni"]),
                   ("Strumenti e modello", ["strumenti", ("profilo", "gruppi")]),
                   ("Qualità", ["domande_oro"])]

    def col_n_strumenti(self, obj):
        return len(obj.strumenti) if obj.strumenti else "tutti"
    col_n_strumenti.short_description = "Strumenti"


@register
class ValutazioniView(ModelView):
    """I pollici sulle risposte, con la domanda: per capire dove l'assistente sbaglia. Si leggono e basta."""
    model = ValutazioneRisposta
    slug = "valutazioni"
    storico = False
    list_display = ["creata", "voto", "commento", "utente"]
    list_filter = ["voto", "creata"]
    search_fields = ["commento", "messaggio__testo"]
    form_layout = [("Valutazione", [("creata", "voto"), ("utente", "commento")])]
    readonly_fields = ["creata", "voto", "utente", "commento"]
    company_field = "azienda"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@register
class IndiceDocumentiView(ModelView):
    """Come l'assistente legge ogni documento: indicizzato, in parte, scansione senza testo, file protetto. Si vedono
    solo i documenti che l'utente vede nell'archivio."""
    funzione = "conoscenza"
    model = IndiceDocumento
    slug = "indice"
    storico = False
    company_field = "azienda"
    list_display = ["nome", "stato", "pagine", "frammenti", "messaggio", "aggiornato", "apri"]
    list_filter = ["stato", "aggiornato"]
    search_fields = ["nome", "riassunto"]
    list_group_by = ["stato"]
    form_layout = [("Documento", [("nome", "stato"), "messaggio", ("pagine", "caratteri", "frammenti"), "aggiornato"]),
                   ("Riassunto", ["riassunto"])]
    readonly_fields = ["nome", "stato", "messaggio", "pagine", "caratteri", "frammenti", "aggiornato", "riassunto"]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        azienda = getattr(request, "azienda", None)
        from django.apps import apps
        if azienda is None or not apps.is_installed("documenti"):
            return qs.none()
        from documenti import accesso
        return qs.filter(documento_id__in=accesso.documenti(request.user, azienda).values("pk"))

    def col_apri(self, obj):
        from django.urls import NoReverseMatch, reverse
        from django.utils.html import format_html
        try:
            return format_html('<a class="ui-link" href="{}">Apri il documento</a>',
                               reverse("documenti:documenti_dettaglio", args=[obj.documento_id]))
        except NoReverseMatch:
            return ""
    col_apri.short_description = "Documento"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@register
class OblioDocumentiView(ModelView):
    """Il registro di «Fai dimenticare ad Ada»: chi ha escluso o riammesso un documento, quando, perché e quanto è
    stato tolto da indice e chat. Si legge e basta."""
    funzione = "conoscenza"
    model = OblioDocumento
    slug = "dimenticati"
    storico = False
    company_field = "azienda"
    list_display = ["creato", "nome", "azione", "utente", "motivo", "frammenti", "chat", "risposte"]
    list_filter = ["azione", "utente", "creato"]
    search_fields = ["nome", "motivo"]
    form_layout = [("Operazione", [("creato", "azione"), ("nome", "utente"), "motivo"]),
                   ("Cosa è stato tolto", [("frammenti", "chat"), ("risultati", "risposte"), ("riassunti", "documenti_chat")])]
    readonly_fields = ["creato", "azione", "nome", "utente", "motivo", "frammenti", "chat", "risultati", "risposte",
                       "riassunti", "documenti_chat"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class _SoloMie(ModelView):
    """Personali: anche un amministratore vede solo le sue."""
    company_field = "azienda"
    storico = False
    personale = True

    def get_queryset(self, request):
        return super().get_queryset(request).filter(utente=request.user)

    def save_model(self, request, obj, form, change):
        if not change:
            obj.utente = request.user
        super().save_model(request, obj, form, change)


@register
class MemoriaView(_SoloMie):
    funzione = "memoria"
    """Ciò che Ada ricorda di te in questa azienda: lo vedi tutto, lo cancelli quando vuoi."""
    model = MemoriaUtente
    slug = "memoria"
    list_display = ["testo", "creata"]
    search_fields = ["testo"]
    form_layout = [("Da ricordare", ["testo"])]
    readonly_fields = ["creata"]
    ai_descrizione = "Le cose che l'utente ha chiesto ad Ada di ricordare."


@register
class ProgettoChatView(_SoloMie):
    funzione = "aree_di_lavoro"
    """Chat raggruppate con istruzioni e file comuni."""
    model = ProgettoChat
    slug = "progetti"
    form_class = ProgettoChatForm
    form_layout = [("Area di lavoro", ["nome", "istruzioni", ("ambito", "cartella_documenti")]), ("App collegate", ["app_collegate"]),
                   ("Condivisione", ["membri"])]

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None:
            return base
        from . import archivio
        from . import aree
        from .pagine import app_selezionabili
        azienda = getattr(request, "azienda", None)
        return type("ProgettoChatFormUtente", (base,), {"cartelle": archivio.cartelle(request.user, azienda),
                                                        "app": [(a["slug"], a["label"]) for a in app_selezionabili(request.user)],
                                                        "candidati": aree.candidati(azienda, request.user) if azienda else None})

    # condivisa: i membri la vedono (dettaglio, file), ma solo chi l'ha creata la modifica o la elimina
    def get_queryset(self, request):
        from . import aree
        return ModelView.get_queryset(self, request).filter(pk__in=aree.visibili(request.user, getattr(request, "azienda", None)).values("pk"))

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.utente_id == request.user.pk)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (obj is None or (obj.utente_id == request.user.pk and not obj.personale))

    def save_model(self, request, obj, form, change):
        from . import aree
        super().save_model(request, obj, form, change)
        if "membri" in form.cleaned_data:
            aree.imposta_membri(obj, form.cleaned_data["membri"])

    def col_condivisa(self, obj):
        n = obj.membri.count()
        return f"con {n} {'persona' if n == 1 else 'persone'}" if n else "no"
    col_condivisa.short_description = "Condivisa"

    def col_di(self, obj):
        return obj.utente.get_full_name() or obj.utente.username
    col_di.short_description = "Di"

    def layout_dettaglio(self):                      # cartella e membri si vedono nella sezione dell'area, con nomi veri
        via = {"cartella_documenti", "membri"}
        sezioni = [(t, [[c for c in riga if c not in via] for riga in righe]) for t, righe in super().layout_dettaglio()]
        return [(t, [r for r in righe if r]) for t, righe in sezioni if any(righe)]
    list_display = ["nome", "di", "condivisa", "creato"]
    search_fields = ["nome", "istruzioni"]
    readonly_fields = ["creato"]


@register
class ServerMCPView(ModelView):
    funzione = "mcp"
    """I sistemi esterni di cui Ada usa gli strumenti. Gli strumenti si accendono uno per uno, dopo averli letti."""
    model = ServerMCP
    api = False                   # contiene segreti o credenziali: niente API
    slug = "mcp"
    list_display = ["nome", "url", "token", "attivo", "aggiornato", "ultimo_errore"]
    form_class = ServerMCPForm
    form_layout = [("Server", ["nome", "url", "rete_interna", "attivo", "nuovo_token"])]
    company_field = "azienda"
    storico = False
    personale = True
    buttons = ["leggi_strumenti"]

    def layout_dettaglio(self):
        return [(t, [[c for c in riga if c != "nuovo_token"] for riga in righe if riga != ["nuovo_token"]]) for t, righe in super().layout_dettaglio()]

    def col_token(self, obj):
        try:
            return cifratura.mascherato(cifratura.decifra(obj.token_cifrato)) or "—"
        except cifratura.SegretoIlleggibile:
            return "illeggibile"
    col_token.short_description = "Token"

    def leggi_strumenti(self, request, obj):
        from . import mcp
        try:
            voci = mcp.aggiorna(obj)
        except mcp.ErroreMCP as e:
            raise NonRiuscito(f"Strumenti non letti: {e}") from e
        return (f"Letti {len(voci)} strumenti. Quelli nuovi o cambiati dal server sono spenti: leggili e accendi solo quelli "
                "che servono.")
    leggi_strumenti.short_description = "Leggi gli strumenti dal server"
    leggi_strumenti.ai = False


@register
class ServizioVoceView(_DelleSueAziende, ModelView):
    funzione = "voce"
    """I servizi vocali: chi legge le risposte (Kokoro in locale o un fornitore cloud) e chi trascrive in cloud."""
    model = ServizioVoce
    api = False                   # contiene segreti o credenziali: niente API
    slug = "voce"
    tra_aziende = True
    list_display = ["nome", "uso", "tipo", "azienda", "chiave", "nel_mese", "attivo"]
    form_class = ServizioVoceForm
    form_layout = [("Servizio", [("nome", "uso"), ("tipo", "azienda"), "attivo", "nuova_chiave", "regione"]),
                   ("Voci (vuoto = quelle consigliate)", [("modello",), ("voce_it", "voce_en")]),
                   ("Costi (li imposta il Global Admin)", [("prezzo", "compresi_nel_piano")])]

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None:
            return base
        return type("ServizioVoceFormUtente", (base,), {"global_admin": request.user.is_superuser})

    def col_nel_mese(self, obj):
        """Quanto del piano del fornitore è andato questo mese (caratteri letti o minuti trascritti)."""
        if obj.locale or not (obj.prezzo or obj.compresi_nel_piano):
            return "—"
        from . import limiti
        usato, cosa = limiti.uso_del_piano(obj), "min" if obj.unita == "secondi" else "caratteri"
        return f"{usato} su {obj.compresi_nel_piano} {cosa}" if obj.compresi_nel_piano else f"{usato} {cosa}"
    col_nel_mese.short_description = "Usato nel mese"
    storico = False
    personale = True
    buttons = ["prova"]

    def layout_dettaglio(self):
        return [(t, [[c for c in riga if c != "nuova_chiave"] for riga in righe if riga != ["nuova_chiave"]]) for t, righe in super().layout_dettaglio()]

    def col_chiave(self, obj):
        if obj.locale:
            return "—"
        try:
            return cifratura.mascherato(obj.chiave()) or "manca"
        except cifratura.SegretoIlleggibile:
            return "illeggibile"
    col_chiave.short_description = "Chiave"

    def prova(self, request, obj):
        from . import voce
        if obj.azienda_id is None and not request.user.is_superuser:      # di tutta l'istanza: lo prova il Global Admin
            raise NonRiuscito("Questo servizio vale per tutta l'istanza: lo può provare solo il Global Admin.")
        if obj.uso == obj.TRASCRIZIONE:
            try:                                    # un secondo di silenzio: basta a sapere se chiave e modello vanno
                voce.trascrivi_cloud(obj, voce.silenzio_wav(), "prova.wav", "audio/wav", "it")
            except voce.ErroreVoce as e:
                raise NonRiuscito(f"Prova non riuscita: {e}") from e
            return "Prova riuscita: il servizio risponde e accetta la chiave e il modello."
        try:
            for lingua, frase in (("it", "Buongiorno, sono Ada."), ("en", "Hello, I am Ada.")):
                voce.sintetizza(obj, frase, lingua)
        except voce.ErroreVoce as e:
            raise NonRiuscito(f"Prova non riuscita: {e}") from e
        return "Prova riuscita: il servizio legge in italiano e in inglese."
    prova.short_description = "Prova il servizio"
    prova.ai = False


@register
class StrumentiSpentiView(ModelView):
    """Gli strumenti spenti a mano, in sola lettura: si spengono e riaccendono dalla pagina «Strumenti». La vista c'è
    perché i cambi finiscano nel registro delle modifiche."""
    model = StrumentoSpento
    api = False
    slug = "strumenti_spenti"
    list_display = ["nome", "azienda", "spento_da", "spento_il"]
    list_filter = ["azienda"]
    search_fields = ["nome"]
    readonly_fields = ["nome", "azienda", "spento_da", "spento_il"]
    form_layout = [("Strumento spento", [("nome", "azienda"), ("spento_da", "spento_il")])]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

