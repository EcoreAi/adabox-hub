"""La domanda senza risposta che l'assistente del portale scrive per lo staff è collegata alla domanda del portale da
cui nasce, e se ne va con lei: anche quando Privacy anonimizza la persona, che allora la trova e la mette nel file di
«Esporta i dati».

Quelle già scritte si collegano qui, una volta: l'assistente le scriveva, con lo stesso sportello, nel momento prima di
salvare la domanda (discuss.portale_assistente.rispondi), con il testo «[portale, <cliente>] <domanda>», dove il
cliente è scritto come lo scrive Contatto.__str__. Si cerca la domanda senza risposta dello stesso sportello, salvata
entro un minuto dopo, con il testo esatto: la più vicina, una sola per ognuna (due persone della stessa azienda possono
aver chiesto la stessa cosa). Se da allora il nome del cliente è cambiato, o la domanda non c'è più, resta senza
collegamento, come prima. Si può rifare: la seconda volta non trova niente. All'indietro non fa niente."""
import datetime

import django.db.models.deletion
from django.db import migrations, models

VICINE = datetime.timedelta(minutes=1)


def _nome(contatto):
    """Come Contatto.__str__, che i modelli delle migrazioni non hanno."""
    if contatto.tipo == "persona" and contatto.societa_id:
        return f"{contatto.nome} ({contatto.societa.nome})"
    return contatto.nome


def collega(apps, schema_editor):
    DomandaPortale = apps.get_model("discuss", "DomandaPortale")
    DomandaSenzaRisposta = apps.get_model("discuss", "DomandaSenzaRisposta")
    prese = set(DomandaSenzaRisposta.objects.filter(domanda_portale__isnull=False).values_list("domanda_portale", flat=True))
    for senza in DomandaSenzaRisposta.objects.filter(domanda_portale__isnull=True, testo__startswith="[portale, ").order_by("pk"):
        vicine = (DomandaPortale.objects.filter(sportello_id=senza.sportello_id, senza_risposta=True,
                                                creata__range=(senza.creata, senza.creata + VICINE))
                  .exclude(pk__in=prese).select_related("cliente__societa").order_by("creata", "pk"))
        for domanda in vicine:
            if f"[portale, {_nome(domanda.cliente)}] {domanda.domanda}"[:2000] == senza.testo:
                DomandaSenzaRisposta.objects.filter(pk=senza.pk).update(domanda_portale_id=domanda.pk)
                prese.add(domanda.pk)
                break


class Migration(migrations.Migration):

    dependencies = [
        ('discuss', '0018_domande_portale_degli_anonimizzati'),
    ]

    operations = [
        migrations.AddField(
            model_name='domandasenzarisposta',
            name='domanda_portale',
            field=models.ForeignKey(blank=True, editable=False, help_text='quella da cui nasce, se viene dal portale: si cancella con lei', null=True, on_delete=django.db.models.deletion.CASCADE, related_name='+', to='discuss.domandaportale', verbose_name='domanda dal portale'),
        ),
        migrations.RunPython(collega, migrations.RunPython.noop),
    ]
