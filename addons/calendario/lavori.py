"""Lavori del calendario: inviti, cancellazioni e promemoria per email ai colleghi, con il marchio e il mittente
dell'azienda dell'evento, come le email ai clienti delle prenotazioni.

Gli inviti seguono l'evento: alla creazione vanno ai partecipanti; dopo una modifica (avvisa_cambi) l'evento spostato
manda a tutti l'invito aggiornato, i partecipanti aggiunti ricevono l'invito e quelli tolti la cancellazione; eliminato,
l'evento manda la cancellazione a tutti (Evento.delete). Per gli eventi già finiti non parte nulla da solo."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.mail import EmailMessage, get_connection
from django.utils import timezone

from core.lavori import accoda

from .ics import ics
from .models import Evento


def _con_email(persone):
    return persone.filter(is_active=True).exclude(email="")


def invitati(evento):
    """I partecipanti che ricevono inviti e cancellazioni: attivi e con un'email."""
    return _con_email(evento.partecipanti.all())


def _destinatari(evento):
    """Chi riceve il promemoria: i partecipanti e l'organizzatore, se è attivo e ha un'email."""
    persone = list(invitati(evento))
    org = evento.organizzatore
    if org and org.is_active and org.email and org not in persone:
        persone.append(org)
    return persone


def _quando(evento):
    inizio = timezone.localtime(evento.inizio)
    return f"{inizio:%d/%m/%Y}" if evento.tutto_il_giorno else f"{inizio:%d/%m/%Y %H:%M}"


def _marchio_e_mittente(azienda):
    """Il marchio del tema dell'azienda (per l'oggetto) e il suo mittente, o None per quello dell'istanza."""
    import theme
    from core import modelli_email
    return theme.marchio(azienda), modelli_email.mittente(azienda)


def _finito(evento):
    """Finito prima di oggi: le correzioni agli eventi passati non scrivono a nessuno."""
    return timezone.localdate(evento.fine) < timezone.localdate()


def accoda_inviti(evento, **argomenti):
    accoda("calendario.lavori.invia_inviti", evento_id=evento.pk, **argomenti)


def invia_inviti(evento_id, solo=None, aggiornato=False):
    """Invito con il file .ics (METHOD:REQUEST) ai partecipanti, o ai soli `solo` (id degli utenti). `aggiornato`:
    l'evento ha un nuovo orario. Restituisce il numero di email."""
    evento = Evento.objects.select_related("azienda", "organizzatore").filter(pk=evento_id).first()
    if evento is None:
        return 0
    persone = invitati(evento)
    if solo is not None:
        persone = persone.filter(pk__in=solo)
    marchio, mittente = _marchio_e_mittente(evento.azienda)
    allegato = ics(evento, "REQUEST")
    dove = f", {evento.luogo}" if evento.luogo else ""
    if aggiornato:
        oggetto, testo = "Invito aggiornato", f"«{evento.titolo}» ha un nuovo orario: {_quando(evento)}{dove}."
    else:
        oggetto, testo = "Invito", f"Sei invitato a «{evento.titolo}», {_quando(evento)}{dove}."
    inviate = 0
    with get_connection() as connessione:
        for u in persone:
            email = EmailMessage(f"[{marchio}] {oggetto}: {evento.titolo} ({_quando(evento)})",
                                 testo + "\n\n" + evento.descrizione, mittente, [u.email], connection=connessione)
            email.attach("invito.ics", allegato, "text/calendar; method=REQUEST; charset=utf-8")
            email.send()
            inviate += 1
    return inviate


def cancellazione(evento, persone=None, tolto=False):
    """La cancellazione (METHOD:CANCEL) per chi aveva l'invito, di partenza tutti i partecipanti: i dati per
    accoda_cancellazione, già pronti perché quando parte l'evento può non esserci più. `tolto`: non è annullato, sono
    `persone` a non partecipare più. None se non c'è nessuno da avvisare o se l'evento è già finito."""
    persone = list(invitati(evento) if persone is None else persone)
    if not persone or _finito(evento):
        return None
    return {"azienda_id": evento.azienda_id, "titolo": evento.titolo, "quando": _quando(evento), "tolto": tolto,
            "allegato": ics(evento, "CANCEL", persone), "destinatari": [u.email for u in persone]}


