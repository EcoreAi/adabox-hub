"""Hook di installazione dell'Assistente AI."""
from django.contrib.auth.models import Group, User


def post_install(modulo):
    from . import catalogo
    Group.objects.get(name="AI / Utente").user_set.add(*User.objects.filter(is_active=True))
    catalogo.crea_iniziali()


def post_upgrade(modulo, da_versione):
    from core import lavori
    from core.registry.manifest import versione_tupla

    from . import catalogo
    from .models import Profilo
    catalogo.crea_iniziali()
    # 1.2: le attività pianificate scrivono riepiloghi interi, non titoli
    Profilo.objects.filter(compito="pianificate", max_token=1024).update(max_token=16000)
    # 1.77.4: l'indice della conoscenza tiene solo i campi che Ada legge. I frammenti già fatti li ricalcola il worker
    # ad aggiornamento finito, anche con l'indicizzazione programmata spenta: qui gli altri moduli dello stesso
    # aggiornamento potrebbero avere ancora delle migrazioni da applicare
    if not da_versione or versione_tupla(da_versione) < (1, 77, 4):
        lavori.accoda("ai.conoscenza.riallinea_record", ritardo=300, max_tentativi=5)
