# adabox-hub

Piattaforma gestionale modulare di ICHNOBYTE, costruita con Django 5.2 sopra lo
starter `django-template`. Riproduce il modello di Odoo: un **kernel** (`core`) e
delle **app** in `addons/` che si installano, aggiornano e disinstallano da riga di
comando o dalla pagina `/moduli/`. A ogni cliente la sua istanza, con le sue app.

Spec e piano della fase 1: `docs/superpowers/specs/2026-10-27-adabox-hub-fase1-kernel-design.md`,
`docs/superpowers/plans/2026-10-27-adabox-hub-fase1-kernel.md`.

## Avvio in sviluppo

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                       # imposta SECRET_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py modulo installa todo --demo --si
python manage.py runserver
```

Apri `http://127.0.0.1:8000/`: il launcher mostra le app installate. Poi `/moduli/`
(superuser), `/core/aziende/`, `/api/v1/docs`, `/profilo/` (token API), `/stile/`.

## Struttura

```
addons/            le app: una cartella per app, con __manifest__.py
  installed.json   stato di installazione dell'istanza (non versionato)
  todo/            app di riferimento
backup/            dump del DB prima di ogni installazione/aggiornamento (non versionato)
config/            settings unico via .env; INSTALLED_APPS = kernel + addons installati
core/              il kernel
  registry/        bootstrap (python puro, letto dai settings), manifest, scoperta e stati,
                   installazione, gruppi, ricarica, hook, URL dei moduli
  viste/           ModelView e viste generiche (lista, form, dettaglio, elimina, azioni)
  api/             API JSON (Django Ninja): /api/v1/
  backup.py        sqlite (API di backup) o pg_dump
  models.py        Azienda, ProfiloUtente, Modulo, TokenApi
theme/             grafica (admin e frontend) + htmx vendorizzato; non importa nulla da core
deploy/            entrypoint.sh (gunicorn con pidfile), nginx.conf
```

## Scrivere un'app

Un'app minima non scrive né viste né template: bastano modello, `ModelView` e manifest.
`addons/todo/` è l'esempio completo.

1. **Cartella e manifest** — `addons/<slug>/__manifest__.py`, un solo dizionario letterale
   (si legge con `ast.literal_eval`, mai importato):
   ```python
   {
       "name": "To-Do", "summary": "Attività con scadenze", "version": "1.0.0", "min_core": "1.0",
       "depends": [], "application": True, "icon": "todo/icon.svg",
       "menu": [{"label": "Attività", "url_name": "todo:attivita_lista", "permission": "todo.view_attivita"}],
       # una voce può avere anche "condizione": "todo.menu.puo" (todo.menu.puo(user, azienda) -> bool, kernel 1.26)
       "groups": {"To-Do / Utente": ["todo.view_attivita", "todo.add_attivita"], "To-Do / Responsabile": ["todo.*"]},
       "data": ["data/tag.json"], "demo": ["data/demo.json"], "hooks": "todo.hooks",
   }
   ```
   Lo slug (`^[a-z][a-z0-9_]{1,30}$`) è il nome della cartella e del pacchetto. Chiavi
   sconosciute sono un errore. `python manage.py modulo verifica addons/<slug>` lo valida.
   Una voce di `menu` compare a chi ha il suo `permission` (il superutente le vede tutte) e, se c'è, quando la sua
   `condizione` è vera, anche per il superutente: per le pagine che vogliono un'altra app o più di un permesso
   (es. `"condizione": "spese.riaddebito.voce_visibile"`). Una condizione che va in errore nasconde la voce.
   Le parti che un piano può comprendere o no si dichiarano in `"funzioni"` (vedi «Funzioni attivabili dei moduli»).
2. **Pacchetto Django** — `__init__.py`, `apps.py`, `models.py`, `migrations/`. I modelli
   per azienda ereditano `core.mixins.AziendaMixin`; quelli condivisi (tag, tipi) no. Un modello che si può
   disattivare dichiara `SCELTA_SOLO_ATTIVI = "attivo"` (il nome del suo campo booleano): nei form delle
   `ModelView`, righe comprese, si sceglie solo se attivo, e il valore che un record ha già resta tra le scelte.
   Dal kernel 1.26 le scelte dei campi collegati (FK e M2M, nei form, nelle righe, nell'API e nell'importazione) sono
   anche limitate a ciò che chi compila vede: i record che la `ModelView` del modello collegato gli mostra
   (`get_queryset`, con le regole del modulo e dei ruoli, anche se la lista non la apre) e, per gli utenti, quelli
   attivi, non esterni, dell'azienda corrente (non nelle viste `tra_aziende`). Il valore che un record salvato ha già
   resta tra le scelte; quello proposto dall'indirizzo di un record nuovo no (`core.viste.scelte`).
   Le migrazioni si generano con `ADDONS_FORCE=<slug> python manage.py makemigrations <slug>`
   (la variabile carica il modulo anche se non è ancora installato).
