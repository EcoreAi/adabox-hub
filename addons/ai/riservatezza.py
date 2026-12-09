"""Fonti riservate: app intere (impostazione per azienda), cartelle dei Documenti (con le sottocartelle) e chat segnate
dall'utente. Una chat che legge una fonte riservata diventa riservata per sempre, e da lì usa solo modelli locali:
il dato riservato non arriva mai a un modello cloud. Senza un modello locale attivo Ada si ferma e non invia nulla.
Le cartelle valgono anche nelle viste di altre app che mostrano nomi, percorsi o contenuti dei file dei Documenti
(i file allineati e i collegamenti di SharePoint): vedi `legami_documenti`. Per Chiedi ad Ada valgono anche nella scheda
di un record con documenti collegati, in «Cerca ovunque», nella posta in arrivo, nelle pagine con le attività e nelle
pagine di Analisi e nella Dashboard con un grafico salvato sui Documenti: vedi `motivo_pagina`."""
import json
import re

from core import parametri

PROFONDITA = 50                                          # come documenti/accesso.py: contro i cicli
STRUMENTI_DOCUMENTO = {"leggi_documento", "leggi_foglio"}
VISTA_DOCUMENTI = "documenti.documenti"
_COPPIA = re.compile(r'"vista":\s*"([^"]+)"[^{}]*?"id":\s*(\d+)')


def app_riservate(azienda):
    try:
        testo = parametri.leggi("ai.app_riservate", azienda) or ""
    except KeyError:
        return set()
    return {s.strip().lower() for s in str(testo).split(",") if s.strip()}


def _albero(azienda):
    """{id cartella: (padre, riservata, nome)} delle cartelle dell'azienda; {} senza archivio dei Documenti."""
    from . import archivio
    if azienda is None or not archivio.attivo():
        return {}
    from documenti.models import Cartella
    return {pk: (padre, riservata, nome) for pk, padre, riservata, nome in
            Cartella.objects.filter(azienda=azienda).values_list("pk", "padre_id", "riservata", "nome")}


def cartelle_riservate(azienda, righe=None):
    """{id cartella: percorso della cartella riservata da cui discende}. Calcolata a ogni chiamata (una query)."""
    righe = _albero(azienda) if righe is None else righe
    if not any(r[1] for r in righe.values()):
        return {}

    def percorso(pk):
        nomi, visti = [], set()
        while pk in righe and pk not in visti and len(nomi) < PROFONDITA:
            visti.add(pk)
            nomi.append(righe[pk][2])
            pk = righe[pk][0]
        return " / ".join(reversed(nomi))

    risultato = {}
    for pk in righe:
        corrente, visti = pk, set()
        while corrente in righe and corrente not in visti and len(visti) < PROFONDITA:
            visti.add(corrente)
            if righe[corrente][1]:
                risultato[pk] = percorso(corrente)
                break
            corrente = righe[corrente][0]
    return risultato


def cartelle_con_riservate(azienda):
    """Come cartelle_riservate, più le cartelle che ne contengono una a qualunque profondità, con il percorso della
    riservata che contengono: contano per i record che portano con sé tutta una cartella con le sottocartelle."""
    righe = _albero(azienda)
    riservate = cartelle_riservate(azienda, righe)
    risultato = dict(riservate)
    for pk, percorso in riservate.items():
        corrente, visti = righe[pk][0], set()
        while corrente in righe and corrente not in visti and len(visti) < PROFONDITA:
            visti.add(corrente)
            risultato.setdefault(corrente, percorso)
            corrente = righe[corrente][0]
    return risultato


def _documenti_riservati(azienda, ids, cartelle=None):
    """{id documento: percorso della cartella riservata} per gli id dati."""
    cartelle = cartelle_riservate(azienda) if cartelle is None else cartelle
    if not cartelle or not ids:
        return {}
    from documenti.models import Documento
    return {pk: cartelle[c] for pk, c in Documento.objects.filter(pk__in=ids, azienda=azienda)
            .values_list("pk", "cartella_id") if c in cartelle}


# ---------- viste di altre app che mostrano i file dei Documenti ----------

SOLO_STRUTTURA = {"descrivi_vista"}                      # campi e scelte della vista, nessun record


