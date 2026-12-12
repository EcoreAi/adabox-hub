# Note di rilascio

Ciò che chi aggiorna un'istanza deve sapere: cambi di comportamento, azioni da fare, migrazioni. Il dettaglio è nei
commit; qui solo ciò che si vede o che chiede un intervento.

## 2026-12-12

- **Django 6.1.4, aggiornamento di sicurezza** — nessuna migrazione, nessun modulo cambia versione. **Va ricostruita
  l'immagine** (`docker compose build`, o `deploy/flotta.py aggiorna` per le istanze dei clienti), poi vanno riavviati
  web, worker e stream: non basta aggiornare il codice e ricaricare gunicorn, perché Django sta nell'immagine.
  - Django 6.1.4 corregge sette vulnerabilità. Due sono gravi: una SQL injection nei lookup `range` e `in` con alias o
    chiavi JSON che contengono `%`, e una scrittura di file con `RasterField` di GIS, che AdaBox non usa.
  - Per chi usa l'app non cambia niente. I filtri `__range` di AdaBox hanno sempre due valori, come ora chiede Django;
    la cache è quella in memoria di ogni processo e si svuota da sola con il riavvio.

## 2026-12-11

- **Kernel, Riepilogo e Connettori: titolo delle novità, «Cambia la chiave» con la sola conferma, nome del sistema nei
  collegamenti esterni, vuoti in fondo ordinando per colonna** — kernel 1.29.0, Riepilogo giornaliero 1.2.1,
  Connettori 1.7.0 (migrazione `connettori.0014`: solo le scelte e l'aiuto del campo «Sistema», i dati non cambiano;
  Connettori vuole il kernel 1.29), solo la guida di To-Do 1.4.1, Discuss 1.18.1, Note spese 1.2.3, Documenti
  1.3.9, Helpdesk 1.3.2 e Progetti 1.3.2. `modulo aggiorna --tutti` (applica la migrazione), poi ricaricare gunicorn.
  Cambia un template del kernel (`core/vista/_form_testo_bottone.html`, la finestra dei bottoni), nessun CSS o
  JavaScript: `collectstatic` non serve. Dopo l'aggiornamento non serve altro.
  - **Riepilogo**: la sezione delle novità si chiama «Dall'ultima apertura» (prima «Dall'ultimo accesso», ma contava
    già dall'ultima apertura del riepilogo). Scegliendo in alto un altro periodo prende il suo nome: «Da ieri»,
    «Dagli ultimi 7 giorni», «Dagli ultimi 30 giorni»; la prima volta che apri il riepilogo si chiama «Da ieri». Le
    guide che la citano usano il nome nuovo.
  - **Webhook**: «Cambia la chiave» apre una finestra con l'avviso, «Annulla» e «Cambia la chiave», senza più il campo
    di testo che non serviva. Dalla scheda di un webhook citato in Discuss chiede la conferma del browser, come gli
    altri pulsanti delle schede. Per chi sviluppa moduli: `chiede_conferma = "…"` sul metodo del bottone fa lo stesso
    (README); dalla API e da Ada il bottone parte come uno senza testo.
  - **Collegamenti esterni**: la colonna «Sistema», il filtro e la scheda mostrano «HubSpot», «Salesforce», «Zoho
    CRM» e «Odoo» invece di hubspot, salesforce…. Un valore diverso scritto prima resta com'è e si vede così; il
    filtro «Sistema» offre solo i quattro sistemi.
  - **Liste**: premendo l'intestazione di una colonna, le righe senza valore (una data vuota, un collegamento non
    scelto) stanno in fondo sia in ordine crescente sia decrescente; prima dipendeva dal database (con Postgres, in
    ordine decrescente, andavano in cima). Vale anche per l'esportazione e per la API con `o`. Le colonne che non sono
    mai vuote si ordinano come prima.

- **Analisi: mettere un grafico in una pagina chiede i permessi della pagina, la descrizione dei KPI dice «rispetto
  agli stessi giorni del mese scorso»** — Analisi 1.18.2, nessuna migrazione. `modulo aggiorna --tutti`, poi
  ricaricare gunicorn. Dopo l'aggiornamento non serve altro. Con i livelli di oggi non cambia nulla («Lavoro» e
  «Responsabile» hanno tutti i permessi sulle pagine): conta per chi ha permessi su misura.
  - **Salvare un grafico**: nella «Pagina» di «Salva il grafico» (costruttore) e di «Salva in Analisi» (da una lista e
    dalla chat) «Nuova pagina…» c'è solo per chi può creare le pagine; le pagine che ci sono già, le schede delle app
    e la dashboard di un'area di lavoro solo per chi può disporre le pagine. «Dashboard» e «Solo in libreria» restano
    per tutti. Un salvataggio verso una pagina che non si può creare o cambiare risponde 403 e non salva il grafico.
  - **Nuovo grafico** in una pagina c'è solo per chi può disporre le pagine, come «Aggiungi widget».
  - **Con Ada**: Ada mette un grafico in una pagina che c'è già, in una scheda di un'app o nella dashboard di un'area
    solo per chi può disporre le pagine, come nei form.
  - **KPI**: sotto il titolo, che cosa calcola dice «rispetto a ieri», «rispetto agli stessi giorni della settimana
    scorsa», «rispetto agli stessi giorni del mese scorso» e «rispetto allo stesso periodo dell'anno scorso» (prima
    «rispetto a stessi giorni…»). Un titolo già salvato non cambia: se era quello scritto da AdaBox, si corregge in
    «Impostazioni», nella pagina del grafico.

- **Connettore AI, Rivendita e Previsioni: nomi delle chat aggiunte a mano, indirizzi tolti che scollegano subito,
  moduli su misura chiesti, filtro «entro … giorni»** — Connettore AI 1.3.1, Rivendita 1.8.1, Previsioni 1.3.1,
  nessuna migrazione. `modulo aggiorna --tutti`, poi ricaricare gunicorn. Dopo l'aggiornamento non serve altro; se
  il Global Admin aveva già tolto un indirizzo o spento i programmi sul computer, un «Salva» in «Programmi e indirizzi
  ammessi» scollega anche le chat collegate prima con quel ritorno.
  - **Chat AI esterne, nomi**: in «Chat collegate», nel messaggio di «Scollega» e in «Collegamenti» una chat con un
    indirizzo di ritorno aggiunto a mano ha il nome che dichiara o, se non ne ha, il dominio del suo indirizzo (prima
    «Altro»); un programma sul computer è «Programma sul tuo computer» nelle pagine della persona.
  - **Chat AI esterne, «Programmi e indirizzi ammessi»**: togliendo un indirizzo da «Altri indirizzi di ritorno
    ammessi» o spegnendo «Ammetti i programmi sul computer dell'utente», al «Salva» le chat collegate con quel ritorno
    si scollegano subito, in tutte le aziende, con il Global Admin in «Scollegata da»; il messaggio dice quante. Prima
    continuavano a leggere finché qualcuno non le scollegava o restavano 90 giorni senza uso.
  - **Rivendita**: la richiesta di un modulo su misura arriva già «Rifiutata», con il messaggio «Rifiutata dal
    portale: il modulo è su misura e non è nel catalogo dei clienti.», e l'istanza del cliente la chiude; prima il
    portale la scartava e l'istanza la rimandava a ogni sincronizzazione.
  - **Previsioni**: in «Articoli in esaurimento», «entro 7 giorni», «entro 30 giorni» ed «entro 90 giorni» guardano la
    stessa data con cui la lista è ordinata: tengono anche gli articoli senza soglia di riordino che finiscono entro
    quei giorni, che prima ne restavano fuori.

- **Privacy: anonimizzando, via il nome anche dagli eventi delle prenotazioni e dal registro delle modifiche di
  consensi, prenotazioni e richieste** — Privacy 1.1.2, nessuna migrazione. `modulo aggiorna --tutti`, poi
  ricaricare gunicorn (worker e stream ripartono da soli: cambia il manifest). Dopo l'aggiornamento non serve altro; i
  contatti già anonimizzati restano come sono.
  - **Eventi del calendario nati da una prenotazione**: titolo e descrizione si riscrivono come li scrive la
    prenotazione, con il nome che resta al contatto e senza email, telefono e azienda; le note della prenotazione
    restano. Prima restavano con il nome e i recapiti di prima.
  - **Registro delle modifiche** dei consensi del contatto, delle prenotazioni e delle richieste degli interessati
    che lo citano e di quegli eventi: il nome di prima diventa quello che resta al contatto; spariscono le voci dei
    campi svuotati e quelle del contatto e dell'evento, che mostrano il nome di allora; le altre voci restano.
  - **Consensi**: la guida dice che da «Nuovo», da Ada e dalla API si registrano anche le finalità con «Esecuzione di
    un contratto» o «Obbligo di legge», per esempio come prova di un'informativa consegnata (come già prima).
  - La pagina «Anonimizza …» e la guida dicono che cosa si toglie adesso.

- **Posta e calendario: l'appuntamento di una prenotazione spostato nel calendario Google o Microsoft torna anche lì
  all'orario della prenotazione** — Posta e calendario 1.0.2, Calendario 1.3.1 (solo la guida), nessuna migrazione.
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (worker e stream ripartono da soli: cambiano i manifest). Dopo
  l'aggiornamento non serve altro.
  - Se l'operatore sposta nel suo calendario Google o Microsoft l'appuntamento di una prenotazione confermata, in
    AdaBox resta all'orario della prenotazione, come prima, e ora AdaBox lo rimette a quell'orario anche nel suo
    calendario: i due calendari tornano uguali. Prima fuori restava all'orario spostato finché qualcuno non lo
    rimetteva a mano. L'esito del giro, nella pagina «Posta e calendario», lo conta ancora tra gli appuntamenti
    prenotati dai clienti non spostati.

- **Documenti: gli spazi personali dei colleghi restano privati anche nella pagina «Spazi»** — Documenti 1.3.8,
  nessuna migrazione. `modulo aggiorna --tutti`, poi ricaricare gunicorn (worker e stream ripartono da soli: cambiano i
  manifest). Dopo l'aggiornamento non serve altro.
  - **Spazi**: con «I responsabili dei documenti vedono gli spazi personali» spenta (la partenza) un responsabile dei
    Documenti vede gli spazi condivisi e i suoi, non più gli spazi personali dei colleghi: non li apre, non li rinomina
    e non li elimina, come già per i loro documenti. Vale anche per Ada e la API. Accesa, li vede come prima. Quanto
    usano le persone con una quota loro resta in «Quote».
  - **Scheda di uno spazio personale**: non mostra più la sezione «Membri (solo per gli spazi condivisi)», vuota, come
    già il form di «Modifica»; Ada non la legge.

- **Kernel: i dati di partenza dei moduli non tornano più come nel file a ogni aggiornamento** — kernel 1.28.0,
  nessuna migrazione. Prima ogni `modulo aggiorna` ricaricava i dati di partenza dei moduli e li rimetteva come nel
  file, anche nei campi che il file non nomina (tornavano al valore iniziale) e negli elenchi di persone (si
  svuotavano). Ora si caricano solo all'installazione, e per ogni tabella solo se è vuota: reinstallando un modulo con
  i dati rimasti non tornano. Riguarda:
  - **Helpdesk**: il team «Assistenza» perdeva i membri a ogni aggiornamento, e con loro gli avvisi SLA e le email
    destinate al team;
  - **Spese**: le categorie tornavano con limite, ricevuta obbligatoria e tariffa al km del file, e quelle spente si
    riaccendevano;
  - **Impostazioni fiscali**: aliquote IVA e termini di pagamento spenti si riaccendevano, le descrizioni tornavano
    come nel file;
  - **CRM**: fasi (nome, ordine, probabilità, colore), motivi di perdita ed etichette; le fasi eliminate ricomparivano;
  - **To-Do**: un tag riservato a un'azienda tornava di tutte le aziende;
  - **Prodotti** (nome e fattore delle unità di misura), **Progetti** (fasi e tipi di compito), **Helpdesk** (fasi dei
    ticket), **Contatti** (categorie), **Documenti** (tag).

  Basta aggiornare il codice e ricaricare gunicorn: `modulo applica` gira in un processo nuovo, quindi la regola vale
  dal primo `modulo aggiorna`. Ciò che un aggiornamento passato ha già rimesso come nel file non torna da solo:
  chi aveva cambiato quei dati li rimette com'erano (i membri del team «Assistenza», le tariffe delle spese), e da qui
  in poi restano.

- **Privacy: le tre finalità di partenza non tornano più come prima a ogni aggiornamento** — Privacy 1.1.1, nessuna
  migrazione. «Comunicazioni commerciali e newsletter», «Profilazione» e «Comunicazione a partner» si creano
  all'installazione, solo se non c'è nessuna finalità; prima ogni `modulo aggiorna` le rimetteva come nel file,
  riaccendendo quelle spente e annullando nome, descrizione e base giuridica cambiati dal Global Admin. Reinstallando
  il modulo con i dati rimasti non si ricreano. `modulo aggiorna --tutti`; dopo l'aggiornamento non serve altro. Chi
  aveva cambiato una delle tre e l'ha vista tornare come prima dopo un aggiornamento la rimette com'era: da qui in poi
  resta.

## 2026-12-09

- **Documenti e Acquisti: quota degli spazi personali, cartella delle richieste, messaggio di «Blocca», «Da
  riordinare» spiegato** — Documenti 1.3.7, Acquisti 1.6.6 (testo della pagina «Da riordinare» e guida), nessuna
  migrazione. `modulo aggiorna --tutti`, poi ricaricare gunicorn (worker e stream ripartono da soli: cambiano i
  manifest). Dopo l'aggiornamento non serve altro.
  - **Spazi**: la «Quota (MB)» di uno spazio personale è in sola lettura anche per i responsabili (prima si poteva
    cambiare, ma non contava): per gli spazi personali vale la quota della persona, in «Quote». Sugli spazi condivisi
    la cambiano i responsabili come prima.
  - **Richieste**: in «Modifica», «Dove va archiviato» tiene la cartella che la richiesta ha già, anche se chi la
    modifica non la vede più: la richiesta si salva, per esempio con la data nuova, senza dover cambiare cartella. Una
    richiesta nuova offre solo le cartelle che si vedono.
  - **«Blocca»** risponde ««…» bloccato: ora lo modificano solo tu e i responsabili dei Documenti.»: prima diceva
    «solo tu», ma i responsabili dei Documenti lo modificano anche quando è bloccato.
  - **«Da riordinare»** dice sotto il titolo che conta come in arrivo anche le richieste da inviare e gli ordini da
    approvare. La guida degli Acquisti aggiunge che un prodotto con una richiesta da inviare non torna in «Da
    riordinare», mentre nelle «Giacenze» del Magazzino resta «sotto scorta» finché la richiesta non è inviata.

- **Kernel, Studio e Assistente AI: correzioni minori su campi personalizzati, etichette, importazione, guide, KPI e
  scritture di Ada** — kernel 1.27.5, Studio 1.1.2, Assistente AI 1.77.7, Analisi 1.18.1 (solo la guida), senza
  migrazioni. `modulo aggiorna --tutti`, `collectstatic` (cambia `studio/studio.js`), poi ricaricare gunicorn. Dopo
  l'aggiornamento non serve altro.
  - **Campi personalizzati**: escono nell'esportazione in CSV ed Excel quando sono colonne della lista (anche nei
    report pianificati e nelle esportazioni in background); Ada li usa per filtrare, raggruppare e contare.
  - **Etichette di Studio**: valgono anche nei filtri, in «Raggruppa per» e per Ada.
  - **Studio**: l'elenco delle viste ha il nome delle app come nel menu (le viste di base sotto «AdaBox») e la scheda
    «Etichette» non mostra più i nomi tecnici; i messaggi dell'editor nominano riquadri e campi come si vedono. Un
    campo che un aggiornamento aggiunge al form compare in fondo ai form personalizzati, nella sezione «Campi nuovi»,
    con «campi nuovi» nell'elenco delle viste; un campo obbligatorio nuovo c'è sempre.
  - **Esporta e importa di Studio**: il file porta anche i campi di una sola azienda (con nome e partita IVA
    dell'azienda) e il tipo di record dei collegamenti; l'importazione li ritrova o dice perché li salta.
  - **Importazione da file**: le colonne e gli errori delle righe hanno l'etichetta del campo («Riga · Quantità»);
    «Importa da CSV o Excel…» compare anche a chi può solo aggiornare gli elementi, dove l'importazione li aggiorna.
  - **Guide**: la guida di un'app si vede, nella pagina Guida e con Ada, anche a chi usa l'app senza vederne il menu,
    per esempio con il pulsante «Chiedi ad Ada» o con «I miei account esterni».
  - **KPI**: la variazione confronta il periodo in corso con lo stesso tratto del periodo prima (il 9 del mese, dal 1°
    al 9 del mese scorso) e la card lo dice («stessi giorni del mese scorso»).
  - **Form**: i campi collegati propongono anche i record comuni a tutte le aziende (per esempio uno sportello di
    Discuss senza azienda) e tengono sempre il valore già scelto, così quei record si salvano ancora.
  - **Ada**: non imposta password, token e altri segreti (si scrivono a mano nella scheda); i codici di recupero dei
    due fattori stanno con i segreti; se uno specialista locale rifiuta una richiesta, Ada riceve il codice e i
    dettagli restano nel registro del server.
  - **Utenti e ruoli**: per chi non ha un ruolo, il gruppo «Commesse / Lettura» da solo vale «Sola lettura».
  - **Per chi sviluppa i moduli**: `ModelView.righe_della_scheda(request, obj)` sceglie le sezioni di righe che la
    scheda di un elemento mostra e che Ada legge (di base tutte).

- **Connettore AI (Chat AI esterne): correzioni minori su consenso, credenziali per Gemini Enterprise, impostazioni
  di tutta l'istanza e chiamate** — Connettore AI 1.3.0 (kernel 1.26 o successivo), migrazione
  `connettore_ai.0002_credenziali_revocate` (un campo nuovo, «Revocata il» delle chat conosciute).
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano manifest, viste e template; niente `collectstatic`).
  Dopo l'aggiornamento non serve altro: «Ammetti i programmi sul computer dell'utente» e «Altri indirizzi di ritorno
  ammessi» già salvati restano validi, nella pagina nuova.
  - **Solo il Global Admin** cambia ciò che vale per tutte le aziende: «Credenziali per Gemini Enterprise» e la pagina
    nuova «Programmi e indirizzi ammessi», dove passano «Ammetti i programmi sul computer dell'utente (Claude Code,
    Gemini CLI)» e «Altri indirizzi di ritorno ammessi», che escono dalla scheda «Connettore AI» delle impostazioni.
  - **Credenziali per Gemini Enterprise**: in «Credenziali già create» ci sono quelle create, con «Revoca». Revocate,
    Gemini Enterprise non le può più usare e le chat collegate con quelle si scollegano subito.
  - **Ricollegare la stessa chat** per la stessa azienda (per esempio per cambiare le app) scollega da solo il
    collegamento di prima: niente doppioni in «Chat collegate».
  - **Pagina del consenso**: «Solo queste app» propone le app dell'azienda scelta, con «(solo in …)» accanto a quelle
    che la persona non vede in tutte le sue aziende; per gli indirizzi di ritorno aggiunti a mano il titolo nomina il
    loro dominio, per i programmi locali «un programma sul tuo computer».
  - **«Le mie chat AI»**: in «Chat collegate» le app hanno il loro nome; senza collegamento acceso la pagina rimanda a
    «Impostazioni», scheda «Connettore AI».
  - **«Chiamate»**: «Strumento» mostra il titolo, per esempio «Cerca nei dati». Con la protezione dei dati personali
    accesa e il servizio non configurato, la chat riceve «Il servizio che protegge i dati personali non è
    configurato…» e il motivo è «protezione dei dati personali non configurata».
  - **«Chat conosciute»**: «Ultimo uso» si aggiorna anche alle letture delle chat collegate.
  - **Strumenti delle chat**: quelli di un'app riservata ad altre aziende non compaiono più nei collegamenti di
    un'azienda che non la ha.

- **Connettori e SharePoint: correzioni minori su conferme, eventi dei webhook, collegamenti a mano, passaggio dalla
  prova al vero, errori temporanei e documenti bloccati** — Connettori 1.6.0, migrazioni
  `connettori.0012_nato_in_adabox` e `connettori.0013_creato_in_adabox_nella_prova` (un campo nuovo ciascuna: chi è
  nato in AdaBox tra i collegamenti esterni, quali record del sistema finto il giro in prova ha creato in AdaBox);
  SharePoint 1.2.0, migrazioni `sharepoint.0004_da_controllare` (l'etichetta «Da controllare») e
  `sharepoint.0005_file_nati_nella_prova` (un campo nuovo per i file nati sulla SharePoint finta).
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano viste e template, niente `collectstatic`). Dopo
  l'aggiornamento non serve altro. I record arrivati in prova prima dell'aggiornamento non hanno il segno: passando al
  vero restano, come prima, e si eliminano a mano. I record già scritti in Odoo con la chiave di un utente restano
  visibili solo a chi li vede in Odoo: per renderli di tutti si elimina il loro collegamento esterno, come prima.
  - **«Cambia la chiave»** (Webhook): chiede conferma in una finestra prima di cambiare la chiave.
  - **«Riprova»** (Consegne): su un webhook spento la consegna resta «Fallita» e AdaBox dice «Il webhook è spento:
    riaccendilo prima (in «Modifica» spunta «Attivo»), poi premi «Riprova».».
  - **«Eventi»** (Webhook): l'aiuto elenca i tipi di record che mandano avvisi; un evento che non esiste non si salva
    («Eventi che non esistono: …»).
  - **Collegamenti esterni aggiunti a mano**: «Sistema» si sceglie tra «HubSpot», «Salesforce», «Zoho CRM» e «Odoo»;
    su un contatto AdaBox controlla il prefisso `companies:` delle aziende e dice come scriverlo.
  - **Dalla prova al collegamento vero** (Connettori): AdaBox toglie le persone, le aziende e le opportunità che il giro
    in prova ha creato dal sistema finto, tranne quelle che altri dati usano, e un messaggio elenca le une e le altre.
    Cambiando insieme sistema e modalità si tolgono i collegamenti esterni del sistema di prima, non del nuovo.
  - **Odoo con «Ogni utente con la sua chiave»**: «Verifica il collegamento» controlla che all'indirizzo risponda
    Odoo; «Sincronizza ora» senza account collegati risponde «Nessun account collegato: …». Una modifica che non va in
    Odoo perché chi salva non ha collegato il suo account, o perché l'ha salvata un lavoro automatico, lo dice nei
    messaggi del record. Un contatto o un'opportunità nati in AdaBox restano visibili ai colleghi anche dopo essere
    stati scritti in Odoo.
  - **Sistema che per un momento non risponde**: non compaiono più «Da controllare» né «Da ricollegare»; «Ultimo
    esito» finisce con «si riprova più tardi».
  - **Più persone con la stessa email nel sistema esterno**: AdaBox non ne crea un'altra e lo dice («Su … ci sono più
    persone con l'email …: collegane una a mano.»).
  - **«Simula un cliente nuovo» e «Simula una modifica»**: ci sono solo quando comanda il sistema esterno.
  - **«Come funziona»** (Connettori): le opportunità passano solo con l'app CRM; da Odoo compaiono anche appuntamenti e
    ordini di vendita, con quanti ne sono collegati.
  - **SharePoint, «Nei due versi»**: un documento bloccato, cambiato da chi l'ha bloccato, non sostituisce più su
    SharePoint il file cambiato là; un file nuovo con lo stesso nome di un documento bloccato aspetta lo sblocco.
  - **SharePoint in prova**: sulla SharePoint finta vanno solo i file della prova; passando al vero Benvenuto.txt e i
    file simulati vanno nel cestino dei Documenti, e AdaBox lo dice.
  - **SharePoint, «Da controllare»**: colonna e filtro nell'elenco dei collegamenti.
  - **SharePoint, permessi dell'app**: l'aiuto chiede l'accesso in scrittura solo per i versi che scrivono.
  - **SharePoint, cartelle con nomi oltre 120 caratteri**: i loro file non si spostano più su SharePoint.

- **Privacy: anonimizzazione più precisa, richieste aperte in cima e nel riepilogo, consensi da «Nuovo» tra i messaggi,
  finalità e regole di conservazione solo del Global Admin, esportazione da un pulsante** — Privacy 1.1.0, con la
  migrazione `privacy.0002_richiesta_aperta` (un campo nuovo, «Aperta», riempito per le richieste che ci sono già).
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (worker e stream ripartono da soli: cambia il manifest). Dopo
  l'aggiornamento non serve altro.
  - **Anonimizzazione**: «Codice» e «Tipo» del contatto restano anche quando è completa. Nelle prenotazioni si
    svuotano anche l'azienda, e il nome diventa quello che resta al contatto, come «Chi la fa» nelle richieste degli
    interessati; si svuotano le note dei suoi consensi. I testi scritti in ticket, opportunità e messaggi restano.
  - **Documenti da conservare per legge**: sono solo fatture e note emesse, fatture ricevute, consegne spedite,
    ricevimenti della merce già ricevuta, dichiarazioni d'intento e crediti dei clienti. Un preventivo, un ordine, una
    fattura in bozza, un contratto, una riparazione o un finanziamento non rendono più l'anonimizzazione «in parte».
    La pagina «Anonimizza …» elenca che cosa si toglie e che cosa resta.
  - **Richieste**: quelle aperte stanno in cima alla lista anche su Postgres, e c'è il filtro «Aperta». Con l'app
    Riepilogo, in «Il mio riepilogo», nella sezione «Da fare», ci sono le richieste privacy da evadere entro 7 giorni,
    comprese quelle scadute. La regola di conservazione «Richieste degli interessati evase» conta da «Evasa il».
  - **Consensi**: una registrazione fatta con «Nuovo» in «Consensi» o da Ada compare tra i messaggi del contatto, come
    dalla scheda, e si fa solo per finalità attive e contatti non anonimizzati. Nella scheda del contatto le finalità
    con base «Esecuzione di un contratto» o «Obbligo di legge» dicono «non serve il consenso», senza «Registra».
  - **Finalità e Conservazione**: le crea, le cambia e le elimina solo il Global Admin; il livello Responsabile le
    legge, e «Finalità» compare nel menu anche ai livelli Lavoro e Sola lettura.
  - **«Esporta i dati»**: è un pulsante e il file parte solo da lì. Se un elenco supera le 500 righe, in cima al file
    «elenchi_troncati» dice quale e quante righe ha in tutto.

- **Rivendita: pacchetti, richieste, demo, Dashboard e canone più coerenti; l'avviso della licenza scaduta non nomina
  più ICHNOBYTE** — Rivendita 1.8.0, kernel 1.27.4, migrazione `rivendita.0009_link_alla_demo_senza_nomi_tecnici`
  (solo il testo d'aiuto di «Link alla demo», nessun cambio al database). `modulo aggiorna --tutti`, poi
  **ricaricare gunicorn a mano** (cambia anche il kernel) e riavviare il worker (`docker compose restart worker`), che
  fa la sincronizzazione con il portale. Sul portale, perché i clienti leggano il nome di chi vende, compilare
  «Impostazioni», scheda «Rivendita», «Chi vende, nell'avviso della licenza scaduta» (vuota di partenza). La scheda di
  partenza del To-Do («Le attività con scadenza, per te o assegnate ai colleghi.») vale solo dove il modulo in vendita
  non ne ha ancora una: altrimenti «Che cosa fa» si corregge a mano.
  - **Carica un pacchetto**: una versione già sul portale è rifiutata («Pacchetto rifiutato: la versione … è già sul
    portale: …»); per delle modifiche serve una versione più alta. `rivendita_pubblica` la salta e lo dice. Dopo il
    primo pacchetto, nome, riassunto, categoria ed «È un'app» del modulo in vendita restano quelli scelti sul portale.
  - **Pacchetti**: «Elimina» toglie anche il file dall'archivio.
  - **Richieste**: «Approva e attiva», «Demo gestita» e «Rifiuta» aprono una finestra che dice che cosa succede, con
    una nota facoltativa; non ci sono più «Modifica» ed «Elimina». «Approva e attiva» non riesce su un modulo senza
    pacchetto pubblicato. La richiesta di una suite che non è nel catalogo dei clienti arriva già «Rifiutata».
  - **Demo**: una demo gestita o rifiutata si chiude anche sull'istanza del cliente, che non vede più «Demo
    richiesta» e può chiederne un'altra (con il portale e l'istanza tutti e due aggiornati).
  - **Istanze**: nella scheda, «Moduli presenti» con le versioni installate; un piano con «Attivo» spento non si
    sceglie più (chi lo ha lo tiene); «Canone al mese» non conta due volte un modulo in più che l'istanza ha già dal
    piano o da una suite comprata. Il messaggio «Token di …» non cita più nomi tecnici della configurazione.
  - **Dashboard**: «assistente a consumo, mese in corso» comprende la voce oltre la quota; «licenze in scadenza entro
    60 giorni» non conta più quelle già scadute.
  - **Istanze dei clienti**: a licenza scaduta l'avviso e la pagina della sola lettura dicono «Contatta … per
    rinnovarla.» con il nome di chi vende, se il portale lo manda, altrimenti «il tuo fornitore».

- **Previsioni: «Nuova previsione» e la sua nota, la scheda del prodotto, gli articoli finiti o senza soglia, l'ordine
  degli articoli in esaurimento e gli avvisi più chiari; nel Magazzino le richieste da inviare e gli ordini da
  approvare non sono più merce in arrivo** — Previsioni 1.3.0, Magazzino 1.16.4, con la migrazione
  `previsioni.0008_stato_senza_soglia` (lo stato nuovo e una correzione di soli dati). `modulo aggiorna --tutti`
  (toglie anche al gruppo «Previsioni / Responsabile» un permesso che nessuna pagina usava), poi ricaricare gunicorn
  (cambiano viste e template, niente `collectstatic`). Dopo l'aggiornamento non serve altro: gli articoli salvati
  senza soglia passano subito allo stato nuovo; giacenza prevista e date senza gli ordini da inviare, e i messaggi
  nuovi delle previsioni delle Vendite salvate, arrivano con il calcolo della notte (o subito con «Aggiorna»).
  - **«Nuova previsione»** (Previsioni): non compare quando il servizio di previsione non è configurato. La nota
    sotto il titolo dice il motivo vero: Analisi non attiva per l'azienda, il permesso di creare grafici che manca o
    il servizio non configurato.
  - **Scheda del prodotto**: un prodotto tra i 10 più venduti ma con meno di 6 mesi di storia non è più «non tra i
    10 più venduti»: la sezione «Previsioni» dice che la storia è troppo corta per una previsione.
  - **Previsioni delle Vendite**: con meno di 6 mesi di storia la previsione dice «Servono almeno 6 mesi di storia
    (finora …): la previsione comparirà quando ce ne saranno abbastanza.», senza il consiglio pensato per Ada e
    Analisi.
  - **Scheda «Magazzino» e Articoli in esaurimento**: un articolo «Finito» dice «Finito» invece della data con la
    fascia. Un articolo senza soglia di riordino che finisce prima della fine della previsione ha lo stato nuovo
    «Senza soglia di riordino», non più «In ordine». In cima ci sono gli articoli da riordinare o che finiscono prima:
    senza data di riordino conta quella di esaurimento.
  - **Avvisi del calcolo** (Previsioni): senza un Global Admin attivo dicono «Serve un Global Admin attivo: il calcolo
    usa il suo accesso per vedere tutta l'azienda.»; se il servizio rifiuta la richiesta, il motivo dice il codice
    dell'errore e i dettagli vanno nel registro del server, non nella pagina.
  - **In arrivo** (Magazzino): nelle Giacenze, in «Prodotti sotto scorta» e nella «Giacenza prevista» delle Previsioni
    contano gli ordini ai fornitori in «Richiesta inviata», non più le richieste ancora da inviare e gli ordini «Da
    approvare». «Da riordinare» degli Acquisti le conta ancora, per non richiedere due volte la stessa merce.

