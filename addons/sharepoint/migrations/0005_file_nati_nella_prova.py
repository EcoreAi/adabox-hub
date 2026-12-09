"""I file nati sulla SharePoint finta (Benvenuto.txt, le simulazioni) si riconoscono: in prova vanno lì solo loro, e
passando al collegamento vero i loro documenti vanno nel cestino. I file di prima restano come sono, senza il segno."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sharepoint', '0004_da_controllare'),
    ]

    operations = [
        migrations.AddField(
            model_name='fileprova',
            name='nato_su_sharepoint',
            field=models.BooleanField(default=False),
        ),
    ]
