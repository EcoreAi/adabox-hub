from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse

from core.colori import sicuro
from core.viste import Inline, ModelView, register, schede

from . import avvisi, contratti, flusso, presenze
from .models import Assenza, Dipendente, Posizione, Reparto, Timbratura, TipoAssenza, ContrattoLavoro, VoceRetributiva, DocumentoDipendente, RichiestaModifica, AssegnazioneTurno, TurnoLavoro


@register
class RepartoView(ModelView):
    model = Reparto
    slug = "reparti"
    list_display = ["nome", "responsabile"]
    search_fields = ["nome"]
    form_layout = [("Reparto", [("nome", "responsabile")])]
    company_field = "azienda"


@register
class PosizioneView(ModelView):
    """L'anagrafica delle posizioni: quante persone servono in ogni ruolo e quante ce ne sono."""
    model = Posizione
    slug = "posizioni"
    list_display = ["nome", "reparto", "organico", "occupati", "scoperti", "attiva"]
    list_filter = ["reparto", "attiva"]
    search_fields = ["nome", "descrizione"]
    form_layout = [("Posizione", [("nome", "reparto"), ("organico", "attiva"), "descrizione"])]
    company_field = "azienda"
    list_group_by = ["reparto"]
    api = True
    ai_descrizione = "Le posizioni dell'organico (ruoli) per reparto, con le persone previste e quelle in servizio."

    def col_occupati(self, obj):
        return obj.occupati()
    col_occupati.short_description = "In servizio"

    def col_scoperti(self, obj):
        mancano = obj.organico - obj.occupati()
        return mancano if mancano > 0 else "—"
    col_scoperti.short_description = "Da coprire"


@register
class TimbraturaView(ModelView):
    """Le timbrature: chi corregge a mano lascia nome e motivo, e nei messaggi della timbratura resta che cosa c'era
    prima; chi ne elimina una lascia una riga nei messaggi della scheda del dipendente (avvisi.timbratura_eliminata)."""
    model = Timbratura
    slug = "timbrature"
    list_display = ["il", "dipendente", "verso", "fonte", "inserita_da", "nota"]
    list_filter = ["dipendente", "verso", "fonte", "il"]
    search_fields = ["dipendente__nome", "dipendente__cognome", "nota"]
    form_layout = [("Timbratura", [("dipendente", "verso"), "il", "nota"])]
    readonly_fields = ["fonte", "inserita_da"]
    company_field = "azienda"
    list_group_by = ["dipendente", "il:giorno"]
    chatter = True
    tracked_fields = ["dipendente", "verso", "il", "fonte", "inserita_da", "nota"]
    ai_descrizione = "Le timbrature di entrata e uscita dei dipendenti, dal chiosco, dal web o corrette a mano."

    def get_form_class(self, request=None):
        base = super().get_form_class(request)

        class Form(base):
            def clean(self):
                dati = super().clean()
                if not (dati.get("nota") or "").strip():
                    self.add_error("nota", "Scrivi il motivo della correzione.")
                return dati
        return Form

    def has_add_permission(self, request):
        """Inserire a mano è correggere le presenze: solo chi corregge le timbrature. Il tablet del chiosco ha
        add_timbratura per timbrare con badge o PIN, non per scrivere timbrature di altri a qualunque ora."""
        return super().has_add_permission(request) and request.user.has_perm("personale.change_timbratura")

    def save_model(self, request, obj, form, change):
        obj.fonte, obj.inserita_da = "manuale", request.user
        super().save_model(request, obj, form, change)


@register
class TipoAssenzaView(ModelView):
    model = TipoAssenza
    slug = "tipi"
    list_display = ["nome", "unita", "saldo", "lavoro", "attivo"]
    form_layout = [("Tipo di assenza", [("nome", "unita"), ("saldo", "lavoro"), ("colore", "ordine"), "attivo"])]


