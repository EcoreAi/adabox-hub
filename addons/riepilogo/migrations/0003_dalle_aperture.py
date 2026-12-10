from django.db import migrations, models


class Migration(migrations.Migration):
    """Il riepilogo conta dalle sue aperture, non più dal login: l'accesso precedente diventa l'apertura precedente
    (la prima apertura dopo l'aggiornamento la sposta all'ultima apertura dei giorni prima) e l'ultimo accesso, che
    nessuno legge più, se ne va."""

    dependencies = [
        ('riepilogo', '0002_silenziate'),
    ]

    operations = [
        migrations.RenameField(model_name='preferenza', old_name='accesso_precedente', new_name='apertura_precedente'),
        migrations.AlterField(
            model_name='preferenza',
            name='apertura_precedente',
            field=models.DateTimeField(blank=True, editable=False, help_text="l'ultima apertura dei giorni prima: da qui contano le novità", null=True, verbose_name='apertura precedente'),
        ),
        migrations.RemoveField(model_name='preferenza', name='ultimo_accesso'),
        migrations.AlterField(
            model_name='preferenza',
            name='aperto_il',
            field=models.DateTimeField(blank=True, editable=False, null=True, verbose_name='ultima apertura'),
        ),
        migrations.AlterField(
            model_name='preferenza',
            name='mostra_al_login',
            field=models.BooleanField(default=True, verbose_name='apri da solo ogni giorno'),
        ),
    ]
