from django.apps import AppConfig


class HelpdeskConfig(AppConfig):
    name = "helpdesk"
    verbose_name = "Helpdesk"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from core.chatter import entrata
        from core.registry import hooks

        from . import segnali  # noqa: F401  (il cliente che risponde a un ticket chiuso lo riapre)
        from .email import apri_ticket
        entrata.registra_gestore(apri_ticket)
        hooks.sezione_dettaglio("helpdesk.Ticket", "helpdesk/_ticket.html", order=8)
        hooks.sezione_dettaglio("helpdesk.Articolo", "helpdesk/_articolo.html", order=8)
