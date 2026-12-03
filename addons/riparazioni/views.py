import datetime

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import redirect

from core.viste import Inline, ModelView, register, schede

from . import servizi
from .models import GaranziaProdotto, Riparazione, RigaRicambio


def _fai(vista, funzione, request, obj, ok):
    """Il pulsante: l'errore del servizio arriva come errore, non come messaggio di conferma."""
    try:
        funzione(obj, request.user)
    except ValidationError as e:
        for m in e.messages:
            messages.error(request, m)
        return redirect(vista.url("dettaglio", pk=obj.pk))
    return ok


GARANZIA_DA = {"cliente", "prodotto", "seriale", "ricevuta_il"}      # i campi da cui dipende la garanzia della consegna


def _data(valore):
    if isinstance(valore, datetime.date):
        return valore
    try:
        return datetime.date.fromisoformat(str(valore or ""))
    except ValueError:
        return None


def _garanzia_proposta(azienda, iniziali):
    """La garanzia dalla consegna per i valori iniziali del form di una riparazione nuova (es. da «Apri una
    riparazione» in Verifica garanzia), o None."""
    from contatti.models import Contatto
    from prodotti.models import Prodotto

    def scelto(modello, chiave):
        valore = str(getattr(iniziali.get(chiave), "pk", iniziali.get(chiave)) or "")
        return modello.objects.filter(azienda=azienda, pk=valore).first() if valore.isdigit() else None
    prodotto, seriale = scelto(Prodotto, "prodotto"), str(iniziali.get("seriale") or "").strip()
    if azienda is None or not (prodotto or seriale):
        return None
    return servizi.garanzia(azienda, prodotto, seriale, scelto(Contatto, "cliente"), al=_data(iniziali.get("ricevuta_il")))


def _avvisa_garanzia(request, obj, g):
    """Quando la consegna dice altro rispetto a «In garanzia»: un avviso, la spunta resta com'è."""
    if g and g["attiva"] and not obj.in_garanzia:
        messages.warning(request, f"Dalla consegna del {g['consegnato_il']:%d/%m/%Y} la garanzia vale fino al "
                                  f"{g['fino_al']:%d/%m/%Y}, ma «In garanzia» non è spuntato. Se il guasto è coperto, "
                                  "spuntalo con «Modifica».", fail_silently=True)
    elif g and not g["attiva"] and obj.in_garanzia:
        messages.warning(request, f"Dalla consegna del {g['consegnato_il']:%d/%m/%Y} la garanzia è scaduta il "
                                  f"{g['fino_al']:%d/%m/%Y}, ma «In garanzia» è spuntato: la riparazione non si "
                                  "fattura. Se non è voluto, toglilo con «Modifica».", fail_silently=True)


