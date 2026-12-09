"""Il ricalcolo periodico dei grafici salvati: il worker del kernel accoda `aggiorna_scaduti` (voce `cron` del
manifest) e ogni grafico con «aggiorna ogni N ore» che ha superato la scadenza si ricalcola con i permessi del
proprietario, come se lo aprisse lui, nell'azienda della sua ultima istantanea (quella in cui il proprietario l'ha
aperto o salvato l'ultima volta). L'istantanea è una sola e vale per l'azienda in cui è calcolata: ricalcolarla lì la
tiene fresca dove serve, e in un'altra azienda il grafico si ricalcola comunque all'apertura (motore.aggiorna)."""
import datetime
import logging

from django.utils import timezone

from core.azienda import consentite
from core.viste import interroga
from core.viste.interroga import ErroreInterrogazione

from . import motore
from .models import Grafico

log = logging.getLogger("grafici.lavori")
MAX_PER_GIRO = 200


def _ultimo(g):
    """Da quando conta la scadenza: l'ora dei numeri o, se è più recente, quella dell'ultimo tentativo non riuscito."""
    return max((t for t in (g.aggiornato, g.ricalcolo_fallito) if t is not None), default=None)


def scaduti(adesso=None):
    """I grafici da ricalcolare in questo giro, i più vecchi prima. Quelli delle persone disattivate non si
    ricalcolano: restano fuori, così non occupano i posti del giro."""
    adesso = adesso or timezone.now()
    da_fare = [g for g in Grafico.objects.filter(aggiorna_ogni__gt=0, utente__is_active=True).select_related("utente")
               if _ultimo(g) is None or _ultimo(g) + datetime.timedelta(hours=g.aggiorna_ogni) <= adesso]
    return sorted(da_fare, key=lambda g: (_ultimo(g) is not None, _ultimo(g) or adesso, g.pk))[:MAX_PER_GIRO]


def richiesta_per(g):
    """La richiesta del ricalcolo: l'azienda dell'ultima istantanea, se il proprietario ci lavora ancora; altrimenti
    (istantanea senza azienda, azienda tolta o spenta) la sua azienda predefinita."""
    azienda = next((a for a in consentite(g.utente) if a.pk == g.azienda_dati_id), None) if g.azienda_dati_id else None
    return interroga.richiesta_di(g.utente, azienda)


def aggiorna_scaduti():
    """Quanti grafici sono stati ricalcolati. Un grafico che non si può calcolare (permessi cambiati, servizio giù)
    tiene i dati di prima, con la loro ora e la loro azienda, e riprova alla prossima scadenza contata dal tentativo."""
    adesso = timezone.now()
    fatti = 0
    for g in scaduti(adesso):
        request = richiesta_per(g)
        dati = None
        try:
            dati = motore.dati_di(g.tipo, g.spec, request)
        except ErroreInterrogazione as e:
            log.info("grafico %s di %s non ricalcolato: %s", g.pk, g.utente, e)
        except Exception:                                   # un grafico rotto non ferma gli altri
            log.exception("grafico %s di %s", g.pk, g.utente)
        if dati is None:                                    # numeri e ora restano quelli di prima
            g.ricalcolo_fallito = adesso
            g.save(update_fields=["ricalcolo_fallito"])
            continue
        g.dati, g.azienda_dati, g.aggiornato, g.ricalcolo_fallito = dati, request.azienda, adesso, None
        g.save(update_fields=["dati", "aggiornato", "azienda_dati", "ricalcolo_fallito"])
        fatti += 1
    return fatti
