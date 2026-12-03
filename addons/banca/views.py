from django import forms

from core import cifratura
from core.viste import ModelView, register
from core.viste.azioni import NonRiuscito

from .models import Aggregatore, CollegamentoConto, Conto, Importazione, MovimentoBanca, RegolaMovimento


@register
class ContoView(ModelView):
    model = Conto
    slug = "conti"
    list_display = ["nome", "iban", "banca", "saldo", "saldo_al", "attivo"]
    list_filter = ["attivo"]
    search_fields = ["nome", "iban", "banca"]
    form_layout = [("Conto", [("nome", "banca"), ("iban", "bic"), "attivo"])]
    readonly_fields = ["saldo", "saldo_al"]
    company_field = "azienda"

    def has_delete_permission(self, request, obj=None):
        # con movimenti si porterebbe via anche loro e i loro abbinamenti, lasciando gli incassi: si disattiva
        return super().has_delete_permission(request, obj) and (obj is None or not obj.movimenti.exists())


@register
class MovimentoView(ModelView):
    """I movimenti arrivano dalla banca: si guardano e si abbinano, non si scrivono a mano."""
    model = MovimentoBanca
    slug = "movimenti"
    list_display = ["data", "conto", "importo", "controparte", "descrizione", "stato", "categoria"]
    list_filter = ["stato", "conto", "data", "categoria"]
    search_fields = ["descrizione", "controparte", "riferimento", "iban_controparte"]
    form_layout = [("Movimento", [("data", "valuta"), ("conto", "importo"), ("controparte", "iban_controparte"), "riferimento", "descrizione"])]
    readonly_fields = ["data", "valuta", "conto", "importo", "controparte", "iban_controparte", "riferimento", "descrizione", "stato"]
    company_field = "azienda"
    list_sum = ["importo"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False if obj is not None else super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        # abbinato: l'incasso o il pagamento resterebbero senza movimento; prima si toglie l'abbinamento
        return super().has_delete_permission(request, obj) and (obj is None or not obj.abbinamenti.exists())

    def col_descrizione(self, obj):
        return obj.descrizione[:80] + ("…" if len(obj.descrizione) > 80 else "")
    col_descrizione.short_description = "Descrizione"


class AggregatoreForm(forms.ModelForm):
    """La Secret Key si scrive qui, si salva cifrata e non si rilegge."""
    nuova_chiave = forms.CharField(label="Secret Key", required=False, strip=True,
                                   widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}),
                                   help_text="Dal portale di GoCardless Bank Account Data, in User secrets; vuota per non cambiarla")

    class Meta:
        model = Aggregatore
        fields = ["nome", "tipo", "secret_id", "attivo"]

    def clean(self):
        dati = super().clean()
        if dati.get("tipo") == Aggregatore.GOCARDLESS:
            if not dati.get("secret_id"):
                self.add_error("secret_id", "Serve il Secret ID.")
            if not dati.get("nuova_chiave") and not self.instance.secret_key_cifrata:
                self.add_error("nuova_chiave", "Serve la Secret Key.")
        return dati

    def save(self, commit=True):
        if self.cleaned_data.get("nuova_chiave"):
            self.instance.secret_key_cifrata = cifratura.cifra(self.cleaned_data["nuova_chiave"])
        return super().save(commit)


@register
class AggregatoreView(ModelView):
    """Il servizio PSD2 con cui i conti si leggono in automatico. Si usa il primo attivo."""
    model = Aggregatore
    api = False                   # contiene segreti o credenziali: niente API
    slug = "aggregatori"
    company_field = "azienda"
    list_display = ["nome", "tipo", "secret_id", "attivo"]
    form_class = AggregatoreForm
    form_layout = [("Servizio", [("nome", "tipo"), "secret_id", "nuova_chiave", "attivo"])]
    buttons = ["prova"]
    ai_descrizione = "Il servizio di lettura automatica dei conti bancari (PSD2)."

    def layout_dettaglio(self):
        return [(t, [[c for c in riga if c != "nuova_chiave"] for riga in righe if any(c != "nuova_chiave" for c in riga)])
                for t, righe in super().layout_dettaglio()]

    def prova(self, request, obj):
        from . import sincronia
        try:
            n = len(sincronia.banche(obj))
        except sincronia.ErroreBanca as e:
            raise NonRiuscito(f"Prova non riuscita: {e}") from e
        return f"Il servizio risponde: {n} banche italiane disponibili."
    prova.short_description = "Prova le chiavi"
    prova.ai = False


@register
class CollegamentoView(ModelView):
    """I conti letti in automatico: si collegano dalla scheda del conto."""
    model = CollegamentoConto
    slug = "collegamenti"
    company_field = "azienda"
    list_display = ["conto", "nome_istituto", "stato", "scade_il", "ultima_lettura", "errore"]
    list_filter = ["stato"]
    readonly_fields = ["conto", "aggregatore", "istituto", "nome_istituto", "richiesta", "link_consenso", "conto_esterno", "stato",
                       "scade_il", "giorni_storico", "ultima_lettura", "letto_fino_al", "errore", "utente", "creato"]
    form_layout = [("Collegamento", [("conto", "nome_istituto"), ("stato", "scade_il"), ("ultima_lettura", "letto_fino_al"), "errore",
                                     ("aggregatore", "utente")])]
    ai_descrizione = "I conti bancari collegati per la lettura automatica: banca, stato del consenso e ultima lettura."

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False if obj is not None else super().has_change_permission(request, obj)


@register
class ImportazioneView(ModelView):
    """Lo storico degli estratti conto importati: nascono da «Importa estratto» e restano com'erano."""
    model = Importazione
    slug = "importazioni"
    company_field = "azienda"
    list_display = ["creata", "conto", "nome_file", "formato", "nuovi", "doppi", "scartati", "utente"]
    list_filter = ["conto", "formato"]
    search_fields = ["nome_file"]
    form_layout = [("Importazione", [("conto", "nome_file"), ("formato", "creata"), ("nuovi", "doppi", "scartati"),
                                     "utente"])]
    readonly_fields = ["conto", "nome_file", "formato", "nuovi", "doppi", "scartati", "utente", "creata"]
    ai_descrizione = "Gli estratti conto importati: file, conto, quando, movimenti nuovi, già presenti e righe non lette."

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False if obj is not None else super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False


@register
class RegolaMovimentoView(ModelView):
    """Le regole che classificano da sole i movimenti senza fattura, con la categoria e il conto per lo studio."""
    model = RegolaMovimento
    slug = "regole"
    company_field = "azienda"
    list_display = ["ordine", "nome", "categoria", "codice_studio", "segno", "descrizione_contiene", "controparte_contiene", "attiva"]
    list_filter = ["attiva", "segno"]
    search_fields = ["nome", "categoria", "descrizione_contiene", "controparte_contiene"]
    form_layout = [("Quando", [("descrizione_contiene", "controparte_contiene"), ("iban_controparte", "segno"), ("importo_da", "importo_a")]),
                   ("Allora", [("nome", "categoria"), ("codice_studio", "ordine"), "attiva"])]
    ai_descrizione = "Le regole che classificano i movimenti bancari senza fattura (commissioni, F24, stipendi) con categoria e conto dello studio."
