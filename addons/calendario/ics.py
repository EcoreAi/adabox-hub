"""File iCalendar (RFC 5545) di un evento, per gli inviti e il download."""
from datetime import timedelta
from datetime import timezone as tz

from django.conf import settings
from django.utils import timezone


def _testo(valore):
    """Testo di una proprietà iCalendar: backslash, punto e virgola, virgola e a capo vanno preceduti da \\."""
    return (valore or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n")


def _piega(riga):
    """Righe di massimo 75 ottetti, le successive iniziano con uno spazio."""
    dati, parti = riga.encode("utf-8"), []
    while len(dati) > 75:
        taglio = 75 if not parti else 74
        while (dati[taglio] & 0xC0) == 0x80:      # non spezzare un carattere UTF-8
            taglio -= 1
        parti.append(dati[:taglio])
        dati = dati[taglio:]
    parti.append(dati)
    return "\r\n ".join(p.decode("utf-8") for p in parti)


def _utc(dt):
    return dt.astimezone(tz.utc).strftime("%Y%m%dT%H%M%SZ")


def _vevent(evento, persone=None):
    """L'evento in righe iCalendar; `persone` sono gli ATTENDEE, di partenza i partecipanti con un'email. SEQUENCE
    sale a ogni cambio (Evento.sequenza): con lo stesso UID, i calendari tengono la versione più alta."""
    righe = ["BEGIN:VEVENT", f"UID:{evento.uid}@{settings.SITO_URL.split('//')[-1]}", f"DTSTAMP:{_utc(timezone.now())}",
             f"SEQUENCE:{evento.sequenza}"]
    if evento.tutto_il_giorno:
        inizio = timezone.localtime(evento.inizio).date()
        fine = timezone.localtime(evento.fine).date() + timedelta(days=1)
        righe += [f"DTSTART;VALUE=DATE:{inizio:%Y%m%d}", f"DTEND;VALUE=DATE:{fine:%Y%m%d}"]
    else:
        righe += [f"DTSTART:{_utc(evento.inizio)}", f"DTEND:{_utc(evento.fine)}"]
    righe += [f"SUMMARY:{_testo(evento.titolo)}"]
    if evento.luogo:
        righe.append(f"LOCATION:{_testo(evento.luogo)}")
    if evento.descrizione:
        righe.append(f"DESCRIPTION:{_testo(evento.descrizione)}")
    if evento.organizzatore and evento.organizzatore.email:
        nome = evento.organizzatore.get_full_name() or evento.organizzatore.username
        righe.append(f"ORGANIZER;CN={_testo(nome)}:mailto:{evento.organizzatore.email}")
    for u in (evento.partecipanti.exclude(email="") if persone is None else persone):
        righe.append(f"ATTENDEE;CN={_testo(u.get_full_name() or u.username)};RSVP=TRUE:mailto:{u.email}")
    return righe + ["END:VEVENT"]


def _vcalendar(blocchi, metodo, intestazione=()):
    righe = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//{settings.THEME.get('brand', 'adabox-hub')}//IT", f"METHOD:{metodo}", *intestazione]
    for blocco in blocchi:
        righe += blocco
    righe.append("END:VCALENDAR")
    return "\r\n".join(_piega(r) for r in righe) + "\r\n"


def ics(evento, metodo="PUBLISH", persone=None):
    """Il file di un evento. Con CANCEL l'evento è annullato (STATUS:CANCELLED) per `persone`, gli ATTENDEE del file:
    di partenza tutti i partecipanti, oppure solo quelli tolti dall'evento."""
    blocco = _vevent(evento, persone)
    if metodo == "CANCEL":
        blocco.insert(-1, "STATUS:CANCELLED")
    return _vcalendar([blocco], metodo)


def calendario(eventi, nome):
    """Più eventi in un calendario da abbonare (feed), con il nome che mostra il programma."""
    return _vcalendar([_vevent(e) for e in eventi], "PUBLISH", [f"X-WR-CALNAME:{_testo(nome)}"])