@register
class DipendenteView(ModelView):
    model = Dipendente
    slug = "dipendenti"
    import_key = "codice_fiscale"
    list_display = ["__str__", "reparto", "ruolo", "responsabile", "tipo_contratto", "attivo"]
    list_filter = ["reparto", "tipo_contratto", "attivo"]
    search_fields = ["nome", "cognome", "codice_fiscale", "email", "ruolo"]
    form_layout = [
        ("Anagrafica", [("nome", "cognome"), ("codice_fiscale", "utente"), ("email", "telefono")]),
        ("Chiosco", ["badge"]),
        ("Lavoro", [("reparto", "posizione"), ("ruolo", "responsabile"), ("tipo_contratto", "ore_settimanali"),
                    "giorni_lavorati", ("data_assunzione", "data_cessazione"), ("giorni_ferie_annui", "ore_permesso_annue"),
                    "attivo"]),
        ("Altro", ["@proprieta"]),
    ]
    company_field = "azienda"
    list_group_by = ["reparto", "tipo_contratto", "responsabile"]
    kanban_group = "reparto"
    kanban_fields = ["ruolo", "responsabile"]
    kanban_ricco = True
    chatter = True
    tracked_fields = ["reparto", "posizione", "ruolo", "responsabile", "tipo_contratto", "data_cessazione"]
    api = True


    def get_form_class(self, request=None):
        base = super().get_form_class(request)

        class Form(base):
            def clean_badge(self):
                """Il badge è unico tra i dipendenti dell'azienda, anche quelli non più attivi, e non è il PIN di un
                collega attivo: al chiosco riconosce una persona sola."""
                badge = self.cleaned_data.get("badge") or ""
                azienda_id = self.instance.azienda_id or getattr(getattr(request, "azienda", None), "pk", None)
                if not badge or azienda_id is None:
                    return badge
                altri = Dipendente.objects.filter(azienda_id=azienda_id).exclude(pk=self.instance.pk)
                gia = altri.filter(badge=badge).first()
                if gia is not None:
                    raise ValidationError(f"Questo badge è già nella scheda di {gia}"
                                          + ("." if gia.attivo else " (non attiva): toglilo prima da lì."))
                if badge.isdigit() and altri.filter(attivo=True, pin_impronta=presenze.impronta_pin(badge)).exists():
                    raise ValidationError("Questo codice è il PIN di un collega: scegli un altro badge.")
                return badge
        return Form

    def save_model(self, request, obj, form, change):
        """Riattivando una scheda, un PIN che nel frattempo è di un collega attivo si toglie: al chiosco ogni PIN
        riconosce una persona sola."""
        tolto = False
        if change and obj.attivo and obj.pin_impronta:
            prima = Dipendente.objects.filter(pk=obj.pk).values_list("attivo", flat=True).first()
            if prima is False and Dipendente.objects.filter(azienda_id=obj.azienda_id, attivo=True,
                                                            pin_impronta=obj.pin_impronta).exclude(pk=obj.pk).exists():
                obj.pin_impronta, tolto = "", True
        super().save_model(request, obj, form, change)
        if tolto:
            messages.warning(request, f"Il PIN di {obj} è già usato da un collega attivo ed è stato tolto: impostane "
                                      "uno nuovo con «Imposta il PIN».", fail_silently=True)

    def has_delete_permission(self, request, obj=None):
        """Una scheda con assenze, timbrature, turni, contratti, documenti o richieste di modifica non si elimina (li
        porterebbe via con sé): si disattiva. Lo dice l'avviso nel dettaglio (personale/_non_si_elimina.html)."""
        return super().has_delete_permission(request, obj) and (obj is None or not obj.ha_dati())

    def kanban_queryset(self, qs):
        return qs.select_related("utente", "reparto")

    def kanban_scheda(self, request, obj):
        esito = (*schede.FATTO, "Attivo") if obj.attivo else (*schede.FERMO, "Non attivo")
        return schede.scheda(esito, sottotitolo=obj.ruolo, righe=[obj.email] if obj.email else None,
                             etichette=[(obj.get_tipo_contratto_display(), "indaco")], persona=schede.persona(obj.utente))

    def col___str__(self, obj):
        return str(obj)
    col___str__.short_description = "Dipendente"