def _vista(nome):
    """La ModelView «modulo.slug» dal registro, senza richiesta e senza permessi; None se non c'è."""
    from core.viste import registry
    modulo, _, slug = str(nome or "").partition(".")
    return next((v for v in registry.viste_di(modulo) if v.slug == slug), None) if modulo and slug else None


def _modello_in_fondo(modello, percorso):
    """Il modello a cui porta un percorso di campi («file__documento»); None se il percorso non porta a un modello."""
    for nome in percorso.split("__"):
        try:
            modello = modello._meta.get_field(nome).related_model
        except Exception:
            return None
        if modello is None:
            return None
    return modello


def legami_documenti(vista):
    """Come i record di una vista di un'altra app mostrano file dei Documenti: [(percorso del campo, tipo)].
    - "documento": il campo porta a un documento (nome, percorso…); conta la cartella del documento.
    - "cartella": il campo porta a una cartella che il record si porta dietro con le sottocartelle (un collegamento
      che la sincronizza, con i nomi dei file nell'esito); conta anche una cartella riservata che ci sta dentro.
    Valgono da sé i campi del modello che puntano a un Documento o a una Cartella. Una vista che ci arriva per un'altra
    strada lo dichiara con `ai_cartella_documenti`: un percorso (es. "file__documento") o un elenco di percorsi.
    Le viste dei Documenti hanno le regole loro (_motivo_viste_documenti)."""
    modello = getattr(vista, "model", None)
    if modello is None or (getattr(vista, "modulo", "") or "") == "documenti":
        return []
    from django.apps import apps
    if not apps.is_installed("documenti"):
        return []
    from documenti.models import Cartella, Documento
    tipi = {Documento: "documento", Cartella: "cartella"}
    dichiarati = getattr(vista, "ai_cartella_documenti", None)
    if dichiarati is None:
        percorsi = [f.name for f in [*modello._meta.fields, *modello._meta.many_to_many] if f.related_model in tipi]
    else:
        percorsi = [dichiarati] if isinstance(dichiarati, str) else list(dichiarati)
    return [(p, tipi[m]) for p in percorsi if (m := _modello_in_fondo(modello, p)) in tipi]


def _record_con_riservate(vista, azienda, ids=None):
    """{id del record: percorso della cartella riservata} per i record della vista (di un'altra app) che mostrano file
    di cartelle riservate: tra quelli con gli `ids` dati o, senza, il primo che si trova tra tutti quelli dell'azienda."""
    legami = legami_documenti(vista)
    riservate = cartelle_riservate(azienda) if legami else {}
    if not riservate:
        return {}
    qs = vista.model._default_manager.all()
    if getattr(vista, "company_field", None):
        qs = qs.filter(**{vista.company_field: azienda})
    if ids is not None:
        qs = qs.filter(pk__in=list(ids))
    risultato, contenitrici = {}, None
    for percorso, tipo in legami:
        if tipo == "documento":
            campo, cartelle = f"{percorso}__cartella", riservate
        else:
            contenitrici = cartelle_con_riservate(azienda) if contenitrici is None else contenitrici
            campo, cartelle = percorso, contenitrici
        righe = qs.filter(**{f"{campo}__in": list(cartelle)}).values_list("pk", campo)
        for pk, cartella in (righe if ids is not None else righe[:1]):
            risultato.setdefault(pk, cartelle[cartella])
        if risultato and ids is None:
            break
    return risultato


def _motivo_legami(vista, azienda, pk=None):
    """Il motivo per cui il record `pk` della vista (o, senza, uno qualunque dei suoi record) mostra file di una
    cartella riservata; "" se non lo fa."""
    trovati = _record_con_riservate(vista, azienda, None if pk is None else [pk])
    return f"cartella «{next(iter(trovati.values()))}»" if trovati else ""


def _motivo_vista_con_documenti(nome, argomenti, azienda):
    """Letture generiche (cerca_record, leggi_record, aggrega_record, anteprime, pezzi di una dashboard) su una vista
    di un'altra app che mostra file dei Documenti: con un id si guarda quel record, senza si guardano tutti."""
    vista = _vista(argomenti.get("vista")) if isinstance(argomenti.get("vista"), str) else None
    if vista is None or nome in SOLO_STRUTTURA or not legami_documenti(vista):
        return ""
    try:
        pk = int(argomenti.get("id"))
    except (TypeError, ValueError):
        pk = None
    return _motivo_legami(vista, azienda, pk)


