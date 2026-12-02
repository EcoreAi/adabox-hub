from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('flotta', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='veicolo',
            options={'ordering': ['targa'], 'permissions': [('vedi_tutti_veicoli', 'Vede tutti i veicoli e i loro costi, non solo i propri')],
                     'verbose_name': 'veicolo', 'verbose_name_plural': 'veicoli'},
        ),
    ]
