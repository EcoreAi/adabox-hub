"""Scoperta dei moduli su disco, ordinamento per dipendenze, stati e sincronizzazione con il DB."""
import heapq
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.db import transaction

from core.models import Modulo

from . import bootstrap
from .manifest import Manifest, ManifestNonValido, leggi, versione_tupla

log = logging.getLogger("core.moduli")


@dataclass
class InfoModulo:
    slug: str
    cartella: Path
    manifest: Manifest | None = None
    errore: str | None = None


def scopri(addons_dir=None) -> dict[str, InfoModulo]:
    """Tutte le cartelle di ADDONS_DIR con un __manifest__.py, valido o no."""
    radice = Path(addons_dir or settings.ADDONS_DIR)
    info = {}
    if not radice.is_dir():
        return info
    for cartella in sorted(radice.iterdir()):
        if not (cartella / "__manifest__.py").is_file():
            continue
        try:
            info[cartella.name] = InfoModulo(cartella.name, cartella, manifest=leggi(cartella))
        except ManifestNonValido as e:
            info[cartella.name] = InfoModulo(cartella.name, cartella, errore=str(e))
    return info


def dipendenze(slug, info):
    m = info[slug].manifest if slug in info else None
    return list(m.depends) if m else []


def dipendenze_tutte(slug, info):
    """Le dipendenze di `slug` a cascata (senza `slug`)."""
    viste, da_vedere = set(), dipendenze(slug, info)
    while da_vedere:
        d = da_vedere.pop()
        if d not in viste and d != slug:
            viste.add(d)
            da_vedere.extend(dipendenze(d, info))
    return viste


def ordina(slugs, info) -> list[str]:
    """Ordine topologico (Kahn) sui depends; stabile per nome a parità. Errore se dipendenza assente o ciclo.
    Le dipendenze presenti su disco ma fuori da `slugs` non vincolano l'ordine."""
    insieme = set(slugs)
    entranti = {s: set() for s in insieme}
    for s in insieme:
        for d in dipendenze(s, info):
            if d not in info:
                raise ManifestNonValido([f"{s}: dipendenza {d!r} assente su disco"])
            if d in insieme:
                entranti[s].add(d)
    pronti = [s for s, deps in entranti.items() if not deps]
    heapq.heapify(pronti)
    ordine = []
    while pronti:
        s = heapq.heappop(pronti)
        ordine.append(s)
        for altro, deps in entranti.items():
            if s in deps:
                deps.discard(s)
                if not deps:
                    heapq.heappush(pronti, altro)
    if len(ordine) != len(insieme):
        restanti = sorted(insieme - set(ordine))
        raise ManifestNonValido([f"ciclo di dipendenze tra: {', '.join(restanti)}"])
    return ordine


def installati() -> list[str]:
    return bootstrap.leggi_stato(settings.ADDONS_DIR)


def _stato_installato(riga, m):
    if riga.versione_installata and versione_tupla(m.version) > versione_tupla(riga.versione_installata):
        return Modulo.DA_AGGIORNARE
    return Modulo.INSTALLATO


@transaction.atomic
def sincronizza() -> list[Modulo]:
    """Allinea le righe Modulo a disco + file di stato; restituisce le righe ordinate per nome."""
    info = scopri()
    stato = installati()
    righe = {r.slug: r for r in Modulo.objects.all()}
    nuove_comuni = None
    for slug in set(info) | set(stato):
        i = info.get(slug)
        m = i.manifest if i else None
        riga = righe.get(slug)
        if riga is None:
            if nuove_comuni is None:
                from core import dipartimenti
                nuove_comuni = dipartimenti.comuni_predefinite()
            riga = Modulo(slug=slug, nome=m.name if m else slug, comune=slug in nuove_comuni)
        if m:
            riga.nome, riga.versione_disponibile, riga.application = m.name, m.version, m.application
        if slug in stato:
            if m is None:
                riga.stato = Modulo.MANCANTE
                if i:
                    riga.ultimo_errore = i.errore
            elif riga.stato != Modulo.ERRORE:
                if not riga.versione_installata:
                    riga.versione_installata = m.version
                riga.stato = _stato_installato(riga, m)
        elif m is None:
            riga.stato, riga.ultimo_errore = Modulo.ERRORE, i.errore
        elif riga.stato != Modulo.ERRORE:
            riga.stato = Modulo.DISPONIBILE
        riga.save()
    Modulo.objects.exclude(slug__in=set(info) | set(stato)).delete()
    return list(Modulo.objects.order_by("nome"))


