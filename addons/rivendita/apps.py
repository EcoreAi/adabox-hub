from django.apps import AppConfig


class RivenditaConfig(AppConfig):
    name = "rivendita"
    verbose_name = "Rivendita"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from django.db.models.signals import post_delete

        from .models import Pacchetto, togli_file
        post_delete.connect(togli_file, sender=Pacchetto, dispatch_uid="rivendita.togli_file_pacchetto")
