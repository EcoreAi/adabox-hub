"""Prima di ogni turno: licenza valida, utenti entro il limite, spesa del mese entro il tetto dell'azienda.

Con una formula della licenza diversa da «propria» (ai.licenza) c'è anche la quota: il costo del mese sui provider
forniti con il piano, per utente e per tutta l'istanza. A quota finita quei modelli escono dalla catena (`ammessi`):
la chat continua sui modelli propri o locali, se ci sono. Il tetto di spesa dell'azienda resta un budget in più, che
il cliente si dà da solo."""
import logging
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db.models import Sum
from django.utils import timezone

from core import parametri

from . import licenza
from .gateway import ErroreModello

log = logging.getLogger("ai.limiti")
MASSIMO_IN_CORSO = 3                      # risposte in corso di una persona: oltre, aspetta
# compiti che non sono consumo di una persona (titoli, riassunti, classificazioni, la chat del sito), né un posto
DI_SERVIZIO = {"titoli", "riassunti", "classificazione", "servizio", "riassunto_documento", "valutazione", "verifica_citazioni",
               "voce_lettura", "voce_trascrizione"}                   # la voce è un costo (righe di consumo), non un posto
INTERATTIVI = {"chat", "ricerca", "aiuto"}       # le risposte che una persona aspetta: solo queste hanno il massimo in corso
SERVIZIO = "servizio"                     # compito dei lavori chiesti dal sistema (la chat del sito): non sono consumo di una persona
AVVISO_QUOTA = Decimal("0.8")             # da questa parte della quota in su la chat avvisa


def spesa_mese(azienda):
    oggi = timezone.localdate()
    from .models import Turno
    return Turno.objects.filter(azienda=azienda, iniziato__year=oggi.year, iniziato__month=oggi.month).aggregate(
        t=Sum("costo"))["t"] or Decimal(0)


def tetto(azienda):
    valore = parametri.leggi("ai.tetto_mensile", azienda)
    return Decimal(str(valore or 0))


def tetto_raggiunto(azienda):
    """Se la spesa del mese dell'azienda ha raggiunto il suo tetto (mai senza azienda o senza tetto)."""
    if azienda is None:
        return False
    limite = tetto(azienda)
    return limite > 0 and spesa_mese(azienda) >= limite


def utenti_del_mese(senza=None):
    """Chi ha usato la chat nel mese: ognuno occupa un posto della licenza. Non contano i turni finiti in errore (tra
    cui quelli rifiutati proprio perché i posti erano finiti) né il turno `senza`, quello che sta per partire: il
    motore lo crea prima di controllare la licenza, e contandolo chi scriveva per la prima volta risultava già tra gli
    utenti del mese, cioè il limite non scattava mai."""
    from .models import Turno
    oggi = timezone.localdate()
    # tutti i compiti di una persona, non solo la chat: chi usava solo ricerca, «Scrivi con Ada» o pianificate non
    # occupava un posto
    turni = (Turno.objects.filter(iniziato__year=oggi.year, iniziato__month=oggi.month).exclude(compito__in=DI_SERVIZIO)
             .exclude(stato=Turno.ERRORE).exclude(utente__isnull=True))
    if senza is not None:
        turni = turni.exclude(pk=senza.pk)
    return set(turni.values_list("utente_id", flat=True))


def _del_mese():
    from .models import Turno
    oggi = timezone.localdate()
    return Turno.objects.filter(iniziato__year=oggi.year, iniziato__month=oggi.month)


def consumo_fornito(utente=None):
    """Il costo del mese sui provider forniti con il piano: di tutta l'istanza, o di una persona (senza i lavori di
    servizio intestati a lei)."""
    turni = _del_mese() if utente is None else _del_mese().filter(utente=utente).exclude(compito=SERVIZIO)
    return turni.aggregate(t=Sum("costo_fornito"))["t"] or Decimal(0)


