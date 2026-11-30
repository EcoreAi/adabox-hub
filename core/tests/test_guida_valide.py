"""Ogni guida dei moduli installati regge: link, icone, immagini, guide citate e condizioni esistono davvero. Più le
regole del kit per i moduli: il controllo avvisa se manca la guida, il modulo nuovo nasce con la sua."""
from django.contrib.auth.models import Permission
from django.contrib.staticfiles import finders
from django.urls import NoReverseMatch, reverse

from core import funzioni
from core.guida import fonti
from core.guida.formato import PAGINE_COMUNI, TITOLO, ContestoGuida, condizioni, in_testo, rendi, riferimenti
from core.guida.icone import simboli
from core.registry import controlli, hooks, modules, nuovo


def _voci_di_menu():
    return {v["url_name"] for m in modules.manifests_attivi().values() for v in m.menu if v.get("url_name")}


def _condizione_esiste(tipo, valore):
    if tipo == "permesso":
        app, _, codice = valore.partition(".")
        return Permission.objects.filter(content_type__app_label=app, codename=codice).exists()
    if tipo == "app":
        return valore in modules.scopri()
    if tipo == "funzione":
        slug, _, chiave = valore.partition(".")
        return chiave in {f.get("chiave") for f in funzioni.catalogo(slug)}
    if tipo == "se":
        return valore in hooks.condizioni_guida()
    return False


def test_ogni_guida_e_valida(db):
    fonti.tutte.cache_clear()
    voci, icone, problemi = _voci_di_menu(), simboli(), []
    for slug, guida in sorted(fonti.tutte().items()):
        testo = guida.testo
        r = riferimenti(testo)
        for nome in r["url"]:
            try:
                reverse(nome)
            except NoReverseMatch:
                problemi.append(f"{slug}: link url:{nome} che non si risolve")
                continue
            if nome not in voci and nome not in PAGINE_COMUNI:
                problemi.append(f"{slug}: url:{nome} non è una voce di menu né una pagina comune")
        problemi += [f"{slug}: icona {i} inesistente" for i in r["icone"] if i not in icone]
        problemi += [f"{slug}: immagine static:{p} mancante" for p in r["immagini"] if finders.find(p) is None]
        problemi += [f"{slug}: guida:{g} inesistente" for g in r["guide"] if g not in fonti.tutte()]
        problemi += [f"{slug}: condizione {{{t}: {v}}} sconosciuta" for t, v in condizioni(testo) if not _condizione_esiste(t, v)]
        problemi += [f"{slug}: {p}" for p in _resa_pulita(testo)]
    assert problemi == []


def _resa_pulita(testo):
    """La guida resa per chi vede tutto: niente sintassi della guida rimasta a metà, niente graffe nei titoli."""
    from django.urls import reverse as risolvi
    voci = {}
    for m in modules.manifests_attivi().values():
        for v in m.menu:
            try:
                voci[v["url_name"]] = (v["label"], risolvi(v["url_name"]))
            except (NoReverseMatch, KeyError):
                pass
    contesto = ContestoGuida(utente=None, azienda=None, voci=voci, guide={s: f"/guida/{s}/" for s in fonti.tutte()},
                             verifica=lambda tipo, valore: True)
    html, testo_ada = str(rendi(testo, contesto)), in_testo(testo, contesto)
    resti = [r for r in ("[[icona", "[[voce", "](url:", "](guida:", "](static:") if r in html or r in testo_ada]
    titoli = [riga for riga in testo_ada.split("\n") if TITOLO.match(riga) and ("{" in riga or "}" in riga)]
    return [f"resta «{r}» nella guida resa" for r in resti] + [f"graffe nel titolo «{t}»" for t in titoli]


def test_il_controllo_avvisa_se_manca_la_guida(addons_tmp, db):
    generato = nuovo.crea("bolle", nome="Bolle", modello="Bolla")
    (generato / "guida.md").unlink()
    rilievi = [r for r in controlli.controlla(generato) if r.regola == "guida"]
    assert [(r.livello, r.file) for r in rilievi] == [(controlli.AVVISO, "guida.md")]


def test_il_modulo_nuovo_nasce_con_la_sua_guida(addons_tmp, db):
    generato = nuovo.crea("bolle", nome="Bolle", modello="Bolla")
    testo = (generato / "guida.md").read_text()
    assert set(riferimenti(testo)["url"]) == {"bolle:bolle_lista"} and condizioni(testo) == [("app", "ai")]
    assert "## Le pagine" in testo and "## Come si fa" in testo
    assert [r for r in controlli.controlla(generato) if r.regola == "guida"] == []
