Assistenza clienti organizza i ticket dell'Helpdesk per progetto. Per ogni progetto decidi chi riceve le richieste, con
quale contratto (tempi di risposta e monte ore) e da quali siti arrivano le segnalazioni del widget. Il cliente apre e
segue le sue richieste nel portale clienti; un problema diventa un compito di sviluppo, e il cliente viene avvisato
quando è risolto.

> **Esempio.** Il progetto «Gestionale Rossi» ha l'assistenza con il team «Sviluppo», responsabile Marco, e il
> contratto «Premium 2026» con la politica «Standard» (ore lavorative dalle 9 alle 18, da lunedì a venerdì). Lunedì
> alle 17:00 Anna di Rossi apre dal portale una richiesta: il ticket va a Marco, con priorità «Media», prima risposta
> entro martedì alle 16:00 e risoluzione entro il lunedì dopo alle 12:00.

## Le pagine

- [Supporto dei progetti](url:assistenza:supporto_lista): i progetti con l'assistenza, con «Progetto», «Team»,
  «Responsabile dell'assistenza», «Contratto» e «Attivo». Nella scheda c'è anche la sezione «Widget per
  l'applicazione del cliente», con la riga da incollare nell'applicazione del cliente.
- [Contratti](url:assistenza:contratti_lista): i contratti di assistenza dei clienti, con «Nome», «Cliente», «Politica
  SLA», «Dal», «Al» e «Oggi»: «valido» se il contratto è attivo e oggi è nel suo periodo, altrimenti «non valido». Con
  le Commesse, nella scheda di un contratto con ore incluse c'è la sezione «Monte ore».
- [Politiche SLA](url:assistenza:politiche_lista): i tempi dei contratti: entro quante ore arriva la prima risposta e
  entro quante si risolve, per ogni priorità, contando le sole ore lavorative o tutte le 24 ore.

