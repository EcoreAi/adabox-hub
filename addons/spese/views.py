from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q, Sum
from django.shortcuts import redirect

from core.viste import Inline, ModelView, register, schede
from personale.models import Dipendente

from . import flusso
from .models import CategoriaSpesa, NotaSpese, RigaSpesa, euro


@register
class CategoriaView(ModelView):
    model = CategoriaSpesa
    slug = "categorie"
    list_display = ["nome", "limite", "ricevuta_obbligatoria", "chilometrica", "tariffa_km", "attiva"]
    form_layout = [("Categoria", ["nome", ("limite", "ricevuta_obbligatoria"), ("chilometrica", "tariffa_km"), "attiva"])]


class RigheSpesa(Inline):
    """Dal telefono il campo della ricevuta propone subito la fotocamera (o una foto già fatta, o un PDF)."""

    def formset_class(self, documento, azienda_id=None):
        formset = super().formset_class(documento, azienda_id)
        formset.form.base_fields["ricevuta"].widget.attrs.update(accept="image/*,application/pdf")
        formset.form.base_fields["cliente"].help_text = "se la spesa va rifatturata"
        return formset


@register
class NotaView(ModelView):
    model = NotaSpese
    slug = "note"
    list_display = ["numero", "titolo", "dipendente", "totale", "stato", "inviata_il"]
    list_filter = ["stato", "dipendente", "inviata_il"]
    search_fields = ["numero", "titolo", "dipendente__nome", "dipendente__cognome"]
    form_layout = [("Nota spese", [("titolo", "dipendente"), "note"])]
    readonly_fields = ["numero", "stato", "totale", "inviata_il", "decisa_da", "nota_decisione", "rimborsata_il"]
    company_field = "azienda"
    sequence_field = ("numero", "spese.nota")
    inlines = [RigheSpesa(RigaSpesa, "nota", ["data", "categoria", "descrizione", "km", "importo", "ricevuta", "cliente"],
                          titolo="Spese", extra=2)]
    list_group_by = ["stato", "dipendente", "inviata_il:mese"]
    list_sum = ["totale"]
    kanban_group = "stato"
    kanban_fields = ["dipendente", "totale"]
    kanban_ricco = True
    kanban_colori = {"bozza": "grigio", "inviata": "azzurro", "approvata": "viola", "rifiutata": "grigio", "rimborsata": "verde"}
    chatter = True
    tracked_fields = ["stato", "totale"]
    buttons = ["invia", "approva", "rifiuta", "riapri", "rimborsa"]
    actions = ["rimborsa_selezionate"]
    reports = [{"nome": "Stampa", "template": "spese/report/nota.html"}]


    def kanban_queryset(self, qs):
        return qs.select_related("dipendente")

    def kanban_scheda(self, request, obj):
        esito = {NotaSpese.BOZZA: ("grigio", "icon-edit", "Da inviare"), NotaSpese.INVIATA: ("arancio", "icon-info", "Da approvare"),
                 NotaSpese.APPROVATA: ("azzurro", "icon-check", "Da rimborsare"), NotaSpese.RIFIUTATA: (*schede.FERMO, "Rifiutata"),
                 NotaSpese.RIMBORSATA: (*schede.FATTO, "Rimborsata")}[obj.stato]
        return schede.scheda(esito, sottotitolo=str(obj.dipendente), valore=schede.euro(obj.totale))

    def kanban_colonna(self, request, valore, qs):
        return {"riepilogo": schede.euro_tondi(qs.aggregate(t=Sum("totale"))["t"])}

    def col_totale(self, obj):
        return euro(obj.totale)
    col_totale.short_description = "Totale"

    def get_queryset(self, request):
        qs = super().get_queryset(request).select_related("dipendente")
        if flusso.gestore(request.user):
            return qs
        u = request.user
        return qs.filter(Q(dipendente__utente=u) | Q(dipendente__responsabile__utente=u)
                         | Q(dipendente__reparto__responsabile__utente=u))

    def _mio(self, request):
        """La scheda di dipendente attiva dell'utente nell'azienda in cui lavora: una nota spese è dell'azienda del
        dipendente, e in un'altra azienda non la vedrebbe nessuno di quelli che la devono approvare e rimborsare."""
        azienda = getattr(request, "azienda", None)
        if azienda is None:
            return None
        return Dipendente.objects.filter(utente=request.user, attivo=True, azienda=azienda).first()

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None or flusso.gestore(request.user):
            return base

        class Form(base):                               # il dipendente scrive le proprie note
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.fields.pop("dipendente", None)
        return Form

    def has_add_permission(self, request):
        return super().has_add_permission(request) and (flusso.gestore(request.user) or self._mio(request) is not None)

    def _sua_o_gestore(self, request, obj):
        """Le note degli altri (anche dei propri collaboratori) le modifica ed elimina solo chi ha il livello
        «Responsabile»: chi le approva le vede in sola lettura."""
        return obj is None or obj.dipendente.utente_id == request.user.pk or flusso.gestore(request.user)

    def has_change_permission(self, request, obj=None):
        return (super().has_change_permission(request, obj) and (obj is None or obj.modificabile)
                and self._sua_o_gestore(request, obj))

    def has_delete_permission(self, request, obj=None):
        return (super().has_delete_permission(request, obj) and (obj is None or obj.modificabile)
                and self._sua_o_gestore(request, obj))

    def save_model(self, request, obj, form, change):
        if not change and not obj.dipendente_id:
            mio = self._mio(request)
            if mio is None:
                raise PermissionDenied
            obj.dipendente = mio
        super().save_model(request, obj, form, change)

    def dopo_righe(self, request, obj):
        obj.ricalcola()

    def totali(self, obj):
        return [("Totale", euro(obj.totale))]

    def get_buttons(self, request, obj):
        u, nomi = request.user, set()
        proprietario = obj.dipendente.utente_id == u.pk
        if obj.stato == NotaSpese.BOZZA and (proprietario or flusso.gestore(u)):
            nomi.add("invia")
        if obj.stato == NotaSpese.INVIATA and flusso.puo_decidere(u, obj) and (not proprietario or u.is_superuser):
            nomi |= {"approva", "rifiuta"}
        if obj.stato == NotaSpese.RIFIUTATA and (proprietario or flusso.gestore(u)):
            nomi.add("riapri")
        if obj.stato == NotaSpese.APPROVATA and flusso.puo_rimborsare(u, obj):
            nomi.add("rimborsa")
        return [(n, e) for n, e in super().get_buttons(request, obj) if n in nomi]

    def _esegui(self, request, obj, funzione, *args):
        try:
            funzione(obj, request.user, *args)
        except ValidationError as e:
            for m in e.messages:
                messages.error(request, m)
            return redirect(self.url("dettaglio", pk=obj.pk))
        return None

    def invia(self, request, obj):
        return self._esegui(request, obj, flusso.invia) or f"{obj} inviata per l'approvazione."
    invia.short_description = "Invia per l'approvazione"
    invia.permission = "add"  # almeno il livello «Lavoro»: «Sola lettura» non ha add

    def approva(self, request, obj):
        return self._esegui(request, obj, flusso.decidi, True) or f"{obj} approvata."
    approva.short_description = "Approva"
    approva.permission = "add"

    def rifiuta(self, request, obj):
        return self._esegui(request, obj, flusso.decidi, False, request.POST.get("nota", "")) or f"{obj} rifiutata."
    rifiuta.short_description = "Rifiuta"
    rifiuta.permission = "add"

    def riapri(self, request, obj):
        return self._esegui(request, obj, flusso.riapri) or "Nota riportata in bozza: correggi e reinvia."
    riapri.short_description = "Riporta in bozza"
    riapri.permission = "add"

    def rimborsa(self, request, obj):
        from core.viste.azioni import da_completare

        from . import riaddebito
        banca, casse = riaddebito.scelte_rimborso(request)
        if banca or casse:                     # la data e il movimento della banca o la cassa si scelgono nella pagina
            come = " o ".join(x for x, c in (("il movimento della banca", banca), ("la cassa", casse)) if c)
            return da_completare(f"Il rimborso si registra dalla pagina «Rimborso di {obj.numero or obj.titolo}», dove si "
                                 f"sceglie {come} che lo paga: la nota resta «Approvata, da rimborsare».",
                                 "spese:rimborso", pk=obj.pk)
        return self._esegui(request, obj, flusso.rimborsa) or f"{obj} rimborsata."
    rimborsa.short_description = "Segna rimborsata"
    rimborsa.permission = "view"

    def rimborsa_selezionate(self, request, queryset):
        """Con la data di oggi, senza movimento della banca e senza cassa; dice quante ne ha saltate e perché."""
        from . import riaddebito
        if not flusso.gestore(request.user):
            raise PermissionDenied
        scelte = list(queryset.select_related("dipendente", "azienda"))
        approvate = [n for n in scelte if n.stato == NotaSpese.APPROVATA]
        proprie = [n for n in approvate if not flusso.puo_rimborsare(request.user, n)]
        note = [n for n in approvate if n not in proprie]
        for n in note:
            flusso.rimborsa(n, request.user)
        testo = f"Note rimborsate: {len(note)}, con la data di oggi, senza movimento della banca e senza cassa."
        if len(scelte) > len(approvate):
            testo += f" Non approvate, restano come sono: {len(scelte) - len(approvate)}."
        if proprie:
            testo += f" Tue, le rimborsa un altro: {len(proprie)}."
        banca, casse = riaddebito.scelte_rimborso(request)
        if note and (banca or casse):
            testo += " Per abbinare il movimento della banca o pagare dalla cassa usa «Segna rimborsata» nella nota."
        return testo
    rimborsa_selezionate.short_description = "Segna rimborsate"
    rimborsa_selezionate.permission = "spese.vedi_tutte_note"   # solo a chi ha «Responsabile» (e al superutente)