- **To-Do: «Segna fatta» solo sulle attività aperte, lista dalla scadenza più vicina, chi riceve un'attività ne è
  avvisato, tag per azienda; Riepilogo: si apre da solo una volta al giorno e conta dall'ultima apertura** — To-Do
  1.4.0, con le migrazioni `todo.0005_ordine_per_scadenza` (solo l'ordine), `todo.0006_data_dell_assegnazione` (due
  campi nuovi; le attività già assegnate partono dalla creazione) e `todo.0007_tag_per_azienda`; Riepilogo giornaliero
  1.2.0, con la migrazione `riepilogo.0003_dalle_aperture`. `modulo aggiorna --tutti`, poi ricaricare gunicorn (worker
  e stream ripartono da soli: cambiano i manifest). Dopo l'aggiornamento non serve altro: i tag che ci sono restano
  comuni a tutte le aziende.
  - **To-Do**:
    - «Segna fatta» c'è solo sulle attività «Aperta» o «In corso»; su quelle fatte o annullate non compare, e nemmeno
      Ada o la API lo premono. Per riaprire un'attività si cambia lo «Stato» con «Modifica».
    - In «Attività» in alto ci sono le scadenze più vicine, prima le scadute; quelle senza scadenza sono in fondo.
    - Chi riceve un'attività da un collega (alla creazione o con «Modifica», anche dalla API, dall'importazione o da
      Ada) la segue e trova nei messaggi la nota «Attività assegnata a @…», che lo menziona: gli arriva nella posta di
      Discuss o, senza Discuss, per email. Da allora riceve anche i «Messaggio» della scheda.
    - In «Il mio riepilogo», «attività nuove assegnate a te» conta anche le attività che esistevano già e che un
      collega, o una regola delle Automazioni, ti ha passato da allora; non quelle che ti assegni da solo.
    - L'email «Attività in scadenza» del mattino non va più a chi è disattivato e non elenca le attività delle aziende
      in cui la persona non lavora più.
    - «Tag»: i tag nuovi sono dell'azienda in cui lavori, e il nome è unico nella sua azienda; quelli che ci sono già,
      come «Urgente», «Cliente» e «Interno», restano comuni a tutte le aziende, e li cambia o li elimina solo il
      Global Admin. La colonna «Azienda» dice di quale azienda è un tag o «Tutte (comune)». Nella scelta dei tag di
      un'attività ci sono quelli comuni e quelli dell'azienda; un tag nuovo non può avere il nome di uno comune.
  - **Riepilogo giornaliero**:
    - La finestra si apre da sola alla prima pagina di ogni giorno in cui non l'hai ancora aperto, anche se sei
      rimasto collegato da ieri; non più a ogni accesso, quindi se esci e rientri nello stesso giorno non si riapre.
      L'interruttore si chiama «Apri da solo ogni giorno».
    - Le novità di «Dall'ultimo accesso» contano dall'ultima volta che hai aperto il riepilogo in un giorno
      precedente: in alto «Dall'ultima apertura, …», e la scelta del periodo si chiama «Dall'ultima apertura».
      Durante il giorno restano le stesse, più quelle arrivate dopo. «Aggiorna» non conta come apertura.
    - «Dagli ultimi 30 giorni» parte dalla mezzanotte di 30 giorni fa, senza «(al massimo 30 giorni)»; il limite
      «Guarda indietro al massimo (giorni)» si conta dalla mezzanotte.
    - Sotto una voce con più di 5 record il link dice quanti restano, per esempio «e altri 3…».
    - «Attività pianificate» conta solo quelle dell'azienda in cui lavori, più quelle dei record senza azienda, come
      le voci delle altre app.
    - Nella pagina «Il mio riepilogo», silenziare una voce con la × riporta sempre a una pagina di AdaBox.

- **Analisi e Chiedi ad Ada: le pagine le dispone solo chi può cambiarle, il ricalcolo automatico non sposta l'ora dei
  numeri, «Chiedi ad Ada» dai grafici con la domanda già scritta e anche con «Sola lettura»** — Analisi 1.18.0, con
  la migrazione `grafici.0006_ricalcolo_fallito` (un campo nuovo e il tetto di 720 su «Aggiorna ogni (ore)»), Chiedi
  ad Ada 1.2.0, con il gruppo nuovo «Chiedi ad Ada / Lettura». `modulo aggiorna --tutti` (applica la migrazione, crea
  il gruppo e lo dà a chi ha «Sola lettura» in Chiedi ad Ada nel suo ruolo), poi ricaricare gunicorn e
  `collectstatic` (cambiano `grafici/analisi.js` e `askada/askada.js`). Dopo l'aggiornamento non serve altro.
  - **Pagine** (Analisi): «Aggiungi widget», «Personalizza», «Ripristina» e il menu della pagina compaiono solo a chi
    può disporre le pagine; con «Sola lettura» resta «Aggiorna». «In quali pagine» e «Aggiungi ad altre pagine» ci
    sono solo per chi dispone le pagine e per i grafici della sua Libreria, non per quelli visti in una pagina
    condivisa, che nelle sue pagine non comparirebbero. Un'azione sulle pagine o sui grafici senza il permesso
    risponde 403 invece di aprire la pagina di accesso. Dopo «Nascondi questa scheda» il messaggio dice dove
    rimetterla: in Statistiche, «Schede delle app», «Mostra».
  - **Numeri dei grafici** (Analisi): se il «Ricalcolo automatico» non riesce, il grafico tiene i numeri di prima
    con la loro ora e riprova una scadenza dopo il tentativo; i grafici delle persone disattivate non occupano più i
    posti di ogni giro. Quando un grafico non si riesce a calcolare, la card mostra l'errore senza «dati delle …».
    «Modifica la query» c'è anche sulle previsioni, finché l'azienda ha il servizio di previsione.
  - **Grafici salvati** (Analisi): nella scheda di un grafico «Aggiorna ogni (ore)» arriva al massimo a 720, come
    nelle altre pagine, ed «Elimina» toglie il grafico anche dalle pagine, che non lo contano più tra i loro grafici.
  - **Con Ada** (Analisi): Ada crea una pagina nuova, anche salvando un grafico o preparando una dashboard, solo per
    chi ha il permesso di creare pagine.
  - **Chiedi ad Ada**: dal menu di un grafico di Analisi la finestra si apre con la domanda già scritta. Su una pagina
    con moltissimi numeri e grafici Ada li riceve lo stesso, senza gli ultimi elementi delle liste più lunghe, e sa
    che non sono tutti; prima non ne riceveva nessuno. Il testo della pagina si taglia ai caratteri dell'impostazione
    «Testo della pagina passato all'assistente (caratteri)», anche oltre 12.000. Con la ricerca sul web accesa il
    piede della finestra lo dice. Con il livello «Sola lettura» si fanno domande con il pulsante.

- **Calendario: gli inviti seguono l'evento, le prenotazioni si annullano con conferma e motivo, gli eventi li
  cambiano solo organizzatore, partecipanti e Responsabile** — Calendario 1.3.0, con la migrazione
  `calendario.0003_testi_e_sequenza` (un campo nuovo e testi di aiuto), Posta e calendario 1.0.1, nessuna migrazione.
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (worker e stream ripartono da soli: cambiano i manifest). Dopo
  l'aggiornamento non serve altro.
  - **Inviti**: spostando un evento («Inizio», «Fine», «Tutto il giorno») i partecipanti ricevono «Invito aggiornato:
    …», che lo sposta nel loro calendario; chi viene aggiunto tra i «Partecipanti» riceve l'invito, chi viene tolto
    «Non sei più invitato: …», ed eliminando l'evento tutti ricevono «Annullato: …», con il file che lo toglie dal
    calendario. Per gli eventi già finiti non parte nulla. «Invia di nuovo l'invito» dice a quanti partecipanti è
    partito, o «Nessun invito inviato: …» se nessuno ha un'email. Inviti, cancellazioni e promemoria ai colleghi
    partono dal mittente dell'azienda dell'evento, con il suo nome del prodotto nell'oggetto; il promemoria non va
    più all'organizzatore disattivato. L'aiuto di «Contatti» dice che i contatti non ricevono l'invito.
  - **Eventi**: li cambiano e li eliminano l'organizzatore, i partecipanti e il livello «Responsabile»; gli altri
    colleghi li vedono senza «Modifica», «Elimina» e «Invia di nuovo l'invito», anche da Ada e dalla API.
    L'«Organizzatore» compare nella scheda, in sola lettura. Nel Calendario un evento di più giorni compare in tutti
    i suoi giorni.
  - **Prenotazioni**: «Annulla e avvisa il cliente» apre una finestra con il motivo facoltativo, che il cliente legge
    nell'email. Una prenotazione «Confermata» non si elimina più: va annullata prima; eliminando una «Annullata» se ne
    va anche il suo evento, se era rimasto. Cambiando «Operatore», il nuovo deve essere libero in quell'orario e
    riceve l'invito, quello di prima la cancellazione; il cliente non è avvisato. La pagina pubblica accetta al
    massimo 10 prenotazioni l'ora da uno stesso indirizzo internet («Troppe prenotazioni da questo indirizzo: riprova
    tra un'ora.»).
  - **Tipi di appuntamento**: se l'«Indirizzo» è già usato, anche da un'altra azienda, l'errore lo dice; l'aiuto di
    «Operatori» dice che tra i liberi l'appuntamento va a chi quel giorno ha meno prenotazioni confermate.
  - **Posta e calendario**: l'appuntamento di una prenotazione spostato nel calendario Google o Microsoft non cambia
    orario in AdaBox; l'esito del giro, nella pagina «Posta e calendario», lo conta tra gli appuntamenti prenotati
    dai clienti non spostati.

- **Automazioni: «Prova» su un record per cui le condizioni valgono, «Riprova» solo delle azioni non riuscite, regole
  che valgono subito in tutti i processi, record che non vedi nascosti nello Storico** — Automazioni 1.3.0, migrazione
  `automazioni.0003_chiavi_che_ripartono` (solo dati: le righe già nello Storico di «Un ticket è ancora aperto» e «Un
  preventivo inviato resta senza risposta» prendono la chiave nuova, così le regole non agiscono una seconda volta sugli
  stessi record). `modulo aggiorna --tutti`, `collectstatic` (cambia `automazioni/costruttore.js`), poi ricaricare
  gunicorn (worker e stream ripartono da soli: cambia il manifest). Dopo l'aggiornamento non serve altro.
  - **«Prova»** prova sul record più recente per cui le condizioni valgono, tra gli ultimi 200 del tipo e tra quelli
    che vedi; se non valgono per nessuno lo dice («Le condizioni non valgono per nessuno degli ultimi 200 record:
    adesso la regola non farebbe nulla.») e mostra che cosa farebbe sull'ultimo record se valessero.
  - **«Riprova»** rifà solo le azioni che non erano riuscite (un'email già partita non riparte) e scrive il risultato
    nella stessa riga dello Storico. Se le condizioni non valgono più, o se il «Quando» della regola è passato a un
    altro tipo di record, lo dice e la riga resta.
  - **Storico, «Ultime esecuzioni» e i record in attesa** prima di accendere una regola: dei record che non vedi c'è
    solo «un record che non puoi vedere», senza link e senza il dettaglio delle azioni, e niente «Riprova».
  - Una regola salvata o accesa agisce sui salvataggi al più tardi dopo 10 secondi, qualunque worker del server li
    riceva (prima fino a 5 minuti). Nel controllo delle regole a tempo un record che dà errore lascia la sua riga «Con
    errori» e non annulla le righe degli altri: chi ha già ricevuto un'email non la riceve di nuovo al controllo dopo.
  - Nei testi di attività, note e «Cambia un campo» si riempiono anche `{{ azienda }}`, `{{ marchio }}` e `{{ sito }}`.
    «Data della scadenza», «Importo della scadenza» e «Giorni di ritardo» della fattura ci sono, e si accettano, solo
    con «Una scadenza non è stata pagata» e «Una scadenza si avvicina», anche nei modelli delle email mandati dalla
    regola; l'editor del modello lo ricorda.
  - **«Un ticket è ancora aperto»** riparte quando il ticket viene riaperto (i giorni si contano dalla riapertura) e
    **«Un preventivo inviato resta senza risposta»** quando il preventivo cambia data.
  - Il «Quando» non offre più gli elenchi tecnici o che scrive il sistema (webhook e consegne dei Connettori, chiamate
    e collegamenti del Connettore AI, quote degli utenti, file e collegamenti di SharePoint, importazioni e servizi di
    lettura della Banca, indice e memoria di Ada, caselle di posta, fornitori di pagamento) né il secondo gruppo
    «Contratti» dell'assistenza. Le regole già salvate su questi elenchi continuano ad agire e si possono modificare.
  - «Premi un bottone» non offre i pulsanti che chiedono di scrivere qualcosa prima di partire, come «Rifiuta» con il
    motivo. «Usa questa» di una regola pronta riusa i modelli di email che quella regola pronta ha già creato.
  - «Nuova regola» compare a chi può creare e cambiare le regole, «Regole pronte» a chi può crearle; in testa alla
    pagina «1 regola accesa».

- **Discuss: correzioni minori su permessi, gruppi, Posta in arrivo, sportelli e modelli WhatsApp** — Discuss 1.18.0,
  migrazione `discuss.0020_canale_gruppo` (un campo nuovo; segna come gruppi i messaggi diretti che hanno tre o più
  persone). `modulo aggiorna --tutti`, `collectstatic` (cambia `discuss/chiamata.js`), poi ricaricare gunicorn
  (worker e stream ripartono da soli: cambia il manifest). Dopo l'aggiornamento non serve altro.
  - **Livello «Sola lettura» in Discuss**: nel campo in basso si legge «Con il tuo livello in Discuss leggi le
    conversazioni ma non scrivi.». Non collega né scollega più le chat dei clienti ai contatti e non crea contatti
    dalla chat, non fa entrare gli ospiti in una chiamata (non vede più «Ospiti esterni») e non usa «Trascrivi».
  - **Ospiti nelle chiamate**: li fa entrare solo un collega che è nella chiamata in quel momento e può scrivere.
  - **Schede dei record nelle chat**: hanno gli stessi pulsanti della pagina del record, per esempio «Approva» e
    «Rifiuta» per chi decide senza poter modificare il record.
  - **«Domande dal portale»**: con il Portale installato è una voce del menu di Discuss, per chi può vederle.
  - **«Non disturbare»**: ferma anche le notifiche sul telefono e le email dei messaggi non letti; le notifiche
    restano nella «Posta in arrivo». Tolto «Non disturbare», le menzioni e i messaggi diretti ancora da leggere
    arrivano per email al giro seguente.
  - **«Posta in arrivo»**: «Messaggi diretti» mostra solo i messaggi diretti; ci sono i filtri nuovi «Messaggi nei
    canali» e «Condivisi con te».
  - **Gruppi**: in «Membri e impostazioni» c'è «Esci dal gruppo»; i messaggi restano e nel gruppo si legge «… è
    uscito dal gruppo». Scegliendo le stesse persone di una conversazione che c'è già si apre quella, con il suo nome,
    e AdaBox lo dice.
  - **Sportelli**: con «Risponde solo l'AI» la chat del sito si apre anche senza operatori; negli altri modi il form
    chiede almeno un operatore.
  - **Chat del sito**: l'operatore non ha più «Allega file» e «Messaggio vocale», perché il visitatore non riceve i
    file, e la fascia in alto lo dice.
  - **«Conoscenza del sito»**: una voce copiata dalla wiki si spegne togliendo «Attiva» e resta spenta quando la
    pagina della wiki si salva di nuovo; il resto si cambia nella wiki.
  - **Modelli WhatsApp**: un modello «Approvato» non ha più «Invia a Meta per l'approvazione».

- **Documenti e Wiki: richieste, spazi, quote, archivio e link più coerenti; nella Wiki le pagine con la madre in un
  altro spazio salgono in cima al loro e le domande senza risposta escono dall'indice di Ada** — Documenti 1.3.6,
  Wiki 1.2.0, Assistente AI 1.77.6, con la migrazione `wiki.0003_madre_nello_stesso_spazio` (l'aiuto di un campo e
  una correzione di soli dati). `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano viste e template, niente
  `collectstatic`). Dopo l'aggiornamento non serve altro: Ada non cita più le domande senza risposta già indicizzate,
  che escono dall'indice al prossimo giro dell'«Indicizzazione programmata di documenti, note e record» (con «Mai»,
  dopo `python manage.py ai_indicizza`).
  - **Richieste** (Documenti): cambiando «Richiesto a» o «Entro il» di una richiesta aperta, l'attività «Carica il
    documento: …» passa alla persona e alla data nuove, e la persona nuova segue la richiesta.
  - **Archivio** (Documenti): «Nuova cartella» compare solo a chi crea le cartelle in cima, «Nuova sottocartella»
    solo nelle cartelle in cui si carica. Con più di 500 documenti il numero in alto è quello vero e sopra i
    documenti c'è «Mostrati i primi 500 di … documenti, dal più recente». Un responsabile dei Documenti carica anche
    la versione nuova di un documento bloccato da un collega, come già lo rinominava, lo spostava e lo cestinava.
  - **Spazi e quote** (Documenti): rinominare uno spazio rinomina anche la sua cartella nell'albero; nella modifica di
    uno spazio personale non c'è più la sezione dei membri, che non contavano; chi non è responsabile vede la «Quota
    (MB)» senza poterla cambiare. Spostare documenti da uno spazio all'archivio aziendale o a un altro spazio non li
    conta più una seconda volta nello spazio totale dell'azienda. «spazio usato» della Dashboard conta come
    l'archivio e le quote, versioni comprese.
  - **Condivisioni** (Documenti): nella modifica di un link la cartella e i documenti che ha già restano tra le
    scelte anche se chi lo modifica non li vede più, e salvando il link non li perde.
  - **Caricare una cartella intera in un'area di lavoro** (Assistente AI): oltre i 200 file il messaggio dice di
    caricare gli altri a parte, per esempio una sottocartella alla volta, e non rimanda più a un archivio zip.
  - **Wiki**: le pagine rimaste in uno spazio con la pagina madre in un altro (spostate prima che il ramo seguisse la
    madre) perdono «Sotto la pagina» e salgono in cima al loro spazio, senza cambiare spazio. Ada non legge più le
    domande senza risposta, che restano in «Domande senza risposta» per i responsabili. L'aiuto di «Tutta l'azienda
    legge» parla del ruolo «Legge e scrive».

- **Privacy: l'anonimizzazione toglie anche l'utente del portale rimasto senza accesso; la ricerca di Ada nella
  conoscenza segue le colonne scelte in Studio** — Privacy 1.0.7, Assistente AI 1.77.5, nessuna migrazione.
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (worker e stream ripartono da soli: cambiano i manifest). Dopo
  l'aggiornamento non serve altro.
  - **Anonimizzazione** (Privacy): se l'accesso al portale del contatto era già stato eliminato, in «Accessi al
    portale», da Ada o dalla API, il suo utente restava disattivato ma con nome utente, email e nome. Ora
    l'anonimizzazione lo tratta come l'utente di un accesso: nome utente «anonimizzato-» seguito da un numero, senza
    email, nomi e password, senza Google o Microsoft collegati; si cancellano le sue domande all'assistente del
    portale, anche quelle fatte per l'azienda di cui fa parte, con le voci in «Domande senza risposta», e le chat
    interne di Ada con le risposte; nel registro delle modifiche dell'accesso eliminato non c'è più la sua email. Le
    stesse domande ora sono anche nel file del contatto. L'utente si riconosce dall'email del contatto come nome
    utente, cioè è quello che un nuovo invito riprenderebbe, o, per un contatto senza persone collegate, dalle domande
    all'assistente del portale con il contatto come cliente. Non si toccano mai gli utenti interni, quelli con un
    accesso e quelli delle persone collegate a un'azienda. Gli utenti rimasti così dalle anonimizzazioni già fatte
    non cambiano.
  - **Ricerca di Ada nella conoscenza** (Assistente AI): dei record indicizza i campi della vista con le colonne
    scelte in Studio, come li legge Ada. Un campo che la vista non fa modificare e che Studio toglie dalla lista,
    per esempio la categoria dei movimenti di banca, esce anche dall'indice al prossimo giro dell'«Indicizzazione
    programmata di documenti, note e record» (con «Mai», dopo `python manage.py ai_indicizza`). Senza
    personalizzazioni di questo tipo non cambia niente.

- **Ada cerca solo nei campi che legge; Chiedi ad Ada solo con i modelli locali anche dalla «Posta in arrivo» e dalla
  Dashboard e dalle pagine di Analisi con grafici sui Documenti** — Assistente AI 1.77.4, Chiedi ad Ada 1.1.3,
  Documenti 1.3.5 (solo la guida), nessuna migrazione. `modulo aggiorna --tutti`, poi ricaricare gunicorn (worker e
  stream ripartono da soli: cambiano i manifest). **Dopo l'aggiornamento non serve altro**: l'aggiornamento
  dell'Assistente AI mette in coda per il worker il lavoro `ai.conoscenza.riallinea_record`, che parte dopo cinque
  minuti e ricalcola i pezzi dei record già nell'indice della conoscenza; in «Lavori» se ne vede l'esito (quanti
  aggiornati e quanti tolti). Gira anche con l'«Indicizzazione programmata di documenti, note e record» su «Mai
  (solo dopo i caricamenti e a mano)» e non aggiunge pezzi nuovi. Cambiano solo i pezzi dei record che hanno un
  valore in un campo tolto, e solo di questi si rifà il vettore; tutti gli altri restano come sono. I pezzi cambiati
  si trovano subito per parole e di nuovo per significato quando il giro programmato ne rifà il vettore (con «Mai»,
  dopo `python manage.py ai_indicizza`).
  - **Ricerca di Ada nella conoscenza** (record, note e documenti): dei record indicizza solo i campi di testo che
    Ada legge anche nelle liste e nelle schede. Escono le impronte (del PIN del chiosco, del documento accettato, dei
    movimenti di banca), il token di verifica di WhatsApp e i campi interni, che la vista non mostra né fa
    modificare: per esempio chi ha accettato un preventivo e il motivo del rifiuto, il progressivo di invio delle
    fatture, il conto per lo studio dei movimenti di banca, l'ultimo errore di una connessione, i percorsi interni
    dei file di SharePoint. L'IBAN resta fuori come prima.
  - **Chiedi ad Ada**, con una cartella «Riservata per l'assistente» nell'azienda, risponde solo con i modelli locali
    anche:
    - dalla «Posta in arrivo» di Discuss, sempre, come da «Cerca ovunque»: le notifiche delle richieste di documenti
      restano anche dopo la chiusura e chi segue un documento ne riceve le modifiche. Conta anche una cartella
      riservata di un'altra delle aziende di chi chiede, perché la posta raccoglie le notifiche di tutte;
    - dalla propria Dashboard e dalle pagine di Analisi (una pagina, la scheda di un'app, la dashboard di un'area di
      lavoro, un grafico salvato da solo) con un grafico o una tabella salvati su una lista dei Documenti, per
      esempio i documenti per cartella o le richieste, o su una lista che ne mostra i file, come i file di
      SharePoint. I KPI restano liberi. Lo stesso vale quando Ada legge una pagina di Analisi in chat.
  - «Le mie attività» e «Il mio riepilogo» guardano le richieste di documenti aperte fatte a chi chiede, in tutte le
    sue aziende: una richiesta fatta a un collega non rende più riservate le pagine degli altri, una fatta a te in
    un'altra azienda le rende riservate anche mentre lavori in questa.

- **Privacy: l'anonimizzazione toglie anche le domande senza risposta e le chat interne di Ada dell'assistente del
  portale, e l'email dell'utente del portale dal registro delle modifiche** — Privacy 1.0.6 e Discuss 1.17.0, con la
  migrazione `discuss.0019_domanda_senza_risposta_dal_portale` (un campo nuovo, e il collegamento delle voci già
  scritte). `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano l'assistente del portale, «Esporta i dati» e
  «Anonimizza…»).
  - **«Esporta i dati»**: con le domande all'assistente del portale, nel file escono anche le voci che l'assistente ha
    scritto per lo staff in «Domande senza risposta» dello sportello quando non sapeva rispondere, con il nome del
    cliente e la domanda.
  - **«Anonimizza…»**: con le domande della persona all'assistente del portale cancella anche quelle voci, e cancella
    le chat interne di Ada in cui l'assistente del portale ha scritto le risposte al suo utente del portale: ne resta
    solo il costo, come per le chat eliminate. Le chat con Ada degli utenti interni non si toccano. Nello «Storico
    delle modifiche» dei record che la persona ha cambiato dal portale, per esempio le richieste di assistenza che ha
    aperto, in «Chi» compare «anonimizzato-» seguito da un numero al posto della sua email.
  - **Discuss**: le voci di «Domande senza risposta» che vengono dal portale sono collegate alla domanda del cliente e
    si cancellano con lei. L'aggiornamento collega quelle già scritte, riconosciute dallo sportello, dal testo esatto
    («[portale, <cliente>] <domanda>») e dal momento; quelle che non riconosce, perché da allora il nome del cliente è
    cambiato o la domanda non c'è più, restano come prima, senza collegamento. Le anonimizzazioni già fatte non si
    ripuliscono da sole: le loro voci in «Domande senza risposta», le chat interne di Ada e il registro delle
    modifiche restano come erano.

- **Impronte, token di verifica e IP fuori da Ada e da Analisi, previsioni solo su date che la vista mostra, Studio
  con i campi personalizzati delle proprie aziende, «Grafici salvati» senza «Pagina»** — kernel 1.27.3, Previsioni
  1.2.1, Studio 1.1.1, Analisi 1.17.1, nessuna migrazione. Dopo l'aggiornamento `modulo aggiorna --tutti`, poi
  **ricaricare gunicorn a mano**: cambia anche il kernel, e l'osservatore ricarica da solo soltanto quando cambia il
  `__manifest__.py` di un modulo. Riavviare anche il worker e lo stream (`docker compose restart worker stream`): i
  turni di Ada, le previsioni della notte e gli aggiornamenti dei grafici usano il codice cambiato.
  - Ada, Analisi, i grafici e le chat esterne non leggono, non filtrano, non sommano, non raggruppano e non ordinano
    più per le impronte (del PIN del chiosco, del documento accettato dal cliente, dei movimenti di banca, dei client
    delle chat esterne), per il token di verifica di WhatsApp e per l'indirizzo IP da cui il cliente ha accettato un
    preventivo: la risposta è «La vista non ha il campo «…».». L'IP resta nella scheda del preventivo, nel registro
    delle modifiche e nel file di «Esporta i dati» della Privacy; le impronte e il token di verifica non entrano più
    nel registro delle modifiche né in quel file.
  - Una previsione, da Ada o con «Nuova previsione», si fa solo su una data che la vista mostra, come i raggruppamenti
    per data dal 2026-12-07: per una data interna la risposta è «Non si raggruppa per «…»: non è tra i campi che la
    vista mostra.». Le previsioni pronte non cambiano.
  - Studio: chi non è Global Admin trova tra le «Colonne» e i campi da collocare dell'editor, e conta nel widget
    «campi personalizzati» della Dashboard, solo i campi personalizzati validi per tutte le aziende e quelli delle
    aziende in cui lavora, come in «Campi personalizzati». Un campo di un'altra azienda già messo in una vista resta
    quando salva.
  - «Grafici salvati» non ha più la colonna «Pagina», sempre vuota: un grafico può stare in più pagine. La scheda
    «Modifica» di un grafico salvato si apre (prima dava un errore) e cambia «Titolo» e «Aggiorna ogni (ore)»; il
    tipo si cambia dalla card o da «Modifica la query».

- **Privacy: la frase della consegna diretta esce dalle note per il fornitore, nel file anche categorie ed elenchi
  collegati; assistente del portale con le sole domande del cliente di adesso** — Privacy 1.0.5, Acquisti 1.6.5 e
  Discuss 1.16.0, con la migrazione di soli dati `discuss.0018_domande_portale_degli_anonimizzati`. `modulo aggiorna
  --tutti`, poi ricaricare gunicorn (cambiano la pagina «Anonimizza …» e la sezione «Assistente» del portale).
  - **«Anonimizza…»**: negli ordini ai fornitori che spediscono direttamente al contatto, oltre all'indirizzo di
    consegna copiato, toglie dalle «Note per il fornitore» la frase «Spedire direttamente a …» che AdaBox scrive quando
    crea l'ordine da una vendita, se ha ancora il nome del contatto e l'indirizzo dell'ordine. Il resto della nota,
    scritto a mano, resta com'è; se l'anonimizzazione è in parte, la frase resta come l'indirizzo quando è la sede o un
    indirizzo di fatturazione. I messaggi degli ordini, come «Il fornitore ha spedito a …», e il loro registro delle
    modifiche restano.
  - **«Esporta i dati»**: ogni record del file ha anche gli elenchi dei record a cui è collegato, nella forma dei
    collegamenti: per esempio `"categorie": [{"id": 3, "descrizione": "VIP"}]` per le categorie del contatto, o le
    etichette di un'opportunità. Degli utenti di AdaBox, come i partecipanti a un evento, c'è solo il numero; negli
    elenchi di contatti, come i contatti di un evento, i fornitori di una gara o i contatti di un segmento, c'è solo il
    contatto del file.
  - **Assistente del portale**: la sezione «Assistente» mostra, e dà all'AI come contesto, solo le domande fatte per il
    cliente di adesso. Chi è invitato di nuovo per un contatto di un altro cliente con la stessa email, o il cui
    contatto cambia «Società», non rivede più le domande fatte prima per l'altro cliente. Nel file di «Esporta i dati»
    della persona restano tutte, come prima.
  - L'aggiornamento di Discuss cancella le domande all'assistente del portale, con le risposte, rimaste dalle
    anonimizzazioni fatte prima di Privacy 1.0.4. Riguarda solo gli utenti anonimizzati (nome utente
    «anonimizzato-…», non attivi, senza email): quelli sospesi o rimasti senza accesso tengono le loro domande.

- **Chiedi ad Ada con le cartelle riservate: «Cerca ovunque», le schede con documenti riservati e le pagine con le
  attività restano nei server dell'azienda** — Assistente AI 1.77.3, Chiedi ad Ada 1.1.2 e Documenti 1.3.4 (solo le
  guide), nessuna migrazione. `modulo aggiorna --tutti`, poi ricaricare gunicorn.
  - Quando nell'azienda c'è una cartella «Riservata per l'assistente», anche senza app riservate, «Chiedi ad Ada»
    rende la chat riservata e risponde solo con i modelli locali da queste pagine, che prima restavano libere:
    - «Cerca ovunque», sempre: tra i risultati ci sono anche i nomi dei documenti e delle cartelle;
    - la scheda di un record di qualunque app (un cliente, un ordine…) quando la sua sezione «Documenti» ha un
      documento di una cartella riservata o di una sua sottocartella, per esempio un allegato raccolto da una
      cartella dentro quella riservata;
    - «Le mie attività», «Il mio riepilogo» e la «Posta in arrivo» di Discuss quando nell'azienda c'è una richiesta
      di documenti aperta verso una cartella riservata: mostrano «Carica il documento: …» con il titolo della
      richiesta. Quando nessuna è più aperta tornano libere.
  - La finestra dice «Questa pagina è riservata…» e in «Domande fatte» restano solo la pagina, senza la parte dopo
    «?», e la data.
  - Restano libere la Dashboard, Analisi, le liste delle altre app e la scheda di un record senza documenti riservati.
    «Riassumi con Ada» e «Scrivi con Ada» su un record di un'altra app non cambiano: ad Ada vanno i campi e i messaggi
    del record, non i suoi documenti.
  - Senza cartelle riservate nell'azienda non cambia nulla.

## 2026-12-07

- **Doppioni fermati anche dalla API e da Ada, raggruppamenti solo per i campi che la vista mostra, «Campi
  personalizzati» delle proprie aziende** — kernel 1.27.2, nessuna migrazione. Dopo l'aggiornamento **ricaricare
  gunicorn a mano**: cambia solo il kernel, e l'osservatore ricarica da solo soltanto quando cambia il
  `__manifest__.py` di un modulo. Riavviare anche il worker e lo stream (`docker compose restart worker stream`):
  i turni di Ada, le attività pianificate e gli aggiornamenti dei grafici usano il codice cambiato.
  - Un doppione che la pagina già fermava (per esempio una seconda targa uguale in «Veicoli», una seconda scheda per
    la stessa persona in «Capacità e consegne») ora lo fermano allo stesso modo anche la API e Ada: la API risponde
    422 con il messaggio in «errori» (per esempio «Veicolo con questa Azienda e Targa esiste già.»), Ada lo dice
    nella proposta, e non si salva nulla. Prima la API rispondeva con un errore 500 e Ada con un errore generico.
  - Ada, Analisi, le misure aziendali e le chat esterne raggruppano solo per i campi che la vista mostra: quelli della
    lista, della scheda e del form, più i filtri, «Raggruppa per» e gli assi del grafico della vista; lo stesso per il
    campo data di un KPI. Per un campo di un elemento collegato (per esempio la città del cliente di un ordine) conta
    ciò che mostra la vista di quell'elemento. Per un campo interno la risposta è «Non si raggruppa per «…»: non è tra
    i campi che la vista mostra.». I filtri e le misure restano come prima.
  - «Campi personalizzati»: chi non è superutente (il Global Admin) vede, apre, cambia ed elimina solo i campi validi
    per tutte le aziende («Azienda» vuota) e quelli delle aziende in cui lavora, anche dalla API e con Ada. Nel campo
    «Azienda» sceglie solo tra le sue aziende (o lo lascia vuoto, per tutte) e il filtro «Azienda» della lista propone
    solo quelle. Il Global Admin vede e cambia tutti i campi, come prima.

