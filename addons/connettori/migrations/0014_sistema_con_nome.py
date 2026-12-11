"""Il sistema dei collegamenti esterni con i nomi («HubSpot», «Odoo»): solo le scelte e l'aiuto del campo, i dati non
cambiano (un valore fuori elenco resta com'è)."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('connettori', '0013_creato_in_adabox_nella_prova'),
    ]

    operations = [
        migrations.AlterField(
            model_name='riferimentoesterno',
            name='sistema',
            field=models.CharField(choices=[('hubspot', 'HubSpot'), ('salesforce', 'Salesforce'), ('zoho', 'Zoho CRM'), ('odoo', 'Odoo')], help_text='Il sistema esterno del record.', max_length=40, verbose_name='sistema'),
        ),
    ]