3. **Viste** — in `views.py`:
   ```python
   from core.viste import ModelView, register

   @register
   class AttivitaView(ModelView):
       model = Attivita
       list_display = ["titolo", "scadenza", "stato"]
       list_filter = ["stato"]
       search_fields = ["titolo"]
       form_layout = [("Generale", ["titolo", ("scadenza", "stato")])]   # tupla = campi affiancati
       company_field = "azienda"          # filtro e assegnazione automatica dell'azienda corrente
       actions = ["archivia"]             # metodi (self, request, queryset) -> messaggio
       buttons = ["segna_fatta"]          # metodi (self, request, obj) -> messaggio o HttpResponse; NonRiuscito
       api = True                         # /api/v1/<slug>/<vista>/

       def col_stato(self, obj): ...      # resa personalizzata di una colonna

       def url_altrove(self, request, pk): # chi apre il dettaglio (da una notifica) e non vede il record: dove lo trova
           ...                            # (es. «Il mio profilo» per i propri cedolini), o None per 404/403
   ```
   Il kernel genera sotto `/<slug>/` lista (ricerca, filtri, ordinamento, paginazione con
   HTMX), nuovo, dettaglio, modifica, elimina (modale), azioni e bottoni, con nomi URL
   `<slug>:<vista>_lista|_nuovo|_dettaglio|_modifica|_elimina|_azione|_bottone` e i permessi
   Django del modello.
   Un bottone (o un'azione) che non può fare l'operazione solleva `core.viste.azioni.NonRiuscito("motivo")` oppure
   lascia passare il `ValidationError` dei servizi, prima di scrivere o dentro una transazione sua (il kernel non ne
   apre una: il bottone può chiamare la rete): la pagina mostra il motivo in rosso e torna alla scheda, la API
   risponde 400 con il motivo e Ada riceve un errore (la proposta è «Non riuscita»). Un motivo restituito come testo
   comparirebbe come messaggio di successo, in verde. Con
   `metodo.chiede_testo = "Motivo del rifiuto (facoltativo)"` il bottone, prima di partire, apre una finestra con un
   campo di testo facoltativo; la vista lo legge con `core.viste.azioni.testo(request)`, che vale anche per la API
   (`{"testo": "..."}`) e per Ada (parametro `testo` di `esegui_bottone`). Con
   `metodo.chiede_conferma = "La chiave di adesso smette subito di valere."` (kernel 1.29) la finestra ha solo la
   frase, «Annulla» e il bottone, senza campo: per un bottone che va solo confermato. Dalla API e da Ada parte come un
   bottone senza testo (Ada lo propone e chi scrive lo conferma, come ogni scrittura). Un record che il ruolo potrebbe
   eliminare ma che adesso non si elimina (è usato altrove) lo dice `motivo_non_eliminabile(request, obj)` della vista:
   una frase con il motivo e che cosa fare, che «Elimina» mostra al posto della conferma, la API dà con 409 e Ada come
   errore. I riferimenti PROTECT e RESTRICT del database danno «altri dati vi fanno riferimento», anche dalla API (409,
   kernel 1.27).
   Pagine proprie: `urls.py` del modulo (montato sotto lo stesso prefisso)
   e template che estendono `core/base_app.html`. Dal kernel 1.2 `urls.py` può dichiarare anche
   `urlpatterns_radice`: indirizzi fuori dal prefisso, per i casi in cui il percorso lo fissa uno
   standard (`/.well-known/…`). Stanno alla radice senza namespace: nomi unici, e la vista controlla
   da sé se il modulo è acceso, perché i middleware dei moduli lì non arrivano.
4. **Gruppi, fixture, hook** — i gruppi del manifest si creano all'installazione (`app.*` =
   tutti i permessi dell'app); le fixture `data` sono i dati di partenza (pk fissi): si
   caricano all'installazione, per ogni modello solo se la sua tabella è vuota, e gli aggiornamenti non le
   ricaricano (dal kernel 1.28: prima le rimettevano come nel file a ogni aggiornamento); le righe nuove per gli
   impianti già installati le aggiunge `post_upgrade` con `get_or_create`, come Fiscale e Prodotti. Quelle `demo`
   solo con `--demo`; `hooks.py` può definire
   `post_install(modulo)`, `post_upgrade(modulo, da_versione)`, `pre_uninstall(modulo)` e
   `demo(modulo)` (solo con `--demo`, dopo le fixture: per i dati demo che citano record di altre app).
5. **Righe dei documenti** (one2many) — `inlines = [Inline(Riga, "documento", ["prodotto", "quantita"])]`
   nella `ModelView`: il form del documento ha la tabella delle righe con "Aggiungi riga" ed eliminazione
   (scelte filtrate per azienda), il dettaglio le mostra in sola lettura; `dopo_righe(request, obj)` è chiamato
   dopo il salvataggio (es. per ricalcolare i totali) e `totali(obj)` dà le voci sotto le righe.
6. **Sezioni su modelli altrui** — nel `ready()` dell'app:
   `core.registry.hooks.sezione_dettaglio("todo.Attivita", "mia_app/_sezione.html", order=50)` (`"*"` = il
   dettaglio di tutti i modelli). Per la barra in alto: `hooks.voce_testata("mia_app/_voce.html", order, permission)`.
   Per la pagina «In tasca» del telefono: `hooks.voce_tasca("Scansiona documento", "mia_app:scansiona", icona="search",
   permission="mia_app.add_documento", sotto="DDT e fatture", scorciatoia=True)`: la voce compare per chi ha il
   permesso, con l'app accesa e attiva per la sua azienda; con `scorciatoia=True` anche tra le scorciatoie dell'icona
   dell'app installata. `conta` è una funzione che riceve la richiesta e dà il numero del bollino. Dal kernel 1.26
   la voce compare solo a chi la pagina la può usare davvero: per una pagina di una `ModelView` (lista, nuovo…)
   valgono anche `has_view_permission`/`has_add_permission` della vista, e `condizione=funzione(request)` aggiunge
   un controllo del modulo (le voci del kernel, come «Timbra» e «Nuova nota spese», seguono le stesse regole).
   Per una pagina che deve aprirsi anche senza rete (uno scanner che tiene le foto nel telefono):
   `hooks.pagina_senza_rete("mia_app:scansiona", statici=["mia_app/scansiona.js", "mia_app/scansiona.css"])`. Il service
   worker ne tiene l'ultima copia sul dispositivo di chi l'ha aperta con la rete e la mostra quando la rete manca o
   tarda (anche all'avvio dell'app e dalle scorciatoie che portano lì); i dati raccolti senza rete li tiene la pagina e
   li invia lei quando la rete torna, rileggendo prima il token CSRF.
   Per cambiare le viste di altri moduli a ogni richiesta: `core.viste.personalizza.registra(funzione)`, dove
   `funzione(vista, request)` restituisce gli attributi da sovrascrivere (`list_display`, `form_layout`,
   `etichette`... vedi `ATTRIBUTI`); è il meccanismo usato da Studio.
7. **Test** — in `addons/<slug>/tests/`; per farli girare con la suite aggiungi lo slug a
   `ADDONS_FORCE` in `pytest.ini`.

## Servizi del kernel

Un'app li usa dichiarando attributi o chiamando una funzione: niente viste né template da scrivere.

| Servizio | Come si usa |
|---|---|
| **Chatter** | `ModelView.chatter = True`: pannello con messaggi, note interne, follower, allegati e attività nel dettaglio. `tracked_fields = ["stato", ...]` scrive le modifiche (da form e da API). Da codice: `core.chatter.scrivi(obj, utente, testo)`, `core.chatter.traccia(obj, vecchi, utente)` con `vecchi = core.chatter.valori(obj, campi)` letto prima. Chi può solo vedere il record scrive note interne, e messaggi ai soli follower; un messaggio che esce da AdaBox (agli indirizzi di `ModelView.destinatari_esterni` o a quelli scelti in «Anche a») richiede il permesso di modificare il record: senza, il pannello offre solo «Nota interna» e la risposta per email di quella persona entra come nota (`core.chatter.puo_scrivere_fuori`, kernel 1.24.1). |
| **Email** | I *messaggi* (non le note) partono per email ai follower, nel worker. Le risposte tornano nel chatter del record (vedi sotto). |
| **Attività** | Nel pannello: "Pianifica un'attività" (tipo, scadenza, assegnatario). Fatta → voce del chatter. `/attivita/` elenca le proprie; promemoria ogni mattina alle 07:00. Da codice: `core.attivita.pianifica(obj, tipo, utente, scadenza)`. |
| **Allegati** | Nel pannello, o `core.allegati.salva(obj, file, utente)`. File in `private/`, mai pubblici: si scaricano da `/allegati/<pk>/` solo con il permesso di vedere il record. |
| **Sequenze** | Manifest `"sequences": [{"codice": "todo.attivita", "formato": "ATT/{anno}/{numero:04d}", "azzera": "anno"}]` e `ModelView.sequence_field = ("numero", "todo.attivita")`; da codice `core.sequenze.prossimo(codice, azienda)`. |
| **Impostazioni** | Manifest `"settings": [{"chiave": "giorni_preavviso", "label": ..., "tipo": "intero", "default": 2, "per_azienda": True}]`: pagina `/impostazioni/` generata; si leggono con `core.parametri.leggi("todo.giorni_preavviso", azienda)`. Tipi: `testo`, `testo_lungo` (su più righe, con un'area di testo: informative e simili; kernel 1.26), `intero`, `decimale`, `booleano`, `scelta`, `data` e `segreto` (password, indirizzi con le credenziali: cifrato nel database, non si rilegge nella pagina, vuoto tiene quello salvato; serve il kernel 1.20). Interi e decimali accettano `"min"` e `"max"`, controllati dalla pagina (kernel 1.26). Salvando la pagina si scrivono solo le voci cambiate: quelle non toccate seguono il `default` del manifest anche quando una versione nuova lo cambia, e una voce che ha (o a cui si rimette) il valore che varrebbe senza, globale o di partenza, perde il valore salvato. |
| **Lavori** | `core.lavori.accoda("app.modulo.funzione", ritardo=0, **argomenti_json)`: eseguito dal worker, con tre tentativi (1, 5, 30 minuti). `/core/lavoro/` per il superuser. |
| **Pianificazioni** | Manifest `"cron": [{"nome": ..., "funzione": "todo.lavori.promemoria_scadenze", "ogni": "1d", "alle": "07:30"}]` (`ogni`: `15m`, `2h`, `1d`). Si attivano e disattivano dall'admin. |

### Worker

`python manage.py worker` esegue lavori e pianificazioni (in Docker è il servizio `worker`). Più worker in
parallelo funzionano su Postgres. In sviluppo `LAVORI_SINCRONI=True` (default con `DEBUG`) esegue i lavori subito,
nella richiesta: il worker serve solo per le pianificazioni. Quando cambiano i moduli installati il worker esce
da solo e Docker lo riavvia con il codice nuovo.

### Posta del chatter

- **Uscita**: `EMAIL_URL` (vedi Produzione) e `SITO_URL` (base dei link, es. `https://hub.cliente.it`).
- **Entrata**: una casella dedicata che accetti gli indirizzi con il `+` (`risposte+qualcosa@cliente.it` arriva in
  `risposte@cliente.it`): `EMAIL_RISPOSTE=risposte@cliente.it` e
  `IMAP_URL=imaps://risposte%40cliente.it:password@mail.cliente.it:993/INBOX`. Ogni 2 minuti il worker legge le
  email non lette e le abbina al record (per `In-Reply-To` o per il token firmato nell'indirizzo); il mittente
  deve essere un utente che vede il record. Esiti in `/core/email/`.

## Viste oltre la lista

Si dichiarano sulla `ModelView`; un selettore nella testata passa dall'una all'altra conservando ricerca e filtri.

```python
list_group_by = ["stato", "assegnatario", "scadenza:mese"]   # "Raggruppa per", con conteggi; date: :giorno :mese :anno
list_sum = ["ore"]                                          # totali per gruppo e in fondo (campi numerici)
campi_con_segno = ("imponibile", "totale")                  # importi che si sottraggono sulle righe di segno_meno…
segno_meno = Q(tipo="TD04")                                 # …in totali, grafici, pivot e risposte di Ada
kanban_group = "stato"                                      # colonne: scelte o FK; card trascinabili
kanban_fields = ["numero", "scadenza", "assegnatario"]
calendar_date = "scadenza"                                  # mese e settimana; clic su un giorno = nuovo
calendar_end = "fine"                                       # facoltativo: l'evento in tutti i giorni fino a lì
calendar_color = "stato"
graph = {"tipi": ["barre", "linee", "torta"], "misure": ["count", "sum:ore"], "per": ["stato", "scadenza:mese"]}
export_fields = None                                        # default: id + campi di list_display
import_key = "numero"                                       # l'import aggiorna i record con lo stesso numero;
                                                            # una tupla, es. ("progetto", "titolo"): tutti uguali
```

- **Filtri** (`list_filter`): per una relazione le opzioni sono i record collegati alle righe che chi guarda vede
  nella lista (come per i campi semplici), mai quelli di righe che non vede o di un'altra azienda; per un campo
  personalizzato «utente», gli utenti dell'azienda (kernel 1.26).
- **Raggruppa per**: `"campo:giorno"`, `"campo:mese"` e `"campo:anno"` per le date e le date con l'ora (il giorno nel
  fuso orario locale, scritto per esteso: «mercoledì 2 dicembre 2026»; `:giorno` dal kernel 1.26). Una parte
  sconosciuta non si offre.
- **Kanban**: spostare una card cambia il campo (permesso `change`) e lo traccia nel chatter; senza JavaScript
  ogni card ha un "Sposta".
- **Grafico**: aggregato nel DB e disegnato in SVG dal server, con la tabella dei dati sotto.
- **Export** (menu "Dati" della lista): Excel o CSV (`;`, virgola decimale, come lo apre Excel in italiano) delle
  righe filtrate, o di quelle selezionate. Oltre `EXPORT_SINCRONO_MAX` righe (5000) lo prepara il worker e il link
  arriva per email.
- **Import** (menu "Dati"): carica CSV o Excel, associa le colonne ai campi (proposta automatica), **prova a secco**
  con l'elenco degli errori per riga, poi importa tutto o niente. FK e tag si scrivono per nome, le scelte con la
  loro etichetta, le date come `gg/mm/aaaa`. Si associano anche i campi personalizzati dell'azienda (`prop_<nome>`,
  con la loro etichetta); aggiornando, quelli senza colonna nel file restano come sono. Oltre `IMPORT_SINCRONO_MAX`
  righe (1000) nel worker.

## Stampe PDF e campi personalizzati

**Report PDF.** Sulla vista: `reports = [{"nome": "Scheda attività", "template": "todo/report/attivita.html"}]`.
Il template estende `core/report/base.html` (A4, intestazione con logo e dati dell'azienda corrente, "Pagina N di M")
e riempie `{% block record %}` con `obj`: un record per pagina. Bottone nel dettaglio e "Stampa" sulle righe
selezionate della lista; `?html=1` mostra l'HTML per provare il layout. Oltre `REPORT_SINCRONO_MAX` record (20) il
PDF lo prepara il worker. I PDF li genera WeasyPrint, che richiede Pango: è nell'immagine Docker; dove manca la
stampa risponde 503 e i test che generano PDF si eseguono con `deploy/test-pdf.sh`.

**Campi personalizzati.** Il cliente aggiunge campi da `/core/campi/` (testo, numeri, data, Sì/No, scelta da elenco,
utente; obbligatori, in lista, filtrabili; per tutte le aziende o per una), senza migrazioni. Li accettano i modelli
con `core.mixins.ProprietaMixin` (valori nel JSON `proprieta`): compaiono nel form (dove il `form_layout` dice
`"@proprieta"`, altrimenti in "Altre informazioni"), nel dettaglio, nella lista, nei filtri e nell'API
(`"proprieta": {...}` in lettura e scrittura). Oggi li accettano `Azienda` e `todo.Attivita`.

## Le app

| App | Dipende da | Cosa fa |
|---|---|---|
| `todo` | — | app minima di riferimento del kernel (attività con scadenze) |
| `contatti` | — | anagrafica di aziende e persone, partita IVA e codice fiscale validati, codice SDI e PEC |
| `calendario` | contatti | eventi con inviti e file `.ics`, promemoria, eventi privati |
| `crm` | contatti | opportunità in pipeline (kanban per fase), valore atteso, lead convertibili in contatti |
| `helpdesk` | contatti | ticket con SLA per priorità; il cliente riceve i messaggi e risponde per email; ticket aperti dalle email all'indirizzo dell'helpdesk |
| `progetti` | contatti | progetti e compiti (kanban, calendario, avanzamento); ognuno vede i progetti di cui è membro |
| `timesheet` | progetti | ore su progetti e compiti, griglia settimanale, totali e analisi; ognuno vede le proprie ore |
| `ai` | — | assistente agentico: chat in diretta (home se installata), catalogo di provider e modelli con profili per compito, strumenti con i permessi dell'utente, licenza e tetto di spesa |
| `fiscale` | — | aliquote IVA con natura ed esigibilità, termini di pagamento a rate; calcolo di importi, riepilogo IVA e scadenze |
| `prodotti` | fiscale, contatti | beni e servizi con codice, unità, IVA, costo e prezzo; immagini e galleria, scheda e catalogo in PDF; varianti da attributi; più codici a barre, alternativi, codici dei clienti; listini a scaglioni di quantità |
| `vendite` | prodotti, contatti | preventivi e ordini con righe, listini, sconti e IVA; stampa, invio per email, conferma |
| `magazzino` | prodotti | movimenti e giacenze, consegne con DDT (scarico), ricevimenti (carico), rettifiche, scorte minime |
| `acquisti` | prodotti, contatti | ordini ai fornitori con costi e IVA; stampa, invio, conferma |
| `fatturazione` | vendite, fiscale | fatture e note di credito numerate all'emissione, scadenze e incassi, XML FatturaPA, registro IVA |
| `sdi` | fatturazione | fatture elettroniche allo SDI (validate con lo schema ufficiale; canale manuale, PEC o di prova) con notifiche; fatture dei fornitori dalla PEC o caricate (XML, p7m, zip), registrazione, pagamenti, registro IVA acquisti |
| `personale` | — | dipendenti e reparti, ferie e permessi richiesti dal dipendente e approvati dal responsabile, saldi annui, calendario delle assenze |
| `spese` | personale | note spese con ricevute e rimborsi chilometrici, approvazione del responsabile, rimborso, stampa |
| `studio` | — | adatta le viste senza programmare: colonne, filtri, ricerca, raggruppamenti, form, etichette, kanban; storico, esporta/importa |
| `documenti` | — | archivio per cartelle con permessi ereditati, anteprima, tag, cestino, zip; link pubblici a scadenza, richieste di documenti, cartelle che raccolgono gli allegati dei record |
| `discuss` | — | canali e messaggi diretti tra colleghi, menzioni, posta in arrivo (anche dal chatter), campanella in testata, email per i non letti |
| `sharepoint` | documenti | cartelle dei Documenti allineate con SharePoint (Microsoft 365) da SharePoint, verso SharePoint o nei due versi, con le sottocartelle |
| `previsioni` | — | in licenza: previsioni di vendite e magazzino con Timestral (servizio da configurare): date di esaurimento e di riordino per articolo, vendite per mese, prodotti e clienti, calcolate ogni notte; pagina Previsioni e widget della dashboard; lo strumento «previsione» di Ada e il tipo Previsione di Analisi |

`python manage.py modulo installa timesheet crm helpdesk calendario --demo --si` installa tutto, con le dipendenze
(contatti, progetti) e i dati dimostrativi. Chi installa un'app riceve il suo gruppo base; i gruppi "Responsabile"
danno anche i permessi speciali (`progetti.vedi_tutti_progetti`, `timesheet.vedi_tutte_ore`). I gruppi che finiscono
con "/ Chiosco" sono per un tablet (timbrature del Personale, visitatori della Reception): non li riceve il livello
«Lavoro» ma «Solo chiosco», che nei ruoli compare solo per i moduli che ne hanno uno (kernel 1.24.0).

Per l'helpdesk via email: casella delle risposte configurata (vedi "Posta del chatter"), un indirizzo dedicato
(es. `assistenza@cliente.it`) che arrivi nella stessa casella, e quell'indirizzo nel parametro "Indirizzo email
dell'helpdesk" in `/impostazioni/`.

### Il gestionale

`python manage.py modulo installa fatturazione magazzino acquisti --demo --si` installa il ciclo commerciale
completo. Il flusso: **prodotto → preventivo → ordine → consegna (DDT) → fattura → incasso**, e dal lato fornitori
**ordine d'acquisto → ricevimento**.

- Le app si parlano con segnali: con `magazzino` installato, la conferma di un ordine di vendita crea la consegna
  in bozza e quella di un ordine d'acquisto il ricevimento; senza, vendite e acquisti funzionano lo stesso.
- La giacenza è la somma dei movimenti; il parametro "Consenti giacenze negative" in `/impostazioni/` decide se una
  consegna può spedire più di quanto c'è.
- Numeri: preventivi `PV/anno/n` alla creazione, ordini `OV/anno/n` alla conferma, DDT alla spedizione, fatture
  `n/anno` solo all'**emissione** (le bozze non consumano numeri; le note di credito usano la stessa sequenza e
  la data deve seguire quella dell'ultima fattura emessa). Una fattura emessa non si modifica: si storna con una
  nota di credito.
- Fattura elettronica: in `/fatturazione/dati/` regime fiscale, IBAN e REA dell'azienda (con partita IVA e
  indirizzo nella sua anagrafica); il bottone "Fattura elettronica (XML)" di una fattura emessa scarica
  `IT<partita IVA>_<progressivo>.xml` in formato FPR12. L'invio allo SDI non è incluso (modulo `sdi` a parte).
- Il registro IVA delle vendite (`/fatturazione/registro-iva/`) riepiloga per mese o anno, anche in CSV.

### SDI, personale, note spese

- **SDI** (`/sdi/`): il canale si sceglie per azienda in `/impostazioni/`.
  - **manuale** (default): dalla fattura emessa "Invia allo SDI" prepara l'XML, lo si carica sul portale
    "Fatture e Corrispettivi", si segna come caricato e si caricano qui le notifiche ricevute (anche in zip);
  - **PEC**: indirizzo, server SMTP e casella IMAP della PEC aziendale; un lavoro pianificato legge la casella
    ogni 15 minuti (serve il worker). L'indirizzo dello SDI comunicato nella prima ricevuta si memorizza da solo;
  - **prova**: simula la consegna, solo per demo e test.
  Ogni XML si valida con lo schema FatturaPA 1.2.2 (copia locale in `addons/sdi/schemi/`, serve `lxml`) prima
  di partire. Dopo uno scarto si corregge e si reinvia con un nuovo progressivo. Le fatture dei fornitori
  arrivano dalla stessa PEC o si caricano (XML, `.p7m` estratto con `openssl`, zip): il fornitore si riconosce
  o si crea dalla partita IVA; si registrano, si pagano per scadenza e finiscono nel registro IVA acquisti.
  Le credenziali PEC stanno nei parametri del database: proteggere l'accesso a `/impostazioni/`.
- **Personale**: ogni dipendente collegato a un utente chiede ferie e permessi da "Le mie assenze"; approva il
  suo responsabile (o quello del reparto) o chi ha "vede tutte le assenze". I giorni si contano lavorativi, senza
  festività nazionali (Pasqua compresa); le spettanze dell'anno sono in proporzione al periodo lavorato.
- **Note spese**: ricevuta obbligatoria e limite per categoria; il rimborso chilometrico calcola km × tariffa.
  Il responsabile approva, l'amministrazione ("vede tutte le note") segna il rimborso.

### Studio, Documenti, Discuss

- **Studio** (`/studio/`, superuser o gruppo "Studio / Amministratore"): per ogni vista si scelgono e ordinano
  (trascinando) colonne, filtri, campi di ricerca, raggruppamenti, totali, ordinamento, righe per pagina, il layout
  del form (sezioni, righe, campi affiancati, singoli campi personalizzati) e le etichette. Si salvano solo le
  differenze dall'originale, così il resto segue gli aggiornamenti del modulo; i campi che un aggiornamento toglie
  si ignorano. Ogni salvataggio tiene la versione precedente (ultime 20); "Esporta" e "Importa" portano tutte le
  personalizzazioni e i campi personalizzati globali da un'istanza all'altra.
- **Documenti** (`/documenti/`): i gruppi vuoti di una cartella ereditano quelli della madre (in cima: tutti gli
  utenti dell'app); il gruppo "Responsabile" vede tutto. Una cartella collegata a un tipo di record (es. le
  fatture) raccoglie gli allegati caricati sui suoi record, senza copiarli. I link pubblici
  (`/documenti/condivisi/<token>/`) scadono, si revocano, registrano ogni accesso e hanno un limite di 60
  richieste al minuto per IP (serve una cache condivisa, es. Redis, con più processi gunicorn).
- **Discuss** (`/discuss/`): la conversazione aperta si aggiorna ogni 3 secondi e la campanella ogni 30 (niente
  websocket). All'installazione tutti entrano nel canale «generale». Le menzioni (`@username`) e i messaggi
  diretti non letti da 15 minuti arrivano per email (lavoro pianificato ogni 10 minuti: serve il worker).

### Assistenza clienti (software house)

Spec `docs/superpowers/specs/2026-10-29-adabox-hub-assistenza-software-design.md`. Modulo `assistenza` (dipende da
Helpdesk e Progetti, che restano installabili da soli).

- **Supporto per progetto** (Assistenza → Supporto dei progetti, o «Attivala» dalla scheda del progetto): team
  dell'helpdesk, responsabile, contratto, siti ammessi per il widget. Un ticket del progetto va al suo team e al
  responsabile (senza responsabile: al membro con meno ticket aperti); un ticket via email o creato a mano va al
  progetto del cliente se ne ha uno solo con assistenza. Le scelte fatte a mano non si toccano.
- **Contratti SLA**: politiche con ore di prima risposta e di risoluzione per priorità, sulle ore lavorative
  (giorni e fascia oraria) o sulle 24 ore; il contratto valido del cliente (o dell'azienda della persona) fissa le
  scadenze del ticket; la prima risposta è il primo messaggio pubblico di un interno.
- **Widget** per le applicazioni web dei clienti: lo snippet con la chiave sta nella scheda del supporto.
  Bottone «Segnala un problema», dati tecnici automatici (pagina, browser, schermo, versione, ultimi errori),
  screenshot da file o catturato; endpoint `/assistenza/widget/<chiave>/` con CORS sui siti ammessi, 10 segnalazioni
  l'ora per indirizzo, campo esca. Il segnalante riceve un'email con il numero.
- **Portale clienti** (`/assistenza/portale/`): dalla scheda del contatto «Invita al portale» (email con il link per
  scegliere la password); il cliente vede ticket e progetti della sua azienda, apre segnalazioni, risponde e allega
  file; vede solo i messaggi pubblici. Gli utenti esterni (`ProfiloUtente.esterno`) non raggiungono le pagine interne,
  le API né l'admin. Password dimenticata da `/accounts/password_reset/`.
- **Ticket → compito**: «Crea compito di sviluppo» dal ticket; quando il compito arriva in una fase chiusa il cliente
  riceve un messaggio e il ticket passa a «Risolto»; quando esce la versione che contiene il compito riceve un altro
  messaggio. Un ticket di tipo bug diventa un compito di tipo Bug.

### Progetti software, Qualità e GitHub

Piano `docs/superpowers/plans/2026-10-29-adabox-hub-sviluppo-fasi-2-3.md`.

- **Progetti 1.1** (servono a ogni progetto): tipi di lavoro configurabili (Funzionalità, Bug, Miglioramento,
  Attività), punti di stima, milestone con avanzamento, dipendenze «bloccato da» (niente cicli; un compito bloccato
  non si completa dal form, dal bottone né dal kanban), sprint con burndown e «Chiudi lo sprint» che sposta i compiti
  aperti nello sprint successivo, rilasci con note generate dai compiti completati e «Rilascia» (segnale
  `progetti.segnali.rilascio_pubblicato`), budget di ore del progetto con avviso nel chatter all'80% e al 100% delle
  ore del timesheet. Aggancio del kernel `ModelView.kanban_vietato(request, obj)` per rifiutare uno spostamento.
- **Qualità** (modulo `qualita`, dipende da Progetti): ambienti (sviluppo, collaudo, produzione) con la versione
  installata, casi di test (area, precondizioni, passi, risultato atteso), collaudi per rilascio e ambiente con tutti
  i casi attivi, pagina «Esegui i test» con esito e note per caso, «Apri difetto» da un caso fallito (compito Bug nel
  rilascio, con passi e risultato), esito dei collaudi sulla scheda del rilascio.
- **GitHub** (modulo `github`, dipende da Progetti): un repository per progetto; webhook `/github/webhook/<id>/`
  firmato con il segreto della scheda (eventi push, pull request, issues, release). `ADA-123` (prefisso nelle
  Impostazioni) in un commit, nel titolo o nel ramo di una pull request collega il compito 123 del progetto; una pull
  request unita completa i compiti citati (se non bloccati e se il repository lo prevede); un tag `v2.4.0` pubblicato
  come release pubblica il rilascio 2.4.0. Con un token (salvato cifrato) «Crea issue su GitHub» dal compito.

### Spazi di lavoro dei Documenti

Spec `docs/superpowers/specs/2026-10-29-adabox-hub-documenti-spazi-design.md`.

- **Spazi personali** (ogni utente ne ha uno, «Il mio spazio», creato al primo accesso, e può crearne altri) e
  **spazi condivisi** (li crea chi ha «Crea spazi condivisi»; membri con ruolo lettura, scrittura o gestione).
  Le cartelle senza spazio sono l'archivio aziendale di prima, con i permessi per gruppi. I responsabili dei
  documenti vedono anche gli spazi personali, se l'azienda lo stabilisce (impostazione, default sì).
- **Quote** in MB nelle impostazioni dell'azienda: spazio totale dell'azienda, quota di default di ogni utente per
  i suoi spazi personali (diversa per utente in Documenti → Quote), quota di ogni spazio condiviso (Documenti →
  Spazi, la fissa un responsabile). Contano documenti, versioni e cestino; un caricamento o uno spostamento oltre
  quota si rifiuta dicendo quale quota è piena.
- **Dimensione massima di un file** per azienda (default 20 MB) entro il tetto del server `DOCUMENTI_FILE_MAX_MB`
  (default 200; nginx accetta fino a 512 MB). Gli allegati dei record restano a `ALLEGATI_MAX_MB`.
- **Versioni**: un file con lo stesso nome nella stessa cartella diventa la versione nuova del documento; si
  tengono le ultime N (impostazione, default 10), si scaricano e si ripristinano dall'anteprima.

### SharePoint

Il modulo `sharepoint` (dipende da `documenti`) tiene una cartella dei Documenti allineata con una cartella di una
raccolta documenti di SharePoint, attraverso Microsoft Graph. Ogni collegamento sceglie la cartella, il verso (da
SharePoint, verso SharePoint, nei due versi) e la modalità: **prova** risponde una SharePoint finta con lo stesso
formato, senza uscire in rete, con i bottoni «Simula un file nuovo» e «Simula una modifica».

- **Giro ogni 15 minuti** (cron) e «Sincronizza ora»: si legge l'albero della cartella su SharePoint, si copia qui ciò
  che è nuovo o cambiato (cTag), poi si scrive là ciò che è cambiato in adabox (versione del documento). Le
  sottocartelle diventano cartelle con lo stesso nome, nei due sensi.
- **Conflitti**: se un file cambia da entrambe le parti vince SharePoint, e il file di adabox resta tra le versioni
  precedenti del documento. Un file rinominato o spostato da una parte si rinomina o si sposta dall'altra.
- **Cancellazioni**: un file tolto da SharePoint finisce nel cestino dei Documenti; su SharePoint non si cancella mai
  nulla. Valgono la dimensione massima e le quote dei Documenti.
- **Collegamento vero**: un'app registrata in Microsoft Entra ID con un client secret e i permessi applicativi di
  Microsoft Graph `Sites.Selected` (l'amministratore concede all'app la scrittura sul solo sito) oppure
  `Sites.ReadWrite.All`. Nel collegamento: indirizzo del sito, raccolta (vuoto = quella predefinita), cartella,
  tenant, client id e client secret (cifrato, non si rilegge). Le chiamate vanno solo a `graph.microsoft.com` e
  `login.microsoftonline.com`; download e caricamenti grandi solo verso indirizzi https di Microsoft.

### Assistente AI

Spec `docs/superpowers/specs/2026-10-29-adabox-hub-modulo-ai-design.md`; fasi AI-1 (fondamenta), AI-2 (strumenti
dalle app), AI-3 (proattività), AI-4 (conoscenza), AI-5 (fiducia), AI-6 (specialisti) e AI-7 (agenti e qualità)
completate.

- **Configurazione** (gruppo «AI / Amministratore»):
  - in `/ai/provider/` i fornitori dei modelli, ognuno con la sua chiave API, salvata cifrata con `CHIAVE_CIFRATURA`
    o, se manca, con una chiave derivata da `SECRET_KEY`; in `/ai/chiavi/` una chiave diversa per azienda. I tipi:
    **Anthropic** (Claude), **OpenAI** (GPT), **Google** (Gemini), **Mistral**, «compatibile OpenAI» e il modello
    finto. Per i primi quattro basta la chiave: l'indirizzo è il loro. «Scegli dal catalogo» legge i modelli da
    OpenAI, Gemini, Mistral e dagli endpoint compatibili; i prezzi che il fornitore non dà si scrivono nel modello;
  - in `/ai/modelli/` modelli e prezzi (all'installazione: Claude Haiku, Sonnet e Opus 5.5);
  - in `/ai/profili/` quale catena di modelli usa ogni compito (chat, titoli, riassunti, pianificate,
    classificazione), anche per singola app o azienda. Il modello successivo della catena entra solo se il
    precedente fallisce prima di rispondere;
  - Ollama, OpenRouter e vLLM si aggiungono come provider «compatibile OpenAI» con il loro URL. Ciò che distingue i
    fornitori sta in `gateway/openai_compat.py`: OpenAI vuole `max_completion_tokens`; Gemini, dalla serie 3, mette
    una firma del ragionamento sulle chiamate agli strumenti e la rivuole identica nei turni successivi (il gateway la
    conserva e la rimanda solo a lui). OpenAI e Gemini sono provati con risposte simulate, non con i servizi veri;
  - quale fornitore risponde in chat lo decide chi amministra: i modelli con il livello «Veloce» e «Avanzato», e la
    catena del profilo come riserva. Così un piano può offrire Claude, GPT, Gemini o Mistral con un solo abbonamento.
- **Licenza**:
  - si carica in `/ai/licenza/` il file JSON firmato da ICHNOBYTE con
    `python manage.py ai_licenza --chiave privata.pem --cliente ... --scadenza AAAA-MM-GG --utenti N`;
  - la firma si verifica con `MODULI_CHIAVI_FIDATE`, le stesse chiavi dei pacchetti;
  - in sviluppo `AI_LICENZA_SVILUPPO=True` simula una licenza;
  - le **funzioni** comprese (`--funzioni memoria,ricerca_web`; senza, tutte) decidono la versione dell'assistente:
    scelta del modello, ricerca sul web, memoria, aree di lavoro, pianificate, ricerca nei documenti, modifiche ai
    dati, documenti, grafici, assistenti ed esperti, previsioni, MCP, voce. Ciò che ognuna spegne è in
    `addons/ai/funzioni.py`; la pagina `/ai/licenza/` le elenca. Vedi «Funzioni attivabili dei moduli»;
  - la pagina **Strumenti** (`/ai/strumenti/`) elenca gli strumenti di Ada con funzione, app, rischio e se sono
    disponibili (se no, perché). Si spengono per l'azienda (permesso `ai.change_strumentospento`) o per tutta
    l'istanza (Global Admin); spegnere toglie e basta, e a quale funzione appartiene uno strumento resta nel codice;
  - il tetto di spesa mensile per azienda (default 50 $) e la soglia dell'avviso agli amministratori stanno in
    `/impostazioni/`. I consumi di ogni chiamata sono in `/ai/consumi/`: non si eliminano, e i turni di una chat
    eliminata restano come righe di costo senza più contenuto;
  - la **formula** della licenza dice come si vende l'assistente. «propria»: la chiave è del cliente, come finora.
    «inclusa»: l'assistente è nel canone, con una quota mensile per utente e per istanza. «consumo»: si fattura
    l'utilizzo, con un tetto facoltativo. Le quote contano il costo sui provider **forniti con il piano**
    (`Provider.gestito`): la chiave è di chi vende, provider, modelli e prezzi li cambia solo il Global Admin, e la
    chiave dell'azienda lì non vale. A quota finita quei modelli escono dalla catena (`ai.limiti.ammessi`) fino al
    primo del mese e restano quelli con una chiave dell'azienda o locali, se ci sono; la chat avvisa dall'80%. Senza
    portale: `ai_licenza --formula inclusa --quota-utente 5 --quota-istanza 200`. Le formule «inclusa» e «consumo»
    sono affidabili solo sulle istanze ospitate: su un server del cliente la chiave e i contatori sono in mano sua.
- **Come funziona**:
  - ogni domanda è un turno eseguito in un thread (o nel processo con `AI_TURNI_SINCRONI=True`);
  - il contesto del modello si ricostruisce dal log degli eventi, in sola aggiunta: i blocchi di ragionamento
    di Claude tornano invariati;
  - il prompt di sistema è stabile e la cache del prefisso è attiva. Data, utente e azienda viaggiano nel
    messaggio dell'utente;
  - budget per turno: 12 passi, 300 secondi, 0,50 $;
  - lo streaming è Server-Sent Events su `/ai/flusso/<turno>/` e riprende da dove era rimasto se la connessione
    cade.
- **Strumenti dalle app** (AI-2):
  - letture generiche con la vista come argomento (`vendite.ordini`): `elenco_viste`, `descrivi_vista`,
    `cerca_record`, `leggi_record`, `aggrega_record`. Usano le `ModelView` con l'utente e l'azienda di chi chiede,
    comprese le personalizzazioni di Studio; i campi sensibili (password, chiavi, token, segreti) sono esclusi;
  - scritture: `crea_record` (anche con le righe del documento), `modifica_record`, `elimina_record`,
    `esegui_bottone` (con `testo` per i bottoni che lo chiedono, es. il motivo di un rifiuto), `esegui_azione`,
    `pianifica_attivita`. Non eseguono nulla: preparano una **proposta**
    validata con lo stesso form del browser, mostrata sotto la risposta con «Conferma» / «Annulla». Alla conferma
    si esegue l'operazione salvata, con i permessi ricontrollati; si rifiuta se è passato più di un giorno o se
    il record è cambiato nel frattempo. Le irreversibili chiedono anche una spunta. L'esito finisce nel chatter
    del record e arriva al modello nel messaggio successivo;
  - nei bottoni e nelle azioni delle `ModelView`, l'attributo `rischio = "irreversibile"` (invio, emissione,
    conferma con numero, movimenti di magazzino) e `ai = False` (download, stampe) come `short_description`;
  - un bottone che non fa l'operazione ma porta alla pagina dove si completa (il rimborso con la banca o la cassa)
    restituisce `core.viste.azioni.da_completare(testo, "app:pagina", pk=...)`: il browser ci va, Ada e la API (409)
    rispondono che non è fatto, con `testo` e l'indirizzo, invece di «Fatto» (kernel 1.23.3);
  - un bottone o un'azione che non riesce (`NonRiuscito` o `ValidationError`) dà un errore dello strumento: la
    proposta è «Non riuscita» con il motivo, niente resta scritto e nel chatter non compare la nota dell'assistente.
    `elimina_record` dà il motivo di `motivo_non_eliminabile` invece di proporre l'eliminazione (kernel 1.27);
  - `grafico` (barre, linee, torta) e `tabella`: il modello scrive solo la specifica, i dati li calcola il
    database e il disegno lo fa il kernel in SVG. Si salvano con la stella, si riaprono con i dati di oggi in
    `/ai/artifact/<id>/` e si esportano in CSV;
  - le app aggiungono strumenti propri con la chiave `"ai": "<app>.ai"` del manifest (un modulo che chiama
    `registra`); esempio `calendario.ai` con `calendario_agenda`.
- **Attività pianificate** (AI-3):
  - «ogni lunedì alle 8 mandami gli ordini aperti» in chat diventa, dopo la conferma, un'attività che l'assistente
    esegue da solo con i permessi di chi l'ha chiesta (strumento `crea_pianificata`; `preset=riepilogo_mattino`
    per il riepilogo della giornata). Ricorrenze: giorni della settimana, un giorno del mese, ogni N ore, N minuti
    prima di ogni evento del calendario (una volta per evento);
  - le gestisce la pagina **Pianificate** (`/ai/pianificate/`): ognuno le proprie, gli amministratori tutte;
    bottoni «Esegui ora», «Sospendi», «Riattiva»;
  - il worker le controlla ogni minuto (voce `cron` del manifest) e le esegue con il profilo «Attività
    pianificate» e il tetto di spesa dell'azienda. Dopo 3 esecuzioni non riuscite di fila la pianificazione si
    sospende e il proprietario riceve un'email;
  - il risultato va sempre nella conversazione della pianificazione (grafici e tabelle compresi) e, se scelto, in
    Discuss come messaggio diretto dell'utente di sistema `assistente-ai` (non attivo, senza password) e per email.
    I link assoluti usano `SITO_URL`;
  - le modifiche ai dati restano proposte da confermare nella conversazione.
- **Conoscenza** (AI-4):
  - `cerca_conoscenza` cerca nel testo dei documenti (PDF, Word, Excel, CSV, testo), nelle note e nei messaggi del
    chatter e nei campi di testo dei record, e restituisce estratti numerati da citare come link. I risultati
    passano dalla `ModelView` della fonte: l'utente vede solo quello che vedrebbe nell'interfaccia (anche le
    cartelle dei Documenti). `leggi_documento` legge un documento a pagine, `leggi_foglio` le righe di un
    Excel/CSV;
  - l'indice (`Frammento`) si aggiorna da solo: un documento caricato, salvato come nuova versione, rinominato,
    spostato o cestinato si reindicizza subito (lavoro in background dopo il salvataggio, segnale
    `documenti_cambiati` per le modifiche di massa); il giro completo su record, note e documenti segue
    l'impostazione «Indicizzazione programmata» (ogni 5, 10, 30 minuti, ogni ora, di notte dopo le 2, mai; il
    worker controlla ogni 5 minuti); a mano `python manage.py ai_indicizza`. Solo i testi cambiati si ricalcolano;
  - ricerca semantica con il servizio di embedding indicato in `/impostazioni/` → «URL del servizio di
    embedding» (EmbeddingGemma 2 di adabox, vettori a 256 dimensioni); senza, solo per parole chiave. Per
    raggiungere i servizi di adabox sullo stesso server: `deploy/compose.servizi-adabox.yml` come
    `docker-compose.override.yml`;
  - punteggio: 0,8 × coseno + 0,2 × quota delle parole della domanda che il frammento contiene. Le parole sono
    ridotte alla radice italiana con lo stesso algoritmo della full-text di PostgreSQL (`ai/radici.py`, Snowball:
    «fatture» trova «fattura») e i codici restano interi («OV/2026/0040»); si calcolano all'indicizzazione nel
    campo `Frammento.parole`. La full-text di Postgres da sola, o unita ai vettori per posizione (RRF), su una
    misura del 2026-12-03 trovava meno cose pertinenti di questa unione;
  - i vettori stanno nel database e, per azienda, in memoria in ogni processo (si ricaricano quando l'indice
    cambia); si confrontano con numpy, che c'è nell'immagine con i requisiti dei documenti, altrimenti in Python.
    Su ~50.000 frammenti una ricerca richiede circa 0,1 s (prima 1,4 s); pgvector resta un passo possibile.
  - campi strutturati per i filtri di `cerca_conoscenza` (`dal`, `al`, `cliente`, `tipo_documento`), compilati
    all'indicizzazione senza toccare i vettori: la data (record: il campo del calendario della vista, poi quello per
    cui raggruppa per giorno, mese o anno, poi `data`, `inizio`, `dal`, poi la data di creazione; note: quando sono
    scritte; documenti: il caricamento), il cliente o fornitore (record: il collegamento diretto a un contatto, prima
    `cliente`, `fornitore`, `contatto`, altrimenti a un passo, come il cliente del progetto di un compito, o a due
    lungo collegamenti obbligatori, come il cliente della fattura di un incasso; il contatto stesso; note e documenti
    allegati: quello del loro record) e, per i documenti, cartella e tag. Il filtro per
    cliente cerca il nome, il codice o l'id tra i contatti che l'utente vede e prende anche le persone delle aziende
    trovate. Si filtra nel database, poi la classifica;
  - la classifica si taglia dopo i permessi e l'app della chat: i candidati si scorrono in ordine di punteggio, a
    finestre di 200, con una query per tipo di record, finché non ci sono abbastanza risultati visibili;
  - i PDF si indicizzano pagina per pagina: ogni frammento ha la sua pagina, la citazione apre il documento con
    l'anteprima su quella pagina (`?pagina=N`), `leggi_documento` segna «[pagina N]» e con `pagina_pdf` parte da
    una pagina;
  - `IndiceDocumento` dice com'è andata per ogni documento (indicizzato, in parte, scansione senza testo, tipo non
    letto, file rotto o protetto): nella scheda del documento («Per l'assistente») e in Assistente AI → «Indice dei
    documenti», con i soli documenti che l'utente vede;
  - con l'impostazione «Riassunto di ogni documento nell'indice» (spenta di default) il profilo «Riassunti» scrive
    il riassunto di ogni documento caricato o cambiato; diventa un frammento in più, con la visibilità del
    documento. Un tentativo fallito non si ripete finché il testo non cambia; il giro programmato mette in coda
    al massimo 10 documenti arretrati per volta;
  - verifica delle citazioni (`ai/verifica.py`, impostazione «Verifica delle citazioni dei documenti», accesa):
    a fine turno ogni frase che cita un estratto di `cerca_conoscenza` o un documento letto si confronta con il
    testo citato, prima in locale (parole, numeri, vicinanza dei vettori), poi solo per i casi dubbi con il
    profilo «Classificazione». Sotto la risposta «N su M citazioni verificate» con le frasi non sostenute o
    incerte e il motivo; la risposta non si riscrive;
  - in chat il clic su una citazione (o su una frase da controllare) apre accanto il testo della fonte con il
    passaggio citato evidenziato (`ai/fonti_citate.py`, `/ai/fonte/<messaggio>/?url=`): il documento intero, per
    pagine nei PDF, oppure i testi del record o della pagina wiki. Solo link restituiti dagli strumenti nel turno, con
    i permessi di chi guarda; Ctrl+clic apre il link come prima;
  - «Fai dimenticare ad Ada» (`ai/oblio.py`, permesso `ai.add_obliodocumento`): nella scheda del documento lo esclude
    dall'indice (anche se cambia, finché non lo si riammette), toglie le sue letture dalle chat di tutti gli utenti,
    sostituisce le risposte di quei turni con una nota e cancella i riassunti di quelle chat; registro in Assistente
    AI → «Documenti dimenticati», senza il testo. Restano fuori memorie degli utenti, chat esterne, fornitori dei
    modelli e backup. I turni di servizio (riassunti dei documenti, verifica) tengono il costo ma non il testo;
  - `python manage.py ai_eval --ricerca --file domande.json` misura la sola ricerca ({domanda, fonte}: posizione
    del primo risultato con quel titolo), senza modello; nelle domande d'oro `fonte` e `citazioni_verificate`.
- **Fiducia** (AI-5):
  - con l'URL del servizio `adabox-pii` nelle impostazioni («URL del servizio di protezione dei dati personali»)
    ai modelli **non locali** i dati personali arrivano come segnaposto (`[FULLNAME_1]`, `[IBAN_1]`...), stabili
    per conversazione; risposta, streaming e argomenti degli strumenti tornano in chiaro prima di arrivare
    all'utente, al log e agli strumenti. La politica è per anello della catena: i modelli locali ricevono il testo
    in chiaro. Se il servizio non risponde, a quell'anello non parte nulla (si passa al successivo, altrimenti un
    messaggio chiaro). Anche i titoli delle chat passano dalla protezione; il gateway la applica di default;
  - categorie non mascherate (date, ore, importi, età, genere: servono ai calcoli) nelle impostazioni;
  - sotto ogni risposta la provenienza, calcolata dal codice: letture dal gestionale, dati personali protetti,
    numeri della risposta che non compaiono nei dati letti (avviso, non blocco), modello e costo per chi vede i
    consumi;
  - «Registro modifiche» (`/ai/registro/`, amministratori): ogni proposta dell'assistente con utente, azienda,
    operazione, argomenti ed esito.
  - **Fonti riservate** (`ai/riservatezza.py`): ciò che non deve arrivare a un modello cloud, nemmeno pseudonimizzato
    (prezzi, clausole, dati del personale), si segna come riservato. Tre modi: le **app riservate** dell'azienda
    (impostazione `ai.app_riservate`, slug separati da virgola), le **cartelle dei Documenti** con «riservata per
    l'assistente» (vale anche per le sottocartelle) e la **singola chat** («Rendi riservata» nella riga del titolo).
    Quando uno strumento legge una fonte riservata, la chat diventa riservata per sempre e da lì ogni chiamata usa solo
    modelli con provider **locale**: le risposte, il titolo, il riassunto delle chat lunghe, la verifica delle
    citazioni, gli esperti (che ereditano e riportano la riservatezza) e il riassunto dei documenti riservati. Se la
    catena non ha un modello locale si usa uno locale attivo dell'istanza; se non ce n'è nessuno il turno si ferma con
    un messaggio e non parte nulla. In chat e sotto le risposte compare «Riservata · solo modelli locali». Il
    connettore verso le chat esterne rifiuta le letture riservate e toglie i risultati riservati dalle ricerche.
    Che un provider sia «locale» lo decide solo il Global Admin, e solo per un indirizzo della rete interna: a un
    provider locale i dati personali arrivano senza mascheramento.
    Limiti del primo giro: le aree di lavoro non si segnano ancora come riservate; con almeno un'app riservata, la
    lettura di una pagina di Analisi conta come riservata (può mostrare dati di ogni app).
