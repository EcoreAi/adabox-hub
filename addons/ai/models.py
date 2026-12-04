from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def valida_url_api(valore):
    """http o https con un host. Più largo del controllo di Django sugli URL, che rifiuta i nomi dei container: senza
    punto («http://ollama:11434/v1») o con il trattino basso («http://adabox_hub_ollama:11434/v1»)."""
    from urllib.parse import urlsplit
    try:
        parti = urlsplit(valore)
        parti.port                                       # una porta che non è un numero: ValueError
        valido = parti.scheme in ("http", "https") and bool(parti.hostname) and not any(c.isspace() for c in valore)
    except ValueError:
        valido = False
    if not valido:
        raise ValidationError("Inserisci un URL valido, con http:// o https://.")


class Assistente(models.Model):
    """Un assistente configurato: istruzioni, strumenti e modello propri. Quello di un'app si usa nelle chat limitate
    a quell'app; quello predefinito (senza app) nelle altre. Gli assistenti fanno anche da esperti per gli altri
    (strumento chiedi_esperto), sempre in sola lettura."""
    nome = models.CharField("nome", max_length=80, unique=True)
    descrizione = models.CharField("descrizione", max_length=250, blank=True,
                                   help_text="a cosa serve: la legge anche l'assistente principale per sceglierlo come esperto")
    app = models.CharField("app", max_length=31, blank=True, help_text="slug dell'app; vuoto = generale")
    predefinito = models.BooleanField("predefinito per le chat generali", default=False)
    istruzioni = models.TextField("istruzioni", blank=True, help_text="si aggiungono al prompt di sistema")
    strumenti = models.JSONField("strumenti ammessi", default=list, blank=True,
                                 help_text="nomi degli strumenti; vuoto = tutti quelli permessi all'utente")
    profilo = models.ForeignKey("Profilo", on_delete=models.SET_NULL, null=True, blank=True,
                                verbose_name="profilo dei modelli", help_text="vuoto = il profilo della chat")
    gruppi = models.ManyToManyField("auth.Group", blank=True, verbose_name="gruppi ammessi",
                                    help_text="vuoto = tutti gli utenti dell'assistente")
    domande_oro = models.JSONField("domande d'oro", default=list, blank=True,
                                   help_text='[{"domanda": "...", "strumenti": ["..."], "contiene": ["..."]}]: '
                                             "controlli di qualità con python manage.py ai_eval")
    attivo = models.BooleanField("attivo", default=True)

    class Meta:
        verbose_name = "assistente"
        verbose_name_plural = "assistenti"
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def ammesso(self, utente):
        return self.attivo and (not self.gruppi.exists() or utente.is_superuser
                                or self.gruppi.filter(pk__in=utente.groups.values("pk")).exists())


class Conversazione(models.Model):
    """Una chat con l'assistente: personale, la vede solo chi l'ha aperta."""
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversazioni",
                               verbose_name="utente")
    titolo = models.CharField("titolo", max_length=120, default="Nuova chat")
    ambito = models.CharField("limitata all'app", max_length=31, blank=True,
                              help_text="slug dell'app a cui la chat è limitata; vuoto = tutte")
    preferita = models.BooleanField("preferita", default=False)
    titolo_generato = models.BooleanField("titolo scritto dall'assistente", default=False)
    assistente = models.ForeignKey(Assistente, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                                   verbose_name="assistente", help_text="fisso solo per gli esperti")
    modello = models.ForeignKey("Modello", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                                verbose_name="modello scelto", help_text="vuoto = quello deciso dagli amministratori")
    progetto = models.ForeignKey("ProgettoChat", on_delete=models.SET_NULL, null=True, blank=True, related_name="chat", verbose_name="area di lavoro")
    condivisa = models.BooleanField("condivisa con l'area", default=False,
                                    help_text="gli altri membri dell'area di lavoro la leggono, senza poterci scrivere")
    nascosta = models.BooleanField("interna", default=False, help_text="conversazione di un esperto: non in cronologia")
    riservata = models.BooleanField("riservata", default=False, editable=False,
                                    help_text="ha letto dati riservati: da qui in poi solo modelli locali, per sempre")
    riservata_motivo = models.CharField("motivo della riservatezza", max_length=200, blank=True, editable=False)
    segnaposto = models.JSONField("segnaposto dei dati personali", default=dict, blank=True, editable=False,
                                  help_text="[FULLNAME_1] -> valore: stabili per conversazione (ai.protezione)")
    creata = models.DateTimeField("creata il", auto_now_add=True)
    aggiornata = models.DateTimeField("aggiornata il", auto_now=True)

    class Meta:
        verbose_name = "conversazione"
        verbose_name_plural = "conversazioni"
        ordering = ["-aggiornata", "-pk"]

    def __str__(self):
        return self.titolo


class MessaggioChat(models.Model):
    UTENTE, ASSISTENTE = "utente", "assistente"
    conversazione = models.ForeignKey(Conversazione, on_delete=models.CASCADE, related_name="messaggi",
                                      verbose_name="conversazione")
    ruolo = models.CharField("ruolo", max_length=10, choices=[(UTENTE, "Utente"), (ASSISTENTE, "Assistente")])
    testo = models.TextField("testo")
    turno = models.ForeignKey("Turno", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                              verbose_name="turno")
    creato = models.DateTimeField("creato il", auto_now_add=True)

    class Meta:
        verbose_name = "messaggio"
        verbose_name_plural = "messaggi"
        ordering = ["creato", "pk"]

    def __str__(self):
        return f"{self.get_ruolo_display()}: {self.testo[:40]}"


class Provider(models.Model):
    """Un fornitore di modelli: Anthropic, OpenAI, Google Gemini, Mistral, un endpoint compatibile OpenAI (OpenRouter,
    Ollama, vLLM) o il modello finto per test e demo. La chiave API è cifrata; le aziende possono avere la propria."""
    ANTHROPIC, OPENAI, GEMINI, MISTRAL, OPENAI_COMPAT, FINTO = "anthropic", "openai", "gemini", "mistral", "openai_compat", "finto"
    TIPI = [(ANTHROPIC, "Anthropic (Claude)"), (OPENAI, "OpenAI (GPT)"), (GEMINI, "Google (Gemini)"),
            (MISTRAL, "Mistral AI (La Plateforme)"), (OPENAI_COMPAT, "Compatibile OpenAI (OpenRouter, Ollama...)"),
            (FINTO, "Finto (test e demo)")]
    CON_CHIAVE = {ANTHROPIC, OPENAI, GEMINI, MISTRAL}     # senza chiave non rispondono: si saltano nella catena
    nome = models.CharField("nome", max_length=80, unique=True)
    tipo = models.CharField("tipo", max_length=15, choices=TIPI)
    base_url = models.CharField("URL dell'API", max_length=200, blank=True, validators=[valida_url_api],
                                help_text="vuoto = quello predefinito del tipo")
    chiave_cifrata = models.TextField("chiave API (cifrata)", blank=True, editable=False)
    locale = models.BooleanField("locale", default=False, help_text="gira sui nostri server: i dati non escono")
    gestito = models.BooleanField("fornito con il piano", default=False,
                                  help_text="la chiave è di chi fornisce l'assistente: il suo costo conta sulla quota della licenza, "
                                            "e provider e modelli li cambia solo il Global Admin")
    attivo = models.BooleanField("attivo", default=True)

    class Meta:
        verbose_name = "provider"
        verbose_name_plural = "provider"
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def chiave_per(self, azienda=None):
        """La chiave dell'azienda se c'è, altrimenti quella globale (in chiaro, solo in memoria). Su un provider fornito
        con il piano vale solo quella globale: il consumo deve restare sul conto di chi lo fornisce."""
        from core import cifratura
        if azienda is not None and not self.gestito:
            propria = self.chiavi_azienda.filter(azienda=azienda).first()
            if propria and propria.chiave_cifrata:
                return cifratura.decifra(propria.chiave_cifrata)
        return cifratura.decifra(self.chiave_cifrata)