@register
class AssenzaView(ModelView):
    model = Assenza
    slug = "assenze"
    list_display = ["dipendente", "tipo", "dal", "al", "durata", "stato"]
    list_filter = ["stato", "tipo", "dipendente", "dal"]
    search_fields = ["dipendente__nome", "dipendente__cognome", "motivo"]
    form_layout = [("Assenza", ["dipendente", "tipo", ("dal", "al"), "ore", "motivo"])]
    readonly_fields = ["stato", "decisa_da", "decisa_il", "nota_decisione"]
    company_field = "azienda"
    list_group_by = ["stato", "tipo", "dipendente", "dal:mese"]
    calendar_date, calendar_end = "dal", "al"            # in tutti i giorni dell'assenza
    calendar_color = "stato"
    kanban_group = "stato"
    kanban_fields = ["tipo", "dal", "al"]
    kanban_ricco = True
    kanban_colori = {"richiesta": "azzurro", "approvata": "verde", "rifiutata": "grigio", "annullata": "grigio"}
    chatter = True
    tracked_fields = ["stato", "dal", "al", "tipo"]
    buttons = ["approva", "rifiuta", "annulla"]
    actions = ["approva_selezionate"]


    def kanban_queryset(self, qs):
        return qs.select_related("dipendente", "tipo")

    def kanban_scheda(self, request, obj):
        esito = {Assenza.RICHIESTA: ("arancio", "icon-info", "Da approvare"), Assenza.APPROVATA: (*schede.FATTO, "Approvata"),
                 Assenza.RIFIUTATA: (*schede.FERMO, "Rifiutata"), Assenza.ANNULLATA: (*schede.FERMO, "Annullata")}[obj.stato]
        periodo = f"Dal {obj.dal:%d/%m/%Y} al {obj.al:%d/%m/%Y}" if obj.dal != obj.al else f"Il {obj.dal:%d/%m/%Y}"
        return schede.scheda(esito, sottotitolo=str(obj.dipendente), righe=[periodo], etichette=[(obj.tipo.nome, sicuro(obj.tipo.colore))])

    def col_durata(self, obj):
        q = obj.quantita
        return f"{q:g} {'ore' if obj.tipo.unita == 'ore' else 'gg'}"
    col_durata.short_description = "Durata"

    def get_queryset(self, request):
        """L'ufficio del personale vede tutto; gli altri le proprie assenze e quelle dei collaboratori."""
        qs = super().get_queryset(request).select_related("dipendente", "tipo")
        if flusso.gestore(request.user):
            return qs
        u = request.user
        return qs.filter(Q(dipendente__utente=u) | Q(dipendente__responsabile__utente=u)
                         | Q(dipendente__reparto__responsabile__utente=u))

    def _mio(self, request):
        """La scheda di dipendente attiva collegata all'utente, nell'azienda in cui lavora."""
        azienda = getattr(request, "azienda", None)
        if azienda is None:
            return None
        return Dipendente.objects.filter(utente=request.user, attivo=True, azienda=azienda).first()

    def has_add_permission(self, request):
        """Chi non gestisce il personale registra assenze solo per sé: serve la sua scheda di dipendente."""
        return super().has_add_permission(request) and (flusso.gestore(request.user) or self._mio(request) is not None)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.stato == Assenza.RICHIESTA)

    def has_delete_permission(self, request, obj=None):
        """Un'assenza approvata (anche già goduta) non si elimina: si annulla, e la richiesta con i suoi messaggi
        resta."""
        return super().has_delete_permission(request, obj) and (obj is None or obj.stato != Assenza.APPROVATA)

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None or flusso.gestore(request.user):
            return base
        mio = self._mio(request)

        class Form(base):            # in «Dipendente» c'è solo il proprio (o, correggendo, quello della richiesta)
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                campo = self.fields.get("dipendente")
                if campo is None:
                    return
                pk = self.instance.dipendente_id if self.instance.pk else getattr(mio, "pk", None)
                campo.queryset = Dipendente.objects.filter(pk=pk) if pk else Dipendente.objects.none()
                campo.empty_label, campo.initial = None, pk
        return Form

    def save_model(self, request, obj, form, change):
        if not change and not flusso.gestore(request.user):
            mio = self._mio(request)
            if mio is None or obj.dipendente_id != mio.pk:          # anche da Ada, dalla API o da un'importazione
                raise PermissionDenied
        super().save_model(request, obj, form, change)
        if not change:
            flusso.richiesta_inviata(obj, request.user)

    def get_buttons(self, request, obj):
        nomi = set()
        if obj.stato == Assenza.RICHIESTA and flusso.puo_decidere(request.user, obj):
            nomi |= {"approva", "rifiuta"}
        if flusso.puo_annullare(request.user, obj):
            nomi.add("annulla")
        return [(n, e) for n, e in super().get_buttons(request, obj) if n in nomi]

    def _decidi(self, request, obj, approvata):
        try:
            flusso.decidi(obj, request.user, approvata, request.POST.get("nota", ""))
        except ValidationError as e:
            messages.error(request, " ".join(e.messages))
            return redirect(self.url("dettaglio", pk=obj.pk))
        return f"{obj} {'approvata' if approvata else 'rifiutata'}."

    def approva(self, request, obj):
        return self._decidi(request, obj, True)
    approva.short_description = "Approva"
    approva.permission = "view"                          # decide flusso.puo_decidere (livello e responsabile)

    def rifiuta(self, request, obj):
        return self._decidi(request, obj, False)
    rifiuta.short_description = "Rifiuta"
    rifiuta.permission = "view"

    def annulla(self, request, obj):
        try:
            flusso.annulla(obj, request.user)
        except (ValidationError, PermissionDenied) as e:
            messages.error(request, " ".join(getattr(e, "messages", ["Non puoi annullarla."])))
            return redirect(self.url("dettaglio", pk=obj.pk))
        return f"{obj} annullata."
    annulla.short_description = "Annulla"
    annulla.permission = "view"

    def get_actions(self, request):
        azioni = super().get_actions(request)
        return azioni if flusso.decide(request.user) else [(n, e) for n, e in azioni if n != "approva_selezionate"]

    def approva_selezionate(self, request, queryset):
        n = 0
        for a in queryset.filter(stato=Assenza.RICHIESTA).select_related("dipendente"):
            if flusso.puo_decidere(request.user, a):
                flusso.decidi(a, request.user, True)
                n += 1
        return f"Richieste approvate: {n}."
    approva_selezionate.short_description = "Approva"
    approva_selezionate.permission = "view"


