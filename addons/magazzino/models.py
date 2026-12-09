from decimal import Decimal

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from core.mixins import AziendaMixin, ProprietaMixin


class Magazzino(AziendaMixin):
    nome = models.CharField("nome", max_length=80)
    indirizzo = models.CharField("indirizzo", max_length=200, blank=True)
    predefinito = models.BooleanField("predefinito", default=False)

    class Meta(AziendaMixin.Meta):
        verbose_name = "magazzino"
        verbose_name_plural = "magazzini"
        ordering = ["-predefinito", "nome"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.predefinito:                        # uno solo per azienda, come le ubicazioni predefinite
            Magazzino.objects.filter(azienda_id=self.azienda_id, predefinito=True).exclude(pk=self.pk).update(predefinito=False)

    def __str__(self):
        return self.nome

    @classmethod
    def predefinito_per(cls, azienda):
        m = cls.objects.filter(azienda=azienda).order_by("-predefinito", "pk").first()
        return m or cls.objects.create(azienda=azienda, nome="Magazzino principale", predefinito=True)


class Ubicazione(AziendaMixin):
    """Zona, scaffale o cella di un magazzino, ad albero (es. A → A-01 → A-01-3)."""
    magazzino = models.ForeignKey(Magazzino, on_delete=models.CASCADE, related_name="ubicazioni", verbose_name="magazzino")
    padre = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True, related_name="figlie",
                              verbose_name="dentro a")
    codice = models.CharField("codice", max_length=30, help_text="es. A-01-3")
    nome = models.CharField("descrizione", max_length=80, blank=True, help_text="es. Scaffale 1, ripiano 3")
    predefinita = models.BooleanField("predefinita", default=False,
                                      help_text="dove vanno i carichi senza ubicazione (le uscite partono da dove ce n'è di più)")
    quarantena = models.BooleanField("quarantena", default=False,
                                     help_text="la merce qui aspetta il controllo qualità: non esce con le consegne")
    attiva = models.BooleanField("attiva", default=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "ubicazione"
        verbose_name_plural = "ubicazioni"
        ordering = ["magazzino__nome", "codice"]
        constraints = [models.UniqueConstraint(fields=["magazzino", "codice"], name="magazzino_ubicazione_unica")]

    def __str__(self):
        return f"{self.magazzino} · {self.codice}"

    @property
    def percorso(self):
        nodi, nodo, visti = [], self, set()
        while nodo is not None and nodo.pk not in visti:
            visti.add(nodo.pk)
            nodi.append(nodo.codice)
            nodo = nodo.padre
        return " / ".join(reversed(nodi))

    def clean(self):
        if self.padre_id:
            if self.padre.magazzino_id != self.magazzino_id:
                raise ValidationError({"padre": "L'ubicazione che la contiene deve essere nello stesso magazzino."})
            nodo, visti = self.padre, set()
            while nodo is not None:
                if nodo.pk == self.pk or nodo.pk in visti:
                    raise ValidationError({"padre": "Un'ubicazione non può stare dentro sé stessa."})
                visti.add(nodo.pk)
                nodo = nodo.padre
        if self.magazzino_id and self.azienda_id and self.magazzino.azienda_id != self.azienda_id:
            raise ValidationError({"magazzino": "Magazzino di un'altra azienda."})

    def save(self, *args, **kwargs):
        if self.magazzino_id and not self.azienda_id:
            self.azienda_id = self.magazzino.azienda_id
        super().save(*args, **kwargs)
        if self.predefinita:
            Ubicazione.objects.filter(magazzino=self.magazzino, predefinita=True).exclude(pk=self.pk).update(predefinita=False)

    @classmethod
    def predefinita_di(cls, magazzino):
        return cls.objects.filter(magazzino=magazzino, predefinita=True, attiva=True).first()


class Tracciamento(models.Model):
    """Se il bene si segue per lotto o per numero di serie (di base no)."""
    NESSUNO, LOTTO, SERIALE = "", "lotto", "seriale"
    prodotto = models.OneToOneField("prodotti.Prodotto", on_delete=models.CASCADE, related_name="tracciamento",
                                    verbose_name="prodotto")
    tipo = models.CharField("tracciamento", max_length=10, blank=True,
                            choices=[(NESSUNO, "Nessuno"), (LOTTO, "Per lotto"), (SERIALE, "Per numero di serie")])
    scadenza = models.BooleanField("con data di scadenza", default=False)

    class Meta:
        verbose_name = "tracciamento"
        verbose_name_plural = "tracciamenti"

    def __str__(self):
        return f"{self.prodotto}: {self.get_tipo_display()}"


def tracciamento(prodotto):
    t = getattr(prodotto, "tracciamento", None)
    return t.tipo if t is not None else ""


class Lotto(AziendaMixin):
    """Un lotto o un numero di serie di un bene. Il seriale è un lotto da una unità."""
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, related_name="lotti", verbose_name="prodotto")
    codice = models.CharField("codice", max_length=60)
    seriale = models.BooleanField("numero di serie", default=False, editable=False)
    scadenza = models.DateField("scadenza", null=True, blank=True)
    note = models.TextField("note", blank=True)
    creato = models.DateTimeField("creato il", auto_now_add=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "lotto o seriale"
        verbose_name_plural = "lotti e seriali"
        ordering = ["prodotto__nome", "scadenza", "codice"]
        constraints = [models.UniqueConstraint(fields=["prodotto", "codice"], name="magazzino_lotto_unico")]

    def __str__(self):
        return f"{self.codice} · {self.prodotto}"

    def save(self, *args, **kwargs):
        if self.prodotto_id and not self.azienda_id:
            self.azienda_id = self.prodotto.azienda_id
        if self._state.adding:
            self.seriale = tracciamento(self.prodotto) == Tracciamento.SERIALE
        super().save(*args, **kwargs)


class Movimento(AziendaMixin):
    CARICO, SCARICO, RETTIFICA, TRASFERIMENTO = "carico", "scarico", "rettifica", "trasferimento"
    TIPI = [(CARICO, "Carico"), (SCARICO, "Scarico"), (RETTIFICA, "Rettifica"), (TRASFERIMENTO, "Trasferimento")]
    data = models.DateTimeField("data", default=timezone.now)
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, related_name="movimenti",
                                 verbose_name="prodotto")
    magazzino = models.ForeignKey(Magazzino, on_delete=models.PROTECT, related_name="movimenti", verbose_name="magazzino")
    ubicazione = models.ForeignKey(Ubicazione, on_delete=models.PROTECT, null=True, blank=True, related_name="movimenti",
                                   verbose_name="ubicazione")
    lotto = models.ForeignKey(Lotto, on_delete=models.PROTECT, null=True, blank=True, related_name="movimenti",
                              verbose_name="lotto o seriale")
    quantita = models.DecimalField("quantità", max_digits=14, decimal_places=3,
                                   help_text="positiva = entra, negativa = esce")
    tipo = models.CharField("tipo", max_length=14, choices=TIPI, default=RETTIFICA)
    causale = models.CharField("causale", max_length=200, blank=True)
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True, editable=False)
    object_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)
    documento = GenericForeignKey("content_type", "object_id")
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name="+", editable=False)
    costo_unitario = models.DecimalField("costo unitario (€)", max_digits=14, decimal_places=4, null=True, blank=True,
                                         help_text="per un carico a mano; vuoto = il costo attuale del prodotto")
    valore = models.DecimalField("valore (€)", max_digits=14, decimal_places=2, null=True, blank=True, editable=False)
    costo_fissato = models.BooleanField("costo dato all'entrata", default=False, editable=False,
                                        help_text="il costo viene dall'acquisto o da chi ha fatto il carico: il ricalcolo non lo cambia")

    class Meta(AziendaMixin.Meta):
        verbose_name = "movimento"
        verbose_name_plural = "movimenti"
        ordering = ["-data", "-pk"]
        indexes = [models.Index(fields=["prodotto", "magazzino"])]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.quantita} {self.prodotto}"

    def clean(self):
        if self.quantita == 0:
            raise ValidationError({"quantita": "La quantità non può essere zero."})
        if self.prodotto_id and self.prodotto.tipo != "bene":
            raise ValidationError({"prodotto": "I servizi non si movimentano a magazzino."})
        if self.ubicazione_id and self.magazzino_id and self.ubicazione.magazzino_id != self.magazzino_id:
            raise ValidationError({"ubicazione": "L'ubicazione è di un altro magazzino."})
        if self.lotto_id and self.prodotto_id and self.lotto.prodotto_id != self.prodotto_id:
            raise ValidationError({"lotto": "Il lotto è di un altro prodotto."})
        if self.prodotto_id and tracciamento(self.prodotto) and not self.lotto_id:
            raise ValidationError({"lotto": "Questo prodotto si segue per lotto o seriale: indicalo."})
        if self.lotto_id and self.lotto.seriale and self.quantita is not None and abs(self.quantita) != 1:
            raise ValidationError({"quantita": "Un numero di serie si muove una unità alla volta."})
        if self.costo_unitario is not None and self.costo_unitario < 0:
            raise ValidationError({"costo_unitario": "Il costo non può essere negativo."})
        if self.costo_unitario is not None and self.quantita is not None and self.quantita < 0:
            raise ValidationError({"costo_unitario": "Il costo si indica solo per i carichi: le uscite prendono il costo di magazzino."})

    def save(self, *args, **kwargs):
        if self._state.adding and self.ubicazione_id is None and self.magazzino_id:
            self.ubicazione = (Ubicazione.predefinita_di(self.magazzino) if self.quantita > 0
                               else ubicazione_di_prelievo(self.prodotto, self.magazzino, self.lotto))
        if self._state.adding and self.costo_unitario is not None and self.quantita > 0:
            self.costo_fissato = True                  # costo dell'acquisto o di chi carica: il ricalcolo lo tiene
        super().save(*args, **kwargs)


