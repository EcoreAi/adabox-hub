from django.apps import apps
from django.core.exceptions import ValidationError

from core.viste import Inline, ModelView, register, schede
from core.viste.azioni import da_completare

from . import operazioni
from .models import Consegna, Magazzino, Movimento, Ricevimento, RigaConsegna, RigaRicevimento, Ubicazione
from .models import Collo, ControlloQualita, ModelloImballo, TappaViaggio, Viaggio, CostoAccessorio, Inventario, NonConformita, PuntoControllo, Lotto, Reso, RigaReso, ScortaMagazzino


@register
class MagazzinoView(ModelView):
    model = Magazzino
    slug = "magazzini"
    import_key = "nome"
    list_display = ["nome", "indirizzo", "predefinito"]
    form_layout = [("Magazzino", ["nome", "indirizzo", "predefinito"])]
    company_field = "azienda"


@register
class UbicazioneView(ModelView):
    """Zone, scaffali e celle dei magazzini, una dentro l'altra."""
    model = Ubicazione
    slug = "ubicazioni"
    list_display = ["codice", "nome", "magazzino", "padre", "predefinita", "attiva"]
    list_filter = ["magazzino", "attiva"]
    search_fields = ["codice", "nome"]
    form_layout = [("Ubicazione", [("magazzino", "padre"), ("codice", "nome"), ("predefinita", "attiva")])]
    company_field = "azienda"
    list_group_by = ["magazzino"]
    ai_descrizione = "Le ubicazioni dei magazzini (zone, scaffali, celle), ad albero, con la merce che contengono."


@register
class LottoView(ModelView):
    """Lotti e numeri di serie: nascono dai ricevimenti; la scheda mostra da chi è arrivato e a chi è andato."""
    model = Lotto
    slug = "lotti"
    list_display = ["codice", "prodotto", "scadenza", "giacenza", "seriale"]
    list_filter = ["prodotto", "seriale", "scadenza"]
    search_fields = ["codice", "prodotto__nome", "prodotto__codice", "note"]
    form_layout = [("Lotto", [("prodotto", "codice"), "scadenza", "note"])]
    company_field = "azienda"
    list_group_by = ["prodotto", "scadenza:mese"]
    ai_descrizione = "Lotti e numeri di serie dei beni, con scadenza, giacenza e tracciabilità verso fornitori e clienti."
    chatter = True                # richiami, non conformità e reclami restano sul lotto
    tracked_fields = ["scadenza"]

    def col_giacenza(self, obj):
        from .lotti import saldo
        return f"{saldo(obj):g}"
    col_giacenza.short_description = "Giacenza"


@register
class MovimentoView(ModelView):
    """Movimenti: nascono da consegne e ricevimenti; a mano solo le rettifiche (inventario, scarti)."""
    model = Movimento
    slug = "movimenti"
    list_display = ["data", "prodotto", "lotto", "magazzino", "ubicazione", "tipo", "quantita", "costo_unitario", "valore_movimento", "causale"]
    list_filter = ["tipo", "magazzino", "ubicazione", "prodotto", "lotto", "data"]
    search_fields = ["prodotto__nome", "prodotto__codice", "causale", "lotto__codice"]
    form_layout = [("Rettifica", [("prodotto", "magazzino"), ("ubicazione", "lotto"), ("quantita", "costo_unitario"), "causale"])]
    company_field = "azienda"
    list_group_by = ["prodotto", "tipo", "magazzino", "data:mese"]
    list_sum = ["quantita", "valore"]
    api = True

    def has_change_permission(self, request, obj=None):
        return False                                   # i movimenti non si correggono: si rettifica

    def has_delete_permission(self, request, obj=None):
        return False

    def col_valore_movimento(self, obj):
        return "—" if obj.valore is None else f"{obj.valore:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    col_valore_movimento.short_description = "Valore (€)"

    def save_model(self, request, obj, form, change):
        obj.tipo, obj.utente = Movimento.RETTIFICA, request.user
        super().save_model(request, obj, form, change)


