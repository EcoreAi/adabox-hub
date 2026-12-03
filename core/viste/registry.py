"""Registro delle ModelView: per modulo (namespace URL) e per modello."""
import importlib
import importlib.util

_viste: dict[str, list] = {}
_per_modello: dict = {}


def _con_regole(vista):
    """Le regole di accesso per ruolo (core.regole) valgono per ogni vista, anche quelle che ridefiniscono
    get_queryset e get_form_class: si avvolgono i metodi dell'istanza, una volta sola."""
    from core import regole
    classe = type(vista)                      # i metodi della classe legati a questa istanza (anche a una sua copia)
    queryset, form = classe.get_queryset.__get__(vista), classe.get_form_class.__get__(vista)

    def get_queryset(request):
        return regole.applica_righe(vista, request, queryset(request))

    def get_form_class(request=None):
        classe = form(request)
        return regole.adatta_form(classe, vista, request) if request is not None else classe
    vista.get_queryset, vista.get_form_class = get_queryset, get_form_class
    _sola_lettura_se_esterno(vista)
    from core import approvazioni
    approvazioni.avvolgi(vista)               # i bottoni dei documenti passano dalle catene di approvazione


def _sola_lettura_se_esterno(vista):
    """I documenti gestiti da un altro sistema (core.esterni) non si modificano, non si cancellano e non hanno bottoni."""
    from core import esterni
    classe = type(vista)
    modifica, cancella, bottoni = (classe.has_change_permission.__get__(vista), classe.has_delete_permission.__get__(vista),
                                   classe.get_buttons.__get__(vista))

    def has_change_permission(request, obj=None):
        return modifica(request, obj) and not (obj is not None and esterni.gestito_da(obj))

    def has_delete_permission(request, obj=None):
        return cancella(request, obj) and not (obj is not None and esterni.gestito_da(obj))

    def get_buttons(request, obj):
        return [] if esterni.gestito_da(obj) else bottoni(request, obj)
    vista.has_change_permission, vista.has_delete_permission, vista.get_buttons = has_change_permission, has_delete_permission, get_buttons


def register(cls):
    modulo = cls.__module__.split(".")[0]
    vista = cls(modulo)
    _con_regole(vista)
    _viste.setdefault(modulo, []).append(vista)
    _per_modello[vista.model] = vista
    return cls


def viste_di(modulo):
    return list(_viste.get(modulo, []))


def per_modello(model):
    return _per_modello.get(model)


# indirizzi senza argomenti di una ModelView e il permesso della vista che serve per aprirli
PAGINE_VISTA = {"lista": "view", "nuovo": "add", "kanban": "view", "calendario": "view", "gantt": "view",
                "grafico": "view", "pivot": "view"}


def puo_aprire(request, url_name):
    """Per il nome URL di una pagina di una ModelView («spese:note_nuovo», «personale:assenze_lista»): True o False
    secondo i permessi della vista per chi chiede (has_add_permission per «nuovo», has_view_permission per le altre,
    con le regole del modulo: «Nuova nota spese» solo a chi ha una scheda di dipendente attiva). None se il nome non è
    di una ModelView: allora decide il permesso della voce."""
    modulo, _, nome = url_name.partition(":")
    for vista in _viste.get(modulo, []):
        for pagina, permesso in PAGINE_VISTA.items():
            if nome == f"{vista.slug}_{pagina}":
                return bool(vista.has_add_permission(request) if permesso == "add" else vista.has_view_permission(request))
    return None


def urlpatterns(modulo):
    return [p for v in viste_di(modulo) for p in v.get_urls()]


def autodiscover(moduli):
    """Importa <slug>.views dei moduli dati (come admin.autodiscover): è lì che @register viene eseguito."""
    for slug in moduli:
        if importlib.util.find_spec(f"{slug}.views"):
            importlib.import_module(f"{slug}.views")


def svuota():
    """Solo per i test."""
    _viste.clear()
    _per_modello.clear()