def _riservati_per_vista(coppie, azienda):
    """{(vista, id): percorso della cartella riservata} per le coppie dei risultati di cerca_conoscenza che sono record
    di viste di altre app con file dei Documenti."""
    per_vista = {}
    for vista, i in coppie:
        if isinstance(vista, str) and isinstance(i, int) and vista.partition(".")[0] != "documenti":
            per_vista.setdefault(vista, set()).add(i)
    risultato = {}
    for nome, ids in per_vista.items():
        if (vista := _vista(nome)) is not None:
            risultato.update({(nome, pk): p for pk, p in _record_con_riservate(vista, azienda, ids).items()})
    return risultato


def _app_di_misura(nome):
    from core import misure
    try:
        m = misure.per_nome(nome)
    except Exception:
        return [nome.partition(".")[0]]
    return [m.app or nome.partition(".")[0], *(c.vista.partition(".")[0] for c in m.componenti)]


def _coppie(contenuto):
    """Le coppie (vista, id) dei risultati di cerca_conoscenza, anche se il testo è troncato e il JSON è rotto."""
    try:
        dati = json.loads(contenuto)
        return [(r.get("vista", ""), r.get("id")) for r in dati.get("risultati", []) if isinstance(r, dict)]
    except (ValueError, TypeError, AttributeError):
        return [(v, int(i)) for v, i in _COPPIA.findall(contenuto or "")]


def _motivo_coppie(coppie, azienda, app):
    for vista, _ in coppie:
        if vista.partition(".")[0].lower() in app:
            return f"app «{vista.partition('.')[0]}»"
    documenti = _documenti_riservati(azienda, [i for v, i in coppie if v == VISTA_DOCUMENTI and isinstance(i, int)])
    for vista, i in coppie:
        if vista == VISTA_DOCUMENTI and i in documenti:
            return f"cartella «{documenti[i]}»"
    if (altri := _riservati_per_vista(coppie, azienda)):
        return f"cartella «{next(iter(altri.values()))}»"
    return ""


# le sole viste dei Documenti la cui scheda può essere libera: mostra quel documento o quella cartella e basta
SCHEDE_DOCUMENTI = {"documenti", "cartelle"}
MOTIVO_DOCUMENTI = "Documenti con cartelle riservate"


def motivo_documenti(slug, pk, azienda):
    """Le regole dei Documenti, uguali per gli strumenti di Ada, le pagine (Chiedi ad Ada) e i record: `slug` è la
    vista (documenti, cartelle, richieste…; "" per l'archivio e le altre pagine del modulo), `pk` il record di cui si
    guarda la scheda (None per una lista, una ricerca, un form). Con cartelle riservate nell'azienda è libera solo la
    scheda di un documento o di una cartella che non ne fanno parte: archivio, liste, ricerche, form e schede degli
    altri record (richieste, condivisioni, spazi…) mostrano o possono mostrare nomi di documenti e cartelle riservate.
    Senza cartelle riservate: ""."""
    cartelle = cartelle_riservate(azienda)
    if not cartelle:
        return ""
    if pk is None or slug not in SCHEDE_DOCUMENTI:
        return MOTIVO_DOCUMENTI
    percorso = _documenti_riservati(azienda, [pk], cartelle).get(pk) if slug == "documenti" else cartelle.get(pk)
    return f"cartella «{percorso}»" if percorso else ""


def _motivo_viste_documenti(nome, argomenti, azienda):
    """cerca_record, leggi_record, aggrega_record e anteprime sulle viste documenti.*: mostrano nomi, descrizioni e
    percorsi. Solo leggi_record con un id guarda un record (la sua scheda); le altre letture sono come la lista."""
    vista = argomenti.get("vista")
    if not isinstance(vista, str) or vista.partition(".")[0] != "documenti":
        return ""
    try:
        pk = int(argomenti.get("id")) if nome == "leggi_record" else None
    except (TypeError, ValueError):
        pk = None
    return motivo_documenti(vista.partition(".")[2], pk, azienda)