def _bottone(request, funzione, obj, messaggio):
    try:
        funzione(obj, request.user)
    except ValidationError as e:
        return " ".join(e.messages)
    return messaggio(obj)


def _leggi(obj, tipo):
    if obj.stato not in obj.APERTI:
        return "Il documento non è più da evadere."
    titolo = f"Ricevimento da {obj.fornitore}" if tipo == "ricevimento" else f"Consegna a {obj.cliente}"
    return da_completare(f"I codici si leggono dalla pagina «{titolo}», con il telefono o un lettore: il documento "
                         "resta com'è.", "magazzino:lettura_documento", tipo=tipo, pk=obj.pk)


@register
class ConsegnaView(ModelView):
    model = Consegna
    slug = "consegne"
    list_display = ["documento", "cliente", "data", "riferimento", "stato"]
    list_filter = ["stato", "cliente", "magazzino", "data"]
    search_fields = ["numero", "riferimento", "cliente__nome"]
    form_layout = [("Consegna", [("cliente", "magazzino"), "destinazione", ("data", "riferimento"), ("causale_trasporto", "trasporto_a_cura"),
                                 ("vettore", "colli"), ("peso", "aspetto_beni"), "note"])]
    readonly_fields = ["numero", "stato"]
    company_field = "azienda"
    inlines = [Inline(RigaConsegna, "consegna", ["prodotto", "descrizione", "quantita", "ubicazione", "lotti"], titolo="Merce"),
               Inline(Collo, "consegna", ["numero", "imballo", "peso", "tracciamento"], titolo="Colli", extra=0)]
    kanban_group = "stato"
    kanban_fields = ["cliente", "data", "riferimento"]
    kanban_ricco = True
    kanban_colori = {"bozza": "azzurro", "pronto": "viola", "fatto": "verde", "annullato": "grigio"}
    chatter = True
    tracked_fields = ["stato"]
    buttons = ["preleva", "leggi_codici", "pronta", "spedisci", "annulla", "storna", "reso"]
    actions = ["fattura_differita"]
    reports = [{"nome": "DDT", "template": "magazzino/report/ddt.html", "colonne": [("codice", "Codice articolo"), ("um", "Unità di misura")]}]
    api = True


    def formsets(self, request, obj, data=None, files=None):
        """I colli sono facoltativi: chi salva la consegna senza mandarli (API, importazioni, Ada) li lascia come sono."""
        tutti = super().formsets(request, obj, data, files)
        return tutti if data is None else [(i, fs) for i, fs in tutti if f"{fs.prefix}-TOTAL_FORMS" in data]

    def kanban_queryset(self, qs):
        return qs.select_related("cliente")

    def kanban_scheda(self, request, obj):
        esito = {"fatto": (*schede.FATTO, "Spedita"), "annullato": (*schede.FERMO, "Annullata"),
                 "pronto": ("viola", "icon-check", "Pronta")}.get(obj.stato) or ("azzurro", "icon-calendar", "Da spedire")
        return schede.scheda(esito, sottotitolo=obj.cliente.nome, righe=[r for r in (f"Del {obj.data:%d/%m/%Y}", obj.riferimento) if r])

    def col_documento(self, obj):
        return str(obj)
    col_documento.short_description = "Documento"

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.stato in Consegna.APERTI)

    def get_buttons(self, request, obj):
        tutti = super().get_buttons(request, obj)
        if obj.stato == Consegna.FATTO:
            return [b for b in tutti if b[0] in ("storna", "preleva", "reso")]
        if obj.stato == Consegna.ANNULLATO:
            return []
        return [b for b in tutti if b[0] not in ("storna", "reso") and not (b[0] == "pronta" and obj.stato == Consegna.PRONTO)]

    def get_actions(self, request):
        azioni = super().get_actions(request)
        return azioni if apps.is_installed("fatturazione") and request.user.has_perm("fatturazione.add_fattura") else [
            (n, e) for n, e in azioni if n != "fattura_differita"]

    def fattura_differita(self, request, queryset):
        from django.contrib import messages
        from django.shortcuts import redirect
        from django.urls import reverse
        from fatturazione import operazioni as fatturazione
        try:
            fattura = fatturazione.da_consegne(list(queryset))
        except ValidationError as e:
            return " ".join(e.messages)
        messages.success(request, f"{fattura} creata con {fattura.ddt.count()} DDT: controllala ed emettila.")
        return redirect(reverse("fatturazione:fatture_dettaglio", args=[fattura.pk]))
    fattura_differita.short_description = "Crea fattura differita"

    def spedisci(self, request, obj):
        from . import qualita_merce
        qualita_merce.mancanti_per_spedire(obj)                  # fuori dalla spedizione: i controlli restano anche se si ferma
        return _bottone(request, operazioni.spedisci, obj, lambda c: f"Consegna spedita con il DDT {c.numero}.")
    spedisci.short_description = "Spedisci (emetti DDT)"
    spedisci.rischio = "irreversibile"

    def reso(self, request, obj):
        from django.shortcuts import redirect

        from . import resi
        try:
            r = resi.da_consegna(obj, request.user)
        except ValidationError as e:
            return " ".join(e.messages)
        return redirect("magazzino:resi_dettaglio", pk=r.pk)
    reso.short_description = "Crea un reso"
    reso.permission = "magazzino.add_reso"

    def preleva(self, request, obj):
        pagina = f"dalla pagina «Prelievo per {obj.cliente}»"
        if obj.stato in Consegna.APERTI:
            testo = (f"Il prelievo si fa {pagina}, con i pezzi prelevati e i colli, e si conferma con «Conferma: "
                     "merce pronta»")
        else:
            testo = f"Lista di prelievo e distinta colli si stampano {pagina}"
        return da_completare(f"{testo}: la consegna resta com'è.", "magazzino:prelievo", pk=obj.pk)
    preleva.short_description = "Prelievo e colli"
    preleva.ai = False

    def pronta(self, request, obj):
        return _bottone(request, operazioni.segna_pronta, obj, lambda c: "Consegna pronta: merce preparata, da spedire.")
    pronta.short_description = "Segna pronta"

    def storna(self, request, obj):
        return _bottone(request, operazioni.storna, obj, lambda c: "Consegna stornata: la merce è tornata a magazzino.")
    storna.short_description = "Storna"
    storna.rischio = "irreversibile"
    storna.permission = "magazzino.add_movimento"

    def annulla(self, request, obj):
        if obj.stato not in Consegna.APERTI:
            return "Solo una consegna da spedire si annulla."
        obj.stato = Consegna.ANNULLATO
        obj.save(update_fields=["stato"])
        return "Consegna annullata."
    annulla.short_description = "Annulla"

    def leggi_codici(self, request, obj):
        return _leggi(obj, "consegna")
    leggi_codici.short_description = "Leggi i codici"
    leggi_codici.ai = False


