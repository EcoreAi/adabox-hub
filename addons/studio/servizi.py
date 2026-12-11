"""Personalizzazioni di Studio: applicazione alle viste, salvataggio con storico, esportazione e importazione."""
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone

from core.models import CampoPersonalizzato
from core.viste import registry

from . import campi
from .models import Personalizzazione

MAX_VERSIONI = 20
FORMATO = "adabox-studio"


def per_vista(vista, request):
    """Funzione registrata nel kernel: gli attributi da sovrascrivere per questa vista."""
    riga = Personalizzazione.objects.filter(modulo=vista.modulo, vista=vista.slug).only("dati").first()
    return campi.pulisci(vista, riga.dati) if riga and riga.dati else {}


def trova(modulo, slug):
    return next((v for v in registry.viste_di(modulo) if v.slug == slug), None)


KERNEL = "AdaBox"                    # il titolo delle viste di base (del kernel) nell'elenco


def tutte():
    """[(modulo, [viste])] delle viste registrate, in ordine."""
    from core.viste.registry import _viste
    return [(m, sorted(viste, key=lambda v: str(v.verbose_name_plural))) for m, viste in sorted(_viste.items())]


def per_app():
    """[(nome dell'app, modulo, [viste])] come le vede la persona: il nome dell'app nel menu (anche quello scelto da chi
    amministra), per primo il kernel («AdaBox»), poi le app in ordine di nome."""
    from core.registry import modules
    manifest, scelti = modules.manifests_attivi(), modules.etichette()

    def nome(modulo):
        if modulo == "core":
            return KERNEL
        return scelti.get(modulo) or (manifest[modulo].name if modulo in manifest else modulo)
    return sorted(((nome(m), m, viste) for m, viste in tutte()), key=lambda g: (g[1] != "core", g[0].casefold()))


def solo_differenze(vista, dati):
    """Tiene solo gli attributi diversi da quelli del modulo: gli altri seguono gli aggiornamenti."""
    originali = campi.valori_originali(vista)
    return {k: v for k, v in dati.items() if originali.get(k) != v}


@transaction.atomic
def salva(vista, dati, utente=None):
    """Salva le differenze dal modulo, con la versione di prima nello storico. Con un form personalizzato anche i campi
    del form del modulo di adesso (campi.CAMPI_DEL_MODULO), o quelli che `dati` porta già (una versione dello storico
    ripristinata): così i campi che il modulo aggiungerà dopo si riconoscono come nuovi."""
    riga, _ = Personalizzazione.objects.select_for_update().get_or_create(modulo=vista.modulo, vista=vista.slug)
    nuovi = solo_differenze(vista, dati)
    nuovi.pop(campi.CAMPI_DEL_MODULO, None)
    if "form_layout" in nuovi:
        gia = dati.get(campi.CAMPI_DEL_MODULO)
        nuovi[campi.CAMPI_DEL_MODULO] = gia if isinstance(gia, list) else campi.campi_del_form(vista)
    if nuovi == riga.dati:
        return riga
    if riga.dati or riga.storico:
        riga.storico = [{"dati": riga.dati, "utente": getattr(riga.modificato_da, "username", ""),
                         "quando": riga.modificato_il.isoformat() if riga.modificato_il else ""},
                        *riga.storico][:MAX_VERSIONI]
    riga.dati, riga.modificato_da = nuovi, utente
    riga.save()
    return riga


def ripristina(vista, indice=None, utente=None):
    """Torna alla versione `indice` dello storico, o all'originale del modulo se None."""
    riga = Personalizzazione.objects.filter(modulo=vista.modulo, vista=vista.slug).first()
    if riga is None:
        return None
    dati = {} if indice is None else riga.storico[indice]["dati"]
    return salva(vista, {**campi.valori_originali(vista), **dati}, utente)


def _tipo(testo):
    """Il tipo di record «app.modello» di questa istanza, o None se qui non c'è."""
    app_label, _, model = str(testo or "").partition(".")
    tipo = ContentType.objects.filter(app_label=app_label, model=model).first()
    return tipo if tipo is not None and tipo.model_class() is not None else None


def _nome_tipo(tipo):
    return f"{tipo.app_label}.{tipo.model}" if tipo is not None else None


