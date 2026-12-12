from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect, render

from core import proprieta as proprieta_srv
from core import registro
from core.registry import hooks

from .azioni import apre_finestra
from .chatter import contesto_chatter
from .lista import VistaBase, urls_di


class DettaglioView(VistaBase):
    def get(self, request, pk):
        vista = self.vista
        try:
            obj = vista.get_object(request, pk)
        except Http404:
            obj = None
        if obj is None or not vista.has_view_permission(request, obj):
            # chi arriva da una notifica o da un'email a un record che non può aprire: la pagina dove lo trova, se la
            # vista ne indica una (es. «Il mio profilo» per un cedolino); altrimenti 404 o 403 come sempre
            if (altrove := vista.url_altrove(request, pk)):
                return redirect(altrove)
            if obj is None:
                raise Http404
            raise PermissionDenied
        definizioni = vista.proprieta(request)
        etichette_prop = {proprieta_srv.nome_campo(d): d.label for d in definizioni}

        def dato(c):
            return {"campo": c, "label": vista.etichette.get(c) or etichette_prop.get(c) or vista.etichetta(c),
                    "valore": vista.col_valore(request, obj, c)}
        from core import regole
        via = regole.nascosti(vista, request)
        singoli = {c for _, righe in vista.layout_dettaglio() for riga in righe for c in riga}
        proprieta = [{"campo": proprieta_srv.nome_campo(d), "label": d.label, "valore": proprieta_srv.testo(d, obj)}
                     for d in definizioni if proprieta_srv.nome_campo(d) not in singoli]
        sezioni, collocate = [], False
        for titolo, righe in vista.layout_dettaglio():
            righe_dati = []
            for riga in righe:
                if riga == ["@proprieta"]:
                    righe_dati.extend([p] for p in proprieta)
                    collocate = True
                else:
                    righe_dati.append([dato(c) for c in riga if c not in via])
            sezioni.append((titolo, [r for r in righe_dati if r]))
        if proprieta and not collocate:
            sezioni.append(("Altre informazioni", [[p] for p in proprieta]))
        bottoni = vista.get_buttons(request, obj)
        return render(request, vista.template_dettaglio, {
            "vista": vista, "urls": urls_di(vista), "obj": obj, "sezioni": sezioni,
            "bottoni": [(nome, etichetta, vista.url("bottone", pk=obj.pk, nome=nome))
                        for nome, etichetta in bottoni],
            # chiedono un testo o una conferma: prima si apre la finestra
            "bottoni_con_testo": {nome for nome, _ in bottoni if apre_finestra(getattr(vista, nome))},
            "puo_modificare": vista.has_change_permission(request, obj),
            "puo_eliminare": vista.has_delete_permission(request, obj),
            "url_modifica": vista.url("modifica", pk=obj.pk), "url_elimina": vista.url("elimina", pk=obj.pk),
            "sezioni_extra": hooks.sezioni_per(vista.model, request), "storico": registro.di(request, obj),
            "righe": [{"titolo": i.titolo, "colonne": i.colonne(), "righe": i.righe(obj, request)}
                      for i in vista.righe_della_scheda(request, obj)],
            "totali": vista.totali(obj),
            "chatter": contesto_chatter(request, vista, obj) if vista.chatter else None,
            "stampe": [(r["nome"], vista.url("stampa", pk=obj.pk, indice=i)) for i, r in enumerate(vista.reports)],
        })