class ChiaveAzienda(models.Model):
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="chiavi_azienda",
                                 verbose_name="provider")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, verbose_name="azienda")
    chiave_cifrata = models.TextField("chiave API (cifrata)", editable=False)

    class Meta:
        verbose_name = "chiave API dell'azienda"
        verbose_name_plural = "chiavi API delle aziende"
        constraints = [models.UniqueConstraint(fields=["provider", "azienda"], name="ai_chiave_azienda_unica")]

    def __str__(self):
        return f"{self.provider} · {self.azienda}"


class Modello(models.Model):
    provider = models.ForeignKey(Provider, on_delete=models.PROTECT, related_name="modelli", verbose_name="provider")
    id_api = models.CharField("ID del modello", max_length=120, help_text="es. claude-haiku-5-5")
    etichetta = models.CharField("nome", max_length=80)
    contesto = models.PositiveIntegerField("contesto (token)", default=200000)
    max_output = models.PositiveIntegerField("output massimo (token)", default=8192)
    prezzo_input = models.DecimalField("input $/M token", max_digits=10, decimal_places=4, null=True, blank=True)
    prezzo_output = models.DecimalField("output $/M token", max_digits=10, decimal_places=4, null=True, blank=True)
    prezzo_cache_scrittura = models.DecimalField("scrittura cache $/M", max_digits=10, decimal_places=4, null=True,
                                                 blank=True)
    prezzo_cache_lettura = models.DecimalField("lettura cache $/M", max_digits=10, decimal_places=4, null=True,
                                               blank=True)
    strumenti = models.BooleanField("usa strumenti", default=True)
    visione = models.BooleanField("legge immagini", default=False)
    sceglibile = models.BooleanField("sceglibile dagli utenti", default=False, help_text="compare nella scelta del modello in chat; i tetti di spesa restano gli stessi")
    VELOCE, AVANZATO = "veloce", "avanzato"
    livello_chat = models.CharField("livello in chat", max_length=8, blank=True,
                                    choices=[("", "Nessuno"), (VELOCE, "Veloce"), (AVANZATO, "Avanzato")],
                                    help_text="il modello che usa la chat quando l'utente sceglie «Veloce» o «Avanzato»; uno per livello. "
                                              "Con «Automatico» la chat usa Veloce, poi Avanzato, poi la catena del profilo «Chat» come riserva")
    ragionamento = models.BooleanField("ragiona (effort)", default=False)
    residenza_ue = models.BooleanField("dati in UE", default=False)
    attivo = models.BooleanField("attivo", default=True)

    class Meta:
        verbose_name = "modello"
        verbose_name_plural = "modelli"
        ordering = ["provider__nome", "etichetta"]
        constraints = [models.UniqueConstraint(fields=["provider", "id_api"], name="ai_modello_unico")]

    def __str__(self):
        return f"{self.etichetta} ({self.provider})"

    def save(self, *args, **kwargs):
        if self.livello_chat:
            self.sceglibile = True                     # un modello con un livello si può scegliere
        super().save(*args, **kwargs)
        if self.livello_chat:                          # un solo modello per livello
            Modello.objects.filter(livello_chat=self.livello_chat).exclude(pk=self.pk).update(livello_chat="")

    def costo(self, uso):
        """Costo in dollari di un uso {input, output, cache_scrittura, cache_lettura} (token)."""
        from decimal import Decimal
        milione = Decimal(1_000_000)
        voci = [(uso.get("input", 0), self.prezzo_input), (uso.get("output", 0), self.prezzo_output),
                # un prezzo 0 (cache gratuita) è un prezzo: solo senza prezzo vale quello dell'input
                (uso.get("cache_scrittura", 0), self.prezzo_input if self.prezzo_cache_scrittura is None else self.prezzo_cache_scrittura),
                (uso.get("cache_lettura", 0), self.prezzo_input if self.prezzo_cache_lettura is None else self.prezzo_cache_lettura)]
        return sum((Decimal(n) * (p or 0) / milione for n, p in voci), Decimal(0))


class Profilo(models.Model):
    """Quale catena di modelli usare per un compito, per tutti o per un'app o un'azienda."""
    COMPITI = [("chat", "Chat e agente"), ("titoli", "Titoli delle chat"), ("riassunti", "Riassunti"),
               ("pianificate", "Attività pianificate"), ("classificazione", "Classificazione"),
               ("ricerca", "Ricerca approfondita"), ("voce", "Parla con Ada (conversazione a voce)")]
    EFFORT = [("", "Predefinito del modello"), ("low", "Basso"), ("medium", "Medio"), ("high", "Alto"),
              ("xhigh", "Molto alto"), ("max", "Massimo")]
    nome = models.CharField("nome", max_length=80)
    compito = models.CharField("compito", max_length=20, choices=COMPITI, default="chat")
    app = models.CharField("solo per l'app", max_length=31, blank=True, help_text="slug; vuoto = tutte")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True,
                                verbose_name="solo per l'azienda")
    effort = models.CharField("impegno di ragionamento", max_length=6, choices=EFFORT, blank=True)
    max_token = models.PositiveIntegerField("token massimi di risposta", default=16000)
    attivo = models.BooleanField("attivo", default=True)

    class Meta:
        verbose_name = "profilo"
        verbose_name_plural = "profili"
        ordering = ["compito", "app", "nome"]

    def __str__(self):
        return self.nome


class AnelloCatena(models.Model):
    """Un modello nella catena di un profilo: si prova in ordine, il successivo solo se il precedente fallisce
    prima di rispondere."""
    profilo = models.ForeignKey(Profilo, on_delete=models.CASCADE, related_name="catena", verbose_name="profilo")
    modello = models.ForeignKey(Modello, on_delete=models.PROTECT, verbose_name="modello")
    ordine = models.PositiveSmallIntegerField("ordine", default=1)

    class Meta:
        verbose_name = "modello della catena"
        verbose_name_plural = "catena dei modelli"
        ordering = ["ordine", "pk"]


