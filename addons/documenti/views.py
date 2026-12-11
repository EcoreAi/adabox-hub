import datetime

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import redirect
from django.template.defaultfilters import filesizeformat
from django.urls import reverse
from django.utils import timezone

from core.viste import Inline, ModelView, register, schede

from . import accesso, quote, richieste, servizi
from .models import Cartella, Condivisione, Documento, MembroSpazio, QuotaUtente, Richiesta, Spazio, Tag


@register
class CartellaView(ModelView):
    model = Cartella
    slug = "cartelle"
    list_display = ["__str__", "modello"]
    search_fields = ["nome", "descrizione"]
    form_layout = [("Cartella", [("nome", "padre"), "descrizione"]),
                   ("Permessi", [("gruppi_lettura", "gruppi_scrittura"), "riservata"]),
                   ("Allegati dei record", ["modello"])]
    company_field = "azienda"

    def get_queryset(self, request):
        """Chi apre le Cartelle (anche con Ada) vede le cartelle che vede nell'archivio, come nell'albero: non quelle
        riservate ad altri gruppi né gli spazi di lavoro di cui non fa parte. Chi non le apre non ha questo elenco: per
        lui restano tutte nelle scelte delle altre app, come il collegamento di SharePoint (che esclude da sé gli spazi
        personali)."""
        qs = super().get_queryset(request)
        azienda = getattr(request, "azienda", None)
        if azienda is None or not self.has_view_permission(request):
            return qs
        return qs.filter(pk__in=[c.pk for c in accesso.visibili(request.user, azienda)])

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None:
            return base

        class Form(base):
            def clean_modello(self):
                modello = self.cleaned_data.get("modello")
                altre = Cartella.objects.filter(azienda=request.azienda, modello=modello).exclude(pk=self.instance.pk)
                if modello and altre.exists():
                    raise ValidationError("Un'altra cartella raccoglie già gli allegati di questo tipo di record.")
                return modello
        return Form

    def col___str__(self, obj):
        return obj.percorso()
    col___str__.short_description = "Cartella"


@register
class TagView(ModelView):
    model = Tag
    slug = "tag"
    list_display = ["nome", "colore"]
    search_fields = ["nome"]
    form_layout = [("Tag", [("nome", "colore")])]


@register
class DocumentoView(ModelView):
    model = Documento
    slug = "documenti"
    list_display = ["nome", "cartella", "proprietario", "dimensione", "creato"]
    list_filter = ["cartella", "tag", "proprietario", "creato"]
    search_fields = ["nome", "descrizione"]
    form_layout = [("Documento", [("nome", "cartella"), "tag", "descrizione"]), ("Altro", ["@proprieta"])]
    readonly_fields = ["mime", "dimensione", "proprietario", "bloccato_da", "creato", "modificato"]
    company_field = "azienda"
    list_group_by = ["cartella", "proprietario", "creato:mese"]
    chatter = True
    tracked_fields = ["nome", "cartella"]
    buttons = ["scarica", "blocca", "sblocca", "cestina"]

    def col_dimensione(self, obj):
        return filesizeformat(obj.dimensione)
    col_dimensione.short_description = "Dimensione"

    def get_queryset(self, request):
        qs = super().get_queryset(request).filter(cestinato_il__isnull=True).select_related("cartella", "proprietario")
        if accesso.gestore(request.user):
            if accesso.responsabili_vedono_personali(getattr(request, "azienda", None)):
                return qs
            # tutto, tranne gli spazi personali degli altri: sono privati se l'azienda non decide altrimenti
            return qs.exclude(Q(cartella__spazio__tipo=Spazio.PERSONALE) & ~Q(cartella__spazio__proprietario=request.user))
        return qs.filter(cartella__in=[c.pk for c in accesso.visibili(request.user, request.azienda)])

    def has_add_permission(self, request):
        return False                                  # si carica dall'archivio

    def get_form_class(self, request=None):
        """«Cartella» offre solo le cartelle in cui la persona carica; uno spostamento in un altro spazio passa dalle
        quote, come «Sposta» nell'archivio (vale anche per Ada, che usa questo form)."""
        base = super().get_form_class(request)
        if request is None:
            return base
        scrivibili = [c.pk for c in accesso.scrivibili(request.user, request.azienda)]

        class Form(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if "cartella" in self.fields:
                    ammesse = scrivibili + ([self.instance.cartella_id] if self.instance.cartella_id else [])
                    self.fields["cartella"].queryset = self.fields["cartella"].queryset.filter(pk__in=ammesse)

            def clean(self):
                dati = super().clean()
                cartella = dati.get("cartella")
                if cartella is not None and self.instance.pk and cartella.pk != self.instance.cartella_id:
                    try:
                        quote.controlla_spostamento([self.instance], cartella)
                    except quote.QuotaSuperata as e:
                        self.add_error("cartella", f"Spostamento non fatto: {e}.")
                return dati
        return Form

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or accesso.puo_modificare(request.user, obj))

    def has_delete_permission(self, request, obj=None):
        return False                                  # si passa dal cestino

    def get_buttons(self, request, obj):
        nascosti = {"blocca"} if obj.bloccato_da_id else {"sblocca"}
        if not accesso.puo_modificare(request.user, obj):
            nascosti |= {"blocca", "sblocca", "cestina"}
        return [(n, e) for n, e in super().get_buttons(request, obj) if n not in nascosti]

    def scarica(self, request, obj):
        return redirect(reverse("documenti:scarica", args=[obj.pk]))
    scarica.short_description = "Scarica"
    scarica.ai = False
    scarica.permission = "view"

    def blocca(self, request, obj):
        obj.bloccato_da = request.user
        obj.save(update_fields=["bloccato_da"])
        return f"«{obj}» bloccato: ora lo modificano solo tu e i responsabili dei Documenti."
    blocca.short_description = "Blocca"

    def sblocca(self, request, obj):
        obj.bloccato_da = None
        obj.save(update_fields=["bloccato_da"])
        return f"«{obj}» sbloccato."
    sblocca.short_description = "Sblocca"

    def cestina(self, request, obj):
        servizi.cestina([obj])
        messages.success(request, f"«{obj}» spostato nel cestino.")
        return redirect(f"{reverse('documenti:archivio')}?cartella={obj.cartella_id}")
    cestina.short_description = "Sposta nel cestino"