@register
class RiparazioneView(ModelView):
    """Gli ordini di riparazione: ingresso, preventivo, lavorazione con i ricambi, riconsegna e fattura."""
    model = Riparazione
    slug = "riparazioni"
    company_field = "azienda"
    list_display = ["numero", "ricevuta_il", "cliente", "prodotto", "seriale", "stato", "in_garanzia", "tecnico"]
    list_filter = ["stato", "in_garanzia", "tecnico"]
    search_fields = ["numero", "cliente__nome", "seriale", "descrizione_bene"]
    form_layout = [("Ingresso", [("cliente", "ricevuta_il"), ("prodotto", "seriale"), "descrizione_bene", "difetto", "accessori"]),
                   ("Lavoro", [("tecnico", "magazzino"), ("ore", "tariffa"), "in_garanzia", "diagnosi"])]
    readonly_fields = ["numero", "stato", "garanzia_fino_al", "recupero_fornitore", "riconsegnata_il"]
    inlines = [Inline(RigaRicambio, "riparazione", ["prodotto", "quantita", "prezzo", "lotti"], titolo="Ricambi", extra=0)]
    kanban_group = "stato"
    kanban_ricco = True
    chatter = True
    tracked_fields = ["stato", "in_garanzia"]
    buttons = ["preventivo", "approva", "rifiuta", "avvia", "pronta", "riapri", "riconsegna", "fattura"]
    ai_descrizione = "Le riparazioni dei beni dei clienti: stato, garanzia, ricambi, ore e costo."

    def get_form_class(self, request=None):
        """Nel form di una riparazione nuova «In garanzia» parte da quanto dice la consegna, se si sa già quale (cliente,
        prodotto e numero di serie scritti nell'indirizzo). Poi vale come lo lascia chi la crea."""
        base = super().get_form_class(request)
        if request is None or "in_garanzia" not in base.base_fields:
            return base
        azienda = getattr(request, "azienda", None)

        def __init__(form, *args, **kwargs):
            base.__init__(form, *args, **kwargs)
            iniziali = kwargs.get("initial") or {}
            if not form.is_bound and form.instance.pk is None and "in_garanzia" not in iniziali:
                g = _garanzia_proposta(azienda, iniziali)
                if g:
                    form.initial["in_garanzia"] = g["attiva"]
        return type(base)(base.__name__, (base,), {"__init__": __init__, "__module__": base.__module__})

    def formsets(self, request, obj, data=None, files=None):
        """Dopo «Pronta» i ricambi si leggono soltanto: il form non li mostra e non li salva (sono nella scheda)."""
        if obj is not None and obj.pk and not obj.ricambi_modificabili:
            return []
        coppie = super().formsets(request, obj, data, files)
        for _, fs in coppie:
            fs.form.base_fields["lotti"].widget.attrs["placeholder"] = "se tracciato: es. SN001 oppure L24A:2"
        return coppie

    def save_model(self, request, obj, form, change):
        """Alla creazione il numero e la garanzia dalla consegna; dopo, la garanzia si ricalcola quando cambiano i campi da
        cui dipende."""
        super().save_model(request, obj, form, change)
        cambiati = set(form.changed_data)
        if not change:
            _avvisa_garanzia(request, obj, servizi.accetta(obj))
        elif cambiati & (GARANZIA_DA | {"in_garanzia"}):
            g = servizi.aggiorna_garanzia(obj)
            if cambiati & GARANZIA_DA:          # chi cambia solo «In garanzia» ha già deciso: nessun avviso
                _avvisa_garanzia(request, obj, g)

    def kanban_queryset(self, qs):
        return qs.select_related("cliente", "prodotto")

    def kanban_scheda(self, request, obj):
        esito = (*schede.FATTO, "Riconsegnata") if obj.stato == obj.RICONSEGNATA else ("azzurro", "icon-calendar", obj.get_stato_display())
        return schede.scheda(esito, sottotitolo=obj.cliente.nome, righe=[str(obj.prodotto or obj.descrizione_bene), "In garanzia" if obj.in_garanzia else ""])

    def get_buttons(self, request, obj):
        ammessi = {Riparazione.RICEVUTA: {"preventivo"}, Riparazione.PREVENTIVO: {"approva", "rifiuta"}, Riparazione.APPROVATA: {"avvia"},
                   Riparazione.LAVORAZIONE: {"pronta"}, Riparazione.PRONTA: {"riapri", "riconsegna", "fattura"},
                   Riparazione.RICONSEGNATA: {"fattura"}, Riparazione.RIFIUTATA: {"riconsegna"}}.get(obj.stato, set())
        if ammessi & {"riapri", "fattura"} and obj.fatturata:     # una fattura annullata o eliminata non conta
            ammessi = ammessi - {"riapri", "fattura"}
        if obj.in_garanzia:
            ammessi = ammessi - {"fattura"}
        return [b for b in super().get_buttons(request, obj) if b[0] in ammessi]

    def preventivo(self, request, obj):
        return _fai(self, servizi.preventivo, request, obj, "Fatto.")
    preventivo.short_description = "Preventivo (o ripara se in garanzia)"

    def approva(self, request, obj):
        return _fai(self, servizi.approva, request, obj, "Preventivo approvato.")
    approva.short_description = "Il cliente approva"

    def rifiuta(self, request, obj):
        return _fai(self, servizi.rifiuta, request, obj, "Preventivo rifiutato.")
    rifiuta.short_description = "Il cliente rifiuta"

    def avvia(self, request, obj):
        return _fai(self, servizi.avvia, request, obj, "In lavorazione.")
    avvia.short_description = "Avvia la lavorazione"

    def pronta(self, request, obj):
        return _fai(self, servizi.pronta, request, obj, "Pronta: i ricambi sono scaricati dal magazzino.")
    pronta.short_description = "Pronta"
    pronta.permission = "magazzino.add_movimento"

    def riapri(self, request, obj):
        return _fai(self, servizi.riapri, request, obj, "Di nuovo in lavorazione: i ricambi già scaricati sono rientrati in magazzino.")
    riapri.short_description = "Riporta in lavorazione"
    riapri.permission = "magazzino.add_movimento"

    def riconsegna(self, request, obj):
        return _fai(self, servizi.riconsegna, request, obj, "Riconsegnata.")
    riconsegna.short_description = "Riconsegna al cliente"

    def fattura(self, request, obj):
        try:
            f = servizi.fattura(obj, request.user)
        except ValidationError as e:
            for m in e.messages:
                messages.error(request, m)
            return redirect(self.url("dettaglio", pk=obj.pk))
        return redirect("fatturazione:fatture_dettaglio", pk=f.pk)
    fattura.short_description = "Crea la fattura"
    fattura.permission = "fatturazione.add_fattura"


@register
class GaranziaProdottoView(ModelView):
    model = GaranziaProdotto
    slug = "garanzie"
    company_field = "azienda"
    list_display = ["prodotto", "mesi", "mesi_fornitore"]
    form_layout = [("Garanzia", [("prodotto", "mesi"), "mesi_fornitore", "condizioni"])]
    ai_descrizione = "La durata della garanzia dei prodotti verso i clienti e dei fornitori."
