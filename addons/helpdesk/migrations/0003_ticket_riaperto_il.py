from django.db import migrations, models


class Migration(migrations.Migration):
    """Quando un ticket chiuso torna aperto lo SLA riparte da lì: il momento della riapertura."""

    dependencies = [
        ('helpdesk', '0002_approvazione_cronometro_guida'),
    ]

    operations = [
        migrations.AddField(
            model_name='ticket',
            name='riaperto_il',
            field=models.DateTimeField(blank=True, editable=False, help_text="l'ultima volta che il ticket è tornato aperto: lo SLA conta da qui", null=True, verbose_name='riaperto il'),
        ),
    ]
