from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse

from core.viste import Inline, ModelView, azioni, register

from . import lavori, prenotazioni
from .ics import ics
from .models import Evento, OrarioAppuntamento, Prenotazione, TipoAppuntamento


@register
class EventoView(ModelView):
    model = Evento
    slug = "eventi"
    list_display = ["titolo", "inizio", "fine", "luogo", "organizzatore"]
    list_filter = ["organizzatore", "privato", "inizio"]
    search_fields = ["titolo", "luogo", "descrizione"]
    ordering = ["-inizio"]
    form_layout = [
        ("Evento", ["titolo", ("inizio", "fine"), ("tutto_il_giorno", "privato"), "luogo", "descrizione"]),
        ("Persone", ["organizzatore", "partecipanti", "contatti", "promemoria"]),
    ]
    readonly_fields = ["organizzatore"]                     # chi crea l'evento (o l'operatore di una prenotazione)
    company_field = "azienda"
    calendar_date = "inizio"
    calendar_end = "fine"                                   # un evento di più giorni compare in tutti i suoi giorni
    list_group_by = ["organizzatore", "inizio:mese"]
    graph = {"tipi": ["barre", "linee"], "misure": ["count"], "per": ["inizio:mese", "organizzatore"]}
    chatter = True
    tracked_fields = ["titolo", "inizio", "fine", "luogo"]
    buttons = ["scarica_ics", "invia_invito"]
    api = True
    ORARIO = ("inizio", "fine", "tutto_il_giorno")          # nell'evento di una prenotazione li decide la prenotazione
    AIUTO_ORARIO = ("È l'appuntamento di una prenotazione: l'orario si gestisce dalla prenotazione, non da qui. "
                    "Per un altro orario annullala con «Annulla e avvisa il cliente»: il cliente riceve il link per "
                    "prenotarne un altro.")

    def get_form_class(self, request=None):
        """Nell'evento di una prenotazione inizio, fine e «Tutto il giorno» sono bloccati: spostato da qui, la
        prenotazione restava all'orario di prima e quello nuovo non risultava occupato. Il browser non manda i campi
        bloccati; se arrivano diversi (dalla API, da Ada) è un errore, non un cambio ignorato in silenzio."""
        base = super().get_form_class(request)
        campi, aiuto = self.ORARIO, self.AIUTO_ORARIO

        class OrarioDellaPrenotazione(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                prenotato = prenotazioni.di_evento(self.instance) is not None
                self.orario_bloccato = [n for n in campi if n in self.fields] if prenotato else []
                for nome in self.orario_bloccato:
                    self.fields[nome].disabled = True
                    self.fields[nome].help_text = aiuto

            def clean(self):
                dati = super().clean()
                for nome in self.orario_bloccato:
                    chiave = self.add_prefix(nome)
                    if chiave not in self.data:
                        continue
                    campo = self.fields[nome]
                    try:
                        valore = campo.to_python(campo.widget.value_from_datadict(self.data, self.files, chiave))
                    except ValidationError:
                        valore = None
                    if valore != getattr(self.instance, nome):
                        self.add_error(nome, aiuto)
                return dati
        return OrarioDellaPrenotazione

    def motivo_non_eliminabile(self, request, obj):
        """L'evento di una prenotazione confermata non si elimina: la prenotazione resterebbe «Confermata» senza
        evento, con il promemoria al cliente, e il suo orario tornerebbe prenotabile da un altro cliente."""
        p = prenotazioni.di_evento(obj)
        if p is None:
            return None
        return (f"Questo evento è l'appuntamento «{p.tipo.nome}» prenotato da {p.nome}: non si elimina dal Calendario. "
                "Per toglierlo annulla la prenotazione, in Prenotazioni, con «Annulla e avvisa il cliente».")

    def _suo(self, request, obj):
        """Un evento lo cambiano e lo eliminano chi l'organizza, i partecipanti e il livello «Responsabile» (chi
        prepara i tipi di appuntamento), non i colleghi che lo vedono soltanto."""
        u = request.user
        return (obj is None or u.is_superuser or u.has_perm("calendario.change_tipoappuntamento")
                or obj.organizzatore_id == u.pk or obj.partecipanti.filter(pk=u.pk).exists())

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and self._suo(request, obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and self._suo(request, obj)

    def get_buttons(self, request, obj):
        """«Invia di nuovo l'invito» solo per chi può cambiare l'evento."""
        bottoni = super().get_buttons(request, obj)
        return bottoni if self._suo(request, obj) else [(n, e) for n, e in bottoni if n != "invia_invito"]

    def get_queryset(self, request):
        """Gli eventi privati li vedono solo organizzatore e partecipanti."""
        qs = super().get_queryset(request)
        user = request.user
        if user.is_superuser:
            return qs
        visibili = qs.filter(Q(privato=False) | Q(organizzatore=user) | Q(partecipanti=user)).values("pk")
        return qs.filter(pk__in=visibili)

    def save_model(self, request, obj, form, change):
        """Nuovo, l'evento manda l'invito ai partecipanti; cambiato, avvisa chi serve (lavori.avvisa_cambi)."""
        if not change and obj.organizzatore_id is None:
            obj.organizzatore = request.user
        prima = lavori.prima_del_cambio(obj) if change else None
        if prima and prima["orario"] and prima["orario"][0] != obj.inizio:
            obj.promemoria_inviato = False                      # spostato: il promemoria riparte
        super().save_model(request, obj, form, change)
        if change:
            lavori.avvisa_cambi(obj, prima)
        else:
            lavori.accoda_inviti(obj)

    def scarica_ics(self, request, obj):
        risposta = HttpResponse(ics(obj), content_type="text/calendar; charset=utf-8")
        risposta["Content-Disposition"] = f'attachment; filename="evento-{obj.pk}.ics"'
        return risposta
    scarica_ics.short_description = "Scarica .ics"
    scarica_ics.ai = False
    scarica_ics.permission = "view"

    def invia_invito(self, request, obj):
        """L'invito di nuovo a tutti i partecipanti, con la SEQUENCE più alta: i calendari prendono i dati di adesso."""
        n = lavori.invitati(obj).count()
        if not n:
            raise azioni.NonRiuscito("Nessun invito inviato: l'evento non ha partecipanti con un'email. "
                                     "Aggiungili in «Partecipanti» con «Modifica».")
        obj.sequenza += 1
        Evento.objects.filter(pk=obj.pk).update(sequenza=obj.sequenza)
        lavori.accoda_inviti(obj)
        return f"Invito inviato a {n} partecipant{'e' if n == 1 else 'i'}."
    invia_invito.short_description = "Invia di nuovo l'invito"
    invia_invito.rischio = "irreversibile"


@register
class TipoAppuntamentoView(ModelView):
    """I tipi di appuntamento prenotabili online: durata, operatori, orari della settimana."""
    model = TipoAppuntamento
    slug = "tipi-appuntamento"
    company_field = "azienda"
    list_display = ["nome", "codice", "durata", "attivo"]
    list_filter = ["attivo"]
    search_fields = ["nome", "codice"]
    form_layout = [("Appuntamento", [("nome", "codice"), ("durata", "pausa"), "luogo", "descrizione"]),
                   ("Prenotazione", ["operatori", ("preavviso", "giorni_avanti"), ("promemoria", "crea_opportunita"), "attivo"])]
    inlines = [Inline(OrarioAppuntamento, "tipo", ["giorno", "dalle", "alle"], titolo="Orari", extra=0)]
    buttons = ["apri_pagina"]

    def apri_pagina(self, request, obj):
        return redirect(reverse("calendario:prenota", args=[obj.codice]))
    apri_pagina.short_description = "Apri la pagina di prenotazione"
    apri_pagina.ai = False
    apri_pagina.permission = "view"


@register
class PrenotazioneView(ModelView):
    """Le prenotazioni arrivate dalla pagina pubblica."""
    model = Prenotazione
    slug = "prenotazioni"
    company_field = "azienda"
    list_display = ["inizio", "tipo", "nome", "email", "operatore", "stato"]
    list_filter = ["stato", "tipo", "operatore", "inizio"]
    search_fields = ["nome", "email", "societa", "telefono"]
    form_layout = [("Prenotazione", [("tipo", "stato"), ("inizio", "fine"), "operatore", "evento"]),
                   ("Cliente", [("nome", "email"), ("telefono", "societa"), "contatto", "note"])]
    readonly_fields = ["tipo", "stato", "inizio", "fine", "evento", "nome", "email", "contatto"]
    calendar_date = "inizio"
    list_group_by = ["tipo", "operatore", "inizio:mese"]
    graph = {"tipi": ["barre", "linee"], "misure": ["count"], "per": ["inizio:mese", "tipo", "operatore"]}
    chatter = True
    buttons = ["annulla"]

    def has_add_permission(self, request):
        """Le prenotazioni nascono solo dalla pagina pubblica, che sceglie un orario libero, crea l'evento e manda la
        conferma al cliente: qui il form non ha l'orario, e nemmeno la API e Ada le creano."""
        return False

    def get_form_class(self, request=None):
        """«Operatore» non resta vuoto: senza, l'appuntamento non occuperebbe il calendario di nessuno. Il nuovo
        operatore deve essere libero nell'orario della prenotazione."""
        base = super().get_form_class(request)

        class ConOperatore(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if "operatore" in self.fields:
                    self.fields["operatore"].required = True

            def clean_operatore(self):
                nuovo, p = self.cleaned_data.get("operatore"), self.instance
                if (nuovo is not None and p.pk and nuovo.pk != p.operatore_id and p.stato == Prenotazione.CONFERMATA
                        and not prenotazioni.libero(nuovo, p)):
                    raise ValidationError(f"{nuovo.get_full_name() or nuovo.username} ha già un impegno in calendario "
                                          "in quell'orario: scegli un altro operatore.")
                return nuovo
        return ConOperatore

    def motivo_non_eliminabile(self, request, obj):
        """Una prenotazione confermata non si elimina: il cliente non saprebbe nulla e l'appuntamento resterebbe."""
        if obj.stato != Prenotazione.CONFERMATA:
            return None
        return ("Una prenotazione confermata non si elimina: prima annullala con «Annulla e avvisa il cliente», che "
                "toglie l'evento dal calendario e avvisa il cliente e l'operatore.")

    def save_model(self, request, obj, form, change):
        """Il cambio di «Operatore» arriva all'evento (prenotazioni.allinea_evento): il nuovo operatore riceve
        l'invito, quello di prima la cancellazione; il cliente non è avvisato."""
        with transaction.atomic():
            super().save_model(request, obj, form, change)
            prenotazioni.allinea_evento(obj)

    def get_buttons(self, request, obj):
        return super().get_buttons(request, obj) if obj and obj.stato == Prenotazione.CONFERMATA else []

    def annulla(self, request, obj):
        prenotazioni.annulla(obj, da_cliente=False, motivo=azioni.testo(request))
        return "Prenotazione annullata: il cliente riceve l'avviso."
    annulla.short_description = "Annulla e avvisa il cliente"
    annulla.rischio = "irreversibile"
    annulla.chiede_testo = "Motivo, che il cliente legge nell'email (facoltativo)"   # e la finestra chiede conferma
