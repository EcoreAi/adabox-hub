from django.db import migrations, models


def evase(apps, schema_editor):
    """Le richieste con «Evasa il» non sono più aperte."""
    RichiestaInteressato = apps.get_model("privacy", "RichiestaInteressato")
    RichiestaInteressato.objects.filter(evasa_il__isnull=False).update(aperta=False)


class Migration(migrations.Migration):

    dependencies = [
        ('privacy', '0001_iniziale'),
    ]

    operations = [
        migrations.AddField(
            model_name='richiestainteressato',
            name='aperta',
            field=models.BooleanField(default=True, editable=False, help_text='«Evasa il» ancora vuoto', verbose_name='aperta'),
        ),
        migrations.RunPython(evase, migrations.RunPython.noop),
        migrations.AlterModelOptions(
            name='richiestainteressato',
            options={'ordering': ['-aperta', 'evasa_il', 'scadenza', '-pk'], 'verbose_name': 'richiesta di un interessato', 'verbose_name_plural': 'richieste degli interessati'},
        ),
    ]
