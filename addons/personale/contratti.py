"""I contratti di lavoro: quello in vigore porta orario, ferie e permessi sul dipendente (su cui contano saldi e
presenze), le scadenze vicine si segnalano.

Il giro della notte porta sulla scheda i contratti cominciati da dopo il giro precedente (così un giorno in cui non è
girato si recupera) e avvisa l'ufficio del personale dei contratti finiti senza un contratto dopo: la scheda in quel
caso non cambia, perché solo l'ufficio sa se la persona ha lasciato l'azienda o se manca il rinnovo."""
import datetime

from django.db.models import Q
from django.utils import timezone

from .models import ContrattoLavoro, Dipendente

CAMPI = {"ore_settimanali": "ore_settimanali", "giorni_ferie_annui": "giorni_ferie_annui", "ore_permesso_annue": "ore_permesso_annue",
         "tipo": "tipo_contratto"}
GIORNI_AVVISO = 30
GIORNI_RECUPERO = 31          # senza un giro precedente registrato, quanti giorni indietro guarda il giro
GIRO = "personale.contratti.giro"
FINITO = "Il contratto è finito"


def in_vigore(dipendente, data=None):
    data = data or timezone.localdate()
    return (ContrattoLavoro.objects.filter(dipendente=dipendente, dal__lte=data).filter(Q(al__isnull=True) | Q(al__gte=data))
            .order_by("-dal").first())


def allinea(dipendente, data=None, contratto=None):
    """Copia sul dipendente i dati del contratto in vigore (o di `contratto`). Restituisce True se qualcosa è
    cambiato."""
    c = contratto or in_vigore(dipendente, data)
    if c is None:
        return False
    cambi = {d: getattr(c, s) for s, d in CAMPI.items() if getattr(dipendente, d) != getattr(c, s)}
    if not cambi:
        return False
    Dipendente.objects.filter(pk=dipendente.pk).update(**cambi)
    for k, v in cambi.items():
        setattr(dipendente, k, v)
    return True


def contratto_salvato(sender, instance, **kwargs):
    allinea(instance.dipendente)


def contratto_eliminato(sender, instance, origin=None, **kwargs):
    """Eliminato un contratto, la scheda torna al contratto in vigore. Se era quello in vigore e non ce n'è un altro,
    torna al contratto precedente; senza nemmeno quello la scheda resta com'è. Nei messaggi della scheda resta chi
    l'ha eliminato e che cosa è successo."""
    from core import chatter, registro

    from .avvisi import eliminato_da_solo
    if not eliminato_da_solo(instance, origin):
        return
    dipendente = Dipendente.objects.filter(pk=instance.dipendente_id).first()
    if dipendente is None:
        return
    oggi = timezone.localdate()
    if in_vigore(dipendente, oggi) is not None:
        allinea(dipendente, oggi)
        return
    if instance.dal > oggi or (instance.al is not None and instance.al < oggi):
        return                                       # futuro o già finito: la scheda non l'aveva
    precedente = ContrattoLavoro.objects.filter(dipendente=dipendente, dal__lt=instance.dal).order_by("-dal").first()
    if precedente is not None:
        allinea(dipendente, contratto=precedente)
        esito = f"tipo, orario, ferie e permessi tornano quelli del contratto precedente ({precedente})."
    else:
        esito = "non ci sono altri contratti e la scheda resta con tipo, orario, ferie e permessi di prima: controllali."
    chatter.scrivi(dipendente, registro.utente_corrente(), f"Eliminato il contratto in vigore ({instance}): {esito}",
                   tipo="sistema")


def _ultimo_giro():
    """Il giorno dell'ultimo giro finito bene, dai lavori del kernel; None se non c'è."""
    from core.models import Lavoro
    finito = (Lavoro.objects.filter(funzione=GIRO, stato=Lavoro.FATTO).order_by("-finito")
              .values_list("finito", flat=True).first())
    return timezone.localdate(finito) if finito else None


def giro():
    """Ogni notte: i contratti cominciati da dopo il giro precedente (oggi, e i giorni in cui il giro non è girato)
    diventano quelli del dipendente; i contratti finiti nel frattempo senza un contratto dopo si segnalano."""
    oggi = timezone.localdate()
    ultimo = _ultimo_giro()
    inizio = min(oggi, ultimo + datetime.timedelta(days=1)) if ultimo else oggi - datetime.timedelta(days=GIORNI_RECUPERO)
    n = 0
    for d in Dipendente.objects.filter(contratti__dal__range=(inizio, oggi)).distinct():
        c = in_vigore(d, oggi)
        if c is not None and c.dal >= inizio:
            n += allinea(d, oggi, contratto=c)
    for c in ContrattoLavoro.objects.filter(al__gte=inizio - datetime.timedelta(days=1), al__lt=oggi).select_related(
            "dipendente", "azienda"):
        avvisa_fine(c, oggi)
    return n


def avvisa_fine(contratto, oggi=None):
    """Un contratto finito senza un contratto dopo, per una persona ancora in forza: la scheda non cambia, l'ufficio
    del personale (chi modifica i contratti) segue il contratto e riceve un messaggio, una volta sola."""
    from core import chatter

    from . import flusso
    oggi = oggi or timezone.localdate()
    d = contratto.dipendente
    if contratto.al is None or contratto.al >= oggi or not d.attivo or (
            d.data_cessazione is not None and d.data_cessazione <= contratto.al):
        return False
    if ContrattoLavoro.objects.filter(dipendente=d, dal__gt=contratto.al).exists():
        return False
    if chatter.messaggi_di(contratto).filter(corpo__startswith=FINITO).exists():
        return False
    for u in flusso.ufficio(contratto.azienda, "personale.change_contrattolavoro"):
        chatter.segui(contratto, u)
    chatter.scrivi(contratto, None, f"{FINITO} il {contratto.al:%d/%m/%Y} e non c'è un contratto dopo: la scheda di "
                                    f"{d} resta con tipo, orario, ferie e permessi di questo. Se ha lasciato l'azienda "
                                    "scrivi «Cessato il» e togli «Attivo» nella scheda; se continua, aggiungi il nuovo "
                                    "contratto.", tipo="messaggio")
    return True


def in_scadenza(qs, oggi=None):
    """I contratti che finiscono entro GIORNI_AVVISO senza un contratto successivo: da rinnovare o da chiudere."""
    oggi = oggi or timezone.localdate()
    limite = oggi + datetime.timedelta(days=GIORNI_AVVISO)
    risultato = []
    for c in qs.filter(al__gte=oggi, al__lte=limite).select_related("dipendente").order_by("al"):
        if not ContrattoLavoro.objects.filter(dipendente=c.dipendente, dal__gt=c.al).exists():
            risultato.append(c)
    return risultato
