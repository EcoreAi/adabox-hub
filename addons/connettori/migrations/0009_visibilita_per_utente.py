"""I record arrivati con la chiave di un utente restano nascosti agli altri anche se il collegamento si spegne, cambia
o si elimina: il riferimento ricorda come è arrivato (`per_utente`) e la visibilità è legata all'utente, non al suo
account (che con il collegamento si elimina)."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def avanti(apps, schema_editor):
    Visibilita = apps.get_model("connettori", "VisibilitaEsterna")
    Riferimento = apps.get_model("connettori", "RiferimentoEsterno")
    Collegamento = apps.get_model("connettori", "CollegamentoEsterno")
    visti = set()
    for v in Visibilita.objects.select_related("account").order_by("pk"):
        chiave = (v.riferimento_id, v.account.utente_id)
        if chiave in visti:                                  # lo stesso record per lo stesso utente: basta una volta
            v.delete()
            continue
        visti.add(chiave)
        v.utente_id = v.account.utente_id
        v.save(update_fields=["utente"])
    # come filtrava prima: tutti i riferimenti dei sistemi con un collegamento per utente, più quelli che qualcuno vede
    for azienda_id, sistema in Collegamento.objects.filter(per_utente=True).values_list("azienda_id", "sistema"):
        Riferimento.objects.filter(azienda_id=azienda_id, sistema=sistema).update(per_utente=True)
    Riferimento.objects.filter(pk__in=Visibilita.objects.values("riferimento_id")).update(per_utente=True)


def indietro(apps, schema_editor):
    Visibilita = apps.get_model("connettori", "VisibilitaEsterna")
    Account = apps.get_model("connettori", "AccountEsterno")
    for v in Visibilita.objects.select_related("riferimento").order_by("pk"):
        account = Account.objects.filter(utente_id=v.utente_id, collegamento__azienda_id=v.riferimento.azienda_id,
                                         collegamento__sistema=v.riferimento.sistema).first()
        if account is None:                                  # collegamento eliminato: prima non si poteva ricordare
            v.delete()
        else:
            v.account_id = account.pk
            v.save(update_fields=["account"])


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
        migrations.RunPython(avanti, indietro),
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