def ubicazione_di_prelievo(prodotto, magazzino, lotto=None):
    """Da dove esce la merce se nessuno lo dice: l'ubicazione che ne ha di più, altrimenti la predefinita."""
    filtro = {"lotto": lotto} if lotto is not None else {}
    saldi = (Movimento.objects.filter(prodotto=prodotto, magazzino=magazzino, ubicazione__isnull=False, ubicazione__quarantena=False, **filtro)
             .values("ubicazione").annotate(t=Sum("quantita")).filter(t__gt=0).order_by("-t"))
    primo = saldi.first()
    return Ubicazione.objects.get(pk=primo["ubicazione"]) if primo else Ubicazione.predefinita_di(magazzino)


def giacenza(prodotto, magazzino=None, ubicazione=None, lotto=None):
    qs = Movimento.objects.filter(prodotto=prodotto)
    if lotto is not None:
        qs = qs.filter(lotto=lotto)
    if magazzino is not None:
        qs = qs.filter(magazzino=magazzino)
    if ubicazione is not None:
        qs = qs.filter(ubicazione=ubicazione)
    return qs.aggregate(t=Sum("quantita"))["t"] or 0


class DocumentoMagazzino(AziendaMixin, ProprietaMixin):
    """Parte comune di consegne e ricevimenti: magazzino, data, origine (ordine) e stato."""
    BOZZA, PRONTO, FATTO, ANNULLATO = "bozza", "pronto", "fatto", "annullato"
    APERTI = (BOZZA, PRONTO)                       # ancora da spedire o ricevere: si modificano
    magazzino = models.ForeignKey(Magazzino, on_delete=models.PROTECT, verbose_name="magazzino")
    data = models.DateField("data", default=timezone.localdate)
    riferimento = models.CharField("riferimento", max_length=60, blank=True, help_text="es. numero dell'ordine")
    note = models.TextField("note", blank=True)
    origine_tipo = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True, editable=False,
                                     related_name="+")
    origine_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)
    origine = GenericForeignKey("origine_tipo", "origine_id")

    class Meta(AziendaMixin.Meta):
        abstract = True


