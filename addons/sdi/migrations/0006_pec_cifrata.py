"""Gli indirizzi della PEC portano utente e password: da «testo» diventano «segreto», cifrati. Quelli già salvati in
chiaro si cifrano qui."""
from django.db import migrations

CHIAVI = ("sdi.pec_smtp", "sdi.pec_imap")


def cifra_in_chiaro(apps, schema_editor):
    from core.cifratura import SegretoIlleggibile, cifra, decifra
    Parametro = apps.get_model("core", "Parametro")
    for p in Parametro.objects.filter(chiave__in=CHIAVI):
        if not isinstance(p.valore, str) or not p.valore or p.valore.startswith("gAAAA"):
            continue                                        # vuoto o già cifrato
        try:
            decifra(p.valore)
            continue
        except SegretoIlleggibile:
            pass
        p.valore = cifra(p.valore)
        p.save(update_fields=["valore"])


class Migration(migrations.Migration):
    dependencies = [("sdi", "0005_proprieta"), ("core", "0006_parametri")]
    operations = [migrations.RunPython(cifra_in_chiaro, migrations.RunPython.noop)]