class Turno(models.Model):
    """Un'esecuzione dell'assistente: dalla domanda alla risposta, con i passi, il costo e lo stato.
    `testo` cresce mentre il modello scrive (lo streaming lo segue); il resto è nel log degli eventi."""
    IN_CORSO, COMPLETATO, ERRORE, INTERROTTO, FERMATO = "in_corso", "completato", "errore", "interrotto", "fermato"
    STATI = [(IN_CORSO, "In corso"), (COMPLETATO, "Completato"), (ERRORE, "Errore"), (INTERROTTO, "Interrotto"),
             (FERMATO, "Fermato dall'utente")]
    # eliminando la conversazione il turno resta come riga di costo, svuotato del contenuto (ai.segnali)
    conversazione = models.ForeignKey(Conversazione, on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name="turni", verbose_name="conversazione")
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+",
                               verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.SET_NULL, null=True, blank=True, verbose_name="azienda")
    compito = models.CharField("compito", max_length=20, default="chat")
    voce = models.BooleanField("a voce", default=False,
                               help_text="da «Parla con Ada»: usa il profilo «voce» se c'è (conta comunque come chat)")
    web = models.BooleanField("ricerca sul web", default=True,
                              help_text="in chat solo se l'utente l'ha scelta per quel messaggio; le attività pianificate la usano se l'azienda l'ha accesa")
    stato = models.CharField("stato", max_length=10, choices=STATI, default=IN_CORSO)
    modello = models.ForeignKey(Modello, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="modello")
    testo = models.TextField("testo della risposta", blank=True)
    avanzamento = models.JSONField("avanzamento", default=list, blank=True)
    passi = models.PositiveSmallIntegerField("passi", default=0)
    uso = models.JSONField("token", default=dict, blank=True)
    costo = models.DecimalField("costo ($)", max_digits=12, decimal_places=6, default=0)
    costo_fornito = models.DecimalField("di cui sul piano ($)", max_digits=12, decimal_places=6, default=0,
                                        help_text="la parte del costo sui provider forniti con il piano: conta sulla quota della licenza")
    errore = models.TextField("errore", blank=True)
    richiesta_stop = models.BooleanField("stop richiesto", default=False)
    provenienza = models.JSONField("provenienza", default=dict, blank=True,
                                   help_text="strumenti usati, dati protetti, numeri non verificati, esito")
    iniziato = models.DateTimeField("iniziato il", auto_now_add=True)
    battito = models.DateTimeField("ultimo segno di vita", auto_now_add=True)
    finito = models.DateTimeField("finito il", null=True, blank=True)

    class Meta:
        verbose_name = "turno"
        verbose_name_plural = "turni"
        ordering = ["-pk"]
        indexes = [models.Index(fields=["azienda", "iniziato"])]

    def __str__(self):
        return f"Turno {self.pk} · {self.get_stato_display()}"

    @property
    def concluso(self):
        return self.stato != self.IN_CORSO

    def addebita(self, modello, uso):
        """Somma al turno i token e il costo di una chiamata al modello (`uso`: il dict di gateway.Uso)."""
        totale = dict(self.uso)
        for chiave, valore in uso.items():
            totale[chiave] = totale.get(chiave, 0) + valore
        costo = modello.costo(uso)
        self.uso, self.costo = totale, self.costo + costo
        if modello.provider.gestito:
            self.costo_fornito += costo


class Evento(models.Model):
    """Log in sola aggiunta della conversazione: ciò che il modello vede è ricostruito solo da qui."""
    UTENTE, ASSISTENTE, STRUMENTO, RIASSUNTO = "utente", "assistente", "strumento", "riassunto"
    TIPI = [(UTENTE, "Utente"), (ASSISTENTE, "Assistente"), (STRUMENTO, "Risultati degli strumenti"),
            (RIASSUNTO, "Riassunto della parte precedente")]
    conversazione = models.ForeignKey(Conversazione, on_delete=models.CASCADE, related_name="eventi")
    turno = models.ForeignKey(Turno, on_delete=models.CASCADE, null=True, blank=True, related_name="eventi")
    tipo = models.CharField("tipo", max_length=10, choices=TIPI)
    dati = models.JSONField("dati", default=dict)
    creato = models.DateTimeField("creato il", auto_now_add=True)

    class Meta:
        verbose_name = "evento"
        verbose_name_plural = "eventi"
        ordering = ["pk"]
        indexes = [models.Index(fields=["conversazione", "id"])]


class Proposta(models.Model):
    """Una modifica preparata dall'assistente che aspetta la conferma dell'utente. Alla conferma si esegue
    l'operazione salvata qui (strumento e argomenti), mai argomenti nuovi."""
    IN_ATTESA, ESEGUITA, ANNULLATA, FALLITA, SCADUTA = "in_attesa", "eseguita", "annullata", "fallita", "scaduta"
    STATI = [(IN_ATTESA, "In attesa di conferma"), (ESEGUITA, "Eseguita"), (ANNULLATA, "Annullata"),
             (FALLITA, "Non riuscita"), (SCADUTA, "Scaduta")]
    SCRITTURA, IRREVERSIBILE = "scrittura", "irreversibile"
    RISCHI = [(SCRITTURA, "Modifica"), (IRREVERSIBILE, "Irreversibile")]
    conversazione = models.ForeignKey(Conversazione, on_delete=models.CASCADE, related_name="proposte",
                                      verbose_name="conversazione")
    turno = models.ForeignKey(Turno, on_delete=models.SET_NULL, null=True, blank=True, related_name="proposte",
                              verbose_name="turno")
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+",
                               verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, verbose_name="azienda")
    strumento = models.CharField("strumento", max_length=80)
    argomenti = models.JSONField("argomenti", default=dict)
    titolo = models.CharField("titolo", max_length=250)
    dettagli = models.JSONField("dettagli", default=list, blank=True,
                                help_text='[{"campo", "prima", "dopo"}] mostrati nella scheda')
    riepilogo = models.TextField("riepilogo", blank=True)
    rischio = models.CharField("rischio", max_length=13, choices=RISCHI, default=SCRITTURA)
    impronta = models.JSONField("impronta del record", default=dict, blank=True)
    url = models.CharField("link", max_length=300, blank=True)
    stato = models.CharField("stato", max_length=10, choices=STATI, default=IN_ATTESA)
    esito = models.TextField("esito", blank=True)
    comunicata = models.BooleanField("esito comunicato all'assistente", default=False)
    creata = models.DateTimeField("creata il", auto_now_add=True)
    decisa = models.DateTimeField("decisa il", null=True, blank=True)

    class Meta:
        verbose_name = "proposta"
        verbose_name_plural = "proposte"
        ordering = ["pk"]

    def __str__(self):
        return self.titolo

    DURATA = timedelta(hours=24)                 # oltre, la proposta scade: i dati potrebbero essere cambiati

    @property
    def in_attesa(self):
        return self.stato == self.IN_ATTESA

    @property
    def scaduta(self):
        return self.in_attesa and timezone.now() - self.creata > self.DURATA

    @property
    def irreversibile(self):
        return self.rischio == self.IRREVERSIBILE