- **Privacy: domande del portale nel file e tolte con l'anonimizzazione, indirizzi delle consegne dirette e registro
  degli indirizzi puliti, nomi accanto ai collegamenti** — Privacy 1.0.4, nessuna migrazione. `modulo aggiorna
  --tutti`, poi ricaricare gunicorn (cambia la pagina «Anonimizza …»).
  - **«Esporta i dati»** mette nel file le domande che la persona ha fatto all'assistente del portale, con le
    risposte, anche quelle fatte per l'azienda di cui fa parte; nel file di un'azienda non ci sono quelle delle
    persone collegate. Escono anche i segmenti in cui il contatto è aggiunto o escluso a mano.
  - Nel file, dove un record ne cita un altro, accanto al numero c'è il nome: per esempio `"societa": {"id": 12,
    "descrizione": "Acme Srl"}` invece di `"societa": 12`. Per gli utenti di AdaBox (responsabile, commerciale…)
    resta solo il numero.
  - Gli ordini ai fornitori che spediscono direttamente al contatto, i costi accessori dei ricevimenti e i contratti
    dei veicoli che hanno il contatto come fornitore non escono nel file, come prima: sono documenti del fornitore o
    dati commerciali.
  - **«Anonimizza…»** cancella le domande della persona all'assistente del portale, anche se l'anonimizzazione è in
    parte; quelle delle persone collegate a un'azienda restano. Negli ordini ai fornitori che spediscono direttamente
    al contatto svuota l'indirizzo di consegna copiato lì (in parte resta se è la sede o un indirizzo di
    fatturazione); l'ordine resta collegato al contatto. Dal registro delle modifiche degli indirizzi cancellati
    spariscono gli indirizzi e i valori di prima, come già per le coordinate bancarie.
  - Le anonimizzazioni fatte prima dell'aggiornamento non si ripetono: le domande, gli indirizzi copiati e il
    registro degli indirizzi rimasti allora restano.

- **Chiedi ad Ada: le pagine dei Documenti con cartelle riservate restano nei server dell'azienda** — Assistente AI
  1.77.2, Chiedi ad Ada 1.1.1 e Documenti 1.3.3 (solo le guide), nessuna migrazione. `modulo aggiorna --tutti`, poi
  ricaricare gunicorn.
  - Quando nell'azienda c'è una cartella «Riservata per l'assistente», «Chiedi ad Ada» da una pagina dei Documenti
    rende la chat riservata e risponde solo con i modelli locali: l'archivio aperto su qualunque cartella, anche
    libera, o con una ricerca (l'albero mostra tutte le cartelle che la persona vede), le liste di documenti e
    cartelle, le richieste, le condivisioni, gli spazi, le quote, i tag, i form di modifica e le altre pagine del
    modulo. Prima era riservata solo la scheda di un documento o di una cartella riservata. La finestra dice
    «Questa pagina è riservata…» e in «Domande fatte» restano solo la pagina, senza la parte dopo «?», e la data.
  - Restano libere la scheda di un documento e quella di una cartella che non stanno in una cartella riservata.
  - «Riassumi con Ada» e «Scrivi con Ada» su una richiesta, una condivisione o uno spazio seguono la stessa regola,
    come già le letture di Ada in chat: prima contava solo la cartella della richiesta o della condivisione, non i
    documenti scelti in una condivisione.
  - Senza cartelle riservate nell'azienda non cambia nulla.

## 2026-12-06

- **Chat AI esterne che si scollegano davvero, cartelle riservate anche nelle viste di SharePoint** — Connettore AI
  1.2.2, Assistente AI 1.77.1, nessuna migrazione. `modulo aggiorna --tutti` (crea il lavoro pianificato nuovo
  «Revoca dei collegamenti alle chat AI esterne non più ammessi», ogni ora), poi ricaricare gunicorn.
  - Spegnere «Le persone di questa azienda possono collegare adabox alle chat AI esterne» scollega subito tutte le
    chat collegate nell'azienda. Riaccendendola, ognuno collega di nuovo la sua chat e dà un consenso nuovo: i
    collegamenti di prima non riprendono più a leggere da soli.
  - Lo stesso quando alla persona si toglie il permesso di collegare o l'azienda, o quando il suo utente viene
    disattivato: la chat si scollega (subito per l'utente disattivato, altrimenti alla prima lettura che chiede o al
    più tardi entro un'ora) e non riprende se il permesso torna. In «Collegamenti» resta come scollegata, senza
    «Scollegata da».
  - Dopo l'aggiornamento, i collegamenti rimasti aperti nelle aziende che avevano già spento il collegamento, o di
    persone che non hanno più il permesso, si scollegano al primo giro del lavoro nuovo.
  - Le cartelle dei Documenti riservate per l'assistente valgono anche in «File allineati» e «Collegamenti» di
    SharePoint, che mostrano nomi e percorsi dei file: una chat di Ada che apre un file allineato di una cartella
    riservata, o un collegamento che ne contiene una, o che cerca e conta in quelle liste mentre ce n'è uno, diventa
    riservata e risponde solo con i modelli locali; le chat esterne ricevono «Fonte riservata: si consulta solo
    dentro adabox, con modelli locali.» Vale anche per «Chiedi ad Ada» aperto da quelle pagine. La regola è generale:
    vale per ogni vista di un'app che punta a un documento o a una cartella dei Documenti.
  - Nei conteggi di Ada su più aziende contano anche le cartelle riservate delle altre aziende lette.

- **Studio: «Lavoro» vede le viste adattate e i campi personalizzati, solo il «Responsabile» li cambia** — Studio
  1.1.0, nessuna migrazione, un gruppo nuovo «Studio / Utente». `modulo aggiorna --tutti` crea il gruppo e riallinea
  chi ha un ruolo; `collectstatic` (cambia `studio/studio.js`), poi ricaricare gunicorn.
  - **Dopo l'aggiornamento chi aveva il livello «Lavoro» in Studio non cambia più le viste né i campi
    personalizzati.** Con «Lavoro» (il livello di partenza dei ruoli) e con «Sola lettura» si aprono «Viste» e
    l'editor in sola lettura («Sola lettura: vedi com'è adattata la vista, ma non la cambi.»), con lo «Storico», si
    scarica il file con «Esporta» e si vede l'elenco dei «Campi personalizzati»; non si salva, non si ripristina, non
    si usa «Importa…» e non si creano, cambiano o eliminano campi personalizzati. Prima «Lavoro» faceva tutto, come
    «Responsabile», per tutte le viste e in tutte le aziende. Chi deve adattare le viste va portato a «Responsabile»
    in Studio, da «Utenti e ruoli»; chi non ha un ruolo tiene i gruppi che aveva.
  - Con «Sola lettura» ora si aprono anche le «Viste» (prima solo l'elenco dei campi personalizzati); i numeri di
    Studio nella Dashboard li vede chi apre le Viste.

- **Importazione da file e campi personalizzati** — kernel 1.27.1, nessuna migrazione. `modulo aggiorna --tutti`,
  poi ricaricare gunicorn (cambia il kernel).
  - **Aggiornando i record esistenti** («Aggiorna i record esistenti con lo stesso …»), i campi personalizzati che il
    file non ha restano come sono; prima si svuotavano su tutti i record del file. Chi ha già aggiornato da file
    elementi con campi personalizzati controlli quei valori.
  - In «Importa da CSV o Excel…» i campi personalizzati dell'azienda si associano a una colonna come gli altri, con
    la loro etichetta, e sono già scelti se la colonna si chiama come l'etichetta o come il nome tecnico; quelli
    associati si aggiornano.
  - Un campo personalizzato «Obbligatorio» non impedisce più di importare elementi nuovi: si importa dalla sua
    colonna, e se il file non ce l'ha la «Prova a secco» lo dice con il suo nome («Zona», non «Prop zona»).

- **SharePoint segue i permessi dei Documenti; niente più contenuti persi nei conflitti né file sostituiti su
  SharePoint** — SharePoint 1.1.0, migrazioni `sharepoint.0002` e `sharepoint.0003`. `modulo aggiorna --tutti`, poi
  ricaricare gunicorn (cambiano viste e template, niente `collectstatic`).
  - Nella «Cartella dei Documenti» di un collegamento, nella pagina e con Ada, compaiono solo le cartelle che chi lo
    crea o lo modifica vede nei Documenti insieme a tutte le loro sottocartelle. Un collegamento su una cartella che
    non si vede tutta si guarda soltanto: niente «Modifica», «Elimina» né pulsanti. Un Responsabile di SharePoint
    senza accesso ai Documenti non collega più nessuna cartella: se deve farlo, gli serve anche il ruolo dei Documenti.
  - «File allineati» (lista, ricerca, Ada) mostra solo i file delle cartelle che chi guarda vede nei Documenti.
    L'«Ultimo esito» non elenca più i file: dice «Da guardare: … file, nella scheda del collegamento.», e la scheda li
    elenca sotto «Da guardare:» solo a chi vede le loro cartelle; agli altri dice quanti sono. La migrazione toglie i
    nomi dagli esiti già salvati, fino al giro dopo. «Sulla SharePoint finta» la vede solo chi vede la cartella
    collegata con le sottocartelle.
  - Con «Versioni precedenti da tenere per ogni documento» a 0, un file cambiato sia in AdaBox sia su SharePoint non
    perde più il contenuto di AdaBox: resta in un documento accanto, «Nome (copia di adabox).pdf», e la scheda lo dice.
  - Caricamenti e rinomine verso SharePoint non sostituiscono più un altro file che là ha lo stesso nome: il documento
    arriva come «Nome (2).pdf» e la scheda lo dice. Il file già abbinato si aggiorna come prima, anche se su
    SharePoint l'hanno spostato. Dopo aver cambiato cartella, sito o percorso di un collegamento verso SharePoint, i
    documenti che là trovano file con il loro nome arrivano con un nome nuovo invece di sostituirli.

- **Connettori: «Lavoro» legge, «Responsabile» scrive; i dati di Odoo per utente restano nascosti; un collegamento
  esterno rotto non ferma i giri** — Connettori 1.5.0, migrazioni `connettori.0009`, `0010` e `0011` (i collegamenti
  esterni ricordano se sono arrivati con la chiave di un utente, e ciò che ognuno vede è legato a lui invece che al suo
  account) e un gruppo nuovo, «Connettori / Utente». `modulo aggiorna --tutti` applica le migrazioni, crea il gruppo e
  riallinea chi ha un ruolo; poi ricaricare gunicorn.
  - **Dopo l'aggiornamento chi aveva il livello «Lavoro» in Connettori non cambia più nulla.** Con «Lavoro» (il
    livello di partenza dei ruoli, anche di «Collaboratore» e «Supervisore») e con «Sola lettura» si vedono
    «Collegamenti», «Webhook», «Consegne» e «Collegamenti esterni», ma non si creano, cambiano o eliminano, non si
    premono i pulsanti e non si vede la chiave dei webhook. Non c'è più nemmeno «Vede anche i dati esterni che il
    sistema mostra ad altri utenti»: dei dati arrivati da Odoo con «Ogni utente con la sua chiave» ognuno vede solo i
    suoi. Prima «Lavoro» faceva tutto, come «Responsabile». Chi amministra le integrazioni va portato a
    «Responsabile» in Connettori, da «Utenti e ruoli»; chi non ha un ruolo tiene i gruppi che aveva.
  - Nella scheda di un webhook «Ultime consegne» è una sezione a parte, per chi vede le consegne; «Chiave e firma»
    resta a chi può modificare i webhook.
  - **I contatti, le opportunità, gli appuntamenti e gli ordini arrivati da Odoo con «Ogni utente con la sua chiave»
    restano visibili solo a chi li vede in Odoo** anche se il collegamento si spegne, perde «Ogni utente con la sua
    chiave» o si elimina; prima diventavano visibili a chiunque vedesse quei record. Tornano alle regole di sempre
    solo eliminando il loro collegamento esterno in «Collegamenti esterni».
  - Quando comanda il sistema esterno, una persona del CRM si aggancia per email solo a un contatto di tipo persona:
    un contatto di tipo azienda con la stessa email resta com'è.
  - In «Collegamenti esterni» il «Nuovo», la API e Ada rifiutano un «Record» che non c'è o è di un'altra azienda
    («Il record non esiste in questa azienda.»), e un record o un identificativo già collegati danno un errore invece
    di un errore del server.
  - Un collegamento esterno a un record che in AdaBox non c'è (salvato a mano con un numero sbagliato, o rimasto dopo
    aver eliminato un contatto arrivato dal CRM) non ferma più i giri: quel record si salta, il collegamento mostra
    «Da controllare» e «Ultimo esito» dice «saltati … record con un collegamento esterno a un record che in adabox
    non c'è (…): correggili o eliminali in «Collegamenti esterni»». Dopo l'aggiornamento conviene guardare «Ultimo
    esito» dei collegamenti fermi da tempo. Quando comanda AdaBox, una persona o un'azienda del CRM già collegata a un
    altro contatto non si sovrascrive più: «Ultimo esito» dice «Il record … è già collegato a un altro record di
    adabox …».
  - Riaccendere un webhook (spuntare «Attivo») azzera «Fallimenti di fila» e «Disattivato da solo il»: un errore
    passeggero non lo rispegne più subito, e «Spento» compare nella scheda solo a webhook spento.

- **Privacy: anonimizzare un'azienda non tocca le persone collegate; coordinate bancarie anonimizzate ed esportate;
  nel file esportato niente schede di altri** — Privacy 1.0.3, nessuna migrazione. `modulo aggiorna --tutti`, poi
  ricaricare gunicorn.
  - **«Anonimizza…» su un'azienda** non svuota più email, telefono e cellulare delle persone collegate (quelle con
    l'azienda in «Società»): restano con i loro dati e collegate all'azienda anonimizzata. La pagina «Anonimizza …»
    lo ricorda; per anonimizzare una persona si apre la sua scheda. I recapiti tolti da un'anonimizzazione fatta
    prima dell'aggiornamento non tornano.
  - **L'anonimizzazione completa cancella anche le coordinate bancarie** (IBAN, BIC e banca), le condizioni di
    vendita o d'acquisto e la posizione fiscale del contatto, e dal registro delle modifiche spariscono i loro valori
    di prima. Con documenti da conservare, cioè nell'anonimizzazione in parte, restano come i dati fiscali.
  - **«Esporta i dati»** mette nel file anche le coordinate bancarie, le condizioni di vendita o d'acquisto e la
    posizione fiscale, e di ogni record anche i campi che non si scrivono a mano (codice del contatto, numero, stato
    e totali di fatture e ordini, numero del ticket, punteggio dell'opportunità, date calcolate). Di un'azienda, delle
    persone collegate escono solo i nomi, non più le loro schede. Il file resta completo per il contatto, anche con i
    record delle app che chi esporta non vede: per questo lo scarica solo chi ha il livello Responsabile di Privacy,
    come prima.

## 2026-12-04

- **Le guide di Privacy, Connettori, Connettore AI, SharePoint e Studio** — Privacy 1.0.2, Connettori 1.4.2,
  Connettore AI 1.2.1, SharePoint 1.0.2, Studio 1.0.1 (nessuna migrazione). Nella pagina «Guida» e per Ada, a chi vede
  le app; `modulo aggiorna --tutti` aggiorna le versioni, poi ricaricare gunicorn perché le guide nuove compaiano.

- **Analisi: «Modifica la query» tiene i filtri, numeri dell'azienda giusta, «Ripristina» solo nelle schede delle
  app** — Analisi 1.17.0, migrazione `grafici.0005`. `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano
  viste e template, niente `collectstatic`). Alla prima apertura dopo l'aggiornamento i grafici si ricalcolano una
  volta: i numeri tenuti da parte prima non hanno un'azienda (se il ricalcolo non riesce restano, come in un guasto).
  - «Modifica la query» → «Salva le modifiche» cambia solo quello che il costruttore mostra: i filtri e la ricerca
    messi da Ada, i filtri scelti con «Filtra», il periodo dei pulsanti e «Confronta» restano. Il costruttore li
    elenca sotto i «Filtri» («Restano anche, senza comparire qui») e l'«Anteprima» li conta. Cambiando vista, i
    filtri della vista di prima si tolgono, e un messaggio lo dice; così il periodo dei pulsanti se il grafico non è
    più raggruppato per una data.
  - «Modifica la query» non compare più, nella card e nella pagina del grafico, dove il costruttore non sa riaprire
    il grafico: quelli che Ada fa sulle misure dell'azienda (fatturato, ordinato…) e le tabelle salvate dalla chat.
  - I numeri tenuti da parte di un grafico valgono per l'azienda in cui sono stati calcolati: chi lavora per più
    aziende, dopo il cambio di azienda, vede il grafico ricalcolato per quella (anche «Scarica CSV»), non i numeri
    dell'altra. Il «Ricalcolo automatico» calcola nell'azienda in cui il proprietario ha aperto o salvato il grafico
    l'ultima volta (se non ci lavora più, nella sua predefinita).
  - «Ripristina» resta solo nelle schede delle app, dove rimette i widget dell'app; nelle pagine libere, che non
    hanno una disposizione di partenza, non c'è più.

- **Previsioni e Chiedi ad Ada: l'indirizzo del servizio solo al Global Admin, le regole di Magazzino nelle
  previsioni, «Domande fatte» per azienda** — Previsioni 1.2.0 (migrazione `previsioni.0007`), Chiedi ad Ada 1.1.0
  (migrazione `askada.0002`). `modulo aggiorna --tutti`, poi ricaricare gunicorn; niente `collectstatic`.
  - **Previsioni**: l'indirizzo del servizio non è più in «Impostazioni» ma nella pagina «Servizio di previsione» (menu
    con il proprio nome), che apre solo il Global Admin, accanto alla chiave: «Indirizzo del servizio». Quello salvato
    passa lì da solo con la migrazione. Se c'è una chiave e l'indirizzo è http:// verso un server fuori dalla rete
    interna, la pagina avvisa «La chiave viaggia in chiaro».
  - **Previsioni**: le previsioni del magazzino seguono le regole sulle righe delle liste Magazzini, Movimenti e
    Prodotti, come le Giacenze. Chi vede solo alcuni magazzini vede in «Articoli in esaurimento», nella scheda
    «Magazzino», nella sezione «Previsioni» del prodotto e tramite Ada solo le righe di quei magazzini e i totali degli
    articoli che si muovono soltanto lì. Una regola messa sulla lista «Articoli in esaurimento» continua a valere in
    più.
  - **Chiedi ad Ada**: «Domande fatte» mostra, e Ada legge, solo le domande dell'azienda in cui si lavora. Quelle di
    prima prendono l'azienda in cui Ada aveva risposto (o l'unica azienda, se ce n'è una sola); le altre le vede solo
    il Global Admin.
  - **Chiedi ad Ada**: la finestra dice in fondo che la domanda resta salvata e che chi è responsabile la può leggere.
    Dalle pagine che rendono riservata la chat restano solo la pagina (senza la parte dopo «?») e la data: al posto
    del testo c'è «Domanda da un'app riservata». La chat dell'utente resta com'è.

- **Rivendita: i consumi AI di un mese chiuso non cambiano più, e ciò che i clienti usano non si elimina** —
  Rivendita 1.7.0, migrazione `rivendita.0008`. `modulo aggiorna --tutti`, poi ricaricare gunicorn. La migrazione
  fissa le righe dei mesi già chiusi con i valori che hanno; le istanze dei clienti non cambiano.
  - In «Consumi AI» la riga del mese in corso segue ancora le condizioni di oggi. Al primo invio dell'istanza dopo la
    fine del mese la riga fissa formula, quote, ricarico e cambio dollaro → euro di quel momento: un cambio fatto
    dopo non tocca più «Da fatturare (€)» né «Voce oltre la quota, da fatturare (€)» di quel mese. I numeri arrivati
    in ritardo aggiornano i consumi, contati con le condizioni fissate. Nella scheda della riga, la sezione
    «Condizioni» mostra «Ricarico (%)», «Cambio dollaro → euro» e «Condizioni fissate il».
  - Un modulo in vendita che è in un piano, in una suite, nei «Moduli in più» di un'istanza o di cui ha bisogno un
    altro modulo non si elimina, e nemmeno una suite comprata da un'istanza: «Elimina», la API e Ada rispondono con
    il motivo, che dice dove sono usati e suggerisce di spegnere «Visibile nel catalogo dei clienti».
  - Un'istanza con consumi AI o richieste non si elimina: il motivo suggerisce di togliere la spunta ad «Attiva».
    Senza consumi né richieste si elimina come prima.
  - «Genera il token» chiede conferma in una finestra, che avvisa che il token di prima smette subito di funzionare
    e che l'istanza del cliente va riconfigurata. Si può scrivere perché lo si genera: tra i messaggi della scheda
    resta una nota con chi l'ha generato e il perché (mai il token).

- **Discuss: «Sola lettura» legge e basta, modelli WhatsApp fermi dopo l'invio, pagina Canali solo per i canali** —
  Discuss 1.15.0, migrazione `discuss.0017`. `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano viste e
  template, niente `collectstatic`).
  - **Chi ha il livello «Sola lettura»** in Discuss legge e basta: non entra più nei canali, non aggiunge persone, non
    apre messaggi diretti o gruppi nuovi, non reagisce, non fissa messaggi, non avvia chiamate, non modifica i suoi
    messaggi, non crea attività o record dai messaggi e non prende in carico né chiude le chat dei clienti. Anche se
    in un canale è amministratore o moderatore, non lo gestisce più. I pulsanti di queste azioni non gli compaiono;
    entra ancora nelle chiamate avviate da altri. Chi deve fare queste cose ha bisogno del livello «Lavoro».
  - **«Crea attività o record…»** da un messaggio crea un'attività solo sui record che si possono modificare, come
    «Pianifica un'attività» nella pagina del record. Prima bastava poterli vedere.
  - **Modelli WhatsApp**: un modello nuovo è «Da inviare a Meta»; inviato (in attesa o approvato) non si cambiano più
    «Connessione», «Nome», «Lingua» e «Testo», così il cliente riceve lo stesso testo che resta nella conversazione.
    Per un testo diverso si crea un modello nuovo. I modelli già «In attesa di Meta» contano come inviati; la
    «Categoria» si corregge sempre e un modello rifiutato si corregge e si manda di nuovo.
  - **Pagina Canali**: «Nuovo» fa scegliere il «Tipo» solo tra «Pubblico» e «Privato» e mette chi crea il canale tra
    i membri, come amministratore; dopo la creazione il tipo si cambia da «Impostazioni del canale» nella
    conversazione. Le chat con i clienti (sito, WhatsApp, Telegram) non sono più nell'elenco e restano private: nelle
    loro impostazioni il tipo non c'è, e si chiudono con «Chiudi la chat».

- **Documenti e Wiki: link, cartelle, richieste e pagine solo a chi li può vedere o cambiare** — Documenti 1.3.2,
  Wiki 1.1.2 (nessuna migrazione). `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano viste e template).
  - **Condivisioni**: nell'elenco, nella scheda e per Ada ognuno trova i link che ha creato e quelli che mostrano
    solo cartelle e documenti che vede; i responsabili dei Documenti li vedono tutti, come prima. L'indirizzo nella
    sezione «Link pubblico» compare solo a chi vede la cartella e i documenti del link; agli altri la sezione dice
    «L'indirizzo lo vede solo chi vede la cartella e i documenti condivisi.».
  - **Chi crea un link lo revoca e lo proroga**, anche con il livello «Lavoro»: «Revoca il link» e «Modifica» sui
    propri link; i responsabili su tutti. Prima serviva un responsabile.
  - **«Cartella» nella scheda del documento** («Modifica», e Ada che usa lo stesso form): solo le cartelle in cui si
    carica; spostando in un altro spazio valgono le quote, con «Spostamento non fatto: …» come per «Sposta».
  - **Cartelle**: la pagina, e Ada, elencano solo le cartelle che la persona vede nell'archivio.
  - **Richieste**: le vedono chi le ha fatte, chi le riceve, chi vede la cartella in cui vanno archiviate e i
    responsabili; finché sono aperte le modificano solo chi le ha fatte e i responsabili. «Annulla la richiesta»
    compare solo a chi la può annullare.
  - **Wiki**: spostando una pagina in un altro spazio la seguono tutte le pagine sotto di lei. «Pagine qui sotto»
    mostra solo pagine degli spazi che si leggono, e il percorso sopra il testo solo le madri dello stesso spazio:
    le pagine rimaste divise da uno spostamento fatto prima restano dove sono. «Ripristina» una versione chiede il
    permesso di modifica, come «Modifica»: con «Sola lettura» non compare più, nemmeno a chi è membro con «Legge e
    scrive».

- **Calendario: la prenotazione comanda il suo evento; To-Do: «Annulla» al posto di «Archivia»; Riepilogo: le voci
  silenziate restano silenziate** — Calendario 1.2.3 (ora chiede il kernel 1.27), To-Do 1.3.6, Riepilogo giornaliero
  1.1.2, nessuna migrazione. `modulo aggiorna --tutti`, poi ricaricare gunicorn.
  - **Calendario**: l'evento di una prenotazione non si elimina più dal Calendario (pagina, API, Ada): «Elimina» dice
    di annullare la prenotazione con «Annulla e avvisa il cliente». Nella sua «Modifica» «Inizio», «Fine» e «Tutto il
    giorno» sono bloccati, con un testo che rimanda alla prenotazione.
  - **Calendario**: cambiando «Operatore» in una prenotazione, l'evento passa al nuovo operatore (organizzatore e
    partecipante al posto del vecchio): il suo calendario risulta occupato in quell'orario e quello del vecchio torna
    libero. «Operatore» non si lascia più vuoto.
  - **Calendario**: in «Prenotazioni» non c'è più «Nuovo» (il salvataggio finiva in errore), nemmeno dalla API e da
    Ada: le prenotazioni nascono solo dalla pagina pubblica.
  - **Calendario**: un evento «Tutto il giorno» toglie dagli orari prenotabili le giornate intere, da quella di
    «Inizio» a quella di «Fine» compresa, anche se salvato con le sole date: le ferie di un operatore segnate così ora
    fermano le prenotazioni online.
  - **To-Do**: sulle righe selezionate «Archivia» diventa **«Annulla»** e cambia solo le attività «Aperta» o «In
    corso»; quelle «Fatta» restano fatte. Il messaggio dice quante ne ha annullate («Attività annullate: …»).
  - **Riepilogo giornaliero**: in «Cosa mostrare» le voci silenziate sono senza spunta e «Salva» non le riattiva più;
    restano silenziate anche le voci delle app che in quel momento non compaiono nella pagina.

- **Automazioni: «Lavoro» legge, «Responsabile» scrive; le regole agiscono con i permessi di chi le ha salvate** —
  Automazioni 1.2.0, migrazione `automazioni.0002` (chi ha salvato la regola per ultimo, che per le regole esistenti
  parte da chi le ha create) e un gruppo nuovo, «Automazioni / Utente». `modulo aggiorna --tutti` crea il gruppo e
  riallinea chi ha un ruolo; poi ricaricare gunicorn.
  - **Dopo l'aggiornamento chi aveva il livello «Lavoro» non scrive più regole.** Con «Lavoro» (il livello di partenza
    dei ruoli) e con «Sola lettura» si vedono «Regole», «Storico» e «Modelli email» e si usa «Prova», ma non si
    creano, cambiano, accendono, spengono o eliminano le regole, non si usa «Riprova» e non si scrivono i modelli
    email. Prima «Lavoro» faceva tutto, come «Responsabile». Chi deve scrivere regole va portato a «Responsabile»
    nelle Automazioni, da «Utenti e ruoli»; chi non ha un ruolo tiene i gruppi che aveva.
  - **Le regole esistenti agiscono con i permessi di chi le ha create, finché qualcuno non le salva di nuovo**: da ora
    «Manda un'email», «Crea un'attività», «Scrivi una nota», «Assegna», «Cambia un campo», «Premi un bottone» e «Chiama
    un webhook» agiscono come se le facesse dalla scheda chi ha salvato la regola per ultimo. Se non può vedere il
    record (o modificarlo, per «Assegna» e «Cambia un campo»), non lavora più nell'azienda o non è più attivo, l'azione
    salta e lo Storico dice perché. Le regole di una persona non più attiva saltano finché qualcuno non le salva di
    nuovo: conviene aprire le regole accese, la pagina dice «Le azioni sui record usano i permessi di …».
  - Nel costruttore ci sono solo i tipi di record che chi scrive vede, e «Assegna», «Cambia un campo» e «Premi un
    bottone» solo dove li potrebbe usare lui dalla scheda; le «Regole pronte» sono solo quelle sui record che vede.
    Una regola su record che non vede la apre e la spegne, ma non la cambia, non la accende, non la prova e non la
    riprova.
  - «Premi un bottone» usa i permessi di chi ha salvato la regola per ultimo, non più di chi l'ha creata, e preme
    solo i pulsanti che la scheda offre in quel momento: «Emetti» su una fattura già emessa salta.
  - «Cambia un campo» non offre più lo stato (si cambia con i pulsanti, come «Emetti») né i campi che il form della
    scheda non lascia modificare, e non scrive su un record che dalla scheda non si modifica più, come una fattura
    emessa. Le regole già salvate con questi campi saltano con «Il campo non si può più cambiare».
  - Nei motivi di «Saltata» il resto della frase tiene le maiuscole, per esempio nei nomi delle persone.

- **Le guide di Analisi, Previsioni, Chiedi ad Ada e Rivendita** — Analisi 1.16.3, Previsioni 1.1.2, Chiedi ad Ada
  1.0.5, Rivendita 1.6.2 (nessuna migrazione). Nella pagina «Guida» e per Ada, a chi vede le app; `modulo aggiorna
  --tutti` aggiorna le versioni, poi ricaricare gunicorn perché le guide nuove compaiano.

- **Automazioni: il webhook non chiama più la rete interna** — Automazioni 1.1.3, nessuna migrazione. «Chiama un
  webhook» accetta solo indirizzi https raggiungibili da internet, come i webhook dei Connettori: niente http,
  indirizzi della rete interna o dei metadati del cloud, porte non standard, nome utente e password nell'indirizzo;
  nessun reindirizzamento seguito. Prima chiamava qualsiasi indirizzo e lo Storico diceva che cosa rispondeva. Le
  regole già salvate con un indirizzo così non partono più: lo Storico dice «non ammesso» e il perché, senza aver
  fatto la chiamata. `modulo aggiorna --tutti` (riparte anche il worker), poi ricaricare gunicorn.

- **Le guide di To-Do, Calendario, Discuss, Documenti, Wiki, Riepilogo giornaliero e Automazioni** — To-Do 1.3.5,
  Calendario 1.2.2, Discuss 1.14.3, Documenti 1.3.1, Wiki 1.1.1, Riepilogo giornaliero 1.1.1, Automazioni 1.1.2
  (nessuna migrazione). Nella pagina «Guida» e per Ada, a chi vede le app; `modulo aggiorna --tutti` aggiorna le
  versioni, poi ricaricare gunicorn perché le guide nuove compaiano.

- **Suggerimenti della chat: «Ripristina i predefiniti» e cinque ritocchi** — Assistente AI 1.77.0, nessuna
  migrazione. `modulo aggiorna --tutti`; cambiano solo viste e template, niente `collectstatic`.
  - Nella finestra «Modifica suggerimenti» c'è **«Ripristina i predefiniti»**: la lista dell'area si cancella e
    tornano le domande di partenza, anche quelle dell'app scelta.
  - Nella pagina di un'area la finestra dice che le domande predefinite compaiono nella chat nuova, non lì.
  - Senza la funzione delle aree di lavoro la finestra, il link sotto le domande e «Salva come suggerimento» non
    parlano più di area; nella propria area, senza il permesso di cambiarli, non compare più «Li sceglie» con il
    proprio nome.
  - A sessione scaduta la finestra porta la pagina intera all'accesso invece di mostrarlo dentro di sé; dopo
    l'accesso si torna alla chat.
  - Due schede che aggiungono un suggerimento nello stesso momento non portano più la lista a 9.

- **nginx 1.30** (la stabile di oggi) al posto della 1.27, che non riceve più correzioni da giugno 2025, in
  `docker-compose.yml`, `deploy/compose.istanza.yml` e `deploy/compose.cliente.yml`. La configurazione non cambia
  (`nginx -t` passa con la 1.30.8). Per applicarlo: `docker compose pull nginx && docker compose up -d nginx`, con
  qualche secondo di interruzione; le istanze della flotta lo prendono al prossimo `flotta aggiorna`.
  - Un nginx che non è stato ricreato né ricaricato dal 2026-11-10 non applica ancora la regola dei file statici con
    l'impronta nel nome: ricreandolo, il browser li tiene un anno (`immutable`) invece di 7 giorni.

- **Suggerimenti della chat per area di lavoro** — Assistente AI 1.76.0, migrazione `ai.0050`. `modulo aggiorna
  --tutti`, `collectstatic` (cambiano `ai/chat.js` e `ai/chat.css`), poi ricaricare gunicorn.
  - Le domande sotto il campo di una chat nuova ora sono **di ogni area di lavoro**, anche «Il mio spazio»: si
    vede un titolo breve, un clic mette nel campo il testo completo (anche lungo), da ritoccare e mandare; quelle con
    «Invia subito» partono da sole. Finché un'area non ha una lista sua valgono le domande di prima (generali o
    dell'app scelta); alla prima modifica diventano la lista dell'area.
  - **«Modifica suggerimenti»** sotto le domande apre una finestra per aggiungere, modificare, ordinare ed eliminare
    (al massimo 8). Nelle aree condivise li cambia solo chi ha creato l'area; i colleghi li vedono e li usano. Sotto
    i propri messaggi c'è **«Salva come suggerimento»**.
  - Nei posti liberi compaiono, con l'orologio, **le domande che l'utente fa più spesso** nell'area: quelle con
    cui ha cominciato almeno due chat in 90 giorni, mai quelle dei colleghi, di «Chiedi ad Ada» o delle attività
    pianificate. Dalla finestra si fissano
    con «Fissa» o si tolgono con «Non suggerire più».
  - Nella pagina di un'area compaiono le sue domande e le più usate, non quelle generiche.

