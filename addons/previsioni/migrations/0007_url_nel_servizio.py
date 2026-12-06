"""L'indirizzo del servizio di previsione passa dalle impostazioni del modulo (`previsioni.url_servizio`, che cambia
anche l'Admin di un'azienda) alla riga del servizio, che cambia solo il Global Admin: quello salvato si copia e
l'impostazione si toglie. All'indietro l'indirizzo torna nelle impostazioni."""
from django.db import migrations, models

CHIAVE = "previsioni.url_servizio"


def _servizio(apps):
    ServizioPrevisioni = apps.get_model("previsioni", "ServizioPrevisioni")
    return ServizioPrevisioni.objects.order_by("pk").first() or ServizioPrevisioni.objects.create()


def sposta_url(apps, schema_editor):
    Parametro = apps.get_model("core", "Parametro")
    salvato = Parametro.objects.filter(chiave=CHIAVE, azienda__isnull=True).first()
    url = salvato.valore.strip() if salvato and isinstance(salvato.valore, str) else ""
    if url:
        servizio = _servizio(apps)
        servizio.url = url[:300]
        servizio.save(update_fields=["url"])
    Parametro.objects.filter(chiave=CHIAVE).delete()


def rimetti_url(apps, schema_editor):
    Parametro = apps.get_model("core", "Parametro")
    ServizioPrevisioni = apps.get_model("previsioni", "ServizioPrevisioni")
    url = (ServizioPrevisioni.objects.order_by("pk").values_list("url", flat=True).first() or "").strip()
    if url:
        Parametro.objects.update_or_create(chiave=CHIAVE, azienda=None, defaults={"valore": url})


class Migration(migrations.Migration):

    dependencies = [
        ("previsioni", "0006_etichette_previsioni"),
        ("core", "0006_parametri"),
    ]

    operations = [
        migrations.AddField(
            model_name="servizioprevisioni",
            name="url",
            field=models.CharField(blank=True, editable=False, max_length=300, verbose_name="indirizzo del servizio"),
        ),
        migrations.RunPython(sposta_url, rimetti_url),
    ]
