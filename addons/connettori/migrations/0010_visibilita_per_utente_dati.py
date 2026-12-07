"""Solo dati (vedi 0009): l'utente di ogni visibilità dal suo account, e `per_utente` sui riferimenti che il filtro
considerava già (i sistemi con un collegamento per utente) e su quelli che qualcuno vede."""
from django.db import migrations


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
        ('connettori', '0009_visibilita_per_utente'),
    ]

    operations = [
        migrations.RunPython(avanti, indietro),
    ]