class Artifact(models.Model):
    """Grafico o tabella mostrato sotto una risposta: specifica scritta dal modello, dati calcolati dal codice
    (istantanea del momento). Salvato, resta nei pannelli della chat."""
    GRAFICO, TABELLA = "grafico", "tabella"
    TIPI = [(GRAFICO, "Grafico"), (TABELLA, "Tabella")]
    conversazione = models.ForeignKey(Conversazione, on_delete=models.CASCADE, null=True, blank=True,
                                      related_name="artifact", verbose_name="conversazione")
    turno = models.ForeignKey(Turno, on_delete=models.SET_NULL, null=True, blank=True, related_name="artifact",
                              verbose_name="turno")
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+",
                               verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, verbose_name="azienda")
    tipo = models.CharField("tipo", max_length=8, choices=TIPI)
    titolo = models.CharField("titolo", max_length=200)
    spec = models.JSONField("specifica", default=dict)
    dati = models.JSONField("dati (istantanea)", default=dict)
    salvato = models.BooleanField("salvato", default=False)
    condiviso_con = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="artifact_ai_condivisi",
                                           verbose_name="condiviso con", help_text="lo vedono con i dati che i loro permessi consentono")
    creato = models.DateTimeField("creato il", auto_now_add=True)
    aggiornato = models.DateTimeField("ricalcolato il", null=True, blank=True)

    class Meta:
        verbose_name = "grafico o tabella"
        verbose_name_plural = "grafici e tabelle"
        ordering = ["pk"]

    def __str__(self):
        return self.titolo


class Pianificata(models.Model):
    """Un'istruzione che l'assistente esegue da solo a intervalli (o prima degli eventi del calendario), con i
    permessi del proprietario. Il risultato va nella sua conversazione e, se scelto, in Discuss o per email."""
    ORE, GIORNI, MESE, EVENTI = "ore", "giorni", "mese", "eventi"
    RICORRENZE = [(GIORNI, "Nei giorni della settimana scelti"), (MESE, "Ogni mese"), (ORE, "Ogni N ore"),
                  (EVENTI, "Prima degli eventi del calendario")]
    GIORNI_SETTIMANA = [(0, "lunedì"), (1, "martedì"), (2, "mercoledì"), (3, "giovedì"), (4, "venerdì"),
                        (5, "sabato"), (6, "domenica")]
    MAX_ERRORI = 3
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pianificate_ai",
                               verbose_name="proprietario")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, verbose_name="azienda")
    nome = models.CharField("nome", max_length=120)
    istruzioni = models.TextField("istruzioni", help_text="cosa deve fare l'assistente, come in chat")
    ambito = models.CharField("solo per l'app", max_length=31, blank=True, help_text="slug; vuoto = tutte")
    ricorrenza = models.CharField("quando", max_length=6, choices=RICORRENZE, default=GIORNI)
    alle = models.TimeField("alle ore", null=True, blank=True, help_text="per giorni della settimana e mese")
    giorni = models.CharField("giorni della settimana", max_length=20, blank=True, default="0,1,2,3,4",
                              help_text="0 = lunedì … 6 = domenica, separati da virgole")
    giorno_mese = models.PositiveSmallIntegerField("giorno del mese", null=True, blank=True,
                                                   help_text="1-28; per «ogni mese»")
    ogni_ore = models.PositiveSmallIntegerField("ogni quante ore", null=True, blank=True)
    minuti_prima = models.PositiveSmallIntegerField("minuti prima dell'evento", null=True, blank=True)
    in_discuss = models.BooleanField("invia anche in Discuss", default=True)
    per_email = models.BooleanField("invia anche per email", default=False)
    # di default no (decisione del 29/11/2026): nessuno la guarda mentre gira, e una pagina letta sul web può dirle che
    # cosa fare. Vale solo se la ricerca sul web è accesa per l'azienda.
    web = models.BooleanField("può cercare sul web", default=False,
                              help_text="ricerca e lettura di pagine web, se accese per l'azienda; spenta, usa solo i dati del gestionale")
    attiva = models.BooleanField("attiva", default=True)
    prossima = models.DateTimeField("prossima esecuzione", null=True, blank=True)
    ultima = models.DateTimeField("ultima esecuzione", null=True, blank=True)
    esito = models.CharField("ultimo esito", max_length=300, blank=True)
    errori = models.PositiveSmallIntegerField("errori di fila", default=0)
    eventi_fatti = models.JSONField("eventi già preparati", default=list, blank=True, editable=False)
    conversazione = models.ForeignKey(Conversazione, on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name="+", verbose_name="conversazione")
    progetto = models.ForeignKey("ProgettoChat", on_delete=models.SET_NULL, null=True, blank=True, related_name="pianificate",
                                 verbose_name="area di lavoro", help_text="la sua chat sta nell'area di lavoro: istruzioni, file e record collegati valgono anche qui")
    creata = models.DateTimeField("creata il", auto_now_add=True)

    class Meta:
        verbose_name = "attività pianificata"
        verbose_name_plural = "attività pianificate"
        ordering = ["nome", "pk"]
        indexes = [models.Index(fields=["attiva", "prossima"])]

    def __str__(self):
        return self.nome

    def elenco_giorni(self):
        return sorted({int(g) for g in self.giorni.split(",") if g.strip().isdigit() and 0 <= int(g) <= 6})

    def frequenza(self):
        """La ricorrenza in italiano: «lun-ven alle 08:00», «ogni 2 ore», «il 1 di ogni mese alle 09:00»."""
        ora = f" alle {self.alle:%H:%M}" if self.alle else ""
        if self.ricorrenza == self.ORE:
            return f"ogni {self.ogni_ore or 1} ore" if (self.ogni_ore or 1) > 1 else "ogni ora"
        if self.ricorrenza == self.MESE:
            return f"il {self.giorno_mese or 1} di ogni mese{ora}"
        if self.ricorrenza == self.EVENTI:
            return f"{self.minuti_prima or 30} minuti prima di ogni evento del calendario"
        giorni = self.elenco_giorni()
        nomi = dict(self.GIORNI_SETTIMANA)
        if giorni == list(range(7)):
            testo = "ogni giorno"
        elif giorni == list(range(5)):
            testo = "dal lunedì al venerdì"
        elif len(giorni) == 1:
            testo = f"ogni {nomi[giorni[0]]}"
        else:
            testo = "ogni " + ", ".join(nomi[g] for g in giorni[:-1]) + f" e {nomi[giorni[-1]]}"
        return testo + ora


