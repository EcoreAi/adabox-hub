"""Giorni lavorativi del Personale. Le festività nazionali vengono dal calendario del kernel; qui si aggiungono i giorni
della settimana in cui lavora ogni persona (nella sua scheda) e il santo patrono dell'azienda (nelle impostazioni del
Personale). Senza una persona valgono i giorni da lunedì a venerdì, senza patrono."""
import datetime
import unicodedata

from core.calendario import FISSE, festivita, pasqua  # noqa: F401

GIORNI_SETTIMANA = [("lun", "lunedì"), ("mar", "martedì"), ("mer", "mercoledì"), ("gio", "giovedì"), ("ven", "venerdì"),
                    ("sab", "sabato"), ("dom", "domenica")]
SIGLE = [s for s, _ in GIORNI_SETTIMANA]
DA_LUNEDI_A_VENERDI = "lun,mar,mer,gio,ven"
_NOMI = {unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode(): s for s, n in GIORNI_SETTIMANA}


def sigla(parola):
    """La sigla di un giorno («lun») da «lun», «Lunedì» o «lunedi»; la parola com'è se non è un giorno."""
    p = unicodedata.normalize("NFKD", str(parola).strip().lower()).encode("ascii", "ignore").decode()
    return p if p in SIGLE else _NOMI.get(p, str(parola).strip())


def parole(valore):
    """Le parole di un testo come «lun,mar mer» (o gli elementi di una lista), ciascuna come sigla se è un giorno."""
    if isinstance(valore, str):
        valore = valore.replace(",", " ").replace(";", " ").split()
    return [sigla(p) for p in valore or [] if str(p).strip()]


def sigle(valore):
    """Le sigle dei giorni in `valore`, in ordine di settimana e senza doppioni; il resto si ignora."""
    trovate = set(parole(valore))
    return [s for s in SIGLE if s in trovate]


def settimana(valore):
    """I giorni della settimana (0 = lunedì) di un testo come «lun,mar,mer»."""
    return {SIGLE.index(s) for s in sigle(valore)}


def patrono(azienda):
    """(giorno, mese) del santo patrono nelle impostazioni del Personale per l'azienda (oggetto o pk), o None."""
    from core import parametri
    try:
        giorno = int(parametri.leggi("personale.patrono_giorno", azienda) or 0)
        mese = int(parametri.leggi("personale.patrono_mese", azienda) or 0)
    except (KeyError, TypeError, ValueError):
        return None
    return (giorno, mese) if giorno and mese else None


class Calendario:
    """I giorni lavorativi di una persona: i suoi giorni della settimana, tolte le festività nazionali e il patrono."""

    def __init__(self, giorni=DA_LUNEDI_A_VENERDI, patrono=None):
        self.settimana = settimana(giorni)
        self.patrono = patrono

    def festivo(self, giorno):
        return giorno in festivita(giorno.year) or (self.patrono is not None
                                                    and (giorno.day, giorno.month) == self.patrono)

    def lavorativo(self, giorno):
        return giorno.weekday() in self.settimana and not self.festivo(giorno)

    def conta(self, dal, al):
        """Quanti giorni lavorativi dal `dal` al `al` compresi."""
        if dal is None or al is None or al < dal:
            return 0
        return sum(1 for i in range((al - dal).days + 1) if self.lavorativo(dal + datetime.timedelta(days=i)))


def di(dipendente):
    """Il calendario del dipendente (senza, quello da lunedì a venerdì). Resta sull'oggetto finché giorni e azienda non
    cambiano, così il patrono si legge una volta sola per scheda e non per ogni giorno."""
    if dipendente is None:
        return Calendario()
    chiave = (dipendente.giorni_lavorati, dipendente.azienda_id)
    tenuto = getattr(dipendente, "_calendario_lavoro", None)
    if tenuto is None or tenuto[0] != chiave:
        tenuto = (chiave, Calendario(dipendente.giorni_lavorati,
                                     patrono(dipendente.azienda_id) if dipendente.azienda_id else None))
        dipendente._calendario_lavoro = tenuto
    return tenuto[1]


def lavorativo(giorno, dipendente=None):
    return di(dipendente).lavorativo(giorno)


def giorni_lavorativi(dal, al, dipendente=None):
    """Quanti giorni lavorativi dal `dal` al `al` compresi: quelli del dipendente, se c'è."""
    return di(dipendente).conta(dal, al)