## 2026-12-03

- **Altri pulsanti che non riescono lo dicono in rosso; pulsanti dei record nella chat** — Assistente AI 1.75.1,
  Banca 1.4.8, Connettori 1.4.1, Contatti 1.4.3, CRM 1.5.3, Discuss 1.14.2, Pagamenti online 1.1.7, Progetti 1.3.1,
  Rivendita 1.6.1, SharePoint 1.0.1, Vendite 1.11.5; tutti chiedono il kernel 1.27. Nessuna migrazione;
  `modulo aggiorna --tutti`, `collectstatic` (cambiano `discuss/discuss.js` e `discuss/discuss.css`), poi ricaricare
  gunicorn. Chi usa l'API per premere questi pulsanti controlli come tratta le risposte 400 (sotto).
  - **Un pulsante che non riesce lo dice in rosso**, come nel kernel 1.27: si torna alla scheda con il motivo in un
    messaggio rosso, senza che l'operazione sia fatta. Prima il motivo compariva in verde, come se fosse andata.
    Progetti: «Avvia lo sprint» con un altro sprint ancora in corso, «Segna come completato» di un compito bloccato
    («Prima vanno completati: …»), «Chiudi lo sprint» e «Rilascia» fuori stato. CRM: «Crea contatto» di
    un'opportunità che ha già un contatto o senza il nome del contatto, «Vinta» senza una fase di vittoria,
    «Riassegna nel team (a chi ha meno lavoro)» senza team di vendita. Contatti: «Verifica nel VIES» quando il VIES
    non risponde (una partita IVA non attiva resta un esito, come prima). Rivendita: «Approva e attiva» di un'app o
    di una suite non più in vendita. Connettori e SharePoint: «Verifica il collegamento» quando il sistema esterno
    rifiuta o mancano le credenziali, «Sincronizza ora» con il collegamento spento, «Simula una modifica» (e «Simula
    una modifica su SharePoint») quando non c'è niente da modificare. Connettori: «Riprova» di una consegna non
    fallita. Pagamenti online: «Chiedi al fornitore com'è andato» quando il fornitore non risponde.
  - **Le prove in rosso quando non riescono**: «Prova la chiave» (Pagamenti online), «Prova le chiavi» (Banca),
    «Prova il servizio» dei servizi voce e «Leggi gli strumenti dal server» dei server MCP (Assistente AI).
  - **API**: questi pulsanti, quando non riescono, rispondono 400 con il motivo in `detail` (prima 200 con il motivo
    in `esito`). **Ada**: una proposta su uno di questi pulsanti che non riesce risulta «Non riuscita» con il motivo.
  - **Conferma dell'ordine** (Vendite): se un'app collegata non permette la conferma, l'ordine resta un preventivo,
    senza numero d'ordine, e il messaggio rosso dice perché. Prima restava confermato e numerato anche se la pagina
    diceva che non era riuscito.
  - **Pulsanti dei record nella chat** (Discuss): nella scheda di un record mandato in una conversazione, un
    pulsante che chiede un testo, come «Rifiuta» di Note spese e Personale, apre la stessa finestra della scheda del
    record («Motivo del rifiuto (facoltativo)»); prima rifiutava senza motivo. L'esito di ogni pulsante compare subito
    nella scheda, in rosso se non è riuscito; prima non si vedeva.

- **Magazzino, Helpdesk e Riparazioni: pulsanti che non riescono, riparazioni che non si eliminano** — Magazzino
  1.16.3, Helpdesk 1.3.1, Riparazioni 1.2.1 (tutti con min_core 1.27). Nessuna migrazione; `modulo aggiorna
  --tutti`, poi ricaricare gunicorn (cambiano le viste). Chi usa l'API per premere questi pulsanti o per eliminare le
  riparazioni controlli come tratta le risposte 400 e 409 (sotto).
  - **Magazzino**: un pulsante che non riesce lo dice in rosso e si torna alla scheda, senza che l'operazione sia
    fatta. Prima il motivo compariva in verde, come se fosse andata. Per esempio «Spedisci (emetti DDT)» di una
    consegna senza righe, «Nota di credito» di un reso quando AdaBox non trova la fattura, «Applica al costo della
    merce» senza ricevimenti, «Respinto» senza le note (il messaggio dice ancora di scriverle con «Modifica»),
    «Scarta» di una non conformità con la quantità sbagliata, «Parti (spedisci le consegne)» di un viaggio senza
    tappe e, nell'elenco delle consegne, «Crea fattura differita». Vale per i pulsanti di consegne, ricevimenti,
    resi, costi accessori, controlli qualità, non conformità e viaggi.
  - **Helpdesk**: «Risolvi» quando nessuna fase chiude il ticket lo dice in rosso, con «Nessuna fase di chiusura
    configurata: in «Fasi» spunta «Chiude il ticket» sulla fase finale.»; prima lo diceva in verde. Il ticket resta
    com'è.
  - **Riparazioni**: i pulsanti che non riescono (per esempio «Pronta» senza merce sufficiente) erano già rossi
    nella pagina: cambiano l'API e Ada. Una riparazione «Pronta» o «Riconsegnata», con una fattura o con i ricambi
    già usciti dal magazzino ora ha «Elimina» nella scheda per chi può eliminare (il livello «Responsabile»), che
    invece della conferma spiega «Questa riparazione non si elimina: …». La riparazione resta, come prima.
  - **API**: questi pulsanti, quando non riescono, rispondono 400 con il motivo in `detail` (prima 200 con il motivo
    in `esito` per Magazzino e Helpdesk, 302 verso la scheda per Riparazioni). Eliminare una riparazione che non si
    elimina risponde 409 con il motivo (prima 403).
  - **Ada**: una proposta su uno di questi pulsanti che non riesce risulta «Non riuscita» con il motivo (prima
    «Eseguita»). Se le chiedi di eliminare una riparazione che non si elimina, risponde con il motivo invece di un
    permesso negato.

- **Portale clienti: progetti chiusi in fondo** — Assistenza clienti 1.3.4, nessuna migrazione; `modulo aggiorna
  --tutti`. In «Progetti» e nel riquadro della pagina iniziale del portale i progetti «Chiuso» vengono dopo quelli
  attivi e sospesi. Restano visibili: l'assistenza su un progetto può continuare dopo la consegna.

- **Ricerca di Ada per periodo, cliente e cartella** — Assistente AI 1.75.0, migrazione
  `ai.0049_frammento_campi_strutturati`. `modulo aggiorna --tutti`, poi ricaricare gunicorn. I filtri valgono dopo il
  primo giro dell'indicizzazione programmata (o subito con `python manage.py ai_indicizza`), che compila data, cliente
  o fornitore e cartella dei frammenti già indicizzati senza rifare i vettori: con l'indicizzazione «di notte» o
  «mai» conviene lanciarla a mano. Ada può cercare nei documenti, nelle note e nei record di un periodo («le note
  di marzo»), di un cliente o fornitore («cosa abbiamo scritto alla Rossi Srl», con le persone della Rossi) o di una
  cartella o un tag dei Documenti («nei contratti»). La data è quella del record (per esempio della fattura o del
  ticket), della nota o del caricamento del documento. Il filtro per cliente vale solo per chi vede i Contatti.

- **Ricerca di Ada: plurali, codici interi, più veloce** — Assistente AI 1.74.0, migrazione
  `ai.0048_frammento_parole`. `modulo aggiorna --tutti` (la migrazione calcola le parole dei frammenti già
  indicizzati, nessun vettore da rifare), poi ricaricare gunicorn. La ricerca nei documenti, nelle note e nei record
  riconosce le altre forme della stessa parola («fatture» trova «fattura», «rinnovare» trova «rinnovo») e cerca i
  codici interi («OV/2026/0040» non trova più chi ha solo «2026»). I vettori restano in memoria e si confrontano con
  numpy: su indici grandi una ricerca passa da circa 1,4 s a 0,1 s. Nessuna impostazione nuova.

- **Pulsanti che non riescono, «Rifiuta» con il motivo, perché un record non si elimina** — kernel 1.27.0; Acquisti
  1.6.4, Assistente AI 1.73.3, Cassa 1.0.6, Contratti ricorrenti 1.0.7, Fatturazione 1.7.5, Finanziamenti 1.0.6, Note
  spese 1.2.2, Personale 1.7.2, Prodotti 1.7.2, Qualità 1.1.2, SDI 1.5.8, Vendite 1.11.4. Nessuna migrazione;
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano kernel e template). Chi usa l'API per premere i
  pulsanti controlli come tratta le risposte 400 e 409 (sotto).
  - **Un pulsante che non riesce lo dice in rosso**: per esempio «Invia per email» di una fattura, di un preventivo
    o di un ordine d'acquisto quando manca l'indirizzo, «Conferma l'ordine» oltre il fido, «Registra» di una fattura
    passiva che non torna con l'ordine. Prima il motivo compariva in verde, come se fosse andata; ora è un messaggio
    rosso e si torna alla scheda, senza che l'operazione sia fatta. Vale per i pulsanti di Acquisti, Cassa, Contratti
    ricorrenti, Fatturazione, Finanziamenti, Prodotti, SDI e Vendite. «Emetti» e «Fattura elettronica (XML)» della
    Fatturazione, Note spese e Personale davano già il messaggio rosso: per loro cambiano l'API e Ada.
  - **API**: un pulsante che non riesce risponde 400 con il motivo in `detail` (prima 200 con il motivo in `esito`,
    oppure 302 verso la scheda, come se fosse andata). Eliminare un record che altri dati usano risponde 409 con il
    motivo (prima 500).
  - **Ada**: una proposta su un pulsante che non riesce risulta «Non riuscita» con il motivo (prima «Eseguita», con
    la nota «Tramite l'assistente AI» nei messaggi del record).
  - **«Rifiuta» con il motivo** (Personale, richieste di assenza; Note spese): il pulsante apre una finestra con
    «Motivo del rifiuto (facoltativo)». Il motivo va nella «Nota» della richiesta o in «Nota di chi ha deciso» della
    nota spese, e nel messaggio ai follower. Prima dalla scheda il motivo restava sempre vuoto. Si può dare anche
    dall'API e chiedendolo ad Ada.
  - **Casi di test usati in un collaudo** (Qualità): nella scheda torna «Elimina», che invece della conferma spiega
    «Questo caso non si elimina: è in … collaudi …» e suggerisce di togliere la spunta ad «Attivo». Ada e l'API
    ricevono lo stesso motivo (l'API con 409) invece di un permesso negato. Il caso resta, come prima.

- **Helpdesk e Assistenza clienti: avvisi, valutazioni, guida online, prima risposta, festività e widget** — Helpdesk
  1.3.0 (migrazione `helpdesk.0004_ticket_avviso_sla_scaduto`), Assistenza clienti 1.3.3, Commesse 1.1.9,
  Automazioni 1.1.1. `modulo aggiorna --tutti` (applica la migrazione), poi ricaricare gunicorn (cambiano viste e
  template). Il kernel non cambia. **Dopo l'aggiornamento** non c'è niente da fare; con più aziende, date ai clienti
  l'indirizzo della guida online della loro azienda (sezione «Guida online» nella scheda di un articolo).
  - **Avvisi sullo SLA**: le email sono due, «sta per superare» (meno di 2 ore alla scadenza) e «ha superato» (scadenza
    passata), una volta ciascuna. Vanno all'assegnatario o, se il ticket non ce l'ha (o non è attivo o non ha
    l'email), ai membri attivi del team. I ticket già avvisati con la scadenza passata non ricevono un'altra email
    dopo l'aggiornamento.
  - **Ticket**: cambiando il «Cliente», l'«Email del cliente» passa a quella del nuovo cliente se era quella del
    cliente di prima (o vuota); un indirizzo scritto a mano resta, e le due modifiche restano tra i messaggi.
    Cambiando il team, anche i membri del nuovo team seguono il ticket. «Prendi in carico» e «Risolvi» non ci sono più
    sui ticket chiusi. Il gradimento si scrive con la virgola («4,5 ★»). Alzando la priorità lo SLA resta calcolato
    dall'apertura (o dall'ultima riapertura), come prima: la guida ora lo spiega.
  - **Valutazioni**: ogni voto, anche cambiato, lascia una nota nel ticket. Con 1 o 2 stelle nasce l'attività «Richiama
    il cliente», di tipo «Chiamata», anche se il voto scende dopo; va all'assegnatario o al primo membro attivo del
    team. Con 4 o 5 stelle la stessa persona riceve l'email «Valutazione …/5: …» (modello nuovo «Avviso interno di una
    valutazione buona»). La pagina del voto dice al cliente solo ciò che succede davvero.
  - **Fasi e categorie della guida** sono nel menu dell'Helpdesk, per chi le gestisce.
  - **Guida online**: ogni azienda ha la sua, con i suoi articoli «Online» e la sua grafica, all'indirizzo che la scheda
    di ogni articolo mostra nella sezione nuova «Guida online». Senza l'azienda nell'indirizzo si apre quella della
    prima azienda, come prima con una sola.
  - **Esempi dei modelli email**: i numeri dei ticket sono scritti come quelli veri, TK/2026/00042.
  - **Prima risposta** (Assistenza clienti): passata la scadenza senza risposta è in rosso nella scheda del ticket, e il
    ticket si conta nel riepilogo («ticket con la prima risposta scaduta») e nella Dashboard («prima risposta
    scaduta», «in attesa della prima risposta»). Non valgono più come prima risposta i messaggi che AdaBox scrive da
    sola («Buone notizie: …», «La versione … è disponibile») né quelli di chi ha aperto il ticket. Quando il ticket si
    riapre, la prima risposta si aspetta di nuovo.
  - **Scadenze senza contratto**: se un ticket perde il contratto (cambia il progetto o il «Cliente», o il contratto è
    scaduto quando cambia la priorità) tornano le ore dell'Helpdesk e la prima risposta non ha scadenza. Un ticket
    senza progetto prende i tempi del contratto valido del cliente già quando nasce.
  - **Festività**: le politiche SLA con le ore lavorative saltano le festività nazionali, Pasquetta compresa, e con
    il Personale il santo patrono dell'azienda. Il form della politica controlla i «Giorni lavorativi» (almeno uno, da
    0 a 6) e che la «Fine della giornata» venga dopo l'«Inizio». Le scadenze già calcolate non cambiano.
  - **Compiti di sviluppo**: «Crea compito di sviluppo» compare solo a chi può modificare il ticket e vede il progetto.
    Il messaggio al cliente dice «è già disponibile nella versione …» se la versione è uscita, e «la modifica
    richiesta» o «la soluzione» per le richieste di modifica e le domande.
  - **Scheda del progetto**: «Modifica» e «Attivala» della sezione «Assistenza clienti» compaiono solo a chi può
    modificare o creare il supporto.
  - **Portale clienti**: la barra del monte ore mostra solo i contratti in corso; in «Progetti» le «Richieste aperte»
    contano solo i ticket che il cliente vede. Chi apre una richiesta dal portale, o vi risponde, riceve i messaggi
    come il cliente, con i file e senza link alle pagine interne, invece della notifica interna.
  - **Widget**: «Siti ammessi per il widget» si controlla quando salvi (solo l'inizio dell'indirizzo, con https:// o
    http://). Il limite di 10 segnalazioni l'ora conta l'indirizzo che AdaBox vede davvero, come il blocco degli
    accessi. Alla conferma dell'email il ticket si lega solo a un contatto del cliente del progetto (o a una persona
    nuova del cliente), mai a quello di un altro cliente con la stessa email.
  - **Ore sui ticket** (Commesse): un'ora registrata con una data passata va sul contratto valido quel giorno.

