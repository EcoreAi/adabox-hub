from django.contrib import messages
from django.core.exceptions import ValidationError
from django.utils import timezone

from core.viste import ModelView, register
from core.viste.azioni import da_completare

from . import piano
from .models import Finanziamento, RataFinanziamento


def _fai(funzione, *args, ok=""):
    try:
        esito = funzione(*args)
    except ValidationError as e:
        return " ".join(e.messages)
    return ok.format(esito=esito) if ok else None


@register
class FinanziamentoView(ModelView):
    """Mutui e finanziamenti con il piano delle rate."""
    model = Finanziamento
    slug = "finanziamenti"
    company_field = "azienda"
    list_display = ["nome", "tipo", "ente", "capitale", "tasso", "durata", "erogato_il", "stato"]
    list_filter = ["stato", "tipo", "ente"]
    search_fields = ["nome", "numero_contratto", "ente__nome"]
    form_layout = [("Finanziamento", [("nome", "tipo"), ("ente", "numero_contratto"), ("capitale", "tasso"),
                                      ("erogato_il", "responsabile")]),
                   ("Piano", [("durata", "periodicita"), ("ammortamento", "preammortamento"), ("prima_rata", "spese_rata"),
                              "iban_addebito"]),
                   ("Note", ["note"])]
    readonly_fields = ["stato"]
    list_sum = ["capitale"]
    chatter = True
    tracked_fields = ["capitale", "tasso", "durata", "prima_rata"]
    ai_descrizione = "I finanziamenti e mutui dell'azienda con il piano delle rate e il debito residuo."
    buttons = ["rigenera", "estingui", "annulla_estinzione"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        campi_piano = {"capitale", "tasso", "durata", "periodicita", "ammortamento", "prima_rata", "preammortamento", "spese_rata"}
        if obj.stato == Finanziamento.ATTIVO and (not change or campi_piano & set(form.changed_data)):
            if change and piano.estinzione_da_pagare(obj):           # la rata di estinzione non si perde
                messages.warning(request, "Condizioni salvate, ma il piano non cambia finché c'è la rata di estinzione da "
                                          "pagare. Per ricalcolarlo premi prima «Annulla l'estinzione».")
            else:
                piano.genera(obj)                   # le rate già pagate restano, le altre si ricalcolano

    def get_buttons(self, request, obj):
        if obj is None or obj.stato == Finanziamento.ESTINTO:
            return []
        in_estinzione = piano.estinzione_da_pagare(obj) is not None
        nascosti = {"rigenera"} if in_estinzione else {"annulla_estinzione"}
        return [(n, e) for n, e in super().get_buttons(request, obj) if n not in nascosti]

    def rigenera(self, request, obj):
        return _fai(piano.genera, obj, ok="Piano ricalcolato: {esito} rate da pagare.")
    rigenera.short_description = "Ricalcola il piano"

    def annulla_estinzione(self, request, obj):
        return _fai(piano.annulla_estinzione, obj, request.user,
                    ok="Estinzione annullata: il piano torna quello normale, {esito} rate da pagare.")
    annulla_estinzione.short_description = "Annulla l'estinzione"

    def estingui(self, request, obj):
        return da_completare(f"L'estinzione anticipata si prepara dalla pagina «Estinzione anticipata di {obj}», "
                             "con la data e la penale: il piano delle rate resta com'è.", "finanziamenti:estingui",
                             pk=obj.pk)
    estingui.short_description = "Estinzione anticipata"
    estingui.ai = False


@register
class RataView(ModelView):
    """Le rate da pagare di tutti i finanziamenti."""
    model = RataFinanziamento
    slug = "rate"
    company_field = "azienda"
    list_display = ["data", "finanziamento", "numero", "quota_capitale", "quota_interessi", "importo", "debito_residuo", "pagata"]
    list_filter = ["pagata", "finanziamento", "data"]
    search_fields = ["finanziamento__nome"]
    form_layout = [("Rata", [("finanziamento", "numero"), "data", ("quota_capitale", "quota_interessi", "spese"), "importo",
                             ("pagata", "pagata_il")])]
    readonly_fields = ["finanziamento", "numero", "quota_capitale", "quota_interessi", "spese", "importo", "debito_residuo",
                       "pagata", "pagata_il"]
    list_sum = ["importo", "quota_capitale", "quota_interessi"]
    list_group_by = ["finanziamento", "data:mese", "data:anno"]
    calendar_date = "data"
    graph = {"tipi": ["barre", "linee"], "misure": ["sum:importo", "sum:quota_interessi"], "per": ["data:mese", "data:anno", "finanziamento"]}
    ai_descrizione = "Le rate dei finanziamenti con scadenza, quote e se sono pagate."
    buttons = ["paga", "annulla_pagamento"]

    def has_add_permission(self, request):
        return False

    def get_buttons(self, request, obj):
        if obj is None:
            return []
        scelto = "annulla_pagamento" if obj.pagata else "paga"
        return [b for b in super().get_buttons(request, obj) if b[0] == scelto]

    def paga(self, request, obj):
        return da_completare(f"La rata si segna pagata dalla pagina «Rata {obj.numero} di {obj.finanziamento}», con la "
                             "data del pagamento: la rata resta da pagare.", "finanziamenti:paga", pk=obj.pk)
    paga.short_description = "Paga"
    paga.ai = False

    def annulla_pagamento(self, request, obj):
        if piano.abbinata_alla_banca(obj) and not request.user.has_perms(piano.PERMESSI_BANCA):
            return ("La rata è abbinata a un movimento della banca: per annullare il pagamento serve il permesso di "
                    "abbinare i movimenti in Banca.")
        try:
            piano.annulla_pagamento(obj, request.user)
        except ValidationError as e:
            return " ".join(e.messages)
        return "Pagamento annullato."
    annulla_pagamento.short_description = "Annulla il pagamento"
    annulla_pagamento.rischio = "irreversibile"
