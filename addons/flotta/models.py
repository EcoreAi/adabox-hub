"""Parco auto: veicoli con assegnatario, scadenze e chilometri; contratti di noleggio o leasing; costi."""
import calendar
import datetime
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Max, Sum
from django.utils import timezone

from core.mixins import AziendaMixin

SCADENZE = [("assicurazione", "Assicurazione"), ("bollo", "Bollo"), ("revisione", "Revisione"), ("tagliando", "Tagliando")]


class Veicolo(AziendaMixin):
    PROPRIETA, NOLEGGIO, LEASING = "proprieta", "noleggio", "leasing"
    SCELTA_SOLO_ATTIVI = "attivo"           # in costi e contratti si scelgono i veicoli in uso; un record tiene il suo
    targa = models.CharField("targa", max_length=12)
    modello = models.CharField("marca e modello", max_length=120)
    tipo_possesso = models.CharField("possesso", max_length=10, default=PROPRIETA,
                                     choices=[(PROPRIETA, "Di proprietà"), (NOLEGGIO, "Noleggio a lungo termine"), (LEASING, "Leasing")])
    alimentazione = models.CharField("alimentazione", max_length=12, blank=True,
                                     choices=[("benzina", "Benzina"), ("diesel", "Diesel"), ("ibrida", "Ibrida"), ("elettrica", "Elettrica"), ("gpl", "GPL/Metano")])
    assegnato_a = models.ForeignKey("personale.Dipendente", on_delete=models.SET_NULL, null=True, blank=True, related_name="veicoli",
                                    verbose_name="assegnato a")
    uso_promiscuo = models.BooleanField("uso anche privato", default=False, help_text="fringe benefit in busta paga: informalo al consulente")
    km = models.PositiveIntegerField("chilometri", default=0)
    immatricolato_il = models.DateField("immatricolato il", null=True, blank=True)
    assicurazione_al = models.DateField("assicurazione fino al", null=True, blank=True)
    bollo_al = models.DateField("bollo fino al", null=True, blank=True)
    revisione_al = models.DateField("prossima revisione", null=True, blank=True)
    tagliando_al = models.DateField("prossimo tagliando", null=True, blank=True)
    tagliando_km = models.PositiveIntegerField("tagliando ai km", null=True, blank=True)
    attivo = models.BooleanField("in uso", default=True)
    note = models.TextField("note", blank=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "veicolo"
        verbose_name_plural = "veicoli"
        ordering = ["targa"]
        constraints = [models.UniqueConstraint(fields=["azienda", "targa"], name="flotta_targa_unica")]
        permissions = [("vedi_tutti_veicoli", "Vede tutti i veicoli e i loro costi, non solo i propri")]

    def __str__(self):
        return f"{self.targa} · {self.modello}"

    def clean(self):
        self.targa = "".join(self.targa.split()).upper()

    def scadenze(self, entro=30, oggi=None):
        """[(nome, data, scaduta)] delle scadenze entro `entro` giorni (o già passate)."""
        oggi = oggi or timezone.localdate()
        limite = oggi + datetime.timedelta(days=entro)
        voci = [(n, getattr(self, f"{c}_al")) for c, n in SCADENZE]
        risultato = [(n, d, d < oggi) for n, d in voci if d and d <= limite]
        if self.tagliando_km and self.km >= self.tagliando_km - 500:
            risultato.append(("Tagliando ai km", None, self.km >= self.tagliando_km))
        return risultato

    def cambia_km(self, km, autore=None, perche=""):
        """Porta i chilometri a `km` e lo scrive tra i messaggi del veicolo, come una modifica dal form."""
        from core import chatter
        if km == self.km:
            return
        prima = chatter.testo_campo(self, "km")
        Veicolo.objects.filter(pk=self.pk).update(km=km)
        self.km = km
        chatter.scrivi(self, autore, perche, tipo="tracciamento",
                       modifiche=[{"campo": "km", "label": "Chilometri", "prima": prima, "dopo": chatter.testo_campo(self, "km")}])


class ContrattoVeicolo(AziendaMixin):
    """Noleggio a lungo termine o leasing: con chi, quanto al mese, fino a quando e quanti km compresi."""
    veicolo = models.ForeignKey(Veicolo, on_delete=models.CASCADE, related_name="contratti", verbose_name="veicolo")
    fornitore = models.ForeignKey("contatti.Contatto", on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="società")
    dal = models.DateField("dal")
    al = models.DateField("al")
    canone = models.DecimalField("canone mensile (€)", max_digits=10, decimal_places=2)
    km_compresi = models.PositiveIntegerField("km compresi", null=True, blank=True)
    riscatto = models.DecimalField("riscatto (€)", max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "contratto del veicolo"
        verbose_name_plural = "contratti dei veicoli"
        ordering = ["-dal"]

    def __str__(self):
        return f"{self.veicolo} dal {self.dal:%d/%m/%Y}"

    def clean(self):
        if self.dal and self.al and self.al < self.dal:
            raise ValidationError({"al": "La fine viene dopo l'inizio."})
        if self.dal and self.al and self.veicolo_id:
            altro = (ContrattoVeicolo.objects.filter(veicolo_id=self.veicolo_id, dal__lte=self.al, al__gte=self.dal)
                     .exclude(pk=self.pk).order_by("dal").first())
            if altro is not None:              # i canoni conterebbero due volte negli stessi mesi
                raise ValidationError({"dal": f"Il veicolo ha già un contratto dal {altro.dal:%d/%m/%Y} al "
                                              f"{altro.al:%d/%m/%Y}: due contratti dello stesso veicolo non si "
                                              "sovrappongono."})


class CostoVeicolo(AziendaMixin):
    TIPI = [("carburante", "Carburante o ricarica"), ("manutenzione", "Manutenzione"), ("pneumatici", "Pneumatici"),
            ("assicurazione", "Assicurazione"), ("bollo", "Bollo"), ("pedaggi", "Pedaggi e parcheggi"), ("multa", "Multa"), ("altro", "Altro")]
    veicolo = models.ForeignKey(Veicolo, on_delete=models.CASCADE, related_name="costi", verbose_name="veicolo")
    data = models.DateField("data", default=timezone.localdate)
    tipo = models.CharField("tipo", max_length=14, choices=TIPI, default="carburante")
    importo = models.DecimalField("importo (€)", max_digits=10, decimal_places=2)
    km = models.PositiveIntegerField("km al momento", null=True, blank=True, help_text="aggiorna i chilometri del veicolo")
    litri = models.DecimalField("litri o kWh", max_digits=8, decimal_places=2, null=True, blank=True)
    descrizione = models.CharField("descrizione", max_length=200, blank=True)
    dipendente = models.ForeignKey("personale.Dipendente", on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="chi")
    # i km del veicolo prima che questo costo li alzasse (vuoto se non li ha alzati): correggendo o cancellando il
    # costo, il veicolo torna lì
    km_veicolo_prima = models.PositiveIntegerField("km del veicolo prima del costo", null=True, blank=True, editable=False)

    class Meta(AziendaMixin.Meta):
        verbose_name = "costo del veicolo"
        verbose_name_plural = "costi dei veicoli"
        ordering = ["-data", "-pk"]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.importo} € · {self.veicolo.targa}"

    def save(self, *args, **kwargs):
        """I km del costo alzano quelli del veicolo, e il cambio va tra i messaggi del veicolo. Se il costo li aveva
        alzati e ora cambiano i km o il veicolo, prima il veicolo torna ai km di prima (vedi riporta_km)."""
        autore = getattr(self, "_autore", None)
        with transaction.atomic():
            prima = (CostoVeicolo.objects.filter(pk=self.pk).values("veicolo_id", "km", "km_veicolo_prima").first()
                     if self.pk else None)
            super().save(*args, **kwargs)
            if prima and prima["km_veicolo_prima"] is not None and (prima["veicolo_id"], prima["km"]) != (self.veicolo_id, self.km):
                riporta_km(prima["veicolo_id"], prima["km"], prima["km_veicolo_prima"], escluso=self.pk, autore=autore,
                           perche=f"Corretto il costo «{self.get_tipo_display()}» del {self.data:%d/%m/%Y}.")
                self.km_veicolo_prima = None
                CostoVeicolo.objects.filter(pk=self.pk).update(km_veicolo_prima=None)
            veicolo = Veicolo.objects.select_for_update().get(pk=self.veicolo_id)
            if self.km and self.km > veicolo.km:
                self.km_veicolo_prima = veicolo.km
                CostoVeicolo.objects.filter(pk=self.pk).update(km_veicolo_prima=veicolo.km)
                veicolo.cambia_km(self.km, autore, f"Dal costo «{self.get_tipo_display()}» del {self.data:%d/%m/%Y}.")
            self.veicolo.km = veicolo.km


def riporta_km(veicolo_id, km_del_costo, km_prima, escluso=None, autore=None, perche=""):
    """Un costo che aveva portato i km del veicolo a `km_del_costo` cambia o se ne va: se il veicolo ha ancora quei km
    (nessuno li ha cambiati dopo), tornano al più alto tra i km di prima del costo e quelli degli altri costi."""
    veicolo = Veicolo.objects.select_for_update().filter(pk=veicolo_id).first()
    if veicolo is None or veicolo.km != km_del_costo:
        return
    altri = (CostoVeicolo.objects.filter(veicolo_id=veicolo_id, km__isnull=False).exclude(pk=escluso)
             .aggregate(m=Max("km"))["m"] or 0)
    veicolo.cambia_km(max(km_prima, altri), autore, perche)


def costo_eliminato(sender, instance, origin=None, **kwargs):
    """Cancellato un costo che aveva alzato i km del veicolo, il veicolo torna indietro (non se se ne va il veicolo)."""
    if isinstance(origin, Veicolo) or getattr(origin, "model", None) is Veicolo:
        return
    if instance.km_veicolo_prima is not None:
        riporta_km(instance.veicolo_id, instance.km, instance.km_veicolo_prima, escluso=instance.pk,
                   perche=f"Eliminato il costo «{instance.get_tipo_display()}» del {instance.data:%d/%m/%Y}.")


def _mesi_dopo(data, mesi):
    """La stessa data `mesi` mesi dopo; nei mesi più corti l'ultimo giorno (31/01 + 1 → 28/02, + 2 → 31/03)."""
    anno, mese = divmod(data.month - 1 + mesi, 12)
    anno, mese = data.year + anno, mese + 1
    return data.replace(year=anno, month=mese, day=min(data.day, calendar.monthrange(anno, mese)[1]))


def canoni_nell_anno(contratto, anno, fino_al=None):
    """Quanti canoni del contratto cadono nell'anno (con `fino_al`, solo quelli caduti fino a quel giorno). I mesi si
    contano da «dal»: il canone cade ogni mese nello stesso giorno finché non supera «al», e va nell'anno in cui cade.
    Dal 15/12/2025 al 14/12/2026 sono 12 canoni, uno nel 2025 e undici nel 2026 (contare ogni mese toccato ne dava 13)."""
    dal, al = contratto.dal, min(contratto.al, fino_al) if fino_al else contratto.al
    primo = max(0, (anno - dal.year) * 12 - (dal.month - 1))          # il primo mese di contratto che cade nell'anno
    ultimo = (anno - dal.year) * 12 + 12 - dal.month                   # quello di dicembre
    return sum(1 for k in range(primo, ultimo + 1) if _mesi_dopo(dal, k) <= al)


def riepilogo_costi(veicolo, anno=None, con_canoni=True, fino_al=None):
    """Le spese dell'anno e, con `con_canoni` (a chi vede i contratti), i canoni e il totale. Senza, «canoni» e
    «totale» sono None: i contratti non si leggono nemmeno sommati. Con `fino_al` (la sezione «Costi del …» della
    scheda passa oggi) contano le spese e i canoni dell'anno fino a quel giorno, non quelli dei mesi che verranno."""
    anno = anno or timezone.localdate().year
    costi = veicolo.costi.filter(data__year=anno)
    if fino_al:
        costi = costi.filter(data__lte=fino_al)
    totale = costi.aggregate(t=Sum("importo"))["t"] or Decimal(0)
    canoni = None
    if con_canoni:
        canoni = sum((c.canone * canoni_nell_anno(c, anno, fino_al) for c in veicolo.contratti.all()), Decimal(0))
    per_tipo = {r["tipo"]: r["t"] for r in costi.values("tipo").annotate(t=Sum("importo"))}
    return {"anno": anno, "fino_al": fino_al, "costi": totale, "con_canoni": con_canoni, "canoni": canoni,
            "totale": totale + canoni if con_canoni else None,
            "per_tipo": [(dict(CostoVeicolo.TIPI)[k], v) for k, v in sorted(per_tipo.items(), key=lambda x: -x[1])]}