def _aziende_lette(argomenti, pezzi, utente):
    """Le aziende di un consolidato («aziende»: "tutte" o id) tra quelle dell'utente. [] se non è un consolidato o se
    non si sa chi legge (allora conta l'azienda della chiamata: le aziende di tutti bloccherebbero ogni consolidato)."""
    valori = [a.get("aziende") for a in [argomenti, *pezzi] if isinstance(a, dict) and a.get("aziende")]
    if not valori or utente is None:
        return []
    from core.azienda import consentite
    tutte = list(consentite(utente))
    if any(v == "tutte" for v in valori):
        return tutte
    ids = {int(x) for v in valori for x in (v if isinstance(v, (list, tuple)) else str(v).split(",")) if str(x).strip().isdigit()}
    return [a for a in tutte if a.pk in ids]


def fonte_riservata(nome, argomenti, contenuto, azienda, app_strumento="", utente=None):
    """Il motivo per cui lo strumento `nome`, chiamato con `argomenti` e con risultato `contenuto`, ha letto una fonte
    riservata; "" se non l'ha fatto. Chi chiama passa solo i risultati riusciti. In un consolidato su più aziende
    contano le app e le cartelle riservate di tutte quelle lette, non solo dell'azienda della chat."""
    argomenti = argomenti or {}
    # anche i pezzi di una dashboard (analisi_crea_dashboard): ognuno ha la sua vista o misura
    pezzi = argomenti.get("pezzi") if isinstance(argomenti.get("pezzi"), list) else []
    letture = [argomenti, *(p for p in pezzi if isinstance(p, dict))]
    lette = _aziende_lette(argomenti, pezzi, utente)
    app = set(app_riservate(azienda))
    for altra in lette:
        app |= app_riservate(altra)
    if app:
        candidate = []
        for a in letture:
            if isinstance(a.get("vista"), str):
                candidate.append(a["vista"].partition(".")[0])
            for chiave in ("misura_aziendale",) + (("nome",) if nome == "misura" else ()):
                if isinstance(a.get(chiave), str) and a[chiave]:
                    candidate += _app_di_misura(a[chiave])
        if app_strumento:
            candidate.append(app_strumento)
        for a in candidate:
            if a.lower() in app:
                return f"app «{a}»"
        if nome == "analisi_leggi_pagina":                # una pagina di Analisi può mostrare dati di ogni app
            return "pagina di Analisi con app riservate"
    # le viste dei Documenti e quelle di altre app che ne mostrano i file (SharePoint…), in ogni azienda letta
    for a in letture:
        for az in [azienda, *(x for x in lette if azienda is None or x.pk != azienda.pk)]:
            if (motivo := _motivo_viste_documenti(nome, a, az) or _motivo_vista_con_documenti(nome, a, az)):
                return motivo
    if nome in STRUMENTI_DOCUMENTO:
        try:
            pk = int(argomenti.get("id"))
        except (TypeError, ValueError):
            return ""
        percorso = _documenti_riservati(azienda, [pk]).get(pk)
        return f"cartella «{percorso}»" if percorso else ""
    if nome == "cerca_conoscenza":
        return _motivo_coppie(_coppie(contenuto), azienda, app)
    if nome == "analisi_leggi_pagina":                    # con un grafico o una tabella sui Documenti, come la pagina
        return _motivo_pagine_lette(argomenti.get("pagina"), azienda, utente)
    return ""


def risultati_ammessi(risultati, azienda):
    """I risultati di cerca_conoscenza che non vengono da fonti riservate."""
    app = app_riservate(azienda)
    documenti = _documenti_riservati(azienda, [r.get("id") for r in risultati
                                               if r.get("vista") == VISTA_DOCUMENTI and isinstance(r.get("id"), int)])
    altri = _riservati_per_vista([(r.get("vista"), r.get("id")) for r in risultati], azienda)
    return [r for r in risultati if str(r.get("vista", "")).partition(".")[0].lower() not in app
            and not (r.get("vista") == VISTA_DOCUMENTI and r.get("id") in documenti)
            and (r.get("vista"), r.get("id")) not in altri]


