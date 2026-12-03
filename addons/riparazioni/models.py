"""Garanzie e riparazioni."""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.mixins import AziendaMixin


class GaranziaProdotto(AziendaMixin):
    """Quanto dura la garanzia di un prodotto verso il cliente, e quella del fornitore verso di noi (per il recupero)."""
    prodotto = models.OneToOneField("prodotti.Prodotto", on_delete=models.CASCADE, related_name="garanzia", verbose_name="prodotto")
    mesi = models.PositiveSmallIntegerField("mesi di garanzia al cliente", default=24)
    mesi_fornitore = models.PositiveSmallIntegerField("mesi di garanzia del fornitore", null=True, blank=True)
    condizioni = models.TextField("condizioni", blank=True, help_text="che cosa copre e che cosa no")

    class Meta(AziendaMixin.Meta):
        verbose_name = "garanzia del prodotto"
        verbose_name_plural = "garanzie dei prodotti"

    def __str__(self):
        return f"{self.prodotto}: {self.mesi} mesi"


class Riparazione(AziendaMixin):
    RICEVUTA, PREVENTIVO, APPROVATA, LAVORAZIONE, PRONTA, RICONSEGNATA, RIFIUTATA = (
        "ricevuta", "preventivo", "approvata", "lavorazione", "pronta", "riconsegnata", "rifiutata")
    STATI = [(RICEVUTA, "Ricevuta"), (PREVENTIVO, "Preventivo inviato"), (APPROVATA, "Approvata"), (LAVORAZIONE, "In lavorazione"),
             (PRONTA, "Pronta"), (RICONSEGNATA, "Riconsegnata"), (RIFIUTATA, "Preventivo rifiutato")]
    numero = models.CharField("numero", max_length=30, blank=True, editable=False, db_index=True)
    cliente = models.ForeignKey("contatti.Contatto", on_delete=models.PROTECT, related_name="riparazioni", verbose_name="cliente")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, null=True, blank=True, related_name="+", verbose_name="prodotto")
    seriale = models.CharField("numero di serie", max_length=60, blank=True)
    descrizione_bene = models.CharField("bene", max_length=200, blank=True, help_text="se non è un nostro prodotto")
    difetto = models.TextField("difetto segnalato")
    accessori = models.CharField("consegnato con", max_length=200, blank=True, help_text="es. alimentatore, custodia")
    ricevuta_il = models.DateField("ricevuta il", default=timezone.localdate)
    magazzino = models.ForeignKey("magazzino.Magazzino", on_delete=models.PROTECT, related_name="+", verbose_name="ricambi da")
    tecnico = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="tecnico")
    stato = models.CharField("stato", max_length=12, choices=STATI, default=RICEVUTA, editable=False)
    in_garanzia = models.BooleanField("in garanzia", default=False,
                                      help_text="vale come lo lasci; da «Apri una riparazione» in Verifica garanzia lo propone la consegna")
    garanzia_fino_al = models.DateField("garanzia fino al", null=True, blank=True, editable=False)
    recupero_fornitore = models.BooleanField("da recuperare dal fornitore", default=False, editable=False)
    ore = models.DecimalField("ore di lavoro", max_digits=6, decimal_places=2, default=0)
    tariffa = models.DecimalField("tariffa oraria (€)", max_digits=8, decimal_places=2, default=Decimal(40))
    diagnosi = models.TextField("diagnosi e lavoro fatto", blank=True)
    riconsegnata_il = models.DateField("riconsegnata il", null=True, blank=True, editable=False)
    fattura_id = models.PositiveBigIntegerField("fattura", null=True, blank=True, editable=False)

    class Meta(AziendaMixin.Meta):
        verbose_name = "riparazione"
        verbose_name_plural = "riparazioni"
        ordering = ["-ricevuta_il", "-pk"]

    def __str__(self):
        return f"{self.numero or 'Riparazione'} · {self.prodotto or self.descrizione_bene} di {self.cliente}"

    @property
    def ricambi(self):
        return sum((r.importo for r in self.righe.all()), Decimal(0))

    @property
    def manodopera(self):
        return (self.ore * self.tariffa).quantize(Decimal("0.01"))

    @property
    def totale(self):
        return Decimal(0) if self.in_garanzia else self.ricambi + self.manodopera

    @property
    def ricambi_modificabili(self):
        """Dopo «Pronta» i ricambi sono usciti dal magazzino: si leggono soltanto, finché non si riporta la riparazione
        «In lavorazione»."""
        return self.stato not in (self.PRONTA, self.RICONSEGNATA)

    @property
    def fattura_collegata(self):
        """La fattura della riparazione, se c'è ancora (una bozza si può eliminare), anche annullata."""
        if not self.fattura_id:
            return None
        from fatturazione.models import Fattura
        return Fattura.objects.filter(pk=self.fattura_id, azienda_id=self.azienda_id).first()

    @property
    def fatturata(self):
        """La fattura c'è e non è annullata: non se ne fa un'altra e i ricambi non si cambiano più."""
        f = self.fattura_collegata
        return f is not None and f.stato != f.ANNULLATA

    @property
    def perche_non_si_elimina(self):
        """Il motivo per cui la riparazione non si elimina, o "". Dopo «Pronta» e con i ricambi già usciti dal magazzino
        i movimenti resterebbero senza la riparazione a cui si riferiscono; con una fattura, anche annullata, se ne
        perderebbe il legame. Lo dice l'avviso nella scheda (riparazioni/_non_si_elimina.html)."""
        if self.pk is None:
            return ""
        if self.stato in (self.PRONTA, self.RICONSEGNATA):
            return f"è «{self.get_stato_display()}»"
        if self.fattura_collegata is not None:
            return "ha una fattura"
        from django.contrib.contenttypes.models import ContentType
        from magazzino.models import Movimento
        if Movimento.objects.filter(content_type=ContentType.objects.get_for_model(Riparazione), object_id=self.pk).exists():
            return "i suoi ricambi sono già usciti dal magazzino"
        return ""