- **Liste, form e impostazioni: scelte, filtri, «Raggruppa per» giorno, voci di menu** — kernel 1.26.0,
  Reception 1.1.2, Personale 1.7.1, Note spese 1.2.1, Parco auto 1.2.1 (chiedono il kernel 1.26), Timesheet 1.1.8.
  Nessuna migrazione. `modulo aggiorna --tutti` (la Reception toglie dalle impostazioni l'informativa privacy salvata
  identica a quella di partenza, così segue il testo del modulo); poi riavvio di gunicorn (cambia il kernel).
  - **Scelte nei form**: i campi che scelgono un altro elemento (anche nelle righe dei documenti e nell'importazione)
    propongono solo gli elementi dell'azienda corrente che la lista di quell'elemento mostra a chi compila: in un
    collaudo «Rilascio» e «Ambiente» propongono solo quelli dei progetti che si vedono. Le persone sono quelle attive
    dell'azienda, senza i clienti del portale (anche «Chi lo riceve» della Reception). Il valore che un elemento ha
    già resta tra le scelte, così si salva ancora.
  - **Filtri**: un filtro su un altro elemento (un cliente, un veicolo, una persona) propone solo quelli delle righe
    che si vedono nella lista; prima proponeva tutti quelli dell'azienda e, per le persone, tutti gli utenti. Nel
    Parco auto i costi tornano ad avere il filtro «Veicolo» per tutti, al posto di «Targa».
  - **«Raggruppa per» per giorno**: nella Reception «Entrato alle (giorno)», nelle Timbrature «Il (giorno)», con un
    gruppo per giorno intitolato come «mercoledì 2 dicembre 2026».
  - **Impostazioni**: «Salva» scrive solo le impostazioni cambiate; le altre seguono il valore di partenza del modulo
    anche quando una versione nuova lo cambia. Un'impostazione con il valore di partenza (anche se il kernel di prima
    l'aveva scritta salvando la scheda) torna a seguirlo al primo «Salva» della scheda della sua app.
    Nella Reception «Giorni di conservazione delle visite» accetta da 1 a 3650 (fuori da lì la scheda non si salva
    e mostra l'errore) e l'informativa si scrive su più righe, che restano sul tablet.
  - **Voci di menu e «In tasca»**: compaiono solo a chi può aprire la pagina. «Da riaddebitare» (Note spese) solo a
    chi la apre davvero, e a nessuno senza la Fatturazione; «Nuova nota spese» solo a chi ha una scheda di
    dipendente attiva nell'azienda o il livello «Responsabile»; «Timbra» solo con una scheda di dipendente attiva;
    le voci di un'app spenta non compaiono più.
  - **Link delle notifiche**: il link di un messaggio su un proprio documento o su una propria richiesta di modifica
    del Personale apre «Il mio profilo» invece della pagina «permesso negato».

- **Riparazioni: difetti minori** — Riparazioni 1.2.0 (nessuna migrazione; impostazione nuova «Tariffa oraria di
  partenza (€)»). `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano manifest, viste e template).
  - **Garanzia**: si valuta alla data «Ricevuta il», non a oggi, e si ricalcola quando si correggono «Cliente»,
    «Prodotto», «Numero di serie» o «Ricevuta il», con lo stesso avviso della creazione se la consegna dice altro; il
    promemoria «da recuperare» segue anche i cambi di «In garanzia», che resta come lo lascia chi modifica. Il numero
    di serie si cerca tra quelli del «Prodotto» scelto; un numero che il magazzino non conosce ripiega sull'ultima
    consegna del prodotto al cliente. Le riparazioni già aperte non si ricalcolano da sole: alla prossima correzione
    di quei campi.
  - **Preventivo**: la nota dice l'importo senza IVA e che va comunicato al cliente, non più «comunicato al cliente»;
    «Il cliente approva» scrive l'importo approvato. «Ore di lavoro» e «Tariffa oraria (€)» cambiate, e dopo il
    preventivo anche i ricambi (con «Al cliente» di prima e di adesso), restano nei messaggi della scheda.
  - **Tariffa di partenza**: si imposta per azienda da «Impostazioni», scheda «Riparazioni» (di partenza 40); la
    propongono le riparazioni nuove, anche quelle aperte da Ada.
  - **Fattura**: il «Pagamento» parte da quello dell'ultima fattura emessa al cliente (prima era sempre vuoto). Il
    link «Fattura della riparazione» lo ha solo chi vede le fatture; gli altri leggono «Riparazione fatturata». Una
    bozza eliminata non resta collegata alla riparazione.
  - **Garanzie dei prodotti** è nel menu anche per «Lavoro» e «Sola lettura», che già potevano leggerle.
  - **Eliminare**: una riparazione «Pronta» o «Riconsegnata», con una fattura (anche annullata) o con i ricambi già
    usciti dal magazzino non si elimina più, nemmeno da Ada o dall'API; la scheda dice perché.
  - Due pulsanti premuti insieme sulla stessa riparazione (due «Pronta», due «Crea la fattura») non passano più tutti
    e due: il secondo rilegge la riparazione e si ferma.

- **Qualità e Portale clienti, difetti minori** — Qualità 1.1.1 (serve il kernel 1.25), Portale clienti 1.3.1,
  Kernel 1.25.0. Nessuna migrazione: `modulo aggiorna --tutti`, poi `collectstatic` (arriva `qualita/conferma.js`)
  e ricaricare gunicorn (cambiano template).
  - **Concludere e riaprire un collaudo**: «Concludi il collaudo» chiede conferma e dice quanti casi sono ancora «Da
    fare». Chi ha il livello «Responsabile» in Qualità riapre un collaudo concluso con «Riapri il collaudo»; nei
    messaggi resta una nota con i conteggi del momento.
  - **Casi «Saltato»**: restano fuori dal conto, né superati né falliti, e non entrano nella percentuale eseguita. Un
    collaudo con soli casi saltati ha esito «non eseguito» (prima risultava «superato» al 100%). La riga dei conteggi
    li mostra a parte («… da fare su 4 · 1 saltato, fuori dal conto»).
  - **Pulsanti secondo il livello**: nella scheda del rilascio «Nuovo collaudo» compare solo a chi crea collaudi;
    nella scheda del collaudo chi non segna esiti ha «Vedi gli esiti» invece di «Esegui i test», e il link per
    scrivere i casi compare solo a chi li scrive.
  - **Difetti**: «Trovato dal collaudo», nella scheda del compito, mostra l'esito di oggi del caso con il suo colore
    (verde se è stato poi «Superato»). Il compito aperto dal collaudo ha «Record creato.» nei messaggi e chi lo apre
    lo segue; se nessun tipo di lavoro è segnato «È un difetto», AdaBox avvisa che il compito è senza tipo.
  - **Import dei casi di test**: aggiornando, un caso si riconosce dal «Progetto» e dal «Titolo» insieme (prima dal
    solo titolo, anche in un altro progetto); per aggiornare il file deve avere tutte e due le colonne. Per chi scrive
    moduli: `import_key` può essere una tupla di campi.
  - **Accessi al portale e account collegati**: gli accessi non hanno più «Modifica», che apriva un form vuoto. La
    pagina «Account collegati» (gli account Google o Microsoft dei clienti, da cui si scollegano) è nel menu del
    Portale clienti e mostra solo i clienti dell'azienda corrente. La descrizione degli accessi per Ada non promette
    più se un accesso è attivo e l'ultimo accesso, che Ada non legge.
  - **Rimanda l'invito dopo un cambio di email**: il nome utente e l'email dell'utente diventano il nuovo indirizzo
    del contatto; la password di prima e gli account Google o Microsoft collegati non valgono più (la password si
    sceglie dal link dell'invito, che parte per il nuovo indirizzo).
  - **Posta che non risponde**: l'invito non crea niente e AdaBox risponde «L'invito non è partito: il server di posta
    non risponde.» (prima l'utente e l'accesso restavano e la pagina dava errore).

- **Helpdesk e Assistenza clienti: messaggi al cliente, ticket riaperti, indirizzo per azienda, progetto e contratto
  dei ticket** — Kernel 1.24.1, Helpdesk 1.2.0 (migrazione `helpdesk.0003_ticket_riaperto_il`), Assistenza clienti
  1.3.2, Commesse 1.1.8. `modulo aggiorna --tutti` (applica la migrazione), poi riavvio di gunicorn (cambia il
  kernel). **Dopo l'aggiornamento**, con più aziende: in «Impostazioni», scheda «Helpdesk», scrivete in ogni azienda il
  suo «Indirizzo email dell'helpdesk». L'indirizzo salvato prima resta valido per ogni azienda che non ne salva uno
  suo, e finché più aziende hanno lo stesso indirizzo il ticket va a quella in cui chi scrive è tra i contatti (o alla
  prima), come prima. Con una sola azienda non c'è niente da fare.
  - **Chatter, messaggi fuori da AdaBox** (tutte le schede): chi può solo vedere una scheda scrive note interne, e
    messaggi solo dove la scheda non ha indirizzi esterni. Un «Messaggio» che arriva a un indirizzo esterno, come
    l'«Email del cliente» di un ticket o quelli scelti in «Anche a un indirizzo esterno», richiede di poter modificare
    la scheda. Nel ticket, a chi ha «Sola lettura» dell'Helpdesk, il pannello offre solo «Nota interna» e dice a chi
    arriverebbero i messaggi; se risponde per email a un messaggio del ticket, la sua risposta entra come nota interna
    e al cliente non parte niente.
  - **Ticket riaperti**: la risposta del cliente per email a un ticket chiuso lo riapre, come già dal portale: torna
    nella prima fase aperta, con la voce «Il cliente ha risposto a un ticket chiuso: riaperto in …». Le risposte dei
    colleghi non lo riaprono. Quando un ticket si riapre (dal cliente o rimesso a mano in una fase aperta) lo SLA
    riparte da quel momento, con le ore della priorità o i tempi del contratto, e l'avviso sullo SLA può partire di
    nuovo; la scheda mostra «Riaperto il». Il messaggio «Buone notizie: …» dei compiti di sviluppo ora dice il vero
    anche a chi risponde all'email.
  - **Indirizzo email dell'helpdesk per azienda**: l'email nuova va all'azienda il cui indirizzo è tra i destinatari;
    il «Cliente» si cerca tra i contatti di quell'azienda e un mittente sconosciuto non finisce più nella prima azienda.
    Il team di riserva (quando l'Assistenza non instrada il ticket) è il primo team creato, saltando i team fatti solo
    di persone che non lavorano in quell'azienda.
  - **Progetto del ticket** (Assistenza clienti): nella sezione «Assistenza» del ticket, «Progetto del ticket» e «Salva
    il progetto» scelgono o correggono il progetto tra quelli del cliente che vedete; serve il livello «Lavoro» di
    Assistenza clienti e di Helpdesk. Così i ticket rimasti senza progetto hanno «Crea compito di sviluppo» e, con le
    Commesse, ricevono le ore. Cambiando il «Cliente» del ticket, un progetto che non è del nuovo cliente si toglie (e
    si collega da solo l'unico progetto con assistenza del nuovo cliente, se c'è).
  - **Contratto scaduto nel supporto**: il contratto scritto nel supporto di un progetto vale solo se è attivo e con
    oggi tra «Dal» e «Al». Scaduto, i ticket nuovi prendono i tempi del contratto valido del cliente (o le ore
    dell'Helpdesk), le ore dei ticket non si scalano più dal suo monte ore e la sezione del progetto mostra il
    contratto che vale oggi. L'avviso sul monte ore arriva anche ai responsabili dei supporti con un contratto scaduto
    che usano quello del cliente. Le scadenze e le ore già registrate non cambiano.

- **Riparazioni: garanzia, ricambi dal magazzino e fattura** — Riparazioni 1.1.0 (migrazione
  `riparazioni.0002_lotti_ricambi`), Magazzino 1.16.2. `modulo aggiorna --tutti` (applica la migrazione), poi
  ricaricare gunicorn (cambiano viste e template). **Dopo l'aggiornamento** i ricambi delle riparazioni già «Pronta» o
  «Riconsegnata» non si cambiano più. Se in una riparazione «Pronta» avete aggiunto, cambiato o tolto ricambi dopo
  «Pronta» (prima si poteva, ma il magazzino non li seguiva), premete «Riporta in lavorazione» e poi di nuovo
  «Pronta»: rientra ciò che era uscito ed escono i ricambi scritti nella riparazione.
  - **In garanzia**: vale come lo lascia chi crea la riparazione, nel form come da Ada, dall'API o con
    un'importazione; la consegna non lo cambia più dopo il salvataggio. Aprendo la riparazione da «Apri una
    riparazione» in «Verifica garanzia» il form lo propone già, dalla consegna. Se la consegna dice altro, dopo il
    salvataggio compare un avviso. «Da recuperare dal fornitore» si segna solo se la riparazione è «In garanzia».
  - **Ricambi seguiti per numero di serie o a lotti**: nella tabella «Ricambi» c'è la colonna «Lotti o seriali», dove
    si scrive quali escono (per esempio SN001, oppure L24A:2); «Pronta» li usa. Gli errori dei pulsanti, come «… si
    segue per numero di serie: scrivi sulla riga quali escono.», compaiono in rosso e non più come conferma.
  - **«Pronta» scarica come una spedizione**: rispetta «Consenti giacenze negative» («Merce insufficiente: …»), fa
    uscire un kit come i suoi componenti e non prende la merce in quarantena. Se si ferma, non esce nulla.
  - **Ricambi dopo «Pronta»**: si leggono soltanto, anche da Ada e dalle importazioni; in «Modifica» la tabella non
    c'è più. Il pulsante nuovo «Riporta in lavorazione» riporta la riparazione «In lavorazione» e fa rientrare in
    magazzino i ricambi scaricati, con la causale «Rientro dei ricambi di RIP/…»; al nuovo «Pronta» escono di nuovo.
    Non c'è se la riparazione ha una fattura non annullata. Lo vede, come «Pronta», chi nel Magazzino muove la merce.
  - **Fattura**: «Crea la fattura» torna se la fattura è annullata o se la bozza è stata eliminata; il link «Fattura
    della riparazione» non porta più a una pagina che non c'è e, per una fattura annullata, dice «(annullata)».
  - **IVA della manodopera**: la riga «Manodopera riparazione …» prende l'aliquota del cliente come i ricambi: senza
    IVA con una dichiarazione d'intento valida, quella che la posizione fiscale dà ai servizi (per esempio a
    un'impresa di un altro paese UE).
  - **Magazzino**: niente di nuovo da vedere. Lo scarico della spedizione e lo storno dei movimenti sono funzioni
    comuni, che ora usano anche le Riparazioni.

- **Qualità e Portale clienti, difetti gravi** — Qualità 1.1.0 (migrazione `qualita.0002_esecuzione_caso_protetto`),
  Portale clienti 1.3.0 (gruppo nuovo «Portale / Utente»), Privacy 1.0.1. `modulo aggiorna --tutti`: applica la
  migrazione, crea il gruppo e riallinea chi ha un ruolo; poi ricaricare gunicorn (cambiano template). **Dopo
  l'aggiornamento**: chi ha il livello «Lavoro» nel Portale clienti non vede più «Google e Microsoft»; se a qualcuno
  serve impostarli, dategli «Responsabile» per il Portale clienti. Chi non ha un ruolo tiene i gruppi che ha: se a
  qualcuno avete dato a mano «Portale / Gestore» solo per invitare i clienti, dategli «Portale / Utente».
  - **Casi di test**: un caso già entrato in un collaudo non si elimina più. Nella scheda non c'è «Elimina» e
    l'avviso «Questo caso non si elimina» suggerisce di togliere la spunta ad «Attivo»; Ada e l'API ricevono un
    permesso negato. Prima, eliminandolo, se ne andavano i suoi esiti anche dai collaudi conclusi. Eliminare un
    collaudo o un progetto porta ancora via le sue esecuzioni.
  - **Collaudi**: un collaudo concluso non si modifica più (niente «Modifica», nemmeno da Ada o dall'API). Il
    «Progetto» si cambia solo finché nessun caso ha un esito, delle note o un difetto («Il collaudo ha già degli
    esiti: il progetto non si cambia.»), e cambiandolo i casi diventano quelli attivi del nuovo progetto. Nel kanban
    le schede non si trascinano più: lo stato cambia solo con «Concludi il collaudo», che scrive la nota di chiusura.
  - **Accessi al portale eliminati**: «Elimina» in «Accessi al portale» (anche da Ada o dall'API) e l'eliminazione
    del contatto disattivano l'utente del cliente. Invitando di nuovo il contatto, o un nuovo contatto con la stessa
    email, l'utente torna attivo invece di dare «Esiste già un utente …»: sceglie una password nuova dal link, e
    quella di prima e gli account Google o Microsoft collegati non valgono più. Si riprende solo un utente che è
    soltanto un cliente del portale: per un collega, uno staff, un superutente o un utente con dei gruppi l'invito
    risponde ancora «Esiste già un utente …». Gli utenti rimasti senza accesso prima dell'aggiornamento restano
    attivi ma non vedono niente; un nuovo invito li riprende.
  - **Livello «Lavoro» del Portale clienti**: invita, sospende ed elimina gli accessi, ma non vede e non cambia
    «Google e Microsoft», che valgono per tutte le aziende dell'istanza: restano al «Responsabile». Anche «Sola
    lettura» non legge più i servizi Google e Microsoft.
  - **Anonimizzazione** (Privacy): l'utente del portale del contatto prende il nome utente «anonimizzato-…» al posto
    dell'email, perde la password e gli account Google o Microsoft collegati, e il registro delle modifiche
    dell'accesso non lo nomina più. La sua email si può invitare di nuovo, come un utente nuovo.

## 2026-12-02

- **Calcoli del Personale: giorni lavorati, patrono, saldi e presenze** — Personale 1.7.0, con una migrazione.
  `modulo aggiorna --tutti` (la migrazione dà a tutti i dipendenti i «Giorni lavorati» da lunedì a venerdì, come si
  contava finora). **Dopo l'aggiornamento**: in «Impostazioni», scheda «Personale», impostate per ogni azienda
  «Santo patrono: giorno» e «Santo patrono: mese» (di partenza nessun patrono); nelle schede di chi lavora sei giorni
  o con un part-time verticale correggete i «Giorni lavorati». Saldi, presenze ed Excel per il consulente si
  ricalcolano con le regole nuove anche per i mesi e gli anni passati: un Excel di un mese già mandato, riscaricato,
  può avere ore previste e giorni di assenza diversi, e i saldi con assenze a cavallo d'anno o con il riporto acceso
  da più di cinque anni cambiano.
  - **Giorni lavorati e patrono**: nella scheda del dipendente si scelgono i «Giorni lavorati»; le ore di una
    giornata sono le ore settimanali divise per quei giorni. Le assenze a giorni scalano dal saldo solo i giorni
    lavorati della persona, senza festività nazionali e patrono; nelle presenze le ore previste, i giorni lavorativi
    del mese, l'anomalia «nessuna timbratura» e la colonna «Lavorativo» dell'Excel seguono la stessa regola.
  - **Giorni di assenza**: nelle Presenze contano solo i giorni lavorativi della persona coperti da un'assenza (le
    ferie da lunedì a domenica valgono 5, non 7).
  - **Ore su un'assenza a giorni**: il form la rifiuta con «Questo tipo si chiede a giorni: lascia vuote le ore.»; le
    assenze a giorni già registrate con delle ore tolgono nelle presenze la giornata intera, come nel saldo.
  - **Assenze a cavallo d'anno**: scalano da ogni anno i giorni che vi cadono (dal 28 dicembre all'8 gennaio: i giorni
    di dicembre dal primo anno, quelli di gennaio dal secondo), non più tutte dall'anno in cui cominciano.
  - **Riporto**: il residuo passa tutto, anno dopo anno, dall'anno di «Riporto del residuo dall'anno»; non c'è più il
    limite dei cinque anni. Le ferie non godute oltre 18 mesi dalla fine dell'anno in cui sono maturate (dopo il 30
    giugno di due anni dopo) si segnalano con «Ferie non godute da oltre 18 mesi» nella scheda del dipendente e, a chi
    gestisce il personale, nel riepilogo («dipendenti con ferie non godute da oltre 18 mesi»). Non scadono: è un
    avviso. Si considerano godute per prime le ferie più vecchie.
  - **Assenti oggi**: il numero della Dashboard e «colleghi assenti oggi» del riepilogo non contano più i tipi che «È
    lavoro», come lo Smart working.
  - **Tipi di assenza**: i tipi di partenza si creano solo all'installazione, se non ce n'è nessuno; gli aggiornamenti
    non riportano più ai valori di partenza i tipi che avete cambiato (sull'istanza restano come sono). I tipi sono
    comuni a tutte le aziende dell'istanza, e lo dice anche il form del tipo.

- **Reception, difetti minori** — Reception 1.1.1. Nessuna migrazione; `modulo aggiorna --tutti`. **Dopo
  l'aggiornamento** controllate in «Impostazioni», scheda «Reception», l'«Informativa privacy per i visitatori»: se
  dice ancora che i dati si conservano «per il tempo indicato», è il testo di partenza di prima, salvato con le
  impostazioni; sostituitelo, per esempio con quello nuovo, che usa `{giorni}`.
  - **Visite rimaste aperte**: ogni notte, alle 3:30, il lavoro «Cancella le visite vecchie» chiude d'ufficio le
    visite entrate in un giorno passato e mai uscite: «Uscito alle» alle 23:59 del giorno di entrata e, nei messaggi
    della visita, «Visita chiusa d'ufficio: il visitatore non risultava uscito a fine giornata.». Escono così dai
    presenti del tablet e dalla lista per l'evacuazione, e poi si cancellano con le visite vecchie. La prima notte
    dopo l'aggiornamento chiude anche quelle rimaste aperte da tempo.
  - **Presenti ora**: «Entrato alle» mostra anche la data per chi è entrato un altro giorno.
  - **Giorni di conservazione delle visite**: 0 o un numero negativo valgono 365, e il registro non si svuota più per
    un valore sbagliato.
  - **Informativa**: quella di partenza dice «li conserviamo per {giorni} giorni»; nel testo dell'informativa
    `{giorni}` diventa sul tablet il numero dei «Giorni di conservazione delle visite».
  - **Chi incontri**: sul tablet non compaiono più l'utente del tablet (chi ha soltanto «Solo chiosco») e i
    superutenti senza nome e cognome.
  - **Visite**: «Uscito alle» senza «Entrato alle», o prima dell'entrata, non si salva più.
  - **Chiosco**: due visitatori presenti con lo stesso nome e la stessa iniziale hanno sul pulsante anche l'ora di
    entrata, per esempio «Mario R. (09:15)».

- **Note spese e Parco auto, difetti minori** — Note spese 1.2.0 (migrazione `spese.0003_rimborso_registrato_il`),
  Parco auto 1.2.0 (migrazione `flotta.0003_km_veicolo_prima`, `min_core` 1.22), Analitica 1.0.8.
  `modulo aggiorna --tutti` (applica le migrazioni), poi ricaricare gunicorn (cambiano viste e template).
  - **Note spese, rimborso**: le proprie note non le segna rimborsate chi ha «Responsabile», salvo che nessun altro
    nell'azienda possa farlo; in quel caso nei messaggi della nota resta «L'ha segnata rimborsata il dipendente della
    nota, perché nessun altro poteva farlo.». «Segna rimborsate» sulle righe selezionate compare solo a chi ha
    «Responsabile» e dice quante note ha rimborsato (con la data di oggi, senza banca né cassa) e quante ha saltato,
    non approvate o proprie. Nella pagina «Rimborso di …» «Nessuno» non promette più un abbinamento dopo; quando
    l'elenco delle uscite è vuoto la pagina dice il motivo vero (serve poter abbinare in Banca, oppure nessuna uscita
    che copra il totale tra 45 giorni prima e 45 dopo oggi); con delle uscite da scegliere «Rimborsata il» parte vuoto,
    così vale la data del movimento scelto.
  - **Note spese, riepilogo e conteggi**: le «tue note spese rimborsate» di «Il mio riepilogo» contano da quando il
    rimborso è registrato, non dalla data «Rimborsata il» (le note rimborsate prima dell'aggiornamento non compaiono
    più tra le novità). Le «note spese da approvare» della Dashboard e del riepilogo contano solo quelle che si possono
    decidere: il responsabile di un reparto non conta più le note di chi ha un responsabile nella scheda.
  - **Note spese, spese e categorie**: una categoria con «Attiva» spenta non si sceglie più nelle spese (le righe che
    la usano la tengono). Una categoria di rimborso chilometrico vuole la «Tariffa al km (€)». I «Km» in una categoria
    non chilometrica e, nel rimborso chilometrico, un importo scritto a mano diverso da km × tariffa sono un errore
    invece di restare senza contare o sparire; la stampa mostra i km solo nelle righe chilometriche. Importi nei
    messaggi, nelle email e negli errori alla italiana («1.050,00 €»).
  - **Note spese, azienda**: una nota si scrive solo nell'azienda della propria scheda di dipendente: in un'altra
    azienda usata con lo stesso utente «Nuovo» non c'è.
  - **Note spese, riaddebito**: nella fattura in bozza di «Da riaddebitare» il prezzo di ogni riga è l'importo della
    spesa con l'IVA scorporata (IVA 22%, si corregge nella bozza): imponibile più IVA tornano all'importo della
    ricevuta, il cliente non paga l'IVA due volte.
  - **Analitica**: «Imputa» dalla scheda di una nota spese apre «Imputa le righe» dal giorno della prima spesa a quello
    dell'ultima, non solo sul primo.
  - **Parco auto**: la sezione della scheda diventa «Costi del … fino a oggi»: spese e canoni caduti dal 1° gennaio a
    oggi, non più i canoni dei mesi che verranno. Due contratti dello stesso veicolo non possono più avere giorni in
    comune («Il veicolo ha già un contratto dal … al …»). I km di un costo che alzano il veicolo finiscono tra i
    messaggi del veicolo, e correggendo o cancellando quel costo il veicolo torna ai km di prima (vale per i costi
    registrati da qui in poi). In «Assegnato a» e in «Chi» solo i dipendenti attivi, in «Veicolo» di costi e contratti
    solo i veicoli in uso (un record tiene il valore che ha); «Veicoli assegnati:» nella scheda del dipendente mostra
    solo quelli in uso. Un veicolo con costi o contratti non si elimina più (prima si cancellavano con lui): quando
    esce dal parco si toglie «In uso».

- **Personale, difetti minori** — Personale 1.6.3. Nessuna migrazione; `modulo aggiorna --tutti` (cambia anche il
  nome del lavoro notturno dei contratti, ora «Contratti cominciati e finiti»).
  - **«Da approvare»**: Le mie assenze, la Dashboard e il riepilogo contano le stesse richieste, quelle che la persona
    può decidere: chi guida un reparto non conta più le richieste di chi ha un responsabile nella scheda.
  - **«Annulla»**: su un'assenza approvata già cominciata il dipendente non vede più il pulsante; la annulla l'ufficio.
  - **Contratti**: un contratto nuovo parte da «Tipo», «Ore settimanali», «Ferie annue (giorni)» e «Permessi annui
    (ore)» della scheda (da «Nuovo contratto» della scheda li trova già scritti; lasciati vuoti si prendono dalla
    scheda): salvarlo senza toccarli non porta più i permessi a 32 ore. Eliminando il contratto in vigore la scheda
    torna al contratto precedente (senza, resta com'è) e nei messaggi della scheda resta una riga. Il lavoro della
    notte recupera i contratti cominciati nei giorni in cui non è girato; un contratto finito senza un contratto dopo
    non cambia la scheda, ma chi modifica i contratti riceve il messaggio «Il contratto è finito …».
  - **Timbrature**: correggerne una lascia nei suoi messaggi il valore di prima e quello nuovo, chi e quando;
    eliminarla lascia «Timbratura eliminata: …» nei messaggi della scheda del dipendente.
  - **Badge e PIN**: il badge è unico in azienda (anche tra le schede non più attive) e non può essere il PIN di un
    collega; il PIN non può essere il badge di un collega. Al chiosco un codice che vale per più di una persona non
    riconosce nessuno («Questo codice vale per più di una persona: …»): controllate i badge se qualcuno lo segnala.
    Riattivando una scheda il cui PIN è nel frattempo di un collega attivo, il PIN si toglie, con un avviso.
  - **Avvisi**: una richiesta di assenza che nessun responsabile può decidere la seguono gli utenti dell'azienda con
    «Vede e approva le assenze di tutti» (se nessuno, i superutenti), che ricevono il messaggio. Le richieste di
    modifica dei dati arrivano come messaggio a chi le decide (senza i valori nuovi) e il dipendente riceve l'esito.
    Un documento nuovo arriva come messaggio al dipendente, che lo apre dal profilo.
  - **Richieste di modifica**: approvando, la conferma ricorda di aggiornare a mano «altro» e, se l'email cambia, che
    l'email dell'utente di AdaBox non cambia da sola (si aggiorna in «Utenti e ruoli»).
  - **Turni**: «Copia dalla settimana prima» copia solo i turni dei dipendenti attivi e non nei giorni di un'assenza
    approvata (lo Smart working e gli altri tipi che «È lavoro» non contano).
  - **Assenze**: nel «Tipo» del form «Nuovo» ci sono solo i tipi attivi. Un'assenza approvata, anche già passata, non
    si elimina: si annulla.
  - **Dipendenti**: una scheda con assenze, timbrature, turni, contratti, documenti o richieste di modifica non si
    elimina; il dettaglio lo dice e suggerisce di scrivere «Cessato il» e togliere «Attivo».

- **Smart working nel piano e nelle ore, bottoni che portano a una pagina** — Capacità e consegne 1.0.6, Timesheet
  1.1.7, Cassa 1.0.5, Finanziamenti 1.0.5, SDI 1.5.7, Magazzino 1.16.1 (`min_core` 1.23 per Cassa, Finanziamenti,
  SDI e Magazzino). Nessuna migrazione; `modulo aggiorna --tutti`, poi ricaricare gunicorn.
  - **Capacità e consegne, Timesheet**: un'assenza approvata di un tipo con «È lavoro» (lo Smart working, una
    trasferta) non toglie più ore alla persona in Consegne, Carico, Gantt ed «E se…»: è un giorno di lavoro con tutte
    le sue ore, e le date previste di chi lavora in smart working possono venire prima. Il promemoria «non hai
    registrato ore» di Il mio riepilogo non salta più quei giorni.
  - **Cassa, Finanziamenti, SDI, Magazzino**: «Chiudi la cassa», «Paga» ed «Estinzione anticipata» dei
    finanziamenti, «Pagamento parziale o abbuono» e «Vedi o annulla i pagamenti» delle scadenze dei fornitori,
    «Prelievo e colli», «Leggi i codici» e «Conta» del magazzino, chiamati dalla API, rispondono con l'errore 409 e
    la pagina in cui l'operazione si completa, invece di un rinvio (302) che sembrava riuscito. Nel browser non cambia
    nulla; Ada continua a non usare questi bottoni.

- **Livello «Solo chiosco»** — Kernel 1.24.0, Personale 1.6.2, Reception 1.1.0 (`min_core` 1.24). `modulo aggiorna
  --tutti`, poi riavvio di gunicorn (cambia il kernel). **Dopo l'aggiornamento** gli utenti dei tablet (chiosco delle
  timbrature, chiosco della Reception) vanno passati, nel loro ruolo, a «Solo chiosco» per Personale e Reception: con
  «Lavoro» un tablet della Reception vede il registro, e quello del Personale non ha più il Chiosco.
  - **Ruoli**: per i moduli con un chiosco (Personale, Reception) si sceglie un livello in più, «Solo chiosco», nella
    pagina del ruolo, nella scheda di una persona, nella tabella «Utenti e ruoli» e nella pagina dell'app in
    «Applicazioni». Dà solo il gruppo «… / Chiosco». Il livello «Lavoro» non riceve più i gruppi del chiosco.
  - **Personale**: chi ha «Lavoro» non ha più la voce «Chiosco», dove si timbra per chiunque; ognuno timbra dal
    telefono. Una timbratura «Inserita a mano» la scrive solo chi corregge le timbrature (livello «Responsabile»),
    anche dalla pagina «Nuovo» delle Timbrature e da Ada.
  - **Reception**: gruppo nuovo «Reception / Addetto» per chi sta in reception (livello «Lavoro»): vede Presenti ora e
    Visite, registra e modifica le visite, scrive il badge, segna entrata e uscita dalla scheda e riceve il messaggio
    dei visitatori che sul tablet non scelgono chi incontrano. Il gruppo «Reception / Chiosco» ha solo la
    registrazione delle visite: dal tablet non si aprono più Presenti ora e Visite. Chi senza ruolo aveva a mano il
    gruppo «Reception / Chiosco» per lavorare al banco va messo in «Reception / Addetto».

- **Permessi di Personale e Note spese** — Personale 1.6.1, Note spese 1.1.4. Nessuna migrazione;
  `modulo aggiorna --tutti`.
  - **Personale, assenze per sé**: senza il livello «Responsabile» (il permesso «Vede e approva le assenze di
    tutti») «Nuovo» in Assenze e nel Calendario registra un'assenza solo per sé: nel «Dipendente» c'è soltanto la
    propria scheda, e un altro dipendente è rifiutato anche se arriva da Ada, dalla API o da un'importazione. Chi non
    ha una scheda di dipendente attiva nell'azienda non vede «Nuovo». Chi ha «Responsabile» sceglie chiunque.
  - **Personale, chi decide**: «Approva» e «Rifiuta» (anche «Approva» sulle righe selezionate e con Ada) li ha il
    responsabile di un collaboratore solo con almeno il livello «Lavoro» del Personale; con «Sola lettura» vede le
    richieste ma non le decide, e non gli risultano tra le «richieste da approvare» della Dashboard e del riepilogo.
    Chi ha «Responsabile», e chi ha l'accesso tecnico completo, non decide più le proprie richieste, tranne quando
    nessun altro può: nessun responsabile nella sua scheda o nel suo reparto e nessun altro utente attivo dell'azienda
    con «Vede e approva le assenze di tutti». In quel caso decide lui e nei messaggi della richiesta resta «L'ha decisa
    chi l'ha chiesta, perché nessun altro poteva farlo.». Le sue richieste ora le decide il suo responsabile o un
    collega con «Responsabile»: controllate che l'ufficio del personale abbia un responsabile nella scheda o nel
    reparto, o che siano almeno in due ad avere il livello «Responsabile».
  - **Note spese, chi decide**: «Invia per l'approvazione», «Approva», «Rifiuta» e «Riporta in bozza» vogliono almeno
    il livello «Lavoro» delle Note spese; con «Sola lettura» la nota si vede senza pulsanti e non risulta tra le «note
    spese da approvare». Chi ha «Responsabile» decide sempre, non le proprie note.
  - **Note spese, note dei collaboratori**: chi ha «Lavoro» vede le note dei collaboratori di cui è responsabile, le
    approva e le rifiuta, ma non le corregge né le elimina (spese e ricevute comprese): «Modifica» ed «Elimina» sulle
    note degli altri li ha solo chi ha «Responsabile».
  - **Note spese, «Da riaddebitare»**: la voce di menu la vede chi ha il livello «Responsabile» delle Note spese (non
    più chi può creare le fatture); la pagina vuole tutti e due, «Responsabile» delle Note spese e poter creare le
    fatture, perché mostra le spese di tutti i dipendenti.

- **Parco auto, chi vede quali veicoli** — Parco auto 1.1.0 (migrazione `flotta.0002_vedi_tutti_veicoli`, con il
  permesso nuovo «Vede tutti i veicoli e i loro costi, non solo i propri»). `modulo aggiorna --tutti` (applica la
  migrazione e dà il permesso al gruppo «Parco auto / Responsabile»), poi ricaricare gunicorn (cambiano viste e
  template). Prima di aggiornare conviene controllare che chi guida abbia una scheda in Personale con il suo utente in
  «Utente» e che quella scheda sia in «Assegnato a» del suo veicolo: altrimenti, dopo, il veicolo non lo vede più.
  - Con «Sola lettura» e «Lavoro» si vedono solo i veicoli assegnati alla propria scheda di Personale e quelli senza
    «Assegnato a», con i loro costi: nelle liste Veicoli e Costi, nelle schede (le altre non si aprono), nella vista
    «Pivot», nelle esportazioni, nelle scadenze di «Il mio riepilogo», nella riga «Veicoli assegnati:» della scheda di
    un dipendente, con Ada e con la API. Chi non ha una scheda collegata al suo utente vede solo i veicoli senza
    «Assegnato a». Il livello «Responsabile» vede tutto, come prima.
  - Con «Lavoro» i costi si registrano solo su quei veicoli: nel form «Veicolo» propone solo quelli e «Chi» solo la
    propria scheda, e il form rifiuta un altro veicolo o un'altra persona, anche da Ada, dalla API e
    dall'importazione. Nella lista dei costi, con «Sola lettura» e «Lavoro», il filtro per veicolo diventa «Targa»,
    con le targhe dei costi che si vedono.
  - La sezione «Costi del …» della scheda del veicolo mostra «Canoni» e «Totale» solo a chi vede i contratti; agli
    altri le sole «Spese».

- **Dati di Personale e Note spese** — Kernel 1.23.3, Personale 1.6.0 (migrazione `personale.0007_tipo_lavoro`),
  Note spese 1.1.3, Assistente AI 1.73.2 (`min_core` 1.23 per Personale e Note spese). `modulo aggiorna --tutti`, poi
  riavvio di gunicorn (cambia il kernel).
  - **Personale**: il Calendario delle assenze le mostra in tutti i giorni dal «Dal» all'«Al», non solo nel primo.
    Un turno che passa la mezzanotte conta nel giorno dell'entrata: l'entrata rimasta aperta si chiude con la
    timbratura dopo, se è un'uscita entro 14 ore, e al chiosco quell'uscita è proposta come «Uscita». Presenze e
    l'Excel per il consulente contano chi era in forza nel mese («Assunto il», «Cessato il»), anche se oggi la scheda
    non è attiva; chi è disattivato senza «Cessato il» compare nei mesi con timbrature o assenze approvate. Un tipo di
    turno spento non cancella più, salvando la settimana, i turni già assegnati: restano, con «(non attivo)».
  - **Personale, «È lavoro»**: opzione nuova dei tipi di assenza (smart working, trasferte): le ore previste restano
    e il giorno non conta tra i «Giorni di assenza» né come conflitto nei turni; un tipo così non scala dal saldo. La
    migrazione la accende sullo Smart working dei dati iniziali e sui tipi che si chiamano smart working, lavoro agile
    o telelavoro e non scalano dal saldo. Le presenze dei mesi passati, riscaricate, cambiano: nei giorni di smart
    working le ore previste ci sono e un giorno senza timbrature ha «nessuna timbratura».
  - **Note spese**: con la Cassa ma senza la Banca (o senza i suoi permessi) «Segna rimborsata» apre la pagina del
    rimborso con «Pagata in contanti», così la cassa si muove. Chiesto ad Ada o dalla API, quando serve quella pagina
    il rimborso non risulta più fatto: Ada risponde che va completato lì (proposta «Non riuscita», con l'indirizzo),
    la API con l'errore 409. La stampa dice «Approvata da» o «Rifiutata da» con il nome della persona, e lascia la
    riga vuota finché la nota non è decisa; «Riporta in bozza» e un nuovo invio tolgono chi aveva deciso e la nota.
  - **Kernel**: la vista calendario accetta `calendar_end`, la data di fine (l'evento compare in tutti i giorni fino
    a lì); un bottone che porta alla pagina in cui l'operazione si completa restituisce
    `core.viste.azioni.da_completare(...)`, e Ada e la API dicono che non è fatto invece di «Fatto».

- **Dati di Parco auto e Reception, importazione** — Kernel 1.23.2, Parco auto 1.0.3, Reception 1.0.2. Nessuna
  migrazione; `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano kernel e template).
  - **Parco auto**: i «Canoni» della scheda del veicolo contano un canone per ogni mese di contratto, dalla data
    d'inizio, nell'anno in cui cade: un contratto di 12 mesi che parte il 15 conta 12 canoni, non 13. «Canoni» e
    «Totale» dei veicoli con contratti che non partono il primo del mese scendono.
  - **Reception**: «Presenti ora» non va più in errore con un visitatore senza «Chi lo riceve»; «Segna entrata» della
    scheda (e di Ada) segna l'entrata proprio di quella visita, anche senza «Prevista il» o prevista un altro giorno,
    invece di cercarne una per nome; «Informativa accettata» si spunta solo quando il visitatore la accetta sul tablet.
    Senza «Chi incontri» il messaggio d'arrivo va a chi ha il livello «Responsabile» della Reception nell'azienda;
    se non c'è nessuno da avvisare, il tablet dice «La tua visita è registrata.» invece di promettere un avviso. Le
    visite entrate finora con «Segna entrata» restano con «Informativa accettata»: si riconoscono perché nei messaggi
    l'arrivo porta il nome di chi l'ha segnato, e la spunta si toglie con «Modifica».
  - **Kernel**: nell'importazione da CSV o Excel i record nuovi prendono i valori di partenza del modello per ciò che
    il file non dice (prima un booleano di partenza acceso, come «In uso» dei veicoli o «Attiva» delle aziende,
    arrivava spento). La chiave di «Aggiorna i record esistenti» si cerca anche come la normalizza il form (la targa
    «ab 123 cd» trova AB123CD); la «Prova a secco» controlla i vincoli unici con l'azienda e i doppioni tra le righe
    del file, e un vincolo violato al salvataggio annulla l'importazione con un errore sulla riga invece di un errore
    500.

- **Le guide di Helpdesk, Assistenza clienti, Riparazioni, Qualità e Portale clienti** — Helpdesk 1.1.3, Assistenza
  clienti 1.3.1, Riparazioni 1.0.1, Qualità 1.0.2, Portale clienti 1.2.1 (nessuna migrazione). Nella pagina «Guida»
  e per Ada, a chi vede le app; `modulo aggiorna --tutti` aggiorna le versioni, poi ricaricare gunicorn perché le
  guide nuove compaiano.

- **Le guide di Personale, Note spese, Parco auto e Reception** — Personale 1.5.2, Note spese 1.1.2, Parco auto
  1.0.2, Reception 1.0.1 (nessuna migrazione). Nella pagina «Guida» e per Ada, a chi vede le app;
  `modulo aggiorna --tutti` aggiorna le versioni, poi ricaricare gunicorn perché le guide nuove compaiano.

- **Compiti assegnati, ore sui compiti padre, milestone** — Progetti 1.3.0 (migrazione `progetti.0004_assegnazione`),
  Timesheet 1.1.6, Capacità e consegne 1.0.5, Commesse 1.1.7. `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano template).
  - **Progetti**: gli assegnatari hanno la data di assegnazione (stessa tabella, una colonna in più; le assegnazioni
    di prima prendono la data di creazione del compito) e il riepilogo segnala i compiti assegnati dall'ultimo
    accesso, anche se creati prima; la scheda della milestone elenca i suoi compiti e dice quando è «Raggiunta».
  - **Timesheet**: niente ore nuove sui compiti con sottocompiti (form, Ada, Settimana, cronometro); le righe già
    registrate restano e si correggono; dal ticket il cronometro parte senza il compito.
  - **Commesse**: «Registra» della scheda del ticket, se il compito del ticket ha dei sottocompiti, mette le ore sul
    ticket e sul progetto senza compito, come il cronometro.

- **Quarantena, non conformità e tappe non consegnate del Magazzino** — Magazzino 1.16.0 (migrazione
  `magazzino.0017_reso_e_consegna_da_rifare`), Acquisti 1.6.3 (solo la guida). `modulo aggiorna --tutti`, poi
  ricaricare gunicorn (cambiano template).
  - **Non conformità**: tre pulsanti per la merce respinta, ognuno chiude la non conformità. «Rendi al fornitore» crea
    il documento di reso che preleva dalla quarantena, anche con le giacenze negative spente, senza toccare la merce
    buona; se la merce viene da un ordine d'acquisto, il reso conta nel suo riscontro. «Scarta» la scarica dalla
    quarantena, «Accetta comunque» la passa in giacenza.
  - **Quarantena**: ne esce solo un reso al fornitore, e il reso non aspetta i controlli prima della spedizione. Una
    consegna di vendita con «Preleva da» sulla quarantena non si spedisce più, nemmeno con le giacenze negative ammesse.
  - **Viaggi**: con «Non consegnata» la merce rientra in magazzino (la consegna si storna e il DDT resta, annullato) e
    nasce la consegna da rifare, collegata alla tappa. L'esito di una tappa si registra una volta sola.

- **Monte ore dei contratti** — Commesse 1.1.6. Nessuna migrazione; `modulo aggiorna --tutti`, poi ricaricare
  gunicorn (cambia un template).
  - Le ore senza «Fatturabile» non consumano più il monte ore: non tolgono copertura alle ore che si fanno pagare,
    non contano in «Usate» (nemmeno nel portale dell'assistenza) e non fanno partire gli avvisi dell'80% e del 100%.
    Nella sezione «Ore sul ticket» hanno accanto «non fatturabile, fuori dal monte».
  - Il monte si consuma nell'ordine in cui le ore sono registrate, non più per data: una registrazione con una data
    passata arriva per ultima. Prima toglieva copertura alle ore già calcolate e, se una di queste era già fatturata
    in parte, si fatturavano meno ore di quelle oltre il monte. Il conto dei contratti con ore già registrate può
    cambiare: «Usate» scende se c'erano ore non fatturabili, e le ore ancora da fatturare possono spostarsi da una
    registrazione all'altra.

- **Dettagli di Magazzino, Progetti e Commesse** — Magazzino 1.15.5 (migrazioni `magazzino.0015_aiuto_ubicazione_predefinita`,
  solo un testo di aiuto, e `magazzino.0016_ripartizione_fissato_prima`), Progetti 1.2.5, Commesse 1.1.5.
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano template).
  - **Magazzino**: la tracciabilità del lotto distingue ricevimenti, consegne e resi e apre il documento giusto; un
    solo magazzino predefinito; «Annullata» nel kanban delle consegne; il CSV del valore non va in errore senza la
    Fatturazione; il perimetro di un inventario si sceglie alla creazione; nelle tappe di un viaggio solo consegne da
    caricare; «Annulla la ripartizione» riporta il costo dei carichi com'era; tolta la casella «con scadenza» del
    tracciamento, che non faceva nulla.
  - **Progetti**: «Segna come completato» al posto di «Completato», solo sui compiti aperti.
  - **Commesse**: il Portafoglio avvisa quando si ferma a 150 progetti.

- **Avvisi e date di Commesse, Progetti, Timesheet e Capacità** — Kernel 1.23.1, Commesse 1.1.4, Progetti 1.2.4,
  Timesheet 1.1.5, Capacità e consegne 1.0.4 (`min_core` 1.21). Nessuna migrazione; `modulo aggiorna --tutti`, poi
  riavvio di gunicorn (cambia il kernel).
  - **Commesse**: l'avviso sul monte ore arriva anche quando nel supporto il contratto è vuoto (vale quello del
    cliente) e non si segna come mandato se non c'è a chi mandarlo; il cronometro del ticket mette le ore sul compito.
  - **Progetti**: l'avviso di budget cita il responsabile, che lo riceve, e scatta anche abbassando il budget.
  - **Timesheet**: il promemoria delle ore salta festività e giorni di ferie approvate.
  - **Capacità e consegne**: date meno ottimiste (compiti bloccati da uno senza data o da un compito padre, ore
    restituite dai compiti oltre due anni, il lavoro di «E se…» dopo la coda), milestone con i compiti senza data,
    festività dal calendario comune, «Libera dal» in un giorno di lavoro, niente utenti disattivati nel Carico.
  - **Kernel**: `modulo aggiorna --tutti` ricostruisce i gruppi «… / Lettura» di tutti i moduli, anche senza
    versioni nuove.

- **Ruoli: «Sola lettura» e «Lavoro» del Magazzino** — Kernel 1.23.0, Magazzino 1.15.4. Nessuna migrazione;
  `modulo aggiorna --tutti` ricostruisce i gruppi «… / Lettura» e riallinea chi ha un ruolo, poi riavvio di gunicorn
  (cambia il kernel).
  - **«Sola lettura» in tutti i moduli**: il gruppo che il kernel costruisce prende le viste dei gruppi di base (il
    livello «Lavoro»), non più tutte quelle del modulo. Chi ha «Sola lettura» smette di vedere ciò che il modulo dà
    solo al Responsabile. I casi più rilevanti: Personale (dipendenti, contratti, voci retributive, timbrature),
    Assistente AI (fornitori, modelli, licenze, server MCP), Magazzino (viaggi, controlli qualità, non conformità,
    scorte per magazzino, costi accessori), Banca (lettura automatica, regole dei movimenti), CRM (team e obiettivi
    di vendita, moduli web), Vendite (piani e regole delle provvigioni), Acquisti (regole di approvazione). I moduli
    che dichiarano il proprio gruppo di lettura (IVA, Impostazioni fiscali, Commesse) non cambiano.
  - **Magazzino**: il livello «Lavoro» non approva più gli inventari, non sceglie tracciamento e metodo di costo dei
    prodotti e non ricalcola i costi; lo fa il Responsabile. «Lavoro» continua a contare, rettificare a mano e
    gestire i lotti.

## 2026-12-01

- **Permessi e visibilità di Magazzino, Commesse, Progetti e Timesheet** — Magazzino 1.15.3, Commesse 1.1.3, Progetti
  1.2.3, Timesheet 1.1.4. Nessuna migrazione; `modulo aggiorna --tutti` riallinea il gruppo «Commesse / Lettura»
  (ora dichiarato dal modulo, senza i costi orari) e «Commesse / Utente»; poi ricaricare gunicorn (cambiano template).
  - **Magazzino**: le soglie per magazzino valgono anche per il livello «Lavoro» (prima vedeva meno prodotti sotto
    scorta, anche in Dashboard e per Ada); l'import del contato chiede il permesso di modificare gli inventari;
    «Rettifica» solo a chi può rettificare.
  - **Commesse**: aprire le pagine non crea più le condizioni a chi ha solo la lettura; il costo di ogni persona nella
    redditività lo vede solo chi vede i costi orari, e «Sola lettura» non vede più i costi orari; «Collega al
    progetto» e «Completata: fattura» si controllano sul server; «Fattura» in Da fatturare solo a chi fattura.
  - **Progetti e Timesheet**: chi è assegnato a un compito di un progetto di cui non è membro lo salva e ci registra
    le ore (Settimana, cronometro, form); «Nuovo compito/sprint/rilascio» e «Registra ore» solo a chi può, il
    cronometro solo nei progetti attivi, «Pianificazione» anche nei progetti nuovi; Ada legge se una riga di ore è
    approvata o fatturata.

- **Calcoli e dati di Commesse e Progetti** — Commesse 1.1.2, Progetti 1.2.2. Nessuna migrazione;
  `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano template).
  - **Commesse**: ricavi e margine non calano più mentre una fattura del progetto è in bozza; a corpo i ricavi contano
    anche la parte del valore non ancora fatturata, come a tappe; niente fatture da 0 € o negative; la somma delle
    tappe si controlla quando si salvano le condizioni, non solo fatturando; la legenda non mostra più «(0 h)».
  - **Progetti**: la nota di chiusura dello sprint conta i punti prima di spostare i compiti aperti; lo stato dello
    sprint cambia solo con «Avvia lo sprint» e «Chiudi lo sprint» (non più con «Modifica» o nel kanban); uno sprint in
    corso alla volta per progetto.