def consumo_per_utente(quanti=20):
    """[(utente, costo)] di chi ha consumato di più questo mese sui provider forniti con il piano (pagina della licenza)."""
    from django.contrib.auth import get_user_model
    righe = (_del_mese().filter(utente__isnull=False, costo_fornito__gt=0).exclude(compito=SERVIZIO)
             .values("utente").annotate(t=Sum("costo_fornito")).order_by("-t")[:quanti])
    utenti = get_user_model().objects.in_bulk([r["utente"] for r in righe])
    return [(utenti[r["utente"]], r["t"]) for r in righe if r["utente"] in utenti]


def quota(utente=None, stato=None):
    """[(consumo, quota, di chi)] delle quote della licenza che valgono per questa persona, nell'ordine in cui si
    controllano: prima l'istanza, poi la persona (solo con la formula «inclusa»)."""
    stato = stato or licenza.attuale()
    if not stato.valida or stato.formula == licenza.PROPRIA:
        return []
    voci = []
    if stato.quota_istanza:
        voci.append((consumo_fornito(), stato.quota_istanza, "istanza"))
    if stato.formula == licenza.INCLUSA and stato.quota_utente and utente is not None:
        voci.append((consumo_fornito(utente), stato.quota_utente, "utente"))
    return voci


def _finita(voci, stato):
    for consumo, limite, di_chi in voci:
        if consumo >= limite:
            if di_chi == "utente":
                return f"Hai esaurito la tua quota mensile dell'assistente ({limite} $)."
            if stato.formula == licenza.CONSUMO:
                return f"Raggiunto il tetto mensile dell'assistente previsto dal piano ({limite} $)."
            return f"La quota mensile dell'assistente compresa nel piano è esaurita ({limite} $)."
    return ""


def quota_finita(utente=None, stato=None):
    """Perché questo mese i modelli forniti con il piano non si usano più, o "" se si può."""
    stato = stato or licenza.attuale()
    return _finita(quota(utente, stato), stato)


def avviso_quota(utente=None, stato=None):
    """Il testo per la chat quando una quota della licenza è finita o quasi, "" altrimenti."""
    stato = stato or licenza.attuale()
    voci = quota(utente, stato)
    if motivo := _finita(voci, stato):
        return f"{motivo} I modelli compresi nel piano tornano il primo del mese."
    for consumo, limite, di_chi in voci:
        if consumo >= limite * AVVISO_QUOTA:
            di = "della tua quota mensile" if di_chi == "utente" else "della quota mensile del piano"
            return f"Assistente: usati {consumo:.2f} $ su {limite} $ {di}."
    return ""


def ammessi(catena, utente=None):
    """La catena [(modello, chiave)] senza i modelli forniti con il piano, se la loro quota del mese è finita. Se non
    resta nessun modello: LIMITE, con il motivo per l'utente."""
    if not any(modello.provider.gestito for modello, _ in catena):
        return catena
    motivo = quota_finita(utente)
    if not motivo:
        return catena
    restanti = [anello for anello in catena if not anello[0].provider.gestito]
    if not restanti:
        raise ErroreModello("LIMITE", f"{motivo} L'assistente riprende il primo del mese: per continuare prima, "
                                      "chiedi all'amministratore di ampliare il piano.")
    return restanti


def _non_troppe_insieme(utente, turno):
    """Un massimo di risposte in corso per persona: N chat nuove insieme sforavano il tetto di N primi passi. Contano
    solo le risposte che una persona aspetta (non le pianificate né i lavori di fondo), vive (con un segno di vita
    recente: una rimasta appesa non blocca nessuno) e partite prima di questa (partite insieme, passano le prime)."""
    from datetime import timedelta

    from .models import Turno
    vive = Turno.objects.filter(utente=utente, stato=Turno.IN_CORSO, compito__in=INTERATTIVI, pk__lt=turno.pk,
                                battito__gte=timezone.now() - timedelta(seconds=90))
    if vive.count() >= MASSIMO_IN_CORSO:
        raise ErroreModello("LIMITE", f"Hai già {MASSIMO_IN_CORSO} risposte in corso: aspetta che finiscano.")


