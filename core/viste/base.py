"""ModelView: viste di un modello dichiarate in Python, sullo stile di ModelAdmin."""
from django.contrib.auth import get_user_model
from django.db import models, transaction
from django.db.models import Case, F, Sum, When
from django.forms import modelform_factory
from django.shortcuts import get_object_or_404
from django.urls import NoReverseMatch, path, reverse

from . import widgets


def _campo_form(campo, **kwargs):
    """Campi del form generato: gli URL senza schema diventano https (comportamento di Django 6)."""
    if isinstance(campo, models.URLField):
        kwargs.setdefault("assume_scheme", "https")
    return campo.formfield(**kwargs)


def form_per_azienda(base, azienda_id):
    """Sottoclasse del form in cui le scelte di FK e M2M verso modelli per azienda (con il campo `azienda`)
    sono limitate all'azienda corrente: un record di un'altra azienda non si può né vedere né collegare. Le scelte
    verso modelli con SCELTA_SOLO_ATTIVI mostrano solo i record attivi. Per i form di una richiesta si usa
    scelte.limita, che limita anche a ciò che chi compila vede (core.viste.scelte)."""
    from . import scelte
    return scelte.limita(base, azienda_id=azienda_id)


def _con_etichette(base, etichette):
    def __init__(self, *args, **kwargs):
        base.__init__(self, *args, **kwargs)
        for nome, etichetta in etichette.items():
            if nome in self.fields:
                self.fields[nome].label = etichetta
    return type(base)(base.__name__, (base,), {"__init__": __init__, "__module__": base.__module__})