def segna(conversazione, motivo):
    """La chat diventa riservata per sempre; resta il primo motivo."""
    if conversazione is None or conversazione.riservata:
        return
    conversazione.riservata, conversazione.riservata_motivo = True, motivo[:200]
    conversazione.save(update_fields=["riservata", "riservata_motivo"])


MESSAGGIO_SENZA_LOCALE = ("Questa chat contiene dati riservati: può rispondere solo un modello locale, e nessuno è "
                          "attivo. Non ho inviato nulla.")


def locali(azienda=None):
    """I modelli sui nostri server che usano strumenti: [(modello, chiave)]."""
    from .models import Modello
    return [(m, m.provider.chiave_per(azienda)) for m in Modello.objects.filter(
        attivo=True, strumenti=True, provider__attivo=True, provider__locale=True).select_related("provider").order_by("pk")]


def filtra(catena, conversazione, azienda=None):
    """La catena per questa chat: invariata se non è riservata; altrimenti i soli anelli locali, o i modelli locali
    attivi se la catena non ne ha. Nessuno: NessunModello, e non parte nulla."""
    if conversazione is None or not getattr(conversazione, "riservata", False):
        return catena
    return solo_locali(catena, azienda)


# ---------- dati che entrano nella chat prima di qualunque strumento ----------

PAGINE_DI_TUTTE = {"", "grafici", "riepilogo"}           # home, Analisi, riepilogo: dati di ogni app (sono app)
_SCHEDA_DOCUMENTI = re.compile(r"^/documenti/(documenti|cartelle)/(\d+)/?$")   # la scheda, non il form
# «Le mie attività» e «Il mio riepilogo»: le attività «Carica il documento: <titolo>» delle richieste di documenti
# aperte (documenti/richieste.py) e, nel riepilogo, i titoli delle richieste
PAGINE_CON_LE_ATTIVITA = ("/attivita/", "/riepilogo/")
# la «Posta in arrivo» di Discuss: le notifiche delle richieste restano anche dopo la chiusura, e chi segue un
# documento ne riceve le modifiche (il nome prima e dopo)
POSTA = "/discuss/posta/"
_DASHBOARD = re.compile(r"^/(dashboard/?)?$")
# le pagine di Analisi che mostrano grafici salvati: una pagina, la dashboard di un'area, la scheda di un'app (è di
# chi la guarda) e un grafico da solo
_PAGINA_ANALISI = re.compile(r"^/grafici/(pagina|area|app|grafico)/([\w-]+)/?$")
# strumenti che portano testo fuori dal server (catalogo_agenti: il testo del modello va al negozio esterno)
USCITE = {"cerca_web", "leggi_pagina", "catalogo_agenti", "richiedi_squadra", "stato_richieste_agenti"}


def motivo_record(vista, obj, azienda):
    """Il motivo per cui il record `obj` (della vista `vista`) è riservato; "" se non lo è."""
    modulo = (getattr(vista, "modulo", "") or "").lower()
    if modulo and modulo in app_riservate(azienda):
        return f"app «{modulo}»"
    if legami_documenti(vista):                          # un'altra app che ne mostra i file (SharePoint…)
        return _motivo_legami(vista, azienda, obj.pk) if getattr(obj, "pk", None) is not None else ""
    if modulo != "documenti" or getattr(obj, "pk", None) is None:     # un record nuovo: ad Ada va solo il tipo
        return ""
    from documenti.models import Cartella, Documento
    slug = "cartelle" if isinstance(obj, Cartella) else "documenti" if isinstance(obj, Documento) else ""
    return motivo_documenti(slug, obj.pk, azienda)                    # come la sua scheda e leggi_record


def _app_installate():
    from core.registry import modules
    return {slug.lower() for slug in modules.manifests_attivi()}


