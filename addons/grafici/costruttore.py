"""Il costruttore: un grafico o un KPI senza scrivere una query. Si sceglie la vista, la misura, il raggruppamento
(o il campo data e il periodo per un KPI), i filtri della lista, la forma; l'anteprima si aggiorna a ogni scelta e
il salvataggio lo mette in una pagina. La specifica che ne esce è la stessa che scrive l'assistente."""
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.http import QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from core.viste import filtri as filtri_lista
from core.viste import interroga
from core.viste.interroga import ErroreInterrogazione

from . import motore
from .models import Grafico
from .pagine import _controlla_posto, _metti


def _area_scelta(request, destinazione):
    """L'area di lavoro se si arriva dal «Nuovo grafico» della sua dashboard, così resta tra le scelte."""
    if not str(destinazione or "").startswith("area:"):
        return None
    return motore.area_visibile(request.user, getattr(request, "azienda", None), destinazione[5:])

TIPI = [(Grafico.BARRE, "Barre"), (Grafico.BARRE_ORIZZONTALI, "Barre orizzontali"), (Grafico.LINEE, "Linee"),
        (Grafico.AREA, "Area"), (Grafico.TORTA, "Torta"), (Grafico.KPI, "KPI")]
PERIODI = [("giorno", "Giorno"), ("settimana", "Settimana"), ("mese", "Mese"), ("anno", "Anno")]
PERIODI_PREVISIONE = [("mese", "Mese"), ("settimana", "Settimana"), ("giorno", "Giorno")]
ORIZZONTI = [("3", "3 periodi"), ("6", "6 periodi"), ("12", "12 periodi"), ("24", "24 periodi")]
MASSIMI = [("10", "Prime 10"), ("20", "Prime 20"), ("30", "Prime 30"), ("100", "Tutte (fino a 100)")]


def tipi_disponibili(request=None):
    """I tipi del costruttore: la previsione solo se il servizio c'è (per l'azienda della richiesta)."""
    return TIPI + ([(Grafico.PREVISIONE, "Previsione")] if motore.previsioni_disponibili(request) else [])


def _viste_per_app(request):
    """[(app, [(nome, etichetta)])] delle viste che l'utente può interrogare, raggruppate per app."""
    from core.registry import modules
    etichette = {a["slug"]: a["label"] for a in modules.app_visibili(request.user)}
    etichette["core"] = "Sistema"
    gruppi = {}
    for v in interroga.viste_accessibili(request):
        gruppi.setdefault(v.modulo, []).append((interroga.id_vista(v), str(v.verbose_name_plural).capitalize()))
    return sorted(((etichette.get(m, m), sorted(voci, key=lambda x: x[1])) for m, voci in gruppi.items()),
                  key=lambda x: x[0].lower())


def parametri_di(request, grafico=None):
    """Lo stato del costruttore: dalla query string se c'è qualcosa, altrimenti dal grafico che si modifica."""
    p = {k: v for k, v in request.GET.items()}
    if not p and grafico is not None:
        spec = grafico.spec
        previsione = grafico.tipo == Grafico.PREVISIONE
        p = {"vista": spec.get("vista", ""), "misura": spec.get("misura", "count"), "per": "" if previsione else spec.get("per", ""),
             "data": spec.get("data", ""), "periodo": spec.get("per", "mese") if previsione else spec.get("periodo", "mese"),
             "orizzonte": str(spec.get("orizzonte") or 3), "raggruppa": spec.get("raggruppa", ""), "primi": str(spec.get("primi") or 10), "tipo": grafico.tipo, "aggiorna_ogni": str(grafico.aggiorna_ogni),
             "massimo": str(spec.get("massimo") or 30), "ordine": spec.get("ordine", ""), "titolo": grafico.titolo,
             "obiettivo": str((grafico.opzioni or {}).get("obiettivo", "") or ""),
             "aziende": "tutte" if spec.get("aziende") == "tutte" else ",".join(str(x) for x in spec.get("aziende") or []),
             **{k: v for k, v in (spec.get("lista") or {}).items()}}
    p.setdefault("tipo", Grafico.BARRE)
    p.setdefault("misura", "count")
    p.setdefault("periodo", "mese")
    p.setdefault("massimo", "30")
    p.setdefault("orizzonte", "3")
    p.setdefault("primi", "10")
    p.setdefault("aggiorna_ogni", "0")
    return p


