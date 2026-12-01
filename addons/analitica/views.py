from django.core.exceptions import ValidationError

from core.viste import Inline, ModelView, register

from .models import Asse, Budget, ModelloRipartizione, RigaBudget, RigaModello, Voce


@register
class AsseView(ModelView):
    model = Asse
    slug = "assi"
    company_field = "azienda"
    list_display = ["nome", "ordine"]
    form_layout = [("Asse", [("nome", "ordine")])]
    ai_descrizione = "Gli assi della contabilità analitica (centro di costo, commessa…)."


@register
class VoceView(ModelView):
    model = Voce
    slug = "voci"
    company_field = "azienda"
    list_display = ["asse", "codice", "nome", "attiva"]
    list_filter = ["asse", "attiva"]
    search_fields = ["codice", "nome"]
    form_layout = [("Voce", [("asse", "codice"), "nome", ("progetto_id", "attiva")])]
    ai_descrizione = "Le voci degli assi analitici: i centri di costo, le commesse e simili."

    def col_progetto_id(self, obj):
        """Il nome del progetto, non il suo numero."""
        from django.apps import apps
        if not obj.progetto_id or not apps.is_installed("progetti"):
            return ""
        from progetti.models import Progetto
        return str(Progetto.objects.filter(pk=obj.progetto_id).first() or "")
    col_progetto_id.short_description = "Progetto"

    def get_form_class(self, request=None):
        classe = super().get_form_class(request)
        azienda = getattr(request, "azienda", None)

        class Form(classe):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                from django import forms
                from django.apps import apps
                if apps.is_installed("progetti") and "progetto_id" in self.fields:
                    from progetti.models import Progetto
                    scelte = [("", "—")] + [(p.pk, str(p)) for p in Progetto.objects.filter(azienda=azienda).order_by("nome")]
                    self.fields["progetto_id"] = forms.TypedChoiceField(label="progetto", choices=scelte, required=False, coerce=int,
                                                                        empty_value=None, initial=self.instance.progetto_id)
                elif "progetto_id" in self.fields:
                    del self.fields["progetto_id"]
        return Form


def _controlla_ripartizione(formset):
    pulisci = formset.clean

    def clean():
        pulisci()
        from django.forms import ValidationError as ErroreForm

        from .models import controlla_righe
        righe = [(f.cleaned_data["voce"], f.cleaned_data.get("percentuale")) for f in formset.forms
                 if getattr(f, "cleaned_data", None) and f.cleaned_data.get("voce") and not f.cleaned_data.get("DELETE")]
        try:
            controlla_righe(righe)
        except ValidationError as e:
            raise ErroreForm(e.messages) from None
    return clean


@register
class ModelloView(ModelView):
    model = ModelloRipartizione
    slug = "modelli"
    company_field = "azienda"
    list_display = ["nome"]
    form_layout = [("Modello", ["nome"])]
    inlines = [Inline(RigaModello, "modello", ["voce", "percentuale"], titolo="Ripartizione")]
    ai_descrizione = "I modelli di ripartizione: una riga divisa fra più voci in percentuale."

    def formsets(self, request, obj, data=None, files=None):
        # il modello si controlla quando si salva (stesso asse, percentuali sopra zero e fino a 100), non solo all'uso
        coppie = super().formsets(request, obj, data, files)
        for _, fs in coppie:
            fs.clean = _controlla_ripartizione(fs)
        return coppie


@register
class BudgetView(ModelView):
    model = Budget
    slug = "budget"
    gantt_inizio, gantt_fine = "dal", "al"
    company_field = "azienda"
    list_display = ["voce", "nome", "dal", "al"]
    list_filter = ["voce"]
    form_layout = [("Budget", [("voce", "nome"), ("dal", "al"), "note"])]
    inlines = [Inline(RigaBudget, "budget", ["categoria", "importo"], titolo="Previsto")]
    ai_descrizione = "I budget per voce analitica e periodo, con ricavi e costi previsti per categoria."