def _motivo_documenti_collegati(modello, pk, azienda):
    """La scheda di un record di un'altra app ha la sezione «Documenti» (documenti/_documenti_record.html) con nome e
    cartella dei documenti collegati al record, cioè dei suoi allegati raccolti da una cartella: il motivo, se uno sta
    in una cartella riservata o sotto una riservata; "" se no. Una query per i documenti del record, più l'albero
    delle cartelle solo se ne ha."""
    from . import archivio
    if azienda is None or modello is None or not archivio.attivo():
        return ""
    from core.generici import ct_di
    from documenti.models import Documento
    cartelle_del_record = set(Documento.objects.filter(azienda=azienda, content_type=ct_di(modello), object_id=pk)
                              .values_list("cartella_id", flat=True))
    if not cartelle_del_record:
        return ""
    cartelle = cartelle_riservate(azienda)
    return next((f"cartella «{cartelle[c]}»" for c in sorted(cartelle_del_record) if c in cartelle), "")


def _motivo_richieste_riservate(azienda, utente=None):
    """Le pagine con le attività (PAGINE_CON_LE_ATTIVITA) mostrano i titoli delle richieste di documenti aperte: il
    motivo, se ce n'è una aperta verso una cartella riservata o sotto una riservata; "" se no. Con `utente` contano
    le richieste fatte a lui in tutte le sue aziende (le pagine elencano le sue attività di tutte), ognuna con le
    cartelle riservate della sua azienda; senza, quelle di tutti nell'azienda."""
    if utente is None:
        cartelle = cartelle_riservate(azienda)
        if not cartelle:
            return ""
        from documenti.models import Richiesta
        cartella = (Richiesta.objects.filter(azienda=azienda, stato=Richiesta.APERTA, cartella_id__in=list(cartelle))
                    .values_list("cartella_id", flat=True).first())
        return f"cartella «{cartelle[cartella]}»" if cartella else ""
    from . import archivio
    if not archivio.attivo():
        return ""
    from documenti.models import Richiesta
    aziende = _aziende_di(utente, azienda)
    richieste = {}
    for azienda_id, cartella in (Richiesta.objects.filter(destinatario=utente, stato=Richiesta.APERTA,
                                                          azienda_id__in=list(aziende))
                                 .order_by("azienda_id", "cartella_id").values_list("azienda_id", "cartella_id")):
        richieste.setdefault(azienda_id, []).append(cartella)
    for azienda_id, cartelle_richieste in richieste.items():             # le cartelle solo delle aziende con richieste
        cartelle = cartelle_riservate(aziende[azienda_id])
        if (cartella := next((c for c in cartelle_richieste if c in cartelle), None)) is not None:
            return f"cartella «{cartelle[cartella]}»"
    return ""


def _aziende_di(utente, azienda):
    """{id: azienda} delle aziende in cui lavora l'utente, più quella in cui sta lavorando."""
    from core.azienda import consentite
    aziende = {a.pk: a for a in consentite(utente)}
    if azienda is not None:
        aziende.setdefault(azienda.pk, azienda)
    return aziende


def _motivo_posta(azienda, utente=None):
    """La posta in arrivo (POSTA): riservata se c'è una cartella riservata nell'azienda o, con `utente`, in una delle
    sue aziende (le notifiche sono di tutte)."""
    aziende = _aziende_di(utente, azienda).values() if utente is not None else [azienda]
    return MOTIVO_DOCUMENTI if any(cartelle_riservate(a) for a in aziende) else ""


def _motivo_grafici(id_widget, azienda):
    """Il motivo per cui i grafici salvati tra i widget di una pagina («g:12») mostrano dati riservati dei Documenti:
    un grafico o una tabella (non un KPI, che è un numero) su una vista che, letta da Ada, renderebbe riservata la
    chat (una vista dei Documenti, o di un'altra app che ne mostra i file); "" se nessuno. I widget dei moduli (KPI e
    grafici delle app) mostrano numeri."""
    from django.apps import apps
    pk = sorted({int(i[2:]) for i in id_widget if isinstance(i, str) and i.startswith("g:") and i[2:].isdigit()})
    if not pk or not apps.is_installed("grafici") or not cartelle_riservate(azienda):
        return ""
    from grafici.models import Grafico
    viste = {(spec or {}).get("vista") for spec in Grafico.objects.filter(pk__in=pk).exclude(tipo=Grafico.KPI)
             .values_list("spec", flat=True) if isinstance(spec, dict)}
    for vista in sorted(v for v in viste if isinstance(v, str) and v):
        lettura = {"vista": vista}
        if (motivo := _motivo_viste_documenti("aggrega_record", lettura, azienda)
                or _motivo_vista_con_documenti("aggrega_record", lettura, azienda)):
            return motivo
    return ""


