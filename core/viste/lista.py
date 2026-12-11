from types import SimpleNamespace
from urllib.parse import urlencode

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.views import View

from core import proprieta

from . import filtri, gruppi, salvate


def urls_di(vista):
    return SimpleNamespace(lista=vista.url("lista"), nuovo=vista.url("nuovo"), esporta=vista.url("esporta"),
                           importa=vista.url("importa"))


def query_filtri(request):
    """Solo ricerca e filtri (q, f_*): passano da una vista all'altra nel selettore."""
    return urlencode([(k, v) for k in request.GET for v in request.GET.getlist(k) if k == "q" or k.startswith("f_")])


def contesto_testata(request, vista, attiva):
    qf = query_filtri(request)
    return {"viste": [(n, e, f"{u}?{qf}" if qf else u, n == attiva) for n, e, u in vista.viste_disponibili()],
            "query_filtri": qf}


def parziale(request):
    return bool(request.GET.get("partial") or request.headers.get("HX-Request"))


class VistaBase(LoginRequiredMixin, View):
    vista = None

    def dispatch(self, request, *args, **kwargs):
        if self.vista is not None:
            self.vista = self.vista.personalizzata(request)     # copia per questa richiesta (Studio)
        return super().dispatch(request, *args, **kwargs)


class ListaView(VistaBase):
    def get(self, request):
        vista = self.vista
        if not vista.has_view_permission(request):
            raise PermissionDenied
        if not request.GET and not parziale(request) and (predefinita := salvate.predefinita(request, vista)):
            return redirect(f"{vista.url('lista')}?{predefinita.parametri}")
        qs = filtri.applica(vista, request, vista.get_queryset(request))
        raggruppabili = gruppi.raggruppabili(vista)
        chiave = request.GET.get("g", "")
        info_gruppi = None
        if chiave in dict(raggruppabili):
            qs, info_gruppi = gruppi.gruppi(vista, qs, chiave)
        else:
            chiave = ""
        page_obj = Paginator(qs, vista.per_page).get_page(request.GET.get("p"))
        ordine = request.GET.get("o", "")
        ordinabili = filtri.ordinabili(vista)
        colonne = []
        etichette_prop = {f"prop_{d.nome}": d.label for d in vista.proprieta(request)}
        visibili = vista.colonne(request)
        for c in visibili:
            direzione = "asc" if ordine == c else "desc" if ordine == f"-{c}" else ""
            colonne.append({"campo": c, "label": vista.etichette.get(c) or etichette_prop.get(c) or vista.etichetta(c),
                            "ordinabile": c in ordinabili,
                            "direzione": direzione, "prossimo": f"-{c}" if direzione == "asc" else c})
        azioni = [(nome, etichetta, vista.url("azione", nome=nome)) for nome, etichetta in vista.get_actions(request)]
        stampe = [(r["nome"], vista.url("stampa_massa", indice=i)) for i, r in enumerate(vista.reports)]
        extra = [d for d in vista.proprieta(request)                     # campi personalizzati in lista
                 if d.in_lista and f"prop_{d.nome}" not in visibili]
        for d in extra:
            colonne.append({"campo": f"prop_{d.nome}", "label": d.label, "ordinabile": False, "direzione": "", "prossimo": ""})
        righe = [(obj, [vista.col_valore(request, obj, c) for c in visibili]
                  + [proprieta.testo(d, obj) for d in extra]) for obj in page_obj]
        somme = gruppi.somme_ammesse(vista)
        tot = gruppi.totali(vista, qs)
        ctx = {
            "vista": vista, "urls": urls_di(vista), "colonne": colonne, "righe": righe,
            "blocchi": _blocchi(vista, righe, info_gruppi, len(extra), visibili),
            "totali": [tot.get(c, "") for c in visibili] + [""] * len(extra) if tot else None,
            "raggruppabili": raggruppabili, "gruppo": chiave, "con_somme": bool(somme), "stampe": stampe,
            "selezione": bool(azioni or stampe),
            **contesto_testata(request, vista, "lista"),
            "filtri": filtri.specifiche(vista, request), "page_obj": page_obj,
            "q": request.GET.get("q", ""), "puo_aggiungere": vista.has_add_permission(request),
            # come ImportaView: anche chi può solo modificare, se la vista aggiorna i record che ci sono (import_key)
            "puo_importare": vista.has_add_permission(request) or bool(vista.import_key and vista.has_change_permission(request)),
            "azioni": azioni, "parziale": parziale(request), **salvate.contesto(request, vista),
        }
        return render(request, vista.template_tabella if parziale(request) else vista.template_lista, ctx)


def _blocchi(vista, righe, info, colonne_extra=0, visibili=None):
    """Le righe della pagina divise per gruppo: [{etichetta, n, somme (per colonna), righe}]; un solo blocco
    senza intestazione se non si raggruppa."""
    if info is None:
        return [{"etichetta": None, "righe": righe}]
    blocchi = []
    for obj, celle in righe:
        if not blocchi or blocchi[-1]["valore"] != obj._gruppo:
            g = info.get(obj._gruppo, {"etichetta": "—", "n": 0, "somme": {}})
            blocchi.append({"valore": obj._gruppo, "etichetta": g["etichetta"], "n": g["n"],
                            "somme": [g["somme"].get(c, "") for c in (visibili if visibili is not None else vista.list_display)] + [""] * colonne_extra,
                            "righe": []})
        blocchi[-1]["righe"].append((obj, celle))
    return blocchi