class Consegna(DocumentoMagazzino):
    STATI = [(DocumentoMagazzino.BOZZA, "Da spedire"), (DocumentoMagazzino.PRONTO, "Pronta"), (DocumentoMagazzino.FATTO, "Spedita"),
             (DocumentoMagazzino.ANNULLATO, "Annullata")]
    CAUSALI = [("vendita", "Vendita"), ("conto_visione", "Conto visione"), ("reso", "Reso"),
               ("riparazione", "Riparazione"), ("omaggio", "Omaggio")]
    numero = models.CharField("numero DDT", max_length=30, blank=True, editable=False, db_index=True)
    stato = models.CharField("stato", max_length=10, choices=STATI, default=DocumentoMagazzino.BOZZA, editable=False)
    cliente = models.ForeignKey("contatti.Contatto", on_delete=models.PROTECT, related_name="consegne",
                                verbose_name="destinatario")
    causale_trasporto = models.CharField("causale del trasporto", max_length=20, choices=CAUSALI, default="vendita")
    destinazione = models.ForeignKey("contatti.IndirizzoContatto", on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="+", verbose_name="luogo di destinazione",
                                     help_text="vuoto = la sede del destinatario")
    trasporto_a_cura = models.CharField("trasporto a cura del", max_length=12, default="mittente",
                                        choices=[("mittente", "Mittente"), ("destinatario", "Destinatario"),
                                                 ("vettore", "Vettore")])
    vettore = models.CharField("vettore", max_length=120, blank=True)
    colli = models.PositiveIntegerField("numero di colli", default=1)
    peso = models.DecimalField("peso (kg)", max_digits=10, decimal_places=2, null=True, blank=True)
    aspetto_beni = models.CharField("aspetto dei beni", max_length=80, blank=True, default="scatole")

    class Meta(DocumentoMagazzino.Meta):
        verbose_name = "consegna"
        verbose_name_plural = "consegne"
        ordering = ["-data", "-pk"]

    def __str__(self):
        return self.numero or f"Consegna da spedire {self.pk}"

    def clean(self):
        if self.destinazione_id and self.cliente_id and self.destinazione.contatto_id != self.cliente_id:
            raise ValidationError({"destinazione": "L'indirizzo è di un altro contatto."})


class RigaConsegna(models.Model):
    consegna = models.ForeignKey(Consegna, on_delete=models.CASCADE, related_name="righe", verbose_name="consegna")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, verbose_name="prodotto")
    descrizione = models.CharField("descrizione", max_length=250, blank=True)
    quantita = models.DecimalField("quantità", max_digits=12, decimal_places=3, default=1)
    ubicazione = models.ForeignKey(Ubicazione, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
                                   verbose_name="preleva da", help_text="vuoto = dove ce n'è di più")
    lotti = models.TextField("lotti o seriali", blank=True,
                             help_text="es. L24A:5, L24B:3 oppure un seriale per riga; vuoto = i lotti che scadono prima")
    prelevata = models.DecimalField("prelevata", max_digits=12, decimal_places=3, null=True, blank=True, editable=False)
    collo = models.PositiveSmallIntegerField("collo", null=True, blank=True, editable=False, help_text="in quale collo è imballata")

    class Meta:
        verbose_name = "riga"
        verbose_name_plural = "righe"
        ordering = ["pk"]

    def clean(self):
        if self.ubicazione_id and self.consegna_id and self.ubicazione.magazzino_id != self.consegna.magazzino_id:
            raise ValidationError({"ubicazione": "L'ubicazione è di un altro magazzino."})

    def save(self, *args, **kwargs):
        self.descrizione = self.descrizione or self.prodotto.nome
        super().save(*args, **kwargs)


