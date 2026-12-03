from core import chatter
from core.viste import register, schede
from progetti.views import DelProgettoVisibile

from .models import Ambiente, CasoTest, Collaudo


@register
class AmbienteView(DelProgettoVisibile):
    model = Ambiente
    slug = "ambienti"
    list_display = ["nome", "progetto", "tipo", "url", "rilascio"]
    list_filter = ["progetto", "tipo"]
    search_fields = ["nome", "progetto__nome", "url"]
    form_layout = [("Ambiente", [("nome", "progetto"), ("tipo", "rilascio"), "url", "note"])]
    company_field = "azienda"


@register
class CasoTestView(DelProgettoVisibile):
    model = CasoTest
    slug = "casi"
    list_display = ["titolo", "area", "progetto", "priorita", "attivo"]
    list_filter = ["progetto", "area", "priorita", "attivo"]
    search_fields = ["titolo", "area", "passi", "atteso"]
    form_layout = [("Caso di test", [("titolo", "progetto"), ("area", "priorita"), "precondizioni", "passi", "atteso",
                                     "attivo"])]
    list_group_by = ["progetto", "area", "priorita"]
    company_field = "azienda"
    chatter = True
    import_key = ("progetto", "titolo")    # lo stesso titolo in un altro progetto è un altro caso
    ai_descrizione = ("I casi di test dei collaudi: titolo, area, passi, risultato atteso, priorità, attivo. Un caso già "
                      "usato in un collaudo non si elimina: per non usarlo nei collaudi nuovi si toglie «attivo».")

    def motivo_non_eliminabile(self, request, obj):
        """Un caso già in un collaudo non si elimina: i suoi esiti se ne andrebbero, anche dai collaudi conclusi (e il
        database lo impedisce, RESTRICT). Il motivo lo leggono la pagina «Elimina», la API e Ada; lo dice anche
        l'avviso nella scheda (qualita/_caso_non_si_elimina.html)."""
        n = obj.collaudi_usati()
        if not n:
            return None
        return (f"Questo caso non si elimina: è in {n} collaud{'o' if n == 1 else 'i'}, e i suoi esiti se ne andrebbero "
                "con lui. Per non usarlo nei collaudi nuovi, con «Modifica» togli la spunta ad «Attivo».")


@register
class CollaudoView(DelProgettoVisibile):
    model = Collaudo
    slug = "collaudi"
    list_display = ["nome", "progetto", "rilascio", "ambiente", "responsabile", "stato", "creato"]
    list_filter = ["progetto", "rilascio", "stato", "responsabile"]
    search_fields = ["nome", "progetto__nome"]
    form_layout = [("Collaudo", [("nome", "progetto"), ("rilascio", "ambiente"), "responsabile"])]
    readonly_fields = ["stato", "creato"]
    company_field = "azienda"
    kanban_group = "stato"
    kanban_fields = ["progetto", "rilascio", "responsabile"]
    kanban_ricco = True
    kanban_colori = {"aperto": "azzurro", "concluso": "verde"}
    chatter = True
    tracked_fields = ["stato"]
    buttons = ["aggiungi", "concludi", "riapri"]


    def kanban_queryset(self, qs):
        return qs.select_related("progetto", "rilascio", "responsabile")

    def kanban_scheda(self, request, obj):
        esito = (*schede.FATTO, "Concluso") if obj.stato == Collaudo.CONCLUSO else ("azzurro", "icon-info", "In corso")
        return schede.scheda(esito, sottotitolo=obj.progetto.nome, righe=[f"Rilascio {obj.rilascio}"] if obj.rilascio_id else None, persona=schede.persona(obj.responsabile))

    def kanban_spostabile(self):
        return False            # lo stato cambia solo con «Concludi il collaudo», che scrive la nota con i conteggi

    def has_change_permission(self, request, obj=None):
        """Un collaudo concluso non si modifica (nome, progetto, rilascio, ambiente, responsabile): resta com'era alla
        chiusura, con i suoi esiti e la nota con i conteggi."""
        return super().has_change_permission(request, obj) and (obj is None or obj.stato != Collaudo.CONCLUSO)

    def save_model(self, request, obj, form, change):
        if not change and obj.responsabile_id is None:
            obj.responsabile = request.user
        super().save_model(request, obj, form, change)
        if change and "progetto" in form.changed_data:      # senza esiti (lo controlla clean): i casi del progetto nuovo
            obj.rifai_casi()

    def get_buttons(self, request, obj):
        """Aperto: «Aggiungi i casi nuovi» e «Concludi il collaudo» (che nella pagina chiede conferma, vedi
        qualita/_collaudo.html). Concluso: solo «Riapri il collaudo»."""
        fuori = {"aggiungi", "concludi"} if obj.stato == Collaudo.CONCLUSO else {"riapri"}
        return [(n, e) for n, e in super().get_buttons(request, obj) if n not in fuori]

    def aggiungi(self, request, obj):
        n = obj.aggiungi_casi()
        return f"Aggiunti {n} casi." if n else "Nessun caso nuovo da aggiungere."
    aggiungi.short_description = "Aggiungi i casi nuovi"

    def concludi(self, request, obj):
        vecchi = chatter.valori(obj, self.tracked_fields)
        obj.stato = Collaudo.CONCLUSO
        obj.save(update_fields=["stato"])
        chatter.traccia(obj, vecchi, request.user)
        r = obj.riepilogo()
        chatter.scrivi(obj, request.user, f"Collaudo concluso: {r['superato']} superati, {r['fallito']} falliti, "
                                          f"{r['bloccato']} bloccati, {r['saltato']} saltati, {r['da_fare']} non "
                                          f"eseguiti su {r['totale']}.", tipo="nota")
        return f"Collaudo concluso: esito {obj.esito()}."
    concludi.short_description = "Concludi il collaudo"

    def riapri(self, request, obj):
        """Il responsabile riapre un collaudo concluso: gli esiti tornano modificabili. La nota tiene i conteggi del
        momento, perché dopo possono cambiare."""
        vecchi = chatter.valori(obj, self.tracked_fields)
        obj.stato = Collaudo.APERTO
        obj.save(update_fields=["stato"])
        chatter.traccia(obj, vecchi, request.user)
        r = obj.riepilogo()
        chatter.scrivi(obj, request.user, f"Collaudo riaperto. Alla riapertura: {r['superato']} superati, "
                                          f"{r['fallito']} falliti, {r['bloccato']} bloccati, {r['saltato']} saltati, "
                                          f"{r['da_fare']} non eseguiti su {r['totale']}.", tipo="nota")
        return "Collaudo riaperto: gli esiti si possono di nuovo cambiare."
    riapri.short_description = "Riapri il collaudo"
