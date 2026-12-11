Con l'Helpdesk segui le richieste di assistenza dei clienti: ogni richiesta è un ticket, con una priorità, un tempo
massimo per risolverla (lo SLA) e una persona che se ne occupa. Il cliente riceve per email i messaggi che scrivi nel
ticket, risponde per email e, quando il ticket si chiude, può dare un voto.

> **Esempio.** Il cliente Rossi scrive «La stampante non stampa» all'indirizzo dell'helpdesk: nasce il ticket
> TK/2026/00042 in «Nuovo», priorità «Media», con lo SLA a 24 ore dall'apertura. Sara preme «Prendi in carico»: il
> ticket passa a «In lavorazione» ed è suo. Risponde con un «Messaggio» e il cliente lo riceve per email. Risolto il
> problema preme «Risolvi», e al cliente arriva il link per dare da 1 a 5 stelle.

## Le pagine

- [Ticket](url:helpdesk:ticket_kanban): i ticket in colonne, una per fase: all'inizio «Nuovo», «In lavorazione», «In
  attesa del cliente» e «Risolto». La colonna delle fasi che chiudono è verde e parte ripiegata. Ogni scheda mostra
  numero e cliente, le stelle della priorità (una per «Media», due per «Alta», tre per «Urgente», nessuna per
  «Bassa»), chi ha il ticket e lo SLA: «SLA entro il …», in arancio «SLA entro le …» quando mancano meno di 2 ore, in
  rosso «SLA scaduto il …», oppure «Chiuso». Trascinando una scheda in un'altra colonna cambi la fase. Il menu in cima
  a ogni colonna la ordina anche per «Scadenza SLA», «Più recenti» o «Ultimo spostamento».
- [Elenco](url:helpdesk:ticket_lista): i ticket in una tabella, con «Oggetto», «Numero», «Cliente», «Priorità», «Fase»,
  «Assegnatario» e «SLA»: la scadenza in verde, in arancio sotto le 2 ore, «scaduto» in rosso, «chiuso» per i ticket
  chiusi. Si filtra per fase, priorità, team e assegnatario e si cerca per oggetto, numero, email o nome del cliente e
  descrizione. «Raggruppa per» li divide per fase, priorità, team, assegnatario o mese di apertura; c'è anche la
  vista «Pivot».
- [Grafico](url:helpdesk:ticket_grafico): quanti ticket ci sono, in barre, torta o linee, per fase, priorità, team,
  assegnatario o mese di apertura.
- [Guida](url:helpdesk:articoli_lista): gli articoli che rispondono alle domande dei clienti prima che diventino
  ticket, con «Titolo», «Categoria», «Stato», «Visite», «Utile» e «Aggiornato il». «Stato» è «Bozza», «Solo clienti»
  (si legge nel portale clienti) oppure «Online» (si legge anche senza accesso). «Utile» dice quanti, tra chi ha
  risposto a «Ti è stato utile?», hanno detto «Sì».
- [Valutazioni](url:helpdesk:valutazioni_lista): i voti dei clienti sui ticket chiusi, con «Data», «Ticket», «Voto» in
  stelle e «Commento». Non si modificano. Si raggruppano per voto, team o mese e c'è il grafico.
- [Team](url:helpdesk:team_lista): i gruppi di persone che ricevono i ticket, con il «Gradimento dei clienti»: il voto
  medio e quante valutazioni ci sono.