class Ricevimento(DocumentoMagazzino):
    STATI = [(DocumentoMagazzino.BOZZA, "Da ricevere"), (DocumentoMagazzino.FATTO, "Ricevuto"),
             (DocumentoMagazzino.ANNULLATO, "Annullato")]
    stato = models.CharField("stato", max_length=10, choices=STATI, default=DocumentoMagazzino.BOZZA, editable=False)
    fornitore = models.ForeignKey("contatti.Contatto", on_delete=models.PROTECT, related_name="ricevimenti",
                                  verbose_name="fornitore")
    ddt_fornitore = models.CharField("DDT del fornitore", max_length=60, blank=True)

    class Meta(DocumentoMagazzino.Meta):
        verbose_name = "ricevimento"
        verbose_name_plural = "ricevimenti"
        ordering = ["-data", "-pk"]

    def __str__(self):
        return f"Ricevimento {self.ddt_fornitore or self.riferimento or self.pk} da {self.fornitore}"


class RigaRicevimento(models.Model):
    ricevimento = models.ForeignKey(Ricevimento, on_delete=models.CASCADE, related_name="righe",
                                    verbose_name="ricevimento")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, verbose_name="prodotto")
    quantita = models.DecimalField("quantità", max_digits=12, decimal_places=3, default=1)
    costo = models.DecimalField("costo unitario (€)", max_digits=14, decimal_places=4, null=True, blank=True,
                                help_text="vuoto = prezzo dell'ordine d'acquisto, al netto dello sconto")
    ubicazione = models.ForeignKey(Ubicazione, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
                                   verbose_name="metti in", help_text="vuoto = l'ubicazione predefinita del magazzino")
    lotti = models.TextField("lotti o seriali", blank=True, help_text="es. L24A:5, L24B:3 oppure un seriale per riga")

    def clean(self):
        if self.ubicazione_id and self.ricevimento_id and self.ubicazione.magazzino_id != self.ricevimento.magazzino_id:
            raise ValidationError({"ubicazione": "L'ubicazione è di un altro magazzino."})

    class Meta:
        verbose_name = "riga"
        verbose_name_plural = "righe"
        ordering = ["pk"]


class MetodoCosto(models.Model):
    """Il metodo di costo di un prodotto, se diverso da quello dell'azienda."""
    prodotto = models.OneToOneField("prodotti.Prodotto", on_delete=models.CASCADE, related_name="metodo_costo",
                                    verbose_name="prodotto")
    metodo = models.CharField("metodo di costo", max_length=10, blank=True,
                              choices=[("", "Come l'azienda"), ("medio", "Costo medio ponderato"),
                                       ("fifo", "FIFO (primo entrato, primo uscito)"), ("standard", "Costo standard del prodotto")])

    class Meta:
        verbose_name = "metodo di costo"
        verbose_name_plural = "metodi di costo"

    def __str__(self):
        return f"{self.prodotto}: {self.get_metodo_display()}"


class Inventario(AziendaMixin):
    """Una conta della merce: alla creazione fotografa il teorico, poi si scrive (o si legge col codice) il contato,
    e l'approvazione crea le rettifiche. Le righe non contate restano come sono."""
    CONTA, APPROVATO, ANNULLATO = "conta", "approvato", "annullato"
    STATI = [(CONTA, "In conta"), (APPROVATO, "Approvato"), (ANNULLATO, "Annullato")]
    numero = models.CharField("numero", max_length=30, blank=True, editable=False, db_index=True)
    magazzino = models.ForeignKey(Magazzino, on_delete=models.PROTECT, related_name="inventari", verbose_name="magazzino")
    ubicazione = models.ForeignKey(Ubicazione, on_delete=models.PROTECT, null=True, blank=True, related_name="inventari",
                                   verbose_name="solo l'ubicazione", help_text="vuoto = tutto il magazzino")
    categoria = models.ForeignKey("prodotti.Categoria", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                                  verbose_name="solo la categoria")
    data = models.DateField("data", default=timezone.localdate)
    ciclica = models.BooleanField("conta ciclica", default=False, editable=False)
    stato = models.CharField("stato", max_length=10, choices=STATI, default=CONTA, editable=False)
    note = models.TextField("note", blank=True)
    creato_da = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                                  verbose_name="creato da", editable=False)
    approvato_da = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                                     verbose_name="approvato da", editable=False)
    approvato_il = models.DateTimeField("approvato il", null=True, blank=True, editable=False)

    class Meta(AziendaMixin.Meta):
        verbose_name = "inventario"
        verbose_name_plural = "inventari"
        ordering = ["-data", "-pk"]

    def __str__(self):
        return f"Inventario {self.numero or self.pk} · {self.magazzino}"

    def clean(self):
        if self.ubicazione_id and self.magazzino_id and self.ubicazione.magazzino_id != self.magazzino_id:
            raise ValidationError({"ubicazione": "L'ubicazione è di un altro magazzino."})


