from django.db import migrations, models
from django.utils import timezone


def gia_avvisati(apps, schema_editor):
    """I ticket già avvisati con la scadenza passata non ricevono un altro avviso subito dopo l'aggiornamento."""
    Ticket = apps.get_model("helpdesk", "Ticket")
    Ticket.objects.filter(sla_avvisato=True, scadenza_sla__lte=timezone.now()).update(sla_scaduto_avvisato=True)


class Migration(migrations.Migration):
    """Gli avvisi SLA sono due, «sta per superare» e «ha superato»: si ricorda anche il secondo."""

    dependencies = [
        ('helpdesk', '0003_ticket_riaperto_il'),
    ]

    operations = [
        migrations.AddField(
            model_name='ticket',
            name='sla_scaduto_avvisato',
            field=models.BooleanField(default=False, editable=False),
        ),
        migrations.AlterField(
            model_name='ticket',
            name='email_cliente',
            field=models.EmailField(blank=True, help_text='riceve i messaggi del ticket e può rispondere per email; vuota, si copia dal cliente; se cambi il cliente, segue quello nuovo', max_length=254, verbose_name='email del cliente'),
        ),
        migrations.RunPython(gia_avvisati, migrations.RunPython.noop),
    ]