class RigaRicambio(models.Model):
    riparazione = models.ForeignKey(Riparazione, on_delete=models.CASCADE, related_name="righe", verbose_name="riparazione")
    prodotto = models.ForeignKey("prodotti.Prodotto", on_delete=models.PROTECT, related_name="+", verbose_name="ricambio")
    quantita = models.DecimalField("quantità", max_digits=10, decimal_places=3, default=1)
    prezzo = models.DecimalField("prezzo (€)", max_digits=10, decimal_places=2, null=True, blank=True, help_text="vuoto = prezzo del prodotto")
    lotti = models.TextField("lotti o seriali", blank=True,
                             help_text="per i ricambi seguiti per numero di serie o per lotto: quali escono, es. SN001 oppure "
                                       "L24A:2 (più codici separati da virgole); per i lotti, vuoto = quelli che scadono prima")
    scaricato = models.BooleanField("scaricato", default=False, editable=False)

    class Meta:
        verbose_name = "ricambio"
        verbose_name_plural = "ricambi"
        ordering = ["pk"]

    def _controlla_modificabile(self):
        stato = Riparazione.objects.filter(pk=self.riparazione_id).values_list("stato", flat=True).first()
        if stato in (Riparazione.PRONTA, Riparazione.RICONSEGNATA):
            raise ValidationError("Dopo «Pronta» i ricambi si leggono soltanto: per cambiarli, con la riparazione «Pronta», "
                                  "premi «Riporta in lavorazione».")

    def clean(self):
        if self.riparazione_id:
            self._controlla_modificabile()
        if not self.lotti.strip() or not self.prodotto_id or self.quantita is None:
            return
        from magazzino import lotti
        from magazzino.models import tracciamento
        if not tracciamento(self.prodotto):
            raise ValidationError({"lotti": f"{self.prodotto} non si segue per lotto né per numero di serie: lascia vuoto."})
        try:
            lotti.leggi(self.lotti, self.quantita, self.prodotto)
        except ValidationError as e:
            raise ValidationError({"lotti": e.messages}) from None

    def save(self, *args, **kwargs):
        if self.riparazione_id:               # anche fuori dal form (importazione, codice): mai dopo «Pronta»
            self._controlla_modificabile()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        self._controlla_modificabile()
        return super().delete(*args, **kwargs)

    @property
    def importo(self):
        return ((self.prezzo if self.prezzo is not None else self.prodotto.prezzo_vendita) * self.quantita).quantize(Decimal("0.01"))
