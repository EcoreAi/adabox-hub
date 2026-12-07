from django.apps import AppConfig


class ConnettoreAiConfig(AppConfig):
    name = "connettore_ai"
    verbose_name = "Connettore AI"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        # collegamento spento dall'azienda o utente disattivato: i collegamenti si revocano subito, non riprendono
        from django.contrib.auth import get_user_model
        from django.db.models.signals import post_delete, post_save

        from core.models import Parametro

        from . import stato
        post_save.connect(stato.impostazione_cambiata, sender=Parametro, dispatch_uid="connettore_ai.impostazione_salvata")
        post_delete.connect(stato.impostazione_cambiata, sender=Parametro, dispatch_uid="connettore_ai.impostazione_tolta")
        post_save.connect(stato.utente_salvato, sender=get_user_model(), dispatch_uid="connettore_ai.utente_salvato")