- **Specialisti** (AI-6), facoltativi, attivi solo con l'URL del servizio nelle impostazioni:
  - `classifica`: probabilità dal decisore locale (sì/no, scelta, punteggio). Senza esempi addestrati sono solo
    indicative: per questo sul server di sviluppo resta spento.
  - Le previsioni non sono più uno specialista dell'assistente: lo strumento `previsione` (storia dai dati con i
    permessi dell'utente, numeri dal servizio Timestral, mediana e fascia 10-90 %, anche per gruppo) è del modulo
    `previsioni`, in licenza. I pesi di Timestral sono sotto «Modified MIT License» di Mistral AI: uso commerciale
    ammesso con l'avviso e il testo della licenza, non oltre 20 milioni di dollari di ricavi al mese (note di rilascio
    del 2026-11-25).
- **Agenti e qualità** (AI-7):
  - «Assistenti» (`/ai/assistenti/`): nome, descrizione, app, istruzioni aggiunte al prompt, strumenti ammessi,
    profilo dei modelli, gruppi ammessi, domande d'oro. La chat limitata a un'app usa l'assistente di quell'app,
    le altre quello predefinito;
  - esperti: l'assistente principale consulta gli altri assistenti con `chiedi_esperto` (conversazione interna,
    un livello, sola lettura: le modifiche restano proposte del principale);
  - conversazioni lunghe: oltre ~150.000 caratteri la parte conclusa diventa un riassunto strutturato (evento
    `riassunto`, il log non si riscrive);
  - `python manage.py ai_eval` valuta le domande d'oro (`addons/ai/valutazione/domande.json` o quelle di un
    assistente con `--assistente`) con il modello vero e ne riporta esito, passi e costo, più mediana e 90° percentile
    dei secondi; `--copioni` usa il modello finto (in CI, nei test); `--modello <id_api>` fa rispondere a tutte le
    domande un solo modello, per confrontarli. Una domanda può chiedere il numero esatto di una misura
    (`"misura": {"nome", "periodo", ...}`: la valutazione lo calcola e lo cerca nella risposta, e nei copioni
    `{valore}` diventa quel numero) e un tetto di passi (`"passi_massimi"`). Le proposte create durante la
    valutazione si annullano.