Nella scheda di un ticket la sezione «Assistenza» mostra «Progetto», «Tipo» («Problema (bug)», «Richiesta di modifica»
o «Domanda»), «Arrivato da» («Widget nell'applicazione», «Portale clienti», «Email» o «Inserito internamente»),
«Prima risposta entro» (in rosso «scaduta il …» quando è passata senza risposta, in arancio «entro le …» sotto le 2
ore, in verde «data il …») e, se c'è, il «Compito di sviluppo» con la sua fase; a chi può modificare il ticket anche
«Progetto del ticket», per sceglierlo. Per i ticket del widget, «Dati tecnici dall'applicazione» mostra pagina,
browser, schermo, versione, ultimi errori e indirizzo IP di chi ha scritto. Nella scheda di un progetto la sezione
«Assistenza clienti» dice se l'assistenza è «attiva» o «sospesa», con team, responsabile e contratto, oppure propone
«Attivala». «Modifica» e «Attivala» compaiono solo a chi può modificare o creare il supporto.

[Il mio riepilogo](url:riepilogo:pagina) ti dice, in «Da fare», quanti ticket che vedi hanno la prima risposta scaduta.
Tra i widget della [Dashboard](url:core:dashboard) ci sono «prima risposta scaduta» e «in attesa della prima
risposta».

### Che cosa vede il cliente nel portale

Il cliente entra nel portale con l'accesso che gli dai dalla sua scheda in Contatti, con «Invita al portale» (vedi
[la guida del Portale clienti](guida:portale#invitare-una-persona-del-cliente)). Lì trova tre sezioni:

- **Richieste**: tutti i ticket della sua azienda e delle sue persone, da qualsiasi canale, con «Numero», «Oggetto»,
  «Aperta da», «Stato» e «Aperta il»; sopra, con le Commesse, le ore usate su quelle incluse di ogni contratto valido
  oggi con monte ore (un contratto scaduto non compare). Aprendo una richiesta legge la descrizione e i soli
  messaggi: mai le note interne né le modifiche. Risponde con «Rispondi» e allega file; se la richiesta era chiusa si
  riapre, torna nella prima fase e i tempi ripartono da quel momento.
- **Progetti**: tutti i progetti di cui è cliente, anche quelli senza assistenza o chiusi (questi in fondo, anche
  nella pagina iniziale del portale), con le sue richieste aperte: si contano solo quelle che vede nel portale. Nella pagina di un progetto vede «Avanzamento», «Tappe»,
  «Rilasci», le «Attività» segnate «Visibile al cliente» e «Le tue richieste su questo progetto».
- **Guida**: gli articoli pubblicati della guida dell'Helpdesk, sia «Solo clienti» sia «Online».

Con «Nuova segnalazione» sceglie il «Progetto» (solo quelli con l'assistenza attiva), il «Tipo», scrive «Oggetto» e
«Descrizione», allega fino a 5 file e preme «Invia la segnalazione». Mentre scrive l'oggetto gli compaiono gli
articoli della guida che forse rispondono già. Il ticket nasce con priorità «Media» e va al team e al responsabile del
progetto scelto. Il cliente riceve per email i vostri messaggi, con i file, all'«Email del cliente» del ticket, che è
la sua; anche chi del cliente risponde dal portale riceve poi i messaggi del ticket allo stesso modo.

## Come si fa

### Attivare l'assistenza su un progetto {permesso: assistenza.add_supporto}

1. Apri il progetto da [Progetti](url:progetti:progetti_lista) e, nella sezione «Assistenza clienti», premi «Attivala».
   Oppure, in [Supporto dei progetti](url:assistenza:supporto_lista), premi «Nuovo» e scegli il «Progetto».
2. Scegli il «Team» e, se vuoi, il «Responsabile dell'assistenza». Vuoto, ogni ticket va a chi, tra i membri attivi
   del team, ha meno ticket aperti in quel momento.
3. Scegli il «Contratto», oppure lascialo vuoto per usare il contratto valido del cliente del progetto.
4. Premi «Salva».

Da qui in poi i ticket del progetto vanno al suo team e al responsabile, e i membri del team li seguono. Un ticket
aperto per un cliente (o per una persona della sua azienda) che ha un solo progetto con l'assistenza attiva si collega
da solo a quel progetto; se ne ha due o più, il ticket resta senza progetto e lo scegli tu (vedi sotto). Nei ticket
inseriti a mano il team e l'assegnatario già scelti non si toccano; quelli dal portale e dal widget vanno sempre al
team e al responsabile del progetto.

Per sospendere l'assistenza togli la spunta ad «Attivo»: il progetto sparisce dalle scelte di «Nuova segnalazione» e il
widget smette di funzionare.

### Scegliere il progetto di un ticket {permesso: assistenza.change_datiticket}

1. Apri il ticket e, nella sezione «Assistenza», scegli in «Progetto del ticket» uno dei progetti del cliente del
   ticket (o dell'azienda di cui la persona fa parte). Ci sono solo i progetti che vedi nei Progetti.
2. Premi «Salva il progetto». AdaBox conferma con «Ticket collegato al progetto …» e nel ticket resta la modifica.

Serve anche poter modificare i ticket dell'Helpdesk. Se il progetto ha l'assistenza attiva, il ticket prende il team
e il responsabile del supporto (se non li aveva già) e i tempi del suo contratto. Con il progetto compare «Crea
compito di sviluppo» e, con le Commesse, il ticket riceve le ore. Per togliere il progetto scegli «— nessuno —»; senza
«Cliente» nel ticket non c'è nulla da scegliere.

Se cambi il «Cliente» del ticket, un progetto che non è del nuovo cliente si toglie da solo; se il ticket resta senza
progetto e il nuovo cliente ne ha uno solo con l'assistenza attiva, si collega a quello, come quando nasce.

### Dare un contratto a un cliente {permesso: assistenza.add_contratto}

1. Apri [Contratti](url:assistenza:contratti_lista) e premi «Nuovo».
2. Scrivi il «Nome» (per esempio Premium 2026), scegli il «Cliente» e la «Politica SLA».
3. Scegli le date «Dal» e «Al» (vuota vuol dire senza scadenza) e lascia spuntato «Attivo».
4. Se il contratto comprende delle ore, scrivile in «Monte ore incluso»; 0 vuol dire nessun monte ore. Premi «Salva».

Il contratto di un ticket è quello scritto in «Contratto» nel supporto del suo progetto, se è valido. Se lì è vuoto o
il contratto scritto non è valido, è il contratto valido del cliente del progetto; se il ticket non ha progetto,
quello del cliente del ticket. Valido vuol dire attivo e con oggi tra «Dal» e «Al»; vale anche un contratto
dell'azienda di cui la persona fa parte e, se sono più d'uno, conta quello con il «Dal» più recente. Senza contratto
valgono le ore dell'Helpdesk ([guida dell'Helpdesk](guida:helpdesk#le-impostazioni)).

Quando il contratto scritto nel supporto scade, smette di valere da solo: i ticket nuovi prendono i tempi del contratto
valido del cliente (o le ore dell'Helpdesk) e, con le Commesse, le ore non si scalano più dal suo monte ore. Nella
sezione «Assistenza clienti» del progetto compare il contratto che vale oggi.

#### Il monte ore {app: commesse}

Le ore registrate sui ticket si scalano dal «Monte ore incluso» del contratto; quelle oltre il monte si fatturano.
Come si registrano e come si contano lo spiega la
[guida delle Commesse](guida:commesse#registrare-le-ore-su-un-ticket).

### Seguire i tempi di prima risposta e di risoluzione {permesso: assistenza.view_datiticket}

Quando un ticket nasce, AdaBox calcola dalla politica del suo contratto due scadenze, contando dall'ora di apertura
(per un ticket riaperto, dall'ora in cui si è riaperto). Il contratto vale anche per i ticket senza progetto, se è il
contratto valido del cliente del ticket:

1. La **prima risposta**: la vedi in «Prima risposta entro», nella sezione «Assistenza» del ticket. Il primo
   «Messaggio» scritto nel ticket da un collega è la prima risposta: al posto della scadenza compare «data il …». Non
   valgono una «Nota interna», i messaggi del cliente, quelli che AdaBox scrive da sola (per esempio «Buone notizie:
   …») e quelli di chi ha chiesto assistenza: un collega che apre un ticket scrivendo all'indirizzo dell'helpdesk è
   l'«Email del cliente» di quel ticket.
2. La **risoluzione**: diventa la «Scadenza SLA» del ticket, quella che vedi in Ticket ed Elenco dell'Helpdesk e per
   cui l'assegnatario riceve gli avvisi.

Quando la scadenza della prima risposta passa senza risposta diventa rossa nella scheda del ticket, e il ticket si
conta nel riepilogo e nella Dashboard; non parte un'email. Se cambi la priorità, le due scadenze si ricalcolano,
sempre dall'ora di apertura (o dell'ultima riapertura). Quando il ticket si riapre, perché il cliente risponde a un
ticket chiuso o perché lo rimetti in una fase aperta, si ricalcolano da quel momento, la prima risposta si aspetta di
nuovo e l'avviso sullo SLA può partire di nuovo. Se cambi il contratto o la politica, le scadenze dei ticket già
aperti restano. Senza contratto la prima risposta non ha scadenza («—») e la «Scadenza SLA» è quella delle ore
dell'Helpdesk; anche quando il ticket perde il contratto (cambi il progetto o il «Cliente», o il contratto è scaduto
quando cambi la priorità) le scadenze tornano quelle dell'Helpdesk.

> **Esempio.** Politica «Standard», priorità «Urgente»: prima risposta in 1 ora lavorativa, risoluzione in 8. Un
> ticket aperto venerdì alle 17:30 ha la prima risposta entro lunedì alle 9:30 e la risoluzione entro lunedì alle
> 16:30.

### Passare un problema allo sviluppo {permesso: progetti.add_compito}

1. Apri il ticket, collegato a un progetto, e nella sezione «Assistenza» premi «Crea compito di sviluppo». Serve anche
   poter modificare il ticket nell'Helpdesk e vedere il progetto nei Progetti: senza, il bottone non c'è.
2. Nel progetto nasce il compito «[TK/2026/00042] …» con la descrizione del ticket, i dati tecnici (senza l'indirizzo
   IP) e il cliente; priorità «Alta» se il ticket è «Alta» o «Urgente»; per un «Problema (bug)», il tipo di lavoro dei
   bug. Se il ticket ha un assegnatario, il compito va a lui. Nel ticket resta la nota «Creato il compito di sviluppo
   «…».».
3. Quando il compito passa in una fase chiusa, ogni ticket aperto collegato riceve un messaggio, che parte anche al
   cliente: «Buone notizie: la correzione per «…» è pronta e sarà disponibile con la versione …», «… è già
   disponibile nella versione …» se quella versione è già uscita, o «… con il prossimo rilascio» se il compito non è
   in un rilascio. Per una «Richiesta di modifica» dice «la modifica richiesta», per una «Domanda» «la soluzione». Il
   ticket passa nella prima fase che chiude («Risolto») e, se il ticket ha l'email del cliente, parte la richiesta di
   valutazione.
4. Quando premi «Rilascia» sulla versione che contiene il compito (vedi
   [la guida dei Progetti](guida:progetti#pubblicare-un-rilascio)), il ticket riceve un altro messaggio per il
   cliente: «La versione … di … è disponibile: contiene la correzione per «…».» (o la modifica, o la soluzione).

Il messaggio del punto 3 dice al cliente che, se risponde, la richiesta si riapre: succede sia dal portale sia
rispondendo all'email (vedi [Rispondere al cliente](guida:helpdesk#rispondere-al-cliente)). I messaggi dei punti 3 e 4
partono a nome di chi ha il ticket ma non valgono come prima risposta: li scrive AdaBox.

### Mettere il widget nell'applicazione del cliente {permesso: assistenza.change_supporto}

1. Apri il supporto del progetto in [Supporto dei progetti](url:assistenza:supporto_lista) e premi «Modifica».
2. In «Siti ammessi per il widget» scrivi l'indirizzo dell'applicazione del cliente così come compare nel browser, solo
   la parte iniziale, senza pagine: per esempio https://app.cliente.it, o http://localhost:8080 con la porta. Uno per
   riga. Premi «Salva»: un indirizzo senza https:// (o http://), con una pagina o con dei parametri non si salva e
   AdaBox dice quale.
3. Nella sezione «Widget per l'applicazione del cliente» copia la riga che comincia con `<script` e falla incollare
   nelle pagine dell'applicazione, prima di `</body>`. Con `data-email` e `data-nome` l'applicazione può riempire da
   sola email e nome di chi è collegato.
4. Nell'applicazione compare il bottone «Segnala un problema». Chi lo preme sceglie il «Tipo», scrive «Oggetto»,
   «Descrizione», «La tua email» e «Nome», può allegare o catturare una «Schermata» e preme «Invia».

Nel ticket «Arrivato da» dice «Widget nell'applicazione» e ci sono i dati tecnici della pagina; il ticket va al team
e al responsabile del progetto. Chi ha scritto riceve l'email «Segnalazione ricevuta: …» con un link valido 30 giorni:
finché non preme «Conferma» il ticket non ha un «Cliente» e non compare nel portale, ma i vostri messaggi gli arrivano
per email. Quando conferma, il ticket (con le altre sue segnalazioni non confermate ai progetti dello stesso cliente)
si lega al contatto con quell'email tra il cliente del progetto e le sue persone; se non c'è, AdaBox crea un contatto
nuovo, persona del cliente del progetto. Un contatto di un altro cliente con la stessa email non si usa mai. AdaBox
non sa se chi scrive lavora per il cliente o usa soltanto la sua applicazione: se non è del cliente, togli il
«Cliente» dal ticket.

Con «Siti ammessi per il widget» vuoto il widget è spento. Arrivano al massimo 10 segnalazioni l'ora dallo stesso
indirizzo IP, quello che AdaBox vede davvero (lo stesso del blocco degli accessi), e la schermata dev'essere
un'immagine di al massimo 5 MB.

## Chiedilo ad Ada {app: ai}

Ada legge il supporto dei progetti (progetto, team, responsabile, contratto, siti ammessi, se è attivo; non la chiave
del widget), i contratti (cliente, politica, date, se è attivo, monte ore incluso, note) e le politiche SLA. Non legge
la sezione «Assistenza» dei ticket: progetto, tipo, canale, prima risposta e compito li trovi nella scheda del ticket.
Le ore usate del monte ore le vedi nella sezione «Monte ore» del contratto.

> **Esempio.** «Quali contratti di assistenza scadono entro fine anno?» · «Quale politica SLA ha il contratto Premium
> 2026?» · «Chi è il responsabile dell'assistenza del progetto Gestionale Rossi?» · «Quali progetti hanno
> l'assistenza sospesa?»

### Farle preparare contratti e supporti {funzione: ai.scritture} {permesso: assistenza.add_contratto}

Puoi chiederle di creare o cambiare un contratto o il supporto di un progetto, per esempio «Rinnova il contratto
Premium 2026 di Rossi per il 2027»: Ada prepara la modifica e la salva solo quando confermi.

## Per chi amministra {permesso: assistenza.change_politicasla}

### Le politiche SLA

1. Apri [Politiche SLA](url:assistenza:politiche_lista) e premi «Nuovo».
2. In «Politica» scrivi il «Nome». Con «Conta solo le ore lavorative» spuntato scegli i «Giorni lavorativi» (0 è
   lunedì, 6 domenica, separati da virgole: di partenza 0,1,2,3,4) e la fascia oraria, con «Inizio della giornata» e
   «Fine della giornata». Senza spunta le ore si contano tutte, notte, fine settimana e festività compresi.
3. In «Prima risposta (ore)» e «Risoluzione (ore)» scrivi le ore per ogni priorità. Premi «Salva».

All'installazione c'è la politica «Standard»: prima risposta in 1, 4, 8 e 16 ore (da urgente a bassa), risoluzione in
8, 24, 40 e 80, in ore lavorative dalle 9 alle 18, da lunedì a venerdì. Con le ore lavorative si saltano le festività
nazionali (Capodanno, Epifania, Pasqua e Pasquetta, 25 aprile, 1º maggio, 2 giugno, Ferragosto, Ognissanti, 8
dicembre, Natale e Santo Stefano) e, se c'è l'app Personale, il santo patrono dell'azienda del ticket scritto nelle
sue impostazioni. La politica si salva solo con almeno un giorno lavorativo valido (numeri da 0 a 6) e, con le ore
lavorative, con la «Fine della giornata» dopo l'«Inizio». Le politiche sono le stesse per tutte le aziende.

### L'email di conferma del widget

Il testo dell'email che riceve chi scrive dal widget è il modello «Conferma di ricezione dal widget», in
[Modelli email](url:automazioni:modelli). Deve contenere il link per confermare l'indirizzo. Per l'avviso quando il
monte ore di un contratto arriva all'80% e al 100% vedi
[la guida delle Commesse](guida:commesse#lavviso-sul-monte-ore).

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per l'Assistenza clienti decide che cosa si fa.

- **Sola lettura**: vede Supporto dei progetti e Contratti, la sezione «Assistenza» nei ticket e «Assistenza
  clienti» nei progetti, ma non crea né cambia supporti, contratti e politiche.
- **Lavoro**: come «Sola lettura», e in più sceglie il progetto dei ticket in «Progetto del ticket», se nell'Helpdesk
  può modificare i ticket.
- **Responsabile**: può fare tutto, anche le Politiche SLA.

«Crea compito di sviluppo» non dipende da questo livello: serve poter creare compiti nei Progetti, modificare il
ticket nell'Helpdesk e vedere il progetto del ticket. All'installazione chi ha un ruolo riceve il livello del suo
ruolo; agli altri lo dai tu.