@lru_cache(maxsize=8)
def _manifests(addons_dir, slugs):
    trovati = {}
    for slug in slugs:
        try:
            trovati[slug] = leggi(Path(addons_dir) / slug)
        except ManifestNonValido:
            pass
    return trovati


def disattivati() -> frozenset:
    """Gli slug dei moduli installati ma spenti: disattivati a mano o fuori licenza (una query su una tabella di poche
    righe; vuoto se la tabella non è ancora pronta, es. durante migrate)."""
    from django.db import DatabaseError

    from core import licenza
    try:
        spenti = frozenset(Modulo.objects.filter(disattivato=True).values_list("slug", flat=True))
    except DatabaseError:
        spenti = frozenset()
    return spenti | licenza.fuori_licenza()


def etichette() -> dict:
    """{slug: nome} scelti dall'Admin per il menu: stanno nel database, così gli aggiornamenti dei moduli non li toccano."""
    from django.db import DatabaseError
    try:
        return dict(Modulo.objects.exclude(etichetta="").values_list("slug", "etichetta"))
    except DatabaseError:
        return {}


def imposta_attivo(slug, attivo):
    """Accende o spegne un modulo installato. False se non è installato."""
    if slug not in installati():
        return False
    if not Modulo.objects.filter(slug=slug).exists():
        sincronizza()                                  # la riga nasce dalla sincronizzazione con il disco
    fatto = bool(Modulo.objects.filter(slug=slug).update(disattivato=not attivo))
    _a_cascata(slug, attivo)
    return fatto


def _a_cascata(slug, attivo):
    """Accendere un modulo accende ciò da cui dipende; i moduli di servizio che dipendono da lui (senza un'app propria,
    es. i controlli dell'assistente) lo seguono, così le loro voci di menu non restano appese."""
    info = scopri()
    presenti = [s for s in installati() if s in info and info[s].manifest]
    if attivo:
        da_vedere, accesi = dipendenze(slug, info) if slug in info and info[slug].manifest else [], set()
        da_vedere = list(da_vedere)
        while da_vedere:
            s = da_vedere.pop()
            if s not in accesi and s in presenti:
                accesi.add(s)
                da_vedere.extend(dipendenze(s, info))
        Modulo.objects.filter(slug__in=accesi).update(disattivato=False)
    servizio = [s for s in presenti if not info[s].manifest.application]
    if attivo:
        spenti = set(Modulo.objects.filter(disattivato=True).values_list("slug", flat=True))
        Modulo.objects.filter(slug__in=[s for s in servizio if slug in dipendenze(s, info) and not set(dipendenze(s, info)) & spenti]).update(disattivato=False)
        return
    spenti, cambiato = {slug}, True
    while cambiato:
        nuovi = {s for s in servizio if s not in spenti and set(dipendenze(s, info)) & spenti}
        spenti |= nuovi
        cambiato = bool(nuovi)
    Modulo.objects.filter(slug__in=spenti).update(disattivato=True)


def dipendenti_attivi(slug):
    """I nomi delle app accese che hanno bisogno di `slug`: finché ci sono non si spegne."""
    info = scopri()
    spenti = disattivati()
    return [info[s].manifest.nav_label or info[s].manifest.name for s in installati()
            if s != slug and s not in spenti and s in info and info[s].manifest and info[s].manifest.application and slug in dipendenze(s, info)]


def manifests_attivi() -> dict[str, Manifest]:
    """Manifest dei moduli in settings.ADDONS_ATTIVI (cache per processo: non cambiano senza riavvio)."""
    return _manifests(str(settings.ADDONS_DIR), tuple(settings.ADDONS_ATTIVI))


def _voce_visibile(user, voce):
    return user.is_superuser or not voce.get("permission") or user.has_perm(voce["permission"])


