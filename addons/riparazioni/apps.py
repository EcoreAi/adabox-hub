from django.apps import AppConfig


def _fattura_eliminata(sender, instance, **kwargs):
    """Una bozza di fattura eliminata non resta collegata alla riparazione: il suo numero non torna a indicare un'altra
    fattura e «Crea la fattura» ricompare."""
    from .models import Riparazione
    Riparazione.objects.filter(azienda_id=instance.azienda_id, fattura_id=instance.pk).update(fattura_id=None)


class RiparazioniConfig(AppConfig):
    name = "riparazioni"
    verbose_name = "Riparazioni"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from django.db.models.signals import post_delete

        from core.registry import hooks
        hooks.sezione_dettaglio("riparazioni.Riparazione", "riparazioni/_riparazione.html", order=1)
        hooks.sezione_dettaglio("riparazioni.Riparazione", "riparazioni/_non_si_elimina.html", order=2,
                                permission="riparazioni.delete_riparazione")
        post_delete.connect(_fattura_eliminata, sender="fatturazione.Fattura", dispatch_uid="riparazioni.fattura_eliminata")
