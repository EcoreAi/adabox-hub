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


def scaduti(adesso=None):
    adesso = adesso or timezone.now()
    return [g for g in Grafico.objects.filter(aggiorna_ogni__gt=0).select_related("utente").order_by("aggiornato", "pk")
            if g.aggiornato is None or g.aggiornato + datetime.timedelta(hours=g.aggiorna_ogni) <= adesso][:MAX_PER_GIRO]


def richiesta_per(g):
    """La richiesta del ricalcolo: l'azienda dell'ultima istantanea, se il proprietario ci lavora ancora; altrimenti
    (istantanea senza azienda, azienda tolta o spenta) la sua azienda predefinita."""
    azienda = next((a for a in consentite(g.utente) if a.pk == g.azienda_dati_id), None) if g.azienda_dati_id else None
    return interroga.richiesta_di(g.utente, azienda)


def aggiorna_scaduti():
    """Quanti grafici sono stati ricalcolati. Un grafico che non si può calcolare (permessi cambiati, servizio giù)
    tiene i dati di prima, con la loro azienda, e riprova alla prossima scadenza."""
    adesso = timezone.now()
    fatti = 0
    for g in scaduti(adesso):
        if not g.utente.is_active:
            continue
        request = richiesta_per(g)
        try:
            g.dati, g.azienda_dati = motore.dati_di(g.tipo, g.spec, request), request.azienda
            fatti += 1
        except ErroreInterrogazione as e:
            log.info("grafico %s di %s non ricalcolato: %s", g.pk, g.utente, e)
        except Exception:                                   # un grafico rotto non ferma gli altri
            log.exception("grafico %s di %s", g.pk, g.utente)
        g.aggiornato = adesso
        g.save(update_fields=["dati", "aggiornato", "azienda_dati"])
    return fatti