def _condizione_vera(slug, voce, user, azienda):
    """La `condizione` di una voce di menu (`modulo.funzione(user, azienda)`, kernel 1.26): la voce compare solo se è
    vera, anche al superutente (es. la pagina ha bisogno di un'altra app, o di due permessi). Senza, vera; un errore
    nasconde la voce, come una pagina che non si potrebbe aprire."""
    funzione = voce.get("condizione")
    if not funzione:
        return True
    from django.utils.module_loading import import_string
    try:
        return bool(import_string(funzione)(user, azienda))
    except Exception:
        log.warning("%s: condizione %r della voce di menu non riuscita", slug, funzione, exc_info=True)
        return False


def voci_cambiate(user):
    """{(app, url_name): VoceMenu} che valgono per l'utente: quelle del suo ruolo vincono su quelle per tutti."""
    from django.db import DatabaseError

    from core.models import VoceMenu
    try:
        ruolo_id = getattr(getattr(user, "profilo", None), "ruolo_id", None)
        cambi = {}
        for v in VoceMenu.objects.filter(models_q_ruolo(ruolo_id)).order_by("ruolo_id"):
            chiave = (v.modulo, v.url_name)
            if v.ruolo_id is not None or chiave not in cambi:
                cambi[chiave] = v
        return cambi
    except DatabaseError:
        return {}


def models_q_ruolo(ruolo_id):
    from django.db.models import Q
    return Q(ruolo__isnull=True) | Q(ruolo_id=ruolo_id) if ruolo_id else Q(ruolo__isnull=True)


_DALL_UTENTE = object()


def aziende_ammesse(user=None):
    """{slug: {azienda_id}} delle app riservate ad alcune aziende (Modulo.aziende); le altre valgono per tutte.
    Le aziende disattivate non contano: un'app riservata solo a quelle torna per tutte invece di sparire.
    Calcolato una volta per utente e richiesta, come i dipartimenti."""
    cache = getattr(user, "_app_aziende", None) if user is not None else None
    if cache is None:
        cache = {}
        righe = Modulo.aziende.through.objects.filter(azienda__attiva=True).values_list("modulo__slug", "azienda_id")
        for slug, azienda_id in righe:
            cache.setdefault(slug, set()).add(azienda_id)
        if user is not None:
            user._app_aziende = cache
    return cache


def per_azienda(slug, azienda, user=None):
    """L'app `slug` vale per `azienda`? Sì se non è riservata, o se l'azienda è tra le sue. Senza azienda (worker,
    utenti senza aziende) non si limita nulla."""
    limiti = aziende_ammesse(user).get(slug)
    return not limiti or azienda is None or azienda.pk in limiti


def conflitti_aziende(slug, aziende_ids):
    """Perché `slug` non si può riservare alle aziende `aziende_ids`: ([app accese che la usano e restano aperte ad
    altre aziende], [app che le servono ma sono riservate ad altre aziende]). Due elenchi vuoti: si può."""
    info, spenti, limiti, scelte = scopri(), disattivati(), aziende_ammesse(), set(aziende_ids)
    nome = lambda s: etichette().get(s) or (info[s].manifest.nav_label or info[s].manifest.name)  # noqa: E731
    la_usano = sorted(nome(s) for s in manifests_attivi() if s != slug and s not in spenti and s in info
                      and slug in dipendenze_tutte(s, info) and not (limiti.get(s) and limiti[s] <= scelte))
    le_servono = sorted(nome(d) for d in dipendenze_tutte(slug, info)
                        if d in info and limiti.get(d) and not scelte <= limiti[d])
    return la_usano, le_servono