def verifica(azienda=None, utente=None, funzione="chat", turno=None):
    """`turno`: quello che sta per partire, da non contare tra gli utenti del mese (vedi utenti_del_mese)."""
    stato = licenza.attuale()
    if not stato.valida:
        raise ErroreModello("LIMITE", f"L'assistente non è attivo: {stato.motivo} Contatta l'amministratore.")
    if funzione != "chat" and stato.funzioni is not None and funzione not in stato.funzioni:
        raise ErroreModello("LIMITE", "Questa funzione dell'assistente non è compresa nella licenza.")
    if utente is not None and turno is not None and turno.compito in INTERATTIVI:
        _non_troppe_insieme(utente, turno)
    if stato.utenti and utente is not None:
        attivi = utenti_del_mese(senza=turno)
        if utente.pk not in attivi and len(attivi) >= stato.utenti:
            raise ErroreModello("LIMITE", f"Raggiunto il numero di utenti della licenza ({stato.utenti} al mese).")
    if azienda is None:
        return
    limite = tetto(azienda)
    if limite <= 0:
        return
    spesa = spesa_mese(azienda)
    if spesa >= limite:
        raise ErroreModello("LIMITE", f"Raggiunto il tetto di spesa mensile dell'assistente ({limite} $): "
                                      "l'amministratore può alzarlo nelle impostazioni.")
    if spesa >= limite * Decimal(parametri.leggi("ai.avviso_percentuale", azienda) or 80) / 100:
        _avvisa(azienda, spesa, limite)


# ---------- la voce cloud: quota della licenza (oltre si fattura) e piano del fornitore ----------

COMPITI_VOCE = ("voce_lettura", "voce_trascrizione")     # le righe dei Consumi scritte da ai.voce.registra


def consumo_voce():
    """Il costo della voce cloud nel mese, di tutta l'istanza: la quota della licenza è dell'istanza."""
    return _del_mese().filter(compito__in=COMPITI_VOCE).aggregate(t=Sum("costo"))["t"] or Decimal(0)


def voce(stato=None):
    """(consumo, quota, extra) in dollari della voce cloud nel mese. Quota 0 = la licenza non ne prevede una. Oltre la
    quota la voce non si ferma: `extra` è il di più, che chi vende l'istanza fattura a parte."""
    stato = stato or licenza.attuale()
    consumo = consumo_voce()
    quota_voce = stato.quota_voce if stato.valida else Decimal(0)
    return consumo, quota_voce, (max(consumo - quota_voce, Decimal(0)) if quota_voce else Decimal(0))


def avviso_voce(stato=None):
    """Il testo per la chat e per «Parla con Ada» quando la quota della voce è quasi finita o superata, "" altrimenti."""
    consumo, quota_voce, extra = voce(stato)
    if not quota_voce:
        return ""
    if extra:
        return (f"Voce: superata la quota mensile del piano ({consumo:.2f} $ su {quota_voce} $). La voce continua: "
                f"il di più, {extra:.2f} $ finora, si fattura a parte.")
    if consumo >= quota_voce * AVVISO_QUOTA:
        return f"Voce: usati {consumo:.2f} $ su {quota_voce} $ della quota mensile del piano. Oltre, il di più si fattura a parte."
    return ""


