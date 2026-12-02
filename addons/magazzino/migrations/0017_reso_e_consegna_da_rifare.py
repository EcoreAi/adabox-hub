import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('magazzino', '0016_ripartizione_fissato_prima'),
    ]

    operations = [
        migrations.AddField(
            model_name='nonconformita',
            name='consegna_reso',
            field=models.ForeignKey(blank=True, editable=False, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='+', to='magazzino.consegna', verbose_name='documento di reso'),
        ),
        migrations.AddField(
            model_name='tappaviaggio',
            name='da_rifare',
            field=models.ForeignKey(blank=True, editable=False, help_text='nata quando la tappa non è stata consegnata', null=True,
                                    on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='magazzino.consegna',
                                    verbose_name='consegna da rifare'),
        ),
    ]