@register
class CondivisioneView(ModelView):
    model = Condivisione
    slug = "condivisioni"
    list_display = ["nome", "cartella", "scadenza", "stato", "consente_caricamento", "creata_da"]
    list_filter = ["consente_caricamento", "scadenza", "creata_da"]
    search_fields = ["nome"]
    form_layout = [("Condivisione", [("nome", "scadenza"), "cartella", "documenti", "consente_caricamento"])]
    readonly_fields = ["creata_da", "creata"]
    company_field = "azienda"
    buttons = ["revoca"]

    def col_stato(self, obj):
        return "revocata" if obj.revocata else "attiva" if obj.attiva else "scaduta"
    col_stato.short_description = "Stato"

    def get_queryset(self, request):
        """I link su cartelle e documenti che la persona vede, più quelli che ha creato; i responsabili tutti."""
        return accesso.condivisioni(request.user, getattr(request, "azienda", None), super().get_queryset(request))

    def has_change_permission(self, request, obj=None):
        """I responsabili modificano tutti i link; chi li crea, anche con il livello «Lavoro», i suoi."""
        return super().has_change_permission(request, obj) or (
            obj is not None and obj.creata_da_id == request.user.pk and self._perm(request, "add"))

    def get_form_class(self, request=None):
        """Cartelle e documenti tra quelli che si vedono, più quelli che il link ha già: chi non li vede più (gruppi
        cambiati, tolto da uno spazio) salva il link senza perderli, come per le scelte delle altre viste."""
        base = super().get_form_class(request)
        if request is None:
            return base
        visibili = [c.pk for c in accesso.visibili(request.user, request.azienda)]

        class Form(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                cartella, documenti = [], []
                if not self.instance.pk:
                    self.initial.setdefault("scadenza", timezone.localdate() + datetime.timedelta(days=30))
                else:
                    cartella = [self.instance.cartella_id] if self.instance.cartella_id else []
                    documenti = list(self.instance.documenti.values_list("pk", flat=True))
                self.fields["cartella"].queryset = Cartella.objects.filter(pk__in=visibili + cartella)
                self.fields["documenti"].queryset = Documento.objects.filter(
                    Q(cartella__in=visibili, cestinato_il__isnull=True) | Q(pk__in=documenti))

            def clean(self):
                dati = super().clean()
                if not dati.get("cartella") and not dati.get("documenti"):
                    raise ValidationError("Condividi una cartella o almeno un documento.")
                if dati.get("consente_caricamento") and not dati.get("cartella"):
                    self.add_error("consente_caricamento", "Per ricevere file serve una cartella.")
                elif dati.get("consente_caricamento") and not accesso.puo_scrivere(request.user, dati["cartella"]):
                    self.add_error("consente_caricamento", "Non puoi caricare in questa cartella.")
                return dati
        return Form

    def save_model(self, request, obj, form, change):
        if not change:
            obj.creata_da = request.user
        super().save_model(request, obj, form, change)

    def get_buttons(self, request, obj):
        if obj.revocata or not self.has_change_permission(request, obj):
            return []
        return super().get_buttons(request, obj)

    def revoca(self, request, obj):
        obj.revocata = True
        obj.save(update_fields=["revocata"])
        return f"Il link «{obj}» non funziona più."
    revoca.short_description = "Revoca il link"
    revoca.rischio = "irreversibile"
    revoca.permission = "view"                         # chi può modificare il link (get_buttons), anche se l'ha solo creato


@register
class RichiestaView(ModelView):
    model = Richiesta
    slug = "richieste"
    list_display = ["titolo", "destinatario", "scadenza", "stato", "cartella", "richiesta_da"]
    list_filter = ["stato", "destinatario", "scadenza"]
    search_fields = ["titolo", "descrizione"]
    form_layout = [("Richiesta", ["titolo", ("destinatario", "scadenza"), "cartella", "descrizione"])]
    readonly_fields = ["stato", "richiesta_da", "documento", "creata"]
    company_field = "azienda"
    list_group_by = ["stato", "destinatario"]
    kanban_group = "stato"
    kanban_fields = ["destinatario", "scadenza"]
    kanban_ricco = True
    kanban_colori = {"aperta": "azzurro", "completata": "verde", "annullata": "grigio"}
    chatter = True
    tracked_fields = ["stato", "destinatario", "scadenza"]
    buttons = ["annulla"]


    def kanban_queryset(self, qs):
        return qs.select_related("destinatario", "cartella")

    def kanban_scheda(self, request, obj):
        esito = {Richiesta.COMPLETATA: (*schede.FATTO, "Completata"), Richiesta.ANNULLATA: (*schede.FERMO, "Annullata")}.get(obj.stato) or schede.entro(obj.scadenza, "Entro il", "Scaduta il")
        return schede.scheda(esito, sottotitolo=str(obj.cartella), persona=schede.persona(obj.destinatario))

    def get_form_class(self, request=None):
        """«Dove va archiviato» offre le cartelle che si vedono, più quella che la richiesta ha già: chi non la vede più
        (gruppi cambiati, tolto da uno spazio) salva la richiesta senza doverla cambiare, come per le condivisioni."""
        base = super().get_form_class(request)
        if request is None:
            return base
        visibili = [c.pk for c in accesso.visibili(request.user, request.azienda)]

        class Form(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                attuale = [self.instance.cartella_id] if self.instance.pk and self.instance.cartella_id else []
                self.fields["cartella"].queryset = Cartella.objects.filter(pk__in=visibili + attuale)
                if not self.instance.pk:
                    self.initial.setdefault("scadenza", timezone.localdate() + datetime.timedelta(days=7))
        return Form

    def get_queryset(self, request):
        """Chi l'ha fatta, chi la riceve, chi vede la cartella di arrivo; i responsabili tutte."""
        qs = super().get_queryset(request)
        azienda, utente = getattr(request, "azienda", None), request.user
        if azienda is None or accesso.gestore(utente):
            return qs
        cartelle = [c.pk for c in accesso.visibili(utente, azienda)]
        return qs.filter(Q(richiesta_da=utente) | Q(destinatario=utente) | Q(cartella__in=cartelle))

    def has_view_permission(self, request, obj=None):
        """Il destinatario vede la richiesta che gli è stata fatta anche senza i permessi sui documenti."""
        return super().has_view_permission(request, obj) or (obj is not None and obj.destinatario_id == request.user.pk)

    def has_change_permission(self, request, obj=None):
        """Finché è aperta, la modificano chi l'ha fatta e i responsabili."""
        return super().has_change_permission(request, obj) and (obj is None or (
            obj.stato == Richiesta.APERTA and (obj.richiesta_da_id == request.user.pk or accesso.gestore(request.user))))

    def save_model(self, request, obj, form, change):
        nuova = not change
        prima = None if nuova else Richiesta.objects.filter(pk=obj.pk).values("destinatario_id", "scadenza").first()
        if nuova:
            obj.richiesta_da = request.user
        super().save_model(request, obj, form, change)
        if nuova:
            richieste.apri(obj, request.user)
        elif prima and obj.stato == Richiesta.APERTA and (prima["destinatario_id"], prima["scadenza"]) != (
                obj.destinatario_id, obj.scadenza):
            richieste.riassegna(obj, prima["destinatario_id"])

    def _puo_annullare(self, request, obj):
        return request.user.pk in (obj.richiesta_da_id, obj.destinatario_id) or accesso.gestore(request.user)

    def get_buttons(self, request, obj):
        if obj.stato != Richiesta.APERTA or not self._puo_annullare(request, obj):
            return []
        return super().get_buttons(request, obj)

    def annulla(self, request, obj):
        if not self._puo_annullare(request, obj):
            raise PermissionDenied
        richieste.annulla(obj, request.user)
        return f"Richiesta «{obj}» annullata."
    annulla.short_description = "Annulla la richiesta"


@register
class SpazioView(ModelView):
    """Spazi di lavoro: chi li gestisce sceglie i membri; la quota di uno spazio condiviso la fissano i responsabili."""
    model = Spazio
    slug = "spazi"
    verbose_name_plural = "spazi di lavoro"
    list_display = ["nome", "tipo", "proprietario", "uso"]
    list_filter = ["tipo", "proprietario"]
    search_fields = ["nome", "descrizione"]
    form_layout = [("Spazio", [("nome", "quota_mb"), "descrizione"])]
    company_field = "azienda"
    inlines = [Inline(MembroSpazio, "spazio", ["utente", "ruolo"], titolo="Membri (solo per gli spazi condivisi)")]

    def get_queryset(self, request):
        """I responsabili vedono tutti gli spazi, tranne gli spazi personali dei colleghi se l'impostazione «I
        responsabili dei documenti vedono gli spazi personali» è spenta (come i loro documenti); gli altri vedono gli
        spazi che gestiscono. Vale anche per Ada e la API, che usano questa vista."""
        qs = super().get_queryset(request)
        if accesso.gestore(request.user):
            if accesso.responsabili_vedono_personali(getattr(request, "azienda", None)):
                return qs
            return qs.exclude(Q(tipo=Spazio.PERSONALE) & ~Q(proprietario=request.user))
        gestiti = [s.pk for s, (_, _, gestisce) in accesso.spazi(request.user, request.azienda).items() if gestisce]
        return qs.filter(pk__in=gestiti)

    def has_add_permission(self, request):
        return False                                   # si crea dall'archivio, con la sua cartella radice

    def has_delete_permission(self, request, obj=None):
        return accesso.gestore(request.user)

    def get_form_class(self, request=None):
        """La «Quota (MB)» di uno spazio condiviso la cambiano solo i responsabili: gli altri la vedono in sola lettura.
        Quella di uno spazio personale non la cambia nessuno: per gli spazi personali vale la quota della persona."""
        base = super().get_form_class(request)
        if request is None:
            return base
        responsabile = accesso.gestore(request.user)

        class Form(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                campo = self.fields.get("quota_mb")
                if campo is None:
                    return
                if self.instance.personale:
                    campo.disabled = True
                    campo.help_text = "per gli spazi personali vale la quota della persona, in Documenti → Quote"
                elif not responsabile:
                    campo.disabled = True
                    campo.help_text = "la decide un responsabile dei Documenti"
        return Form

    def formsets(self, request, obj, data=None, files=None):
        """Gli spazi personali non hanno membri (li vede solo il proprietario): il form non ne mostra la sezione."""
        if obj is not None and obj.personale:
            return []
        return super().formsets(request, obj, data, files)

    def righe_della_scheda(self, request, obj):
        """Come il form, la scheda di uno spazio personale (e Ada) non mostra la sezione dei membri."""
        return [] if obj.personale else super().righe_della_scheda(request, obj)

    def save_model(self, request, obj, form, change):
        prima = Spazio.objects.filter(pk=obj.pk).values("nome", "quota_mb").first() if change else None
        if prima and (obj.personale or not accesso.gestore(request.user)):   # i responsabili, sugli spazi condivisi
            obj.quota_mb = prima["quota_mb"]
        super().save_model(request, obj, form, change)
        if prima and prima["nome"] != obj.nome:            # la cartella radice ha il nome dello spazio, nell'albero
            for radice in obj.cartelle.filter(padre__isnull=True):
                radice.nome = obj.nome[:120]
                radice.save(update_fields=["nome"])

    def col_uso(self, obj):
        r = quote.riepilogo(obj)
        return filesizeformat(r["usato"]) + (f" di {filesizeformat(r['quota'])}" if r["quota"] else "")
    col_uso.short_description = "Spazio usato"


@register
class QuotaUtenteView(ModelView):
    """Come l'azienda suddivide la sua quota: i MB di ogni utente per i suoi spazi personali."""
    model = QuotaUtente
    slug = "quote"
    verbose_name_plural = "quote degli utenti"
    list_display = ["utente", "quota_mb", "uso"]
    search_fields = ["utente__username", "utente__first_name", "utente__last_name"]
    form_layout = [("Quota", [("utente", "quota_mb")])]
    company_field = "azienda"

    def col_uso(self, obj):
        return filesizeformat(quote.uso_personale(obj.utente, obj.azienda))
    col_uso.short_description = "Usati"
