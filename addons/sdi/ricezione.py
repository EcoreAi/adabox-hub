"""Smistamento dei file arrivati dallo SDI (dalla PEC o caricati a mano): notifiche, archivi zip."""
import io
import zipfile

from . import notifiche, passive


NIENTE_FATTURE = "Non hai il permesso di aggiungere fatture ricevute: la carica chi registra gli acquisti."


def ricevi(nome, contenuto, azienda=None, consentite=None, fatture=True):
    """(esito, oggetto): "notifica", "passiva" (fattura di un fornitore), "doppione", "zip", "ignorato" o
    "rifiutato" (con il motivo). `consentite`: i pk delle aziende di chi carica a mano; None dalla PEC.
    `fatture` falso per chi carica a mano senza sdi.add_fatturapassiva: le notifiche entrano, le fatture no."""
    if nome.lower().endswith(".zip"):
        risultati = []
        with zipfile.ZipFile(io.BytesIO(contenuto)) as archivio:
            for info in archivio.infolist()[:500]:
                if not info.is_dir() and info.file_size < 20 * 1024 * 1024:
                    risultati.append(ricevi(info.filename.rsplit("/", 1)[-1], archivio.read(info), azienda, consentite,
                                            fatture))
        return "zip", risultati
    if nome.lower().endswith(".p7m") or passive.e_fattura(contenuto):
        if not fatture:
            return "rifiutato", NIENTE_FATTURE
        try:
            risultati = passive.importa(nome, contenuto, azienda, consentite)
        except passive.FatturaRifiutata as e:
            return "rifiutato", str(e)
        except passive.FatturaNonValida:
            return "ignorato", nome
        nuove = [f for f, nuova in risultati if nuova]
        return ("passiva", nuove[0]) if nuove else ("doppione", risultati[0][0])
    try:
        notifica, nuova = notifiche.registra(contenuto, nome, azienda, consentite)
    except notifiche.FileNonRiconosciuto:
        return "ignorato", nome
    if nuova:
        passive.collega_metadati(notifica)
    return ("notifica" if nuova else "doppione"), notifica
