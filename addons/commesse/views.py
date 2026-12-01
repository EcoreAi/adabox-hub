from core.viste import Inline, ModelView, register

from .models import Condizioni, CostoOrario, TariffaPersona, Tappa


def _controlla_tappe(formset, dati):
    """Le tappe insieme non superano l'«Importo a corpo (€)» scritto nel form; in percentuale lo vogliono."""
    pulisci = formset.clean

    def clean():
        pulisci()
        from decimal import Decimal, InvalidOperation

        from django.forms import ValidationError as ErroreForm
        try:
            valore = Decimal(str((dati or {}).get("importo_corpo") or "0").replace(",", "."))
        except InvalidOperation:
            return                                          # lo segnala il form delle condizioni
        righe = [f.cleaned_data for f in formset.forms
                 if getattr(f, "cleaned_data", None) and f.cleaned_data.get("nome") and not f.cleaned_data.get("DELETE")]
        if any(r.get("percentuale") is not None for r in righe) and valore <= 0:
            raise ErroreForm("Le tappe in percentuale vogliono l'«Importo a corpo (€)»: è il valore del progetto.")
        totale = sum((r["importo"] if r.get("importo") is not None else valore * (r.get("percentuale") or 0) / 100
                      for r in righe), Decimal(0))
        if valore > 0 and totale > valore:
            raise ErroreForm(f"Le tappe valgono {totale:.2f} €, più del valore del progetto ({valore:.2f} €).")
    return clean


@register
class CondizioniView(ModelView):
    model = Condizioni
    slug = "condizioni"
    list_display = ["progetto", "tipo", "tariffa", "importo_corpo"]
    list_filter = ["tipo"]
    search_fields = ["progetto__nome", "progetto__cliente__nome"]
    form_layout = [("Fatturazione", ["progetto", "tipo", ("tariffa", "importo_corpo"), ("termine_pagamento", "aliquota")])]
    company_field = "azienda"
    inlines = [Inline(TariffaPersona, "condizioni", ["utente", "tariffa"], titolo="Tariffe delle persone", extra=1),
               Inline(Tappa, "condizioni", ["nome", "percentuale", "importo", "prevista_il"], titolo="Tappe (per i progetti a tappe)", extra=0)]

    def formsets(self, request, obj, data=None, files=None):
        # la somma delle tappe si controlla quando si salvano le condizioni, non solo fatturando (dove bloccava tutto)
        coppie = super().formsets(request, obj, data, files)
        for inline, fs in coppie:
            if inline.model is Tappa:
                fs.clean = _controlla_tappe(fs, data)
        return coppie


@register
class CostoOrarioView(ModelView):
    model = CostoOrario
    slug = "costi"
    list_display = ["utente", "costo", "dal"]
    list_filter = ["utente"]
    search_fields = ["utente__username", "utente__last_name"]
    form_layout = [("Costo", ["utente", ("costo", "dal")])]
    company_field = "azienda"