class RigaInventario(models.Model):
    inventario = models.ForeignKey(Inventario, on_delete=models.CASCADE, related_name="righe", verbose_name="inventario")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, related_name="+", verbose_name="prodotto")
    lotto = models.ForeignKey(Lotto, on_delete=models.PROTECT, null=True, blank=True, related_name="+", verbose_name="lotto")
    teorico = models.DecimalField("teorico", max_digits=14, decimal_places=3, default=0, help_text="la giacenza quando è iniziata la conta")
    contato = models.DecimalField("contato", max_digits=14, decimal_places=3, null=True, blank=True)
    rettifica = models.DecimalField("rettifica", max_digits=14, decimal_places=3, null=True, blank=True, editable=False)
    costo_unitario = models.DecimalField("costo unitario (€)", max_digits=14, decimal_places=4, null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "riga d'inventario"
        verbose_name_plural = "righe d'inventario"
        ordering = ["prodotto__nome", "lotto__codice", "pk"]

    @property
    def differenza(self):
        return None if self.contato is None else self.contato - self.teorico

    @property
    def valore_rettifica(self):
        if self.rettifica is None or self.costo_unitario is None:
            return None
        return (self.rettifica * self.costo_unitario).quantize(Decimal("0.01"))


class ScortaMagazzino(AziendaMixin):
    """Punto di riordino e obiettivo di un bene in un magazzino preciso (negozio, furgone, sede distaccata). Dove c'è,
    il riordino ragiona su quel magazzino invece che sul totale."""
    magazzino = models.ForeignKey(Magazzino, on_delete=models.CASCADE, related_name="scorte", verbose_name="magazzino")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.CASCADE, related_name="scorte_magazzino",
                                 limit_choices_to={"tipo": "bene"}, verbose_name="prodotto")
    punto_riordino = models.DecimalField("riordina sotto", max_digits=12, decimal_places=3)
    scorta_obiettivo = models.DecimalField("riporta a", max_digits=12, decimal_places=3)

    class Meta(AziendaMixin.Meta):
        verbose_name = "scorta per magazzino"
        verbose_name_plural = "scorte per magazzino"
        ordering = ["magazzino__nome", "prodotto__nome"]
        constraints = [models.UniqueConstraint(fields=["magazzino", "prodotto"], name="magazzino_scorta_unica")]

    def __str__(self):
        return f"{self.prodotto} in {self.magazzino}"

    def clean(self):
        if self.punto_riordino is not None and self.punto_riordino < 0:
            raise ValidationError({"punto_riordino": "Non può essere negativo."})
        if None not in (self.punto_riordino, self.scorta_obiettivo) and self.scorta_obiettivo < self.punto_riordino:
            raise ValidationError({"scorta_obiettivo": "Deve essere almeno pari al punto di riordino."})


def impegni_e_arrivi(azienda, con_richieste=True):
    """({(prodotto, magazzino): impegnato}, {(prodotto, magazzino): in arrivo}) da consegne aperte e ricevimenti da
    ricevere; con gli Acquisti anche gli ordini ancora senza ricevimento, nel magazzino predefinito: quelli inviati al
    fornitore e, con `con_richieste`, anche le richieste in bozza e da approvare. Le Giacenze e le Previsioni passano
    False: un ordine mai inviato non fa sembrare coperto l'articolo. Il riordino di Acquisti le conta, perché ciò che
    è già stato chiesto non si riordina due volte."""
    from django.apps import apps
    impegni, arrivi = {}, {}
    for r in (RigaConsegna.objects.filter(consegna__azienda=azienda, consegna__stato__in=Consegna.APERTI)
              .values("prodotto", "consegna__magazzino").annotate(t=Sum("quantita"))):
        impegni[(r["prodotto"], r["consegna__magazzino"])] = r["t"]
    for r in (RigaRicevimento.objects.filter(ricevimento__azienda=azienda, ricevimento__stato=Ricevimento.BOZZA)
              .values("prodotto", "ricevimento__magazzino").annotate(t=Sum("quantita"))):
        arrivi[(r["prodotto"], r["ricevimento__magazzino"])] = r["t"]
    if apps.is_installed("acquisti"):
        from acquisti.models import OrdineAcquisto, RigaAcquisto
        predefinito = Magazzino.predefinito_per(azienda)
        stati = [OrdineAcquisto.INVIATO]
        if con_richieste:
            stati += [OrdineAcquisto.BOZZA, OrdineAcquisto.DA_APPROVARE]
        if predefinito is not None:
            for r in (RigaAcquisto.objects.filter(ordine__azienda=azienda, prodotto__isnull=False, ordine__gara=None,
                                                  ordine__stato__in=stati)
                      .values("prodotto").annotate(t=Sum("quantita_base"))):
                chiave = (r["prodotto"], predefinito.pk)
                arrivi[chiave] = arrivi.get(chiave, 0) + r["t"]
    return impegni, arrivi