@register
class RicevimentoView(ModelView):
    model = Ricevimento
    slug = "ricevimenti"
    list_display = ["fornitore", "data", "riferimento", "ddt_fornitore", "stato"]
    list_filter = ["stato", "fornitore", "magazzino", "data"]
    search_fields = ["riferimento", "ddt_fornitore", "fornitore__nome"]
    form_layout = [("Ricevimento", [("fornitore", "magazzino"), ("data", "ddt_fornitore"), "riferimento", "note"])]
    readonly_fields = ["stato"]
    company_field = "azienda"
    inlines = [Inline(RigaRicevimento, "ricevimento", ["prodotto", "quantita", "costo", "ubicazione", "lotti"], titolo="Merce")]
    kanban_group = "stato"
    kanban_fields = ["fornitore", "data"]
    kanban_ricco = True
    kanban_colori = {"bozza": "azzurro", "fatto": "verde", "annullato": "grigio"}
    chatter = True
    tracked_fields = ["stato"]
    buttons = ["leggi_codici", "ricevi", "annulla", "storna"]
    api = True


    def kanban_queryset(self, qs):
        return qs.select_related("fornitore")

    def kanban_scheda(self, request, obj):
        esito = {"fatto": (*schede.FATTO, "Ricevuto"), "annullato": (*schede.FERMO, "Annullato")}.get(obj.stato) or ("azzurro", "icon-calendar", "Da ricevere")
        return schede.scheda(esito, sottotitolo=obj.fornitore.nome, righe=[r for r in (f"Del {obj.data:%d/%m/%Y}", obj.riferimento) if r])

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.stato == Ricevimento.BOZZA)

    def get_buttons(self, request, obj):
        tutti = super().get_buttons(request, obj)
        if obj.stato == Ricevimento.FATTO:
            return [b for b in tutti if b[0] == "storna"]
        return [b for b in tutti if b[0] != "storna"] if obj.stato == Ricevimento.BOZZA else []

    def annulla(self, request, obj):
        if obj.stato != Ricevimento.BOZZA:
            return "Solo un ricevimento da ricevere si annulla."
        obj.stato = Ricevimento.ANNULLATO
        obj.save(update_fields=["stato"])
        return "Ricevimento annullato."
    annulla.short_description = "Annulla"

    def storna(self, request, obj):
        return _bottone(request, operazioni.storna, obj, lambda r: "Ricevimento stornato: la merce è uscita dal magazzino.")
    storna.short_description = "Storna"
    storna.rischio = "irreversibile"
    storna.permission = "magazzino.add_movimento"

    def ricevi(self, request, obj):
        return _bottone(request, operazioni.ricevi, obj, lambda r: "Merce ricevuta e caricata a magazzino.")

    def leggi_codici(self, request, obj):
        return _leggi(obj, "ricevimento")
    leggi_codici.short_description = "Leggi i codici"
    leggi_codici.ai = False
    ricevi.short_description = "Ricevi la merce"
    ricevi.rischio = "irreversibile"


