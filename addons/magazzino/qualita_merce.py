"""Controlli qualità della merce: al ricevimento la merce dei prodotti con un punto di controllo va in quarantena e
nasce il controllo da fare; superato, la merce passa in giacenza; respinto, resta in quarantena e si apre la non
conformità verso il fornitore, che si chiude rendendo la merce, scartandola o accettandola comunque. Prima della
spedizione i controlli obbligatori devono essere superati."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import (Consegna, ControlloQualita, Movimento, NonConformita, PuntoControllo, RigaConsegna, Ubicazione, giacenza)


def punti(azienda, fase, prodotto):
    return [p for p in PuntoControllo.objects.filter(azienda=azienda, fase=fase, attivo=True) if p.vale_per(prodotto)]


def ubicazione_quarantena(magazzino):
    u = Ubicazione.objects.filter(magazzino=magazzino, quarantena=True, attiva=True).first()
    if u is None:
        u = Ubicazione.objects.create(azienda=magazzino.azienda, magazzino=magazzino, codice="QUARANTENA", nome="Merce da controllare",
                                      quarantena=True)
    return u


def dopo_il_ricevimento(ricevimento):
    """Sposta in quarantena i carichi dei prodotti con controlli al ricevimento e crea i controlli da fare."""
    from django.contrib.contenttypes.models import ContentType

    from .models import Ricevimento
    ct = ContentType.objects.get_for_model(Ricevimento)
    creati = []
    for m in Movimento.objects.filter(content_type=ct, object_id=ricevimento.pk, quantita__gt=0).select_related("prodotto"):
        da_fare = punti(ricevimento.azienda, PuntoControllo.RICEVIMENTO, m.prodotto)
        if not da_fare:
            continue
        q = ubicazione_quarantena(ricevimento.magazzino)
        Movimento.objects.filter(pk=m.pk).update(ubicazione=q)
        for p in da_fare:
            creati.append(ControlloQualita.objects.create(azienda=ricevimento.azienda, punto=p, prodotto=m.prodotto, quantita=m.quantita,
                                                          lotto=m.lotto, ricevimento=ricevimento))
    return creati


@transaction.atomic
def registra(controllo, esito, utente=None, nota=""):
    if controllo.esito != ControlloQualita.DA_FARE:
        raise ValidationError("Il controllo è già registrato.")
    if esito not in (ControlloQualita.SUPERATO, ControlloQualita.RESPINTO):
        raise ValidationError("Esito non valido.")
    if esito == ControlloQualita.RESPINTO and not nota.strip():
        raise ValidationError("Scrivi che cosa non va.")
    controllo.esito, controllo.nota, controllo.controllato_da, controllo.controllato_il = esito, nota, utente, timezone.now()
    controllo.save(update_fields=["esito", "nota", "controllato_da", "controllato_il"])
    if controllo.ricevimento_id:
        r = controllo.ricevimento
        if esito == ControlloQualita.RESPINTO:
            NonConformita.objects.create(azienda=controllo.azienda, controllo=controllo, fornitore=r.fornitore, prodotto=controllo.prodotto,
                                         quantita=controllo.quantita, descrizione=nota)
        elif not ControlloQualita.objects.filter(ricevimento=r, prodotto=controllo.prodotto).exclude(esito=ControlloQualita.SUPERATO).exists():
            _libera(controllo, utente)                           # tutti i controlli del prodotto superati: in giacenza
    return controllo


def _libera(controllo, utente):
    from . import operazioni
    r = controllo.ricevimento
    q = ubicazione_quarantena(r.magazzino)
    operazioni.trasferisci(controllo.prodotto, controllo.quantita, r.magazzino, r.magazzino, q, Ubicazione.predefinita_di(r.magazzino),
                           utente, f"Controllo superato: {controllo.punto}", controllo.lotto)


def mancanti_per_spedire(consegna):
    """I controlli prima della spedizione non superati per i prodotti della consegna: per ogni punto e prodotto conta
    l'ultimo (un respinto si rifà con un controllo nuovo). Crea quelli che mancano: chi spedisce dentro una transazione
    la chiama prima, fuori, così i controlli restano anche se la spedizione si ferma."""
    mancano = []
    for riga in consegna.righe.select_related("prodotto", "ubicazione"):
        if riga.ubicazione_id and riga.ubicazione.quarantena:
            continue                          # merce respinta che torna al fornitore (solo i resi escono da lì): niente collaudo
        for p in punti(consegna.azienda, PuntoControllo.CONSEGNA, riga.prodotto):
            c = (ControlloQualita.objects.filter(azienda=consegna.azienda, punto=p, prodotto=riga.prodotto, consegna=consegna)
                 .order_by("-pk").first())
            if c is None:
                c = ControlloQualita.objects.create(azienda=consegna.azienda, punto=p, prodotto=riga.prodotto, consegna=consegna,
                                                    quantita=riga.quantita)
            if c.esito != ControlloQualita.SUPERATO:
                mancano.append(c)
    return mancano


def errore_per_spedire(mancano):
    """Il messaggio per i controlli che fermano la spedizione: da fare, o respinti (da rifare)."""
    respinti = [c for c in mancano if c.esito == ControlloQualita.RESPINTO]
    da_fare = [c for c in mancano if c.esito != ControlloQualita.RESPINTO]
    parti = []
    if da_fare:
        parti.append("Prima della spedizione mancano i controlli qualità: " + ", ".join(f"{c.punto} su {c.prodotto}" for c in da_fare)
                     + ".")
    if respinti:
        parti.append("Controlli respinti: " + ", ".join(f"{c.punto} su {c.prodotto}" for c in respinti)
                     + ". Sistemata la merce, nella scheda del controllo premi «Rifai il controllo».")
    return " ".join(parti)


def rifai(controllo):
    """Un controllo prima della spedizione respinto si rifà: nasce un controllo nuovo da fare, il respinto resta."""
    if not controllo.consegna_id or controllo.esito != ControlloQualita.RESPINTO:
        raise ValidationError("Si rifà solo un controllo prima della spedizione respinto.")
    if ControlloQualita.objects.filter(consegna=controllo.consegna, punto=controllo.punto, prodotto=controllo.prodotto,
                                       pk__gt=controllo.pk).exists():
        raise ValidationError("Il controllo è già stato rifatto.")
    return ControlloQualita.objects.create(azienda=controllo.azienda, punto=controllo.punto, prodotto=controllo.prodotto,
                                           consegna=controllo.consegna, quantita=controllo.quantita, lotto=controllo.lotto)


# ---------- la merce delle non conformità

def _da_chiudere(nc):
    """(non conformità riletta e bloccata, magazzino, ubicazione di quarantena, lotto): solo se è aperta e la sua merce è
    ancora tutta in quarantena, così un'azione non si fa due volte né tocca la merce buona."""
    nc = NonConformita.objects.select_for_update(of=("self",)).select_related("controllo__ricevimento", "controllo__lotto", "prodotto").get(pk=nc.pk)
    if nc.stato != NonConformita.APERTA:
        raise ValidationError("La non conformità è già chiusa.")
    controllo = nc.controllo
    if not controllo.ricevimento_id:
        raise ValidationError("La merce di questa non conformità non è passata dalla quarantena.")
    if nc.quantita <= 0:
        raise ValidationError("La quantità della non conformità deve essere positiva.")
    magazzino = controllo.ricevimento.magazzino
    q = ubicazione_quarantena(magazzino)
    ci_sono = giacenza(nc.prodotto, magazzino, q, controllo.lotto)
    if ci_sono < nc.quantita:
        lotto = f" del lotto {controllo.lotto.codice}" if controllo.lotto else ""
        raise ValidationError(f"In quarantena ci sono {ci_sono:g} {nc.prodotto}{lotto}, la non conformità ne dice {nc.quantita:g}: "
                              "correggi la quantità con «Modifica», o chiudi la non conformità a mano se la merce non c'è più.")
    return nc, magazzino, q, controllo.lotto


