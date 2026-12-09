{
    "name": "Studio",
    "summary": "Adatta le viste senza programmare: colonne, filtri, form, etichette e campi nuovi",
    "version": "1.1.1",
    "author": "ICHNOBYTE S.R.L.",
    "category": "Strumenti",
    "depends": [],
    "min_core": "1.0",
    "application": True,
    "icon": "studio/icon.svg",
    "dashboard": "studio.dashboard.kpi",
    "menu": [
        {"label": "Viste", "url_name": "studio:indice", "permission": "studio.view_personalizzazione"},
        {"label": "Campi personalizzati", "url_name": "core:campi_lista", "permission": "core.view_campopersonalizzato"},
    ],
    # «Lavoro» (e «Sola lettura») vede le viste adattate e i campi personalizzati; cambiarli è dell'Amministratore
    "groups": {
        "Studio / Utente": ["studio.view_personalizzazione", "core.view_campopersonalizzato"],
        "Studio / Amministratore": ["studio.*", "core.view_campopersonalizzato", "core.add_campopersonalizzato",
                                    "core.change_campopersonalizzato", "core.delete_campopersonalizzato"],
    },
}