class Reso(AziendaMixin):
    """Un reso del cliente (RMA): si autorizza, la merce rientra (a magazzino o a scarto) e la nota di credito nasce già
    con le sole righe rese. La fattura è un numero perché la Fatturazione è facoltativa per il Magazzino."""
    RICHIESTO, AUTORIZZATO, RIENTRATO, CHIUSO, RIFIUTATO = "richiesto", "autorizzato", "rientrato", "chiuso", "rifiutato"
    STATI = [(RICHIESTO, "Richiesto"), (AUTORIZZATO, "Autorizzato"), (RIENTRATO, "Merce rientrata"), (CHIUSO, "Chiuso"),
             (RIFIUTATO, "Rifiutato")]
    MOTIVI = [("difettoso", "Difettoso"), ("errato", "Prodotto sbagliato"), ("danneggiato", "Danneggiato nel trasporto"),
              ("non_conforme", "Non conforme all'ordine"), ("ripensamento", "Ripensamento"), ("altro", "Altro")]
    numero = models.CharField("numero", max_length=30, blank=True, editable=False, db_index=True)
    cliente = models.ForeignKey("contatti.Contatto", on_delete=models.PROTECT, related_name="resi", verbose_name="cliente")
    consegna = models.ForeignKey(Consegna, on_delete=models.SET_NULL, null=True, blank=True, related_name="resi",
                                 verbose_name="DDT di origine")
    magazzino = models.ForeignKey(Magazzino, on_delete=models.PROTECT, related_name="resi", verbose_name="rientra in")
    data = models.DateField("data", default=timezone.localdate)
    motivo = models.CharField("motivo", max_length=14, choices=MOTIVI, default="difettoso")
    descrizione = models.TextField("descrizione del problema", blank=True)
    stato = models.CharField("stato", max_length=12, choices=STATI, default=RICHIESTO, editable=False)
    fattura_id = models.PositiveBigIntegerField("fattura", null=True, blank=True, editable=False)
    nota_credito_id = models.PositiveBigIntegerField("nota di credito", null=True, blank=True, editable=False)
    rientrato_il = models.DateField("rientrato il", null=True, blank=True, editable=False)

    class Meta(AziendaMixin.Meta):
        verbose_name = "reso"
        verbose_name_plural = "resi"
        ordering = ["-data", "-pk"]

    def __str__(self):
        return f"Reso {self.numero or self.pk} · {self.cliente}"

    def clean(self):
        if self.consegna_id and self.cliente_id and self.consegna.cliente_id != self.cliente_id:
            raise ValidationError({"consegna": "Il DDT è di un altro cliente."})

    def _fattura(self, pk):
        from django.apps import apps
        if not pk or not apps.is_installed("fatturazione"):
            return None
        from fatturazione.models import Fattura
        return Fattura.objects.filter(pk=pk, azienda_id=self.azienda_id).first()

    @property
    def fattura(self):
        return self._fattura(self.fattura_id)

    @property
    def nota_credito(self):
        return self._fattura(self.nota_credito_id)


class RigaReso(models.Model):
    DA_VEDERE, MAGAZZINO, SCARTO = "da_vedere", "magazzino", "scarto"
    ESITI = [(DA_VEDERE, "Da ispezionare"), (MAGAZZINO, "Rimessa a magazzino"), (SCARTO, "Scartata")]
    reso = models.ForeignKey(Reso, on_delete=models.CASCADE, related_name="righe", verbose_name="reso")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, verbose_name="prodotto")
    quantita = models.DecimalField("quantità", max_digits=12, decimal_places=3, default=1)
    esito = models.CharField("esito", max_length=10, choices=ESITI, default=DA_VEDERE)
    lotti = models.TextField("lotti o seriali", blank=True, help_text="per i prodotti tracciati: quali rientrano")

    class Meta:
        verbose_name = "riga del reso"
        verbose_name_plural = "righe del reso"
        ordering = ["pk"]

    def clean(self):
        if self.quantita is not None and self.quantita <= 0:
            raise ValidationError({"quantita": "Scrivi quanti pezzi rientrano."})


class CostoAccessorio(AziendaMixin):
    """Trasporto, dazi, assicurazione di uno o più ricevimenti: si ripartiscono sul costo della merce arrivata (per
    valore, quantità o peso) e il costo di magazzino si ricalcola. Si annulla tornando ai costi di prima."""
    BOZZA, APPLICATO = "bozza", "applicato"
    VALORE, QUANTITA, PESO = "valore", "quantita", "peso"
    CRITERI = [(VALORE, "In proporzione al valore"), (QUANTITA, "In proporzione alla quantità"), (PESO, "In proporzione al peso")]
    descrizione = models.CharField("descrizione", max_length=200, help_text="es. Trasporto del container di marzo")
    fornitore = models.ForeignKey("contatti.Contatto", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                                  verbose_name="fornitore del servizio")
    data = models.DateField("data", default=timezone.localdate)
    importo = models.DecimalField("importo (€)", max_digits=12, decimal_places=2)
    criterio = models.CharField("ripartizione", max_length=10, choices=CRITERI, default=VALORE)
    ricevimenti = models.ManyToManyField(Ricevimento, related_name="costi_accessori", verbose_name="ricevimenti")
    stato = models.CharField("stato", max_length=10, choices=[(BOZZA, "Da applicare"), (APPLICATO, "Applicato")], default=BOZZA, editable=False)

    class Meta(AziendaMixin.Meta):
        verbose_name = "costo accessorio"
        verbose_name_plural = "costi accessori"
        ordering = ["-data", "-pk"]

    def __str__(self):
        return self.descrizione