def obiettivo_di(p):
    """L'obiettivo (una linea sul grafico, una barra sul KPI) come numero, o None."""
    testo = str(p.get("obiettivo", "") or "").strip().replace(".", "").replace(",", ".") if "," in str(p.get("obiettivo", "")) else str(p.get("obiettivo", "") or "").strip()
    try:
        valore = float(testo)
    except ValueError:
        return None
    return valore if valore > 0 else None


def spec_di(p):
    """La specifica dal form (vuota se manca la vista)."""
    if not p.get("vista"):
        return {}
    spec = {"vista": p["vista"], "misura": p.get("misura") or "count"}
    if p.get("tipo") == Grafico.KPI:
        if p.get("data"):
            spec["data"], spec["periodo"] = p["data"], p.get("periodo") or "mese"
    elif p.get("tipo") == Grafico.PREVISIONE:
        periodo = p.get("periodo") if p.get("periodo") in dict(PERIODI_PREVISIONE) else "mese"
        orizzonte = int(p["orizzonte"]) if str(p.get("orizzonte", "")).isdigit() else 3
        spec.update(data=p.get("data", ""), per=periodo, orizzonte=max(1, min(orizzonte, 24)))
        if p.get("raggruppa"):                                   # facoltativo: una riga per gruppo (prodotto, cliente…)
            primi = int(p["primi"]) if str(p.get("primi", "")).isdigit() else 10
            spec.update(raggruppa=p["raggruppa"], primi=max(1, min(primi, 50)))
    else:
        spec["per"] = p.get("per", "")
        if p.get("massimo", "30") != "30" and p.get("massimo", "").isdigit():
            spec["massimo"] = int(p["massimo"])
        if p.get("ordine") == "valore":
            spec["ordine"] = "valore"
    lista = {k: v for k, v in p.items() if (k == "q" or k.startswith("f_")) and v != ""}
    if lista:
        spec["lista"] = lista
    if p.get("aziende") == "tutte":
        spec["aziende"] = "tutte"
    elif p.get("aziende"):
        spec["aziende"] = [int(x) for x in str(p["aziende"]).split(",") if x.strip().isdigit()]
    return spec


# Modificando un grafico il costruttore riscrive solo le chiavi della specifica che mostra; le altre restano: i filtri
# e la ricerca di Ada, i filtri scelti con «Filtra», il periodo e il confronto dei pulsanti, le prime N di Ada…
GESTITE = {"vista", "misura", "per", "data", "orizzonte", "raggruppa", "massimo", "ordine", "lista"}
DELLA_VISTA = ("filtri", "testo", "scelti")       # nomi di campo e ricerca della vista: con un'altra vista non valgono
DEI_GRAFICI = {"periodo", "primi", "confronta"}  # sui grafici pulsanti e prime N di Ada; su KPI e previsione altro
NOMI_TOLTI = {"filtri": "i filtri messi da Ada", "testo": "la ricerca", "scelti": "i filtri scelti con «Filtra»",
              "periodo": "il periodo scelto con i pulsanti", "confronta": "il confronto con l'anno prima"}