- **Calcoli e dati di Magazzino, Timesheet e Capacità** — Kernel 1.22.1, Magazzino 1.15.2, Timesheet 1.1.3, Capacità
  e consegne 1.0.3. Nessuna migrazione; `modulo aggiorna --tutti`, poi ricaricare gunicorn (cambiano kernel e
  template).
  - **Magazzino**: il costo di carico da un ordine in un'altra unità è per pezzo (10 dz a 2,40 € caricavano 120 pz a
    2,40 € l'uno); il reso di un kit fa rientrare i componenti; un reso con la nota di credito già fatta si chiude al
    rientro; i controlli prima della spedizione restano anche se la spedizione da un viaggio o dalla lettura codici si
    ferma, e un controllo respinto si rifà con «Rifai il controllo».
  - **Timesheet**: cambiando una casella di Settimana si aggiunge o si toglie la differenza, e le righe che ci sono
    tengono descrizione, «Fatturabile» e ticket; il limite di 24 ore al giorno vale anche con «Nuovo»; «nan» non dà
    più errore.
  - **Kernel**: i vincoli unici che comprendono l'azienda si controllano nel form (prima errore 500), per esempio una
    seconda scheda di capacità per la stessa persona.

- **Le guide di Magazzino, Commesse, Progetti, Timesheet e Capacità e consegne** — Magazzino 1.15.1, Commesse 1.1.1,
  Progetti 1.2.1, Timesheet 1.1.2, Capacità e consegne 1.0.2 (nessuna migrazione). Nella pagina «Guida» e per Ada,
  a chi vede le app; `modulo aggiorna --tutti` aggiorna le versioni.

- **Residui della contabilità** — Kernel 1.22.0, Fatturazione 1.7.4 (migrazione `fatturazione.0006_metodo_paypal`,
  solo le scelte), SDI 1.5.6, Impostazioni fiscali 1.1.4 (tutti e tre `min_core` 1.22), Finanziamenti 1.0.4
  (migrazione `finanziamenti.0002_rata_di_estinzione`), Pagamenti online 1.1.6, Analitica 1.0.7, Cassa 1.0.4, Banca
  1.4.7. `modulo aggiorna --tutti`, poi riavvio di gunicorn (cambia il kernel).
  - **Note di credito** (kernel, Fatturazione, SDI): totali delle liste, grafici, pivot e risposte di Ada le
    sottraggono, come la colonna «Totale» che le mostra in negativo. Prima 1.000 di fatture e 200 di nota di credito
    facevano 1.200. Nuovi attributi della `ModelView`: `campi_con_segno` e `segno_meno`. Il fatturato non cambia.
  - **Impostazioni fiscali** (kernel): un'aliquota o un termine senza «Attiva»/«Attivo» non si sceglie più su
    prodotti e documenti nuovi; chi lo usa già lo tiene. Nuovo attributo dei modelli: `SCELTA_SOLO_ATTIVI`.
  - **Finanziamenti**: la rata di estinzione non pagata non si perde più con «Ricalcola il piano» o un cambio delle
    condizioni; c'è «Annulla l'estinzione». La migrazione segna le estinzioni già create.
  - **Pagamenti online**: gli incassi PayPal hanno il metodo «PayPal», non «Carta»; «Fornitori» nel menu con il
    permesso di lettura; il testo di aiuto della chiave Stripe nomina le chiavi limitate `rk_`.
  - **Analitica**: «Assi» nel menu con il permesso di lettura. **Cassa**: Ada legge il saldo delle casse (misura
    «Saldo di cassa»). **Banca**: «Importazioni» (storico in sola lettura) e «Collegamenti» nel menu.

- **Ruoli e regole della contabilità** — Contratti ricorrenti 1.0.6, Distinte di pagamento 1.0.7, SDI 1.5.5,
  Fatturazione 1.7.3, Analitica 1.0.6. Nessuna migrazione; `modulo aggiorna --tutti` riallinea i gruppi e i ruoli,
  poi ricaricare gunicorn (cambiano template).
  - **Livello «Lavoro»**: in Contratti ricorrenti crea e modifica i contratti, li sospende e registra le disdette
    (Attiva, Riprendi, Revoca la disdetta, Fattura ora e «Prossimo periodo da fatturare» restano a chi può creare
    fatture); in Distinte prepara, presenta e segna gli esiti (eliminare e gestire mandati, coordinate e codici dei
    conti resta al Responsabile). Prima valeva quanto «Sola lettura». L'IVA non cambia.
  - **Installazione di SDI e Fatturazione**: il gruppo di base non va più a ogni utente attivo senza ruolo; lo dà il
    ruolo. Chi l'ha già lo tiene. Gli altri moduli non cambiano.
  - **SDI**: «Carica file dello SDI» crea fatture ricevute solo a chi ha `sdi.add_fatturapassiva`; «SDI / Utente» lo
    ha, quindi per il livello «Lavoro» non cambia nulla.
  - **Analitica**: contano solo le fatture ricevute «Registrata» (prima anche le «Da verificare»). Nella scheda di un
    documento che non conta ancora la sezione «Analitica» dice quando si potrà imputare; sulle autofatture non c'è.

- **Interfaccia e testi della contabilità** — Banca 1.4.6, IVA 1.0.5, Contratti ricorrenti 1.0.5, Pagamenti online
  1.1.5, Distinte di pagamento 1.0.6, Analitica 1.0.5, Cassa 1.0.3, SDI 1.5.4. Nessuna migrazione; ricaricare gunicorn
  (cambiano template).
  - **Banca**: il titolo della scheda «Da abbinare» non contiene più codice (i suggerimenti delle categorie ora ci
    sono); «Importa estratto» solo a chi importa; niente «MovimentoBanca» e «CollegamentoConto» in titoli e messaggi.
  - **IVA**: la LIPE si apre sull'ultimo trimestre finito (a gennaio–marzo il quarto dell'anno prima); il messaggio
    sulla partita IVA indica «Tutte le app» → «Aziende»; i link ai registri solo a chi può aprirli.
  - **Contratti ricorrenti**: «Nuovo contratto» solo a chi può crearli. **Pagamenti online**: «Chiave segreta» e
    «Segreto dei webhook» con la maiuscola. **Distinte**: «Distinte / Responsabile» vede i conti della Banca (serve
    per «Nuova distinta»).
  - **Analitica**: «Progetto» per nome; «Solo da imputare» filtra prima del limite di 300 righe e per l'asse scelto;
    gli importi del non imputato nel report e «Imputa» delle schede aprono le righe giuste; «crea il primo» solo a
    chi può.
  - **Cassa**: la pagina di chiusura si aggiorna alla data scelta con «Mostra»; un solo «Chiudi la cassa».
  - **SDI**: in Dashboard «pronte da caricare», «in attesa dello SDI», «scartate da correggere» ed «errori di
    invio» contano ciascuno lo stato che il link filtra; le scadenze dei fornitori non hanno più un «Modifica» vuoto.

- **Operazioni della contabilità che mancavano** — SDI 1.5.3, IVA 1.0.4, Banca 1.4.5, Pagamenti online 1.1.4, Distinte
  di pagamento 1.0.5 (`min_core` 1.21). Nessuna migrazione; ricaricare gunicorn (cambiano template).
  - **SDI**: una fattura ricevuta «Contestata» si rimette da verificare; a scadenza pagata del tutto «Vedi o annulla i
    pagamenti» apre la pagina con «Annulla»; annullare nel periodo chiuso dà un messaggio, non un errore; un invio
    «Pronta da caricare» non ancora caricato si annulla con «Non l'ho caricata: annulla» e la fattura si reinvia.
  - **IVA**: «Riapri» toglie anche la data del versamento.
  - **Banca**: la scheda di un movimento classificato dice come è stato classificato e «Ripristina» lo riporta da
    abbinare.
  - **Pagamenti online**: «Chiedi al fornitore com'è andato» ricontrolla un pagamento «In corso».
  - **Distinte**: «Segna come presentata» solo se il file per la banca si genera; i bonifici usano anche l'IBAN delle
    condizioni del fornitore negli Acquisti; la data di addebito degli SDD vuole il primo giorno lavorativo dopo oggi.

- **Calcoli della contabilità, secondo gruppo** — Pagamenti online 1.1.3, Contratti ricorrenti 1.0.4, SDI 1.5.2,
  Analitica 1.0.4 (nessuna migrazione).
  - **Pagamenti online**: un pagamento «Pagato» non si elimina (l'incasso resterebbe sulla fattura); i pagamenti non
    hanno più un «Modifica» vuoto.
  - **Contratti ricorrenti**: l'adeguamento ISTAT accetta anche percentuali negative (da -100 a 100, non zero) con un
    errore solo se è sbagliata, e tiene i prezzi a quattro decimali; l'avviso di scadenza non parte se l'ultimo giorno
    per disdire è passato; «in scadenza entro 90 giorni» conta allo stesso modo in Dashboard e nella pagina.
  - **SDI**: le righe di una fattura ricevuta non si modificano più da «Modifica» (vengono dall'XML del fornitore).
  - **Analitica**: i modelli di ripartizione si controllano quando si salvano (stesso asse, percentuali sopra zero e
    fino a 100); nel consuntivo del budget un saldo a credito dei costi resta a credito.

- **Integrità dei dati della contabilità** — Finanziamenti 1.0.3, Impostazioni fiscali 1.1.3, Cassa 1.0.2, Banca 1.4.4
  (nessuna migrazione).
  - **Finanziamenti**: le rate si pagano in ordine e si riaprono dall'ultima (saltarne una rompeva ricalcolo ed
    estinzione); l'estinzione non cade prima dell'ultima rata pagata.
  - **Impostazioni fiscali**: un'aliquota già usata non cambia percentuale, natura ed esigibilità; un termine di
    pagamento usato non si elimina; ogni rata di un termine vuole una percentuale sopra lo zero.
  - **Cassa**: dopo la prima chiusura saldo iniziale e data d'inizio non si cambiano; una chiusura si toglie solo con
    «Annulla la chiusura»; il rimborso di una nota spese non si modifica dalla cassa.
  - **Banca**: un movimento abbinato e un conto con movimenti non si eliminano; «Conferma i N sicuri» abbina i
    movimenti della pagina; «Togli» su un rimborso o una rata dice che il documento resta pagato.

- **Calcoli della contabilità, primo gruppo** — Kernel 1.21.0 (`core/calendario.py`), Banca 1.4.3, SDI 1.5.1, Distinte
  di pagamento 1.0.4, Analitica 1.0.3, IVA 1.0.3 e Personale 1.5.1 (entrambi `min_core` 1.21). Nessuna migrazione;
  ricaricare gunicorn.
  - **Banca e Cassa**: un movimento della banca abbinato a una scadenza «contanti» (MP01) registra un bonifico e non
    entra più anche nella cassa predefinita (gli stessi soldi contavano due volte).
  - **IVA**: l'IVA differita di una fattura stornata con una nota di credito compensata non diventa più esigibile. La
    scadenza dell'F24 slitta al primo giorno lavorativo e i versamenti dal 1° al 20 agosto vanno al 20 (proroga di
    Ferragosto). Il calendario delle festività passa dal Personale al kernel.
  - **SDI**: le note di credito ricevute non sono più debiti in «Da pagare», nel numero della Dashboard, nel
    riepilogo e nelle proposte della Banca; quel numero e il riepilogo contano ciò che resta da pagare, non l'importo
    pieno.
  - **Analitica**: le autofatture non contano più come ricavi.
  - **Distinte**: gli esiti di bonifici e SDD prendono la data della distinta (prima la scadenza della fattura); una
    scadenza insoluta e rimessa in un'altra distinta non si incassa più dalla vecchia.

## 2026-11-30

- **Permessi della contabilità, secondo gruppo** — Banca 1.4.2, Finanziamenti 1.0.2, Note spese 1.1.1, Distinte di
  pagamento 1.0.3, Contratti ricorrenti 1.0.3, Analitica 1.0.2, SDI 1.5.0 (migrazione `sdi.0007_registra_comunque`).
  - **Banca**: le proposte di «Da abbinare» e «Cerca a mano» mostrano le fatture emesse solo a chi vede le scadenze di
    Fatturazione e quelle ricevute solo a chi vede le scadenze dello SDI.
  - **Finanziamenti e Note spese**: per scegliere il movimento della banca serve il permesso di abbinare in Banca, non
    solo di vedere i movimenti; una rata abbinata non si riapre senza.
  - **Distinte**: «Insoluta» su una voce incassata vuole il permesso di eliminare gli incassi, gli esiti dei bonifici
    quello sulle scadenze dei fornitori. Corretto anche un errore per cui, dopo una distinta di RiBa o SDD, non si
    preparavano più distinte di bonifici (e viceversa).
  - **Contratti ricorrenti**: «Fattura ora il prossimo periodo» vuole il permesso di creare fatture; «Emetti le fatture
    da solo» e «Inviale al cliente per email» si cambiano solo con il permesso di emettere le fatture.
  - **Analitica**: togliere imputazioni vuole il permesso di eliminarle, sostituire una voce già messa quello di
    modificarle.
  - **SDI**: «Registra comunque» ha il suo permesso (`sdi.registra_comunque`, al Responsabile) e non dipende più da
    quello di eliminare; una fattura ricevuta registrata non si elimina.
- **Sicurezza della contabilità, primo gruppo** — Kernel 1.20.0, SDI 1.4.3 (migrazione `sdi.0006_pec_cifrata`), Pagamenti
  online 1.1.2 (entrambi `min_core` 1.20). Ricaricare gunicorn dopo l'aggiornamento.
  - **Pulsanti delle schede**: si premono solo quando la scheda li mostra. Un POST a un pulsante non disponibile in quello
    stato o per quella persona risponde 403, come già la API e Ada.
  - **«Carica file dello SDI»**: fatture e notifiche solo delle aziende in cui lavora chi carica (prima si cercavano fra
    tutte le aziende dell'istanza). Una fattura emessa dall'azienda stessa non diventa più una fattura ricevuta. La
    lettura della PEC non cambia.
  - **Pagamenti online**: il livello «Lavoro» dei ruoli non riceve più «Pagamenti / Gestore» (fornitori e chiavi di
    Stripe e PayPal); i gruppi «/ Gestore» contano come quelli «/ Responsabile». I ruoli si riallineano da soli
    all'aggiornamento di Pagamenti online. La pagina del pagamento simulato vuole un indirizzo firmato.
  - **Credenziali della PEC cifrate**: nuovo tipo di parametro «segreto» (cifrato, non si rilegge nelle Impostazioni,
    vuoto tiene quello salvato); server di invio e casella della PEC lo usano e la migrazione cifra quelli già salvati.
- **Le guide della contabilità** — SDI 1.4.2, Banca 1.4.1, Cassa 1.0.1, Analitica 1.0.1, IVA 1.0.2, Impostazioni fiscali
  1.1.2, Pagamenti online 1.1.1, Contratti ricorrenti 1.0.2, Distinte di pagamento 1.0.2, Finanziamenti 1.0.1 (nessuna
  migrazione). Nella pagina «Guida» e nel «?» delle loro pagine; Ada le usa per rispondere a «come si fa». Da rileggere
  con chi conosce il prodotto.
- **Difetti trovati scrivendo le guide** — CRM 1.5.2, Contatti 1.4.2, Vendite 1.11.3, Fiscale 1.1.1, Fatturazione 1.7.2,
  Acquisti 1.6.2 (nessuna migrazione).
  - CRM: «Persa» funziona anche su un'opportunità vinta (la fase passa all'ultima non vincente); «Vinta» dopo una persa
    chiude con la data di oggi e toglie il motivo di perdita. «Etichette» e «Motivi di perdita» hanno la loro voce di
    menu, per chi può modificarli.
  - Contatti: «Aggiungi persona» solo a chi può aggiungere contatti; classe ABC e fatturato degli ultimi 12 mesi nella
    scheda (sezione «Andamento», sola lettura) e leggibili da Ada.
  - Vendite: l'ordine confermato si può mandare per email («Invia»), non solo il preventivo.
  - Listino «IVA inclusa»: il prezzo dell'ordine di vendita si scorpora anche senza Fatturazione installata (prima
    restava ivato e i totali risultavano gonfiati).
  - Acquisti: «Ricevi ciò che manca» e «Reso al fornitore» chiedono i permessi del Magazzino (aggiungere ricevimenti e
    consegne), non quello di modificare l'ordine.
- **Le guide di Contatti, Prodotti, CRM, Vendite, Fatturazione e Acquisti** — Contatti 1.4.1, Prodotti 1.7.1, CRM 1.5.1, Vendite 1.11.2, Fatturazione 1.7.1, Acquisti 1.6.1 (nessuna migrazione).
  Nella pagina «Guida» e nel «?» delle loro pagine; Ada le usa per rispondere a «come si fa». Da rileggere con chi
  conosce il prodotto.
- **«Ricerche salvate»** — Kernel 1.19.2. Nelle liste il pulsante «Ricerche» si chiama «Ricerche salvate»: accanto al
  campo «Cerca…» sembrava un secondo modo di cercare.
- **La chat non «sobbalza» più ricaricando** — AI 1.73.1 (`collectstatic`: arriva `ai/chat_avvio.js`). La larghezza scelta
  e le icone delle app nascoste si rimettono prima che la pagina si disegni, non un attimo dopo.
- **Menu a tendina sopra il contenuto** — Kernel 1.19.1 (`collectstatic`). Nelle liste il menu «Ricerche» (e «Dati»)
  finiva sotto il campo «Cerca…»: ora i menu a tendina stanno sopra il contenuto della pagina e sotto la barra in alto.
- **Primo accesso alla Chat AI** — AI 1.73.0 (migrazione `ai.0047_primo_accesso`; richiede Kernel 1.19.0), Kernel
  1.19.0 (`collectstatic`: arrivano `ai/giro.js`, `ai/giro.css`, `ai/preferenze.css`, cambiano `ai/chat.js` e
  `ai/chat.css`).
  - **Al primo login in assoluto** (dal modulo di accesso, senza un link preciso) si arriva nella chat, anche se per il
    ruolo è stata scelta un'altra prima pagina; dal login dopo vale di nuovo la prima pagina scelta. I moduli possono
    indicare la pagina del primo accesso con `hooks.pagina_primo_accesso`.
  - Nella chat vuota il **benvenuto con gli esempi** (sulle app della persona in cui ci sono dati; senza dati, domande
    sulle guide), il **giro guidato** della pagina, i **«Primi passi»** nel pannello di sinistra, **«Le tue
    preferenze»** (diventano ricordi di Ada in tutte le aziende della persona) e un **suggerimento al momento giusto**
    sotto la risposta (per esempio «salvalo con la stella» sotto il primo grafico). Tutto si salta o si chiude.
  - **Chi usava già la chat** non vede niente di tutto questo; il giro e i primi passi restano dalla guida della Chat AI.
- **La guida per chi usa l'applicazione** — Kernel 1.18.0, AI 1.72.0 (nessuna migrazione; `collectstatic`).
  - Pagina **«Guida»** (`/guida/`) e **«?»** nella barra in alto (sul telefono nel menu del profilo): le guide delle app
    che la persona vede, con le sole sezioni che il suo ruolo e la licenza consentono. Prime guide: «AdaBox: le basi» e
    «Chat AI»; le altre arrivano con i loro moduli.
  - **Ada legge le guide**: alle domande su come si usa un'app risponde dalla guida, con il link alla sezione.
  - Per chi sviluppa un modulo: `guida.md` nella cartella del modulo (formato in `docs/guida-moduli.md`); `modulo
    controlla` avvisa se manca.

- **Assistente: l'interfaccia della chat** — AI 1.71.0, Kernel 1.17.7 (nessuna migrazione; `collectstatic`: cambiano
  `theme/ui.js`, `ai/chat.js` e arrivano `theme/js.js` e `ai/apri_parla.js`).
  - **Pronta per la Content-Security-Policy.** Nei template dell'assistente non restano gestori né script in linea:
    conferme (elimina, rendi riservata, fai dimenticare un documento, area condivisa), tendine che inviano e filtri
    delle tabelle passano da attributi dati letti da `theme/ui.js`. Con la politica applicata prima le conferme
    sarebbero saltate e le tendine non avrebbero fatto nulla. Un test lo controlla.
  - **Link nella stessa finestra.** I link interni delle risposte, dei grafici e delle tabelle si aprono nella stessa
    finestra con «← Torna alla chat»; in una scheda nuova restano solo i siti esterni e i file allegati.
  - **Invio.** Se un invio non riesce la chat lo dice (`rete.js`, come le altre pagine); ciò che si sta scrivendo resta
    come bozza se la sessione è scaduta; Invio tenuto premuto o ripetuto non crea più due chat; sul telefono Invio va
    a capo e si invia con il bottone.
  - **Risposta appesa.** Se il processo che rispondeva viene riavviato (per esempio installando un modulo) la chat non
    resta più su «Sto pensando»: la risposta si chiude come interrotta, con il testo già scritto e «premi Rigenera».
  - **Rigenera** chiede conferma quando la risposta ha grafici, documenti o proposte.
  - A fine risposta la pagina scende e il cursore torna nel campo solo se si era già in fondo e non si stava scrivendo
    altrove.

- **Assistente: più veloce** — AI 1.70.0 (migrazione `ai.0046`: tabella delle analisi dei dati personali).
  - **Protezione dei dati personali.** I risultati di sola struttura (elenco delle viste e delle app, pagine, data)
    non vanno più al servizio: erano metà del testo analizzato, circa mezzo secondo ogni 1.000 caratteri prima di ogni
    passo. Gli altri testi nuovi di un passo si analizzano insieme, non uno dopo l'altro. L'esito dell'analisi (solo
    posizioni ed etichette, mai i valori) si salva nel database per i testi da 500 caratteri in su: dopo un
    aggiornamento o su un altro processo non si rianalizza tutta la storia (prima 25 secondi con 50.000 caratteri);
    le analisi più vecchie di 30 giorni si tolgono da sole.
  - **Modello che non risponde.** Dopo 90 secondi senza niente da un modello cloud si passa alla riserva, senza
    riprovare lo stesso tre volte (prima si aspettava fino a 10 minuti); i modelli sui vostri server hanno ancora tutto
    il tempo che serve. «Stop» premuto mentre il modello tace vale prima di provare il modello successivo (prima si
    guardava solo all'arrivo del testo).
  - **Claude:** la conversazione entra nella cache, così i passi successivi e il messaggio dopo la rileggono a un
    decimo del prezzo invece di ripagarla tutta.
  - **Strumenti sulle viste:** ritrovare una vista per nome non controlla più tutte le viste di tutte le app (circa
    184 query a ogni chiamata).
  - **Flusso in diretta:** una connessione al database rotta (dopo un riavvio del database) si riapre al primo errore,
    invece di lasciare il flusso fermo fino al riavvio del servizio.

- **Assistente: amministrazione e costi** — AI 1.69.0, Discuss 1.14.1 (nessuna migrazione).
  - **Pagine di amministrazione per azienda.** Registro modifiche, Consumi, chiavi delle aziende, profili e servizi
    voce mostravano tutte le aziende a chiunque amministrasse l'assistente (anche le modifiche di un'altra azienda, con
    i valori prima e dopo). Ora il Global Admin vede tutto; gli altri le loro aziende, e le impostazioni di tutta
    l'istanza le vedono ma non le cambiano.
  - **Esperti.** Quelli chiesti nello stesso passo partivano insieme, ognuno con la sua spesa massima: ora uno alla
    volta, ciascuno con quello che resta della spesa massima della risposta.
  - **Licenza e posti.** I posti contano ogni uso di una persona (ricerca, «Scrivi con Ada», pianificate), non solo la
    chat; non più di 3 risposte in corso per persona; una licenza emessa prima di quella in uso non si carica.
  - **Condivisione.** Un documento o un grafico condiviso non si legge più da chi non lavora nell'azienda.
  - **Sistemi esterni.** Uno strumento a cui il server cambia descrizione o argomenti torna spento, da rivedere;
    cambiando l'indirizzo del server il token va riscritto.
  - **Comunicazioni.** Preparare un messaggio per una persona non apre più la conversazione prima della conferma.
  - Un nome di attività pianificata con un a capo faceva fallire l'email a ogni esecuzione, in silenzio.

- **Assistente: che cosa può uscire** — AI 1.68.0, Chiedi ad Ada 1.0.4, Discuss 1.14.0 (migrazione `discuss.0016`:
  l'azienda di riassunti e registrazioni).
  - **App riservate, cinque strade chiuse.** Il riassunto di un canale e la sintesi di una riunione in Comunicazioni ora
    sanno di quale azienda sono (prima nessuna: «discuss» riservata non valeva e il tetto di spesa non si controllava).
    «Chiedi ad Ada» su Dashboard, Cerca ovunque, Le mie attività, Approvazioni e su ogni pagina che non è di un'app
    non riservata vale come riservata. «Scrivi con Ada» su un record nuovo guarda l'app della vista. Il consolidato su
    più aziende guarda le app riservate di tutte quelle lette. Un'attività «prima degli eventi» con il calendario
    riservato rende riservata la sua chat.
  - **Testi scritti da altri.** Testo della pagina in «Chiedi ad Ada», esiti delle proposte (anche di sistemi esterni)
    e l'evento del calendario arrivano ad Ada in un blocco a parte, `<materiale>`, e il prompt dice che si leggono e
    non si eseguono. Prima stavano nel blocco in cui il server scrive data, utente e azienda (una riga «Utente: …»
    scritta in una pagina era indistinguibile), e il titolo dell'evento finiva nel testo «dell'utente».
  - **Link esterni.** Accanto al testo si vede il sito vero (come lo apre il browser); un link che non è comparso né
    nei risultati del web né nei messaggi dell'utente resta testo, «scheda (sito)», e un indirizzo scritto da solo
    diventa il suo sito, non cliccabile.
  - Nelle chat riservate niente strumenti del negozio degli agenti (`catalogo_agenti`, `richiedi_squadra`,
    `stato_richieste_agenti`): mandano testo a un servizio esterno.

## 2026-11-29

- **Assistente: i difetti piccoli della revisione** — AI 1.67.0, Chiedi ad Ada 1.0.3 (nessuna migrazione).
  - **Rigenera** tornava al punto sbagliato dopo un richiamo dei controlli a fine risposta (contava il richiamo come
    una domanda) e toglieva dalla storia il turno prima; e la domanda rigenerata perdeva gli esiti delle modifiche
    confermate prima (Ada poteva riproporle) e la pagina da cui era nata la chat in «Chiedi ad Ada».
  - **Una risposta fermata** risultava gratis: l'uso arriva solo a fine risposta. Ora si addebita una stima (segnata
    come tale), che conta anche nel tetto mensile. Una cache con prezzo 0 si contava al prezzo dell'input: ora 0 vuol
    dire gratis, e il prezzo dell'input vale solo con il campo vuoto (**da controllare** nel catalogo dei modelli: chi
    aveva messo 0 per «non so» lo svuoti).
  - **Una chat eliminata mentre Ada risponde** lasciava il turno «in corso» per sempre.
  - **Attività prima degli eventi:** un evento la cui preparazione era rimandata (chat occupata) o fallita non si
    preparava più. Un'attività creata parlando in un'area di lavoro ora sta in quell'area (istruzioni e record).
  - **Grafici e tabelle condivisi** si ricalcolavano con l'azienda corrente di chi guarda, sotto il titolo dell'altra:
    ora con l'azienda del grafico, se chi guarda ci lavora; altrimenti non si ricalcolano.
  - **Chat limitate a un'app:** Ada trovava i documenti ma non poteva leggerli.
  - **Azioni su molti record:** il controllo «il record è cambiato dopo la proposta» guardava solo i primi 10.
    Le proposte di massa ancora da confermare al momento dell'aggiornamento vanno rifatte.
  - **Link tra parentesi angolari** (`<https://…>`) uscivano rotti; **pagine web dentro un modulo** (molti siti
    istituzionali) non si leggevano.
  - **«Chiedi ad Ada»** apriva le chat fuori da ogni area: ora nell'area corrente, come la voce.

- **Assistente: i ricordi** — AI 1.66.0 (nessuna migrazione).
  - **A voce i ricordi si confermano dicendo sì.** La pagina vocale non ha il bottone delle proposte: «ricordati
    che…» preparava una proposta che restava lì. Ora Ada ripete il testo esatto e chiede conferma; il «sì» (o il «no»)
    detto subito dopo lo salva o lo annulla. Lo decide il codice dalle parole dell'utente, e vale solo per i ricordi:
    creare o modificare record a voce si conferma nella chat, dove si vede che cosa cambia, e ora Ada lo dice invece di
    lasciar credere che sia fatto.
  - **Correggere e togliere un ricordo.** Due strumenti nuovi, `correggi_ricordo` e `dimentica_ricordo`, sempre con
    conferma: prima Ada sapeva solo aggiungere, e restavano insieme «applica lo sconto» e «non applicare più lo
    sconto». Lo stesso ricordo non si salva più due volte. Nel contesto ogni ricordo ha numero e data; quando l'elenco
    cambia (anche dalla pagina Memoria) Ada sa che sostituisce quello di prima.
  - **Chat riservate.** Lì Ada non salva né corregge ricordi: un ricordo va nel contesto di tutte le chat dopo, anche
    di quelle a cui risponde un modello cloud.
  - **«Me lo ricorderò».** Se Ada lo promette senza aver proposto il ricordo viene richiamata una volta a farlo (o a
    non prometterlo); il prompt dice come usare la memoria.

- **Attività pianificate senza web di default** — AI 1.65.0 (migrazione `ai.0045`: campo nuovo).
  - Nuova casella «può cercare sul web» nell'attività, **spenta di default, anche su quelle esistenti**: un'attività
    gira senza che nessuno la guardi e non deve uscire sul web da sola (una pagina letta può dirle che cosa fare). Chi
    la vuole (notizie del settore, prezzi pubblici) la accende nell'attività; vale solo se la ricerca sul web è accesa
    per l'azienda. Quando Ada prepara un'attività dalla chat la accende solo se le istruzioni lo chiedono, e la
    proposta da confermare dice «Ricerca sul web: sì/no».
  - **Da controllare dopo l'aggiornamento:** le attività che leggevano notizie o pagine web vanno riaccese a mano.

