from core import cifratura
from core.viste import ModelView, register
from core.viste.azioni import NonRiuscito

from .forms import FornitoreForm
from .models import FornitorePagamento, Pagamento


@register
class FornitoreView(ModelView):
    """Il conto online dell'azienda. Si usa il primo fornitore attivo."""
    model = FornitorePagamento
    api = False                   # contiene segreti o credenziali: niente API
    slug = "fornitori"
    company_field = "azienda"
    list_display = ["nome", "tipo", "chiave", "attivo"]
    form_class = FornitoreForm
    form_layout = [("Fornitore", [("nome", "tipo"), ("client_id", "sandbox"), "attivo", "nuova_chiave", "nuovo_segreto"])]
    buttons = ["prova"]
    ai_descrizione = "I fornitori di pagamento online (Stripe, PayPal) con cui l'azienda incassa le fatture dal portale o da un link."

    def layout_dettaglio(self):
        via = {"nuova_chiave", "nuovo_segreto"}
        return [(t, [[c for c in riga if c not in via] for riga in righe if any(c not in via for c in riga)]) for t, righe in super().layout_dettaglio()]

    def col_chiave(self, obj):
        if obj.tipo == obj.FINTO:
            return "—"
        if obj.tipo == obj.PAYPAL:
            return f"{obj.client_id[:8]}…{' (sandbox)' if obj.sandbox else ''}" if obj.client_id and obj.chiave_cifrata else "manca"
        try:
            chiave = obj.chiave()
        except cifratura.SegretoIlleggibile:
            return "illeggibile"
        return (f"{chiave[:8]}… (prova)" if chiave.startswith(("sk_test_", "rk_test_")) else cifratura.mascherato(chiave)) if chiave else "manca"
    col_chiave.short_description = "Chiave"

    def prova(self, request, obj):
        from . import fornitori
        try:
            fornitori.prova(obj)
        except fornitori.ErrorePagamento as e:
            raise NonRiuscito(f"Prova non riuscita: {e}") from e
        if obj.tipo == obj.FINTO:
            return "Fornitore simulato: nessuna chiave da provare."
        return f"Chiave valida: {obj.get_tipo_display()} risponde."
    prova.short_description = "Prova la chiave"
    prova.ai = False


@register
class PagamentoView(ModelView):
    """I pagamenti online: quelli pagati sono già incassi sulla fattura."""
    model = Pagamento
    slug = "pagamenti"
    company_field = "azienda"
    list_display = ["creato", "fattura", "importo", "stato", "fornitore", "completato_il"]
    list_filter = ["stato"]
    search_fields = ["fattura__numero", "riferimento", "id_esterno"]
    readonly_fields = ["fattura", "fornitore", "importo", "stato", "id_esterno", "url_pagamento", "riferimento", "nota", "creato", "completato_il"]
    form_layout = [("Pagamento", [("fattura", "importo"), ("stato", "fornitore"), ("riferimento", "completato_il"), "nota", "id_esterno"])]
    ai_descrizione = "I pagamenti online delle fatture (Stripe, PayPal): importo, stato, quando sono stati pagati."
    buttons = ["verifica"]

    def has_add_permission(self, request):
        return False

    def get_buttons(self, request, obj):
        return [(n, e) for n, e in super().get_buttons(request, obj) if obj.stato == Pagamento.AVVIATO]

    def verifica(self, request, obj):
        """Senza webhook, se il cliente chiude la pagina il pagamento resta «In corso»: lo si chiede al fornitore."""
        from . import fornitori, servizi
        try:
            pagamento = servizi.verifica(obj)
        except fornitori.ErrorePagamento as e:
            raise NonRiuscito(f"Il fornitore non ha risposto: {e}") from e
        if pagamento.stato == Pagamento.PAGATO:
            return "Il fornitore lo dà per pagato: l'incasso è registrato sulla fattura."
        return "Per il fornitore non è ancora pagato."
    verifica.short_description = "Chiedi al fornitore com'è andato"
    verifica.permission = "view"                   # registra solo ciò che il fornitore conferma, come il ritorno del cliente

    def has_change_permission(self, request, obj=None):
        return False if obj is not None else super().has_change_permission(request, obj)     # tutto in sola lettura

    def has_delete_permission(self, request, obj=None):
        # pagato è già un incasso sulla fattura: eliminarlo lascerebbe l'incasso senza il pagamento da cui viene
        return super().has_delete_permission(request, obj) and (obj is None or obj.stato != Pagamento.PAGATO)
