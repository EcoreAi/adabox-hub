{
    "name": "Connettore AI",
    "summary": "adabox dentro Claude, ChatGPT, Gemini e Le Chat: ognuno interroga dalla chat che usa già i dati che può vedere, con il suo abbonamento",
    "version": "1.3.0",
    "author": "ICHNOBYTE S.R.L.",
    "category": "Integrazioni",
    "depends": ["ai"],
    "min_core": "1.26",
    "application": True,
    "nav_label": "Chat AI esterne",
    "icon": "connettore_ai/icon.svg",
    "menu": [
        {"label": "Le mie chat AI", "url_name": "connettore_ai:mie", "permission": "connettore_ai.add_chatcollegata"},
        {"label": "Collegamenti", "url_name": "connettore_ai:collegamenti_lista", "permission": "connettore_ai.view_chatcollegata"},
        {"label": "Chiamate", "url_name": "connettore_ai:chiamate_lista", "permission": "connettore_ai.view_chiamata"},
        {"label": "Chat conosciute", "url_name": "connettore_ai:client_lista", "permission": "connettore_ai.view_clientoauth"},
        # ciò che vale per tutta l'istanza lo cambia solo il Global Admin (anche il Responsabile ha connettore_ai.*)
        {"label": "Credenziali per Gemini Enterprise", "url_name": "connettore_ai:credenziali", "permission": "connettore_ai.add_clientoauth",
         "condizione": "connettore_ai.stato.global_admin"},
        {"label": "Programmi e indirizzi ammessi", "url_name": "connettore_ai:ammessi", "permission": "connettore_ai.add_clientoauth",
         "condizione": "connettore_ai.stato.global_admin"},
    ],
    "menu_profilo": [
        {"label": "Le mie chat AI", "url_name": "connettore_ai:mie", "permission": "connettore_ai.add_chatcollegata", "icon": "users"},
    ],
    "groups": {
        "Connettore AI / Utente": ["connettore_ai.add_chatcollegata"],
        "Connettore AI / Responsabile": ["connettore_ai.*"],
    },
    "settings": [
        {"chiave": "attivo", "label": "Le persone di questa azienda possono collegare adabox alle chat AI esterne", "tipo": "booleano",
         "default": False, "per_azienda": True,
         "help": "Claude, ChatGPT, Gemini, Le Chat: i dati che la persona può vedere arrivano al fornitore della chat che usa. "
                 "Spegnerlo scollega tutte le chat collegate nell'azienda: se lo riaccendi, ognuno collega di nuovo la sua "
                 "chat e dà un consenso nuovo"},
        {"chiave": "maschera", "label": "Proteggi i dati personali verso le chat esterne", "tipo": "booleano", "default": False,
         "per_azienda": True,
         "help": "nomi, codici fiscali, IBAN ed email escono come segnaposto ([FULLNAME_1]) e nella chat si leggono così. Serve "
                 "il servizio di protezione dei dati personali dell'assistente, «URL del servizio di protezione dei dati "
                 "personali» nella scheda «Assistente AI»: finché è vuoto, con questa accesa le chat non leggono niente. "
                 "Se il servizio non risponde non esce nulla"},
        # «Ammetti i programmi sul computer dell'utente» e «Altri indirizzi di ritorno ammessi» valgono per tutta l'istanza:
        # stanno nella pagina «Programmi e indirizzi ammessi» del Global Admin (clienti.impostazione), non qui
    ],
    "cron": [
        {"nome": "Pulizia di codici e token scaduti delle chat AI esterne", "funzione": "connettore_ai.lavori.pulisci", "ogni": "1d"},
        {"nome": "Revoca dei collegamenti alle chat AI esterne non più ammessi", "funzione": "connettore_ai.lavori.revoca_non_ammessi",
         "ogni": "1h"},
    ],
}