def _motivo_analisi(percorso, azienda, utente=None):
    """Una pagina di Analisi (_PAGINA_ANALISI) con un grafico salvato su una vista dei Documenti (_motivo_grafici). La
    scheda di un'app è di chi la guarda: senza `utente` resta libera."""
    from django.apps import apps
    trovata = _PAGINA_ANALISI.match(percorso)
    if trovata is None or not apps.is_installed("grafici"):
        return ""
    tipo, chiave = trovata.groups()
    if tipo == "grafico":
        return _motivo_grafici([f"g:{chiave}"], azienda)
    from grafici.models import Pagina
    if tipo == "app":
        pagine = Pagina.objects.filter(utente=utente, app=chiave) if utente is not None else Pagina.objects.none()
    elif not chiave.isdigit():
        return ""
    else:
        pagine = Pagina.objects.filter(**{"pk" if tipo == "pagina" else "area": int(chiave)})
    return _motivo_grafici([i for p in pagine for i in p.id_widget], azienda)


def _motivo_pagine_lette(valore, azienda, utente=None):
    """analisi_leggi_pagina: le pagine che può aver letto con «pagina» (un id, «area:id» o un titolo, tra le sue e
    quelle condivise con lui; senza utente tutte quelle con quel titolo) e i loro grafici salvati (_motivo_grafici)."""
    from django.apps import apps
    testo = str(valore or "").strip()
    if not testo or not apps.is_installed("grafici"):
        return ""
    from grafici.models import Pagina
    if testo.startswith("area:"):
        pagine = Pagina.objects.filter(area=int(testo[5:])) if testo[5:].isdigit() else Pagina.objects.none()
    elif testo.isdigit():
        pagine = Pagina.objects.filter(pk=int(testo))
    else:
        pagine = Pagina.objects.filter(titolo__iexact=testo)
        if utente is not None:
            from grafici import motore
            pagine = pagine.filter(pk__in=(Pagina.objects.filter(utente=utente)
                                           | motore.condivise(azienda, utente)).values("pk"))
    return _motivo_grafici([i for p in pagine for i in p.id_widget], azienda)


def _motivo_dashboard(azienda, utente):
    """La Dashboard di chi la guarda (la sua disposizione o quella del suo ruolo) con un grafico salvato su una vista
    dei Documenti (_motivo_grafici)."""
    from core import dashboard
    voci = (dashboard.layout_di(utente) or {}).get("widget", [])
    return _motivo_grafici([v.get("id") for v in voci if isinstance(v, dict)], azienda)


