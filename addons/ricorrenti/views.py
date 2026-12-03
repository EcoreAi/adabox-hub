from django.contrib import messages
from django.shortcuts import redirect

from core.viste import Inline, ModelView, register

from . import operazioni
from .models import Canone, RigaCanone


def euro(valore):
    from core.viste.gruppi import numero
    return f"{numero(valore)} €"


@register
class CanoneView(ModelView):
    model = Canone
    slug = "canoni"
    list_display = ["numero", "nome", "cliente", "periodicita", "imponibile", "stato", "prossimo_periodo", "scadenza"]
    list_filter = ["stato", "periodicita", "cliente", "rinnovo_tacito", "adeguamento_istat"]
    search_fields = ["numero", "nome", "cliente__nome"]
    form_layout = [
        ("Contratto", [("nome", "cliente"), ("responsabile", "termine_pagamento")]),
        ("Periodi", [("inizio", "periodicita"), "anticipata", "prossimo_periodo"]),
        ("Durata", [("durata_mesi", "preavviso_giorni"), ("rinnovo_tacito", "adeguamento_istat")]),
        ("Fatture", [("emissione_automatica", "invio_automatico")]),
        ("Note", ["note"]),
    ]
    readonly_fields = ["numero", "stato", "imponibile", "scadenza", "cessa_il", "disdetto_il"]
    company_field = "azienda"
    sequence_field = ("numero", "ricorrenti.contratto")
    inlines = [Inline(RigaCanone, "canone", ["prodotto", "descrizione", "quantita", "prezzo", "sconto", "aliquota"], titolo="Righe", extra=2)]
    list_group_by = ["stato", "cliente", "periodicita"]
    list_sum = ["imponibile"]
    chatter = True
    tracked_fields = ["stato", "nome", "cliente", "periodicita", "scadenza", "imponibile", "prossimo_periodo", "emissione_automatica"]
    buttons = ["attiva", "fattura_ora", "sospendi", "riprendi", "disdici", "revoca_disdetta"]

    def col_imponibile(self, obj):
        return euro(obj.imponibile)
    col_imponibile.short_description = "Importo per periodo"

    CAMPI_FATTURE = {                                                   # campo: (permesso che serve, perché)
        "emissione_automatica": ("fatturazione.change_fattura", "Le cambia chi può emettere le fatture."),
        "invio_automatico": ("fatturazione.change_fattura", "Le cambia chi può emettere le fatture."),
        "prossimo_periodo": ("fatturazione.add_fattura", "Lo cambia chi può creare le fatture: riportarlo indietro "
                                                         "rifattura i periodi passati."),
    }
    BOTTONI_FATTURE = {"attiva", "riprendi", "revoca_disdetta", "fattura_ora"}    # fanno nascere fatture

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None:
            return base
        bloccati = {n: aiuto for n, (perm, aiuto) in self.CAMPI_FATTURE.items() if not request.user.has_perm(perm)}
        if not bloccati:
            return base

        class SenzaFatture(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                for nome, aiuto in bloccati.items():
                    if nome in self.fields:
                        self.fields[nome].disabled = True
                        self.fields[nome].help_text = aiuto
        return SenzaFatture

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (obj is None or obj.stato == Canone.BOZZA)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.stato != Canone.CONCLUSO)

    def dopo_righe(self, request, obj):
        obj.ricalcola()

    def totali(self, obj):
        return [("A periodo", euro(obj.imponibile)), ("Al mese", euro(obj.mensile)), ("All'anno", euro(obj.mensile * 12))]

    def get_buttons(self, request, obj):
        ammessi = {Canone.BOZZA: {"attiva"}, Canone.ATTIVO: {"fattura_ora", "sospendi", "disdici"}, Canone.SOSPESO: {"riprendi"},
                   Canone.DISDETTO: {"fattura_ora", "revoca_disdetta"}, Canone.CONCLUSO: set()}[obj.stato]
        if not request.user.has_perm("fatturazione.add_fattura"):    # un contratto attivo crea fatture a ogni giro
            ammessi = ammessi - self.BOTTONI_FATTURE
        return [(n, e) for n, e in super().get_buttons(request, obj) if n in ammessi]

    # Quando `operazioni` non lo permette, il suo ValidationError arriva come errore (kernel 1.26): in rosso nella
    # pagina, 400 dalla API, errore dello strumento per Ada. `operazioni` scrive in una transazione.

    def attiva(self, request, obj):
        saltati = operazioni.attiva(obj, request.user)
        testo = f"{obj} attivato: si fattura dal periodo del {obj.prossimo_periodo:%d/%m/%Y}."
        if saltati:
            testo += " I periodi precedenti non si fatturano: per farlo riporta indietro «prossimo periodo»."
        return testo
    attiva.short_description = "Attiva"
    attiva.rischio = "irreversibile"

    def fattura_ora(self, request, obj):
        fattura = operazioni.fattura_prossimo(obj, request.user)
        messages.success(request, f"{fattura} creata in bozza: controllala ed emettila.")
        return redirect("fatturazione:fatture_dettaglio", pk=fattura.pk)
    fattura_ora.short_description = "Fattura ora il prossimo periodo"

    def sospendi(self, request, obj):
        operazioni.sospendi(obj, request.user)
        return f"{obj} sospeso."
    sospendi.short_description = "Sospendi"

    def riprendi(self, request, obj):
        operazioni.riprendi(obj, request.user)
        return f"{obj} ripreso: si fattura dal periodo del {obj.prossimo_periodo:%d/%m/%Y}."
    riprendi.short_description = "Riprendi"

    def disdici(self, request, obj):
        cessa = operazioni.disdici(obj, request.user)
        return f"Disdetta registrata: {obj} prosegue e si fattura fino al {cessa:%d/%m/%Y}."
    disdici.short_description = "Registra la disdetta di oggi"
    disdici.rischio = "irreversibile"

    def revoca_disdetta(self, request, obj):
        operazioni.revoca_disdetta(obj, request.user)
        return f"Disdetta revocata: {obj} prosegue."
    revoca_disdetta.short_description = "Revoca la disdetta"
