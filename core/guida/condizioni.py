"""Le condizioni sui titoli delle guide: una sezione compare solo a chi le soddisfa.

- {permesso: app.codename}: la persona ha il permesso;
- {app: slug}: la persona vede l'app nel menu (core.registry.modules.app_visibili);
- {funzione: slug.chiave}: vede l'app e la funzione è compresa nella licenza (core.funzioni);
- {se: nome}: la condizione che un modulo ha registrato con hooks.condizione_guida (impostazioni dell'azienda).

Tutto ciò che non si riconosce (tipo sconosciuto, nome non registrato, funzione che solleva) vale False: una sezione
in più nascosta è meglio di una mostrata a chi non può usarla. Il test di validità delle guide segnala questi casi."""
import logging

from django.utils.module_loading import import_string

log = logging.getLogger("core.guida")
TIPI = ("permesso", "app", "funzione", "se")


def slug_visibili(utente, azienda):
    from core.registry import modules
    return {a["slug"] for a in modules.app_visibili(utente, azienda)}


def soddisfa(tipo, valore, utente, azienda, visibili=None):
    """True se la persona soddisfa la condizione. `visibili`: gli slug delle app che vede, se già calcolati."""
    if tipo == "permesso":
        return bool(valore) and utente.has_perm(valore)
    if tipo in ("app", "funzione"):
        visibili = slug_visibili(utente, azienda) if visibili is None else visibili
        if tipo == "app":
            return valore in visibili
        from core import funzioni
        slug, _, chiave = valore.partition(".")
        dichiarate = {f.get("chiave") for f in funzioni.catalogo(slug)}
        return bool(chiave) and slug in visibili and chiave in dichiarate and funzioni.attiva(slug, chiave)
    if tipo == "se":
        from core.registry import hooks
        percorso = hooks.condizioni_guida().get(valore)
        if not percorso:
            return False
        try:
            return bool(import_string(percorso)(utente, azienda))
        except Exception:
            log.exception("condizione della guida %s (%s)", valore, percorso)
            return False
    return False
