"""I gruppi di messaggi diretti si riconoscono da un campo, non più dal numero di persone: da un gruppo ora si esce, e un
gruppo rimasto con due persone non deve diventare il loro messaggio diretto a due. Quelli che ci sono già sono i
messaggi diretti con tre o più persone (finora da un gruppo non si usciva). All'indietro il campo se ne va."""
from django.db import migrations, models
from django.db.models import Count


def segna_gruppi(apps, schema_editor):
    Canale = apps.get_model("discuss", "Canale")
    gruppi = Canale.objects.filter(tipo="diretto").annotate(n=Count("iscrizioni")).filter(n__gte=3).values_list("pk", flat=True)
    Canale.objects.filter(pk__in=list(gruppi)).update(gruppo=True)


class Migration(migrations.Migration):

    dependencies = [
        ("discuss", "0019_domanda_senza_risposta_dal_portale"),
    ]

    operations = [
        migrations.AddField(
            model_name="canale",
            name="gruppo",
            field=models.BooleanField(default=False, editable=False, help_text="Messaggi diretti nati tra tre o più persone: restano un gruppo anche quando qualcuno esce.", verbose_name="gruppo"),
        ),
        migrations.RunPython(segna_gruppi, migrations.RunPython.noop),
    ]
