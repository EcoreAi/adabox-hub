"""Data, cliente o fornitore e tipo di documento nei frammenti, per i filtri della ricerca di Ada. Si compilano al
prossimo giro dell'indicizzazione (o subito con `manage.py ai_indicizza`), senza rifare i vettori."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('ai', '0048_frammento_parole'),
    ]

    operations = [
        migrations.AddField(
            model_name='frammento',
            name='contatto_id',
            field=models.PositiveBigIntegerField(blank=True, db_index=True, help_text='il contatto a cui è legato il record, la nota o il documento', null=True, verbose_name='cliente o fornitore'),
        ),
        migrations.AddField(
            model_name='frammento',
            name='data',
            field=models.DateField(blank=True, help_text='la data del record (es. della fattura), della nota o del caricamento del documento', null=True, verbose_name='data'),
        ),
        migrations.AddField(
            model_name='frammento',
            name='tipo_documento',
            field=models.CharField(blank=True, help_text='la cartella e i tag del documento', max_length=250, verbose_name='tipo di documento'),
        ),
        migrations.AddIndex(
            model_name='frammento',
            index=models.Index(fields=['azienda', 'data'], name='ai_framment_azienda_35e0a8_idx'),
        ),
    ]
