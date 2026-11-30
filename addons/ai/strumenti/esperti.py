"""Sotto-agenti: l'assistente principale chiede a un esperto (un altro assistente, con istruzioni, strumenti e
modello propri). Un livello solo; l'esperto lavora in sola lettura in una conversazione interna."""
import threading

from .registro import ErroreStrumento, Strumento, registra


_SOMMA = threading.Lock()                               # la somma del costo degli esperti, al sicuro


def _esperti(utente):
    from ..models import Assistente
    return [a for a in Assistente.objects.filter(attivo=True).order_by("nome") if a.ammesso(utente)]


def elenco_esperti(contesto):
    esperti = _esperti(contesto.utente)
    if not esperti:
        return "Nessun esperto disponibile."
    return [{"esperto": a.nome, "app": a.app or "tutte", "descrizione": a.descrizione} for a in esperti]


def chiedi_esperto(contesto, esperto, domanda):
    from .. import motore
    from ..models import Conversazione, Turno
    if getattr(contesto.turno, "compito", "") == "esperto":
        raise ErroreStrumento("Un esperto non può consultare altri esperti.")
    scelto = next((a for a in _esperti(contesto.utente) if a.nome.lower() == (esperto or "").strip().lower()), None)
    if scelto is None:
        nomi = ", ".join(a.nome for a in _esperti(contesto.utente)) or "nessuno"
        raise ErroreStrumento(f"Esperto «{esperto}» inesistente o non disponibile. Esperti: {nomi}.")
    if not (domanda or "").strip():
        raise ErroreStrumento("Scrivi la domanda per l'esperto, completa di tutto il contesto che gli serve.")
    # il budget della risposta che lo chiede, quello che resta: prima ogni esperto aveva il suo, e partivano insieme
    from decimal import Decimal

    from ..motore import turni
    padre = contesto.turno
    rimasto = (turni.costo_massimo_di(padre) - Decimal(str(getattr(padre, "costo", 0) or 0))
               - Decimal(str(contesto.extra.get("costo_esperti", 0))))
    if rimasto <= 0:
        raise ErroreStrumento("La spesa massima per questa risposta è finita: niente altri esperti. Rispondi con ciò che hai.")
    chiamante = contesto.conversazione                   # l'esperto eredita la riservatezza e la riporta indietro
    interna = Conversazione.objects.create(utente=contesto.utente, ambito=scelto.app, assistente=scelto, nascosta=True,
                                           titolo=f"Esperto: {scelto.nome}"[:120], titolo_generato=True,
                                           riservata=getattr(chiamante, "riservata", False),
                                           riservata_motivo=getattr(chiamante, "riservata_motivo", ""))
    # il web solo se l'utente l'ha scelto per questo messaggio, come per l'assistente che lo consulta: senza, il
    # turno dell'esperto nasceva con il web acceso e bastava passargli un indirizzo nella domanda
    turno = motore.avvia(interna, domanda, contesto.utente, contesto.azienda, compito="esperto", sincrono=True, costo_massimo=rimasto,
                         web=bool(getattr(contesto.turno, "web", False)),
                         nota="Ti consulta l'assistente principale, non l'utente: rispondi in modo completo e conciso "
                              "con i dati trovati e i loro link. Non puoi modificare dati.")
    turno.refresh_from_db()
    interna.refresh_from_db()
    with _SOMMA:                                         # il costo dell'esperto conta nella risposta che l'ha chiesto
        contesto.extra["costo_esperti"] = contesto.extra.get("costo_esperti", 0) + turno.costo
    if interna.riservata:
        from .. import riservatezza
        riservatezza.segna(chiamante, interna.riservata_motivo)
    if turno.stato != Turno.COMPLETATO:
        raise ErroreStrumento(f"L'esperto non ha risposto ({turno.get_stato_display().lower()}): {turno.errore[:300]}")
    return {"esperto": scelto.nome, "risposta": turno.testo}


def _ci_sono_esperti():
    from ..models import Assistente
    return Assistente.objects.filter(attivo=True).exists()


registra(Strumento(
    "elenco_esperti", "Gli esperti (assistenti specializzati, per esempio per un'app) che si possono consultare con "
                      "chiedi_esperto, con a cosa servono.", {"type": "object", "properties": {}, "required": []},
    elenco_esperti, disponibile=_ci_sono_esperti))
registra(Strumento(
    "chiedi_esperto", "Passa una domanda a un esperto e restituisce la sua risposta: l'esperto ha istruzioni, strumenti e "
                      "modello propri e lavora in sola lettura. Scrivi una domanda completa e autosufficiente. Gli "
                      "esperti rispondono uno alla volta e dividono la spesa massima della risposta: chiedi solo a "
                      "quelli che servono.",
    {"type": "object", "properties": {"esperto": {"type": "string", "description": "nome come in elenco_esperti"},
                                      "domanda": {"type": "string"}},
     "required": ["esperto", "domanda"]}, chiedi_esperto, timeout=300, disponibile=_ci_sono_esperti, concorrente=False))