def spec_modificata(grafico, p):
    """(spec, tolti) del grafico modificato: le scelte del costruttore al posto delle chiavi che mostra, tutto il resto
    della specifica com'era. Si toglie solo ciò che non vale più, e `tolti` lo dice: con un'altra vista i filtri e la
    ricerca della vista di prima, senza un raggruppamento per data il periodo dei pulsanti (e il confronto)."""
    from core import misure
    nuova = spec_di(p)
    if not nuova:
        return {}, []
    vecchia, tipo = dict(grafico.spec or {}), p.get("tipo")
    if "aziende" in p or tipo == Grafico.PREVISIONE:      # le aziende se il form le mostra; la previsione non le ha
        gestite = GESTITE | {"aziende"}
    else:
        gestite = set(GESTITE)
    if grafico.tipo not in Grafico.INTERCAMBIABILI or tipo not in Grafico.INTERCAMBIABILI:
        gestite |= DEI_GRAFICI              # periodo del KPI e primi della previsione: li scrive il costruttore
    tolti = []
    if vecchia.get("vista") != nuova["vista"]:
        tolti += [k for k in DELLA_VISTA if vecchia.get(k)]
        gestite |= set(DELLA_VISTA)
    elif tipo not in Grafico.INTERCAMBIABILI and vecchia.get("scelti"):
        # KPI e previsione non hanno «Filtra»: i filtri scelti diventano filtri della query, i numeri restano filtrati
        vecchia = {k: v for k, v in misure._con_scelti(vecchia).items() if k != "scelti"}
    spec = {**{k: v for k, v in vecchia.items() if k not in gestite}, **nuova}
    if tipo in Grafico.INTERCAMBIABILI and spec.get("periodo") and misure.periodo_grafico(spec) is None:
        tolti += [k for k in ("periodo", "confronta") if spec.get(k)]      # il periodo vale raggruppando per una data
        spec = {k: v for k, v in spec.items() if k not in ("periodo", "confronta")}
    elif spec.get("confronta") and misure.spec_anno_prima(spec) is None:
        spec.pop("confronta")
    return spec, tolti


def _elenco(voci):
    return " e ".join([", ".join(voci[:-1]), voci[-1]] if len(voci) > 1 else voci)


def avvisi(tolti):
    """I messaggi su ciò che `spec_modificata` ha tolto, perché nessuno se ne accorga dai numeri."""
    della_vista = [NOMI_TOLTI[k] for k in tolti if k in DELLA_VISTA]
    del_periodo = [NOMI_TOLTI[k] for k in tolti if k not in DELLA_VISTA]
    risultato = []
    for voci, quando in ((della_vista, "con un'altra vista"), (del_periodo, "senza un raggruppamento per data")):
        if voci:
            uno = len(voci) == 1
            risultato.append(f"{'Tolto' if uno else 'Tolti'} perché non {'vale' if uno else 'valgono'} più {quando}: "
                             f"{_elenco(voci)}.")
    return risultato


def restano(spec):
    """Le parti della specifica che il costruttore non mostra ma conserva, a parole («la ricerca «rossi»»…)."""
    from core import misure
    voci = []
    if n := len(spec.get("filtri") or {}):
        voci.append(f"{n} filtri messi da Ada" if n > 1 else "1 filtro messo da Ada")
    if (testo := str(spec.get("testo") or "").strip()):
        voci.append(f"la ricerca «{testo}»")
    if (scelti := misure.etichetta_filtri(spec)):
        voci.append(f"i filtri scelti con «Filtra» ({scelti})")
    try:
        periodo = misure.etichetta_periodo(spec)
    except ErroreInterrogazione:
        periodo = ""
    if periodo:
        voci.append(f"il periodo {periodo}")
    if spec.get("primi") and "orizzonte" not in spec and ":" not in (spec.get("per") or ""):
        voci.append(f"solo le prime {spec['primi']} categorie, le altre in «Altro»")
    return voci