Nella scheda di un ticket ci sono le sezioni «Richiesta» e «Gestione», poi «Altre informazioni» con «Numero», «Aperto
il», «Scadenza SLA», «Chiuso il» e «Riaperto il». Finché il ticket è aperto, «Dalla guida» propone fino a tre
articoli pubblicati che forse rispondono già, trovati con le parole dell'oggetto e della descrizione. Quando il cliente
ha votato compare «Giudizio del cliente». Con l'app Assistenza clienti c'è anche la sezione «Assistenza» (vedi
[la guida dell'Assistenza clienti](guida:assistenza)), con le Commesse la sezione «Ore sul ticket».

[Il mio riepilogo](url:riepilogo:pagina) ti dice, in «Dall'ultima apertura», quanti ticket nuovi sono arrivati e, in
«Da fare», i ticket aperti assegnati a te, quelli con lo SLA scaduto e quelli con lo SLA in scadenza entro 2 ore. Tra i
widget della [Dashboard](url:core:dashboard) ci sono «ticket aperti», «SLA scaduti», «assegnati a me», «da assegnare»,
«gradimento» e il grafico «Ticket aperti per priorità».

## Come si fa

### Aprire un ticket {permesso: helpdesk.add_ticket}

1. In [Ticket](url:helpdesk:ticket_kanban) o in [Elenco](url:helpdesk:ticket_lista) premi «Nuovo».
2. In «Richiesta» scrivi l'«Oggetto» e, se vuoi, scegli il «Cliente» e scrivi la «Descrizione». Lascia vuota
   l'«Email del cliente» per usare quella del cliente scelto: AdaBox la copia quando salvi.
3. In «Gestione» scegli «Team» e «Assegnatario», la «Priorità» (di partenza «Media») e la «Fase» (di partenza la
   prima, «Nuovo»).
4. Premi «Salva». Il ticket prende il numero, per esempio TK/2026/00042, e la scadenza dello SLA: l'ora di apertura più
   le ore della sua priorità (all'inizio 4 per «Urgente», 8 per «Alta», 24 per «Media», 72 per «Bassa»). Sono ore di
   orologio: contano anche la notte e i giorni di festa. I membri del team diventano follower del ticket.

Se poi cambi il «Cliente», l'«Email del cliente» passa a quella del nuovo cliente, se era quella del cliente di prima o
era vuota; un indirizzo scritto a mano resta. Le due modifiche restano tra i messaggi del ticket. Se il nuovo cliente
non ha un'email, l'«Email del cliente» si svuota. Se il cliente entra nel portale clienti, vede il ticket con
oggetto, descrizione, priorità e fase: nella «Descrizione» non scrivere ciò che deve restare interno. Con l'Assistenza
clienti un ticket di un cliente con un solo progetto con assistenza si collega da solo a quel progetto e prende team,
responsabile e tempi del suo contratto.

### Prendere in carico e risolvere un ticket {permesso: helpdesk.change_ticket}

1. Apri il ticket e premi «Prendi in carico»: diventi l'assegnatario e lo segui. Se il ticket era nella prima fase
   («Nuovo») passa alla seconda («In lavorazione»). AdaBox conferma con «… preso in carico.».
2. Lavora la richiesta. La fase la cambi con «Modifica» o trascinando la scheda in [Ticket](url:helpdesk:ticket_kanban).
3. Quando hai finito premi «Risolvi»: il ticket va nella prima fase che chiude («Risolto») e AdaBox scrive la data in
   «Chiuso il». Il messaggio è «… risolto.».

«Prendi in carico» e «Risolvi» ci sono solo sui ticket aperti. Per prendere più ticket insieme, in
[Elenco](url:helpdesk:ticket_lista) spuntali e premi «Assegna a me»: cambia solo l'assegnatario, non la fase. Un
ticket si chiude anche spostandolo, in qualsiasi modo, in una fase che chiude; se il ticket ha l'«Email del cliente»,
al cliente parte la richiesta di valutazione. Per riaprirlo rimettilo in una fase aperta: «Chiuso il» si svuota,
«Riaperto il» dice quando l'hai riaperto e lo SLA riparte da quel momento, con le ore della sua priorità.

La fase «In attesa del cliente» è solo una colonna: lo SLA intanto continua a correre. Se cambi la «Priorità», la
scadenza si ricalcola con le ore della nuova priorità, sempre dall'ora di apertura (o dell'ultima riapertura) e non
da adesso: è voluto, lo SLA misura il tempo da quando il cliente ha chiesto. Così un ticket aperto ieri che diventa
«Urgente» risulta subito «scaduto», e al giro successivo parte l'avviso «ha superato» (vedi
[Gli avvisi sullo SLA](guida:helpdesk#gli-avvisi-sullo-sla)).

> **Esempio.** Ticket aperto lunedì alle 9:00 con priorità «Media»: SLA entro martedì alle 9:00. Lunedì alle 15:00 lo
> porti ad «Alta»: la scadenza diventa lunedì alle 17:00.

### Rispondere al cliente {permesso: helpdesk.view_ticket}

1. Apri il ticket. In fondo alla scheda scegli «Messaggio», scrivi la risposta, allega i file se servono e premi
   «Invia». Serve poter modificare il ticket (livello «Lavoro»): con «Sola lettura», se il ticket ha l'«Email del
   cliente», c'è solo «Nota interna».
2. Il messaggio parte per email all'«Email del cliente» e ai follower del ticket. Il cliente riceve anche i file, se
   insieme non superano 15 MB. Se il «Cliente» del ticket entra nel portale clienti, lo legge anche lì.
3. Quando il cliente risponde all'email, la sua risposta entra nel ticket come messaggio, con i suoi allegati, e i
   follower la ricevono per email.

Per scrivere ai colleghi usa «Nota interna»: il cliente non la vede mai, né per email né nel portale. Un «Messaggio»
invece lo riceve sempre anche il cliente, se il ticket ha un'email, e chi del cliente ha scritto nel ticket dal portale
clienti: a loro arriva come al cliente, con i file e senza link alle pagine di AdaBox. Se a rispondere per email a un
messaggio del ticket è un collega con «Sola lettura», la sua risposta entra come nota interna e al cliente non arriva.

Se il cliente risponde a un ticket già chiuso, per email o dal portale clienti, il ticket si riapre da solo: torna
nella prima fase aperta («Nuovo»), nel ticket compare «Il cliente ha risposto a un ticket chiuso: riaperto in …» con
la nuova scadenza, e lo SLA riparte da quel momento. Le risposte dei colleghi non riaprono il ticket.

### Scrivere gli articoli della guida {permesso: helpdesk.add_articolo}

1. In [Guida](url:helpdesk:articoli_lista) premi «Nuovo». Scrivi il «Titolo», scegli la «Categoria» e scrivi il «Testo».
2. In «Pubblicazione» spunta «Pubblicato» perché i clienti lo leggano nel portale clienti, e anche «Visibile a tutti»
   perché lo legga chiunque nella guida online, senza accesso. «Visibile a tutti» da solo non pubblica nulla.
3. Premi «Salva». Una bozza resta «Bozza»: la leggete solo voi.

Dalla lista puoi spuntare più articoli e premere «Pubblica per i clienti». Gli articoli pubblicati compaiono anche in
«Dalla guida» nei ticket e tra i suggerimenti che il cliente vede mentre scrive l'oggetto di una richiesta nel portale.
«Visite» conta ogni apertura dal portale e dalla guida online.

Ogni azienda ha la sua guida online, con i suoi articoli «Online» e la sua grafica. L'indirizzo da dare ai clienti è
nella sezione «Guida online» della scheda di ogni articolo, insieme a quello dell'articolo se è «Online»: è l'indirizzo
di AdaBox seguito da `/helpdesk/guida/?azienda=` e il numero dell'azienda. Senza il numero si apre la guida della prima
azienda.

### Leggere le valutazioni dei clienti {permesso: helpdesk.view_valutazione}

Quando un ticket con l'«Email del cliente» si chiude, il cliente riceve l'email «Com'è andata?» con un link valido 90
giorni. Sceglie da 1 a 5 stelle, può aggiungere un commento in «Vuoi aggiungere qualcosa?» e preme «Invia». Con lo
stesso link può cambiare il voto. Se il ticket si riapre e si chiude di nuovo, l'email riparte solo se il cliente non
ha ancora votato.

1. Apri [Valutazioni](url:helpdesk:valutazioni_lista): i voti più recenti sono in alto. Filtra per voto o team.
2. Il voto si vede anche nella scheda del ticket, in «Giudizio del cliente», nel gradimento di ogni team e nel numero
   «gradimento» della Dashboard.
3. Ogni voto lascia nel ticket la nota «Valutazione del cliente: …»; se il cliente lo cambia, la nota «Il cliente ha
   cambiato la valutazione: da … a …».
4. Con 1 o 2 stelle AdaBox pianifica l'attività «Richiama il cliente: valutazione …/5», di tipo «Chiamata», per
   l'assegnatario o, se manca o non è più attivo, per il primo membro attivo del team. La trovi in
   [Le mie attività](url:core:attivita). Con 4 o 5 stelle la stessa persona riceve l'email «Valutazione …/5: …». Con
   3 stelle niente.

Un voto cambiato crea l'attività o manda l'email solo quando passa da una fascia all'altra: da 4 a 1 nasce l'attività,
da 1 a 2 no, perché c'è già. La pagina dice al cliente solo ciò che succede: con 1 o 2 stelle «Ci dispiace: qualcuno
di noi ti ricontatterà presto.» se c'è qualcuno a cui dare l'attività, con 3 «Grazie per il tuo giudizio: ci aiuta a
migliorare.», con 4 o 5 «Ci fa molto piacere: lo diremo a chi ti ha seguito.» se quella persona ha un'email. Un
ticket senza assegnatario e senza team non avvisa nessuno: guarda le [Valutazioni](url:helpdesk:valutazioni_lista)
ogni tanto.

## Chiedilo ad Ada {app: ai}

Ada legge i ticket che puoi vedere: numero, oggetto, descrizione, cliente ed email, team, assegnatario, fase, priorità,
quando è stato aperto, la scadenza dello SLA e quando è stato chiuso. Legge anche team, fasi, valutazioni e articoli
della guida. Non legge la sezione «Assistenza» del ticket (progetto, tipo, canale, prima risposta) né le ore.

> **Esempio.** «Quali ticket hanno lo SLA scaduto?» · «Riassumi i ticket aperti più urgenti» · «Quali clienti hanno
> aperto più ticket?» · «Fammi un grafico dei ticket aperti per team» · «Qual è il voto medio dei clienti questo mese?»

Nella scheda di un ticket, «Riassumi con Ada» riassume la richiesta e i messaggi; «Scrivi con Ada», accanto al campo
dei messaggi, prepara una risposta che entra nel campo solo con «Usa questo testo» o «Aggiungi in fondo». Il messaggio
parte solo quando premi «Invia».

### Cercare nei messaggi dei ticket {funzione: ai.conoscenza}

Ada cerca anche nel testo dei ticket, dei messaggi e delle note che puoi vedere, per esempio «Quali clienti hanno
segnalato problemi con la stampa?».

### Farle aggiornare i ticket {funzione: ai.scritture} {permesso: helpdesk.change_ticket}

Puoi chiederle di aprire un ticket, di cambiarne priorità, fase o assegnatario, di premere «Prendi in carico» o
«Risolvi», o di assegnarti più ticket insieme: Ada prepara la modifica e la salva solo quando confermi. Non scrive
messaggi al cliente.

## Per chi amministra {permesso: helpdesk.change_team}

### Le impostazioni {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Helpdesk»:

- **Chiedi una valutazione alla chiusura**: accesa di partenza. Spenta, alla chiusura non parte nessuna email.
  Vale per l'azienda in cui lavori.
- **Indirizzo email dell'helpdesk**: vuoto di partenza. Le email nuove a questo indirizzo aprono un ticket in questa
  azienda (vedi sotto). Vale per l'azienda in cui lavori: con più aziende scrivine uno diverso per ognuna. Un
  indirizzo salvato quando valeva per tutte resta valido per ogni azienda che non ne ha salvato uno suo.
- **SLA urgente (ore)**, **SLA alta (ore)**, **SLA media (ore)** e **SLA bassa (ore)**: le ore per risolvere un ticket,
  di partenza 4, 8, 24 e 72. Valgono per l'azienda in cui lavori, per i ticket nuovi, per quelli a cui cambi la
  priorità e per quelli che si riaprono; le scadenze già calcolate restano. Se il cliente ha un contratto
  dell'Assistenza clienti, valgono i tempi del contratto.

### I ticket dalle email

Perché le email aprano i ticket, l'indirizzo dell'helpdesk (per esempio assistenza@tuaazienda.it) deve arrivare nella
casella da cui AdaBox legge le risposte ai messaggi: lo collega chi installa AdaBox. Poi scrivilo in **Indirizzo email
dell'helpdesk**.

Ogni email a quell'indirizzo che non risponde a un messaggio di AdaBox apre un ticket nell'azienda di quell'indirizzo:
l'oggetto dell'email diventa l'«Oggetto», chi scrive diventa l'«Email del cliente» e, se tra i contatti attivi di
quell'azienda c'è qualcuno con quell'email, il «Cliente». Il testo e gli allegati diventano il primo messaggio del
ticket. Il ticket va al team scelto dall'Assistenza clienti o, se non c'è, al primo team creato, saltando i team fatti
solo di persone che non lavorano in quell'azienda; i membri del team ricevono il messaggio. Se più aziende hanno lo
stesso indirizzo, il ticket va a quella in cui chi scrive è tra i contatti, altrimenti alla prima.

### I team

1. Apri [Team](url:helpdesk:team_lista) e premi «Nuovo».
2. Scrivi il «Nome» e scegli i «Membri».
3. Premi «Salva».

I membri di un team diventano follower di ogni ticket nuovo del team e ricevono per email i suoi messaggi. Se cambi il
team di un ticket, anche i membri del nuovo team lo seguono; quelli del team di prima restano. All'installazione c'è
il team «Assistenza», senza membri. I team sono gli stessi per tutte le aziende: per i ticket dalle email di
un'azienda conta chi c'è dentro (vedi sopra).

### Le fasi {permesso: helpdesk.change_faseticket}

Apri [Fasi](url:helpdesk:fasi_lista), premi «Nuovo» e scrivi «Nome», «Ordine» e, per le fasi finali, spunta «Chiude
il ticket».

All'inizio ci sono «Nuovo» (10), «In lavorazione» (20), «In attesa del cliente» (30) e «Risolto» (40, chiude). I
ticket nuovi partono dalla fase con l'«Ordine» più basso; «Prendi in carico» porta dalla prima alla seconda fase
aperta; «Risolvi» porta alla prima fase che chiude. Una fase con dei ticket non si elimina.

### Le categorie della guida {permesso: helpdesk.add_categoriaarticolo}

Apri [Categorie della guida](url:helpdesk:categorie-guida_lista). Ogni categoria ha «Nome», «Descrizione» e «Ordine»:
nel portale e nella guida online gli articoli si raggruppano per categoria, quelli senza categoria in «Altri
articoli».

### Il numero dei ticket {permesso: core.change_sequenza}

Dal menu con il tuo nome apri «Impostazioni», poi «Numerazioni»: la riga `helpdesk.ticket` decide il numero dei ticket
nuovi. Di partenza è TK/anno/numero a cinque cifre, e il numero riparte ogni anno.

### Gli avvisi sullo SLA

Ogni ora AdaBox controlla i ticket aperti e manda due email, una volta ciascuna: «sta per superare» quando mancano
meno di 2 ore alla scadenza dello SLA, «ha superato» quando la scadenza è passata. L'email va all'assegnatario; se il
ticket non ce l'ha, o l'assegnatario non è più attivo o non ha l'email, va ai membri attivi del team. Un ticket senza
nessuno dei due non avvisa nessuno finché non ha un team o un assegnatario: tienili d'occhio con il numero «da
assegnare» della Dashboard. Gli avvisi ripartono se cambia la priorità o se il ticket si riapre.

I testi delle email sono i modelli «Avviso interno di SLA in scadenza», «Richiesta di valutazione alla chiusura» e
«Avviso interno di una valutazione buona», in [Modelli email](url:automazioni:modelli).

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per l'Helpdesk decide che cosa si fa.

- **Sola lettura**: vede ticket, grafico, articoli della guida e valutazioni. Non apre e non cambia i ticket e non
  scrive articoli. Nella scheda di un ticket con l'«Email del cliente» scrive solo «Nota interna»: al cliente non
  scrive.
- **Lavoro**: apre i ticket, li prende in carico, li assegna, cambia fase e priorità e li risolve; risponde al
  cliente con un «Messaggio»; scrive e pubblica gli articoli della guida. Non elimina ticket e articoli e non gestisce
  team, fasi e categorie.
- **Responsabile**: può fare tutto: anche team, fasi e categorie della guida, ed eliminare ticket, articoli e
  valutazioni.

All'installazione tutte le persone attive ricevono il livello «Lavoro», tranne chi ha un ruolo: per loro vale il
livello del ruolo.
