from django.apps import AppConfig


class RiepilogoConfig(AppConfig):
    name = "riepilogo"
    verbose_name = "Riepilogo giornaliero"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from core.registry import hooks
        # l'icona nella barra in alto; la finestra si apre da sola alla prima pagina del giorno (riepilogo.accessi)
        hooks.voce_testata("riepilogo/_icona.html", order=5, permission="riepilogo.view_preferenza")
