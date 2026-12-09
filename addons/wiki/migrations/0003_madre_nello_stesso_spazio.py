from django.db import migrations, models
from django.db.models import F


def madri_nello_stesso_spazio(apps, schema_editor):
    """Le pagine rimaste in uno spazio con la madre in un altro (spostate prima che il ramo seguisse la madre) perdono
    «Sotto la pagina» e salgono in cima al loro spazio: nessuna cambia spazio, quindi nessuna diventa visibile a chi
    non la leggeva."""
    PaginaWiki = apps.get_model("wiki", "PaginaWiki")
    PaginaWiki.objects.filter(padre__isnull=False).exclude(padre__spazio=F("spazio")).update(padre=None)


class Migration(migrations.Migration):

    dependencies = [
        ('wiki', '0002_domande'),
    ]

    operations = [
        migrations.AlterField(
            model_name='spaziowiki',
            name='aperto',
            field=models.BooleanField(default=True, help_text='se no, solo i membri; scrivono sempre e solo i membri con «Legge e scrive» (e i responsabili della wiki)', verbose_name="tutta l'azienda legge"),
        ),
        migrations.RunPython(madri_nello_stesso_spazio, migrations.RunPython.noop),
    ]
