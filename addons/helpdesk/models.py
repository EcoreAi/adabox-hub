from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.mixins import AziendaMixin, ProprietaMixin


class Team(models.Model):
    nome = models.CharField("nome", max_length=80, unique=True)
    membri = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="team_helpdesk",
                                    verbose_name="membri")

    class Meta:
        verbose_name = "team"
        verbose_name_plural = "team"
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class FaseTicket(models.Model):
    nome = models.CharField("nome", max_length=60)
    ordine = models.PositiveSmallIntegerField("ordine", default=10)
    chiusa = models.BooleanField("chiude il ticket", default=False)

    class Meta:
        verbose_name = "fase"
        verbose_name_plural = "fasi"
        ordering = ["ordine", "pk"]

    def __str__(self):
        return self.nome


def fase_iniziale():
    return FaseTicket.objects.order_by("ordine", "pk").values_list("pk", flat=True).first()


class Ticket(AziendaMixin, ProprietaMixin):
    BASSA, MEDIA, ALTA, URGENTE = "bassa", "media", "alta", "urgente"
    PRIORITA = [(BASSA, "Bassa"), (MEDIA, "Media"), (ALTA, "Alta"), (URGENTE, "Urgente")]
    numero = models.CharField("numero", max_length=30, blank=True, editable=False, db_index=True)
    oggetto = models.CharField("oggetto", max_length=200)
    descrizione = models.TextField("descrizione", blank=True)
    contatto = models.ForeignKey("contatti.Contatto", on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="ticket", verbose_name="cliente")
    email_cliente = models.EmailField("email del cliente", blank=True,
                                      help_text="riceve i messaggi del ticket e può rispondere per email; vuota, si "
                                                "copia dal cliente; se cambi il cliente, segue quello nuovo")
    team = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="team")
    assegnatario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="ticket_assegnati", verbose_name="assegnatario")
    fase = models.ForeignKey(FaseTicket, on_delete=models.PROTECT, default=fase_iniziale, verbose_name="fase")
    priorita = models.CharField("priorità", max_length=8, choices=PRIORITA, default=MEDIA)
    creato = models.DateTimeField("aperto il", auto_now_add=True)
    scadenza_sla = models.DateTimeField("scadenza SLA", null=True, blank=True, editable=False)
    sla_avvisato = models.BooleanField(default=False, editable=False)               # «sta per superare» mandato
    sla_scaduto_avvisato = models.BooleanField(default=False, editable=False)       # «ha superato» mandato
    chiuso_il = models.DateTimeField("chiuso il", null=True, blank=True, editable=False)
    riaperto_il = models.DateTimeField("riaperto il", null=True, blank=True, editable=False,
                                       help_text="l'ultima volta che il ticket è tornato aperto: lo SLA conta da qui")

    class Meta(AziendaMixin.Meta):
        verbose_name = "ticket"
        verbose_name_plural = "ticket"
        ordering = ["-creato", "-pk"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._priorita_caricata = self.priorita

    def __str__(self):
        return f"{self.numero} {self.oggetto}".strip()

    @property
    def aperto(self):
        return not self.fase.chiusa

    def ore_sla(self):
        from core import parametri
        try:
            return parametri.leggi(f"helpdesk.ore_{self.priorita}", self.azienda)
        except KeyError:
            return {"urgente": 4, "alta": 8, "media": 24, "bassa": 72}[self.priorita]

    @property
    def partenza_sla(self):
        """Da quando corre lo SLA: dall'apertura o, per un ticket riaperto, dall'ultima riapertura."""
        return self.riaperto_il or self.creato or timezone.now()

    def save(self, *args, **kwargs):
        from core import sequenze
        extra = set()
        if not self.numero:
            self.numero = sequenze.prossimo("helpdesk.ticket", self.azienda)
            extra.add("numero")
        appena_chiuso = riaperto = False
        if self.fase_id and self.fase.chiusa:
            appena_chiuso = self.chiuso_il is None
            self.chiuso_il = self.chiuso_il or timezone.now()
        else:
            riaperto = self.pk is not None and self.chiuso_il is not None     # da una fase chiusa a una aperta
            self.chiuso_il = None
        if riaperto:
            self.riaperto_il = timezone.now()
            extra.add("riaperto_il")
        if self.pk is None or self.priorita != self._priorita_caricata or riaperto:
            # riaperto: lo SLA riparte da adesso e gli avvisi si potranno mandare di nuovo
            self.scadenza_sla = self.partenza_sla + timedelta(hours=self.ore_sla())
            self.sla_avvisato = self.sla_scaduto_avvisato = False
            extra |= {"scadenza_sla", "sla_avvisato", "sla_scaduto_avvisato"}
        self._riaperto = riaperto                         # per chi ascolta post_save (es. gli SLA dell'assistenza)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | extra | {"chiuso_il"}
        super().save(*args, **kwargs)
        self._priorita_caricata = self.priorita
        if appena_chiuso and self.email_cliente:
            from core import lavori
            lavori.accoda("helpdesk.lavori.chiedi_valutazione", ticket_id=self.pk)


class Valutazione(models.Model):
    """Il giudizio del cliente su un ticket chiuso: si dà dal link nell'email, senza accesso."""
    VOTI = [(1, "Pessimo"), (2, "Scarso"), (3, "Sufficiente"), (4, "Buono"), (5, "Ottimo")]
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE, related_name="valutazione", verbose_name="ticket")
    voto = models.PositiveSmallIntegerField("voto", choices=VOTI)
    commento = models.TextField("commento", blank=True)
    creata = models.DateTimeField("data", auto_now=True)

    class Meta:
        verbose_name = "valutazione"
        verbose_name_plural = "valutazioni"
        ordering = ["-creata"]

    def __str__(self):
        return f"{self.ticket.numero}: {self.voto}/5"

    @property
    def stelle(self):
        return "★" * self.voto + "☆" * (5 - self.voto)


class CategoriaArticolo(models.Model):
    nome = models.CharField("nome", max_length=80, unique=True)
    descrizione = models.CharField("descrizione", max_length=200, blank=True)
    ordine = models.PositiveSmallIntegerField("ordine", default=10)

    class Meta:
        verbose_name = "categoria della guida"
        verbose_name_plural = "categorie della guida"
        ordering = ["ordine", "nome"]

    def __str__(self):
        return self.nome


class Articolo(AziendaMixin):
    """Un articolo della guida: risponde alle domande prima che diventino ticket."""
    titolo = models.CharField("titolo", max_length=200)
    categoria = models.ForeignKey(CategoriaArticolo, on_delete=models.SET_NULL, null=True, blank=True, related_name="articoli",
                                  verbose_name="categoria")
    corpo = models.TextField("testo")
    pubblicato = models.BooleanField("pubblicato", default=False, help_text="i clienti lo vedono nel portale")
    pubblico = models.BooleanField("visibile a tutti", default=False, help_text="anche senza accesso, nella guida online")
    visite = models.PositiveIntegerField("visite", default=0, editable=False)
    utile_si = models.PositiveIntegerField("utile", default=0, editable=False)
    utile_no = models.PositiveIntegerField("non utile", default=0, editable=False)
    autore = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, editable=False,
                               related_name="+", verbose_name="autore")
    aggiornato = models.DateTimeField("aggiornato il", auto_now=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "articolo della guida"
        verbose_name_plural = "articoli della guida"
        ordering = ["categoria__ordine", "titolo"]

    def __str__(self):
        return self.titolo
