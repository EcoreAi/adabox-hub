{
    "name": "Previsioni",
    "summary": "Previsioni di vendite e magazzino sui dati dell'azienda, con Timestral",
    "version": "1.3.1",
    "author": "ICHNOBYTE S.R.L.",
    "category": "Direzione",
    "depends": [],
    "min_core": "1.0",
    "application": True,
    "icon": "previsioni/icon.svg",
    "ai": "previsioni.ai",
    "menu": [
        # un solo permesso per voce: la pagina ne accetta due (anche view_previsionearticolo), il menu parte da questo
        {"label": "Previsioni", "url_name": "previsioni:pagina", "permission": "previsioni.view_previsionepronta"},
        {"label": "Articoli in esaurimento", "url_name": "previsioni:esaurimenti_lista",
         "permission": "previsioni.view_previsionearticolo"},
    ],
    # la pagina del servizio (indirizzo e chiave API, per tutta l'installazione) è del Global Admin: il permesso della
    # voce non è in nessun gruppo. L'indirizzo non sta nelle impostazioni («settings»), che cambia anche l'Admin
    "menu_profilo": [
        {"label": "Servizio di previsione", "url_name": "previsioni:servizio",
         "permission": "previsioni.change_servizioprevisioni", "icon": "tool"},
    ],
    "groups": {
        "Previsioni / Utente": ["previsioni.view_previsionearticolo", "previsioni.view_previsionepronta"],
        # lo stato del calcolo non ha una pagina: lo dice l'avviso, che vede chi vede le previsioni
        "Previsioni / Responsabile": ["previsioni.view_previsionearticolo", "previsioni.change_previsionearticolo",
                                      "previsioni.view_previsionepronta", "previsioni.change_previsionepronta"],
    },
    "cron": [{"nome": "Previsioni della notte", "funzione": "previsioni.calcolo.notturno", "ogni": "1d", "alle": "02:00"}],
}
