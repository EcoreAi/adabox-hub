"""Quali guide ci sono e quali vede una persona: la guida del kernel (core/guida.md, «AdaBox: le basi») per ogni
utente interno, e la guida.md di ogni modulo con app che la persona vede nel menu (stessa regola del menu:
core.registry.modules.app_visibili). Una guida non visibile per la persona non esiste: niente elenco, niente pagina,
niente Ada."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.urls import reverse

from core.registry import modules
from core.registry.modules import _DALL_UTENTE

from .formato import TITOLO, ContestoGuida

KERNEL = "adabox"
TITOLO_KERNEL = "AdaBox: le basi"
FILE = "guida.md"


@dataclass(frozen=True)
class Guida:
    slug: str
    titolo: str
    categoria: str
    percorso: Path

    @property
    def testo(self):
        """Il testo della guida senza un titolo «# …» in testa: il titolo è il nome dell'app come lo vede la persona
        (chi amministra può averla rinominata)."""
        testo = self.percorso.read_text(encoding="utf-8").lstrip("\n")
        prima, _, resto = testo.partition("\n")
        if (m := TITOLO.match(prima)) and len(m.group(1)) == 1:
            return resto.lstrip("\n")
        return testo


def _cartelle():
    """{slug: cartella} di chi può avere una guida: il kernel e i moduli installati con un'app."""
    cartelle = {KERNEL: Path(settings.BASE_DIR) / "core"}
    info = modules.scopri()
    for slug, manifest in modules.manifests_attivi().items():
        if manifest.application and slug in info:
            cartelle[slug] = Path(info[slug].cartella)
    return cartelle


@lru_cache(maxsize=1)
def tutte():
    """{slug: Guida} delle guide che esistono, con il nome del manifest (per l'elenco della persona vale il suo menu)."""
    manifest = modules.manifests_attivi()
    guide = {}
    for slug, cartella in _cartelle().items():
        if (cartella / FILE).is_file():
            m = manifest.get(slug)
            guide[slug] = Guida(slug, TITOLO_KERNEL if slug == KERNEL else (m.name if m else slug),
                                (m.category or "") if m else "", cartella / FILE)
    return guide


def _apps(utente, azienda):
    return modules.app_visibili(utente) if azienda is _DALL_UTENTE else modules.app_visibili(utente, azienda)


def visibili(utente, azienda=_DALL_UTENTE, apps=None):
    """Le guide che la persona vede: il kernel per primo, poi quelle delle sue app per categoria e nome."""
    from core.middleware import esterno
    if not getattr(utente, "is_authenticated", False) or esterno(utente):
        return []
    esistenti = tutte()
    guide = [esistenti[KERNEL]] if KERNEL in esistenti else []
    apps = _apps(utente, azienda) if apps is None else apps
    delle_app = [Guida(a["slug"], a["label"], a.get("category") or "", esistenti[a["slug"]].percorso)
                 for a in apps if a["slug"] in esistenti and a["slug"] != KERNEL]
    return guide + sorted(delle_app, key=lambda g: (g.categoria.casefold(), g.titolo.casefold()))


def per(slug, utente, azienda=_DALL_UTENTE):
    return next((g for g in visibili(utente, azienda) if g.slug == slug), None)


def url_per(slug, ancora=""):
    """L'indirizzo della guida di un'app, o della guida del kernel; con l'ancora, della sezione."""
    url = reverse("core:guida") if not slug or slug == KERNEL else reverse("core:guida_app", args=[slug])
    return f"{url}#{ancora}" if ancora else url


def contesto(utente, azienda=_DALL_UTENTE, apps=None):
    """Ciò che serve per rendere una guida per la persona: le sue voci di menu, le guide che vede, le condizioni."""
    from .condizioni import soddisfa
    apps = _apps(utente, azienda) if apps is None else apps
    azienda_vera = getattr(utente, "_azienda_corrente", None) if azienda is _DALL_UTENTE else azienda
    slug = {a["slug"] for a in apps}
    voci = {v["url_name"]: (v["label"], v["url"]) for a in apps for v in a["menu"]}
    originali = {v["url_name"]: v["label"] for m in modules.manifests_attivi().values() for v in m.menu if v.get("url_name")}
    guide = {g.slug: url_per(g.slug) for g in visibili(utente, azienda, apps=apps)}
    return ContestoGuida(utente=utente, azienda=azienda_vera, voci=voci, guide=guide, originali=originali,
                         verifica=lambda tipo, valore: soddisfa(tipo, valore, utente, azienda_vera, visibili=slug))