class Frammento(models.Model):
    """Un pezzo di testo indicizzato per la ricerca dell'assistente: un record, una nota del chatter o un pezzo di
    documento. Il record d'origine serve ai permessi: si mostra solo se la sua ModelView lo fa vedere all'utente."""
    RECORD, NOTA, DOCUMENTO = "record", "nota", "documento"
    FONTI = [(RECORD, "Record"), (NOTA, "Nota o messaggio"), (DOCUMENTO, "Documento")]
    fonte = models.CharField("fonte", max_length=10, choices=FONTI)
    content_type = models.ForeignKey("contenttypes.ContentType", on_delete=models.CASCADE, related_name="+")
    object_id = models.PositiveBigIntegerField()
    chiave = models.CharField("chiave", max_length=40, help_text="es. il pezzo del documento o la nota")
    pagina = models.PositiveIntegerField("pagina", null=True, blank=True, help_text="la pagina del PDF da cui viene il pezzo")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, verbose_name="azienda")
    titolo = models.CharField("titolo", max_length=250)
    testo = models.TextField("testo")
    impronta = models.CharField("impronta", max_length=40)
    vettore = models.BinaryField("vettore", null=True, blank=True)
    parole = models.TextField("parole", blank=True, default="",
                              help_text="le parole di titolo e testo come le confronta la ricerca (radici, codici "
                                        "interi), separate da spazi e con uno spazio in testa e in coda")
    data = models.DateField("data", null=True, blank=True,
                            help_text="la data del record (es. della fattura), della nota o del caricamento del documento")
    contatto_id = models.PositiveBigIntegerField("cliente o fornitore", null=True, blank=True, db_index=True,
                                                 help_text="il contatto a cui è legato il record, la nota o il documento")
    tipo_documento = models.CharField("tipo di documento", max_length=250, blank=True,
                                      help_text="la cartella e i tag del documento")
    aggiornato = models.DateTimeField("aggiornato il", auto_now=True)

    class Meta:
        verbose_name = "frammento"
        verbose_name_plural = "frammenti"
        constraints = [models.UniqueConstraint(fields=["fonte", "content_type", "object_id", "chiave"],
                                               name="ai_frammento_unico")]
        indexes = [models.Index(fields=["azienda", "fonte"]), models.Index(fields=["azienda", "data"])]

    def __str__(self):
        return self.titolo

    def save(self, *args, **kwargs):
        """Le parole seguono sempre titolo e testo, anche per un frammento creato fuori dall'indicizzazione."""
        campi = kwargs.get("update_fields")
        if campi is None or {"titolo", "testo"} & set(campi):
            from .radici import campo
            self.parole = campo(self.titolo, self.testo)
            if campi is not None:
                kwargs["update_fields"] = {*campi, "parole"}
        super().save(*args, **kwargs)


class IndiceDocumento(models.Model):
    """Com'è andata l'indicizzazione di un documento dell'app Documenti: dice chi carica una scansione senza testo o
    un file protetto che l'assistente non lo può leggere, e tiene il riassunto del documento (se acceso)."""
    IN_CODA, INDICIZZATO, PARZIALE, SENZA_TESTO = "in_coda", "indicizzato", "parziale", "senza_testo"
    NON_SUPPORTATO, ILLEGGIBILE, VUOTO, ESCLUSO = "non_supportato", "illeggibile", "vuoto", "escluso"
    STATI = [(IN_CODA, "In coda"), (INDICIZZATO, "Indicizzato"), (PARZIALE, "Indicizzato in parte (troppo lungo)"),
             (SENZA_TESTO, "Senza testo (scansione?)"), (NON_SUPPORTATO, "Tipo di file non letto"),
             (ILLEGGIBILE, "Illeggibile o protetto"), (VUOTO, "Senza file"), (ESCLUSO, "Escluso dall'assistente")]
    documento_id = models.PositiveBigIntegerField("documento", unique=True)
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, verbose_name="azienda")
    nome = models.CharField("nome del file", max_length=200)
    stato = models.CharField("stato", max_length=15, choices=STATI, default=IN_CODA)
    messaggio = models.CharField("dettaglio", max_length=250, blank=True)
    pagine = models.PositiveIntegerField("pagine", null=True, blank=True)
    caratteri = models.PositiveIntegerField("caratteri letti", default=0)
    frammenti = models.PositiveIntegerField("frammenti", default=0)
    impronta = models.CharField("impronta del testo", max_length=40, blank=True)
    riassunto = models.TextField("riassunto", blank=True)
    impronta_riassunto = models.CharField(max_length=40, blank=True, editable=False,
                                          help_text="l'impronta del testo dell'ultimo tentativo di riassunto")
    aggiornato = models.DateTimeField("aggiornato il", auto_now=True)

    class Meta:
        verbose_name = "documento nell'indice"
        verbose_name_plural = "documenti nell'indice"
        ordering = ["-aggiornato"]
        indexes = [models.Index(fields=["azienda", "stato"])]

    def __str__(self):
        return self.nome

    @property
    def leggibile(self):
        return self.stato in (self.INDICIZZATO, self.PARZIALE)


class OblioDocumento(models.Model):
    """Registro di «Fai dimenticare ad Ada» e delle riammissioni: chi, quando, perché, quanto è stato tolto. Mai il
    testo del documento."""
    DIMENTICATO, RIAMMESSO = "dimenticato", "riammesso"
    AZIONI = [(DIMENTICATO, "Dimenticato"), (RIAMMESSO, "Riammesso")]
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, verbose_name="azienda")
    documento_id = models.PositiveBigIntegerField("documento")
    nome = models.CharField("documento", max_length=200)
    azione = models.CharField("azione", max_length=11, choices=AZIONI, default=DIMENTICATO)
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+",
                               verbose_name="chi")
    motivo = models.CharField("motivo", max_length=300, blank=True)
    creato = models.DateTimeField("il", auto_now_add=True)
    frammenti = models.PositiveIntegerField("pezzi tolti dall'indice", default=0)
    chat = models.PositiveIntegerField("chat ripulite", default=0)
    risultati = models.PositiveIntegerField("letture tolte dalle chat", default=0)
    risposte = models.PositiveIntegerField("risposte sostituite", default=0)
    riassunti = models.PositiveIntegerField("riassunti delle chat tolti", default=0)
    documenti_chat = models.PositiveIntegerField("documenti accanto a quelle chat (da controllare)", default=0)

    class Meta:
        verbose_name = "documento dimenticato"
        verbose_name_plural = "documenti dimenticati"
        ordering = ["-creato"]

    def __str__(self):
        return f"{self.nome} · {self.get_azione_display().lower()}"


class Licenza(models.Model):
    """File di licenza caricato (JSON firmato da ICHNOBYTE): vale l'ultimo caricato."""
    testo = models.TextField("licenza")
    caricata_il = models.DateTimeField("caricata il", auto_now_add=True)
    caricata_da = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="+", verbose_name="caricata da")

    class Meta:
        verbose_name = "licenza"
        verbose_name_plural = "licenze"
        ordering = ["-pk"]


