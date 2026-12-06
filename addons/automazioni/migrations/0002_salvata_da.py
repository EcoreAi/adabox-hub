"""Chi ha salvato la regola per ultimo: le azioni sui record usano i suoi permessi. Per le regole già salvate si parte
da chi le ha create, che finora era la persona dei permessi di «Premi un bottone»."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def da_chi_le_ha_create(apps, schema_editor):
    Regola = apps.get_model("automazioni", "Regola")
    Regola.objects.filter(salvata_da__isnull=True).update(salvata_da=models.F("creata_da"))


class Migration(migrations.Migration):

    dependencies = [
        ("automazioni", "0001_iniziale"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="regola",
            name="salvata_da",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+",
                                    to=settings.AUTH_USER_MODEL, verbose_name="salvata per ultima da"),
        ),
        migrations.RunPython(da_chi_le_ha_create, migrations.RunPython.noop),
    ]
