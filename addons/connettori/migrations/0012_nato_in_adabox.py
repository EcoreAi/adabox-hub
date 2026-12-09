"""I record nati in adabox e scritti nel sistema con la chiave di chi li salva seguono le regole di sempre
(nato_in_adabox). I collegamenti esterni di prima restano come sono, senza il segno."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('connettori', '0011_visibilita_per_utente_fine'),
    ]

    operations = [
        migrations.AddField(
            model_name='riferimentoesterno',
            name='nato_in_adabox',
            field=models.BooleanField(default=False, editable=False, verbose_name='nato in adabox'),
        ),
    ]
