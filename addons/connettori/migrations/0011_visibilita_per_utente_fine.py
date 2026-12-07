"""Fine dello schema (vedi 0009): la visibilità resta legata solo all'utente, un utente per record."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('connettori', '0010_visibilita_per_utente_dati'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='visibilitaesterna',
            name='connettori_visibilita_unica',
        ),
        migrations.RemoveField(
            model_name='visibilitaesterna',
            name='account',
        ),
        migrations.AlterField(
            model_name='visibilitaesterna',
            name='utente',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='visibilita_esterne',
                                    to=settings.AUTH_USER_MODEL, verbose_name='utente'),
        ),
        migrations.AddConstraint(
            model_name='visibilitaesterna',
            constraint=models.UniqueConstraint(fields=('riferimento', 'utente'), name='connettori_visibilita_unica_utente'),
        ),
    ]
