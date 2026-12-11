import random

from django import forms
from django.apps import apps
from django.contrib import messages
from django.core.exceptions import ValidationError

from core import lavori
from core.viste import ModelView, register
from core.viste.azioni import NonRiuscito

from . import eventi, sincronia, sistemi
from .forms import CollegamentoForm
from .models import CollegamentoEsterno, ConsegnaWebhook, RiferimentoEsterno, Webhook
from .sistemi.base import ErroreConnettore

AIUTO_ID_ESTERNO = ("L'identificativo del record nel sistema esterno, di solito nell'indirizzo della sua pagina. Per un "
                    "contatto di tipo azienda scrivi companies: davanti, per esempio companies:4711.")
AIUTO_RECORD = "Il numero del record in adabox: è il numero in fondo all'indirizzo della sua scheda (in /contatti/contatti/42/ è 42)."
NOMI_DI_PROVA = ["Giulia Ferrari", "Marco Galli", "Sara Conti", "Luca Moretti", "Elena Rizzo", "Paolo Greco"]
DITTE_DI_PROVA = ["Verdi Arredamenti Srl", "Officine Lombarde Spa", "Bianco Logistica Srl", "Studio Neri Associati"]


def aiuto_eventi():
    """L'aiuto di «Eventi»: il formato e i tipi di record che mandano avvisi."""
    return ("Uno per riga: tipo di record e azione (creato, aggiornato o eliminato), es. contatti.contatto.creato; "
            "l'asterisco vale per qualsiasi cosa: contatti.contatto.*, *.eliminato, *. Tipi di record: "
            + ", ".join(eventi.tipi_disponibili()) + ".")


