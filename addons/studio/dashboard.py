"""KPI di Studio per la dashboard."""
from .campi import personalizzati
from .models import Personalizzazione


def kpi(request):
    if not request.user.has_perm("studio.view_personalizzazione"):
        return {"kpi": []}
    return {"kpi": [{"valore": Personalizzazione.objects.exclude(dati={}).count(), "etichetta": "viste personalizzate"},
                    {"valore": personalizzati(request.user).count(), "etichetta": "campi personalizzati"}]}