@register
class InventarioView(ModelView):
    """Gli inventari: alla creazione si fotografa il teorico, poi si conta e si approva."""
    model = Inventario
    slug = "inventari"
    company_field = "azienda"
    list_display = ["numero", "data", "magazzino", "ubicazione", "categoria", "stato", "ciclica"]
    list_filter = ["stato", "magazzino", "ciclica"]
    search_fields = ["numero", "note"]
    form_layout = [("Inventario", [("magazzino", "data"), ("ubicazione", "categoria"), "note"])]
    readonly_fields = ["numero", "stato", "ciclica", "creato_da", "approvato_da", "approvato_il"]
    buttons = ["conta", "annulla"]
    ai_descrizione = "Gli inventari di magazzino: conta della merce, differenze e rettifiche."

    def save_model(self, request, obj, form, change):
        if not change:
            obj.creato_da = request.user
        super().save_model(request, obj, form, change)
        if not change:
            from . import inventari
            inventari.fotografa(obj)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.stato == obj.CONTA)

    PERIMETRO = ("magazzino", "ubicazione", "categoria")

    def get_form_class(self, request=None):
        """Il perimetro (magazzino, ubicazione, categoria) si sceglie alla creazione: le righe si fotografano lì, e
        cambiandolo dopo l'approvazione rettificherebbe nel magazzino nuovo le righe del vecchio."""
        base = super().get_form_class(request)
        perimetro = self.PERIMETRO

        class SenzaPerimetro(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if self.instance.pk:
                    for nome in perimetro:
                        if nome in self.fields:
                            self.fields[nome].disabled = True
                            self.fields[nome].help_text = "Si sceglie alla creazione: per un altro perimetro fai un inventario nuovo."
        return SenzaPerimetro

    def get_buttons(self, request, obj):
        return super().get_buttons(request, obj) if obj.stato == obj.CONTA else []

    def conta(self, request, obj):
        return da_completare(f"La conta si scrive dalla pagina dell'inventario «{obj}», con «Salva il contato» e poi "
                             "«Approva e rettifica»: l'inventario resta com'è.", "magazzino:inventario_conta",
                             pk=obj.pk)
    conta.short_description = "Conta"
    conta.ai = False

    def annulla(self, request, obj):
        obj.stato = obj.ANNULLATO
        obj.save(update_fields=["stato"])
        return "Inventario annullato: nessuna rettifica."
    annulla.short_description = "Annulla"


@register
class ScortaMagazzinoView(ModelView):
    """Scorta per magazzino: dove c'è, il riordino guarda quel magazzino invece del totale."""
    model = ScortaMagazzino
    slug = "scorte"
    company_field = "azienda"
    list_display = ["magazzino", "prodotto", "punto_riordino", "scorta_obiettivo"]
    list_filter = ["magazzino"]
    search_fields = ["prodotto__nome", "prodotto__codice"]
    form_layout = [("Scorta", [("magazzino", "prodotto"), ("punto_riordino", "scorta_obiettivo")])]
    ai_descrizione = "Punti di riordino e scorte obiettivo dei prodotti per singolo magazzino."


@register
class ResoView(ModelView):
    """I resi dei clienti: autorizzazione, rientro della merce, nota di credito con le righe rese."""
    model = Reso
    slug = "resi"
    company_field = "azienda"
    list_display = ["numero", "data", "cliente", "motivo", "stato", "consegna"]
    list_filter = ["stato", "motivo"]
    search_fields = ["numero", "cliente__nome", "descrizione"]
    form_layout = [("Reso", [("cliente", "consegna"), ("magazzino", "data"), "motivo", "descrizione"])]
    readonly_fields = ["numero", "stato", "rientrato_il"]
    inlines = [Inline(RigaReso, "reso", ["prodotto", "quantita", "esito", "lotti"], titolo="Merce resa")]
    kanban_group = "stato"
    kanban_ricco = True
    kanban_colori = {"richiesto": "azzurro", "autorizzato": "viola", "rientrato": "indaco", "chiuso": "verde", "rifiutato": "grigio"}
    chatter = True
    tracked_fields = ["stato"]
    buttons = ["autorizza", "rientra", "nota_di_credito", "rifiuta"]
    ai_descrizione = "I resi dei clienti (RMA): motivo, merce resa, esito dell'ispezione, rientro e nota di credito."

    def kanban_queryset(self, qs):
        return qs.select_related("cliente")

    def kanban_scheda(self, request, obj):
        esito = {"chiuso": (*schede.FATTO, "Chiuso"), "rifiutato": (*schede.FERMO, "Rifiutato")}.get(obj.stato) or (
            "azzurro", "icon-calendar", obj.get_stato_display())
        return schede.scheda(esito, sottotitolo=obj.cliente.nome, righe=[f"Del {obj.data:%d/%m/%Y}", obj.get_motivo_display()])

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        from . import resi
        resi.numera(obj)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.stato in (Reso.RICHIESTO, Reso.AUTORIZZATO))

    def get_buttons(self, request, obj):
        tutti = super().get_buttons(request, obj)
        ammessi = {Reso.RICHIESTO: {"autorizza", "rifiuta"}, Reso.AUTORIZZATO: {"rientra", "nota_di_credito", "rifiuta"},
                   Reso.RIENTRATO: {"nota_di_credito"}}.get(obj.stato, set())
        if not apps.is_installed("fatturazione") or obj.nota_credito_id:
            ammessi = ammessi - {"nota_di_credito"}
        return [b for b in tutti if b[0] in ammessi]

    def autorizza(self, request, obj):
        from . import resi
        return _bottone(request, resi.autorizza, obj, lambda r: f"{r} autorizzato: aspetta la merce.")
    autorizza.short_description = "Autorizza"

    def rifiuta(self, request, obj):
        from . import resi
        return _bottone(request, resi.rifiuta, obj, lambda r: f"{r} rifiutato.")
    rifiuta.short_description = "Rifiuta"

    def rientra(self, request, obj):
        from . import resi
        return _bottone(request, resi.rientra, obj, lambda r: "Merce rientrata: le righe rimesse a magazzino sono di nuovo in giacenza.")
    rientra.short_description = "Merce rientrata"
    rientra.permission = "magazzino.add_movimento"

    def nota_di_credito(self, request, obj):
        from django.contrib import messages
        from django.shortcuts import redirect

        from . import resi
        try:
            nota = resi.nota_di_credito(obj, request.user)
        except ValidationError as e:
            return " ".join(e.messages)
        messages.success(request, "Nota di credito in bozza con le righe rese: controllala ed emettila.")
        return redirect("fatturazione:fatture_dettaglio", pk=nota.pk)
    nota_di_credito.short_description = "Nota di credito"
    nota_di_credito.permission = "fatturazione.add_fattura"


