"""Lo stato «Senza soglia di riordino»: un articolo senza soglia che finisce dentro l'orizzonte non è più «In ordine».
Le righe salvate in quel caso (stato «ok» senza data di riordino) passano subito al nuovo stato, senza aspettare il
calcolo della notte."""
from django.db import migrations, models


def senza_soglia(apps, schema_editor):
    PrevisioneArticolo = apps.get_model("previsioni", "PrevisioneArticolo")
    PrevisioneArticolo.objects.filter(stato="ok", riordino__isnull=True).update(stato="senza_soglia")


def in_ordine(apps, schema_editor):
    PrevisioneArticolo = apps.get_model("previsioni", "PrevisioneArticolo")
    PrevisioneArticolo.objects.filter(stato="senza_soglia").update(stato="ok")


class Migration(migrations.Migration):

    dependencies = [
        ('previsioni', '0007_url_nel_servizio'),
    ]

    operations = [
        migrations.AlterField(
            model_name='previsionearticolo',
            name='stato',
            field=models.CharField(choices=[('ok', 'In ordine'), ('riordina_ora', 'Riordina ora'), ('finito', 'Finito'), ('senza_soglia', 'Senza soglia di riordino'), ('nessun_consumo', 'Nessun consumo previsto'), ('oltre', "Oltre l'orizzonte")], max_length=20, verbose_name='stato'),
        ),
        migrations.RunPython(senza_soglia, in_ordine),
    ]
