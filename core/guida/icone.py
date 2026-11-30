"""Le icone vere dell'interfaccia dentro il testo delle guide: si leggono dagli sprite SVG del tema e dei moduli
installati (per convenzione `templates/<slug>/_icone.html`, senza importare i moduli) e si copiano nella pagina, così
la guida non dipende dagli sprite caricati da ogni pagina."""
import re
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.utils.html import escape

SIMBOLO = re.compile(r'<symbol\s+id="([\w-]+)"([^>]*)>(.*?)</symbol>', re.S)


def _sprite():
    yield Path(settings.BASE_DIR) / "theme" / "templates" / "theme" / "partials" / "_icons.html"
    from core.registry import modules
    info = modules.scopri()
    for slug in modules.manifests_attivi():
        if slug in info:
            yield Path(info[slug].cartella) / "templates" / slug / "_icone.html"


@lru_cache(maxsize=1)
def simboli():
    """{id: (attributi, contenuto)} di ogni <symbol> degli sprite."""
    trovati = {}
    for file in _sprite():
        if file.is_file():
            for id_, attributi, contenuto in SIMBOLO.findall(file.read_text(encoding="utf-8")):
                trovati.setdefault(id_, (attributi.strip(), contenuto.strip()))
    return trovati


def icona(id_, etichetta):
    """L'icona come SVG in linea con l'etichetta per chi legge con lo schermo; id sconosciuto: solo l'etichetta."""
    simbolo = simboli().get(id_)
    if simbolo is None:
        return escape(etichetta)
    attributi, contenuto = simbolo
    return f'<svg class="gd-icona" role="img" aria-label="{escape(etichetta)}" {attributi}>{contenuto}</svg>'