def accoda_cancellazione(dati):
    accoda("calendario.lavori.invia_cancellazione", **dati)


def invia_cancellazione(azienda_id, titolo, quando, allegato, destinatari, tolto=False):
    from core.models import Azienda
    marchio, mittente = _marchio_e_mittente(Azienda.objects.filter(pk=azienda_id).first())
    if tolto:
        oggetto, testo = "Non sei più invitato", f"Non sei più tra i partecipanti di «{titolo}» del {quando}."
    else:
        oggetto, testo = "Annullato", f"L'evento «{titolo}» del {quando} è stato annullato."
    with get_connection() as connessione:
        for indirizzo in destinatari:
            email = EmailMessage(f"[{marchio}] {oggetto}: {titolo} ({quando})",
                                 testo + " Il file allegato lo toglie dal tuo calendario.", mittente, [indirizzo],
                                 connection=connessione)
            email.attach("annullato.ics", allegato, "text/calendar; method=CANCEL; charset=utf-8")
            email.send()
    return len(destinatari)


def prima_del_cambio(evento):
    """Orario e partecipanti salvati, letti prima di salvare la modifica: servono ad avvisa_cambi."""
    if evento.pk is None:
        return None
    orario = Evento.objects.filter(pk=evento.pk).values_list("inizio", "fine", "tutto_il_giorno").first()
    return {"orario": orario, "partecipanti": set(evento.partecipanti.values_list("pk", flat=True))}


def avvisa_cambi(evento, prima):
    """Dopo il salvataggio di una modifica: spostato, l'evento manda a tutti i partecipanti l'invito aggiornato;
    altrimenti l'invito va ai soli partecipanti aggiunti. Quelli tolti ricevono la cancellazione. Spostato o con
    partecipanti tolti, la SEQUENCE del file sale: i calendari tengono la versione nuova."""
    if prima is None or _finito(evento):
        return
    adesso = set(evento.partecipanti.values_list("pk", flat=True))
    spostato = prima["orario"] != (evento.inizio, evento.fine, evento.tutto_il_giorno)
    aggiunti, tolti = adesso - prima["partecipanti"], prima["partecipanti"] - adesso
    if spostato or tolti:
        evento.sequenza += 1
        Evento.objects.filter(pk=evento.pk).update(sequenza=evento.sequenza)
    if tolti:
        dati = cancellazione(evento, _con_email(get_user_model().objects.filter(pk__in=tolti)), tolto=True)
        if dati:
            accoda_cancellazione(dati)
    if spostato and adesso:
        accoda_inviti(evento, aggiornato=True)
    elif aggiunti:
        accoda_inviti(evento, solo=sorted(aggiunti))


def promemoria():
    """Ogni 5 minuti: avvisa partecipanti e organizzatore degli eventi che iniziano entro il promemoria scelto."""
    adesso = timezone.now()
    # il promemoria più lungo è di un giorno: si guardano gli eventi delle prossime 24 ore
    vicini = Evento.objects.filter(promemoria__gt=0, promemoria_inviato=False, inizio__gt=adesso,
                                   inizio__lte=adesso + timedelta(days=1)).select_related("azienda", "organizzatore")
    da_avvisare = [e for e in vicini if e.inizio - timedelta(minutes=e.promemoria) <= adesso]
    inviati = 0
    with get_connection() as connessione:
        for evento in da_avvisare:
            marchio, mittente = _marchio_e_mittente(evento.azienda)
            for u in _destinatari(evento):
                EmailMessage(f"[{marchio}] Promemoria: {evento.titolo} ({_quando(evento)})",
                             f"«{evento.titolo}» inizia {_quando(evento)}" + (f", {evento.luogo}" if evento.luogo else "")
                             + ".", mittente, [u.email], connection=connessione).send()
            Evento.objects.filter(pk=evento.pk).update(promemoria_inviato=True)
            inviati += 1
    return inviati
