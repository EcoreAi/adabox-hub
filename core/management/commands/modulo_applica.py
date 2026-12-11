"""Uso interno di `modulo`: gira in un processo nuovo, che ha già i moduli in INSTALLED_APPS."""
import importlib
import sys
import traceback
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.contrib.auth.models import Group
from django.core import serializers
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.core.management.color import no_style
from django.db import connection, transaction
from django.utils import timezone

from core.lavori import sincronizza_pianificazioni
from core import sequenze
from core.models import Modulo, Sequenza
from core.registry import manifest as mf
from core import ruoli
from core.registry.groups import crea_gruppi


def carica_fixture(manifest, demo=False):
    """I dati di partenza (`data`), solo nelle tabelle ancora vuote; poi, se richieste, le fixture `demo`.

    I dati di partenza sono di chi usa il modulo: li cambia, li spegne, li elimina. Rimetterli come nel file a ogni
    passaggio annullava quelle modifiche, compresi i campi che il file non nomina (tornavano al default) e le relazioni
    molti a molti (si svuotavano). Per questo si caricano solo all'installazione e, modello per modello, solo se la sua
    tabella è vuota: reinstallando con i dati rimasti non tornano. Gli aggiornamenti non li caricano: le righe nuove
    per gli impianti esistenti le aggiunge il `post_upgrade` del modulo (come fanno Fiscale e Prodotti)."""
    cartella = Path(manifest.percorso)
    carica_se_vuote([cartella / f for f in manifest.data])
    if demo and manifest.demo:
        call_command("loaddata", *[str(cartella / f) for f in manifest.demo], verbosity=1)


def carica_se_vuote(file):
    """Carica le righe dei file per i soli modelli che non hanno ancora nessuna riga; restituisce quei modelli."""
    righe = {}
    for f in file:
        with open(f, encoding="utf-8") as testo:
            for riga in serializers.deserialize(Path(f).suffix.lstrip("."), testo, handle_forward_references=True):
                righe.setdefault(type(riga.object), []).append(riga)
    vuoti = [modello for modello in righe if not modello._base_manager.exists()]   # prima di salvare qualcosa
    with transaction.atomic():
        rimandate = []
        for modello in vuoti:
            for riga in righe[modello]:
                riga.save()
                if riga.deferred_fields:
                    rimandate.append(riga)
        for riga in rimandate:
            riga.save_deferred_fields()
        if vuoti:                                       # i pk sono quelli del file: i contatori ripartono dopo (Postgres)
            with connection.cursor() as cursore:
                for sql in connection.ops.sequence_reset_sql(no_style(), vuoti):
                    cursore.execute(sql)
    return vuoti


def esegui_hook(manifest, nome, modulo, *args):
    """Chiama <manifest.hooks>.<nome>(modulo, *args) se il modulo hooks e la funzione esistono."""
    if not manifest.hooks:
        return False
    funzione = getattr(importlib.import_module(manifest.hooks), nome, None)
    if funzione is None:
        return False
    funzione(modulo, *args)
    return True


def aggiorna_riga(manifest, **campi):
    riga, _ = Modulo.objects.update_or_create(slug=manifest.slug, defaults={
        "nome": manifest.name, "versione_disponibile": manifest.version,
        "application": manifest.application, "ultimo_errore": "", **campi})
    return riga


def _ha_migrazioni(slug):
    return (Path(apps.get_app_config(slug).path) / "migrations" / "__init__.py").is_file()


def _manifest(slug):
    return mf.leggi(Path(settings.ADDONS_DIR) / slug)


class Command(BaseCommand):
    help = "uso interno di modulo: applica installazione, aggiornamento o disinstallazione"

    def add_arguments(self, parser):
        parser.add_argument("operazione", choices=["installa", "aggiorna", "disinstalla"])
        parser.add_argument("slugs", nargs="+")
        parser.add_argument("--demo", action="store_true")
        parser.add_argument("--elimina-dati", action="store_true")

    def handle(self, operazione, slugs, demo, elimina_dati, **_):
        try:
            for slug in slugs:
                self.stdout.write(f"--- {operazione} {slug}")
                getattr(self, f"_{operazione}")(slug, demo=demo, elimina_dati=elimina_dati)
            if not settings.DEBUG:
                call_command("collectstatic", interactive=False, verbosity=0)
        except Exception:
            self.stderr.write(traceback.format_exc())
            sys.exit(1)

    def _migra(self, slug, *destinazione):
        if _ha_migrazioni(slug):
            call_command("migrate", slug, *destinazione, interactive=False, verbosity=1)

    def _installa(self, slug, demo, **_):
        m = _manifest(slug)
        self._migra(slug)
        with transaction.atomic():
            carica_fixture(m, demo)
            gruppi = crea_gruppi(m) + ruoli.gruppi_del_kernel(m)
            sincronizza_pianificazioni(slug, m.cron)
            sequenze.crea(m.sequences)
            riga = aggiorna_riga(m)
            esegui_hook(m, "post_install", riga)
            if demo:
                esegui_hook(m, "demo", riga)               # dati dimostrativi creati in Python (spec fase 5)
            aggiorna_riga(m, stato=Modulo.INSTALLATO, versione_installata=m.version,
                          installato_il=timezone.now(), gruppi_creati=gruppi)
            ruoli.applica_a_tutti()                      # i gruppi nuovi a chi ha un ruolo

    def _aggiorna(self, slug, **_):
        m = _manifest(slug)
        riga = Modulo.objects.filter(slug=slug).first()
        da = riga.versione_installata if riga else ""
        self._migra(slug)
        with transaction.atomic():
            gruppi = crea_gruppi(m) + ruoli.gruppi_del_kernel(m)      # i dati di partenza no: vedi carica_fixture
            sincronizza_pianificazioni(slug, m.cron)
            sequenze.crea(m.sequences)
            riga = aggiorna_riga(m)
            esegui_hook(m, "post_upgrade", riga, da)
            aggiorna_riga(m, stato=Modulo.INSTALLATO, versione_installata=m.version,
                          aggiornato_il=timezone.now(), gruppi_creati=gruppi)
            ruoli.applica_a_tutti()

    def _disinstalla(self, slug, elimina_dati, **_):
        try:
            m = _manifest(slug)
        except mf.ManifestNonValido:
            m = None                                # modulo mancante: si toglie solo lo stato
        riga = Modulo.objects.filter(slug=slug).first()
        with transaction.atomic():
            if m:
                esegui_hook(m, "pre_uninstall", riga)
            if riga:
                Group.objects.filter(name__in=riga.gruppi_creati).delete()
            sincronizza_pianificazioni(slug, [])
        if elimina_dati and m and apps.is_installed(slug):
            self._migra(slug, "zero")
        if elimina_dati:                    # senza, le sequenze restano coi dati: reinstallando si prosegue
            Sequenza.objects.filter(codice__startswith=f"{slug}.").delete()
        Modulo.objects.filter(slug=slug).update(stato=Modulo.DISPONIBILE, versione_installata="",
                                                gruppi_creati=[], ultimo_errore="")