@register
class CostoAccessorioView(ModelView):
    """Trasporti, dazi e simili ripartiti sulla merce dei ricevimenti: il costo di magazzino si ricalcola."""
    model = CostoAccessorio
    slug = "accessori"
    company_field = "azienda"
    list_display = ["data", "descrizione", "fornitore", "importo", "criterio", "stato"]
    list_filter = ["stato", "criterio"]
    form_layout = [("Costo", [("descrizione", "data"), ("fornitore", "importo"), "criterio", "ricevimenti"])]
    buttons = ["applica", "annulla"]
    ai_descrizione = "I costi accessori di acquisto (trasporti, dazi) ripartiti sul costo della merce ricevuta."

    def get_form_class(self, request=None):
        classe = super().get_form_class(request)

        class Form(classe):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if "ricevimenti" in self.fields:
                    self.fields["ricevimenti"].queryset = self.fields["ricevimenti"].queryset.filter(stato="fatto")
        return Form

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.stato == obj.BOZZA)

    def get_buttons(self, request, obj):
        return [b for b in super().get_buttons(request, obj) if (b[0] == "applica") == (obj.stato == obj.BOZZA)]

    def applica(self, request, obj):
        from . import accessori
        try:
            righe = accessori.applica(obj)
        except ValidationError as e:
            return " ".join(e.messages)
        return f"Ripartito su {len(righe)} carichi: i costi di magazzino sono ricalcolati."
    applica.short_description = "Applica al costo della merce"
    applica.permission = "magazzino.add_movimento"

    def annulla(self, request, obj):
        from . import accessori
        try:
            accessori.annulla(obj)
        except ValidationError as e:
            return " ".join(e.messages)
        return "Annullato: i costi della merce sono tornati quelli di prima."
    annulla.short_description = "Annulla la ripartizione"
    annulla.permission = "magazzino.add_movimento"
    annulla.rischio = "irreversibile"