def uso_del_piano(servizio):
    """Quanto del piano del fornitore è andato nel mese con questo servizio, nell'unità del piano: caratteri letti o
    minuti trascritti (i secondi dei Consumi, arrotondati per eccesso)."""
    from .voce import COMPITI
    righe = _del_mese().filter(compito=COMPITI[servizio.uso], uso__servizio=servizio.pk).values_list("uso", flat=True)
    totale = sum(int((uso or {}).get(servizio.unita, 0) or 0) for uso in righe)
    return -(-totale // 60) if servizio.unita == "secondi" else totale


def _una_volta_al_mese(chiave):
    """True la prima volta nel mese: così un avviso per email parte una volta sola."""
    from core.models import Parametro
    _, nuovo = Parametro.objects.get_or_create(chiave=f"ai.{chiave}_{timezone.localdate():%Y_%m}", azienda=None, defaults={"valore": True})
    return nuovo


def _email(utenti, oggetto, testo):
    destinatari = [u.email for u in utenti if u.email]
    if destinatari:
        send_mail(oggetto, testo, None, destinatari, fail_silently=True)


def dopo_la_voce(servizio):
    """Dopo una chiamata vocale segnata nei Consumi: gli avvisi per email, una volta al mese ciascuno. Agli
    amministratori dell'assistente quando la quota della voce è quasi finita e quando è superata; al Global Admin
    quando il mese si avvicina a ciò che il piano del fornitore comprende. Al massimo un controllo al minuto."""
    from django.core.cache import cache
    if not cache.add(f"ai-voce-avvisi:{servizio.pk}", 1, 60):
        return
    attivi = get_user_model().objects.filter(is_active=True).exclude(email="")
    consumo, quota_voce, extra = voce()
    if quota_voce and consumo >= quota_voce * AVVISO_QUOTA:
        amministratori = [u for u in attivi if u.is_superuser or u.has_perm("ai.change_provider")]
        if extra and _una_volta_al_mese("avviso_voce_extra"):
            _email(amministratori, f"Assistente AI: superata la quota mensile della voce ({quota_voce} $)",
                   f"La voce cloud dell'assistente questo mese è a {consumo:.2f} $ su una quota di {quota_voce} $.\n"
                   "La voce continua a funzionare: il di più si fattura a parte.")
        elif not extra and _una_volta_al_mese("avviso_voce"):
            _email(amministratori, f"Assistente AI: voce a {consumo:.2f} $ su {quota_voce} $ della quota mensile",
                   f"La voce cloud dell'assistente questo mese è a {consumo:.2f} $ su una quota di {quota_voce} $.\n"
                   "Superata la quota la voce continua, e il di più si fattura a parte.")
    if servizio.compresi_nel_piano:
        usato = uso_del_piano(servizio)
        if usato >= servizio.compresi_nel_piano * AVVISO_QUOTA and _una_volta_al_mese(f"avviso_piano_voce_{servizio.pk}"):
            cosa = "minuti" if servizio.unita == "secondi" else "caratteri"
            _email([u for u in attivi if u.is_superuser],
                   f"Assistente AI: «{servizio.nome}» a {usato} {cosa} su {servizio.compresi_nel_piano} del piano",
                   f"Il servizio vocale «{servizio.nome}» questo mese ha usato {usato} {cosa} dei {servizio.compresi_nel_piano} "
                   "compresi nel piano del fornitore: oltre, il fornitore applica il suo sovrapprezzo.")


def _avvisa(azienda, spesa, limite):
    """Una volta al mese per azienda: email agli amministratori dell'assistente."""
    chiave = f"avviso_{timezone.localdate():%Y_%m}"
    from core.models import Parametro
    _, nuovo = Parametro.objects.get_or_create(chiave=f"ai.{chiave}", azienda=azienda, defaults={"valore": True})
    if not nuovo:
        return
    destinatari = [u.email for u in get_user_model().objects.filter(is_active=True).exclude(email="")
                   if u.is_superuser or u.has_perm("ai.change_provider")]
    if destinatari:
        send_mail(f"Assistente AI: spesa del mese a {spesa:.2f} $ su {limite} $",
                  f"La spesa dell'assistente per {azienda} questo mese è {spesa:.2f} $ su un tetto di {limite} $.\n"
                  "Al raggiungimento del tetto l'assistente smette di rispondere fino al mese prossimo.",
                  None, destinatari, fail_silently=True)
    log.info("avviso di spesa per %s: %s su %s", azienda, spesa, limite)