def app_visibili(user, azienda=_DALL_UTENTE):
    """App installate (application=True), ammesse dai dipartimenti dell'utente e dall'azienda corrente (quella che il
    middleware ha messo sull'utente, o `azienda`), con almeno una voce di menu permessa.
    [{slug, label, summary, icon, url_name, url, menu: [{label, url_name, url}], settings_url}]"""
    from django.urls import NoReverseMatch, reverse
    if not user.is_authenticated:
        return []
    if azienda is _DALL_UTENTE:
        azienda = getattr(user, "_azienda_corrente", None)
    from core import dipartimenti, funzioni
    apps = []
    spenti = disattivati()
    nomi = etichette()
    cambi = voci_cambiate(user)
    for slug, m in manifests_attivi().items():
        if (not m.application or slug in spenti or not dipartimenti.ammessa(user, slug)
                or not per_azienda(slug, azienda, user)):
            continue
        menu = []
        comprese = funzioni.comprese(slug) if any(v.get("funzione") for v in m.menu) else None
        for posizione, voce in enumerate(m.menu):
            if not _voce_visibile(user, voce) or not _condizione_vera(slug, voce, user, azienda):
                continue
            if comprese is not None and voce.get("funzione") and voce["funzione"] not in comprese:
                continue                                   # funzione non compresa nella licenza
            cambio = cambi.get((slug, voce["url_name"]))
            if cambio is not None and cambio.nascosta:
                continue
            try:
                menu.append({"label": (cambio.etichetta if cambio and cambio.etichetta else voce["label"]), "url_name": voce["url_name"],
                             "url": reverse(voce["url_name"]),
                             "_ordine": cambio.ordine if cambio and cambio.ordine is not None else posizione * 10})
            except NoReverseMatch:
                log.warning("%s: voce di menu %r con url_name non risolvibile", slug, voce["url_name"])
        menu.sort(key=lambda v: v.pop("_ordine"))
        if not menu:
            continue
        impostazioni = None
        if m.settings_url:
            try:
                impostazioni = reverse(m.settings_url)
            except NoReverseMatch:
                pass
        elif m.settings and user.has_perm("core.change_parametro"):
            impostazioni = f"{reverse('core:impostazioni')}#{slug}"     # pagina generata dal manifest
        apps.append({"slug": slug, "label": nomi.get(slug) or m.name, "nav_label": nomi.get(slug) or m.nav_label or m.name, "summary": m.summary,
                     "icon": m.icon, "category": m.category,
                     "url_name": menu[0]["url_name"], "url": menu[0]["url"], "menu": menu,
                     "settings_url": impostazioni})
    return apps


def _conteggio(slug, funzione, user):
    """Il numero accanto all'etichetta (es. «Da approvare (3)»): `funzione(user)` del modulo. Un errore non rompe
    il menu: la voce resta, senza numero."""
    from django.utils.module_loading import import_string
    try:
        n = import_string(funzione)(user)
    except Exception:
        log.warning("%s: conteggio %r della voce del profilo non riuscito", slug, funzione, exc_info=True)
        return 0
    return n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else 0


def voci_profilo(user):
    """Le voci dei moduli attivi nel menu del profilo (`menu_profilo` del manifest) permesse all'utente, con il
    numero di cose da fare accanto all'etichetta se la voce ha un `conteggio` e il numero è maggiore di zero.
    [{label, url, icon, conteggio}]"""
    from django.urls import NoReverseMatch, reverse
    if not user.is_authenticated:
        return []
    from core import dipartimenti
    voci = []
    spenti = disattivati()
    for slug, m in manifests_attivi().items():
        if slug in spenti or not dipartimenti.ammessa(user, slug):
            continue
        for voce in m.menu_profilo:
            if not _voce_visibile(user, voce):
                continue
            try:
                url = reverse(voce["url_name"])
            except NoReverseMatch:
                log.warning("%s: voce del profilo %r con url_name non risolvibile", slug, voce["url_name"])
                continue
            n = _conteggio(slug, voce["conteggio"], user) if voce.get("conteggio") else 0
            voci.append({"label": f"{voce['label']} ({n})" if n else voce["label"], "url": url,
                         "icon": voce.get("icon") or "zap", "conteggio": n})
    return voci


def app_corrente(request, apps=None):
    """L'app del namespace della richiesta (se è un'app visibile), con la voce attiva marcata."""
    match = getattr(request, "resolver_match", None)
    namespace = match.namespace.split(":")[0] if match and match.namespace else ""
    if namespace not in manifests_attivi():
        return None
    apps = app_visibili(request.user) if apps is None else apps
    app = next((a for a in apps if a["slug"] == namespace), None)
    if app is None:
        return None
    menu = list(app["menu"])
    from django.urls import NoReverseMatch, reverse

    from . import hooks
    for p in hooks.pagine_app():                          # le pagine che altri moduli aggiungono a quest'app
        if namespace in p["escluse"] or (p["mostra"] and not p["mostra"](request, namespace)):
            continue
        try:
            menu.append({"label": p["etichetta"], "url": reverse(f"{namespace}:{p['nome']}")})
        except NoReverseMatch:
            continue
    attiva = max((v for v in menu if request.path.startswith(v["url"])), key=lambda v: len(v["url"]), default=None)
    return {**app, "menu": [{**v, "attiva": v is attiva} for v in menu]}