@register
class PuntoControlloView(ModelView):
    model = PuntoControllo
    slug = "punti-controllo"
    company_field = "azienda"
    list_display = ["nome", "fase", "prodotto", "categoria", "attivo"]
    list_filter = ["fase", "attivo"]
    form_layout = [("Punto di controllo", [("nome", "fase"), ("prodotto", "categoria"), "istruzioni", "attivo"])]
    ai_descrizione = "I punti di controllo qualità della merce, al ricevimento o prima della spedizione."


@register
class ControlloQualitaView(ModelView):
    """I controlli da fare e fatti: superato libera la merce dalla quarantena, respinto apre la non conformità."""
    model = ControlloQualita
    slug = "controlli"
    company_field = "azienda"
    list_display = ["punto", "prodotto", "quantita", "ricevimento", "consegna", "esito", "controllato_il"]
    list_filter = ["esito", "punto"]
    form_layout = [("Controllo", [("punto", "prodotto"), ("quantita", "lotto"), "nota"])]
    readonly_fields = ["punto", "prodotto", "quantita", "lotto", "ricevimento", "consegna", "esito", "controllato_da", "controllato_il"]
    buttons = ["supera", "respingi", "rifai"]
    ai_descrizione = "I controlli qualità della merce con il loro esito."

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.esito == obj.DA_FARE)

    def get_buttons(self, request, obj):
        if obj.esito == obj.DA_FARE:
            ammessi = {"supera", "respingi"}
        elif obj.esito == obj.RESPINTO and obj.consegna_id and not ControlloQualita.objects.filter(
                consegna_id=obj.consegna_id, punto_id=obj.punto_id, prodotto_id=obj.prodotto_id, pk__gt=obj.pk).exists():
            ammessi = {"rifai"}
        else:
            ammessi = set()
        return [b for b in super().get_buttons(request, obj) if b[0] in ammessi]

    def supera(self, request, obj):
        from . import qualita_merce
        try:
            qualita_merce.registra(obj, ControlloQualita.SUPERATO, request.user, obj.nota)
        except ValidationError as e:
            return " ".join(e.messages)
        return "Controllo superato" + (": la merce è in giacenza." if obj.ricevimento_id else ".")
    supera.short_description = "Superato"

    def respingi(self, request, obj):
        from . import qualita_merce
        try:
            qualita_merce.registra(obj, ControlloQualita.RESPINTO, request.user, obj.nota)
        except ValidationError as e:
            return " ".join(e.messages) + " (scrivilo nelle note con «Modifica»)"
        if obj.ricevimento_id:
            return "Respinto: la merce resta in quarantena e la non conformità è aperta."
        return "Respinto: la consegna non parte. Sistemata la merce, premi «Rifai il controllo»."
    respingi.short_description = "Respinto"

    def rifai(self, request, obj):
        from django.contrib import messages
        from django.shortcuts import redirect

        from . import qualita_merce
        try:
            nuovo = qualita_merce.rifai(obj)
        except ValidationError as e:
            return " ".join(e.messages)
        messages.success(request, "Nuovo controllo da fare.")
        return redirect(self.url("dettaglio", pk=nuovo.pk))
    rifai.short_description = "Rifai il controllo"


