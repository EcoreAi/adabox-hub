from django.conf import settings
from django.db import models


class Preferenza(models.Model):
    """Quando il riepilogo è stato aperto e se la scheda deve aprirsi da sola ogni giorno: una riga per utente
    (riepilogo.accessi)."""
    utente = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="riepilogo", verbose_name="utente")
    mostra_al_login = models.BooleanField("apri da solo ogni giorno", default=True)
    apertura_precedente = models.DateTimeField("apertura precedente", null=True, blank=True, editable=False,
                                               help_text="l'ultima apertura dei giorni prima: da qui contano le novità")
    aperto_il = models.DateTimeField("ultima apertura", null=True, blank=True, editable=False)
    silenziate = models.JSONField("voci silenziate", default=list, blank=True, help_text="le chiavi delle voci che l'utente non vuole vedere")

    class Meta:
        verbose_name = "preferenza del riepilogo"
        verbose_name_plural = "preferenze del riepilogo"

    def __str__(self):
        return f"riepilogo di {self.utente}"