def esporta(utente=None):
    """Le viste personalizzate e i campi personalizzati che la persona vede (campi.personalizzati: senza utente tutti),
    con il tipo di record dei collegamenti e, per i campi di una sola azienda, l'azienda (nome e partita IVA)."""
    elenco = campi.personalizzati(utente).select_related("modello", "collega_a", "azienda").order_by("modello", "ordine", "pk")
    return {
        "formato": FORMATO, "versione": 2, "esportato_il": timezone.now().isoformat(),
        "personalizzazioni": [{"modulo": p.modulo, "vista": p.vista, "dati": p.dati}
                              for p in Personalizzazione.objects.exclude(dati={})],
        "campi": [{"modello": _nome_tipo(c.modello), "nome": c.nome, "label": c.label,
                   "tipo": c.tipo, "scelte": c.scelte, "aiuto": c.aiuto, "obbligatorio": c.obbligatorio,
                   "in_lista": c.in_lista, "filtrabile": c.filtrabile, "ordine": c.ordine,
                   "collega_a": _nome_tipo(c.collega_a) if c.collega_a_id else None,
                   "azienda": {"nome": c.azienda.nome, "partita_iva": c.azienda.partita_iva} if c.azienda_id else None}
                  for c in elenco],
    }


def _azienda(dati, utente):
    """L'azienda di un campo del file in questa istanza: stessa partita IVA, oppure (senza) stesso nome; per chi non è
    Global Admin solo tra le aziende in cui lavora, come in «Campi personalizzati». None se non c'è."""
    from core import azienda as az
    from core.models import Azienda
    if not isinstance(dati, dict) or not str(dati.get("nome") or dati.get("partita_iva") or "").strip():
        return None
    aziende = Azienda.objects.all()
    if utente is not None and not utente.is_superuser:
        aziende = aziende.filter(pk__in=[a.pk for a in az.consentite(utente)])
    partita_iva = str(dati.get("partita_iva") or "").strip()
    if partita_iva:
        return aziende.filter(partita_iva=partita_iva).first()
    return aziende.filter(nome=str(dati.get("nome")).strip()).first()


@transaction.atomic
def importa(contenuto, utente=None):
    """(importate, saltate): prima i campi personalizzati, poi le viste che esistono in questa istanza. Un campo si
    salta (e si dice perché) se qui non c'è il suo modello, il tipo di record del collegamento o la sua azienda."""
    if not isinstance(contenuto, dict) or contenuto.get("formato") != FORMATO:
        raise ValueError("Non è un file di personalizzazioni di Studio.")
    importate, saltate = [], []
    for c in contenuto.get("campi", []):
        tipo = _tipo(c.get("modello"))
        quale = f"campo {c.get('nome')} di {c.get('modello')}"
        if tipo is None:
            saltate.append(quale)
            continue
        collega_a = _tipo(c["collega_a"]) if c.get("collega_a") else None
        if c.get("collega_a") and collega_a is None:
            saltate.append(f"{quale} (qui non c'è il tipo di record {c['collega_a']})")
            continue
        azienda = _azienda(c["azienda"], utente) if c.get("azienda") else None
        if c.get("azienda") and azienda is None:
            nome = c["azienda"].get("nome", "") if isinstance(c["azienda"], dict) else c["azienda"]
            saltate.append(f"{quale} (dell'azienda «{nome}», che qui non c'è o in cui non lavori)")
            continue
        valori = {k: c[k] for k in ("label", "tipo", "scelte", "aiuto", "obbligatorio", "in_lista", "filtrabile",
                                    "ordine") if k in c}
        campo = CampoPersonalizzato.objects.filter(modello=tipo, nome=c["nome"], azienda=azienda).first()
        campo = campo or CampoPersonalizzato(modello=tipo, nome=c["nome"], azienda=azienda)
        for k, v in valori.items():
            setattr(campo, k, v)
        if "collega_a" in c:                               # i file di prima non lo avevano: resta quello che c'è
            campo.collega_a = collega_a
        campo.full_clean()
        campo.save()
        importate.append(f"campo {c['nome']}")
    for p in contenuto.get("personalizzazioni", []):
        vista = trova(p.get("modulo"), p.get("vista"))
        if vista is None:
            saltate.append(f"vista {p.get('modulo')}:{p.get('vista')}")
            continue
        salva(vista, {**campi.valori_originali(vista), **campi.pulisci(vista, p.get("dati") or {})}, utente)
        importate.append(f"vista {p['modulo']}:{p['vista']}")
    return importate, saltate
