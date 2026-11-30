"""Le tappe del giro guidato della chat (ai/static/ai/giro.js): scritte qui, filtrate per la persona (licenza, permessi,
servizi accesi per l'azienda) e passate alla pagina con json_script. Le tappe con `esempio` usano una risposta
d'esempio che giro.js mette nella chat per la durata del giro: al primo accesso una risposta vera non c'è ancora."""
from django.urls import NoReverseMatch, reverse


def _voce(icona, nome, testo):
    return {"icona": icona, "nome": nome, "testo": testo}


def con_analisi(utente):
    """«Salva in Analisi» sotto i grafici: le stesse condizioni del pulsante e del passo dei primi passi."""
    from django.apps import apps

    from core.registry import modules
    return (apps.is_installed("grafici") and utente.has_perm("grafici.add_grafico")
            and "grafici" in {a["slug"] for a in modules.app_visibili(utente)})


def passi(request, con_aree, scelta_app=True, modelli=True):
    """Le tappe per la persona. `con_aree`, `scelta_app` e `modelli`: le stesse condizioni con cui la chat mostra il
    pannello delle aree, il pulsante «Una sola app» e la scelta del modello."""
    from . import funzioni, ricerca, voce
    utente, azienda = request.user, getattr(request, "azienda", None)
    con_aree = con_aree and utente.has_perm("ai.add_progettochat")
    pulsanti = [_voce("ai-piu", "Allega", "PDF, immagini, fogli Excel: Ada li legge.")]
    if ricerca.disponibile(azienda):
        pulsanti.append(_voce("ai-globo", "Web", "Spento di solito. Accendilo per cercare fuori dall'azienda."))
    if scelta_app:
        pulsanti.append(_voce("ai-app", "Una sola app", "Per esempio solo Vendite: risposte più mirate."))
    if modelli and funzioni.attiva("piu_modelli"):
        pulsanti.append(_voce("ai-auto", "Modello", "«Automatico» va bene quasi sempre; «Avanzato» per i ragionamenti lunghi."))
    if voce.dettatura_disponibile(azienda):
        pulsanti.append(_voce("ai-microfono", "Voce", "Detta la domanda invece di scriverla."))
    tappe = [
        {"chiave": "campo", "selettore": ".ai-composer .ai-input", "titolo": "Scrivi qui la tua domanda",
         "testo": "Chiedi come lo chiederesti a un collega, senza formule né codici.",
         "esempio_testo": "«Quanto abbiamo fatturato a ottobre?» · «Quali ordini sono in ritardo?» · «Fammi un grafico delle vendite per mese»",
         "voci": [], "esempio": False, "pannello": ""},
        {"chiave": "pulsanti", "selettore": ".ai-composer-barra", "titolo": "I pulsanti del campo", "testo": "",
         "esempio_testo": "", "voci": pulsanti, "esempio": False, "pannello": ""},
        {"chiave": "fonti", "selettore": "[data-giro-esempio] .ai-pv summary", "titolo": "Da dove vengono i numeri",
         "testo": "Sotto ogni risposta trovi le fonti lette: premile per vedere i dati da cui viene ogni numero. Ada risponde "
                  "dai dati del gestionale, non a memoria: se un dato non c'è, te lo dice.",
         "esempio_testo": "", "voci": [], "esempio": True, "pannello": ""},
    ]
    if funzioni.attiva("grafici"):
        azioni = [_voce("ai-stella", "Salva", "Lo ritrovi nei Preferiti, sempre aggiornato.")]
        if con_analisi(utente):
            azioni.append(_voce("icon-bar-chart", "Salva in Analisi", "Lo metti in dashboard e lo vedi appena entri."))
        azioni += [_voce("icon-refresh", "Aggiorna", "Lo ricalcola con i dati di oggi."),
                   _voce("icon-download", "Scarica", "I dati in un file da aprire con Excel."),
                   _voce("icon-share", "Condividi", "Con un collega o con un'area di lavoro.")]
        tappe.append({"chiave": "grafici", "selettore": "[data-giro-esempio] .ai-artifact-testa", "titolo": "Salva grafici e tabelle",
                      "testo": "", "esempio_testo": "", "voci": azioni, "esempio": True, "pannello": ""})
    tappe.append({"chiave": "preferiti", "selettore": '[data-pannello="preferite"]', "titolo": "I tuoi Preferiti",
                  "testo": "Qui restano le chat, i grafici e le tabelle che salvi con la stella. Un grafico salvato si apre "
                           "sempre con i dati del giorno: non devi rifare la domanda.",
                  "esempio_testo": "", "voci": [], "esempio": False, "pannello": "preferite"})
    if con_aree:
        tappe.append({"chiave": "aree", "selettore": '[data-pannello="progetti"]', "titolo": "Le aree di lavoro",
                      "testo": "Un'area raccoglie le chat di un progetto, di un cliente o di un reparto. Le dai le sue istruzioni "
                               "e i suoi documenti una volta sola, e Ada li usa in ogni chat dell'area. Puoi condividerla con i colleghi.",
                      "esempio_testo": "L'area «Offerte ai clienti» con il listino allegato e l'istruzione «rispondi in modo breve, prezzi sempre senza IVA».",
                      "voci": [], "esempio": False, "pannello": "progetti"})
    return tappe


def dati(request, con_aree, scelta_app=True, modelli=True):
    """Ciò che serve a giro.js: le tappe, il link per creare un'area (se la persona può), dove segnare il giro visto e
    se la risposta d'esempio mostra «Salva in Analisi»."""
    from . import funzioni
    area = ""
    if con_aree and funzioni.attiva("aree_di_lavoro") and request.user.has_perm("ai.add_progettochat"):
        try:
            area = reverse("ai:progetti_nuovo")
        except NoReverseMatch:
            area = ""
    return {"passi": passi(request, con_aree, scelta_app, modelli), "area": area, "visto": reverse("ai:giro_visto"),
            "analisi": con_analisi(request.user)}
