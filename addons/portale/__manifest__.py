{
    "name": "Portale clienti",
    "summary": "L'area riservata dei clienti: preventivi, ordini, fatture, richieste di assistenza e progetti, ognuna dalla sua app",
    "version": "1.3.1",
    "author": "ICHNOBYTE S.R.L.",
    "category": "Vendite e clienti",
    "depends": ["contatti"],
    "min_core": "1.0",
    "application": True,
    "icon": "portale/icon.svg",
    "menu": [
        {"label": "Accessi al portale", "url_name": "portale:accessi_lista", "permission": "portale.view_accessoportale"},
        {"label": "Account collegati", "url_name": "portale:account_collegati_lista", "permission": "portale.view_identitaesterna"},
        {"label": "Google e Microsoft", "url_name": "portale:provider_lista", "permission": "portale.change_provideraccesso"},
    ],
    "groups": {
        # «Lavoro»: invita, sospende ed elimina gli accessi, vede e scollega gli account dei clienti; Google e Microsoft
        # (client ID e segreto, unici per tutta l'istanza) restano al Gestore, cioè al «Responsabile»
        "Portale / Utente": ["portale.view_accessoportale", "portale.add_accessoportale", "portale.delete_accessoportale",
                             "portale.view_identitaesterna", "portale.delete_identitaesterna"],
        "Portale / Gestore": ["portale.*"],
    },
    "email": [
        {"codice": "portale.invito", "nome": "Invito al portale clienti", "gruppo": "Portale clienti",
         "oggetto": "Il tuo accesso al portale clienti di {{ marchio }}",
         "corpo": "Ciao {{ nome }},\n\nnel portale clienti trovi i documenti e le richieste di {{ cliente }}.\n\nScegli la tua password:\n{{ link_password }}\n\nPoi entri da {{ link_accesso }} con il nome utente {{ nome_utente }}.\n",
         "campi": {"nome": ["Nome della persona", "Anna"], "cliente": ["Il cliente", "Rossi Srl"],
                    "link_password": ["Link per scegliere la password", "https://hub.example.it/accounts/reset/abc/"],
                    "link_accesso": ["Pagina di accesso", "https://hub.example.it/accounts/login/"], "nome_utente": ["Nome utente", "anna@rossi.it"]},
         "obbligatori": ["link_password"]},
        {"codice": "portale.collega", "nome": "Conferma dell'account Google o Microsoft", "gruppo": "Portale clienti",
         "oggetto": "Conferma l'accesso al portale con {{ servizio }}",
         "corpo": "Ciao {{ nome }},\n\nqualcuno ha chiesto di entrare nel portale clienti di {{ marchio }} con un account {{ servizio }} che usa questo indirizzo.\n\nSe sei stato tu, conferma qui (vale 24 ore):\n{{ link }}\n\nSe non sei stato tu, ignora questa email: senza conferma non succede niente.\n",
         "campi": {"nome": ["Nome della persona", "Anna"], "servizio": ["Il servizio", "Microsoft"],
                    "link": ["Link di conferma", "https://hub.example.it/portale/accedi/conferma/abc/"]},
         "obbligatori": ["link"]},
    ],
}
