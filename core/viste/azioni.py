import copy

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, HttpResponse, QueryDict
from django.shortcuts import redirect, render

from .lista import VistaBase, parziale, urls_di

CAMPO_TESTO = "testo"             # il campo del testo chiesto da un bottone con `chiede_testo`
MASSIMO_TESTO = 1000


class NonRiuscito(Exception):
    """Un bottone o un'azione che non fa l'operazione: `raise NonRiuscito("La fattura non ha righe.")`. La pagina
    mostra il motivo in rosso e torna alla scheda (o alla lista), la API risponde 400 con il motivo, Ada riceve un
    errore dello strumento (la proposta è «Non riuscita»). Un ValidationError sollevato dal bottone o dall'azione vale
    lo stesso (kernel 1.27). Va sollevato prima di scrivere, o dentro una transazione del modulo: il kernel non ne
    apre una intorno al bottone, che può chiamare la rete o accodare lavori che girano subito."""


def motivo(errore):
    """Il testo di un NonRiuscito o di un ValidationError."""
    if isinstance(errore, ValidationError):
        return " ".join(str(m) for m in errore.messages)
    return str(errore)


def esegui(metodo, request, *argomenti):
    """Chiama un bottone `(request, obj)` o un'azione `(request, queryset)`. Se non riesce (NonRiuscito o
    ValidationError) arriva un NonRiuscito con il motivo. Per la pagina, la API e Ada."""
    try:
        return metodo(request, *argomenti)
    except ValidationError as e:
        raise NonRiuscito(motivo(e)) from e


def chiede_testo(metodo):
    """L'etichetta del testo che il bottone chiede prima di partire (attributo `chiede_testo` del metodo), o ""."""
    return str(getattr(metodo, "chiede_testo", "") or "")


def chiede_conferma(metodo):
    """La frase che il bottone mostra prima di partire (attributo `chiede_conferma` del metodo), o "": la finestra ha
    solo la frase, «Annulla» e il bottone, senza un campo da scrivere. Dalla API e da Ada il bottone parte come uno
    senza testo (Ada lo propone e aspetta comunque la conferma di chi scrive)."""
    return str(getattr(metodo, "chiede_conferma", "") or "")


def apre_finestra(metodo):
    """Il bottone apre la finestra del kernel prima di partire: chiede un testo o una conferma."""
    return bool(chiede_testo(metodo) or chiede_conferma(metodo))


def testo(request):
    """Il testo scritto per un bottone con `chiede_testo` (vuoto se non scritto): dalla pagina, dalla API e da Ada."""
    return (request.POST.get(CAMPO_TESTO) or "").strip()[:MASSIMO_TESTO]


def con_testo(request, valore):
    """La richiesta con il testo del bottone, per chi lo preme senza la pagina (API, Ada): una copia, così il testo
    non resta sulla richiesta di partenza."""
    copia = copy.copy(request)
    dati = QueryDict(mutable=True)
    if valore:
        dati[CAMPO_TESTO] = str(valore)[:MASSIMO_TESTO]
    copia.POST = dati
    return copia


def da_completare(testo, *args, **kwargs):
    """Per un bottone che non fa l'operazione ma porta alla pagina dove si completa (es. il rimborso, con il conto o la
    cassa): `redirect(*args, **kwargs)` per il browser; Ada e la API non dicono «Fatto», ma `testo` con l'indirizzo."""
    risposta = redirect(*args, **kwargs)
    risposta.da_completare = testo
    return risposta


def _esito(request, metodo, argomento, url):
    try:
        risultato = esegui(metodo, request, argomento)
    except NonRiuscito as e:
        messages.error(request, str(e))
        return redirect(url)
    if isinstance(risultato, HttpResponse):
        return risultato
    if risultato:
        messages.success(request, str(risultato))
    return redirect(url)


class AzioneView(VistaBase):
    """Azione di massa: POST con i pk selezionati."""
    http_method_names = ["post"]

    def post(self, request, nome):
        vista = self.vista
        if nome not in vista.actions:
            raise Http404
        metodo = getattr(vista, nome)
        if not vista.permesso_metodo(request, metodo):
            raise PermissionDenied
        pks = [p for p in request.POST.getlist("pk") if p.isdigit()]
        if not pks:
            messages.warning(request, "Nessuna riga selezionata.")
            return redirect(vista.url("lista"))
        return _esito(request, metodo, vista.get_queryset(request).filter(pk__in=pks), vista.url("lista"))


class BottoneView(VistaBase):
    """Bottone nella testata del dettaglio: POST su un oggetto. Un bottone con `chiede_testo` o `chiede_conferma`
    risponde anche a GET con la finestra (o la pagina) che chiede il testo o la conferma; poi arriva il POST."""
    http_method_names = ["get", "post"]

    def _bottone(self, request, pk, nome):
        vista = self.vista
        if nome not in vista.buttons:
            raise Http404
        obj = vista.get_object(request, pk)
        metodo = getattr(vista, nome)
        if not vista.permesso_metodo(request, metodo):
            raise PermissionDenied
        if nome not in {n for n, _ in vista.get_buttons(request, obj)}:      # stato del record e persona: come la API e Ada
            raise PermissionDenied
        return vista, obj, metodo

    def get(self, request, pk, nome):
        vista, obj, metodo = self._bottone(request, pk, nome)
        if not apre_finestra(metodo):
            return redirect(vista.url("dettaglio", pk=obj.pk))
        ctx = {"vista": vista, "urls": urls_di(vista), "obj": obj, "etichetta": vista.etichetta_metodo(nome),
               "chiede": chiede_testo(metodo), "conferma": chiede_conferma(metodo), "campo": CAMPO_TESTO,
               "massimo": MASSIMO_TESTO,
               "url_bottone": vista.url("bottone", pk=obj.pk, nome=nome), "url_annulla": vista.url("dettaglio", pk=obj.pk)}
        return render(request, "core/vista/_testo_bottone.html" if parziale(request) else "core/vista/testo_bottone.html",
                      ctx)

    def post(self, request, pk, nome):
        vista, obj, metodo = self._bottone(request, pk, nome)
        return _esito(request, metodo, obj, vista.url("dettaglio", pk=obj.pk))
