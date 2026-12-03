"""Un accesso al portale eliminato (con «Elimina», da Ada, dalla API o insieme al contatto) disattiva l'utente del
cliente: senza accesso non deve più entrare, e un nuovo invito alla stessa email lo riattiva (vedi inviti.invita)."""
from django.contrib.auth import get_user_model
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import AccessoPortale


@receiver(post_delete, sender=AccessoPortale, dispatch_uid="portale.accesso_eliminato")
def accesso_eliminato(sender, instance, **_):
    from .inviti import solo_esterno
    utente = get_user_model().objects.filter(pk=instance.utente_id).first()
    if utente is not None and solo_esterno(utente):
        get_user_model().objects.filter(pk=utente.pk).update(is_active=False)
