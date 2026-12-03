"""Invito e sospensione dell'accesso al portale, dalla scheda del contatto."""
import logging
import smtplib

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.urls import reverse
from django.utils.crypto import get_random_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from core import modelli_email
from core.models import ProfiloUtente

from .models import AccessoPortale

log = logging.getLogger("portale.inviti")


def link_password(utente):
    uid = urlsafe_base64_encode(force_bytes(utente.pk))
    return settings.SITO_URL + reverse("password_reset_confirm", args=[uid, default_token_generator.make_token(utente)])


def solo_esterno(utente):
    """Vero per un utente che è solo un cliente del portale: esterno, non staff né superutente, senza gruppi. Solo un
    utente così si disattiva quando perde l'accesso e si riattiva con un nuovo invito."""
    if utente.is_staff or utente.is_superuser or utente.groups.exists():
        return False
    return ProfiloUtente.objects.filter(utente=utente, esterno=True).exists()


def _riprendi(utente, contatto):
    """L'utente esterno rimasto senza accesso (accesso o contatto eliminati) torna per il nuovo contatto: password e
    account Google o Microsoft di prima non valgono più, la password si sceglie dal link dell'invito."""
    from .models import IdentitaEsterna
    utente.set_password(get_random_string(32))
    utente.email, utente.first_name, utente.last_name = contatto.email, contatto.nome[:150], ""
    utente.save()
    IdentitaEsterna.objects.filter(utente=utente).delete()
    return utente


def _nuova_email(utente, contatto):
    """Il contatto ha cambiato email dopo l'invito: il nome utente e l'email dell'utente seguono il nuovo indirizzo, così
    l'accesso, Google e Microsoft e l'email di conferma usano quello. Come per un utente ripreso, la password e gli
    account Google o Microsoft collegati con l'indirizzo di prima non valgono più (il contatto può essere passato a
    un'altra persona): la password si sceglie dal link dell'invito, gli account si ricollegano al prossimo accesso."""
    from .models import IdentitaEsterna
    if get_user_model().objects.filter(username__iexact=contatto.email).exclude(pk=utente.pk).exists():
        raise ValueError(f"Esiste già un utente {contatto.email}: non può diventare un accesso al portale.")
    utente.username, utente.email = contatto.email.lower(), contatto.email
    utente.set_password(get_random_string(32))
    utente.save(update_fields=["username", "email", "password"])
    IdentitaEsterna.objects.filter(utente=utente).delete()


def invita(contatto, da_utente):
    """Crea (o riattiva) l'utente esterno del contatto e gli manda il link per scegliere la password. Tutto o niente:
    se l'email non parte non resta né l'utente né l'accesso, e l'errore arriva come ValueError."""
    if not contatto.email:
        raise ValueError("Il contatto non ha un indirizzo email.")
    Utente = get_user_model()
    try:
        with transaction.atomic():
            accesso = AccessoPortale.objects.filter(contatto=contatto).select_related("utente").first()
            if accesso is None:
                esistente = Utente.objects.filter(username__iexact=contatto.email).first()
                if esistente is not None:
                    if not solo_esterno(esistente) or AccessoPortale.objects.filter(utente=esistente).exists():
                        raise ValueError(f"Esiste già un utente {contatto.email}: non può diventare un accesso al portale.")
                    utente = _riprendi(esistente, contatto)
                else:
                    utente = Utente.objects.create_user(contatto.email.lower(), contatto.email, get_random_string(32),
                                                        first_name=contatto.nome[:150])
                    ProfiloUtente.objects.update_or_create(utente=utente, defaults={"esterno": True})
                accesso = AccessoPortale.objects.create(utente=utente, contatto=contatto, invitato_da=da_utente)
            utente = accesso.utente
            if utente.email.lower() != contatto.email.lower():          # «Rimanda l'invito» dopo un cambio di email
                _nuova_email(utente, contatto)
            if not utente.is_active:
                utente.is_active = True
                utente.save(update_fields=["is_active"])
            modelli_email.messaggio("portale.invito", contatto.azienda, {
                "nome": contatto.nome, "cliente": accesso.cliente, "link_password": link_password(utente),
                "link_accesso": f"{settings.SITO_URL}{reverse('login')}", "nome_utente": utente.username},
                [contatto.email]).send()
    except (smtplib.SMTPException, OSError):
        log.warning("Invito al portale per %s non mandato", contatto.pk, exc_info=True)
        raise ValueError(f"L'invito non è partito: il server di posta non risponde. Riprova più tardi; a "
                         f"{contatto.email} non è arrivato niente.") from None
    return accesso


def sospendi(accesso):
    accesso.utente.is_active = False
    accesso.utente.save(update_fields=["is_active"])
