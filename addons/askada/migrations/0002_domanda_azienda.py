"""«Domande fatte» si divide per azienda: ogni domanda ricorda l'azienda in cui è stata fatta. Per quelle di prima
l'azienda si ricava dal turno dell'assistente che ha risposto (l'azienda in cui si lavorava), altrimenti dall'area di
lavoro della conversazione, altrimenti, con una sola azienda nell'istanza, è quella. Le altre restano senza azienda:
le vede solo il Global Admin. All'indietro non serve fare niente (il campo si toglie)."""
import django.db.models.deletion
from django.db import migrations, models


def attribuisci(apps, schema_editor):
    Azienda = apps.get_model("core", "Azienda")
    Domanda = apps.get_model("askada", "Domanda")
    Turno = apps.get_model("ai", "Turno")
    aziende = list(Azienda.objects.values_list("pk", flat=True)[:2])
    unica = aziende[0] if len(aziende) == 1 else None
    for domanda in Domanda.objects.filter(azienda__isnull=True).select_related("conversazione__progetto").iterator():
        azienda = None
        if domanda.conversazione_id:
            # il turno nasce subito prima della domanda (askada.pagine.chiedi): l'ultimo della conversazione fino a lì
            azienda = (Turno.objects.filter(conversazione_id=domanda.conversazione_id, iniziato__lte=domanda.creata,
                                            azienda__isnull=False)
                       .order_by("-iniziato", "-pk").values_list("azienda_id", flat=True).first())
            progetto = domanda.conversazione.progetto
            if azienda is None and progetto is not None:
                azienda = progetto.azienda_id
        azienda = azienda or unica
        if azienda is not None:
            Domanda.objects.filter(pk=domanda.pk).update(azienda_id=azienda)


class Migration(migrations.Migration):

    dependencies = [
        ("askada", "0001_iniziale"),
        ("ai", "0014_memoria_progetti_modello"),
        ("core", "0044_moduli_per_azienda"),
    ]

    operations = [
        migrations.AddField(
            model_name="domanda",
            name="azienda",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="+",
                                    to="core.azienda", verbose_name="azienda"),
        ),
        migrations.RunPython(attribuisci, migrations.RunPython.noop),
    ]
