{
    "name": "Automazioni",
    "summary": "Quando succede qualcosa, fallo da solo: solleciti, promemoria, assegnazioni e i modelli delle email",
    "version": "1.2.0",
    "author": "ICHNOBYTE S.R.L.",
    "category": "Produttività",
    "depends": [],
    "min_core": "1.0",
    "application": True,
    "icon": "automazioni/icon.svg",
    "menu": [
        {"label": "Regole", "url_name": "automazioni:regole", "permission": "automazioni.view_regola"},
        {"label": "Modelli email", "url_name": "automazioni:modelli", "permission": "core.view_modelloemail"},
        {"label": "Storico", "url_name": "automazioni:storico", "permission": "automazioni.view_regola"},
    ],
    # «Lavoro» (e «Sola lettura») vede regole, Storico e modelli email; scrivere regole e modelli è del Responsabile
    "groups": {
        "Automazioni / Utente": ["automazioni.view_regola", "automazioni.view_esecuzione", "core.view_modelloemail"],
        "Automazioni / Responsabile": ["automazioni.*", "core.view_modelloemail", "core.add_modelloemail",
                                       "core.change_modelloemail", "core.delete_modelloemail"],
    },
    "cron": [
        {"nome": "Regole a tempo", "funzione": "automazioni.motore.controlla_tempo", "ogni": "1h"},
    ],
}
