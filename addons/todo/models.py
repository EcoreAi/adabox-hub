from django.conf import settings
from django.db import models
from django.db.models import F
from django.utils import timezone

from core.mixins import AziendaMixin, ProprietaMixin


class Tag(models.Model):
    nome = models.CharField("nome", max_length=40, unique=True)
    colore = models.CharField("colore", max_length=7, default="#1e3a8a")

    class Meta:
        verbose_name = "tag"
        verbose_name_plural = "tag"
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Attivita(AziendaMixin, ProprietaMixin):
    APERTA, IN_CORSO, FATTA, ANNULLATA = "aperta", "in_corso", "fatta", "annullata"
    STATI = [(APERTA, "Aperta"), (IN_CORSO, "In corso"), (FATTA, "Fatta"), (ANNULLATA, "Annullata")]
    numero = models.CharField("numero", max_length=30, blank=True, editable=False, db_index=True)
    titolo = models.CharField("titolo", max_length=200)
    descrizione = models.TextField("descrizione", blank=True)
    scadenza = models.DateField("scadenza", null=True, blank=True)
    assegnatario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="attivita_assegnate", verbose_name="assegnatario")
    stato = models.CharField("stato", max_length=12, choices=STATI, default=APERTA)
    tag = models.ManyToManyField(Tag, blank=True, verbose_name="tag")
    creato = models.DateTimeField("creato il", auto_now_add=True)
    creato_da = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name="+", editable=False)
    assegnata_il = models.DateTimeField("assegnata il", null=True, blank=True, editable=False)
    assegnata_da = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="+", editable=False, verbose_name="assegnata da")

    class Meta(AziendaMixin.Meta):
        verbose_name = "attività"
        verbose_name_plural = "attività"
        # prima le scadenze più vicine (le scadute in cima), quelle senza scadenza in fondo anche su Postgres
        ordering = [F("scadenza").asc(nulls_last=True), "-creato"]
        permissions = [("vedi_tutte_attivita", "Può vedere le attività di tutti")]

    def __str__(self):
        return self.titolo

    def save(self, *args, **kwargs):
        """Quando cambia l'assegnatario, anche alla creazione, si annotano quando e chi l'ha cambiato (nessuno per i
        lavori di sistema): il riepilogo dà come nuove le attività che un altro ti ha passato, anche se c'erano già."""
        campi = kwargs.get("update_fields")
        if campi is None or "assegnatario" in campi:
            prima = None if self._state.adding else (
                type(self)._default_manager.filter(pk=self.pk).values_list("assegnatario_id", flat=True).first())
            if self.assegnatario_id != prima:
                from core import registro
                self.assegnata_il = timezone.now() if self.assegnatario_id else None
                self.assegnata_da = registro.utente_corrente() if self.assegnatario_id else None
                if campi is not None:
                    kwargs["update_fields"] = {*campi, "assegnata_il", "assegnata_da"}
        super().save(*args, **kwargs)
