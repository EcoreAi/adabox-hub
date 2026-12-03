"""Scadenze SLA dal contratto del cliente: ore lavorative (giorni e fascia oraria della politica, saltando le festività
nazionali italiane, Pasquetta compresa, e, con il Personale, il santo patrono dell'azienda) o 24 ore."""
import datetime

from django.utils import timezone

from core.calendario import festivita

MAX_GIORNI = 400                       # rete di sicurezza: una politica senza giorni lavorativi non gira all'infinito


def patrono(azienda):
    """(giorno, mese) del santo patrono dell'azienda dalle impostazioni del Personale, o None (Personale non
    installato, patrono non scritto)."""
    if azienda is None:
        return None
    from core import parametri
    try:
        giorno = int(parametri.leggi("personale.patrono_giorno", azienda) or 0)
        mese = int(parametri.leggi("personale.patrono_mese", azienda) or 0)
    except (KeyError, TypeError, ValueError):
        return None
    return (giorno, mese) if giorno and mese else None


def festivo(giorno, santo=None):
    return giorno in festivita(giorno.year) or (santo is not None and (giorno.day, giorno.month) == santo)


def aggiungi_ore(partenza, ore, politica, azienda=None):
    """Il momento che si raggiunge contando `ore` dalla `partenza` secondo la politica. Le festività valgono solo per
    le ore lavorative; il patrono è quello dell'`azienda`."""
    if not politica.ore_lavorative:
        return partenza + datetime.timedelta(hours=ore)
    giorni = politica.elenco_giorni() or {0, 1, 2, 3, 4}
    santo = patrono(azienda)
    resto = datetime.timedelta(hours=ore)
    adesso = timezone.localtime(partenza)
    for _ in range(MAX_GIORNI):
        if adesso.weekday() in giorni and not festivo(adesso.date(), santo):
            inizio = adesso.replace(hour=politica.inizio_giornata.hour, minute=politica.inizio_giornata.minute,
                                    second=0, microsecond=0)
            fine = adesso.replace(hour=politica.fine_giornata.hour, minute=politica.fine_giornata.minute,
                                  second=0, microsecond=0)
            da = max(adesso, inizio)
            if da < fine:
                disponibile = fine - da
                if resto <= disponibile:
                    return da + resto
                resto -= disponibile
        domani = (adesso + datetime.timedelta(days=1)).date()
        adesso = timezone.make_aware(datetime.datetime.combine(domani, datetime.time(0, 0)))
    return partenza + datetime.timedelta(hours=ore)


def scadenze(ticket, contratto):
    """(scadenza della prima risposta, scadenza di risoluzione) del ticket secondo il contratto, da quando corre lo
    SLA del ticket."""
    politica = contratto.politica
    partenza = ticket.partenza_sla                    # l'apertura o, per un ticket riaperto, la riapertura
    return (aggiungi_ore(partenza, politica.ore("risposta", ticket.priorita), politica, ticket.azienda),
            aggiungi_ore(partenza, politica.ore("risoluzione", ticket.priorita), politica, ticket.azienda))