class ValutazioneRisposta(models.Model):
    """Il pollice su una risposta: chi lo mette sa che la risposta e la domanda diventano visibili agli amministratori."""
    messaggio = models.OneToOneField(MessaggioChat, on_delete=models.CASCADE, related_name="valutazione", verbose_name="risposta")
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="azienda")
    voto = models.SmallIntegerField("voto", choices=[(1, "Utile"), (-1, "Da migliorare")])
    commento = models.CharField("commento", max_length=500, blank=True)
    creata = models.DateTimeField("data", auto_now=True)

    class Meta:
        verbose_name = "valutazione"
        verbose_name_plural = "valutazioni"
        ordering = ["-creata", "-pk"]

    def __str__(self):
        return f"{self.get_voto_display()}: {self.messaggio.testo[:40]}"

    @property
    def domanda(self):
        """La domanda a cui rispondeva."""
        voce = MessaggioChat.objects.filter(conversazione_id=self.messaggio.conversazione_id, ruolo=MessaggioChat.UTENTE, pk__lt=self.messaggio_id).order_by("-pk").first()
        return voce.testo if voce else ""


class MemoriaUtente(models.Model):
    """Una cosa da ricordare tra le chat: di una persona in una azienda, confermata da lei, cancellabile quando vuole."""
    LUNGHEZZA = 500
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memorie_ai", verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, related_name="+", verbose_name="azienda")
    testo = models.CharField("da ricordare", max_length=LUNGHEZZA)
    creata = models.DateTimeField("creata il", auto_now_add=True)

    class Meta:
        verbose_name = "ricordo"
        verbose_name_plural = "memoria"
        ordering = ["-pk"]

    def __str__(self):
        return self.testo[:60]



class PrimoAccesso(models.Model):
    """Il primo accesso guidato alla chat di una persona (uno per utente, non per azienda): che cosa ha già chiuso o
    visto. Chi usava la chat prima che ci fosse lo trova tutto chiuso (ai.primo_accesso.stato)."""
    utente = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="primo_accesso_ai",
                                  verbose_name="utente")
    creato = models.DateTimeField("creato il", auto_now_add=True)
    benvenuto_chiuso = models.DateTimeField("benvenuto chiuso il", null=True, blank=True)
    giro_visto = models.DateTimeField("giro guidato visto il", null=True, blank=True)
    preferenze_fatte = models.DateTimeField("preferenze salvate il", null=True, blank=True)
    primi_passi_finiti = models.DateTimeField("primi passi finiti il", null=True, blank=True)
    primi_passi_nascosti = models.BooleanField("primi passi nascosti", default=False)
    suggerimenti_visti = models.JSONField("suggerimenti già visti", default=list, blank=True)
    preferenze = models.JSONField("preferenze", default=dict, blank=True,
                                  help_text='{"occupazione", "risposte", "tu_lei", "ricordi": {"<azienda>": [id, …]}}')

    class Meta:
        verbose_name = "primo accesso alla chat"
        verbose_name_plural = "primi accessi alla chat"

    def __str__(self):
        return f"primo accesso di {self.utente}"

class ProgettoChat(models.Model):
    """Un gruppo di chat con istruzioni e file propri: personale, come le chat."""
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="progetti_ai", verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, related_name="+", verbose_name="azienda")
    nome = models.CharField("nome", max_length=80)
    istruzioni = models.TextField("istruzioni", blank=True, help_text="valgono per tutte le chat dell'area di lavoro")
    # cartella dell'app Documenti (se installata): numero e non chiave esterna, perché ai non dipende da documenti
    cartella_documenti = models.PositiveIntegerField("cartella dei Documenti", null=True, blank=True)
    ambito = models.CharField("app predefinita", max_length=31, blank=True,
                              help_text="le chat nuove dell'area partono limitate a questa app (si cambia dalla casella)")
    app_collegate = models.JSONField("app collegate", default=list, blank=True,
                                     help_text="nelle app scelte compare «Aree di lavoro» con quest'area; Ada lavora di preferenza con loro")
    personale = models.BooleanField("area personale", default=False, editable=False,
                                    help_text="l'area di ognuno: privata, non si elimina; il nome si cambia")
    suggerimenti_propri = models.BooleanField("suggerimenti propri", default=False, editable=False,
                                              help_text="l'area ha la sua lista di suggerimenti (anche vuota): i "
                                                        "predefiniti non riempiono più i posti liberi")
    creato = models.DateTimeField("creato il", auto_now_add=True)

    class Meta:
        verbose_name = "area di lavoro"
        verbose_name_plural = "aree di lavoro"
        ordering = ["nome", "pk"]

    def __str__(self):
        return self.nome


class ServerMCP(models.Model):
    """Un sistema esterno di cui Ada può usare gli strumenti (MCP). Lo collega e lo rivede un amministratore."""
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, related_name="+", verbose_name="azienda")
    nome = models.CharField("nome", max_length=80, help_text="es. Gestionale del cliente")
    url = models.CharField("indirizzo MCP", max_length=300, help_text="es. https://crm.esempio.it/mcp")
    token_cifrato = models.TextField(blank=True, editable=False)
    rete_interna = models.BooleanField("nella rete del cliente", default=False,
                                       help_text="permette http e indirizzi privati: solo per sistemi interni di cui ti fidi")
    attivo = models.BooleanField("attivo", default=True)
    strumenti = models.JSONField("strumenti", default=list, blank=True, editable=False)
    aggiornato = models.DateTimeField("strumenti letti il", null=True, blank=True, editable=False)
    ultimo_errore = models.CharField("ultimo errore", max_length=300, blank=True, editable=False)

    class Meta:
        verbose_name = "server MCP"
        verbose_name_plural = "server MCP"
        ordering = ["nome", "pk"]
        permissions = [("usa_servermcp", "Usa in chat gli strumenti dei sistemi esterni")]

    def __str__(self):
        return self.nome

    def token(self):
        from core import cifratura
        return cifratura.decifra(self.token_cifrato)


class DocumentoChat(models.Model):
    """Un testo lungo che Ada e l'utente scrivono insieme, aperto accanto alla chat. Ogni modifica è una versione."""
    conversazione = models.ForeignKey(Conversazione, on_delete=models.CASCADE, related_name="documenti", verbose_name="conversazione")
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+", verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, verbose_name="azienda")
    titolo = models.CharField("titolo", max_length=200)
    testo = models.TextField("testo", blank=True)
    versione = models.PositiveIntegerField("versione", default=1)
    salvato = models.BooleanField("salvato", default=False)
    condiviso_con = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="documenti_ai_condivisi",
                                           verbose_name="condiviso con", help_text="lo leggono e lo scaricano, non lo modificano")
    creato = models.DateTimeField("creato il", auto_now_add=True)
    aggiornato = models.DateTimeField("modificato il", auto_now=True)

    class Meta:
        verbose_name = "documento della chat"
        verbose_name_plural = "documenti della chat"
        ordering = ["pk"]

    def __str__(self):
        return self.titolo


