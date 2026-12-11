"""«Da controllare» per i collegamenti il cui ultimo giro non è riuscito: colonna e filtro della lista."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sharepoint', '0003_nome_su_sharepoint'),
    ]

    operations = [
        migrations.AlterField(
            model_name='collegamentosharepoint',
            name='in_errore',
            field=models.BooleanField(default=False, editable=False,
                                      help_text="l'ultimo giro non è riuscito: l'«Ultimo esito» dice che cosa sistemare",
                                      verbose_name='da controllare'),
        ),
    ]
