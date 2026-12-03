from django.db import migrations, models


def compila(apps, schema_editor):
    """Le parole dei frammenti già indicizzati: senza, la ricerca per parole chiave non li troverebbe finché il testo
    non cambia. Nessun vettore da rifare."""
    from ai.radici import campo

    Frammento = apps.get_model("ai", "Frammento")
    lotto = []
    for f in Frammento.objects.only("pk", "titolo", "testo").iterator(chunk_size=1000):
        f.parole = campo(f.titolo, f.testo)
        lotto.append(f)
        if len(lotto) >= 500:
            Frammento.objects.bulk_update(lotto, ["parole"])
            lotto = []
    if lotto:
        Frammento.objects.bulk_update(lotto, ["parole"])


class Migration(migrations.Migration):

    dependencies = [
        ("ai", "0047_primo_accesso"),
    ]

    operations = [
        migrations.AddField(
            model_name="frammento",
            name="parole",
            field=models.TextField(blank=True, default="", help_text="le parole di titolo e testo come le confronta la ricerca (radici, codici interi), separate da spazi e con uno spazio in testa e in coda", verbose_name="parole"),
        ),
        migrations.RunPython(compila, migrations.RunPython.noop),
    ]