class RipartizioneCosto(models.Model):
    costo = models.ForeignKey(CostoAccessorio, on_delete=models.CASCADE, related_name="ripartizioni", verbose_name="costo")
    movimento = models.ForeignKey(Movimento, on_delete=models.CASCADE, related_name="+", verbose_name="movimento")
    quota = models.DecimalField("quota (€)", max_digits=12, decimal_places=2)
    costo_prima = models.DecimalField("costo unitario di prima", max_digits=14, decimal_places=4, null=True)
    fissato_prima = models.BooleanField("costo dato all'entrata, prima", default=True)

    class Meta:
        verbose_name = "ripartizione"
        verbose_name_plural = "ripartizioni"



def in_quarantena(prodotto, magazzino=None):
    qs = Movimento.objects.filter(prodotto=prodotto, ubicazione__quarantena=True)
    if magazzino is not None:
        qs = qs.filter(magazzino=magazzino)
    return qs.aggregate(t=Sum("quantita"))["t"] or 0


class PuntoControllo(AziendaMixin):
    """Che cosa controllare, su quali prodotti e quando: al ricevimento (la merce resta in quarantena finché non passa)
    o prima della spedizione (la consegna non parte senza il controllo superato)."""
    RICEVIMENTO, CONSEGNA = "ricevimento", "consegna"
    nome = models.CharField("nome", max_length=120, help_text="es. Integrità degli imballi, Misura del diametro")
    fase = models.CharField("quando", max_length=12, choices=[(RICEVIMENTO, "Al ricevimento"), (CONSEGNA, "Prima della spedizione")],
                            default=RICEVIMENTO)
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.CASCADE, null=True, blank=True, related_name="+", verbose_name="prodotto")
    categoria = models.ForeignKey("prodotti.Categoria", on_delete=models.CASCADE, null=True, blank=True, related_name="+",
                                  verbose_name="categoria", help_text="vale se non c'è il prodotto; vuoti entrambi = tutti i beni")
    istruzioni = models.TextField("come si controlla", blank=True)
    attivo = models.BooleanField("attivo", default=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "punto di controllo"
        verbose_name_plural = "punti di controllo"
        ordering = ["fase", "nome"]

    def __str__(self):
        return self.nome

    def vale_per(self, prodotto):
        if self.prodotto_id:
            return self.prodotto_id == prodotto.pk
        return self.categoria_id is None or self.categoria_id == prodotto.categoria_id


class ControlloQualita(AziendaMixin):
    DA_FARE, SUPERATO, RESPINTO = "da_fare", "superato", "respinto"
    ESITI = [(DA_FARE, "Da fare"), (SUPERATO, "Superato"), (RESPINTO, "Respinto")]
    punto = models.ForeignKey(PuntoControllo, on_delete=models.PROTECT, related_name="controlli", verbose_name="punto di controllo")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, related_name="+", verbose_name="prodotto")
    quantita = models.DecimalField("quantità", max_digits=12, decimal_places=3)
    lotto = models.ForeignKey(Lotto, on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="lotto")
    ricevimento = models.ForeignKey(Ricevimento, on_delete=models.CASCADE, null=True, blank=True, related_name="controlli", verbose_name="ricevimento")
    consegna = models.ForeignKey(Consegna, on_delete=models.CASCADE, null=True, blank=True, related_name="controlli", verbose_name="consegna")
    esito = models.CharField("esito", max_length=10, choices=ESITI, default=DA_FARE, editable=False)
    nota = models.TextField("note", blank=True)
    controllato_da = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
                                       verbose_name="controllato da", editable=False)
    controllato_il = models.DateTimeField("controllato il", null=True, blank=True, editable=False)

    class Meta(AziendaMixin.Meta):
        verbose_name = "controllo qualità"
        verbose_name_plural = "controlli qualità"
        ordering = ["esito", "-pk"]

    def __str__(self):
        return f"{self.punto} · {self.prodotto}"


