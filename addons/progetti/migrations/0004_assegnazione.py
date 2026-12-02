"""Gli assegnatari dei compiti con la data di assegnazione: la tabella resta quella di prima (nessun dato si sposta),
cambia solo il modello che la descrive; poi la colonna nuova, che per le assegnazioni di prima prende la data di
creazione del compito."""
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models
from django.db.models import OuterRef, Subquery


def dalla_creazione(apps, schema_editor):
    Assegnazione = apps.get_model("progetti", "Assegnazione")
    Compito = apps.get_model("progetti", "Compito")
    Assegnazione.objects.update(dal=Subquery(Compito.objects.filter(pk=OuterRef("compito_id")).values("creato")[:1]))


class Migration(migrations.Migration):

    dependencies = [
        ("progetti", "0003_visibile_cliente"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.CreateModel(
                    name="Assegnazione",
                    fields=[
                        ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                        ("compito", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="assegnazioni",
                                                      to="progetti.compito", verbose_name="compito")),
                        ("utente", models.ForeignKey(db_column="user_id", on_delete=django.db.models.deletion.CASCADE,
                                                     related_name="+", to=settings.AUTH_USER_MODEL, verbose_name="persona")),
                    ],
                    options={
                        "verbose_name": "assegnazione",
                        "verbose_name_plural": "assegnazioni",
                        "db_table": "progetti_compito_assegnatari",
                        "unique_together": {("compito", "utente")},
                    },
                ),
                migrations.AlterField(
                    model_name="compito",
                    name="assegnatari",
                    field=models.ManyToManyField(blank=True, related_name="compiti", through="progetti.Assegnazione",
                                                 to=settings.AUTH_USER_MODEL, verbose_name="assegnatari"),
                ),
            ],
        ),
        migrations.AddField(
            model_name="assegnazione",
            name="dal",
            field=models.DateTimeField(default=django.utils.timezone.now, verbose_name="assegnato il"),
        ),
        migrations.RunPython(dalla_creazione, migrations.RunPython.noop),
    ]
