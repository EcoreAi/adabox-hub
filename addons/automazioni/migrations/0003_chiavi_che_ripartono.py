"""«Un ticket è ancora aperto» e «Un preventivo inviato resta senza risposta» ripartono: la chiave ha la riapertura del
ticket e la data del preventivo (catalogo.chiave_aperto e chiave_risposta). Le esecuzioni già scritte prendono la
chiave nuova del loro record, così le regole non agiscono una seconda volta sugli stessi record."""
from django.db import migrations


def _modello(apps, etichetta):
    try:
        return apps.get_model(etichetta)
    except LookupError:                     # il modulo non è installato
        return None


def chiavi_nuove(apps, schema_editor):
    Esecuzione = apps.get_model("automazioni", "Esecuzione")
    Ordine, Ticket = _modello(apps, "vendite.OrdineVendita"), _modello(apps, "helpdesk.Ticket")
    vecchie = Esecuzione.objects.filter(regola__evento="ordine.senza_risposta", chiave="risposta")
    if Ordine is not None and vecchie.exists():
        date = dict(Ordine.objects.filter(pk__in=vecchie.values("object_id")).values_list("pk", "data"))
        for e in vecchie:
            if e.object_id in date:
                e.chiave = f"r{date[e.object_id]:%Y%m%d}"
                e.save(update_fields=["chiave"])
    vecchie = Esecuzione.objects.filter(regola__evento="ticket.aperto_da", chiave="aperto")
    if Ticket is not None and vecchie.exists():
        riaperti = dict(Ticket.objects.filter(pk__in=vecchie.values("object_id"), riaperto_il__isnull=False)
                        .values_list("pk", "riaperto_il"))
        for e in vecchie:
            quando = riaperti.get(e.object_id)
            if quando is not None and e.creata >= quando:       # aveva già agito dopo l'ultima riapertura
                e.chiave = f"aperto{quando:%Y%m%d%H%M}"
                e.save(update_fields=["chiave"])


class Migration(migrations.Migration):

    dependencies = [
        ("automazioni", "0002_salvata_da"),
    ]

    operations = [
        migrations.RunPython(chiavi_nuove, migrations.RunPython.noop),
    ]
