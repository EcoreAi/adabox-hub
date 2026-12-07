"""I consumi AI tengono le condizioni con cui sono contati: ricarico, cambio dollaro → euro e quando si sono fissate
(formula, quota e quota della voce c'erano già). Un mese chiuso si fissa al primo invio dopo la sua fine e non si
riconta più con le condizioni di oggi.

Le righe dei mesi già chiusi si fissano adesso, con i valori che hanno, senza ricalcoli. Quelle del mese in corso e
del mese prima (che le istanze rimandano ancora) ricevono il ricarico dell'istanza e il cambio di oggi: con questi
sono state contate all'ultimo invio, e con questi si contano le quantità del mese prima arrivate in ritardo. Le righe
più vecchie restano senza ricarico e cambio: non si sa più con quali erano contate, e non si ricalcolano mai.
All'indietro le colonne nuove spariscono e basta."""
import datetime
from decimal import Decimal, InvalidOperation

from django.db import migrations, models
from django.utils import timezone


def _cambio(Parametro):
    """Come rivendita.servizi.cambio(): il valore globale, se no 1."""
    p = Parametro.objects.filter(chiave="rivendita.cambio_usd_eur", azienda__isnull=True).first()
    try:
        valore = Decimal(str(p.valore)) if p is not None and p.valore is not None else Decimal(1)
    except InvalidOperation:
        valore = Decimal(1)
    return (valore if valore.is_finite() and valore else Decimal(1)).quantize(Decimal("0.000001"))


def fissa_i_mesi_chiusi(apps, schema_editor, oggi=None):
    ConsumoAI = apps.get_model("rivendita", "ConsumoAI")
    questo = (oggi or timezone.localdate()).replace(day=1)
    prima = (questo - datetime.timedelta(days=1)).replace(day=1)
    cambio = _cambio(apps.get_model("core", "Parametro"))
    for riga in ConsumoAI.objects.filter(mese__gte=prima).select_related("istanza__piano"):
        istanza = riga.istanza
        ricarico = istanza.piano.ai_ricarico if istanza.ai_ricarico is None else istanza.ai_ricarico
        ConsumoAI.objects.filter(pk=riga.pk).update(ricarico=ricarico, cambio=cambio)    # «aggiornato il» resta
    ConsumoAI.objects.filter(mese__lt=questo).update(fissate_il=timezone.now())


class Migration(migrations.Migration):

    dependencies = [
        ('rivendita', '0007_costi_della_voce'),
        ('core', '0006_parametri'),
    ]

    operations = [
        migrations.AddField(
            model_name='consumoai',
            name='cambio',
            field=models.DecimalField(blank=True, decimal_places=6, help_text='euro per un dollaro; vuoto = non registrato (mesi chiusi prima di Rivendita 1.7)', max_digits=12, null=True, verbose_name='cambio dollaro → euro'),
        ),
        migrations.AddField(
            model_name='consumoai',
            name='fissate_il',
            field=models.DateTimeField(blank=True, help_text='vuoto = mese in corso: segue le condizioni di oggi', null=True, verbose_name='condizioni fissate il'),
        ),
        migrations.AddField(
            model_name='consumoai',
            name='ricarico',
            field=models.DecimalField(blank=True, decimal_places=2, help_text='vuoto = non registrato (mesi chiusi prima di Rivendita 1.7)', max_digits=6, null=True, verbose_name='ricarico (%)'),
        ),
        migrations.RunPython(fissa_i_mesi_chiusi, migrations.RunPython.noop),
    ]