- **Misure aziendali** (`core/misure.py`): i numeri che un'azienda chiama per nome hanno una definizione fissata nel
  codice, uguale per Ada, la dashboard, Analisi e le chat esterne. Il fatturato è l'imponibile delle fatture emesse
  meno le note di credito, non la somma che sceglie il modello.
  - le dichiarano le app con la chiave `"misure": "<app>.misure"` del manifest (un modulo che chiama `registra`).
    Una misura **aggregata** è fatta di componenti `{vista, misura, filtri, segno}` sulle `ModelView`, quindi con i
    permessi, l'azienda e le regole di chi chiede; una **calcolata** è una funzione (i prodotti sotto scorta).
    `filtri_dinamici(request, di)` aggiunge filtri che dipendono da chi chiede o da oggi;
  - quelle di partenza: `fatturazione.fatturato`, `fatture_emesse`, `da_incassare`, `scaduto`, `incassato`;
    `vendite.ordinato`, `preventivi_aperti`, `valore_preventivi_aperti`; `acquisti.acquistato`;
    `magazzino.sotto_scorta`; `calendario.appuntamenti` (di default quelli dell'utente). «Vendite» è il fatturato;
  - le dashboard della Fatturazione e del Magazzino usano le stesse misure: se un ruolo non vede un campo di una
    misura, la scheda dice «non disponibile»;
  - Ada usa lo strumento `misura` (periodo, raggruppamento, primi N, confronto con il periodo prima o con lo stesso
    tratto dell'anno prima) e `misura_aziendale` in `grafico`, `previsione` e `analisi_salva_grafico`. Un periodo
    detto a parole («quest'anno») resta relativo anche nei grafici salvati; un anno o date precise restano fissi.
    L'elenco delle misure installate è nel prompt di sistema (cambia solo con i moduli: la cache regge);
  - sotto la risposta il chip «N numeri usati»: valore, periodo, definizione e il link alla lista filtrata dei record,
    calcolati dal codice;
  - nelle chat esterne (connettore) lo strumento si chiama «Misure aziendali» e porta l'elenco nella descrizione;
  - `aggrega_record` e `grafico` hanno anche `ordina` (`-valore`) e `primi` (i primi N, con «Altro» nei grafici);
    `tabella` con `per` e `misura` fa una tabella raggruppata;
  - per le demo conviene un modello rapido come «Veloce» (Claude Haiku 5.5 è stato il più rapido a novembre 2026):
    si sceglie in `/ai/modelli/`.
- **Produzione**: lo streaming lo serve il servizio `stream` del compose (uvicorn, ASGI), e nginx gli instrada
  `/ai/flusso/`; il resto resta su gunicorn (WSGI). Quando cambiano i moduli installati, `stream` risponde 503 e
  si riavvia da solo, come il worker.

### Chat AI esterne: adabox dentro Claude, ChatGPT, Gemini e Le Chat

Il modulo `connettore_ai` («Chat AI esterne», dipende da `ai`, kernel 1.2) fa usare i dati di adabox dalla chat che le
persone hanno già, con il loro abbonamento: l'istanza espone un server MCP con OAuth, la chat lo aggiunge come
connettore personalizzato e legge ciò che la persona può vedere. Non consuma token dei modelli e non tocca le
credenziali dei fornitori: è la chat che chiama adabox. Progetto, scelte e fonti: `docs/progetto-connettore-ai.md`.

- **Accensione**: spento di default. In `/impostazioni/` ogni azienda accende «Le persone di questa azienda possono
  collegare adabox alle chat AI esterne»; si collega chi ha il gruppo «Connettore AI / Utente». Serve un'istanza
  raggiungibile da internet in https, con `SITO_URL` uguale all'indirizzo pubblico: emittente e risorsa nascono da lì
  e le chat li confrontano carattere per carattere.
- **Per la persona**: «Le mie chat AI» (menu del profilo) mostra l'indirizzo da incollare, `https://<istanza>/mcp`, e
  le chat collegate con «Scollega». La chat porta su adabox per l'accesso (con la verifica in due passaggi) e per il
  consenso: quale azienda, tutte le app o solo alcune. Un collegamento vale per una persona, un'azienda e una chat.
- **Che cosa arriva alle chat**: un elenco chiuso di letture dell'assistente (`elenco_viste`, `descrivi_vista`,
  `cerca_record`, `leggi_record`, `aggrega_record`, `cerca_conoscenza`, `leggi_documento`, `leggi_foglio`,
  `data_e_ora`, `app_disponibili`), eseguite come la persona, nella sua azienda, con i permessi di quel momento.
  Nessuna scrittura. Valgono la licenza dell'assistente e gli strumenti spenti dalla pagina «Strumenti». Utente
  disattivato, permesso tolto, azienda che spegne l'interruttore: il collegamento smette alla chiamata successiva.
- **Come si presenta ogni chat**:

  | Chat | Registrazione | Note |
  |---|---|---|
  | Claude | documento pubblico (CIMD), altrimenti da sé (DCR) | nei piani Team ed Enterprise il connettore lo aggiunge prima un proprietario |
  | ChatGPT | documento pubblico; con `iss` usa l'indirizzo di ritorno stabile | server MCP personalizzati nei piani Business, Enterprise ed Edu; Pro in sola lettura |
  | Le Chat | da sé (DCR) | serve un amministratore dell'organizzazione |
  | Gemini Enterprise | credenziali create a mano in «Credenziali per Gemini Enterprise» | in Google va acceso il supporto PKCE |
  | Antigravity, Gemini CLI, Claude Code | documento pubblico o da sé | solo con «Ammetti i programmi sul computer dell'utente» per i ritorni su `localhost` |
  | App Gemini personale | da sé, con segreto | le app personalizzate oggi esistono solo negli Stati Uniti |

- **Protocollo**: MCP Streamable HTTP, un POST per richiesta, risposte JSON, nessuna sessione. Sullo stesso indirizzo
  rispondono la versione 2026-07-28 (senza stato: `server/discover`, intestazioni `MCP-Protocol-Version`, `Mcp-Method`
  e `Mcp-Name` controllate contro il corpo) e le precedenti con `initialize` (2025-11-25, 2025-06-18, 2025-03-26).
- **Autorizzazione**: OAuth 2.1 con PKCE S256 obbligatorio. Metadati a `/.well-known/oauth-protected-resource[/mcp]`
  e `/.well-known/oauth-authorization-server`; `iss` in ogni ritorno (RFC 9207); `resource` controllato quando arriva
  (RFC 8707). Codici e token sono opachi e salvati come impronta: accesso un'ora, rinnovo 90 giorni senza uso. Il
  rinnovo dei client pubblici si ruota a ogni uso e, riusato, revoca il collegamento; ai client con un segreto resta
  lo stesso, come chiede Google.
- **Indirizzi di ritorno**: il codice parte solo verso quelli dei fornitori noti (`connettore_ai/clienti.py`); altri si
  aggiungono in «Altri indirizzi di ritorno ammessi». È questa la protezione: chiunque può presentarsi come client, ma
  con un ritorno fuori elenco non ottiene nulla.
- **Dati personali**: con «Proteggi i dati personali verso le chat esterne» i risultati escono con i segnaposto
  dell'assistente (`[FULLNAME_1]`), stabili per collegamento, e i segnaposto negli argomenti tornano valori veri. Nella
  chat si leggono i segnaposto. Se il servizio di protezione non risponde non esce nulla.
- **Controllo**: «Collegamenti» (con «Scollega»), «Chiamate» (strumento, vista, esito, durata; mai i valori) e «Chat
  conosciute». 120 chiamate al minuto per collegamento; pulizia giornaliera di codici, token e client mai usati.
- **Rete**: gli indirizzi alla radice sono `/mcp` e i due `/.well-known/…`; il proxy deve passarli all'app con
  l'intestazione `Authorization`. Claude chiama solo in IPv4, da `160.79.104.0/21` e `153.61.208.0/20`.
- **Limiti**: provato con client simulati che seguono la documentazione dei fornitori letta il 2026-11-12, non ancora
  con Claude, ChatGPT, Gemini e Le Chat veri: serve un'istanza pubblica in https. Da fonti non ufficiali, e quindi da
  confermare alla prima prova: l'indirizzo di ritorno di Le Chat e quelli dell'app Gemini. Niente scritture, niente
  importazione delle chat.

## Ricerche, pivot e registro

Valgono per ogni lista di ogni modulo, compresi quelli su misura, senza scrivere codice:

- **Ricerche salvate**: il menu «Ricerche» della lista salva filtri, ricerca, raggruppamento e ordine, per sé o per chi lavora nella stessa azienda. La stella la fa aprire da sola; `?tutti=1` apre la lista completa.
- **Cerca ovunque**: la casella in alto, o `/cerca/`, usa i `search_fields` di ogni vista che l'utente può vedere, con i suoi permessi e la sua azienda. Trova anche, per parole, le voci di menu e ciò che i moduli dichiarano con
  `hooks.fonte_ricerca("<app>.cerca.voci", "<app>", permission=...)` (Analisi: i grafici salvati e le pagine che
  l'utente vede). Le parole vuote («grafico», «di», «quest'anno») non sono obbligatorie e valgono i sinonimi delle
  misure aziendali: «grafico vendite quest'anno» trova «Fatturato per mese». Se nessun grafico corrisponde, la pagina
  propone «Chiedi ad Ada» con la domanda già scritta in una chat nuova (`/ai/chat/?chiedi=...`, da inviare a mano).
- **Pivot**: compare accanto alla lista se la vista dichiara `list_group_by`. Righe, colonne e fino a tre misure, con i filtri della lista ed esportazione in Excel.
- **Registro delle modifiche**: chi ha cambiato cosa, quando e da dove (pagine, API, assistente, lavoro in background), su ogni record con una vista e sulle righe dei documenti. `storico = False` esclude i modelli che cambiano troppo spesso. Si legge da `/core/registro/` e sul dettaglio del record, con il permesso `core.view_registromodifica`. Non vede `QuerySet.update()`, `bulk_create()` e i campi molti-a-molti, e non ha una pulizia automatica: la tabella cresce.

## I token dell'API

Da «Profilo» un token si crea con una durata (90 giorni di partenza), in sola lettura e limitato ad alcuni moduli. Un token restringe ciò che il suo utente può fare, non lo allarga mai. Scaduto, non autentica più. I token creati prima di queste opzioni restano validi, senza scadenza e con pieni poteri, finché non si revocano.

Si applica all'API generata dalle viste: elenco, lettura, creazione, modifica, eliminazione e bottoni. `/api/v1/me/` resta sempre leggibile.

## La chat dell'assistente

Oltre a rispondere sui dati, la chat ha allegati, rigenera e modifica, ricerca nelle chat, export e pollici. Le opzioni da decidere:

- **Ricerca sul web**: `ai.url_ricerca_web` (SearXNG) più `ai.ricerca_web`, azienda per azienda, spenta di default. Una query con dati personali non esce, e se il controllo non risponde non si cerca. Si aprono solo indirizzi già comparsi nei risultati o scritti dall'utente, esattamente come sono: non contano quelli che il modello ha scritto nella ricerca.
- **Immagini**: verso i modelli cloud servono `ai.immagini_cloud`, spento di default, perché dentro un'immagine i dati personali non si mascherano. Il modello deve avere «legge immagini». I modelli locali non hanno questo vincolo.
- **Scelta del modello**: compaiono in chat i modelli con «sceglibile dagli utenti». I tetti di spesa restano gli stessi.
- **Memoria**: `/ai/memoria/`, per persona e per azienda. Ada propone, l'utente conferma, e può cancellare quando vuole. Nemmeno il superuser vede quella degli altri.
- **Progetti**: `/ai/progetti/`, con istruzioni e file comuni alle chat. Personali, come le chat.

## Sviluppare un modulo

La guida è in [docs/guida-moduli.md](docs/guida-moduli.md): `modulo nuovo` crea un modulo funzionante, `modulo controlla` verifica le regole sul codice, `modulo compatibilita` lo prova accanto agli altri.

## Distribuire i moduli

Un modulo si consegna come pacchetto zip firmato da ICHNOBYTE; ogni istanza accetta solo le chiavi di cui si fida.

1. **Chiavi** (una volta): `python manage.py modulo chiavi --uscita ~/chiavi/moduli.pem` crea la chiave privata
   (da custodire fuori dal repository) e stampa la chiave pubblica e la sua impronta. Sulle istanze:
   `MODULI_CHIAVI_FIDATE=<chiave pubblica>` nel `.env`. In produzione la firma è obbligatoria
   (`MODULI_FIRMA_OBBLIGATORIA`, default il contrario di `DEBUG`).
2. **Collaudo** prima di pubblicare: `python manage.py modulo collauda crm` (o `--tutti`) installa il modulo con le
   sue dipendenze in un'istanza usa e getta (DB vuoto), carica i demo, esegue i suoi test e lo disinstalla.
3. **Pacchetto**: `python manage.py modulo impacchetta crm --firma ~/chiavi/moduli.pem` crea `dist/crm-1.0.1.zip`
   con la descrizione (SHA-256 di ogni file) e la firma.
4. **Consegna**, in uno dei due modi:
   - **caricamento**: da `/moduli/` → "Carica un modulo", oppure `python manage.py modulo carica crm-1.0.1.zip`;
   - **catalogo**: `python manage.py modulo indice dist/ --firma ~/chiavi/moduli.pem --url-base https://…/moduli`
     crea `indice.json` e `indice.sig`; pubblica la cartella e imposta sulle istanze
     `MODULI_CATALOGO_URL=https://…/moduli/indice.json`. In `/moduli/` compare la sezione "Catalogo" con i moduli
     nuovi o aggiornati e il bottone "Scarica".
5. **Installazione o aggiornamento**: il caricamento controlla il pacchetto (firma, hash, percorsi, dimensioni,
   manifest) e lo estrae in `addons/` senza toccare il database; poi si installa o aggiorna dalla scheda del modulo,
   con il backup automatico. Una versione minore di quella presente è rifiutata; la cartella precedente resta in
   `backup/moduli/`.

## Vendere i moduli ai clienti

Ogni cliente ha solo ciò che ha comprato: sul suo server non arriva il codice degli altri moduli. La protezione vera è
questa, o l'ospitare l'istanza senza dare accesso al server. Licenza e firme sono un deterrente: chi ha root può toglierle.

**Dalla nostra parte**, il modulo **Rivendita** su un'istanza di ICHNOBYTE è il portale, che non si consegna ai clienti:

1. `MODULI_CHIAVE_PRIVATA=/percorso/chiave.pem` nel suo `.env` (firma licenze e cataloghi; da `modulo chiavi`).
2. `manage.py rivendita_pubblica --tutti`, o «Carica un pacchetto», mette in vendita i moduli (zip firmati, nell'archivio privato).
3. **Piani** con le loro app e il prezzo, poi un'**Istanza** per ogni cliente: piano, moduli in più, utenti, scadenza. «Genera il token» lo mostra una volta sola.
   Il prezzo di un piano ha due parti che si sommano: fisso al mese e **per utente** al mese (l'abbonamento per utente:
   si moltiplica per gli utenti della licenza). Il piano dice anche come si vende l'**assistente AI**: con la chiave del
   cliente, **incluso** nel canone con una quota mensile per utente e per istanza (in dollari di costo dei modelli), o
   **a consumo**, cioè canone più utilizzo con un ricarico in percentuale e un tetto facoltativo. L'istanza può avere
   condizioni sue. I termini vanno nella licenza sotto `"ai"`, che il kernel firma senza leggere. Ogni ora le istanze
   riferiscono i consumi (`ai.consumi_portale`, solo numeri): «Consumi AI» mostra l'importo da fatturare con «a consumo»
   (costo sul piano × cambio × ricarico) e il consumo sulla quota con «inclusa». Il cambio dollaro → euro è
   un'impostazione del modulo, da aggiornare a mano. Il portale non emette fatture.
   Un piano può comprendere solo alcune **funzioni** di un modulo (es. l'assistente senza ricerca sul web né aree di
   lavoro): «moduli con le funzioni scelte» e «funzioni comprese»; l'istanza può averne in più. Vedi sotto.
4. Le **Richieste** dei clienti si approvano con un bottone: il modulo passa nella licenza dell'istanza.

**Dalla parte del cliente**, l'immagine contiene kernel e tema, nessun modulo: `docker build -f deploy/Dockerfile.cliente -t adabox_hub_cliente:<versione> .`
(con il gruppo «documenti» per la scansione: `--build-arg DOCUMENTI=no` per un'immagine senza; i moduli che lo usano lo
dichiarano in `dipendenze` e senza non si installano, vedi la guida dei moduli),
`deploy/compose.cliente.yml` per l'avvio, e nel `.env`:

```
LICENZA_OBBLIGATORIA=True
LICENZA_PORTALE_URL=https://portale.ichnobyte.it/rivendita/api
LICENZA_TOKEN=<il token dell'istanza>
MODULI_CHIAVI_FIDATE=<chiave pubblica>
```

Ogni ora il worker chiede al portale licenza e catalogo firmati per quell'istanza («Sincronizza ora» in `/moduli/`, o
`manage.py licenza sincronizza`) e si allinea: scarica e installa i moduli coperti, aggiorna quelli nuovi, disinstalla i
revocati **lasciando i dati** e toglie dal disco il codice non coperto. Web e streaming si ricaricano da soli
(`deploy/osserva_moduli.sh`). Un modulo fuori licenza è spento e non si installa; alla scadenza valgono i giorni di grazia,
poi l'istanza è in **sola lettura**; il tetto di utenti vale su quelli attivi. Se il portale non risponde resta tutto com'è.
Se la licenza comprende `ai`, non serve quella separata dell'assistente.

L'Admin del cliente lavora dal front, senza admin di Django (riservato al Global Admin), con le voci nel menu utente.
In **`/applicazioni/`** vede tre sezioni: le app attive; quelle **installate ma non attive**, dove finisce ogni modulo
nuovo in arrivo dal portale (al primo avvio il piano è già acceso); quelle **da acquistare**, in grigio, di cui ha solo la
descrizione, con «Informazioni», «Guarda la demo» (`url_demo` del modulo o `RIVENDITA_URL_DEMO`), «Richiedi una demo» e
«Richiedi l'installazione». Attivando un'app decide chi la usa: livello per ruolo ed eccezioni per persona. «Ordine nel
menu» vale per tutti; ognuno può scegliere il suo da «Le mie app nel menu». Il Global Admin ha `/moduli/` (licenza,
caricamento, installazione). Senza portale: `manage.py licenza firma --firma chiave.pem --cliente … --moduli crm,contatti
--scadenza AAAA-MM-GG` crea il file da caricare in `/moduli/` o con `manage.py licenza carica`; i pacchetti si caricano a mano.

## Funzioni attivabili dei moduli

Per vendere versioni diverse dello stesso modulo (l'assistente «base» e quello completo) non serve dividerlo: il
modulo dichiara le sue funzioni e la licenza dice quali sono comprese (`core/funzioni.py`).

- **Nel manifest**: `"funzioni": [{"chiave": "ricerca_web", "label": "Ricerca sul web", "help": "…"}]`; le voci di
  `menu` e di `settings` con `"funzione": "ricerca_web"` spariscono quando non è compresa (le impostazioni non si
  vedono e non si salvano). Serve il kernel 1.1 (`"min_core": "1.1"`).
- **Nel codice**: `ModelView.funzione = "memoria"` chiude la vista anche ai superutenti; `funzioni.attiva("ai",
  "memoria")` nei punti che contano (strumenti, prompt, lavori pianificati); `{% if funzioni.ai.memoria %}` nei
  template. Nascondere un bottone non basta: il controllo va anche dove si esegue.
- **Nella licenza**: `"funzioni": {"ai": ["memoria", "ricerca_web"]}`. Un modulo che non compare, o un'istanza senza
  licenza, ha tutte le funzioni: le licenze e i piani di prima non cambiano. Senza portale:
  `manage.py licenza firma … --funzioni ai=memoria,ricerca_web` (`ai=` = nessuna).
- **Sul portale**: alla pubblicazione di un pacchetto le funzioni del manifest diventano «funzioni attivabili» del
  modulo. Nel piano si segnano i «moduli con le funzioni scelte» (anche con nessuna funzione: solo la base) e le
  «funzioni comprese»; l'istanza aggiunge le sue «funzioni in più». La licenza arriva all'istanza alla
  sincronizzazione oraria: una funzione si accende o si spegne senza installare nulla.
- **I limiti**: come per i moduli è un deterrente, perché il codice delle funzioni spente è sul server. Una parte da
  proteggere davvero va in un modulo a sé, che sul server del cliente non arriva.

## Le istanze ospitate da noi

Ogni cliente ha la sua istanza: container, database Postgres, segreti e backup propri. `deploy/flotta.py` le gestisce sul server, con la sola libreria standard.

```bash
export FLOTTA_RADICE=/srv/adabox-istanze                                # dove stanno segreti e backup (default ~/adabox-istanze)
export FLOTTA_URL_PORTALE=https://portale.ichnobyte.it/rivendita/api    # come le istanze raggiungono il portale
export FLOTTA_PORTALE=adabox_hub_web                                    # il container del portale

deploy/flotta.py immagine --versione 1.4.0
deploy/flotta.py crea rossi --cliente "Rossi Srl" --dominio hub.rossi.it --email admin@rossi.it --piano Base --versione 1.4.0
deploy/flotta.py elenco
deploy/flotta.py aggiorna --tutte --versione 1.5.0 --prima prova
deploy/flotta.py backup --tutte
deploy/flotta.py ferma rossi; deploy/flotta.py avvia rossi; deploy/flotta.py log rossi web
deploy/flotta.py elimina rossi --conferma rossi
```

- **`crea`** registra l'istanza sul portale, genera i segreti in `<radice>/rossi/.env` (leggibile solo dal proprietario), avvia i container, scarica i moduli del piano e crea il primo admin col ruolo Admin. La password si vede solo in quel momento. Se fallisce a metà: `elimina --senza-backup` e si riparte.
- **`aggiorna`** salva database e file, cambia versione e controlla `/salute/`. Se l'istanza non si riprende ripristina il database e la versione di prima, e **si ferma**: le istanze successive restano intatte. Con `--prima` si comincia da quella di prova. I moduli invece si aggiornano dal portale, ogni ora.
- **`backup`** conserva gli ultimi 14 salvataggi per istanza, sullo stesso server: copiarli altrove e pianificarli con cron resta da fare.
- **Il proxy non si tocca in automatico**: `crea` scrive `<radice>/rossi/proxy.caddy`, da includere nella configurazione di Caddy dopo aver puntato il DNS. Le istanze ascoltano solo su `127.0.0.1`.
- **Servizi AI condivisi**: `--servizi-ai` collega l'istanza alla rete dei servizi di questo server. Vanno poi indicati in `/impostazioni/`:

  | Impostazione | Valore su questo server | Senza |
  |---|---|---|
  | «URL del servizio di embedding (ricerca semantica)» | `http://adabox-embeddings-1:8080` | ricerca solo per parole chiave |
  | «URL del servizio di protezione dei dati personali» | `http://adabox-pii-1:5005` | dati in chiaro ai modelli non locali |

  Per un'istanza fuori da `flotta.py` (come lo sviluppo) si copia `deploy/compose.servizi-adabox.yml` come `docker-compose.override.yml`. Per controllare che funzioni, dal container: `python manage.py ai_indicizza` indicizza e riporta il servizio in uso e quanti frammenti hanno il vettore. Se il servizio smette di rispondere l'hub continua senza errori, con la sola ricerca per parole chiave.

## Comandi `modulo`

| Comando | Effetto |
|---|---|
| `modulo lista` | moduli su disco e installati, versioni, stato |
| `modulo verifica <cartella>` | valida il manifest |
| `modulo installa <slug>... [--demo] [--riavvia] [--si]` | backup, stato, migrazioni, fixture, gruppi, hook; installa anche le dipendenze mancanti (chiede conferma, salvo `--si`) |
| `modulo aggiorna <slug>...` / `--tutti` `[--riavvia]` | per i moduli con versione nuova su disco; con `--tutti` ricostruisce anche i gruppi «… / Lettura» di tutti i moduli (servono dopo un aggiornamento del kernel) |
| `modulo disinstalla <slug> [--elimina-dati] [--riavvia] [--si]` | rifiuta se altri moduli ne dipendono; senza `--elimina-dati` le tabelle restano |
| `modulo sincronizza` | allinea la tabella `Modulo` al disco |
| `modulo chiavi` · `impacchetta` · `carica` · `indice` · `collauda` | distribuzione dei moduli (vedi sopra) |
| `modulo nuovo` · `controlla` · `compatibilita` | sviluppo di un modulo (vedi `docs/guida-moduli.md`) |

Il lavoro vero lo fa `modulo_applica` (uso interno) in un processo nuovo, che legge il file
di stato aggiornato e quindi ha il modulo in `INSTALLED_APPS`. Se fallisce, il file di stato
torna com'era e il modulo va in stato `errore`. Log in `logs/moduli.log`.

La pagina **`/moduli/`** (solo superuser) lancia gli stessi comandi con `--riavvia` e mostra
il log in pagina. `RELOAD_STRATEGY` decide come si ricarica il server: `gunicorn` (SIGHUP al
pid in `GUNICORN_PIDFILE`), `runserver` (tocca `config/settings.py`), `none` (a mano).

## Multi-azienda

Ogni utente ha un `ProfiloUtente` con le aziende consentite e una predefinita (creato in
automatico con tutte le aziende attive). L'azienda corrente (`request.azienda`) si cambia dal
selettore nella barra dell'app; via API con l'header `X-Azienda: <pk>`. Le aziende si
gestiscono da `/core/aziende/`.

## API

`/api/v1/`, documentazione su `/api/v1/docs` (solo utenti autenticati). Autenticazione con la
sessione (stesso dominio, con CSRF) o `Authorization: Bearer <token>`; i token si creano dal
profilo e si vedono in chiaro una volta sola. Per ogni `ModelView` con `api = True`:
`GET` lista (`q`, `f_<campo>`, `o`, `p`, `per_page` fino a 200), `POST`, `GET/PATCH/DELETE
/<pk>/`, con gli stessi permessi e filtri della vista; errori di validazione come `422
{"errori": {...}}`. I bottoni della scheda sono `POST /<pk>/azioni/<nome>/` (corpo facoltativo `{"testo": "..."}` per
quelli che chiedono un testo): 200 con `esito` e `dati`, 400 `{"detail": motivo}` se non riesce, 409
se l'operazione si completa in una pagina. `DELETE` risponde 409 `{"detail": motivo}` per un record che non si elimina.
Fissi: `GET /api/v1/me/`, `GET /api/v1/moduli/` (superuser).

## Backup e ripristino

Prima di ogni installazione, aggiornamento o disinstallazione il kernel salva il DB in
`backup/` (`<data>-pre-<operazione>-<slug>.sqlite3` o `.dump`) e tiene gli ultimi
`BACKUP_CONSERVA` (default 10). La rotazione conta e cancella solo questi backup automatici: le copie
messe a mano nella cartella con un altro nome restano. Senza backup riuscito l'operazione non parte.

- **SQLite**: ferma il server e copia il file: `cp backup/<file>.sqlite3 db.sqlite3`.
- **Postgres**: `pg_restore --clean --if-exists --dbname "$DATABASE_URL" backup/<file>.dump`.

Dopo un ripristino rimetti `addons/installed.json` coerente con il DB (la riga del modulo
installato prima del backup va tolta a mano) e riavvia.

## Sicurezza inclusa

- django-axes: blocco per coppia username+IP. Al 5° tentativo fallito (`AXES_FAILURE_LIMIT`)
  il login risponde HTTP 429 con la pagina di blocco, per 15 minuti (`AXES_COOLOFF_MINUTES`).
  Un login riuscito azzera il conteggio.
- Sessione 30 min rinnovata a ogni richiesta, cookie HttpOnly, `X-Frame-Options: DENY`.
- Con `DEBUG=False`: cookie Secure, `X-Forwarded-Proto` dal proxy, log su file in
  `logs/`, mail agli `ADMINS` sugli errori 500. HSTS spento finché non lo accendi
  tu con `SECURE_HSTS_SECONDS`.

## Produzione

- Docker: `docker compose up -d --build`. `deploy/entrypoint.sh` esegue `collectstatic` e
  `migrate`, poi `exec gunicorn ... --pid /tmp/gunicorn.pid`: il pidfile serve alla ricarica
  dopo un'installazione (`RELOAD_STRATEGY=gunicorn`, già impostato nel compose).
  `addons/`, `backup/`, `media/` e `private/` (allegati) sono volumi: restano sull'host. Il servizio `worker`
  esegue lavori e pianificazioni; nginx serve gli allegati con `X-Accel-Redirect` (`ALLEGATI_X_ACCEL=True`).
  Installare un modulo nel container:
  `docker compose exec web python manage.py modulo installa <slug> --si --riavvia`.
- Servizio `stream` (uvicorn) per lo streaming dell'assistente AI su `/ai/flusso/`: nginx lo raggiunge senza
  buffer (`proxy_buffering off`, vedi `deploy/nginx.conf`).
- Database: Postgres (`DATABASE_URL=postgres://...`); SQLite solo in sviluppo. L'immagine
  include `postgresql-client` per `pg_dump`.

- `SECRET_KEY` ha un default di sviluppo: in produzione va **sempre** impostata in `.env`.
  `python manage.py check --deploy` la segnala (`security.W009`) se resta quella di default.
- Proxy: la configurazione presuppone esattamente **un** reverse proxy fidato (nginx)
  davanti a gunicorn, con queste direttive nel `location` che fa `proxy_pass`:
  ```nginx
  proxy_set_header Host $host;
  proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
  proxy_set_header X-Forwarded-Proto $scheme;
  ```
  `$proxy_add_x_forwarded_for` aggiunge **in coda** a `X-Forwarded-For` l'IP reale del
  client; le voci a sinistra le ha scritte il client e sono falsificabili. Per questo
  axes (tramite django-ipware, installato con `django-axes[ipware]`) usa
  `AXES_IPWARE_PROXY_COUNT=0` e `IPWARE_STRICT=False`: prende sempre l'ultima voce.
  Non usare `AXES_IPWARE_PROXY_COUNT=1`: con ipware 8 conta i proxy *dentro*
  l'header, quindi restituirebbe la voce scelta dal client (o nessun IP per le
  richieste normali). Con più proxy in catena (es. un bilanciatore davanti a nginx)
  va rivisto il conteggio (`config/tests/test_axes_ip.py`).
  gunicorn deve ascoltare solo su `127.0.0.1` (o socket unix): se l'app è raggiungibile
  direttamente, `X-Forwarded-Proto`/`X-Forwarded-For` sono falsificabili e il blocco
  di axes si aggira cambiando IP dichiarato.
- Mail: senza `EMAIL_URL` le mail (errori 500 agli `ADMINS`) finiscono sulla console.
  In produzione imposta in `.env` per esempio
  `EMAIL_URL=smtp+tls://utente:password@smtp.example.com:587` (`smtp+ssl://` per la 465;
  caratteri speciali nella password vanno codificati, es. `@` → `%40`) e
  `DEFAULT_FROM_EMAIL` con un mittente accettato dal server SMTP. Le mail agli `ADMINS`
  partono solo con `DEBUG=False`.
- Con `DEBUG=False` Django non serve gli static: esegui `python manage.py collectstatic`
  e fai servire `STATIC_ROOT` (`staticfiles/`) da nginx.
- I file statici hanno l'**impronta del contenuto** nel nome (`admin.2fc99f62e4df.css`, `core.storage.StaticConImpronta`):
  dopo un aggiornamento, anche di Django, il browser scarica i file nuovi invece di usare quelli in cache, e nginx
  tiene un anno quelli con l'impronta (`deploy/nginx.conf`). Vale per i file che `collectstatic` ha messo nel manifest,
  di default con `DEBUG=False`; in sviluppo dietro nginx si accende con `STATIC_IMPRONTA=True` (dopo ogni modifica a un
  CSS o JS serve `collectstatic`). I file restano anche col nome originale, per chi li chiama per nome.
- `check --deploy` con la configurazione di default segnala solo `security.W004` (HSTS)
  e `security.W008` (SSL redirect): sono spenti di proposito finché il 443 non è verificato,
  poi si accendono con `SECURE_HSTS_SECONDS` e `SECURE_SSL_REDIRECT` in `.env`.
- Per provare la modalità produzione in locale su http, imposta in `.env`
  `SESSION_COOKIE_SECURE=False` e `CSRF_COOKIE_SECURE=False` (altrimenti il login
  non funziona: il browser non rimanda i cookie Secure su http).

## Portare `theme/` in un altro progetto

`theme/` non importa nulla dal resto del progetto, ma si aspetta che il progetto
che lo ospita abbia:

- `"theme"` in `INSTALLED_APPS` **prima** di `"django.contrib.admin"` (sovrascrive
  i template dell'admin);
- `"theme.context_processors.theme"` in `TEMPLATES[0]["OPTIONS"]["context_processors"]`
  (insieme a `request`, `auth` e `messages`);
- `path("", include("theme.urls"))` nell'urlconf principale (favicon);
- le viste di `django.contrib.auth` con i nomi URL `login`, `logout`,
  `password_change` e `password_change_done` (es. `path("accounts/", include("django.contrib.auth.urls"))`);
- `django.contrib.admin` installato e incluso negli URL: l'header punta a `admin:index`;
- facoltativo: il dizionario `THEME` nei settings (senza, valgono i default di
  `theme/context_processors.py`);
- facoltativo: una route `core:profilo`; se esiste, il menu utente mostra il link Profilo.

## Tema personalizzato di un'istanza

Un progetto basato su adabox-hub (es. ZenPark) cambia grafica e nome dal `.env`, senza modificare
`config/settings.py`, così si aggiorna con un semplice `git pull`:

```bash
TEMA_APP=zenpark.tema        # app messa prima di "theme": i suoi template e static sovrascrivono quelli di theme/
THEME_BRAND=ZenPark          # nome nell'header, nelle email, nei .ics e nei PDF (default: Adabox)
THEME_VERSION=v3             # in piccolo nel piè di pagina e nella pagina di accesso (default: v3)
THEME_POWERED_BY=Adabox      # `theme.powered_by` per i template del tema (es. "powered by Adabox")
```

L'app del tema può stare dentro un modulo (la cartella degli addons è nel path). Senza queste variabili
tutto resta come prima.

## Temi grafici dall'admin

Da **Admin → Tema grafico → Temi** si sceglie l'aspetto dell'applicazione per tutti, senza riavviare:

- **Adabox Classico** (di sistema): l'aspetto di sempre, nessun foglio in più;
- **Adabox Green** (di sistema): header blu notte, verde acqua per le voci scelte, fondi caldi
  (`theme/static/theme/temi/adabox-green.css`);
- temi **caricati**: un file `.css` (fino a 512 KB) e, se serve, un logo SVG/PNG/JPG/WebP al posto del cubo.
  CSS e logo stanno nel database, quindi non c'è niente da pubblicare tra gli statici.

Ogni tema si aggiunge dopo `ui.css`: basta ridefinire i token di `tokens.css` (`--ui-primary`, `--ui-surface`…)
e le parti da cambiare. Per partire da un tema esistente: azione **Duplica** nell'elenco, poi si modifica la copia.
**Anteprima** mostra un tema solo a chi la apre (sessione dello staff); **Attiva** lo passa a tutti. I temi di
sistema e quello attivo non si cancellano. Si combina con `TEMA_APP`: quella cambia template e statici
all'avvio, questi aggiungono un foglio sopra.

### Un tema per azienda

Più aziende sulla stessa istanza possono avere aspetti diversi: nella scheda dell'azienda, sezione **Aspetto**, si
sceglie il suo tema (vuoto: il tema attivo). Nel tema:

- **Nome del prodotto** (`marchio`): nel titolo delle pagine e nelle email spedite per conto dell'azienda (testi dei
  moduli, chatter, prenotazioni); vuoto, quello del `.env`. Le email interne restano con il nome dell'istanza.
- **Template**: il pacchetto di un modulo attivo con una cartella `templates`, es. `zenpark.tema`
  (`addons/zenpark/tema/templates/`). Per le aziende con quel tema i suoi template vengono prima di tutti gli altri,
  anche di `TEMA_APP`: la grafica viaggia con il modulo, che si può vendere da solo.
- Logo, CSS e colore come sopra; la favicon della scheda segue il tema. Icone e nome dell'app installata restano
  dell'istanza.

Le pagine senza login (preventivo online, pagamenti, prenotazioni, Helpdesk, pagina del fornitore) prendono il tema
dell'azienda del documento: un modulo con pagine pubbliche chiama `theme.per_azienda(request, documento.azienda)`
prima del render.


### App di una sola azienda

Con più aziende sulla stessa istanza un'app può valere solo per alcune: nella scheda dell'app (**Applicazioni →**
l'app), sezione **Aziende**, «per tutte» o «solo per queste». Con un'altra azienda corrente l'app non compare nella
barra, nel launcher, nella ricerca e nell'elenco delle viste di Ada; le sue pagine, aperte da un link, propongono
«Passa a …» con le aziende giuste dell'utente (vale anche per i superuser). Chi lavora in una sola azienda non vede
differenze. Nel codice: `core.registry.modules.per_azienda(slug, azienda)`.

## Test

```bash
pytest                    # tutta la suite, compresa l'installazione vergine di todo
pytest -m "not slow"      # senza i test end-to-end
```

I test di concorrenza (worker, pianificazioni, sequenze) girano solo su Postgres:

```bash
deploy/test-postgres.sh           # Postgres usa e getta in Docker, solo i test marcati postgres
deploy/test-postgres.sh -q        # tutta la suite su Postgres
```

I test che generano PDF veri girano nell'immagine Docker (Pango e font): `docker compose build web && deploy/test-pdf.sh`.