def _anteprima(request, p, vista, grafico=None):
    """Il widget dell'anteprima: un grafico finto, non salvato, calcolato con i dati di adesso (modificando un
    grafico, con la specifica che si salverebbe)."""
    spec = spec_modificata(grafico, p)[0] if grafico is not None else spec_di(p)
    tipo = p.get("tipo", Grafico.BARRE)
    pronto = bool(spec) and (tipo == Grafico.KPI or (spec.get("data") if tipo == Grafico.PREVISIONE else spec.get("per")))
    finto = Grafico(utente=request.user, titolo=p.get("titolo") or motore.descrizione(spec, vista=vista, tipo=tipo), tipo=tipo, spec=spec,
                    opzioni={"obiettivo": obiettivo_di(p)} if obiettivo_di(p) else {})
    w = {"id": "anteprima", "tipo": "salvato", "titolo": finto.titolo, "grafico": finto, "dom": "wd-anteprima", "mio": True,
         "sotto": motore.descrizione(spec, vista=vista, tipo=tipo) if spec else "", "tipi": [], "errore": "",
         "serie": {"tipo": tipo, "vuoto": True, "righe": [], "etichette": [], "valori": []}, "pronto": pronto}
    if pronto:
        try:
            w["serie"] = motore.serie_di(finto, motore.dati_di(tipo, spec, request), vista)
        except ErroreInterrogazione as e:
            w["errore"] = str(e)
    return w


def _aziende_utente(request):
    """Le aziende tra cui scegliere per il consolidato: solo se l'utente ne ha più di una."""
    from core.azienda import consentite
    tutte = list(consentite(request.user))
    return tutte if len(tutte) > 1 else []


def _contesto(request, grafico=None):
    p = parametri_di(request, grafico)
    vista = motore.vista_di({"vista": p.get("vista", "")}, request) if p.get("vista") else None
    opzioni = interroga.opzioni_vista(vista) if vista else {"misure": [("count", "Numero di record")], "raggruppamenti": [], "date": []}
    if vista and p.get("tipo") not in (Grafico.KPI, Grafico.PREVISIONE) and not p.get("per") and opzioni["raggruppamenti"]:
        p["per"] = opzioni["raggruppamenti"][0][0]
    if vista and p.get("tipo") in (Grafico.KPI, Grafico.PREVISIONE) and not p.get("data") and opzioni["date"]:
        p["data"] = opzioni["date"][0][0]
    if p.get("tipo") == Grafico.PREVISIONE and p.get("periodo") not in dict(PERIODI_PREVISIONE):
        p["periodo"] = "mese"
    # per la previsione si raggruppa per un campo, non per un periodo di una data («creato:mese»)
    raggruppi = [(v, e) for v, e in opzioni["raggruppamenti"] if ":" not in v]
    if p.get("raggruppa") not in dict(raggruppi):
        p["raggruppa"] = ""
    if p.get("misura") not in dict(opzioni["misure"]):
        p["misura"] = "count"
    if not request.GET:                                      # modifica di un grafico: i filtri della lista leggono f_* da GET
        request.GET = QueryDict(urlencode({k: v for k, v in p.items() if k == "q" or k.startswith("f_")}))
    w = _anteprima(request, p, vista, grafico)
    return {"p": p, "vista": vista, "viste": _viste_per_app(request), "opzioni": opzioni, "tipi": tipi_disponibili(request),
            "periodi": PERIODI, "periodi_previsione": PERIODI_PREVISIONE, "raggruppi_previsione": raggruppi, "orizzonti": ORIZZONTI, "massimi": MASSIMI,
            "aggiornamenti": motore.AGGIORNAMENTI, "filtri": filtri_lista.specifiche(vista, request) if vista else [],
            "w": w, "restano": restano(w["grafico"].spec) if grafico is not None else [],
            "destinazioni": motore.destinazioni(request, p.get("vista", ""), area=_area_scelta(request, p.get("destinazione", ""))),
            "grafico": grafico, "ai": motore._ai_disponibile(),
            "aziende_utente": _aziende_utente(request),
            "scheda_attiva": ""}


