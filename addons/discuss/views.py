from core.viste import ModelView, register

from . import eventi, servizi
from .forms import ConnessioneForm, SportelloForm
from .models import Canale, Connessione, DomandaPortale, Iscrizione, ModelloWhatsApp, Sportello, VoceConoscenza


@register
class CanaleView(ModelView):
    """Gestione dei canali per i responsabili (archiviare, rinominare); la conversazione è in /discuss/."""
    model = Canale
    slug = "canali"
    list_display = ["__str__", "tipo", "creato_da", "creato", "archiviato"]
    list_filter = ["tipo", "archiviato"]
    search_fields = ["nome", "descrizione"]
    form_layout = [("Canale", [("nome", "tipo"), "descrizione", "archiviato"])]
    readonly_fields = ["creato_da", "creato"]

    def get_queryset(self, request):
        # i messaggi diretti restano privati; le chat con i clienti si chiudono dalla conversazione («Chiudi la chat»)
        return super().get_queryset(request).exclude(tipo=Canale.DIRETTO).exclude(livechat=True)

    def get_form_class(self, request=None):
        """Il tipo si sceglie alla creazione, tra pubblico e privato: un canale «Diretto» diventerebbe un gruppo di
        messaggi diretti che nessuno gestisce. Dopo, pubblico o privato lo decide chi gestisce il canale, dalle sue
        impostazioni nella conversazione."""
        base = super().get_form_class(request)

        class TipoAllaCreazione(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                campo = self.fields.get("tipo")
                if campo is None:
                    return
                campo.choices = [(v, e) for v, e in Canale.TIPI if v != Canale.DIRETTO]
                if self.instance.pk:
                    campo.disabled = True
                    campo.help_text = "Si sceglie alla creazione: dopo lo cambia chi gestisce il canale, dalle sue impostazioni."
        return TipoAllaCreazione

    def save_model(self, request, obj, form, change):
        """Chi crea il canale da qui ne è l'amministratore, come dalle Conversazioni: senza membri un canale privato
        non lo aprirebbe nessuno."""
        if not change:
            obj.creato_da = request.user
        super().save_model(request, obj, form, change)
        if not change:
            servizi.iscrivi(obj, request.user, 0, ruolo=Iscrizione.AMMINISTRATORE)
            eventi.emetti("barra", utente=request.user)


@register
class SportelloView(ModelView):
    """Le chat del sito: chi risponde, i testi e i domini ammessi. Il codice da incollare è nel dettaglio."""
    model = Sportello
    tra_aziende = True
    slug = "sportelli"
    list_display = ["nome", "attivo", "creato"]
    list_filter = ["attivo"]
    search_fields = ["nome"]
    form_class = SportelloForm
    form_layout = [("Sportello", ["nome", "benvenuto", "assenza", "operatori", "distribuzione", "domini", "privacy_url", "attivo"]),
                   ("Risposte con l'AI", ["modalita", "nome_ai", "istruzioni", ("risposte_per_chat", "risposte_al_giorno"), "azienda", "portale"]),
                   ("Conoscenza dalla wiki", ["spazi"])]

    def get_form_class(self, request=None):
        from django.apps import apps
        classe = super().get_form_class(request)
        if not apps.is_installed("wiki"):                  # senza wiki la sezione resta vuota: si toglie
            self.form_layout = [s for s in self.form_layout if s[0] != "Conoscenza dalla wiki"]
        return classe
    readonly_fields = ["creato"]


@register
class VoceConoscenzaView(ModelView):
    """Ciò che l'AI del sito può dire ai visitatori: domande frequenti e documenti approvati."""
    model = VoceConoscenza
    slug = "conoscenza"
    list_display = ["titolo", "tipo", "sportello", "attiva", "n_frammenti", "aggiornata"]
    list_filter = ["sportello", "tipo", "attiva"]
    search_fields = ["titolo", "testo"]
    form_layout = [("Voce", ["sportello", "tipo", "titolo", "testo", "attiva"])]
    # le voci copiate dalla wiki seguono la pagina: qui si cambia solo «Attiva»
    DALLA_WIKI = ("sportello", "tipo", "titolo", "testo")

    def get_form_class(self, request=None):
        """Le pagine copiate dalla wiki si modificano nella wiki: qui si spengono e si riaccendono con «Attiva», che
        resta com'è quando la pagina o lo sportello si salvano di nuovo (conoscenza_wiki non lo tocca)."""
        base = super().get_form_class(request)
        bloccati = self.DALLA_WIKI

        class DallaWiki(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if self.instance.pk and self.instance.pagina_wiki is not None:
                    for nome in bloccati:
                        if nome in self.fields:
                            self.fields[nome].disabled = True
                    if "sportello" in self.fields:     # fermo sul suo, anche se è comune o di un'altra azienda
                        self.fields["sportello"].queryset = Sportello.objects.filter(pk=self.instance.sportello_id)
                    if "testo" in self.fields:
                        self.fields["testo"].help_text = ("Copiata da una pagina della wiki: si modifica nella wiki. Qui la "
                                                          "spegni togliendo la spunta ad «Attiva».")
        return DallaWiki

    def motivo_non_eliminabile(self, request, obj):
        if obj.pagina_wiki is not None:
            return ("Questa voce è copiata da una pagina della wiki e tornerebbe al prossimo salvataggio della pagina o "
                    "dello sportello: per non usarla più togli la spunta ad «Attiva».")
        return None


@register
class ConnessioneView(ModelView):
    """I numeri WhatsApp e i bot Telegram. I segreti si scrivono nel modulo e non si mostrano più."""
    model = Connessione
    api = False                   # contiene segreti o credenziali: niente API
    slug = "connessioni"
    list_display = ["nome", "tipo", "sportello", "sandbox", "attiva", "ultimo_evento"]
    list_filter = ["tipo", "sandbox", "attiva"]
    search_fields = ["nome"]
    form_class = ConnessioneForm
    form_layout = [("Connessione", [("nome", "tipo"), "sportello", ("sandbox", "attiva")]),
                   ("Credenziali, solo per una connessione vera", [("id_numero", "id_account"), "nuovo_token", "nuovo_segreto"])]
    readonly_fields = ["ultimo_evento"]


@register
class ModelloWhatsAppView(ModelView):
    """I testi approvati da Meta per ricontattare un cliente dopo le 24 ore."""
    model = ModelloWhatsApp
    slug = "modelliwa"
    list_display = ["nome", "lingua", "categoria", "stato", "connessione", "aggiornato"]
    list_filter = ["stato", "categoria", "connessione"]
    search_fields = ["nome", "corpo"]
    form_layout = [("Modello", ["connessione", ("nome", "lingua"), "categoria", "corpo"])]
    # Meta riconosce il modello da connessione, nome e lingua, e consegna il testo che ha approvato
    BLOCCATI = ("connessione", "nome", "lingua", "corpo")

    def get_form_class(self, request=None):
        """Inviato a Meta (in attesa o approvato), il modello non cambia più: altrimenti il cliente riceverebbe il
        testo approvato e la conversazione ne mostrerebbe un altro. Per un testo diverso se ne crea uno nuovo."""
        base = super().get_form_class(request)
        bloccati = self.BLOCCATI

        class InviatoNonCambia(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if self.instance.pk and self.instance.bloccato:
                    for nome in bloccati:
                        if nome in self.fields:
                            self.fields[nome].disabled = True
                    if "corpo" in self.fields:
                        self.fields["corpo"].help_text = ("Inviato a Meta: non si cambia più. Per un testo diverso crea un "
                                                          "modello nuovo e mandalo in approvazione.")
        return InviatoNonCambia


@register
class DomandaPortaleView(ModelView):
    """Le domande dei clienti all'assistente del portale, con le risposte: per lo staff che cura la conoscenza."""
    model = DomandaPortale
    slug = "domande_portale"
    storico = False
    list_display = ["creata", "cliente", "utente", "domanda", "senza_risposta"]
    list_filter = ["senza_risposta", "sportello", "creata"]
    search_fields = ["domanda", "risposta", "cliente__nome"]
    form_layout = [("Domanda", [("cliente", "utente"), ("sportello", "creata"), "domanda", "risposta", "senza_risposta"])]
    readonly_fields = ["cliente", "utente", "sportello", "creata", "domanda", "risposta", "senza_risposta"]

    def get_queryset(self, request):
        """Solo i clienti dell'azienda corrente: le domande sono dati dei clienti."""
        azienda = getattr(request, "azienda", None)
        qs = super().get_queryset(request)
        return qs.filter(cliente__azienda=azienda) if azienda is not None else qs.none()

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