- **Assistente: le chat lunghe e le attività pianificate** — AI 1.64.0 (nessuna migrazione).
  - **Il riassunto delle chat lunghe funziona con la protezione dei dati personali.** Il servizio riceveva la
    trascrizione intera in una chiamata sola e dopo 30 secondi rinunciava: nessun riassunto è mai riuscito, la chat
    continuava a crescere e a costare, e si riprovava a ogni messaggio. Ora i testi lunghi vanno al servizio a pezzi,
    quattro alla volta (vale per ogni testo, anche un documento lungo incollato in chat). Dopo un tentativo fallito si
    aspetta un quarto d'ora prima di riprovare.
  - **Il riassunto si fa dopo la risposta**, per i messaggi successivi: prima si faceva all'inizio e chi aveva scritto
    aspettava. Gli ultimi due scambi restano interi. A chi riassume si chiede di conservare anche istruzioni e preferenze
    dette in chat, decisioni, allegati e documenti (con il numero per rileggerli); i risultati lunghi arrivano fino a
    8.000 caratteri, con il segno del taglio. Al modello si dice che è una sintesi e che cifre e dettagli vanno riletti.
    Sotto le risposte che lavorano su un riassunto compare «Dalla sintesi della chat». Una chat cresciuta molto (i
    riassunti non riuscivano) si riassume a rate, un turno dopo l'altro, senza perdere l'inizio. Il riassunto non tocca
    la mappa dei segnaposto della chat e non vale per il turno già partito; se intanto l'utente rigenera da un messaggio
    precedente, non si salva.
  - **Soglia secondo il modello.** Il riassunto scatta a 150.000 caratteri o a metà della finestra del modello che ha
    risposto, se è più piccola (i modelli locali da 32.000 token perdevano l'inizio della chat ben prima).
  - **Attività pianificate da capo a ogni esecuzione.** Lavoravano sempre nella stessa chat e il modello rileggeva
    tutte le esecuzioni precedenti (nella demo da 15.000 a 199.000 token in undici giorni). Ora ogni esecuzione riparte
    da zero; nella chat dell'attività si vedono ancora tutte.

## 2026-11-28

- **Assistente: controlli a fine risposta** — AI 1.63.0 (nessuna migrazione; `collectstatic` per `parla.js`).
  - **Cifre senza letture, anche in chat.** Se la risposta dà numeri e nel turno non è riuscita nessuna lettura di dati,
    Ada viene richiamata una volta a leggerli (o a dire che non lo sa, o che è conoscenza generale), come già a voce e
    nelle attività pianificate. Una chiamata finita in errore non conta più come lettura. In chat scritta contano solo
    gli importi e i numeri da 10 in su: orari, date, anni e numeri piccoli non fanno scattare il richiamo. Costa una
    chiamata in più solo in quei casi.
  - **Etichette oneste.** Il chip delle fonti non è più verde e si chiama «N fonti lette»: il controllo guarda solo che
    i numeri compaiano nei dati letti, non che siano usati bene. I numeri non trovati sono in un'etichetta gialla che si
    apre e li mostra (prima solo passando col mouse, su telefono mai); «nessun dato letto» è gialla anche lei. A voce
    non compare più «Verificata»: solo le fonti, o l'avviso.
  - **Totali e classifiche da record letti uno per uno.** Se Ada legge tre o più record della stessa vista uno alla
    volta, senza nessuna lettura che aggrega, e poi dà totali o una classifica, viene richiamata una volta a calcolarli
    con uno strumento che aggrega; se insiste, un'etichetta lo dice (a voce e nelle pianificate lo dice il testo).
  - **Attività pianificate.** Valgono come lette solo le letture dell'esecuzione stessa, non quelle dei giorni prima
    (la chat è la stessa). Se restano numeri da controllare, l'email e il messaggio in Discuss cominciano con una riga
    «⚠ Da controllare» che li elenca.
  - **Link.** I link interni scritti da Ada che non vengono dagli strumenti si controllano: se la pagina non esiste, il
    record non c'è o non è visibile, o la lista non ha quel filtro (o quel valore), il link resta testo. Un link scritto
    con lo spazio, «[testo]( /url)», ora si vede come link.

- **Assistente: numeri e agenda giusti alla fonte** — AI 1.62.2, Kernel 1.17.6, Calendario 1.2.1, To-do
  1.3.4 (nessuna migrazione).
  - **A voce le misure.** «Parla con Ada» non aveva lo strumento delle misure: per fatturato, ordinato o incassi
    sommava i documenti a mano, bozze comprese, e dava un numero diverso da quello della chat. Ora usa le stesse misure.
  - **L'agenda è di chi chiede.** «Che appuntamenti ho?» elencava tutti gli appuntamenti che l'utente vede, anche quelli
    dei colleghi. Ora di default solo i suoi (organizzatore o partecipante), come la misura «appuntamenti»; il
    calendario di tutti si ha chiedendolo, e ogni appuntamento dice di chi è. Vale anche per il saluto di «Parla con
    Ada». Il conteggio è su tutto il periodo, anche oltre i 200 appuntamenti elencati.
  - **Classifiche con più di 100 gruppi.** Tabelle e grafici (di Ada e di Analisi) tenevano i primi 100 gruppi in
    ordine di nome e solo dopo sceglievano i più grandi: il cliente o il prodotto più grande poteva mancare, e per
    giorno restavano i giorni più vecchi. Ora si leggono tutti i gruppi e si taglia dopo; per data restano i periodi più
    recenti. Quando un elenco di gruppi viene tagliato la nota dice che cosa è rimasto.
  - **Quantità.** Una quantità 7 arrivava al modello come «7.000» (si legge settemila): ora senza gli zeri in coda.
  - **«Che attività ho da fare?»** rispondeva con gli appuntamenti: la vista delle attività ora si presenta ad Ada e lo
    strumento dell'agenda dice che cosa non è.

- **Assistente: quattro strade da cui i dati potevano uscire** — AI 1.62.1 (migrazione `ai.0044`: l'URL dei provider,
  la colonna non cambia), Discuss 1.13.4.
  - **Dati personali tra fornitori.** Con la protezione dei dati personali accesa, una chat cominciata con Claude e
    continuata da un altro fornitore (riserva della catena, modello scelto a mano, chat ripresa a voce) gli mandava in
    chiaro le risposte di prima. Ora la richiesta si prepara per il fornitore di ogni modello.
  - **Ricerca sul web.** Un indirizzo scritto dal modello nella query di `cerca_web` risultava «comparso nei risultati»
    e `leggi_pagina` lo apriva: un testo ostile letto da Ada bastava a far uscire dei dati. Ora contano gli indirizzi
    interi dei risultati e delle pagine lette, non quelli che il modello aveva scritto nella ricerca; il risultato non
    ripete più la query. Cambia una cosa: si apre solo l'indirizzo esatto (prima andava bene anche un suo pezzo, per
    esempio la pagina iniziale del sito trovato).
  - **Comunicazioni.** I messaggi scritti da Ada (risultato di un'attività pianificata, messaggio preparato con
    «scrivi a…», sintesi di una riunione) non fanno più scaricare al server l'anteprima dei loro link. Per i messaggi
    scritti dalle persone non cambia nulla.
  - **Provider «locale».** La casella la vede e la decide solo il Global Admin, non vale per Anthropic, OpenAI, Gemini
    e Mistral, e chiede un indirizzo della rete interna che risponda. A un provider locale i dati personali vanno senza
    mascheramento e le chat riservate lo accettano: una spunta sbagliata annullava tutte e due le protezioni.
    **Da controllare dopo l'aggiornamento:** nella pagina dei provider, che «locale» sia spuntato solo sui modelli che
    girano sui vostri server (quelli già salvati non vengono toccati).
  - L'URL di un provider accetta i nomi dei container (`http://ollama:11434/v1`): prima la pagina li rifiutava e
    quei provider non si potevano più modificare.

## 2026-11-27

- **Ricerca in Preferiti e Aree di lavoro** — AI 1.62.0 (nessuna migrazione).
  - Nella colonna di sinistra della chat, come la Cronologia, anche **Preferiti** e **Aree di lavoro** hanno un campo
    di ricerca in cima. Filtra subito, nella pagina: nei Preferiti per titolo, area, azienda e chi ha condiviso; nelle
    Aree per nome, anche nelle altre aziende. Accenti e maiuscole non contano; con più parole servono tutte.
  - I gruppi senza risultati spariscono, quelli con risultati si aprono e ne dicono il numero; svuotato il campo torna
    tutto com'era. Il campo c'è solo se c'è qualcosa da cercare (nelle Aree da due in su: quella personale c'è sempre).
  - Non cerca dentro le aree (chat di altri membri, documenti, file): il testo delle proprie chat si cerca dalla
    Cronologia.

- **`modulo controlla` e le azioni con `post_con_accesso`** (richiesta 18 di Zen Park) — Kernel 1.17.5 (nessuna
  migrazione).
  - Le viste con `@post_con_accesso` contano come protette: niente più avviso «risponde anche a chi non ha fatto
    l'accesso» sulle azioni che seguono la guida (nei moduli del repository erano 40 avvisi falsi).
  - Le viste collegate in `urls.py` si riconoscono per file e nome: due viste con lo stesso nome in file diversi
    (es. `scansiona.anteprima` e `template.anteprima`) si controllano entrambe; prima una delle due restava fuori.

- **Backup automatici che si cancellavano da soli** — Kernel 1.17.3 (nessuna migrazione).
  - La rotazione (`BACKUP_CONSERVA`) ordinava per nome tutti i file di `backup/`: le copie fatte a mano («db-…»)
    finivano dopo quelle automatiche («2026-…»), e con dieci copie a mano nella cartella il backup di `modulo
    installa`/`aggiorna`/`disinstalla` veniva cancellato appena creato. Oltre il limite cancellava anche le copie a mano.
  - Ora si ruotano solo i backup automatici (nome `<AAAA-MM-GG-HHMMSS>-<motivo>.sqlite3` o `.dump`); gli altri file
    della cartella restano finché non li toglie qualcuno.
  - Da controllare dopo l'aggiornamento: in `backup/` ci sono i backup automatici recenti? Se mancano, il primo
    `modulo aggiorna` ne crea uno e da lì restano.

- **Costi della voce cloud** — AI 1.61.0 (migrazione `ai.0043`: prezzo e piano del fornitore sul servizio vocale),
  Rivendita 1.6.0 (migrazione `rivendita.0007`: quota della voce su piano e istanza, voce nei consumi).
  - Nella scheda di un servizio vocale il Global Admin imposta il **prezzo** (dollari per milione di caratteri letti, o
    per minuto trascritto): da lì ogni chiamata entra nei Consumi e nel tetto di spesa mensile dell'azienda. Senza
    prezzo non cambia nulla.
  - La **quota della voce** (dollari al mese) si imposta sul portale, nel piano o nell'istanza, e arriva con la licenza
    (per le licenze fatte a mano: `ai_licenza --quota-voce`). Oltre la quota la voce continua; il di più compare nella
    pagina della licenza e, sul portale, nella colonna «voce oltre la quota, da fatturare».
  - Avvisi: in chat e in «Parla con Ada» dall'80% della quota; email agli amministratori dell'assistente all'80% e
    al superamento; email al Global Admin quando il mese si avvicina a ciò che il piano del fornitore comprende.
  - Le istanze di prima continuano a riferire i consumi come prima: il portale legge la voce solo se c'è.
  - Dettagli in `docs/voce.md`.

- **Revisione dell'assistente, seconda parte** — AI 1.60.2, Kernel 1.17.1, Discuss 1.13.3, GitHub 1.0.1, Chiedi ad
  Ada 1.0.2 (nessuna migrazione).
  - **Da fare prima di aggiornare un'istanza non in debug**: il container web non parte più se `SECRET_KEY` non è
    impostata (resterebbe quella di sviluppo, nota a tutti). Mettila nel file `.env`; con `DEBUG=True` non cambia nulla.
  - **Content-Security-Policy in sola segnalazione**: ogni pagina dice al browser che cosa segnalare, senza bloccare
    nulla. Le segnalazioni arrivano nel log `sicurezza.csp` (una riga all'ora per violazione diversa): servono a
    vedere che cosa romperebbe una politica vera. Si spegne con `CSP_SOLO_SEGNALAZIONE=False`.
  - **Ricerca nei documenti**: i campi nascosti ad almeno un ruolo non entrano più nell'indice (spariscono al giro
    programmato successivo) e la ricerca rispetta dipartimenti e app di altre aziende. «Riassumi» e «Scrivi con Ada»
    non riportano i campi nascosti a chi chiede.
  - **Citazioni**: il clic su una citazione nel testo della risposta apre la fonte nel pannello accanto alla chat.
  - **Chiedi ad Ada**: la ricerca sul web è spenta; si accende per azienda da Impostazioni → Chiedi ad Ada.
  - **Spesa**: il tetto mensile si ricontrolla a ogni passo del turno; il costo degli esperti conta nella risposta
    che li chiama; i riassunti dei documenti e la voce rispettano licenza e tetto. La voce ha un limite di 200
    richieste ogni dieci minuti per persona.
  - **Scheda di conferma**: argomenti dei sistemi esterni e messaggi di Discuss per intero.
  - **Fai dimenticare ad Ada**: diventano una nota anche le risposte venute dopo nella stessa chat.
  - **Dati personali**: i nomi utente con punti o cifre si mascherano; gli argomenti delle chiamate passate passano
    dal servizio di protezione come il resto del testo.
  - GitHub: «Rigenera il segreto» chiede la spunta e non è più tra i bottoni dell'assistente. Discuss: leggere una
    conversazione con Ada non la crea.

