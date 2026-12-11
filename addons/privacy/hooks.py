"""Hook di installazione di Privacy."""
from pathlib import Path

from django.core.management import call_command

FINALITA_DI_PARTENZA = Path(__file__).parent / "data" / "finalita.json"


def post_install(modulo):
    """Le tre finalità di partenza, solo se non ce n'è nessuna. Non stanno nei `data` del manifest perché quelli si
    ricaricano a ogni aggiornamento: rimetterebbero come nel file le finalità cambiate, spente o rinominate dal Global
    Admin. Reinstallando con i dati rimasti, restano come le aveva lasciate."""
    from privacy.models import Finalita
    if not Finalita.objects.exists():
        call_command("loaddata", str(FINALITA_DI_PARTENZA), verbosity=0)
