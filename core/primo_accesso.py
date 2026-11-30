"""Il primo login in assoluto di una persona: un modulo può indicare dove mandarla (la Chat AI con il primo accesso
guidato), al posto della prima pagina di sempre. Una volta sola, e mai se il login portava a un indirizzo preciso
(`next`, per esempio il link di un'email).

`last_login` vuoto prima del login dice che è la prima volta: per leggerlo, `segna` deve girare prima di
`update_last_login` di Django, che lo aggiorna allo stesso segnale."""
import logging

from django.contrib.auth import user_logged_in
from django.contrib.auth.models import update_last_login
from django.utils.module_loading import import_string

log = logging.getLogger("core.primo_accesso")
CHIAVE = "primo_accesso"


def segna(sender, request, user, **kwargs):
    # solo un accesso dal modulo (POST del login o del codice a due passaggi): un login da programma non devia nulla
    if request is None or request.method != "POST" or user.last_login is not None:
        return
    if request.POST.get("next") or request.GET.get("next"):
        return
    request.session[CHIAVE] = True


def collega():
    """`segna` prima di `update_last_login`: Django collega quest'ultimo per primo, si scollega e si ricollega dopo."""
    user_logged_in.disconnect(update_last_login, dispatch_uid="update_last_login")
    user_logged_in.connect(segna, dispatch_uid="core.primo_accesso")
    user_logged_in.connect(update_last_login, dispatch_uid="update_last_login")


def destinazione(request):
    """Al primo passaggio dalla prima pagina dopo il primo login: la pagina indicata da un modulo, o None."""
    if not request.session.pop(CHIAVE, False):
        return None
    from .registry import hooks
    for percorso in hooks.pagine_primo_accesso():
        try:
            url = import_string(percorso)(request)
        except Exception:
            log.exception("pagina del primo accesso %s", percorso)
            continue
        if url:
            return url
    return None
