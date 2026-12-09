from core.viste import ModelView, register

from .models import Grafico


@register
class SalvatiView(ModelView):
    """I grafici salvati di chi guarda: si consultano da qui, si creano da Ada, dalle viste Grafico o dal costruttore."""
    model = Grafico
    slug = "salvati"
    list_display = ["titolo", "tipo", "origine", "aggiornato"]
    list_filter = ["tipo", "origine"]
    search_fields = ["titolo"]
    form_layout = [("Grafico", [("titolo", "tipo"), "aggiorna_ogni", ("origine", "aggiornato")])]
    # il tipo si cambia dalla card («Tipo», tra le forme che disegnano la stessa serie) o dal costruttore, che adattano
    # la query: qui una previsione o un KPI su una query da barre romperebbe il grafico e la pagina che lo mostra
    readonly_fields = ["tipo", "origine", "aggiornato"]
    list_group_by = ["tipo", "origine"]

    def get_queryset(self, request):
        return super().get_queryset(request).filter(utente=request.user)

    def has_add_permission(self, request):
        return False
