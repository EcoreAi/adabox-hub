"""Le scelte dei campi collegati nei form delle ModelView (righe comprese): solo ciò che chi compila vede.

- verso un modello per azienda (con il campo `azienda`): i record dell'azienda corrente e, se l'azienda è facoltativa,
  quelli comuni senza azienda (es. uno sportello di Discuss che non addebita i costi a un'azienda);
- verso un modello con una sua ModelView: i record che quella vista mostra a chi compila (get_queryset, con le regole
  di visibilità del modulo e dei ruoli), come nella sua lista. Vale anche per chi la lista non la apre (manca il
  permesso di vista): la scelta serve al suo lavoro (il cliente di una spesa da rifatturare), ma tra i record che le
  regole gli lasciano vedere, mai tra quelli che nasconderebbero (i rilasci dei progetti di cui non è membro);
- verso gli utenti: quelli attivi, non esterni, che lavorano nell'azienda corrente;
- verso un modello con SCELTA_SOLO_ATTIVI: i record attivi.

Il valore che il record ha già resta sempre tra le scelte, anche se è di un'altra azienda: un record che punta a qualcosa
che chi lo modifica non vede, o non vede più, si salva ancora. Il valore proposto da un indirizzo (?cliente=…) per un record
nuovo invece no: non deve mostrare il nome di un record che chi compila non vede.

I limiti si calcolano una volta quando si costruisce la classe del form (get_form_class, formsets) e diventano una
sottoquery: le righe di un documento non rifanno il conto a ogni riga."""
from django.contrib.auth import get_user_model
from django.db.models import Q


def utenti_azienda(azienda):
    """Gli utenti che si possono scegliere in un'azienda: attivi, non esterni (i clienti del portale), con l'accesso a
    quell'azienda. Senza azienda, tutti gli utenti attivi non esterni."""
    qs = get_user_model()._default_manager.filter(is_active=True).exclude(profilo__esterno=True)
    return qs.filter(profilo__aziende=azienda) if azienda is not None else qs


def _campo_azienda(modello):
    return next((f for f in modello._meta.get_fields() if f.name == "azienda" and f.is_relation), None)


class Limiti:
    """I limiti per chi guarda, per modello collegato: {modello: queryset dei pk ammessi o None (nessun limite in
    più)}. Senza richiesta (form costruiti da codice) non si limita nulla oltre l'azienda."""

    def __init__(self, request=None, vista=None):
        self.request, self.vista, self._cache = request, vista, {}

    def __call__(self, modello):
        if self.request is None:
            return None
        if modello not in self._cache:
            self._cache[modello] = self._calcola(modello)
        return self._cache[modello]

    def _calcola(self, modello):
        request = self.request
        if modello is get_user_model():
            if getattr(self.vista, "tra_aziende", False):         # pagine dell'istanza: tutte le aziende di proposito
                return None
            return utenti_azienda(getattr(request, "azienda", None)).values("pk")
        from .registry import per_modello
        vista = per_modello(modello)
        if vista is None or getattr(request, "user", None) is None:
            return None
        return vista.get_queryset(request).values("pk")


def _gia(form, nome, campo):
    """I valori che il record ha già nel campo (solo per un record salvato: non quelli proposti da un indirizzo)."""
    if getattr(getattr(form, "instance", None), "pk", None) is None:
        return []
    valore = form.initial.get(nome)
    valori = valore if isinstance(valore, (list, tuple, set)) else [valore]
    chiave = getattr(campo, "to_field_name", None)
    return [getattr(v, chiave or "pk", v) if hasattr(v, "_meta") else v for v in valori if v not in (None, "")]


def _solo_attivi(form, nome, campo):
    """Un modello con SCELTA_SOLO_ATTIVI = "attivo" (il nome del suo campo booleano) si sceglie solo se attivo; il valore
    che il record ha già resta tra le scelte, così un record vecchio si salva ancora."""
    attivo = getattr(campo.queryset.model, "SCELTA_SOLO_ATTIVI", None)
    if not attivo:
        return
    valore = form.initial.get(nome)
    valori = valore if isinstance(valore, (list, tuple, set)) else [valore]
    gia = [getattr(v, "pk", v) for v in valori if v not in (None, "")]
    campo.queryset = campo.queryset.filter(Q(**{attivo: True}) | Q(pk__in=gia))


def applica(form, azienda_id, limiti):
    """Restringe le scelte di tutti i campi con un queryset del form già costruito."""
    for nome, campo in form.fields.items():
        queryset = getattr(campo, "queryset", None)
        if queryset is None:
            continue
        modello = queryset.model
        gia = Q(**{f"{getattr(campo, 'to_field_name', None) or 'pk'}__in": _gia(form, nome, campo)})
        if (azienda := _campo_azienda(modello)) is not None:
            filtro = gia | Q(azienda_id=azienda_id) if azienda_id is not None else gia
            if getattr(azienda, "null", False):                    # i record comuni, senza azienda
                filtro |= Q(azienda__isnull=True)
            campo.queryset = queryset.filter(filtro)
        ammessi = limiti(modello)
        if ammessi is not None:
            campo.queryset = campo.queryset.filter(Q(pk__in=ammessi) | gia)
        _solo_attivi(form, nome, campo)


def limita(base, request=None, vista=None, azienda_id=None):
    """Sottoclasse del form `base` con le scelte limitate (vedi sopra). L'azienda è quella della richiesta, o
    `azienda_id` per i form costruiti senza richiesta."""
    if request is not None:
        azienda_id = getattr(getattr(request, "azienda", None), "pk", None)
    limiti = Limiti(request, vista)

    def __init__(self, *args, **kwargs):
        base.__init__(self, *args, **kwargs)
        applica(self, azienda_id, limiti)

    classe = type(base)(base.__name__, (base,), {"__init__": __init__, "__module__": base.__module__})
    # la sottoclasse di un ModelForm rifà i campi dal modello: si tengono quelli di `base`, con i widget e gli aiuti
    # che il modulo ha cambiato dopo averla creata (es. la fotocamera per la ricevuta nelle righe di una nota spese)
    classe.base_fields = base.base_fields
    return classe