def _chiudi(nc, come):
    nc.stato = NonConformita.CHIUSA
    nc.soluzione = "\n".join(t for t in (nc.soluzione.strip(), come) if t)
    nc.save(update_fields=["stato", "soluzione", "consegna_reso"])


@transaction.atomic
def rendi(nc, utente=None):
    """Il documento di reso al fornitore con la merce respinta: preleva dalla quarantena, e con l'ordine d'acquisto come
    origine il riscontro dell'ordine conta la merce resa. Si spedisce dalla sua scheda, come ogni consegna."""
    nc, magazzino, q, lotto = _da_chiudere(nc)
    r = nc.controllo.ricevimento
    fornitore = nc.fornitore or r.fornitore
    reso = Consegna.objects.create(
        azienda=nc.azienda, magazzino=magazzino, cliente=fornitore, causale_trasporto="reso",
        riferimento=f"Reso {r.riferimento}"[:60] if r.riferimento else "Reso merce non conforme",
        note=f"Merce respinta al controllo «{nc.controllo.punto}»: {nc.descrizione}",
        origine_tipo=r.origine_tipo, origine_id=r.origine_id)
    RigaConsegna.objects.create(consegna=reso, prodotto=nc.prodotto, quantita=nc.quantita, ubicazione=q,
                                lotti=f"{lotto.codice}:{nc.quantita:g}" if lotto else "")
    nc.consegna_reso = reso
    _chiudi(nc, f"Resa al fornitore con il documento di reso del {reso.data:%d/%m/%Y}.")
    return reso


@transaction.atomic
def scarta(nc, utente=None):
    """La merce respinta si butta: esce dalla quarantena con uno scarico."""
    from django.contrib.contenttypes.models import ContentType
    nc, magazzino, q, lotto = _da_chiudere(nc)
    Movimento.objects.create(azienda=nc.azienda, prodotto=nc.prodotto, magazzino=magazzino, ubicazione=q, lotto=lotto,
                             quantita=-nc.quantita, tipo=Movimento.SCARICO, utente=utente, causale=f"Scartata: {nc}"[:200],
                             content_type=ContentType.objects.get_for_model(NonConformita), object_id=nc.pk)
    _chiudi(nc, "Merce scartata: scaricata dalla quarantena.")
    return nc


@transaction.atomic
def accetta(nc, utente=None):
    """La merce respinta si tiene lo stesso (es. con uno sconto del fornitore): passa in giacenza come con «Superato»."""
    from . import operazioni
    nc, magazzino, q, lotto = _da_chiudere(nc)
    operazioni.trasferisci(nc.prodotto, nc.quantita, magazzino, magazzino, q, Ubicazione.predefinita_di(magazzino), utente,
                           f"Accettata comunque: {nc}", lotto)
    _chiudi(nc, "Merce accettata comunque: passata dalla quarantena in giacenza.")
    return nc
