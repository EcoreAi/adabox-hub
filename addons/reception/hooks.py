"""Hook di aggiornamento della Reception."""

# i testi di partenza dell'informativa delle versioni passate (prima della 1.1.1 prometteva «il tempo indicato»)
INFORMATIVE_DI_PARTENZA_VECCHIE = [
    "I dati che inserisci (nome, azienda, orari) servono solo a registrare la visita e a garantire la sicurezza delle "
    "persone presenti; li conserviamo per il tempo indicato e poi li cancelliamo.",
]


def post_upgrade(modulo, da_versione):
    """Fino al kernel 1.25 salvare la scheda delle impostazioni scriveva anche le voci non toccate: chi aveva salvato
    la scheda della Reception (per esempio per i giorni di conservazione) teneva il testo di partenza di allora
    dell'informativa. Un'informativa salvata uguale a un testo di partenza, vecchio o di adesso, si toglie: da qui vale
    quello di partenza di questa versione, con i giorni. Un testo scritto dall'azienda resta com'è."""
    from core import parametri
    from core.models import Parametro
    testi = [*INFORMATIVE_DI_PARTENZA_VECCHIE, parametri.definizioni()["reception.informativa"]["default"]]
    for p in Parametro.objects.filter(chiave="reception.informativa"):
        if p.valore in testi:
            p.delete()
