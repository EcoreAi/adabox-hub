"""Le domande all'assistente del portale delle persone anonimizzate prima di Privacy 1.0.4 si cancellano, con le
risposte: allora l'anonimizzazione toglieva l'accesso al portale ma lasciava le domande. Dalla 1.0.4 le cancella lei.

L'utente anonimizzato si riconosce da ciò che l'anonimizzazione gli lascia (privacy.servizi._anonimizza_portale): nome
utente «anonimizzato-<il suo numero>», non attivo, senza email né nome, utente esterno. Un utente sospeso o rimasto
senza accesso tiene il nome utente e l'email: le sue domande restano. Le domande non entrano nel registro delle
modifiche (la loro vista ha storico = False): non c'è altro da pulire. Si può rifare: la seconda volta non trova niente.
All'indietro non fa niente."""
from django.conf import settings
from django.db import migrations


def anonimizzati(apps):
    """I numeri degli utenti anonimizzati: il nome utente è proprio «anonimizzato-» seguito dal loro numero."""
    Utente = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    candidati = Utente.objects.filter(username__startswith="anonimizzato-", is_active=False, email="", first_name="",
                                      last_name="", profilo__esterno=True)
    return [pk for pk, nome in candidati.values_list("pk", "username") if nome == f"anonimizzato-{pk}"]


def cancella(apps, schema_editor):
    DomandaPortale = apps.get_model("discuss", "DomandaPortale")
    DomandaPortale.objects.filter(utente__in=anonimizzati(apps)).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("discuss", "0017_modelli_da_inviare"),
        ("core", "0045_prima_pagina"),                   # ProfiloUtente.esterno
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(cancella, migrations.RunPython.noop),
    ]
