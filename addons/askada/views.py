from django.db.models import Q

from core.viste import ModelView, register

from .models import Domanda


@register
class DomandeView(ModelView):
    """Che cosa chiede la gente e su quali pagine: si legge, non si scrive. Solo le domande dell'azienda corrente
    (anche per Ada); quelle rimaste senza azienda le vede solo il Global Admin."""
    model = Domanda
    slug = "domande"
    company_field = "azienda"
    list_display = ["creata", "utente", "titolo", "testo"]
    list_filter = ["utente", "creata"]
    search_fields = ["testo", "titolo", "url"]
    form_layout = [("Domanda", [("utente", "creata"), ("titolo", "url"), "testo", "conversazione"])]
    readonly_fields = ["utente", "creata", "titolo", "url", "testo", "conversazione"]
    list_group_by = ["titolo", "utente", "creata:mese"]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not getattr(getattr(request, "user", None), "is_superuser", False):
            return qs
        senza_azienda = Q(azienda__isnull=True)
        azienda_id = getattr(getattr(request, "azienda", None), "pk", None)
        return Domanda.objects.filter(senza_azienda | Q(azienda_id=azienda_id) if azienda_id else senza_azienda)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False if obj is not None else super().has_change_permission(request, obj)
