"""Le condizioni delle guide che dipendono dalle impostazioni dell'azienda ({se: ai.ricerca_web}, {se: ai.voce}):
le stesse con cui la chat mostra o nasconde i suoi pulsanti."""


def ricerca_web(utente, azienda):
    from . import ricerca
    return ricerca.disponibile(azienda)


def voce(utente, azienda):
    from . import voce as servizi_voce
    return servizi_voce.dettatura_disponibile(azienda) or servizi_voce.servizio_per(azienda) is not None
