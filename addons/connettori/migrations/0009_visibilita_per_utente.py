"""I record arrivati con la chiave di un utente restano nascosti agli altri anche se il collegamento si spegne, cambia
o si elimina: il riferimento ricorda come è arrivato (`per_utente`) e la visibilità passa dall'account all'utente (che
con il collegamento non si elimina). Prima parte, solo schema: i campi nuovi e l'account facoltativo. I dati sono in
0010, la fine dello schema in 0011: su PostgreSQL aggiornare le righe e cambiare la tabella nella stessa transazione
può fallire («pending trigger events»)."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('connettori', '0008_ordini'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='riferimentoesterno',
            name='per_utente',
            field=models.BooleanField(default=False, editable=False, verbose_name='arrivato con la chiave di un utente'),
        ),
        migrations.AddField(
            model_name='visibilitaesterna',
            name='utente',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='visibilita_esterne',
                                    to=settings.AUTH_USER_MODEL, verbose_name='utente'),
        ),
        migrations.AlterField(
            model_name='visibilitaesterna',
            name='account',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='visibili', to='connettori.accountesterno'),
        ),
    ]