class ModelView:
    model = None
    slug = None
    verbose_name = None
    verbose_name_plural = None
    list_display = ("__str__",)
    list_filter = ()
    search_fields = ()
    ordering = ()
    per_page = 50
    list_group_by = ()            # raggruppamenti ammessi: "campo", "data:giorno", "data:mese", "data:anno"
    list_sum = ()                 # campi numerici con i totali (per gruppo e in fondo)
    campi_con_segno = ()          # importi che nelle somme contano col segno meno sulle righe di `segno_meno`…
    segno_meno = None             # …un Q, es. le note di credito: totali, grafici, pivot e Ada le sottraggono
    kanban_group = None           # vista kanban: campo con scelte o FK
    kanban_fields = ()            # campi mostrati nella card (oltre al titolo)
    kanban_limite = 30            # card caricate alla volta per colonna, le altre scorrendo
    kanban_ordini = ()            # ordinamenti in più nel selettore della colonna: [("-valore", "Valore"), ...]
    kanban_valori_chiusi = ()     # colonne ripiegate di partenza, per i campi con scelte (per le FK: `chiusa` o `vinta` del record)
    kanban_ordine_chiuse = ""     # nelle colonne chiuse, di partenza: es. "-chiusa_il", le più recenti prima
    kanban_ricco = False          # le card e le colonne vengono da kanban_scheda e kanban_colonna
    kanban_colori = {}            # {valore della colonna: colore da core.colori}; senza, per posizione
    calendar_date = None          # vista calendario: campo data
    calendar_end = None           # …e campo data di fine (facoltativo): l'evento compare in tutti i giorni fino a lì
    calendar_color = None         # campo con scelte che colora gli eventi
    gantt_inizio = None           # vista Gantt: campo data d'inizio…
    gantt_fine = None             # …e di fine (vuota = ancora in corso)
    gantt_colore = None           # campo con scelte che colora le barre
    graph = None                  # vista grafico: {"tipi": [...], "misure": [...], "per": [...]}
    form_layout = None            # [("Sezione", ["campo", ("affiancato1", "affiancato2")]), ...]
    form_class = None
    readonly_fields = ()
    company_field = None          # None = modello globale
    funzione = None               # chiave di una funzione del modulo (core.funzioni): senza, la vista non si apre
    ai_descrizione = ""                         # per Ada: che cosa contiene e come la chiamano gli utenti, se il nome non basta
    storico = True                              # False: record che cambiano troppo spesso per finire nel registro delle modifiche
    personale = False                           # True: record di una sola persona, che non si condivide (memoria, progetti dell'assistente)
    tra_aziende = False                         # True: pagina di amministrazione dell'istanza, mostra tutte le aziende di proposito
    sequence_field = None         # ("campo", "modulo.codice"): numero assegnato alla creazione
    chatter = False               # pannello messaggi/note/allegati/attività nel dettaglio
    tracked_fields = ()           # campi le cui modifiche finiscono nel chatter
    actions = ()                  # nomi di metodi (self, request, queryset) -> str|None
    buttons = ()                  # nomi di metodi (self, request, obj) -> HttpResponse|str|None; se non riesce:
                                  # raise core.viste.azioni.NonRiuscito(motivo) o ValidationError
    per_assistente = True         # False: la vista non compare tra quelle che l'assistente legge
    # viste ("app.slug") che questa sostituisce per l'assistente, es. ["vendite.ordini"] per una vista che estende gli
    # ordini: quando questa è attiva e accessibile, quelle spariscono dall'elenco di Ada (pagine e API restano)
    ai_al_posto_di = []
    api = True                    # /api/v1/<modulo>/<slug>/: accesa di default; False per le viste con segreti
    api_fields = None
    export_fields = None          # colonne dell'export (default: id + campi di list_display)
    import_key = None             # campo con cui l'import riconosce i record da aggiornare, o tupla di campi
    reports = ()                  # stampe PDF: [{"nome": "Scheda", "template": "app/report/x.html"}]
    inlines = ()                  # righe del documento: [Inline(Modello, "fk", ["campo", ...])]
    etichette = {}                # etichette sostituite: {"campo": "Etichetta"} (es. da Studio)
    template_lista = "core/vista/lista.html"
    template_tabella = "core/vista/_tabella.html"
    template_form = "core/vista/form.html"
    template_dettaglio = "core/vista/dettaglio.html"
    template_conferma = "core/vista/_conferma.html"
    template_kanban = "core/vista/kanban.html"
    template_calendario = "core/vista/calendario.html"

    def __init__(self, modulo):
        self.modulo = modulo                                   # namespace URL = slug del modulo
        self.opts = self.model._meta
        self.slug = self.slug or self.opts.model_name
        self.verbose_name = self.verbose_name or self.opts.verbose_name
        self.verbose_name_plural = self.verbose_name_plural or self.opts.verbose_name_plural

    def personalizzata(self, request):
        """La vista per questa richiesta: se un modulo la personalizza, una copia con gli attributi cambiati."""
        from .personalizza import applica
        return applica(self, request)

    def __repr__(self):
        return f"<{type(self).__name__} {self.modulo}:{self.slug}>"

    def nome_url(self, azione):
        return f"{self.modulo}:{self.slug}_{azione}"

    def url(self, azione, **kwargs):
        return reverse(self.nome_url(azione), kwargs=kwargs or None)

    def get_urls(self):
        from . import azioni, dettaglio, elimina, esporta, form, importa, lista
        s = self.slug
        return [
            path(f"{s}/", lista.ListaView.as_view(vista=self), name=f"{s}_lista"),
            path(f"{s}/nuovo/", form.FormView.as_view(vista=self), name=f"{s}_nuovo"),
            path(f"{s}/<int:pk>/", dettaglio.DettaglioView.as_view(vista=self), name=f"{s}_dettaglio"),
            path(f"{s}/<int:pk>/modifica/", form.FormView.as_view(vista=self), name=f"{s}_modifica"),
            path(f"{s}/<int:pk>/elimina/", elimina.EliminaView.as_view(vista=self), name=f"{s}_elimina"),
            path(f"{s}/azione/<slug:nome>/", azioni.AzioneView.as_view(vista=self), name=f"{s}_azione"),
            path(f"{s}/<int:pk>/bottone/<slug:nome>/", azioni.BottoneView.as_view(vista=self), name=f"{s}_bottone"),
            path(f"{s}/esporta/", esporta.EsportaView.as_view(vista=self), name=f"{s}_esporta"),
            path(f"{s}/importa/", importa.ImportaView.as_view(vista=self), name=f"{s}_importa"),
        ] + self.get_urls_viste()

    def get_urls_viste(self):
        """URL delle viste facoltative, solo se dichiarate."""
        from . import calendario, gantt, grafico, kanban, pivot, stampa
        s = self.slug
        urls = [path(f"{s}/pivot/", pivot.PivotView.as_view(vista=self), name=f"{s}_pivot")] if self.list_group_by else []
        if self.reports:
            urls += [path(f"{s}/<int:pk>/stampa/<int:indice>/", stampa.StampaView.as_view(vista=self), name=f"{s}_stampa"),
                     path(f"{s}/stampa/<int:indice>/", stampa.StampaMassaView.as_view(vista=self), name=f"{s}_stampa_massa")]
        if self.graph:
            urls.append(path(f"{s}/grafico/", grafico.GraficoView.as_view(vista=self), name=f"{s}_grafico"))
        if self.calendar_date:
            urls.append(path(f"{s}/calendario/", calendario.CalendarioView.as_view(vista=self), name=f"{s}_calendario"))
        if self.gantt_inizio and self.gantt_fine:
            urls.append(path(f"{s}/gantt/", gantt.GanttView.as_view(vista=self), name=f"{s}_gantt"))
        if self.kanban_group:
            urls += [path(f"{s}/kanban/", kanban.KanbanView.as_view(vista=self), name=f"{s}_kanban"),
                     path(f"{s}/<int:pk>/sposta/", kanban.SpostaView.as_view(vista=self), name=f"{s}_sposta")]
        return urls

    def viste_disponibili(self):
        """[(nome, etichetta, url)] delle viste dichiarate, per il selettore nella testata."""
        viste = [("lista", "Lista", self.url("lista"))]
        for nome, etichetta, attivo in [("kanban", "Kanban", self.kanban_group), ("calendario", "Calendario", self.calendar_date),
                                        ("gantt", "Gantt", self.gantt_inizio and self.gantt_fine),
                                        ("grafico", "Grafico", self.graph), ("pivot", "Pivot", self.list_group_by)]:
            if attivo:
                try:
                    viste.append((nome, etichetta, self.url(nome)))
                except NoReverseMatch:          # dichiarata ma non montata
                    pass
        return viste

    def get_queryset(self, request):
        qs = self.model._default_manager.all()
        azienda_id = getattr(getattr(request, "azienda", None), "pk", None)
        if self.company_field:                     # senza azienda corrente non si vede nulla, mai tutto
            qs = qs.none() if azienda_id is None else qs.filter(**{f"{self.company_field}_id": azienda_id})
        if self.ordering:
            return qs.order_by(*self.ordering)
        return qs if qs.ordered else qs.order_by("pk")    # paginazione stabile

    def get_object(self, request, pk):
        return get_object_or_404(self.get_queryset(request), pk=pk)     # fuori azienda → 404

    def url_altrove(self, request, pk):
        """Per chi apre il dettaglio del record `pk` (dal link di una notifica, di un'email, di un'attività) e non lo
        può vedere: l'indirizzo di una pagina che può aprire dove trova lo stesso record, per esempio «Il mio profilo»
        per il cedolino di un dipendente. None (default): 404 o 403 come sempre. Va dato solo a chi il record
        riguarda, controllandolo qui: il dettaglio ci manda chiunque."""
        return None

    def save_model(self, request, obj, form, change):
        if not change and self.company_field and getattr(obj, f"{self.company_field}_id", None) is None:
            setattr(obj, self.company_field, request.azienda)
        from core import chatter
        with transaction.atomic():
            vecchi = None
            if change and self.chatter and self.tracked_fields:
                # il form ha già modificato obj: i valori di prima si rileggono dal DB
                vecchi = chatter.valori(self.model._default_manager.get(pk=obj.pk), self.tracked_fields)
            if not change and self.sequence_field and not getattr(obj, self.sequence_field[0]):
                from core import sequenze
                azienda = getattr(obj, self.company_field) if self.company_field else None
                setattr(obj, self.sequence_field[0], sequenze.prossimo(self.sequence_field[1], azienda))
            if hasattr(form, "applica_proprieta"):
                form.applica_proprieta(obj)
            obj.save()
            form.save_m2m()
            if self.chatter and not change:
                chatter.scrivi(obj, request.user, "Record creato.", tipo="sistema")
                chatter.segui(obj, request.user)
            elif vecchi is not None:
                chatter.traccia(obj, vecchi, request.user)

    def somma(self, campo, funzione=Sum):
        """Sum (o Avg) di un campo del modello: con il segno meno sulle righe di `segno_meno` se il campo è tra
        `campi_con_segno`, come la colonna che la lista mostra con il segno."""
        if self.segno_meno is None or campo not in self.campi_con_segno:
            return funzione(campo)
        f = self.opts.get_field(campo)
        uscita = (models.DecimalField(max_digits=f.max_digits, decimal_places=f.decimal_places)
                  if isinstance(f, models.DecimalField) else f.__class__())
        return funzione(Case(When(self.segno_meno, then=-F(campo)), default=F(campo), output_field=uscita))

    def _perm(self, request, azione):
        if self.funzione:
            from core import funzioni
            if not funzioni.attiva(self.opts.app_label, self.funzione):
                return False                       # funzione non compresa nella licenza: nemmeno per i superutenti
        return request.user.has_perm(f"{self.opts.app_label}.{azione}_{self.opts.model_name}")

    def has_view_permission(self, request, obj=None):
        return self._perm(request, "view")

    def has_add_permission(self, request):
        if self.company_field and getattr(getattr(request, "azienda", None), "pk", None) is None:
            return False                           # il record non avrebbe un'azienda a cui appartenere
        return self._perm(request, "add")

    def has_change_permission(self, request, obj=None):
        return self._perm(request, "change")

    def has_delete_permission(self, request, obj=None):
        return self._perm(request, "delete")

    def motivo_non_eliminabile(self, request, obj):
        """Perché questo record non si elimina adesso, anche se il ruolo lo permetterebbe: una frase intera, che dica
        anche che cosa fare (es. «Questo caso è in 2 collaudi: per non usarlo più togli la spunta ad «Attivo».»), o
        None. La leggono la pagina di eliminazione (che la mostra al posto della conferma), la API (409) e Ada (kernel
        1.27). Per i record che non si eliminano mai, o per un ruolo, resta has_delete_permission."""
        return None

    def permesso_metodo(self, request, metodo):
        """Permesso di un'azione o di un bottone: attributo `permission` del metodo ('change' di default,
        oppure 'view'/'add'/'delete', oppure un permesso completo 'app.codename')."""
        perm = getattr(metodo, "permission", "change")
        return request.user.has_perm(perm) if "." in perm else self._perm(request, perm)

    def etichetta_metodo(self, nome):
        return getattr(getattr(self, nome), "short_description", nome.replace("_", " ").capitalize())

    def get_actions(self, request):
        """[(nome, etichetta)] delle azioni di massa che l'utente può usare."""
        return [(n, self.etichetta_metodo(n)) for n in self.actions if self.permesso_metodo(request, getattr(self, n))]

    def kanban_queryset(self, qs):
        """Le relazioni che servono a kanban_scheda, per non fare una query a card."""
        return qs

    def kanban_scheda(self, request, obj):
        """Con kanban_ricco: {accento, scadenza: {icona, testo}, sottotitolo, righe: [testo], valore, etichette: [(nome, colore o #rrggbb già controllato)], stelle: (piene, vuote, testo),
        barra: (percentuale, testo), persona: {iniziali, nome, tinta}, persone: [le stesse]}. core.viste.schede li costruisce. Tutto facoltativo; i colori da core.colori."""
        return {}

    def kanban_colonna(self, request, valore, qs):
        """Con kanban_ricco: {colore, riepilogo} della colonna; `qs` sono i suoi record filtrati, tutti e non solo quelli mostrati."""
        return {}

    def kanban_spostabile(self):
        """Uno stato non modificabile nel form cambia solo dalle sue azioni (numero, scadenze, magazzino): non col trascinamento."""
        return self.opts.get_field(self.kanban_group).editable

    def kanban_vietato(self, request, obj):
        """Motivo per cui lo spostamento nel kanban (già applicato a obj, non salvato) non è ammesso, o None."""
        return None

    def get_buttons(self, request, obj):
        """[(nome, etichetta)] dei bottoni del dettaglio che l'utente può usare."""
        return [(n, self.etichetta_metodo(n)) for n in self.buttons if self.permesso_metodo(request, getattr(self, n))]

    def layout(self):
        """form_layout normalizzato: [(titolo, [[campo, ...], ...])], ogni riga una lista di campi."""
        if self.form_layout is None:
            campi = [f.name for f in self.opts.get_fields()
                     if getattr(f, "editable", False) and not f.auto_created and f.name not in self.readonly_fields
                     and f.name != self.company_field]
            return [("", [[c] for c in campi])]
        return [(titolo, [list(r) if isinstance(r, (tuple, list)) else [r] for r in righe])
                for titolo, righe in self.form_layout]

    def layout_dettaglio(self):
        """Il layout più i readonly_fields che non vi compaiono."""
        layout = self.layout()
        presenti = {c for _, righe in layout for riga in righe for c in riga if not c.startswith("@")}
        if mancanti := [c for c in self.readonly_fields if c not in presenti]:
            layout.append(("Altre informazioni", [[c] for c in mancanti]))
        return layout

    def campi_form(self):
        return [c for _, righe in self.layout() for riga in righe for c in riga
                if c not in self.readonly_fields and not c.startswith(("@", "prop_"))]

    def get_form_class(self, request=None):
        """ModelForm della vista; con la richiesta aggiunge i campi personalizzati validi per l'azienda corrente."""
        from core import proprieta
        base = self.form_class or modelform_factory(self.model, fields=self.campi_form(),
                                                    formfield_callback=_campo_form)
        if self.etichette:
            base = _con_etichette(base, self.etichette)
        if request is None:
            return base
        if proprieta.accetta(self.model):
            definizioni = proprieta.definizioni(self.model, getattr(request, "azienda", None))
            if definizioni:
                base = proprieta.form_con_proprieta(base, definizioni)
        from . import scelte
        from .form import con_vincoli_azienda
        base = scelte.limita(base, request, self)          # scelte dei campi collegati: azienda e ciò che vede
        return con_vincoli_azienda(base, self, request)    # i vincoli unici con l'azienda, che non è nel form

    def formsets(self, request, obj, data=None, files=None):
        """[(inline, formset)] delle righe del documento (vuoto se la vista non ne ha). Le scelte delle righe sono
        limitate come quelle del form (core.viste.scelte)."""
        from . import scelte
        azienda_id = getattr(getattr(request, "azienda", None), "pk", None)
        istanza = obj if obj is not None else self.model()
        risultato = []
        for i, inline in enumerate(self.inlines):
            classe = inline.formset_class(self.model, azienda_id)
            classe.form = scelte.limita(classe.form, request, self)
            risultato.append((inline, classe(data, files, instance=istanza, prefix=f"righe{i}")))
        return risultato

    def righe_della_scheda(self, request, obj):
        """Le sezioni di righe (inline) che la scheda di `obj` mostra, e che Ada legge: tutte. Una vista che per alcuni
        record toglie una sezione dal form (formsets) la toglie anche qui, per non mostrare righe che lì non ci sono."""
        return list(self.inlines)

    def dopo_righe(self, request, obj):
        """Chiamato dopo il salvataggio di documento e righe (es. per ricalcolare i totali)."""

    def totali(self, obj):
        """[(etichetta, valore)] mostrati sotto le righe nel dettaglio."""
        return []

    def destinatari_esterni(self, obj):
        """Indirizzi email non utenti che ricevono i messaggi del chatter di `obj` e possono rispondere
        (es. il cliente di un ticket). Default nessuno."""
        return []

    def indirizzi_suggeriti(self, obj):
        """Indirizzi proposti nel campo «Anche a» del chatter: l'email del record e quelle dei record a cui punta
        (il cliente di una fattura, il fornitore di un ordine…). Non partono da soli: li sceglie chi scrive."""
        from core.models import Azienda          # l'azienda che lavora, non un destinatario
        trovati = []
        candidati = [obj] + [getattr(obj, f.name, None) for f in obj._meta.concrete_fields
                             if f.many_to_one and f.related_model not in (get_user_model(), Azienda)]
        for c in candidati:
            for campo in ("email", "pec"):
                valore = (getattr(c, campo, "") or "") if c is not None else ""
                if isinstance(valore, str) and "@" in valore and valore not in trovati:
                    trovati.append(valore)
        return trovati[:5]

    def colonne(self, request):
        """Le colonne della lista per chi guarda: list_display senza i campi nascosti per il suo ruolo (core.regole)."""
        from core import regole
        via = regole.nascosti(self, request)
        return [c for c in self.list_display if c not in via] if via else list(self.list_display)

    def proprieta(self, request):
        """Definizioni dei campi personalizzati per l'azienda della richiesta ([] se il modello non li accetta)."""
        from core import proprieta
        return proprieta.definizioni(self.model, getattr(request, "azienda", None))

    def etichetta(self, campo):
        """Intestazione di colonna o etichetta di campo."""
        if campo in self.etichette:
            return self.etichette[campo]
        metodo = getattr(self, f"col_{campo}", None)
        if metodo is not None and hasattr(metodo, "short_description"):
            return metodo.short_description
        if campo == "__str__":
            return self.verbose_name[:1].upper() + self.verbose_name[1:]
        try:
            nome = str(self.opts.get_field(campo).verbose_name)
        except Exception:
            nome = campo.replace("_", " ")
        return nome[:1].upper() + nome[1:]

    def col_valore(self, request, obj, campo):
        if campo.startswith("prop_"):
            from core import proprieta
            d = next((d for d in self.proprieta(request) if proprieta.nome_campo(d) == campo), None)
            return proprieta.testo(d, obj) if d else "—"
        metodo = getattr(self, f"col_{campo}", None)
        return metodo(obj) if metodo else widgets.rendi(self, obj, campo, request)