def motivo_pagina(url, azienda, utente=None):
    """Il motivo per cui una pagina (Chiedi ad Ada) mostra dati riservati; "" se non li mostra. Con `utente`, chi
    guarda la pagina, contano anche ciò che la pagina mostra a lui: i grafici della sua Dashboard e della sua scheda di
    un'app in Analisi, le richieste di documenti fatte a lui nelle sue aziende, la posta di tutte le sue aziende."""
    from urllib.parse import urlsplit
    if not getattr(utente, "is_authenticated", False):
        utente = None
    percorso = "/" + urlsplit(url or "").path.lstrip("/")
    slug = percorso.lstrip("/").split("/", 1)[0].lower()
    app = app_riservate(azienda)
    if slug in app:
        return f"app «{slug}»"
    # rovesciata: con delle app riservate, è libera solo la pagina di un'app non riservata. Dashboard, Cerca ovunque,
    # Le mie attività, Approvazioni mostrano dati di tutte le app (prima l'elenco ne conosceva tre)
    if app and (slug in PAGINE_DI_TUTTE or slug not in _app_installate()):
        return "pagina con dati di app riservate"
    if slug == "documenti":         # libera solo la scheda di un documento o di una cartella libera (motivo_documenti)
        m = _SCHEDA_DOCUMENTI.match(percorso)
        return motivo_documenti(m.group(1), int(m.group(2)), azienda) if m else motivo_documenti("", None, azienda)
    # con le sole cartelle riservate: «Cerca ovunque» e la posta elencano anche nomi di documenti e percorsi di
    # cartelle, le pagine con le attività i titoli delle richieste aperte. Dashboard e Analisi mostrano dei Documenti
    # solo numeri, salvo un grafico o una tabella salvati su una loro vista
    if slug == "cerca" and cartelle_riservate(azienda):
        return MOTIVO_DOCUMENTI
    if (percorso.rstrip("/") + "/").startswith(POSTA):
        return _motivo_posta(azienda, utente)
    if (percorso.rstrip("/") + "/").startswith(PAGINE_CON_LE_ATTIVITA):
        return _motivo_richieste_riservate(azienda, utente)
    if slug == "grafici" and (motivo := _motivo_analisi(percorso, azienda, utente)):
        return motivo
    if _DASHBOARD.match(percorso):
        return _motivo_dashboard(azienda, utente) if utente is not None else ""
    parti = percorso.strip("/").split("/")
    vista = _vista(f"{slug}.{parti[1]}") if len(parti) >= 2 else None
    if vista is None:
        return ""
    pk = int(parti[2]) if len(parti) > 2 and parti[2].isdigit() else None
    # la pagina di una vista di un'altra app che mostra file dei Documenti: un record, o la lista e le altre viste
    if legami_documenti(vista) and (motivo := _motivo_legami(vista, azienda, pk)):
        return motivo
    # la scheda di un record, con la sezione «Documenti» dei documenti collegati
    return _motivo_documenti_collegati(vista.model, pk, azienda) if pk is not None and len(parti) == 3 else ""


def motivo_area(conversazione, azienda):
    """Un'area di lavoro la cui cartella è riservata, o ne contiene una (la sua nota elenca i documenti), o collegata
    a un record di un'app riservata (la nota ne dice tipo e titolo): la nota va al modello con il primo messaggio."""
    progetto = getattr(conversazione, "progetto", None) if getattr(conversazione, "progetto_id", None) else None
    if progetto is None:
        return ""
    riservate = app_riservate(azienda or progetto.azienda)
    if riservate:
        for app in progetto.collegamenti.values_list("content_type__app_label", flat=True).distinct():
            if app.lower() in riservate:
                return f"app «{app}»"
    radice = getattr(progetto, "cartella_documenti", None)
    if not radice:
        return ""
    cartelle = cartelle_riservate(azienda or progetto.azienda)
    if radice in cartelle:
        return f"cartella «{cartelle[radice]}»"
    from documenti.models import Cartella
    padri = dict(Cartella.objects.filter(pk__in=cartelle).values_list("pk", "padre_id"))
    for pk in cartelle:                                  # una cartella riservata dentro quella dell'area
        visti, corrente = set(), padri.get(pk)
        while corrente and corrente not in visti and len(visti) < PROFONDITA:
            if corrente == radice:
                return f"cartella «{cartelle[pk]}»"
            visti.add(corrente)
            corrente = padri.get(corrente) if corrente in padri else \
                Cartella.objects.filter(pk=corrente).values_list("padre_id", flat=True).first()
    return ""


def solo_locali(catena, azienda=None):
    """Gli anelli locali della catena, o i modelli locali attivi; nessuno: NessunModello, e non parte nulla."""
    restanti = [anello for anello in catena if anello[0].provider.locale] or locali(azienda)
    if not restanti:
        from .catalogo import NessunModello
        raise NessunModello(MESSAGGIO_SENZA_LOCALE)
    return restanti


# Scrivono ricordi: un ricordo va nel contesto di ogni chat dopo, anche quelle a cui risponde un modello cloud (la
# protezione maschera i nomi, non gli importi). Togliere un ricordo invece non porta fuori niente.
SCRIVONO_RICORDI = {"ricorda", "correggi_ricordo"}


def senza_uscite(ammessi, conversazione):
    """In una chat riservata, via gli strumenti che portano testo fuori: web, sistemi esterni (MCP) e ricordi."""
    if not getattr(conversazione, "riservata", False):
        return ammessi
    return {n: s for n, s in ammessi.items() if n not in USCITE | SCRIVONO_RICORDI and not n.startswith("mcp")}