- **Revisione di Chat e «Parla con Ada»: correzioni e sicurezza** — AI 1.60.2, Kernel 1.17.1, insieme alla seconda parte (nessuna migrazione).
  Cambi di comportamento da conoscere:
  - **Pagine web**: Ada apre solo gli indirizzi scritti dall'utente nel messaggio o tornati da `cerca_web` e
    `leggi_pagina`. Un indirizzo letto in un record o in un documento va incollato nel messaggio. Un esperto
    (`chiedi_esperto`) ha il web solo se l'utente l'ha acceso per quel messaggio.
  - **Campi di tabelle collegate** (`cliente__citta` in filtri, raggruppamenti, ordinamenti, pivot, KPI): servono il
    permesso di vedere la tabella collegata e il campo non nascosto al ruolo lì; il nome del record collegato
    (`cliente__nome`, `ordine__numero`) resta sempre. Di un utente collegato si usano solo nome, cognome e nome utente.
    Vale per Ada, per Analisi e per la pivot.
  - **Dipartimenti**: le viste di un'app fuori dai dipartimenti di chi chiede non sono più lette da Ada né dalle
    interrogazioni per vista, come già per pagine e API.
  - **Attività pianificate**: si sospendono (con l'email al proprietario) se il proprietario non ha più accesso
    all'azienda dell'attività o non può più usare l'assistente. Girano fuori dalla transazione del worker.
  - **Grafici e tabelle salvati**: non si ricalcolano per chi ha perso l'accesso all'azienda in cui li ha chiesti
    (resta l'istantanea).
  - **Provider**: cambiando il server dell'URL dell'API la chiave salvata va riscritta (o tolta); se il provider ha
    chiavi delle aziende il server lo cambia solo il Global Admin.
  - **Voce**: in una chat riservata anche la trascrizione di chi parla resta sul servizio locale; senza servizio
    locale la dettatura lì non funziona.
  - **Fai dimenticare ad Ada**: un documento dimenticato non si legge più nemmeno con `leggi_documento`, e le note
    del suo chatter non tornano nell'indice.
  - **Licenza, utenti al mese**: il limite ora scatta davvero (prima chi scriveva per la prima volta risultava già
    contato): con una licenza a N utenti, l'utente N+1 del mese riceve «Raggiunto il numero di utenti della licenza».
    Con la licenza di sviluppo o con 0 utenti non cambia nulla.
  - **Consumi**: la ricerca non guarda più dentro il testo delle risposte. **Aree di lavoro**: non si condividono
    con gli utenti esterni. **CSV di grafici e tabelle**: i testi che cominciano con `=`, `+`, `-`, `@` escono con un
    apostrofo davanti (non sono formule).
- **Azioni solo POST e sessione scaduta** (Kernel, nessuna migrazione). A sessione scaduta un clic su un'azione solo POST
  (cambio azienda, allegati, chatter, token, apertura app…) portava al login con quell'azione come destinazione, e dopo
  l'accesso rispondeva 405. Ora si torna alla pagina di partenza (con HTMX è la pagina intera ad andare al login), e il
  login non porta mai a un'azione solo POST: vecchi link e segnalibri finiscono alla Home. Le azioni usano il
  decoratore `post_con_accesso` di `core.decoratori`; i moduli con un'azione solo POST lo adottano al posto di
  `@require_POST` + `@login_required`. Un GET con accesso ma senza permesso su queste azioni ora risponde 405 invece di 403.

## 2026-11-26

- **Pagine dei moduli apribili senza rete** — Kernel 1.17.0 (nessuna migrazione).
  - Un modulo dichiara dal `ready()` una pagina da tenere apribile senza rete, con i suoi file:
    `hooks.pagina_senza_rete("iem:scansiona", statici=["iem/scansiona.js"])`. Il service worker dell'app installata ne
    tiene l'ultima copia sul dispositivo di chi l'ha aperta almeno una volta con la rete e la mostra quando la rete
    manca, al posto di «Sei offline». Le altre pagine restano com'erano: sempre dal server.
  - L'app installata parte da `/tasca/?da=app` e le scorciatoie da `/tasca/?apri=…`: se con la rete hanno portato a una
    di queste pagine, senza rete portano alla sua copia (il service worker ricorda dove un indirizzo ha portato l'ultima
    volta; se poi porta altrove lo dimentica). In ogni caso «Sei offline» elenca le pagine salvate sul dispositivo.
  - Con il segnale debole la copia si mostra dopo quattro secondi di attesa; la risposta del server, se arriva dopo,
    aggiorna la copia per la volta successiva. Senza una copia si aspetta la rete, come prima.
  - La copia ha il token CSRF di quando è stata salvata: tornata la rete, prima di inviare la pagina lo rilegge (un
    `fetch` di se stessa e `<meta name="csrf-token">`). Le copie si cancellano passando dal login o dal logout.
  - L'invio ad app chiusa (Background Sync) non c'è: esiste solo su Chrome per Android. Ciò che resta in coda parte
    alla riapertura della pagina, come oggi.
  - Come per le scorciatoie, il tema riceve l'elenco da `THEME["senza_rete"]`: un'istanza con un `settings.py` proprio
    deve aggiungere quella voce. Provato con un simulatore (`theme/tests/sw_simulato.js`, gira con i test dove c'è
    Node), non su un telefono: va verificato sul campo.

- **Voci dei moduli nella pagina «In tasca»** — Kernel 1.16.0 (nessuna migrazione).
  - Un modulo aggiunge la sua voce dal `ready()`: `hooks.voce_tasca("Scansiona documento", "iem:scansiona",
    icona="search", permission="iem.add_documento", sotto="DDT e fatture", scorciatoia=True)`. Compare per prima, per
    chi ha il permesso, con l'app accesa, attiva per l'azienda corrente e tra quelle dei suoi dipartimenti. `conta` è una
    funzione che riceve la richiesta e dà il numero del bollino.
  - Con `scorciatoia=True` la voce va anche tra le scorciatoie dell'icona dell'app installata, prima di quelle del
    kernel (il telefono ne mostra tre o quattro): si apre da `/tasca/?apri=<nome URL>`, con gli stessi controlli. Le
    scorciatoie le legge il telefono quando installa o aggiorna l'app: su un'app già installata possono arrivare dopo.
  - Il tema non conosce il kernel: la funzione che dà le scorciatoie dei moduli gli arriva da `THEME["scorciatoie"]`
    (`core.registry.hooks.scorciatoie_tasca`). Un'istanza con un `settings.py` proprio deve aggiungere quella voce,
    altrimenti le scorciatoie dei moduli non compaiono (le voci in «In tasca» sì).

- **Il token CSRF per gli script sta nella pagina** — Kernel 1.15.1, AI 1.60.1 (nessuna migrazione).
  - Su un'istanza con un nome suo per il cookie CSRF (quelle della flotta: `adabox_<slug>_csrf`) attivare le notifiche
    push rispondeva 403, e così «Scrivi con Ada» nelle pagine senza un form: i due script leggevano il cookie
    `csrftoken` scritto fisso. Ora leggono `<meta name="csrf-token">`, che il tema mette nel `<head>` di ogni pagina
    per chi è dentro.
  - Per i moduli: negli script il token si prende da lì (`docs/guida-moduli.md`, regola 8).
  - Per i temi: il `<meta>` è in `theme/partials/_csrf.html`, incluso nel `<head>` accanto a `_tema.html`. Un tema che
    sostituisce `_tema.html` non deve fare nulla; uno che sostituisce `base.html` o `base_pubblica.html` deve riportare
    quell'inclusione, altrimenti gli script restano senza token (non leggono più il cookie) e ripiegano sul campo
    `csrfmiddlewaretoken` della pagina, se c'è.
- **Prima pagina per ruolo e per persona** — Kernel 1.15.0 (migrazione `core.0045`: prima pagina su ruolo e profilo).
  - Nel ruolo (Utenti → Ruoli) e nella scheda di una persona chi amministra sceglie la **prima pagina**: la Dashboard,
    «In tasca» o una voce di menu di un'app. È dove si arriva dopo l'accesso; la scelta sulla persona vince su quella
    del ruolo. Senza scelta resta la prima voce della barra in alto, come prima.
  - L'app installata sul telefono (`/tasca/?da=app`) apre la stessa pagina, a meno che la persona nel suo profilo abbia
    scelto «Parla con Ada» o «Chat con Ada»: la scelta personale resta. Se quella pagina non la può più aprire (Ada
    spenta, permesso tolto) vale la prima pagina del ruolo.
  - Una prima pagina che la persona non può aprire (permesso mancante, app spenta o di un'altra azienda, fuori dai suoi
    dipartimenti) si ignora.

- **App delle altre aziende nella barra in alto** (Kernel, nessuna migrazione).
  - Chi lavora in più aziende trova in fondo alla barra, prima di «Altre», le app che avrebbe in barra nelle altre sue
    aziende e non in quella corrente (es. le app riservate a un'azienda), con il nome dell'azienda di arrivo in piccolo.
    Un clic rende corrente quell'azienda e apre l'app, con il messaggio «Azienda corrente: …»; il cambio resta un POST.
    Aperte in una nuova scheda (o senza script) rispondono la pagina «Passa a …» di sempre. Sul telefono stanno nel
    menu e la ricerca le trova; Invio sulla prima trovata fa lo stesso clic. Le app nascoste dalla scelta della barra e
    le schede della Dashboard non compaiono. Chi ha una sola azienda vede l'header di prima.
  - **Un tema con un suo `_header.html`** include `theme/partials/_altre_aziende.html` (in fondo alle voci) e
    `theme/partials/_cambia_azienda.html` (una volta): senza, le voci non ci sono. Il meccanismo del cambio
    (`data-cambia-azienda="<pk>"` su un link, `theme/cambia_azienda.js`) vale per ogni pagina: `docs/guida-moduli.md`.
  - Dopo l'aggiornamento: `collectstatic` (script nuovo `theme/cambia_azienda.js`).
- **Chat: le aree di lavoro di tutte le aziende, con il cambio di azienda** — AI 1.60.0, Chiedi ad Ada 1.0.1 (nessuna
  migrazione).
  - Chi lavora in più aziende trova nella colonna «Aree di lavoro» le aree di tutte le sue aziende in cui c'è la Chat,
    raggruppate per azienda: prima la corrente (aperta), poi le altre per nome (chiuse), con l'area personale o, dove
    non ha ancora scritto, «Nuova chat». Un clic su un'area di un'altra azienda rende corrente quell'azienda e apre
    l'area. Un'area resta della sua azienda.
  - Con la Chat riservata ad alcune aziende (Moduli → aziende), le altre non compaiono e non si propone di passarci:
    le loro chat restano in Cronologia con il nome dell'azienda, ma non si aprono.
  - Lo stesso clic vale per le chat di un'altra azienda in Cronologia, nella ricerca e nei Preferiti (chat e documenti),
    che mostrano in piccolo il nome dell'azienda di ogni chat; il nome dell'azienda compare anche accanto al nome
    dell'area, nella pagina dell'area e sopra la casella.
  - **Correzione**: una chat (o un'area) di un'altra azienda aperta da un link, un segnalibro o una notifica non si apre
    più con l'azienda corrente sbagliata: risponde «Questa chat è dell'azienda X» con il bottone «Passa a X». Scrivere,
    rigenerare, modificare un messaggio, spostare la chat, parlare con Ada (anche con «sì, riprendiamo») o chiedere ad
    Ada dalla finestra «Chiedi ad Ada» in una chat di un'altra azienda (per esempio da una scheda rimasta aperta dopo
    un cambio) è rifiutato con «Questa chat è dell'azienda X: passa a X per continuare», invece di far rispondere Ada
    con i dati dell'altra azienda. Le chat vecchie senza area restano come prima. Chi ha una sola azienda non vede
    differenze.
  - Dopo l'aggiornamento: `collectstatic` (`ai/chat.css` cambiato).
- **Aziende dei nuovi utenti** — Kernel (senza migrazioni, versione invariata).
  - Con più di un'azienda attiva il modulo «Nuovo utente» parte senza aziende spuntate e senza sceglierne almeno una non
    salva («Scegli almeno un'azienda.»). Con una sola azienda attiva resta com'era: spuntata, nessun obbligo.
  - Nuova impostazione `AZIENDE_NUOVI_UTENTI` (`tutte`, default, o `nessuna`) per gli utenti creati fuori dal modulo
    (admin, API, codice): con `nessuna` e più aziende attive non hanno aziende finché qualcuno non le assegna; i
    superutenti le hanno sempre tutte.
- **«Le mie previsioni»** — Previsioni 1.1.0 (migrazione `previsioni.0006`).
  - Nella pagina Previsioni, dopo Vendite e Magazzino, c'è l'elenco delle previsioni che hai fatto: quelle chieste ad Ada
    in chat e quelle di Analisi, dalla più recente, con titolo, origine, argomento (l'app da cui viene la serie), tipo
    (andamento o classifica), data ed etichetta. Ogni fonte c'è solo se Assistente AI o Analisi sono accesi per
    l'azienda; le previsioni di Analisi non hanno un'azienda, quindi si vedono in tutte le aziende dell'utente.
  - Cerca (titolo, etichetta, argomento) e filtri per argomento, tipo, origine ed etichetta; «Rinomina» cambia il
    titolo anche in chat e in Analisi; «Etichetta» è un nome libero scelto dall'utente per ritrovarle.
  - Nuova tabella delle etichette, senza chiavi verso Assistente AI e Analisi.
- **Previsioni a schede** — Previsioni 1.1.1: la pagina ha una scheda per sezione (Vendite, Magazzino, Le mie previsioni) al
  posto di un'unica pagina lunga; «Aggiorna» torna alla stessa scheda e la nota sul bottone «Nuova previsione» compare solo
  quando il bottone manca.

## 2026-11-25

- **Modulo Previsioni, in licenza** — Previsioni 1.0.0 (migrazioni `previsioni.0001`-`0005`), AI 1.59.0, Analisi 1.16.0,
  Kernel 1.14.1 (AI, Analisi e Kernel senza migrazioni).
  - Il motore di previsione passa da `addons/ai/specialisti.py` al modulo `previsioni` (nessuna dipendenza). Si
    prevede solo con il modulo installato, acceso, in licenza (e, se è riservato ad alcune aziende, per quelle) e con
    l'URL del servizio configurato.
  - **Chi usava le previsioni attraverso l'assistente le perde finché non ha il modulo**: lo strumento «previsione»
    di Ada ora è del modulo, e i grafici di Analisi di tipo Previsione già salvati mostrano «Serve il modulo
    Previsioni.».
  - L'URL del servizio passa da `ai.url_forecast` a `previsioni.url_servizio`: la migrazione `previsioni.0002` lo copia
    da sola (se quello del modulo è vuoto). Si cambia in Impostazioni, sezione Previsioni. La chiave API facoltativa,
    conservata cifrata, si imposta nella pagina «Servizio di previsione» (menu del profilo), che apre solo il Global
    Admin.
  - Ada: lo strumento «previsione» ha «raggruppa per» e «primi N» (tabella dei primi N gruppi, in una sola chiamata al
    servizio). Anche in Analisi il tipo Previsione ha «Raggruppa per» e «Primi» e si vede come tabella.
  - Magazzino: ogni notte alle 02:00 (pianificazione «Previsioni della notte») e con «Aggiorna» (lavoro in background)
    si calcola, per articolo e magazzino, la data di esaurimento con la fascia 10-90 %, la data di riordino dalle
    soglie che già ci sono (scorta del magazzino, poi la regola di riordino di Acquisti, poi la scorta minima del
    prodotto) e la quantità suggerita. Si vedono nella vista «Articoli in esaurimento» e in un riquadro nella scheda
    del prodotto, con il permesso delle previsioni e quello delle giacenze di Magazzino (`magazzino.view_movimento`).
    Se il calcolo non riesce restano le ultime previsioni, con «Previsioni non aggiornate dal …» (o «Previsioni non
    calcolate» se non ce ne sono ancora) e il motivo.
  - Vendite: previsioni pronte (ricavi per mese, dalle fatture con Fatturazione, altrimenti dagli ordini confermati;
    primi 10 prodotti, nell'unità del prodotto; primi 10 clienti), salvate ogni notte. Chi ha regole di riga, campi
    nascosti o filtri di riga dei moduli le vede calcolate al momento con i propri permessi.
  - Tempi del servizio: le chiamate fatte mentre una pagina aspetta (calcolo al momento delle previsioni pronte, riga
    del prodotto, Analisi, Ada) si fermano dopo 25 secondi, sotto i 60 dopo cui gunicorn chiude il worker; quelle dei
    lavori in background (la notte, «Aggiorna») aspettano fino a 120 secondi. Un calcolo al momento non riuscito si
    riprova dopo un minuto.
  - La pagina «Previsioni» (una sezione per app) e i widget della dashboard. Accanto a ogni previsione (pagina,
    scheda del prodotto, Analisi, chat) c'è l'indicazione «modello … · licenza Modified MIT di Mistral AI».
  - `core.misure.storia(..., scelti=None)` accetta l'elenco dei gruppi da prevedere (correzione del Kernel).
  - **Licenza dei pesi di Timestral**: sono sotto «Modified MIT License» di Mistral AI. L'uso commerciale è ammesso
    tenendo l'avviso «2026 - Mistral AI» e il testo della licenza in ogni copia, ma non per aziende (o gruppi) oltre
    20 milioni di dollari di ricavi al mese, a cui serve una licenza commerciale di Mistral. Da fare: mettere il file
    LICENSE accanto ai pesi nel servizio di previsione (il repository non ne distribuisce: `deploy/` contiene solo un
    esempio di rete verso il servizio).
  - Dopo l'aggiornamento: `modulo installa previsioni` (con la licenza che lo comprende), poi `collectstatic`, quindi
    impostare l'URL del servizio se non è stato copiato. Un'istanza senza licenza del modulo non ha più le previsioni.

## 2026-11-24

- **Cercare tra le applicazioni** (nessuna migrazione).
  - In cima alla pagina Applicazioni una ricerca per parole (nome, categoria, descrizione, funzioni; con più parole
    servono tutte) e i filtri per stato (Attive, Non attive, Da acquistare) e per categoria, su tutte le sezioni.
    Prima si cercava solo tra le app da acquistare. I filtri restano nell'indirizzo della pagina.

- **«Le mie dashboard»** — Analisi 1.15.0 (nessuna migrazione).
  - Le pagine che una persona crea non sono più una scheda ciascuna (fino a sei, poi in «Altre schede»): stanno tutte
    nel menu a tendina «Le mie dashboard», subito dopo Dashboard e Statistiche, nel loro ordine. Quelle condivise da
    altri hanno una sezione loro, «Condivise con te», con il nome di chi le ha condivise. Aperta una di queste pagine,
    la voce del menu è evidenziata. In «Altre schede» restano le app.

- **Pagine trovate per nome, e i loro link in chat** — Kernel 1.17.2, AI 1.61.1, Analisi 1.16.1 (nessuna migrazione).
  - «Cerca ovunque» nell'intestazione trova le pagine: «Grafici» porta a Nuovo grafico e ai grafici salvati,
    «Statistiche» a Statistiche (prima quelle parole si scartavano e non usciva nulla). Le pagine del kernel che non
    sono voci di menu (Dashboard, Applicazioni, Impostazioni, Utenti e ruoli, Profilo…) si trovano anche per parole
    chiave («permessi», «password»), con i permessi di chi cerca.
  - Ada ha lo strumento `cerca_pagine` (la stessa ricerca, con i link): alla domanda «c'è una pagina statistiche?»
    risponde con il link vero, invece di inventarlo.
  - Con la protezione dei dati attiva Ada scriveva link che non si aprivano (`[Direzione]([URL_2])`,
    `[Analisi]([URL_ANALISI])`), inventando segnaposto al posto degli indirizzi: le istruzioni non la invitano più a
    farlo, e un link verso qualcosa tra quadre che non è un segnaposto vero resta testo.

- **Il nome del prodotto senza la versione** (nessuna migrazione).
  - Il nome predefinito è «Adabox», non più «Adabox v3»: nell'intestazione, con la barra piena di voci, «v3» andava a
    capo. La versione sta in piccolo nel piè di pagina e nella pagina di accesso (`THEME_VERSION`, predefinita «v3»,
    al posto di «0.1.0»). Cambia anche il nome in email, PDF, inviti di calendario e nell'app installata; chi vuole
    il nome di prima imposta `THEME_BRAND="Adabox v3"`. Le istanze con un loro `THEME_BRAND` non cambiano.
  - Nell'intestazione il nome non va più a capo né si stringe (un nome molto lungo si tronca con i puntini): con la
    barra piena si stringe prima la ricerca, poi si tronca il nome della persona. Un tema con un suo `_header.html`
    mette la classe `ui-logo-nome` sul nome per avere il troncamento.

## 2026-11-23

- **App di una sola azienda: chiuse anche le altre strade** — Kernel 1.17.4, AI 1.61.2 (nessuna migrazione).
  - Le **API** rispettano le app riservate: con un token, o con `X-Azienda` su un'altra azienda, un'app riservata
    risponde 403 in JSON (prima la chiamata passava); `/api/v1/me/` elenca solo le app dell'azienda della chiamata.
  - **Ada** non ha più gli strumenti delle app riservate ad altre aziende, e il worker (pianificazioni, turni di Ada)
    applica l'azienda della richiesta anche a `modules.app_visibili(user)`.
  - Nella scheda, un'app che serve ad altre app aperte alle altre aziende (es. Contatti per Vendite) **non si
    riserva**: il messaggio dice quali app la usano, da riservare prima. «Solo per queste aziende» senza spunte non
    salva più «per tutte» in silenzio.
  - Le aziende disattivate non contano: un'app riservata solo a quelle torna per tutte invece di sparire.

- **App di una sola azienda** — Kernel 1.14.0 (migrazione `core.0044`: aziende di un modulo).
  - Nella scheda di un'app, sezione **Aziende** (con almeno due aziende attive): «per tutte», come prima, o «solo per
    queste». Con un'altra azienda corrente l'app sparisce da barra, launcher, ricerca e viste di Ada, e le sue pagine
    propongono di passare all'azienda giusta (anche ai superuser).
  - Chi chiama `modules.app_visibili(user)` senza azienda prende quella corrente, che il middleware dell'azienda mette
    sull'utente; fuori da una richiesta (worker) non si limita nulla.

- **Discuss e Flotta dichiarano Contatti tra le dipendenze** — Discuss 1.13.2, Flotta 1.0.1 (nessuna migrazione).
  - Hanno un collegamento a `contatti.Contatto` (domande dal portale, fornitore del contratto del veicolo): su
    un'istanza senza Contatti l'avvio cadeva. Ora aggiornarli installa prima Contatti, se manca (e se la licenza lo
    comprende).

- **Tema per azienda** — Kernel 1.13.0 (migrazioni `theme.0003`: nome del prodotto e template del tema; `core.0043`:
  tema dell'azienda).
  - Nella scheda dell'azienda, sezione **Aspetto**, si sceglie il tema; vuoto, il tema attivo come prima.
  - Nel tema, **Nome del prodotto** (titolo delle pagine, email spedite per conto dell'azienda) e **Template** (il
    pacchetto di un modulo attivo, es. `zenpark.tema`: i suoi template vengono prima degli altri, solo per le aziende
    con quel tema).
  - Le pagine pubbliche (preventivo online, pagamenti, prenotazioni, Helpdesk, pagina del fornitore) usano il tema
    dell'azienda del documento. La favicon segue il tema; icone e nome dell'app installata restano dell'istanza.
  - Le conferme, gli annullamenti e i promemoria delle prenotazioni del Calendario partono dal mittente dell'azienda.
  - Un modulo che porta la sua grafica crea il suo tema dall'hook `post_install` con `theme.tema_del_modulo(...)`
    (template, foglio CSS e logo dai suoi statici); `theme.modulo_del_tema(azienda)` dice di quale modulo sono i
    template del tema di un'azienda.
  - Configurazione dei template: `APP_DIRS` lascia il posto a un elenco di loader, il primo è quello del tema
    (`theme.template_tema.Loader`), con il suo middleware dopo quello dell'azienda corrente. Un'istanza con un
    `settings.py` proprio deve riportare le due modifiche.

- **Estrazioni con output strutturato e viste che ne sostituiscono altre per Ada** — Kernel 1.12.0, AI 1.58.0
  (nessuna migrazione).
  - `ai.gateway.esegui(..., formato={"nome": ..., "schema": {...}})`: la risposta è JSON valido per lo schema
    (`output_config.format` per Anthropic, `response_format` per gli endpoint compatibili OpenAI e Mistral). È il modo
    di estrarre dati da un documento: un `tool_choice` obbligato su Opus e Sonnet 5.5 darebbe errore 400.
  - `ai_al_posto_di = ["vendite.ordini"]` su una `ModelView` che ne estende un'altra: Ada vede solo quella e i link
    aprono le sue pagine. Pagine, ricerca globale e API della vista sostituita non cambiano.

- **Mittente delle email per azienda** — Kernel 1.11.0 (migrazione `core.0042`: due campi dell'azienda).
  - Nella scheda dell'azienda, sezione **Email ai clienti**: nome e indirizzo del mittente. Le email spedite per conto
    dell'azienda partono da lì: i testi dei moduli (`modelli_email`: preventivo e risposte di Vendite, inviti del
    portale, Helpdesk, canoni) e le notifiche del chatter dei suoi record. Vuoti, resta `DEFAULT_FROM_EMAIL`; con il
    solo nome, quel nome sull'indirizzo dell'istanza.
  - Il dominio del nuovo indirizzo va autorizzato sul server di posta (SPF e DKIM), o le email finiscono nello spam.
  - Restano sul mittente dell'istanza le email interne (attività, esportazioni, report, recupero password).
  - `modelli_email.messaggio_da` accetta `from_email=` per un mittente diverso.

- **Librerie dei moduli e gruppo «documenti» nell'immagine** — Kernel 1.10.0 (nessuna migrazione). **Va ricostruita
  l'immagine** (`docker compose build`, o `deploy/Dockerfile.cliente` per i clienti).
  - L'immagine comprende il gruppo «documenti» per la scansione e la lettura di documenti: OpenCV, numpy, PDFium,
    codici a barre (zxing-cpp), `.xls` (xlwt), file Apple Numbers (numbers-parser), Tesseract con l'italiano. Circa
    500 MB in più; con `--build-arg DOCUMENTI=no` resta come prima.
  - Nuova voce del manifest `dipendenze` (`{"python": [...], "sistema": [...]}`): un modulo che chiede librerie assenti
    dall'immagine non si installa e non si aggiorna, con un messaggio che dice che cosa manca. Nessun effetto sui
    moduli che non la usano.

- **Dove si apre l'app installata** — Kernel 1.9.0 (migrazione `core.0041`: campo `apertura_app` del profilo).
  - Nel profilo, **Quando apri l'app**: In tasca (come prima), Parla con Ada o Chat con Ada. Vale per l'app installata
    sul telefono o sul computer; «In tasca» aperta a mano resta com'è. Se la pagina scelta non c'è (modulo AI non
    installato) o la persona non la può usare, l'app si apre su In tasca.
  - Tenendo premuta l'icona dell'app compaiono le scorciatoie Parla con Ada, Chat con Ada e In tasca, oltre a Da
    approvare e Le mie attività. Le app già installate prendono le scorciatoie nuove quando il browser aggiorna il
    manifest.

## 2026-11-20

- **Pagina Statistiche in due colonne** — Analisi 1.14.0, Vendite 1.11.1 (nessuna migrazione).
  - A sinistra le tue pagine in tessere (con «Nuova pagina» come ultima tessera) e le schede delle app come chip con
    il numero di grafici; sotto la **Libreria** in righe basse con ricerca, filtro Tutti · Indicatori · Grafici ·
    Previsioni e le prime 12 righe («Mostra tutti»). A destra Grafici delle app, Condivise con te e l'invito a
    chiedere ad Ada una dashboard. Sotto i 920 px una colonna sola.
  - Vendite: tolto il sinonimo «fatturato per prodotto» dal Venduto (viene dagli ordini, non dalle fatture).

- **Venduto per prodotto** — Vendite 1.11.0, AI 1.57.0, Analisi 1.13.0 (nessuna migrazione).
  - Due misure nuove: **Venduto** (importo) e **Quantità venduta**, dalle righe degli ordini confermati che contano
    nel totale (le opzionali solo se scelte); per prodotto, cliente, commerciale, mese, anno. Il totale del venduto
    coincide con l'ordinato. «I 10 prodotti più venduti» ora ha una risposta, con grafico cliccabile.
  - Nuova lista in sola lettura **Righe vendute** (/vendite/righe_vendute/): è quella che si apre dal clic sui grafici.
  - Ada: se un dato non si può calcolare lo dice subito, senza aprire i record uno per uno e senza classifiche o
    totali costruiti su una parte dei record.
  - La dashboard «Vendite» suggerita ad Ada comprende il venduto per prodotto.

- **Chat di Ada: link nella stessa finestra e Ferma al posto di Invia** — Kernel 1.8.0, AI 1.56.0.
  - Il link «Apri →» delle proposte confermate si apre nella stessa finestra; la pagina aperta mostra
    **← Torna alla chat** (solo per le proprie chat). Funziona anche il tasto Indietro del browser.
  - Mentre Ada risponde, il pulsante d'invio diventa **Ferma** (quadrato), nello stesso punto: sparisce la barra
    larga sotto i puntini.

- **Dashboard fatte da Ada** — Analisi 1.12.0, AI 1.56.0 (nessuna migrazione).
  - «Fammi una dashboard delle vendite»: Ada propone in una sola conferma una pagina nuova di Analisi con 2-8 pezzi
    (indicatori in testa, poi grafici e previsioni), calcolati prima di proporli. I grafici senza dati o sbagliati
    sono tolti e la conferma lo dice; un indicatore a zero resta. I grafici sulle misure partono da **Anno**.
  - Ada parte da quattro composizioni (Panoramica dell'azienda, Vendite, Fatturazione e incassi, Acquisti e scorte),
    solo con le misure dei moduli installati, e le adatta alla richiesta; per richieste diverse sceglie lei i pezzi.
  - Crea sempre una pagina nuova: per aggiungere a una pagina esistente resta il salvataggio di un grafico alla volta.
  - Nella scheda di conferma ogni pezzo ha una **casella**: togli la spunta a quelli che non vuoi e confermi gli altri.
    Se ne restano meno di 2 la scheda lo dice e resta da confermare.
  - La dashboard e «salva in Analisi» funzionano anche nelle chat limitate a un'app (pulsante **App**): Analisi
    raccoglie i numeri di tutte le app, quindi nella chat del CRM la dashboard può avere anche fatturato e scaduto.
  - I grafici sulle misure per cliente o fornitore mostrano i primi 10 più «Altro». Una dashboard con un pezzo di
    un'app riservata passa ai modelli locali come ogni altra lettura riservata.

- **Filtri sul grafico** — Kernel 1.7.0, AI 1.54.0, Analisi 1.10.0, Vendite 1.10.0 (nessuna migrazione; AI e Analisi
  chiedono il kernel 1.7).
  - Accanto ai pulsanti del periodo, **Filtra**: un menu per filtro con i valori presenti nei dati, dal più grande.
    La scelta compare come etichetta con la ×, il grafico si ricalcola lì dov'è e i clic sui record portano il filtro.
    Vale nei grafici della chat e sulle card di Analisi; solo per chi possiede il grafico. Il confronto con l'anno
    prima usa lo stesso filtro.
  - Misure aziendali: si filtrano per i loro raggruppamenti (fatturato: cliente; ordinato: cliente e, nuovo,
    **commerciale**). Grafici sugli elenchi: per i filtri dell'elenco che non sono date.
  - I filtri scelti si leggono accanto al titolo, anche nei grafici condivisi e nella pagina «Apri in grande».

- **Periodo sul grafico** — Kernel 1.6.0, AI 1.53.0, Analisi 1.9.0 (nessuna migrazione; AI e Analisi chiedono il
  kernel 1.6).
  - Sopra i grafici della chat e sulle card dei grafici salvati in Analisi: **Mese · Trimestre · Anno · Anno scorso**.
    Al tocco il grafico si ricalcola lì dov'è, e i clic sui record seguono il periodo. La scelta resta salvata; i
    pulsanti li vede solo chi possiede il grafico.
  - **Confronta** aggiunge lo stesso periodo un anno prima, accanto a ogni punto (non sulle torte). Il clic sulla
    serie dell'anno prima non apre nulla.
  - Solo dove c'è una data certa: misure aziendali con un periodo (fatturato, ordinato, acquistato…) e grafici
    raggruppati per data (questi hanno anche «Sempre»). Gli altri grafici non hanno i pulsanti.

## 2026-11-19

- **Grafici: l'elenco si apre nella stessa pagina** — Kernel 1.5.2, AI 1.52.0 (nessuna migrazione). Il clic su un
  punto di un grafico (chat, Analisi, dashboard, Chiedi ad Ada) e l'icona «Apri con i dati di oggi» aprono nella stessa
  pagina, non più in una scheda nuova: con Indietro si torna al grafico. Annulla la scheda nuova introdotta oggi.

- **Grafici: elenco sempre in una scheda nuova; niente grafici scritti come testo** — Kernel 1.5.1, AI 1.51.0
  (nessuna migrazione).
  - Il clic su un punto di un grafico apre l'elenco in una scheda nuova anche in Analisi, nelle dashboard e nel
    costruttore, come in chat: il grafico resta dov'era.
  - Se il modello scrive il grafico come testo (`<graph>{…}</graph>`, un blocco JSON o mermaid) invece di usare lo
    strumento, Ada gli chiede una volta di rifarlo con lo strumento grafico; se insiste, il markup si toglie e restano
    i numeri. Visto con Mistral Medium 3.5.

- **Grafici cliccabili** — Kernel 1.5.0, AI 1.50.0, Analisi 1.8.0 (nessuna migrazione; AI e Analisi chiedono il kernel 1.5).
  - In chat e nella pagina del grafico barre, linee e torta sono quelli di Analisi: il valore compare subito passando
    col mouse, e il clic su una barra, un punto o una fetta apre l'elenco dei record di quel gruppo in una scheda nuova.
    I grafici già presenti nelle chat diventano cliccabili dopo ↻. Le previsioni restano come prima.
  - I grafici sulle misure aziendali (fatturato per mese, da incassare per cliente…) sono cliccabili anche in Analisi,
    con i filtri della misura: il clic su un cliente del fatturato mostra le sue fatture emesse del periodo.
  - **Corretto**: in Analisi il clic su un grafico del fatturato per cliente apriva anche le bozze; nelle torte con più
    di 5 fette il clic poteva aprire la fetta sbagliata. Dove un link mostrerebbe altri record (fetta «Altro», campo
    che l'elenco non filtra) il punto non è cliccabile.

- **AI 1.49.0 — «Parla con Ada» apre lei la conversazione** (una migrazione: `modulo aggiorna ai`).
  - La prima volta nella giornata Ada saluta e parte dall'agenda («Oggi hai 3 appuntamenti, il primo alle 10:00… Vuoi
    sapere cosa hai in agenda per oggi?»); tornando dopo un po' ricorda l'appuntamento che comincia entro un'ora, la
    modifica rimasta in attesa di conferma o propone di riprendere la conversazione di prima; tornando dopo pochi
    minuti non dice nulla. Ogni cosa una volta sola.
  - La frase è scritta appena si apre la pagina e Ada la dice **al primo tocco** (prima un browser non lascia suonare
    nulla), poi ascolta. La compone il server dai dati, non il modello.
  - Una conversazione a voce nuova sa di che cosa si è parlato a voce nella giornata («come dicevamo prima»).
  - Per le demo: `/ai/parla/?da_capo=1` fa ripartire il saluto del giorno. Dettagli in `docs/voce.md`.

## 2026-11-17

- **Cerca ovunque trova grafici, pagine e menu** — Kernel 1.4.0, Analisi 1.7.0, AI 1.47.0 (nessuna migrazione).
  - «grafico vendite quest'anno» trova i grafici salvati e le pagine di Analisi che l'utente vede, e le voci di menu,
    anche con i sinonimi delle misure («vendite» trova «Fatturato»). Se nessun grafico corrisponde, «Chiedi ad Ada»
    apre una chat nuova con la domanda già scritta.
  - Grafici salvati: l'icona ↻ accanto al titolo ricalcola subito, con l'ora dei dati («dati delle 12:35»); prima
    era solo nel menu ⋯. In chat grafici e tabelle si aggiornano lì dove sono (↻), senza aprire un'altra scheda.
- **Misure aziendali** — Kernel 1.3.0, AI 1.46.0, Analisi 1.6.0, Fatturazione 1.7.0, Vendite 1.9.0, Acquisti 1.6.0,
  Magazzino 1.15.0, Calendario 1.2.0, Connettore AI 1.1.0 (nessuna migrazione; i moduli con le misure chiedono il
  kernel 1.3).
  - Fatturato, fatture emesse, da incassare, scaduto, incassato, ordinato, preventivi aperti, acquistato, prodotti sotto
    scorta e appuntamenti hanno una definizione fissa. Ada, dashboard, Analisi e chat esterne danno lo stesso numero.
    **Cambia il numero che Ada dava per il fatturato**: prima dipendeva dal modello (ordini confermati, fatture con
    le bozze, totale IVA inclusa), ora è sempre l'imponibile delle fatture emesse meno le note di credito.
  - Sotto la risposta il chip «numeri usati» con la definizione e il link ai record.
  - I «primi 5 clienti» e simili funzionano anche negli strumenti generici (`ordina`, `primi`), senza i tentativi
    a vuoto di prima.
  - Le dashboard della Fatturazione e del Magazzino usano le stesse misure: un ruolo che non vede l'imponibile ora
    legge «non disponibile» invece del numero.
  - `ai_eval`: numero esatto delle misure, passi, tempi e `--modello`; 18 domande d'oro nuove sulle aree da demo.
  - Chat: con «Larga» e «Piena» la risposta, i grafici e le tabelle si allargano con la colonna (prima restavano
    stretti a sinistra); in «Piena» il testo si ferma a circa 120 battute, i grafici a 420 px di altezza. Ada non
    lascia più nel testo segnaposto come `![grafico](artifact:44)`.

## 2026-11-16

- **AI 1.45.0 — affidabilità delle previsioni e chat più larga** (nessuna migrazione).
  - Sotto ogni previsione il chip «Affidabilità: alta / media / bassa», calcolato dal codice da tre misure: quanta
    storia c'è (solida da 24 periodi), quanto è largo l'intervallo 10-90 %, e l'errore sugli ultimi periodi già noti
    (la stessa previsione rifatta senza di loro). La card dice i motivi; Ada lo dice anche a parole.
  - La colonna della chat si allarga: Normale (760 px), Larga (1100 px), Piena, oppure trascinando la maniglia sul
    bordo (doppio clic: normale; frecce da tastiera). Il browser ricorda la scelta; il testo resta a una larghezza
    comoda, tabelle e grafici usano lo spazio. Sul telefono non cambia nulla.
- **AI 1.44.0 — risposte più affidabili** (nessuna migrazione).
  - Guardia sui numeri più precisa: non segnala più date a parole («16 novembre»), misure («15 pollici», «500 W»),
    aliquote IVA, valori dichiarati approssimati vicini al dato vero, e conta come fonti i dati letti prima nella stessa
    chat. Sui turni veri: da 40 a 16 numeri segnalati; restano quelli davvero senza fonte (calcoli a mente, conoscenza
    generale).
  - La guardia «dati senza fonti» vale anche per le attività pianificate (oltre che a voce), e confronta i valori e non
    il testo («48.250,50» = 48250.5 nei dati).
  - Istruzioni di Ada: niente calcoli a mente su righe e totali; la conoscenza generale si dichiara («da verificare»);
    a voce, ciò che si può fare solo in chat si dice.
  - Domande d'oro da 7 a 19, con trappole (cliente e contratto inesistenti, fatturato di domani, eliminazione in blocco,
    conoscenza generale): `manage.py ai_eval`.
- **AI 1.43.0, Calendario 1.1.3 — ciò che non si tace.** Uno strumento può chiedere che una frase non manchi nella
  risposta (`da_ricordare`: testo e numero chiave): se il numero non compare, il motore la aggiunge. L'agenda la usa
  per gli appuntamenti già passati («Ne sono già passati 6 nel periodo: vuoi sentirli?»), che a voce il modello taceva
  anche con l'istruzione. L'agenda dà anche la sintesi dei numeri già scritta.
- **AI 1.42.0 — «Parla con Ada» più rapida** (nessuna migrazione). A voce 18 strumenti invece di 39 (meno token, meno
  attesa) e frasi d'attesa quando parte uno strumento. Consigliato nel profilo «Parla con Ada»: Mistral Medium 3.5.
- **AI 1.41.0 — «Parla con Ada» non legge dati inventati** (nessuna migrazione). Guardia «dati senza fonti» sulle
  risposte a voce: cifre che non vengono da nessuno strumento → la risposta si rifà una volta, poi un avviso a voce;
  sotto i sottotitoli le fonti o l'avviso. Cifre nel testo e parole solo nella voce; niente emoji lette. Nuova domanda
  d'oro sugli appuntamenti (`manage.py ai_eval`): un modello che risponde senza leggere il calendario non la passa.
- **Calendario 1.1.1** — l'agenda dell'assistente dice per ogni appuntamento se è passato, in corso o da venire.
- **AI 1.40.0 — «Parla con Ada» più veloce e più precisa** (migrazione `ai.0040`). Nuovo compito dei profili *Parla con
  Ada*: se c'è, i turni a voce usano il suo modello (es. uno veloce e regolare) e il suo tetto ai token; senza, resta la
  chat con «Automatico». Ada saluta per nome; Mistral riceve come parole da favorire il nome dell'assistente,
  dell'azienda e dell'utente.
- **AI 1.39.0 — trascrizione del parlato in cloud** (migrazione `ai.0039`). Nei servizi di «Voce» c'è il campo *uso*:
  con «Trascrizione del parlato» e tipo Mistral (Voxtral) o OVH (Whisper) la dettatura e «Parla con Ada» trascrivono in
  circa un secondo invece dei 6-8 del Whisper locale. Serve il consenso dell'azienda *Trascrizione del parlato con un
  fornitore cloud* (l'audio esce dal server); se il fornitore non risponde si usa il Whisper locale. I servizi già
  configurati restano di lettura.
- **AI 1.38.0 — «Parla con Ada»** (nessuna migrazione). Conversazione a voce a schermo intero (`/ai/parla/`): fine
  della frase automatica, risposte brevi, voce che parte mentre la risposta si scrive, riascolto dopo la risposta,
  interruzione con un tocco. **Sul telefono la chat si apre già così** quando la voce è accesa (dettatura e lettura);
  si spegne per azienda in Impostazioni → Assistente AI. Dettagli in `docs/voce.md`.

## 2026-11-15

- **Nuovo modulo SharePoint 1.0.0** (dipende da Documenti, migrazione `sharepoint.0001`). Una cartella dei Documenti
  allineata con una cartella di SharePoint, nel verso scelto, ogni 15 minuti; si prova senza credenziali con la
  SharePoint finta. Per un collegamento vero serve un'app in Microsoft Entra ID con `Sites.Selected` o
  `Sites.ReadWrite.All` (vedi README, «SharePoint»).

## 2026-11-12

**Da sapere prima di aggiornare**

- **AI 1.37.0 — «Fai dimenticare ad Ada»** (migrazione `ai.0038`). Nella scheda di un documento, per chi ha il permesso
  (gruppo «AI / Amministratore»): il documento esce dall'assistente e dalle chat di tutti gli utenti che lo avevano
  letto (le risposte di quei turni diventano una nota). Registro in Assistente AI → «Documenti dimenticati».
- **Kernel — file con lettere accentate.** Con nginx (X-Accel) un documento o un allegato con lettere accentate nel
  nome (es. «Che_cosa_è.pdf») dava 404 all'anteprima e al download: il percorso ora esce codificato. Serve
  l'immagine nuova.
- **AI — protezione dei dati personali.** Il nome dell'azienda, il marchio e le loro parole non si mascherano più,
  e un «nome utente» si maschera solo se è lo username di un utente: prima «che cos'è adabox?» arrivava al modello
  come «che cos'è [USERNAME_1]?» e Ada non cercava nei documenti.
- **AI 1.36.0 — conoscenza: pagine, stato dei documenti, citazioni verificate** (migrazione `ai.0037`).
  - La ricerca dell'assistente applica permessi e app della chat prima di tagliare la classifica: in «Chiedi alla
    wiki» o con molti record non visibili prima poteva rispondere «non trovo nulla» anche se la pagina c'era.
  - I PDF si indicizzano per pagina: al primo giro dopo l'aggiornamento i loro frammenti si rifanno (e si ricalcolano
    i vettori). La citazione apre l'anteprima alla pagina giusta.
  - Nella scheda di ogni documento la sezione «Per l'assistente» dice se Ada lo legge; le scansioni senza testo e i
    file protetti sono in Assistente AI → «Indice dei documenti».
  - Sotto le risposte che citano documenti, note o pagine compare «N su M citazioni verificate». Per le frasi dubbie
    parte una chiamata al profilo «Classificazione» (nei Consumi con il compito «verifica_citazioni»); si spegne
    nelle impostazioni.
  - Nuova impostazione, spenta: «Riassunto di ogni documento nell'indice». Accesa, ogni documento caricato o cambiato
    costa una chiamata al profilo «Riassunti» (compito «riassunto_documento»); senza protezione dei dati personali
    il testo va al modello così com'è.
- **Kernel 1.2.0.** I moduli possono dichiarare indirizzi alla radice dell'istanza (`urlpatterns_radice`), per i
  percorsi fissati da uno standard. Serve al nuovo modulo «Chat AI esterne», che sulle istanze con il kernel 1.1 non si
  installa: va aggiornata prima l'immagine (`deploy/flotta.py aggiorna`). Gli altri moduli non cambiano.
- **AI 1.35.0 — eliminando una chat i suoi costi restano.** I turni di una conversazione eliminata (a mano o dalla
  conservazione del modulo Privacy) non spariscono più dai Consumi: restano come righe di costo, senza più niente
  della conversazione (risposta, errore, passi, fonti). Prima cancellare le chat abbassava la spesa del mese, e con
  lei il tetto. Per lo stesso motivo le righe dei Consumi non si eliminano più, nemmeno dal Global Admin (migrazione
  `ai.0035`).
- **Discuss 1.13.1 — lavori di servizio.** Le risposte della chat del sito e dell'assistente del portale compaiono
  nei Consumi con il compito «servizio» invece di «riassunti»: chi filtra o raggruppa per compito le trova lì.
  Richiede AI 1.35.0.
- **Rivendita 1.5.0 — «canoni al mese».** Il numero della dashboard ora comprende le suite e il prezzo per utente:
  prima sommava solo piano e moduli in più, quindi può salire senza che sia cambiato nulla.

**Novità**

- **Rivendita 1.5.0 e AI 1.35.0 — le formule dell'assistente.** Nel piano, e se serve sull'istanza, si sceglie come
  si vende l'assistente: «chiave del cliente» (come finora), «inclusa nel canone» con una quota mensile per utente e
  per istanza, oppure «a consumo» con un ricarico e un tetto facoltativo. Il piano ha anche un prezzo per utente al
  mese. I termini arrivano all'istanza nella licenza firmata; chi non usa il portale li mette con
  `ai_licenza --formula … --quota-utente … --quota-istanza …`. Nessun cambiamento per chi resta su «chiave del cliente»
  (migrazioni `rivendita.0006`, `ai.0035`).
- **AI 1.35.0 — provider «fornito con il piano».** Il Global Admin segna così il provider che usa la chiave di chi
  vende. Il costo dei suoi modelli si conta a parte («Sul piano» nei Consumi) e vale per la quota: a quota finita quei
  modelli escono dalla catena fino al primo del mese, e la chat continua sui modelli con una chiave dell'azienda o
  locali, se ci sono. Provider, modelli e prezzi li cambia solo il Global Admin, e la chiave dell'azienda lì non vale.
  La chat avvisa dall'80% della quota; la pagina Licenza mostra formula, consumo del mese e consumo per utente, e
  segnala se la formula c'è ma nessun provider è segnato.
- **Rivendita 1.5.0 — Consumi AI.** Ogni ora le istanze con una formula diversa da «chiave del cliente» riferiscono al
  portale il riepilogo del mese in corso e del precedente (costi, turni, numero di persone: nessun nome). La pagina
  «Consumi AI» mostra, con «a consumo», l'importo da fatturare (costo sul piano × cambio × ricarico) e, con «inclusa»,
  il consumo rispetto alla quota. Il cambio dollaro → euro è un'impostazione del modulo: parte da 1,00 e va aggiornato
  a mano. I numeri li dichiara l'istanza: per quelle non ospitate il riscontro resta la fattura del fornitore.
- **AI 1.35.0 — OpenAI e Gemini tra i provider** (migrazione `ai.0036`). Due tipi nuovi accanto ad Anthropic e
  Mistral: basta la chiave, i modelli si scelgono dal catalogo del fornitore. I provider già configurati come
  «compatibile OpenAI» continuano a funzionare; passandoli al tipo nuovo, con OpenAI si usano anche i modelli che
  ragionano (rifiutano `max_tokens`) e con Gemini le chiamate agli strumenti dei modelli dalla serie 3 (rivogliono la
  firma del ragionamento, che prima andava persa: bastava il secondo passo per avere un errore 400). Provati con
  risposte simulate, non con i due servizi veri.
- **Chat AI esterne 1.0.0 (`connettore_ai`)**: adabox come connettore dentro Claude, ChatGPT, Gemini e Le Chat
  (migrazione `connettore_ai.0001`). Ogni persona collega la chat che usa già e da lì legge ciò che in adabox può
  vedere, con il suo abbonamento: sola lettura, permessi di ogni momento, registro delle chiamate, mascheramento dei
  dati personali se l'azienda lo accende. Spento finché un'azienda non lo accende in Impostazioni; serve un'istanza
  pubblica in https con `SITO_URL` corretto. Alla radice dell'istanza compaiono `/mcp` e due indirizzi sotto
  `/.well-known/`: il proxy deve passarli all'app. Provato con client simulati, non ancora con i quattro veri.

## 2026-11-11

**Da sapere prima di aggiornare**

- **Documenti 1.2.0 — gli spazi personali diventano privati.** L'impostazione «I responsabili dei documenti vedono gli
  spazi personali» passa a spenta di default: gli spazi personali li vede solo il proprietario, anche nell'elenco dei
  documenti dei responsabili e nella ricerca dell'assistente. Le aziende che l'avevano esplicitamente accesa non
  cambiano. Chi vuole il comportamento di prima la riaccende in Impostazioni → Documenti. Corretto anche un difetto:
  prima l'elenco dei documenti mostrava ai responsabili gli spazi personali anche con l'impostazione spenta.
- **Posta e calendario — invio dal chatter.** Le caselle collegate prima di questa versione non hanno il permesso di
  inviare: gli utenti che vogliono rispondere ai clienti dalla propria casella devono ricollegarla (la pagina lo
  dice). Fino ad allora i messaggi partono dall'indirizzo di sistema, come prima.

**Novità**

- **Connettori 1.4.0 — Odoo**, contatti e opportunità, con «ogni utente con la sua chiave»: ognuno collega il suo
  account da «I miei account esterni» e in adabox vede solo ciò che Odoo mostra a lui (migrazione `connettori.0005`).
  Le aziende si agganciano per partita IVA, anche negli altri connettori. Provato su un Odoo 19 vero.
  Con «le modifiche fatte in adabox tornano lì» contatti e opportunità salvati in adabox si scrivono in Odoo con la
  chiave di chi li salva (migrazione `connettori.0006`).
  Con «anche il calendario» arrivano anche gli appuntamenti di Odoo, in sola lettura (migrazione `connettori.0007`).
  Con «anche gli ordini di vendita» arrivano gli ordini di Odoo con righe e prodotti, in sola lettura: consegne e
  fatture restano a Odoo (migrazione `connettori.0008`). Nuovo nel kernel `core.esterni`: i documenti gestiti da un
  altro sistema non si modificano e non generano fatture né consegne.
- **Discuss 1.13.0 e Portale 1.2.0 — assistente nel portale clienti.** Nello sportello del sito si attiva «risponde
  anche nel portale clienti»: i clienti autenticati trovano la sezione «Assistente», che risponde con la conoscenza
  dello sportello, la guida pubblicata e il riepilogo dei loro documenti (gli stessi della home del portale). Non ha
  strumenti né accesso al database; quando non sa propone una richiesta di assistenza. Le domande sono visibili allo
  staff in Discuss → Domande dal portale (migrazione `discuss.0015`). Spento finché non si attiva.
- **AI 1.34.0 — ricerca mirata.** Si può chiedere all'assistente di cercare solo nei propri documenti o solo nella
  cartella dell'area di lavoro; le pagine della wiki sono indicizzate per intero, divise per sezioni.
- **Wiki 1.1.0 — «Chiedi alla wiki»** e domande senza risposta per i responsabili (migrazione `wiki.0002`).
- **Discuss 1.12.0 — la wiki come fonte dell'assistente del sito**: nello sportello si scelgono gli spazi pubblici
  (migrazione `discuss.0014`). Nessun cambiamento finché non se ne sceglie uno.
- **Connettori 1.3.0 — Salesforce e Zoho CRM** sullo stesso motore di HubSpot (migrazione `connettori.0004`). Provati
  solo contro sistemi simulati: prima di venderli, una prova con un'organizzazione vera (docs/collegamenti-esterni.md).
- **Nuovo modulo Posta e calendario**: casella e calendario Google o Microsoft per utente, da installare dove serve.