@register
class NonConformitaView(ModelView):
    model = NonConformita
    slug = "non-conformita"
    company_field = "azienda"
    list_display = ["creata", "fornitore", "prodotto", "quantita", "stato"]
    list_filter = ["stato", "fornitore"]
    form_layout = [("Non conformità", [("fornitore", "prodotto"), ("quantita", "stato"), "descrizione", "soluzione"])]
    readonly_fields = ["controllo", "consegna_reso", "creata"]
    buttons = ["rendi", "scarta", "accetta"]
    ai_descrizione = "Le non conformità della merce respinta ai controlli, per fornitore."

    def has_add_permission(self, request):
        return False

    def get_buttons(self, request, obj):
        """Rendere, scartare o accettare la merce chiude la non conformità: si fa con quella aperta, da chi può modificarla
        e muovere la merce (il reso crea anche una consegna)."""
        if obj.stato != NonConformita.APERTA or not obj.controllo.ricevimento_id or not self._perm(request, "change"):
            return []
        return super().get_buttons(request, obj)

    def _azione(self, request, obj, funzione, messaggio):
        from . import qualita_merce
        try:
            risultato = getattr(qualita_merce, funzione)(obj, request.user)
        except ValidationError as e:
            return " ".join(e.messages)
        return messaggio(risultato)

    def rendi(self, request, obj):
        from django.contrib import messages
        from django.shortcuts import redirect

        def apri(reso):
            messages.success(request, "Documento di reso pronto: preleva la merce dalla quarantena. Controllalo e spediscilo.")
            return redirect("magazzino:consegne_dettaglio", pk=reso.pk)
        return self._azione(request, obj, "rendi", apri)
    rendi.short_description = "Rendi al fornitore"
    rendi.permission = "magazzino.add_consegna"

    def scarta(self, request, obj):
        return self._azione(request, obj, "scarta", lambda nc: "Merce scartata: è uscita dalla quarantena e la non conformità è chiusa.")
    scarta.short_description = "Scarta"
    scarta.permission = "magazzino.add_movimento"
    scarta.rischio = "irreversibile"

    def accetta(self, request, obj):
        return self._azione(request, obj, "accetta", lambda nc: "Merce accettata: è passata in giacenza e la non conformità è chiusa.")
    accetta.short_description = "Accetta comunque"
    accetta.permission = "magazzino.add_movimento"


