"""I record del sistema finto che il giro in prova ha creato in adabox si riconoscono, per toglierli passando al
collegamento vero. I record di prima restano come sono, senza il segno."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('connettori', '0012_nato_in_adabox'),
    ]

    operations = [
        migrations.AddField(
            model_name='recordprova',
            name='creato_in_adabox',
            field=models.BooleanField(default=False),
        ),
    ]