@register
class ContrattoLavoroView(ModelView):
    """I contratti dei dipendenti: storico, condizioni, retribuzione. Quello in vigore aggiorna orario e ferie."""
    model = ContrattoLavoro
    slug = "contratti"
    gantt_inizio, gantt_fine, gantt_colore = "dal", "al", "tipo"
    company_field = "azienda"
    list_display = ["dipendente", "tipo", "ccnl", "livello", "dal", "al", "ore_settimanali"]
    list_filter = ["tipo", "dipendente"]
    search_fields = ["dipendente__nome", "dipendente__cognome", "ccnl", "livello", "mansione"]
    form_layout = [("Contratto", [("dipendente", "tipo"), ("dal", "al"), ("ccnl", "livello"), "mansione"]),
                   ("Orario e ferie", [("ore_settimanali", "giorni_ferie_annui"), "ore_permesso_annue"]),
                   ("Retribuzione", [("retribuzione_annua", "mensilita"), "note"])]
    inlines = [Inline(VoceRetributiva, "contratto", ["nome", "importo", "tipo"], titolo="Voci retributive", extra=0)]
    chatter = True                # l'avviso del contratto finito senza un contratto dopo (contratti.giro)
    api = False                   # dati riservati: niente API
    ai_descrizione = "I contratti di lavoro dei dipendenti, dati riservati alle risorse umane."

    def get_form_class(self, request=None):
        """Un contratto nuovo parte con tipo, orario, ferie e permessi della scheda del dipendente: da «Nuovo
        contratto» della scheda sono già scritti; lasciati vuoti, si prendono dalla scheda. Così salvarlo senza
        toccarli non cambia saldo e presenze."""
        base = super().get_form_class(request)

        class Form(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if self.instance.pk:
                    return
                for campo in contratti.CAMPI:
                    if campo in self.fields:
                        self.fields[campo].required = False
                        if campo != "tipo":
                            self.fields[campo].help_text = "vuoto: come nella scheda del dipendente"
                if "tipo" in self.fields:
                    self.fields["tipo"].choices = [("", "Come nella scheda del dipendente"), *Dipendente.CONTRATTI]
                dati_del_link = kwargs.get("initial") or {}             # es. ?dipendente=… da «Nuovo contratto»
                scheda = self._scheda(self.initial.get("dipendente"))
                for campo, nella_scheda in contratti.CAMPI.items():
                    if campo not in dati_del_link:
                        self.initial[campo] = getattr(scheda, nella_scheda) if scheda is not None else None

            def _scheda(self, pk):
                campo = self.fields.get("dipendente")
                if campo is None or not str(pk or "").isdigit():
                    return None
                return campo.queryset.filter(pk=pk).first()

            def clean(self):
                dati = super().clean()
                scheda = dati.get("dipendente") if not self.instance.pk else None
                if scheda is not None:
                    for campo, nella_scheda in contratti.CAMPI.items():
                        if campo in self.fields and dati.get(campo) in (None, ""):
                            dati[campo] = getattr(scheda, nella_scheda)
                return dati
        return Form


def _al_profilo_se_suo(request, modello, pk):
    """Il dipendente avvisato di un suo documento o dell'esito della sua richiesta non ha l'elenco di quei record: il
    link «Apri» della notifica o dell'email lo porta a «Il mio profilo», dove li trova. Solo per i record suoi."""
    if modello.objects.filter(pk=pk, dipendente__utente_id=request.user.pk).exists():
        return reverse("personale:profilo")
    return None


@register
class DocumentoDipendenteView(ModelView):
    """Cedolini e documenti riservati: li carica l'ufficio, il dipendente li vede nel suo profilo."""
    model = DocumentoDipendente
    slug = "documenti"
    company_field = "azienda"
    list_display = ["dipendente", "tipo", "titolo", "periodo", "pubblicato_il", "letto_il"]
    list_filter = ["tipo", "dipendente"]
    search_fields = ["titolo", "dipendente__nome", "dipendente__cognome"]
    form_layout = [("Documento", [("dipendente", "tipo"), ("titolo", "periodo"), "file"])]
    chatter = True
    api = False
    ai_descrizione = "I documenti riservati dei dipendenti (cedolini, CU): solo i dati, mai i file."

    def url_altrove(self, request, pk):
        return _al_profilo_se_suo(request, DocumentoDipendente, pk)

    def save_model(self, request, obj, form, change):
        """Un documento nuovo: il dipendente (se la scheda ha un utente attivo) lo segue e riceve un messaggio."""
        super().save_model(request, obj, form, change)
        if not change:
            avvisi.documento_nuovo(obj, request.user)


@register
class RichiestaModificaView(ModelView):
    """Le richieste dei dipendenti di correggere i loro dati: approva o rifiuta dalla scheda."""
    model = RichiestaModifica
    slug = "richieste"
    company_field = "azienda"
    list_display = ["creata", "dipendente", "email", "telefono", "stato"]
    list_filter = ["stato"]
    readonly_fields = ["dipendente", "email", "telefono", "altro", "stato", "decisa_da", "decisa_il", "creata"]
    form_layout = [("Richiesta", [("dipendente", "creata"), ("email", "telefono"), "altro", ("stato", "decisa_da")])]
    chatter = True                # la richiesta e la decisione arrivano nei messaggi (personale.avvisi)
    api = False
    ai_descrizione = "Le richieste dei dipendenti di modificare i propri dati anagrafici."

    def url_altrove(self, request, pk):
        return _al_profilo_se_suo(request, RichiestaModifica, pk)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False if obj is not None else super().has_change_permission(request, obj)


@register
class TurnoView(ModelView):
    model = TurnoLavoro
    slug = "tipi-turno"
    company_field = "azienda"
    list_display = ["nome", "inizio", "fine", "pausa_minuti", "attivo"]
    form_layout = [("Turno", [("nome", "colore"), ("inizio", "fine"), ("pausa_minuti", "attivo")])]
    ai_descrizione = "I turni di lavoro tipo con orario e pausa."


@register
class AssegnazioneTurnoView(ModelView):
    model = AssegnazioneTurno
    slug = "turni-assegnati"
    company_field = "azienda"
    list_display = ["data", "dipendente", "turno", "nota"]
    list_filter = ["turno", "dipendente"]
    calendar_date = "data"
    form_layout = [("Turno", [("dipendente", "data"), ("turno", "nota")])]
    ai_descrizione = "I turni assegnati ai dipendenti giorno per giorno."