@register
class ModelloImballoView(ModelView):
    model = ModelloImballo
    slug = "imballi"
    company_field = "azienda"
    list_display = ["nome", "lunghezza", "larghezza", "altezza", "tara"]
    form_layout = [("Imballo", ["nome", ("lunghezza", "larghezza", "altezza"), "tara"])]
    ai_descrizione = "I modelli di imballo per i colli delle spedizioni."


@register
class ViaggioView(ModelView):
    """I viaggi di consegna con il proprio mezzo: tappe in ordine, partenza, esito, foglio di viaggio."""
    model = Viaggio
    slug = "viaggi"
    company_field = "azienda"
    list_display = ["data", "mezzo", "autista", "magazzino", "stato"]
    list_filter = ["stato", "autista"]
    form_layout = [("Viaggio", [("data", "mezzo"), ("autista", "magazzino"), "note"])]
    inlines = [Inline(TappaViaggio, "viaggio", ["consegna", "ordine"], titolo="Tappe")]
    calendar_date = "data"
    buttons = ["parti"]
    ai_descrizione = "I viaggi di consegna con mezzo, autista e tappe."

    def formsets(self, request, obj, data=None, files=None):
        # nelle tappe solo le consegne da caricare (aperte, non già in un altro viaggio non concluso), più quella che
        # la tappa ha già: prima si potevano scegliere anche consegne spedite, annullate o già su un altro furgone
        coppie = super().formsets(request, obj, data, files)
        gia = TappaViaggio.objects.exclude(viaggio__stato=Viaggio.CONCLUSO)
        if obj is not None and obj.pk:
            gia = gia.exclude(viaggio=obj)
        libere = Consegna.objects.filter(azienda=getattr(request, "azienda", None), stato__in=Consegna.APERTI).exclude(
            pk__in=gia.values("consegna_id"))
        for _, fs in coppie:
            base = fs.form

            class SoloDaCaricare(base):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, **kwargs)
                    if "consegna" in self.fields:
                        from django.db.models import Q
                        self.fields["consegna"].queryset = Consegna.objects.filter(
                            Q(pk__in=libere.values("pk")) | Q(pk=self.instance.consegna_id or 0))
            fs.form = SoloDaCaricare
        return coppie

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.stato == obj.PIANIFICATO)

    def get_buttons(self, request, obj):
        return super().get_buttons(request, obj) if obj.stato == obj.PIANIFICATO else []

    def parti(self, request, obj):
        from . import viaggi
        try:
            viaggi.parti(obj, request.user)
        except ValidationError as e:
            return " ".join(e.messages)
        return "Il viaggio è partito: le consegne sono spedite con il loro DDT."
    parti.short_description = "Parti (spedisci le consegne)"
    parti.rischio = "irreversibile"
