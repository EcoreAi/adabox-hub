import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """Un caso di test usato in un collaudo non si elimina più: prima se ne andavano i suoi esiti, anche dai collaudi
    conclusi. Eliminare il progetto o il collaudo porta ancora via le esecuzioni."""

    dependencies = [
        ('qualita', '0001_iniziale'),
    ]

    operations = [
        migrations.AlterField(
            model_name='esecuzione',
            name='caso',
            field=models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='esecuzioni',
                                    to='qualita.casotest', verbose_name='caso'),
        ),
    ]