class VersioneDocumento(models.Model):
    ADA, UTENTE = "ada", "utente"
    documento = models.ForeignKey(DocumentoChat, on_delete=models.CASCADE, related_name="versioni", verbose_name="documento")
    numero = models.PositiveIntegerField("numero")
    testo = models.TextField("testo", blank=True)
    autore = models.CharField("autore", max_length=6, choices=[(ADA, "Ada"), (UTENTE, "Utente")])
    turno = models.ForeignKey(Turno, on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="turno")
    creata = models.DateTimeField("creata il", auto_now_add=True)

    class Meta:
        verbose_name = "versione del documento"
        verbose_name_plural = "versioni del documento"
        ordering = ["-numero"]
        constraints = [models.UniqueConstraint(fields=["documento", "numero"], name="ai_versione_documento_unica")]


class ServizioVoce(models.Model):
    """Un servizio vocale: legge ad alta voce le risposte (Kokoro sui nostri server o un fornitore cloud) oppure
    trascrive il parlato in cloud (Mistral Voxtral, OVH Whisper), più veloce del Whisper locale."""
    KOKORO, CARTESIA, MISTRAL, AZURE, GEMINI, OVH = "kokoro", "cartesia", "mistral", "azure", "gemini", "ovh"
    TIPI = [(KOKORO, "Kokoro (locale, sui nostri server)"), (CARTESIA, "Cartesia"), (MISTRAL, "Mistral (Voxtral)"),
            (AZURE, "Azure AI Speech"), (GEMINI, "Google Gemini TTS"), (OVH, "OVH AI Endpoints (Whisper)")]
    LETTURA, TRASCRIZIONE = "lettura", "trascrizione"
    USI = [(LETTURA, "Lettura delle risposte"), (TRASCRIZIONE, "Trascrizione del parlato")]
    PER_USO = {LETTURA: {KOKORO, CARTESIA, MISTRAL, AZURE, GEMINI}, TRASCRIZIONE: {MISTRAL, OVH}}
    MODELLI_TRASCRIZIONE = {MISTRAL: "voxtral-mini-latest", OVH: "whisper-large-v3-turbo"}
    PREDEFINITI = {                                      # modello, voce italiana, voce inglese
        KOKORO: ("speaches-ai/Kokoro-82M-v1.0-ONNX", "if_sara", "af_heart"),
        CARTESIA: ("sonic-3.6", "", ""),
        MISTRAL: ("voxtral-mini-tts-3-0", "voice_482", "gb_jane_neutral"),
        AZURE: ("", "it-IT-IsabellaNeural", "en-US-JennyNeural"),
        GEMINI: ("gemini-3.1-flash-tts-preview", "Kore", "Kore"),
    }
    nome = models.CharField("nome", max_length=80)
    tipo = models.CharField("tipo", max_length=10, choices=TIPI)
    uso = models.CharField("uso", max_length=12, choices=USI, default=LETTURA,
                           help_text="trascrizione: Mistral o OVH, al posto del Whisper locale (con il consenso dell'azienda)")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, related_name="+",
                                verbose_name="azienda", help_text="vuota = per tutte le aziende")
    chiave_cifrata = models.TextField(blank=True, editable=False)
    regione = models.CharField("regione Azure", max_length=40, blank=True, help_text="solo Azure, es. westeurope")
    modello = models.CharField("modello", max_length=100, blank=True, help_text="vuoto = quello consigliato")
    voce_it = models.CharField("voce italiana", max_length=100, blank=True, help_text="vuota = quella consigliata")
    voce_en = models.CharField("voce inglese", max_length=100, blank=True, help_text="vuota = quella consigliata")
    prezzo = models.DecimalField("prezzo ($)", max_digits=10, decimal_places=4, null=True, blank=True,
                                 help_text="lettura: dollari per milione di caratteri letti; trascrizione: dollari per minuto di audio. "
                                           "Con il prezzo ogni chiamata entra nei Consumi, nel tetto di spesa dell'azienda e nella quota "
                                           "della voce della licenza. Vuoto = non si conta (chiave del cliente)")
    compresi_nel_piano = models.PositiveBigIntegerField(
        "compresi al mese nel piano del fornitore", null=True, blank=True,
        help_text="lettura: caratteri; trascrizione: minuti. Avvicinandosi a questo numero arriva un avviso al Global Admin, "
                  "prima che il fornitore applichi il sovrapprezzo. Vuoto = nessun avviso")
    attivo = models.BooleanField("attivo", default=True)

    class Meta:
        verbose_name = "servizio voce"
        verbose_name_plural = "servizi voce"
        ordering = ["nome", "pk"]

    def __str__(self):
        return self.nome

    @property
    def locale(self):
        return self.tipo == self.KOKORO

    def valore(self, campo):
        """modello, voce_it o voce_en: quello scelto o quello consigliato per il tipo."""
        indice = {"modello": 0, "voce_it": 1, "voce_en": 2}[campo]
        if self.uso == self.TRASCRIZIONE:
            return getattr(self, campo) or (self.MODELLI_TRASCRIZIONE.get(self.tipo, "") if campo == "modello" else "")
        return getattr(self, campo) or self.PREDEFINITI.get(self.tipo, ("", "", ""))[indice]

    def chiave(self):
        from core import cifratura
        return cifratura.decifra(self.chiave_cifrata) if self.chiave_cifrata else ""

    @property
    def unita(self):
        """Ciò che il fornitore conta: i caratteri letti o i secondi di audio trascritti."""
        return "secondi" if self.uso == self.TRASCRIZIONE else "caratteri"

    def costo_di(self, quantita):
        """Il costo in dollari di `quantita` caratteri letti (prezzo per milione) o secondi trascritti (prezzo al minuto)."""
        from decimal import Decimal
        if not self.prezzo:
            return Decimal(0)
        divisore = Decimal(60) if self.uso == self.TRASCRIZIONE else Decimal(1_000_000)
        return (Decimal(quantita) * self.prezzo / divisore).quantize(Decimal("0.000001"))


