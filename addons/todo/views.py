from django.db.models import F, Q
from django.utils.html import format_html

from core import chatter
from core.colori import sicuro
from core.viste import ModelView, register, schede

from .models import Attivita, Tag

PILL_STATO = {Attivita.APERTA: "ui-pill-info", Attivita.IN_CORSO: "ui-pill-warn",
              Attivita.FATTA: "ui-pill-ok", Attivita.ANNULLATA: "ui-pill-neutral"}


@register
class AttivitaView(ModelView):
    model = Attivita
    slug = "attivita"
    ai_descrizione = ("Le attività da fare (compiti, to-do, cose da fare) con scadenza, assegnatario e stato. Per «che "
                      "attività ho», «cosa devo fare», «i miei compiti»: filtra per assegnatario e per stato aperta o in corso.")
    list_display = ["titolo", "numero", "scadenza", "assegnatario", "stato"]
    list_filter = ["stato", "assegnatario", "tag"]
    search_fields = ["titolo", "descrizione", "numero"]
    ordering = [F("scadenza").asc(nulls_last=True), "-creato"]          # come il modello: dalla scadenza più vicina
    form_layout = [
        ("Generale", ["titolo", ("scadenza", "assegnatario"), "descrizione"]),
        ("Classificazione", ["tag", "stato", "@proprieta"]),
    ]
    readonly_fields = ["numero", "creato"]
    company_field = "azienda"
    sequence_field = ("numero", "todo.attivita")
    chatter = True
    tracked_fields = ["stato", "assegnatario", "scadenza"]
    list_group_by = ["stato", "assegnatario", "scadenza:mese"]
    kanban_group = "stato"
    kanban_ordini = [("scadenza", "Scadenza")]
    kanban_valori_chiusi = ("fatta", "annullata")
    kanban_fields = ["numero", "scadenza", "assegnatario"]
    kanban_ricco = True
    kanban_colori = {"aperta": "indaco", "in_corso": "azzurro", "fatta": "verde", "annullata": "grigio"}
    calendar_date = "scadenza"
    calendar_color = "stato"
    graph = {"tipi": ["barre", "torta", "linee"], "misure": ["count"], "per": ["stato", "assegnatario", "scadenza:mese"]}
    import_key = "numero"
    reports = [{"nome": "Scheda attività", "template": "todo/report/attivita.html"}]
    actions = ["annulla"]
    buttons = ["segna_fatta"]
    api = True


    def kanban_queryset(self, qs):
        return qs.select_related("assegnatario").prefetch_related("tag")

    def kanban_scheda(self, request, obj):
        esito = {Attivita.FATTA: (*schede.FATTO, "Fatta"), Attivita.ANNULLATA: (*schede.FERMO, "Annullata")}.get(obj.stato) or schede.entro(obj.scadenza)
        return schede.scheda(esito, sottotitolo=obj.numero, etichette=[(t.nome, sicuro(t.colore)) for t in obj.tag.all()], persona=schede.persona(obj.assegnatario))

    def get_queryset(self, request):
        """Si vedono le attività proprie (assegnate o create) e quelle senza titolare; tutte con vedi_tutte_attivita."""
        qs = super().get_queryset(request)
        user = request.user
        if user.is_superuser or user.has_perm("todo.vedi_tutte_attivita"):
            return qs
        return qs.filter(Q(assegnatario=user) | Q(creato_da=user) | Q(assegnatario=None, creato_da=None))

    def save_model(self, request, obj, form, change):
        """Pagina, API, importazione e Ada passano di qui. Chi riceve l'attività da un altro la segue (gli arrivano i
        «Messaggio» della scheda) e ne è avvisato con una nota che lo menziona: posta di Discuss, o email."""
        if not change:
            obj.creato_da = request.user
        assegnata_prima = obj.assegnata_il
        super().save_model(request, obj, form, change)
        chi = obj.assegnatario
        if chi is not None and obj.assegnata_il != assegnata_prima and chi.pk != request.user.pk:
            chatter.segui(obj, chi)
            # senza punto finale, che la menzione prenderebbe come parte del nome utente
            chatter.scrivi(obj, request.user, f"Attività assegnata a @{chi.username}", tipo="nota")

    def get_buttons(self, request, obj):
        """«Segna fatta» solo sulle attività aperte o in corso: una fatta lo è già, una annullata non si chiude così.
        Vale anche per la API e per Ada, che passano di qui."""
        aperta = obj.stato in (Attivita.APERTA, Attivita.IN_CORSO)
        return [(n, e) for n, e in super().get_buttons(request, obj) if n != "segna_fatta" or aperta]

    def col_stato(self, obj):
        return format_html('<span class="ui-pill {}">{}</span>', PILL_STATO[obj.stato], obj.get_stato_display())
    col_stato.short_description = "Stato"

    def _cambia_stato(self, request, obj, stato):
        """Cambio di stato da codice: si traccia a mano nel chatter (save_model non passa di qui)."""
        vecchi = chatter.valori(obj, self.tracked_fields)
        obj.stato = stato
        obj.save(update_fields=["stato"])
        chatter.traccia(obj, vecchi, request.user)

    def annulla(self, request, queryset):
        """Porta ad «Annullata» le attività aperte o in corso. Quelle fatte restano «Fatta» (prima, come «Archivia»,
        diventavano annullate e si perdeva che erano finite) e quelle già annullate restano come sono."""
        righe = list(queryset.filter(stato__in=[Attivita.APERTA, Attivita.IN_CORSO]))
        for obj in righe:
            self._cambia_stato(request, obj, Attivita.ANNULLATA)
        esito = f"Attività annullate: {len(righe)}."
        restano = queryset.count() - len(righe)
        if restano == 1:
            esito += " Resta com'è quella già fatta o annullata."
        elif restano:
            esito += f" Restano come sono le {restano} già fatte o annullate."
        return esito
    annulla.short_description = "Annulla"

    def segna_fatta(self, request, obj):
        self._cambia_stato(request, obj, Attivita.FATTA)
        return f"«{obj}» segnata come fatta."
    segna_fatta.short_description = "Segna fatta"


@register
class TagView(ModelView):
    """I tag dell'azienda in cui si lavora più quelli comuni a tutte. I nuovi nascono nell'azienda corrente; quelli
    comuni li cambia o li elimina solo il Global Admin."""
    model = Tag
    list_display = ["nome", "colore", "solo_azienda"]
    search_fields = ["nome"]
    company_field = "solo_azienda"
    api = True

    def get_queryset(self, request):
        azienda_id = getattr(getattr(request, "azienda", None), "pk", None)     # senza azienda: solo quelli comuni
        return Tag.objects.filter(Q(solo_azienda=None) | Q(solo_azienda_id=azienda_id)).order_by("nome", "pk")

    def _comune(self, request, obj):
        return obj is not None and obj.solo_azienda_id is None and not request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return not self._comune(request, obj) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not self._comune(request, obj) and super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        """Un tag resta dov'è: quello comune che il Global Admin modifica non passa all'azienda in cui lavora (il
        controllo dei nomi doppi gliela mette sull'istanza)."""
        if change:
            obj.solo_azienda_id = Tag.objects.filter(pk=obj.pk).values_list("solo_azienda_id", flat=True).first()
        super().save_model(request, obj, form, change)

    def col_solo_azienda(self, obj):
        return obj.solo_azienda or "Tutte (comune)"
    col_solo_azienda.short_description = "Azienda"