class NonConformita(AziendaMixin):
    """Merce respinta al controllo: legata al fornitore (pesa nella sua pagella) e da chiudere con reso, sconto o scarto."""
    APERTA, CHIUSA = "aperta", "chiusa"
    controllo = models.OneToOneField(ControlloQualita, on_delete=models.CASCADE, related_name="non_conformita", verbose_name="controllo")
    fornitore = models.ForeignKey("contatti.Contatto", on_delete=models.SET_NULL, null=True, blank=True, related_name="non_conformita",
                                  verbose_name="fornitore")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, related_name="+", verbose_name="prodotto")
    quantita = models.DecimalField("quantità", max_digits=12, decimal_places=3)
    descrizione = models.TextField("che cosa non va")
    stato = models.CharField("stato", max_length=8, choices=[(APERTA, "Aperta"), (CHIUSA, "Chiusa")], default=APERTA)
    soluzione = models.TextField("come si è chiusa", blank=True, help_text="es. resa al fornitore, nota di credito, scartata")
    consegna_reso = models.ForeignKey(Consegna, on_delete=models.SET_NULL, null=True, blank=True, editable=False, related_name="+",
                                      verbose_name="documento di reso")
    creata = models.DateTimeField("aperta il", auto_now_add=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "non conformità"
        verbose_name_plural = "non conformità"
        ordering = ["stato", "-creata"]

    def __str__(self):
        return f"Non conformità {self.prodotto} · {self.fornitore or '—'}"


class ModelloImballo(AziendaMixin):
    """Una scatola o un bancale standard: misure e tara, per comporre i colli delle spedizioni."""
    nome = models.CharField("nome", max_length=80, help_text="es. Scatola media, Bancale EUR")
    lunghezza = models.PositiveIntegerField("lunghezza (cm)", null=True, blank=True)
    larghezza = models.PositiveIntegerField("larghezza (cm)", null=True, blank=True)
    altezza = models.PositiveIntegerField("altezza (cm)", null=True, blank=True)
    tara = models.DecimalField("tara (kg)", max_digits=8, decimal_places=2, default=0)

    class Meta(AziendaMixin.Meta):
        verbose_name = "modello di imballo"
        verbose_name_plural = "modelli di imballo"
        ordering = ["nome"]

    def __str__(self):
        misure = "×".join(str(x) for x in (self.lunghezza, self.larghezza, self.altezza) if x)
        return f"{self.nome}{f' ({misure} cm)' if misure else ''}"


class Collo(models.Model):
    """Un collo della consegna: imballo, peso, eventuale numero di tracciamento del vettore."""
    consegna = models.ForeignKey(Consegna, on_delete=models.CASCADE, related_name="colli_spedizione", verbose_name="consegna")
    numero = models.PositiveSmallIntegerField("collo n.", default=1)
    imballo = models.ForeignKey(ModelloImballo, on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="imballo")
    peso = models.DecimalField("peso lordo (kg)", max_digits=10, decimal_places=2, null=True, blank=True)
    tracciamento = models.CharField("tracciamento", max_length=60, blank=True, help_text="il codice del vettore")

    class Meta:
        verbose_name = "collo"
        verbose_name_plural = "colli"
        ordering = ["numero"]


class Viaggio(AziendaMixin):
    """Un giro di consegne con il proprio mezzo: chi guida, con che cosa, in che ordine passare dai clienti."""
    PIANIFICATO, IN_CORSO, CONCLUSO = "pianificato", "in_corso", "concluso"
    STATI = [(PIANIFICATO, "Pianificato"), (IN_CORSO, "In corso"), (CONCLUSO, "Concluso")]
    data = models.DateField("data", default=timezone.localdate)
    mezzo = models.CharField("mezzo", max_length=80, help_text="es. Furgone AB123CD")
    autista = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="autista")
    magazzino = models.ForeignKey(Magazzino, on_delete=models.PROTECT, related_name="viaggi", verbose_name="parte da")
    stato = models.CharField("stato", max_length=12, choices=STATI, default=PIANIFICATO, editable=False)
    note = models.TextField("note", blank=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "viaggio"
        verbose_name_plural = "viaggi"
        ordering = ["-data", "-pk"]

    def __str__(self):
        return f"Viaggio del {self.data:%d/%m/%Y} · {self.mezzo}"


class TappaViaggio(models.Model):
    DA_FARE, CONSEGNATA, NON_CONSEGNATA = "da_fare", "consegnata", "non_consegnata"
    viaggio = models.ForeignKey(Viaggio, on_delete=models.CASCADE, related_name="tappe", verbose_name="viaggio")
    consegna = models.ForeignKey(Consegna, on_delete=models.PROTECT, related_name="tappe", verbose_name="consegna")
    ordine = models.PositiveSmallIntegerField("ordine", default=10)
    esito = models.CharField("esito", max_length=15, default=DA_FARE, editable=False,
                             choices=[(DA_FARE, "Da fare"), (CONSEGNATA, "Consegnata"), (NON_CONSEGNATA, "Non consegnata")])
    nota = models.CharField("nota", max_length=200, blank=True)
    alle = models.DateTimeField("alle", null=True, blank=True, editable=False)
    da_rifare = models.ForeignKey(Consegna, on_delete=models.SET_NULL, null=True, blank=True, editable=False, related_name="+",
                                  verbose_name="consegna da rifare", help_text="nata quando la tappa non è stata consegnata")

    class Meta:
        verbose_name = "tappa"
        verbose_name_plural = "tappe"
        ordering = ["ordine", "pk"]
        constraints = [models.UniqueConstraint(fields=["viaggio", "consegna"], name="magazzino_tappa_unica")]

    def clean(self):
        if self.consegna_id and self.viaggio_id and self.consegna.magazzino_id != self.viaggio.magazzino_id:
            raise ValidationError({"consegna": "La consegna parte da un altro magazzino."})