class Apertura(models.Model):
    """La frase con cui Ada apre «Parla con Ada» quando qualcuno si collega: la compone il server dai dati (ai.apertura),
    mai il modello. Resta due giorni, il tempo che serve a non ripetere la stessa cosa nella giornata."""
    GIORNO, APPUNTAMENTO, SOSPESO, RIPRENDI = "giorno", "appuntamento", "sospeso", "riprendi"
    TIPI = [(GIORNO, "Saluto del giorno"), (APPUNTAMENTO, "Appuntamento vicino"), (SOSPESO, "Modifica in sospeso"),
            (RIPRENDI, "Conversazione da riprendere")]
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+", verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, related_name="+",
                                verbose_name="azienda")
    tipo = models.CharField("tipo", max_length=12, choices=TIPI)
    testo = models.TextField("testo")
    riferimento = models.CharField("riferimento", max_length=40, blank=True,
                                   help_text="l'appuntamento, la modifica o la conversazione di cui parla: non si ripete")
    conversazione = models.ForeignKey(Conversazione, on_delete=models.CASCADE, null=True, blank=True, related_name="+",
                                      verbose_name="conversazione", help_text="quella da riprendere o con la modifica in sospeso")
    creata = models.DateTimeField("creata il", default=timezone.now)
    detta = models.DateTimeField("detta il", null=True, blank=True,
                                 help_text="quando l'utente l'ha sentita o le ha risposto; vuota = pagina aperta e richiusa")

    class Meta:
        verbose_name = "apertura di Parla con Ada"
        verbose_name_plural = "aperture di Parla con Ada"
        ordering = ["-pk"]
        indexes = [models.Index(fields=["utente", "detta"])]

    def __str__(self):
        return self.testo[:60]


class CollegamentoProgetto(models.Model):
    """Un record del gestionale (commessa, cliente, opportunità, campagna, ticket...) legato a un progetto della chat:
    Ada lo riceve come contesto in tutte le chat del progetto, e dal record si torna al progetto."""
    progetto = models.ForeignKey(ProgettoChat, on_delete=models.CASCADE, related_name="collegamenti", verbose_name="progetto")
    content_type = models.ForeignKey("contenttypes.ContentType", on_delete=models.CASCADE, related_name="+")
    object_id = models.PositiveBigIntegerField()
    creato = models.DateTimeField("collegato il", auto_now_add=True)

    class Meta:
        verbose_name = "collegamento dell'area di lavoro"
        verbose_name_plural = "collegamenti dell'area di lavoro"
        ordering = ["pk"]
        constraints = [models.UniqueConstraint(fields=["progetto", "content_type", "object_id"], name="ai_collegamento_unico")]



class MembroArea(models.Model):
    """Un collega con cui è condivisa un'area di lavoro: usa istruzioni, file, cartella e record collegati e apre chat
    nell'area. Le sue chat restano sue, salvo quelle che condivide. Le impostazioni le cambia solo chi ha creato l'area."""
    progetto = models.ForeignKey(ProgettoChat, on_delete=models.CASCADE, related_name="membri", verbose_name="area di lavoro")
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="aree_condivise", verbose_name="utente")
    aggiunto = models.DateTimeField("aggiunto il", auto_now_add=True)

    class Meta:
        verbose_name = "membro dell'area di lavoro"
        verbose_name_plural = "membri dell'area di lavoro"
        ordering = ["pk"]
        constraints = [models.UniqueConstraint(fields=["progetto", "utente"], name="ai_membro_area_unico")]


class SuggerimentoArea(models.Model):
    """Una domanda pronta sotto la casella della chat, propria di un'area di lavoro: sotto la casella si vede il titolo,
    Ada riceve il testo. La lista la cambia chi ha creato l'area; i membri la usano."""
    area = models.ForeignKey(ProgettoChat, on_delete=models.CASCADE, related_name="suggerimenti", verbose_name="area di lavoro")
    titolo = models.CharField("titolo", max_length=60, help_text="quello che si vede sotto la casella")
    testo = models.TextField("testo", help_text="quello che va nella casella e che riceve Ada")
    ordine = models.PositiveIntegerField("ordine", default=0)
    invia_subito = models.BooleanField("invia subito", default=False,
                                       help_text="un clic lo manda ad Ada, senza passare dalla casella")

    class Meta:
        verbose_name = "suggerimento dell'area"
        verbose_name_plural = "suggerimenti dell'area"
        ordering = ["ordine", "pk"]

    def __str__(self):
        return self.titolo


class SuggerimentoNascosto(models.Model):
    """Una domanda che l'utente non vuole più tra le sue più usate in un'area (la chiave è quella di
    ai.suggerimenti.chiave: il testo normalizzato, in sha256)."""
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+", verbose_name="utente")
    area = models.ForeignKey(ProgettoChat, on_delete=models.CASCADE, related_name="+", verbose_name="area di lavoro")
    chiave = models.CharField("chiave", max_length=64)

    class Meta:
        verbose_name = "suggerimento nascosto"
        verbose_name_plural = "suggerimenti nascosti"
        constraints = [models.UniqueConstraint(fields=["utente", "area", "chiave"], name="ai_suggerimento_nascosto_unico")]


class AreaCorrente(models.Model):
    """L'area di lavoro su cui l'utente sta lavorando in un'azienda: le chat nuove nascono lì."""
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+", verbose_name="utente")
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, related_name="+", verbose_name="azienda")
    area = models.ForeignKey(ProgettoChat, on_delete=models.CASCADE, related_name="+", verbose_name="area")
    aggiornata = models.DateTimeField("aggiornata il", auto_now=True)

    class Meta:
        verbose_name = "area corrente"
        verbose_name_plural = "aree correnti"
        constraints = [models.UniqueConstraint(fields=["utente", "azienda"], name="ai_area_corrente_unica")]


class StrumentoSpento(models.Model):
    """Uno strumento dell'assistente spento a mano (pagina «Strumenti»): per tutta l'istanza (azienda vuota, solo il
    Global Admin) o per un'azienda. Spegnere toglie e basta: uno strumento fuori licenza non si riaccende da qui."""
    nome = models.CharField("strumento", max_length=80)
    azienda = models.ForeignKey("core.Azienda", on_delete=models.CASCADE, null=True, blank=True, related_name="+",
                                verbose_name="azienda", help_text="vuota = per tutta l'istanza")
    spento_da = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name="+", verbose_name="spento da")
    spento_il = models.DateTimeField("spento il", auto_now_add=True)

    class Meta:
        verbose_name = "strumento spento"
        verbose_name_plural = "strumenti spenti"
        ordering = ["nome"]
        constraints = [
            models.UniqueConstraint(fields=["nome", "azienda"], name="ai_strumento_spento_azienda"),
            models.UniqueConstraint(fields=["nome"], condition=models.Q(azienda__isnull=True), name="ai_strumento_spento_istanza"),
        ]

    def __str__(self):
        return f"{self.nome} · {self.azienda or 'tutta l’istanza'}"


class AnalisiDatiPersonali(models.Model):
    """L'esito dell'analisi dei dati personali di un testo, per impronta: solo posizioni ed etichette, mai i valori.
    Lo ritrova ogni processo, anche dopo un riavvio (prima stava solo nella memoria del processo, e un aggiornamento
    faceva rianalizzare tutta la storia delle chat)."""
    impronta = models.CharField("impronta", max_length=40, unique=True)
    spans = models.JSONField("dati trovati", default=list)
    creata = models.DateTimeField("creata il", auto_now_add=True)

    class Meta:
        verbose_name = "analisi dei dati personali"
        verbose_name_plural = "analisi dei dati personali"