@register
class WebhookView(ModelView):
    model = Webhook
    api = False                   # contiene segreti o credenziali: niente API
    slug = "webhook"
    list_display = ["nome", "url", "attivo", "fallimenti_di_fila", "disattivato_il"]
    list_filter = ["attivo"]
    search_fields = ["nome", "url", "eventi"]
    form_layout = [("Webhook", ["nome", "url", "eventi", "attivo"])]
    readonly_fields = ["fallimenti_di_fila", "disattivato_il"]
    company_field = "azienda"
    buttons = ["prova", "nuovo_segreto"]

    def get_form_class(self, request=None):
        """«Eventi» con l'elenco dei tipi di record che in questa istanza mandano avvisi."""
        base = super().get_form_class(request)

        class Form(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if "eventi" in self.fields:
                    self.fields["eventi"].help_text = aiuto_eventi()
        Form.__name__ = base.__name__
        Form.base_fields = base.base_fields
        return Form

    def save_model(self, request, obj, form, change):
        if change and obj.attivo and "attivo" in form.changed_data:      # riacceso: si riparte da zero, o al primo errore si rispegne
            obj.fallimenti_di_fila, obj.disattivato_il = 0, None
        super().save_model(request, obj, form, change)

    def prova(self, request, obj):
        eventi.prova(obj)
        return f"Prova accodata per {obj.host}: l'esito è tra le consegne."
    prova.short_description = "Invia una prova"
    prova.ai = False

    def nuovo_segreto(self, request, obj):
        obj.nuovo_segreto()
        obj.save(update_fields=["segreto_cifrato"])
        return "Nuova chiave generata: aggiornala anche sul sistema che riceve."
    nuovo_segreto.short_description = "Cambia la chiave"
    nuovo_segreto.chiede_testo = ("La chiave di adesso smette subito di valere: finché non metti quella nuova nel sistema che "
                                  "riceve, i suoi controlli scartano gli avvisi. Per confermare premi «Cambia la chiave»; qui "
                                  "non serve scrivere niente.")
    nuovo_segreto.rischio = "irreversibile"
    nuovo_segreto.ai = False


@register
class ConsegnaView(ModelView):
    model = ConsegnaWebhook
    api = False                   # contiene segreti o credenziali: niente API
    storico = False
    slug = "consegne"
    list_display = ["evento", "webhook", "stato", "tentativi", "risposta", "errore", "creata", "consegnata_il"]
    list_filter = ["stato", "webhook", "creata"]
    search_fields = ["evento", "errore", "uid"]
    form_layout = [("Consegna", ["webhook", "evento", ("stato", "tentativi"), ("risposta", "errore"), ("creata", "consegnata_il")])]
    readonly_fields = ["webhook", "evento", "stato", "tentativi", "risposta", "errore", "creata", "consegnata_il"]
    company_field = "azienda"
    buttons = ["riprova"]

    def get_form_class(self, request=None):
        classe = super().get_form_class(request)
        azienda = getattr(request, "azienda", None)
        return type(classe.__name__, (classe,), {"azienda_id": getattr(azienda, "pk", None)}) if azienda is not None else classe

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_buttons(self, request, obj):
        return super().get_buttons(request, obj) if obj.stato == ConsegnaWebhook.FALLITA else []

    def riprova(self, request, obj):
        if obj.stato != ConsegnaWebhook.FALLITA:
            raise NonRiuscito("Si riprovano solo le consegne fallite.")
        if not obj.webhook.attivo:                   # l'invio la segnerebbe subito «Saltata»
            raise NonRiuscito("Il webhook è spento: riaccendilo prima (in «Modifica» spunta «Attivo»), poi premi «Riprova».")
        ConsegnaWebhook.objects.filter(pk=obj.pk).update(stato=ConsegnaWebhook.IN_CODA, tentativi=0, errore="")
        eventi._accoda(obj)
        return "Consegna rimessa in coda."
    riprova.short_description = "Riprova"
    riprova.permission = "connettori.change_webhook"
    riprova.ai = False


@register
class RiferimentoView(ModelView):
    model = RiferimentoEsterno
    slug = "riferimenti"
    list_display = ["sistema", "content_type", "object_id", "id_esterno", "creato"]
    list_filter = ["sistema", "content_type"]
    search_fields = ["id_esterno", "sistema"]
    form_layout = [("Collegamento", ["sistema", ("content_type", "object_id"), "id_esterno"])]
    readonly_fields = ["creato"]
    company_field = "azienda"
    api = True

    def get_form_class(self, request=None):
        """Il form con l'azienda già sul record: così il controllo del modello («Il record non esiste in questa
        azienda.») vale anche nel «Nuovo», nella API e per Ada, e i vincoli con l'azienda (un identificativo esterno per
        record, un record per identificativo) danno un errore nel form invece di un errore del database."""
        classe = super().get_form_class(request)
        azienda = getattr(request, "azienda", None)
        if azienda is None:
            return classe

        class Form(classe):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if self.instance.azienda_id is None:
                    self.instance.azienda = azienda
                if "sistema" in self.fields:          # solo i sistemi che adabox conosce, scritti come li scrive lui
                    vecchio = self.fields["sistema"]
                    self.fields["sistema"] = forms.ChoiceField(label=vecchio.label, choices=[("", "---------"), *CollegamentoEsterno.SISTEMI],
                                                               help_text="Il sistema esterno del record.")
                if "object_id" in self.fields:
                    self.fields["object_id"].help_text = AIUTO_RECORD
                if "id_esterno" in self.fields:
                    self.fields["id_esterno"].help_text = AIUTO_ID_ESTERNO

            def validate_unique(self):
                super().validate_unique()
                fuori = {f.name for f in self.instance._meta.concrete_fields if f.name not in self.fields} - {"azienda"}
                try:
                    self.instance.validate_constraints(exclude=fuori)
                except ValidationError as e:
                    self._update_errors(e)
        Form.__name__ = classe.__name__
        return Form


@register
class CollegamentoView(ModelView):
    """Il legame con un sistema esterno. Token e segreti si scrivono nel modulo, si salvano cifrati e non si mostrano più."""
    model = CollegamentoEsterno
    slug = "collegamenti"
    list_display = ["sistema", "modalita", "comanda", "attivo", "ultimo_giro", "ultimo_esito"]
    list_filter = ["sistema", "attivo"]
    form_class = CollegamentoForm
    form_layout = [("Collegamento", [("sistema", "modalita"), "comanda", ("aziende", "opportunita"), ("calendario", "ordini"), ("per_utente", "scrive_da_adabox"), "attivo"]),
                   ("Credenziali, solo per un collegamento vero", [("indirizzo", "database"), "client_id", ("nuovo_token", "nuovo_segreto")])]
    readonly_fields = ["ultimo_giro", "ultimo_esito"]
    company_field = "azienda"
    buttons = ["sincronizza", "verifica", "simula_nuovo", "simula_modifica"]

    def get_form_class(self, request=None):
        classe = super().get_form_class(request)
        azienda = getattr(request, "azienda", None)
        return type(classe.__name__, (classe,), {"azienda_id": getattr(azienda, "pk", None)}) if azienda is not None else classe

    def has_add_permission(self, request):
        azienda = getattr(request, "azienda", None)
        if azienda is not None and CollegamentoEsterno.objects.filter(azienda=azienda).count() >= len(CollegamentoEsterno.SISTEMI):
            return False                                   # uno per sistema
        return super().has_add_permission(request)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if testo := getattr(form, "esito_prova", ""):         # passando al vero: che cosa della prova si è tolto
            messages.info(request, testo)

    def get_buttons(self, request, obj):
        voci = super().get_buttons(request, obj)
        # le simulazioni scrivono sul sistema finto, e da lì i record arrivano solo quando comanda lui
        simula = obj.modalita == CollegamentoEsterno.PROVA and obj.comanda == CollegamentoEsterno.ESTERNO
        return voci if simula else [v for v in voci if not v[0].startswith("simula")]

    def _simula_si_puo(self, obj):
        if obj.modalita != CollegamentoEsterno.PROVA:
            raise NonRiuscito("Solo in prova.")
        if obj.comanda != CollegamentoEsterno.ESTERNO:
            raise NonRiuscito("Le simulazioni servono quando comanda il sistema esterno: quando comanda adabox, ciò che nasce sul "
                              "sistema finto non arriva qui.")

    def sincronizza(self, request, obj):
        if not apps.is_installed("contatti"):
            raise NonRiuscito("Serve il modulo Contatti.")
        if not obj.attivo:
            raise NonRiuscito("Il collegamento è spento.")
        if obj.comanda == CollegamentoEsterno.ESTERNO and obj.per_utente:
            account = obj.account.filter(utente__is_active=True).count()
            if not account:
                raise NonRiuscito("Nessun account collegato: con «ogni utente con la sua chiave» si legge con l'account di ognuno, "
                                  "che si collega in «I miei account esterni».")
            lavori.accoda("connettori.sincronia.giro", collegamento_id=obj.pk, azienda=obj.azienda, max_tentativi=3)
            return (f"Lettura accodata per {account} account collegat{'o' if account == 1 else 'i'}: ognuno vede l'esito in «I miei "
                    "account esterni».")
        if obj.comanda == CollegamentoEsterno.ESTERNO:
            lavori.accoda("connettori.sincronia.giro", collegamento_id=obj.pk, azienda=obj.azienda, max_tentativi=3)
            return "Lettura accodata: l'esito compare qui sotto."
        from contatti.models import Contatto
        persone = Contatto.objects.filter(azienda=obj.azienda, tipo=Contatto.PERSONA).exclude(email="")
        aziende = Contatto.objects.filter(azienda=obj.azienda, tipo=Contatto.AZIENDA) if obj.aziende else Contatto.objects.none()
        voci = list(aziende.values_list("pk", flat=True)) + list(persone.values_list("pk", flat=True))
        for pk in voci:
            lavori.accoda("connettori.sincronia.scrivi_fuori", collegamento_id=obj.pk, contatto_id=pk, azienda=obj.azienda, max_tentativi=5)
        testo = f"Scrittura accodata per {len(voci)} contatti"
        if obj.opportunita and sincronia.crm_attivo():
            from crm.models import Opportunita
            opportunita = list(Opportunita.objects.filter(azienda=obj.azienda).values_list("pk", flat=True))
            for pk in opportunita:
                lavori.accoda("connettori.sincronia.scrivi_opportunita", collegamento_id=obj.pk, opportunita_id=pk, azienda=obj.azienda,
                              max_tentativi=5)
            testo += f" e {len(opportunita)} opportunità"
        return testo + "."
    sincronizza.short_description = "Sincronizza ora"
    sincronizza.ai = False

    def verifica(self, request, obj):
        try:
            if obj.per_utente:                         # nessuna chiave del collegamento: si verifica l'indirizzo
                sistemi.verifica_indirizzo(obj)
                return (f"{obj.get_sistema_display()} risponde all'indirizzo. La chiave la prova ognuno quando collega il suo "
                        "account in «I miei account esterni».")
            sincronia.client(obj).verifica()
        except ErroreConnettore as e:
            raise NonRiuscito(str(e)) from e
        return f"{obj.get_sistema_display()} risponde: il collegamento funziona."
    verifica.short_description = "Verifica il collegamento"
    verifica.ai = False

    def simula_nuovo(self, request, obj):
        """Sul sistema finto: una persona nuova e, se il collegamento le comprende, la sua azienda e un'opportunità."""
        self._simula_si_puo(obj)
        nome = random.choice(NOMI_DI_PROVA)
        primo, _, secondo = nome.partition(" ")
        ditta = random.choice(DITTE_DI_PROVA)
        sistemi.prova_di(obj).simula_nuovo(obj, {
            "nome": primo, "cognome": secondo, "email": f"{primo}.{secondo}.{random.randint(100, 999)}@example.com".lower(),
            "telefono": f"+39 02 {random.randint(1000000, 9999999)}", "ditta": ditta, "dominio": f"{ditta.split()[0].lower()}.example.com",
            "titolo": f"Fornitura per {secondo}", "importo": random.randint(10, 90) * 100, "fase": random.randint(0, 4)})
        cosa = [f"la persona «{nome}»"] + ([f"l'azienda «{ditta}»"] if obj.aziende else []) + (["un'opportunità"] if obj.opportunita else [])
        return f"Sul sistema finto: {', '.join(cosa)}. Premi «Sincronizza ora»."
    simula_nuovo.short_description = "Simula un cliente nuovo"
    simula_nuovo.ai = False

    def simula_modifica(self, request, obj):
        ruolo = random.choice(["Responsabile acquisti", "Titolare", "Amministrazione"])
        self._simula_si_puo(obj)
        if not sistemi.prova_di(obj).simula_modifica(obj, ruolo):
            raise NonRiuscito("Nessun record da modificare.")
        return "Record modificato sul sistema finto: premi «Sincronizza ora»."
    simula_modifica.short_description = "Simula una modifica"
    simula_modifica.ai = False