def _salva(request, grafico=None):
    """Il grafico salvato (nuovo o modificato), o None con il messaggio d'errore. Modificando un grafico la specifica
    tiene ciò che il costruttore non mostra; ciò che non vale più con le scelte nuove si toglie (`tolti`)."""
    p = {k: v for k, v in request.POST.items() if k != "csrfmiddlewaretoken"}
    tipo = p.get("tipo", Grafico.BARRE)
    if tipo not in dict(tipi_disponibili(request)):
        tipo = Grafico.BARRE
    p["tipo"] = tipo
    if grafico is None:                                  # un grafico nuovo va nella «Pagina» scelta: se si può
        _controlla_posto(request, p.get("destinazione"))
    spec, tolti = spec_modificata(grafico, p) if grafico is not None else (spec_di(p), [])
    vista = motore.vista_di(spec, request) if spec else None
    if vista is None:
        messages.error(request, "Scegli una vista che puoi consultare.")
        return None
    try:
        dati = motore.dati_di(tipo, spec, request)
    except ErroreInterrogazione as e:
        messages.error(request, f"Il grafico non si può calcolare: {e}")
        return None
    titolo = (p.get("titolo") or "").strip()[:200] or motore.descrizione(spec, vista=vista, tipo=tipo)[:200]
    if grafico is None:
        grafico = Grafico(utente=request.user, origine=Grafico.COSTRUTTORE)
    grafico.titolo, grafico.tipo, grafico.spec, grafico.dati, grafico.aggiornato = titolo, tipo, spec, dati, timezone.now()
    grafico.azienda_dati = getattr(request, "azienda", None)          # i dati appena calcolati sono di quest'azienda
    if str(p.get("aggiorna_ogni", "")).isdigit():
        grafico.aggiorna_ogni = min(int(p["aggiorna_ogni"]), Grafico.MAX_ORE)
    obiettivo = obiettivo_di(p)
    grafico.opzioni = {**{k: v for k, v in (grafico.opzioni or {}).items() if k != "obiettivo"}, **({"obiettivo": obiettivo} if obiettivo else {})}
    nuovo = grafico.pk is None
    grafico.save()
    grafico.dove, grafico.url_dove = _metti(request, grafico, p.get("destinazione"), p.get("titolo_nuova")) if nuovo else (None, None)
    grafico.tolti = tolti
    return grafico


@login_required
@permission_required("grafici.add_grafico")
def costruttore(request, pk=None):
    grafico = get_object_or_404(Grafico, pk=pk, utente=request.user) if pk else None
    if grafico is not None and not grafico.modificabile:          # un costruttore vuoto perderebbe la query
        messages.info(request, "La query di questo grafico non si apre nel costruttore: è una misura aziendale o "
                               "una tabella salvata dalla chat. Tipo, periodo e filtri, dove ci sono, si cambiano "
                               "dalla card.")
        return redirect("grafici:grafico", pk=grafico.pk)
    if grafico is not None and not motore.query_modificabile(grafico, request):   # previsione senza il servizio
        messages.info(request, "La query di questa previsione si riapre nel costruttore solo con il servizio di "
                               "previsione.")
        return redirect("grafici:grafico", pk=grafico.pk)
    if request.method == "POST":
        salvato = _salva(request, grafico)
        if salvato is not None:
            messages.success(request, f"Grafico «{salvato.titolo}» aggiornato." if grafico else
                             f"Grafico «{salvato.titolo}» salvato" + (f" in «{salvato.dove}»." if salvato.dove else " in libreria."))
            for avviso in avvisi(salvato.tolti):
                messages.warning(request, avviso)
            return redirect(salvato.url_dove) if salvato.url_dove else redirect("grafici:grafico", pk=salvato.pk)
        request.GET = request.POST                       # il form si ripresenta com'era, con l'errore
    return render(request, "grafici/costruttore.html", _contesto(request, grafico))
