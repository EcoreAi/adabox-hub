Con le Chat AI esterne usi i dati di AdaBox dalla chat che hai già, Claude, ChatGPT, Gemini o Le Chat, con il tuo
abbonamento. La chat legge soltanto, e solo ciò che in AdaBox puoi vedere tu, con i tuoi permessi di quel momento: non
crea, non modifica e non elimina niente.

> **Esempio.** Marta usa Claude. In «Le mie chat AI» copia l'indirizzo e lo aggiunge a Claude come connettore. Claude
> la porta su AdaBox: lei sceglie «Solo queste app», spunta Vendite e preme «Consenti la lettura». Da lì chiede a
> Claude quali ordini di Rossi sono ancora da consegnare, e Claude legge gli ordini che Marta vede in AdaBox.

## Le pagine

- [Le mie chat AI](url:connettore_ai:mie): la pagina di chi collega la sua chat, anche nel menu con il tuo nome. In
  «Indirizzo da incollare nella chat» c'è l'indirizzo di AdaBox da dare alla chat, lo stesso per tutti, con le
  indicazioni per Claude, ChatGPT, Le Chat e Gemini. In «Chat collegate» ci sono le tue: il fornitore, l'azienda, le app
  che può leggere («tutte le app che vedi» o solo quelle scelte), quando l'hai collegata, l'ultimo uso con il numero di
  chiamate (o «mai usata») e il pulsante «Scollega». Al posto del fornitore, una chat con un indirizzo di ritorno
  aggiunto a mano ha il nome che dichiara o, se non ne ha, il dominio del suo indirizzo; un programma sul tuo computer
  è «Programma sul tuo computer». Vedi solo le tue, e solo nelle aziende che hanno acceso il collegamento.
- [Collegamenti](url:connettore_ai:collegamenti_lista): le chat collegate da tutte le persone dell'azienda, anche quelle
  già scollegate, con «Persona», «Fornitore», «Chat», «Collegata il», «Ultimo uso» e «Scollegata il». Si filtrano per
  fornitore, persona e data di scollegamento e si raggruppano per persona o fornitore. Nella scheda ci sono anche
  «Solo queste app» (vuoto vuol dire tutte), «Scollegata da» e, se la chat è ancora collegata, il pulsante «Scollega».
  I collegamenti non si creano e non si modificano a mano: nascono dal consenso di chi collega la sua chat.
- [Chiamate](url:connettore_ai:chiamate_lista): ogni lettura chiesta da una chat, con «Il», «Persona», «Collegamento»,
  «Strumento» (la lettura chiesta, con il titolo che mostra la chat, per esempio «Cerca nei dati»), «Vista» (la lista
  letta), «Esito» («Fatta», «Errore» o «Rifiutata»), «Durata (ms)» e «Dati personali protetti». Nella scheda c'è il
  «Motivo» di un rifiuto o di un errore. Non ci sono mai i valori chiesti né quelli restituiti.
- [Chat conosciute](url:connettore_ai:client_lista): le chat che si sono presentate ad AdaBox, per tutte le aziende, con
  «Nome dichiarato», «Fornitore», «Tipo» («Documento pubblico», «Registrata da sé» o «Credenziali create a mano»),
  «Vista la prima volta», «Ultimo uso» e «Revocata il» (le credenziali create a mano e poi revocate). «Ultimo uso» è
  l'ultima volta che qualcuno l'ha collegata o che una chat collegata ha chiesto qualcosa ad AdaBox. Nascono da sole
  quando una chat si presenta e non si modificano.
- [Credenziali per Gemini Enterprise](url:connettore_ai:credenziali): ciò che serve a chi amministra Gemini Enterprise
  per aggiungere AdaBox, e in «Credenziali già create» quelle create finora, da revocare (vedi
  [Collegare Gemini Enterprise](guida:connettore_ai#collegare-gemini-enterprise)). La vede solo il Global Admin.
- [Programmi e indirizzi ammessi](url:connettore_ai:ammessi): quali altre chat e programmi possono collegarsi, oltre a
  Claude, ChatGPT, Gemini e Le Chat, per tutte le aziende (vedi
  [Programmi e indirizzi ammessi](guida:connettore_ai#programmi-e-indirizzi-ammessi)). La vede solo il Global Admin.

## Che cosa legge la chat

La chat collegata può chiedere ad AdaBox solo delle letture, le stesse che usa Ada:

- le app che vedi, con le loro sezioni;
- le liste delle app: cercare, aprire un record, contare e sommare, per esempio gli ordini di un cliente o il totale
  delle fatture del mese;
- le misure aziendali, come fatturato, scaduto, ordinato, scorte e appuntamenti, con la stessa definizione che usa Ada;
- la data e l'ora.

I risultati portano i link ai record: si aprono in AdaBox, dove serve accedere.

### Documenti e note {funzione: ai.conoscenza}

La chat legge anche il testo dei documenti, delle note e dei messaggi dei record, e le righe dei fogli Excel e CSV dei
[Documenti](url:documenti:archivio). Con «Solo queste app» legge i documenti solo se tra le app hai spuntato anche i
Documenti, e le note solo dei record delle app scelte.

### I limiti

- Legge con i tuoi permessi di ogni momento: campi nascosti al tuo ruolo e dati sensibili restano fuori, come per Ada.
  Se ti tolgono il permesso di collegare o l'azienda, se il tuo utente viene disattivato o se l'azienda spegne il
  collegamento, la chat smette subito di leggere e AdaBox la scollega. Non riprende da sola se il permesso torna o se
  l'azienda riaccende il collegamento: per usarla di nuovo collegala da capo.
- Legge solo nell'azienda scelta nel consenso, mai più aziende insieme.
- Con «Solo queste app» legge solo quelle. Per un'altra app AdaBox risponde alla chat «Questa app non è tra quelle
  comprese nel collegamento: l'utente può aggiungerla ricollegando adabox.»
- Le app riservate e le cartelle dei Documenti riservate per l'assistente non escono mai: AdaBox le toglie dai
  risultati e, se la chat le chiede, risponde «Fonte riservata: si consulta solo dentro adabox, con modelli locali.»
  Vale anche per le liste di altre app che mostrano nomi e percorsi dei file dei Documenti, come «File allineati» e
  «Collegamenti» di SharePoint: la chat non apre un record che porta a una cartella riservata (un collegamento anche
  quando la cartella riservata sta dentro la sua) e non cerca né conta in quella lista finché ce n'è uno.
- Non cerca sul web, non usa i modelli di Ada né i sistemi esterni collegati ad Ada, non legge le tue chat con Ada. Le
  letture spente da chi amministra in [Strumenti](url:ai:strumenti), e quelle che la licenza dell'assistente non
  comprende, non ci sono.
- Ciò che la chat legge arriva al suo fornitore e resta nella cronologia di quella chat: scollegarla ferma le letture
  nuove, non cancella quelle già fatte.

### I dati personali

Se chi amministra ha acceso la protezione dei dati personali, nomi, codici fiscali, IBAN ed email arrivano alla chat
come segnaposto, per esempio `[FULLNAME_1]`, e nella chat si leggono così. Puoi usarli anche nelle domande, per esempio
chiedendo le fatture di `[FULLNAME_1]`: AdaBox li riconosce anche giorni dopo, perché per quella chat collegata restano
sempre gli stessi. È una protezione, non un anonimato: il resto del testo esce com'è. Se il servizio che protegge i
dati non risponde non esce niente, e AdaBox risponde alla chat «Il servizio che protegge i dati personali non
risponde: per sicurezza non è uscito nessun dato. Riprova tra poco.» Se chi amministra ha acceso la protezione senza
configurare il servizio, non esce niente finché non lo configura, e la chat riceve «Il servizio che protegge i dati
personali non è configurato: per sicurezza non è uscito nessun dato.» con l'impostazione che manca.

## Come si fa

### Collegare la tua chat {permesso: connettore_ai.add_chatcollegata}

1. Apri [Le mie chat AI](url:connettore_ai:mie) e copia l'indirizzo in «Indirizzo da incollare nella chat».
2. Nella chat aggiungi un connettore personalizzato con quell'indirizzo. Sotto l'indirizzo la pagina dice dove si fa in
   Claude, ChatGPT, Le Chat e Gemini; per Claude c'è anche il link «apri Claude con l'indirizzo già scritto». In alcuni
   piani aziendali delle chat il connettore lo aggiunge prima chi amministra la chat.
3. La chat ti porta su AdaBox. Se serve accedi come sempre (vedi [Entrare](guida:adabox#entrare)): si apre la pagina
   «Collegare … ad adabox?». Consenti solo se il collegamento l'hai avviato tu, adesso: se la pagina si è aperta da un
   link ricevuto, premi «Annulla».
4. Se lavori per più aziende scegli l'«Azienda». In «Che cosa può leggere» lascia «Tutte le app che vedo, anche
   documenti e note», oppure scegli «Solo queste app» e spunta quelle che servono. Un'app che vedi solo in alcune
   aziende ha accanto «(solo in …)» con i loro nomi: se la spunti per un'altra azienda, AdaBox te lo dice e non collega.
5. Premi «Consenti la lettura»: torni alla chat, che da lì legge AdaBox. In AdaBox la trovi in «Chat collegate».

Con «Annulla» non si collega niente. Se invece compare «Non puoi collegare questa chat», la pagina dice perché:
l'azienda non ha acceso il collegamento (lo accende chi amministra AdaBox) oppure il tuo utente non ha il permesso.
«Collegamento non riuscito» vuol dire che la richiesta arrivata dalla chat non va bene per questa AdaBox e non è
partito niente: riprova dalla chat e, se si ripete, passa il messaggio a chi amministra AdaBox. Se sotto l'indirizzo
compare l'avviso che non è https, le chat lo rifiutano: chiedi a chi ha installato AdaBox.

Un collegamento vale per te, per una chat e per l'azienda scelta. Per cambiare le app collega di nuovo la chat per la
stessa azienda: il collegamento nuovo, con il nuovo consenso, prende il posto di quello di prima, che AdaBox scollega
da solo. La stessa chat collegata per un'altra azienda invece si aggiunge in «Chat collegate» e non tocca le altre.

### Scollegare una chat {permesso: connettore_ai.add_chatcollegata}

1. In [Le mie chat AI](url:connettore_ai:mie), in «Chat collegate», premi «Scollega» accanto alla chat e conferma.
2. AdaBox conferma con «… scollegata: da adesso non legge più niente. Per pulizia toglila anche dall'elenco dei
   connettori della chat.» Da quel momento la chat non legge più niente.
3. Togli il connettore anche dalla chat, come dice il messaggio.

Ciò che la chat ha già letto resta nella sua cronologia. Una chat che non usi per 90 giorni si scollega da sola: per
usarla di nuovo collegala da capo. AdaBox la scollega da sola anche quando vede usare due volte le stesse credenziali
della chat, segno che qualcuno le ha copiate, quando non potresti più collegarla (vedi
[I limiti](guida:connettore_ai#i-limiti)) e quando chi amministra AdaBox non ammette più il programma sul tuo computer o
l'indirizzo con cui si è collegata.

### Scollegare la chat di un collega {permesso: connettore_ai.delete_chatcollegata}

1. Apri [Collegamenti](url:connettore_ai:collegamenti_lista) e la riga del collegamento: se servono, filtra per
   «Persona» o «Fornitore».
2. Premi «Scollega». AdaBox conferma con «… scollegata il … alle …: i suoi token non valgono più.»
3. In «Scollegata da» resta il tuo nome.

Il pulsante c'è solo sui collegamenti ancora attivi. Per togliere a una persona anche i collegamenti futuri togli il
permesso dal suo ruolo, in «Utenti e ruoli»: le sue chat smettono subito di leggere e AdaBox le scollega alla prima
lettura che chiedono o, al più tardi, entro un'ora. Se il permesso torna, le deve collegare di nuovo.

### Controllare che cosa leggono le chat {permesso: connettore_ai.view_chiamata}

1. Apri [Chiamate](url:connettore_ai:chiamate_lista): le più recenti sono in alto.
2. Filtra per «Esito», «Strumento», «Persona» o data, oppure raggruppa per persona, strumento, esito o mese. Nel
   filtro e nei gruppi lo strumento ha il suo nome tecnico, per esempio cerca_record per «Cerca nei dati».
3. Apri una chiamata per leggere il «Motivo» di un rifiuto o di un errore: «parametri non validi», «app fuori dal
   collegamento», «fonte riservata», «errore dello strumento», «protezione dei dati personali non disponibile» (il
   servizio non risponde) o «protezione dei dati personali non configurata».

«Dati personali protetti» conta quanti dati sono usciti come segnaposto. Le chiamate restano un anno, poi si
cancellano da sole.

### Collegare Gemini Enterprise {se: connettore_ai.global_admin}

Gemini Enterprise non si registra da solo: chi lo amministra inserisce a mano gli indirizzi e le credenziali di AdaBox.

1. Apri [Credenziali per Gemini Enterprise](url:connettore_ai:credenziali). In «Che cosa inserire in Gemini
   Enterprise» ci sono «Indirizzo del server MCP», «Authorization URL», «Token URL» e «Scopes».
2. Premi «Crea le credenziali» e conferma.
3. In «Credenziali create» copia «Client ID» e «Client secret» nella console di Gemini Enterprise, dove scegli
   l'autenticazione OAuth 2.0 con il supporto PKCE attivo. Il segreto si vede solo adesso: se lo perdi, crea
   credenziali nuove e revoca quelle di prima.
4. Poi ogni persona collega la sua chat con il suo utente di AdaBox e dà il suo consenso, come in
   [Collegare la tua chat](guida:connettore_ai#collegare-la-tua-chat).

Le credenziali valgono per tutte le aziende, per questo le crea e le revoca solo il Global Admin, e compaiono in
[Chat conosciute](url:connettore_ai:client_lista) come «Credenziali create a mano». Restano valide finché non le
revochi: in «Credenziali già create» premi «Revoca» accanto al loro identificativo e conferma. Da quel momento Gemini
Enterprise non le può più usare e le chat collegate con quelle credenziali si scollegano subito; la riga resta, con
«revocate il» e la data.

## Chiedilo ad Ada {app: ai}

Ada non legge collegamenti, chiamate e chat conosciute: per quelli apri le pagine qui sopra. Risponde però, da questa
guida, alle domande su come si collega o si scollega una chat.

> **Esempio.** «Come collego Claude ad AdaBox?» · «Come scollego ChatGPT?» · «Che cosa può leggere una chat
> collegata?»

Le chat esterne usano le stesse letture di Ada, con le stesse regole: ciò che Ada non ti mostra non lo legge nemmeno la
chat collegata. In più la chat esterna non scrive mai e non legge le fonti riservate, che Ada consulta solo con i
modelli locali.

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Connettore AI»:

- **Le persone di questa azienda possono collegare adabox alle chat AI esterne**: spenta di partenza. Accesa, chi ha
  il permesso collega la sua chat, e i dati che vede arrivano al fornitore della chat che usa. Spegnerla scollega
  subito tutte le chat collegate nell'azienda: in [Collegamenti](url:connettore_ai:collegamenti_lista) restano come
  scollegate, senza «Scollegata da». Se la riaccendi, ognuno collega di nuovo la sua chat e dà un consenso nuovo.
  Vale per l'azienda in cui lavori.
- **Proteggi i dati personali verso le chat esterne**: spenta di partenza. Accesa, nomi, codici fiscali, IBAN ed email
  escono come segnaposto (vedi [I dati personali](guida:connettore_ai#i-dati-personali)). Serve il servizio di
  protezione dei dati personali dell'assistente, quello di «URL del servizio di protezione dei dati personali» nella
  scheda «Assistente AI»: senza, ogni lettura finisce in errore con il «Motivo» «protezione dei dati personali non
  configurata» e non esce niente, e l'aiuto sotto l'impostazione lo ricorda. Vale per l'azienda in cui lavori.

Le chat raggiungono AdaBox solo se è raggiungibile da internet in https: lo prepara chi installa AdaBox. Senza una
licenza valida dell'assistente, o con l'Assistente AI o questa app spenti, il collegamento non risponde e «Le mie chat
AI» dice «Il collegamento alle chat AI esterne non è attivo su questa istanza.» In questo caso le chat collegate non si
scollegano: quando tutto torna attivo riprendono a leggere, se nel frattempo non sono scadute.

### Programmi e indirizzi ammessi {se: connettore_ai.global_admin}

Valgono per tutte le aziende, e per questo li cambia solo il Global Admin, in
[Programmi e indirizzi ammessi](url:connettore_ai:ammessi):

- **Ammetti i programmi sul computer dell'utente (Claude Code, Gemini CLI)**: spenta di partenza. Accesa, si collegano
  anche i programmi che girano sul computer della persona, non solo le chat sul sito dei fornitori.
- **Altri indirizzi di ritorno ammessi**: vuoto di partenza. AdaBox ammette già le chat di Claude, ChatGPT, Gemini e
  Le Chat; qui se ne aggiungono altre, con gli indirizzi che indica il loro fornitore. Un indirizzo di ritorno riceve
  l'accesso ai dati: aggiungi solo fornitori di cui ti fidi.

Quando premi «Salva», le chat già collegate con ciò che non è più ammesso si scollegano subito, in tutte le aziende:
quelle dei programmi sul computer se hai spento la prima voce, e quelle con un indirizzo che hai tolto dalla seconda
(AdaBox guarda tutti gli indirizzi che la chat ha dichiarato: basta che ne manchi uno). Il messaggio dice quante sono,
e in [Collegamenti](url:connettore_ai:collegamenti_lista) hanno il tuo nome in «Scollegata da». Se poi li ammetti di
nuovo, ognuno collega da capo la sua chat e dà un consenso nuovo.

### Pulizia e limiti

Ogni giorno il lavoro pianificato «Pulizia di codici e token scaduti delle chat AI esterne» toglie ciò che è scaduto,
segna come scollegati i collegamenti che nessuno usa da 90 giorni (senza «Scollegata da»), toglie le chat che si sono
registrate da sole e in 7 giorni nessuno ha collegato, e cancella le chiamate più vecchie di un anno. Ogni ora il
lavoro pianificato «Revoca dei collegamenti alle chat AI esterne non più ammessi» scollega, sempre senza «Scollegata
da», le chat di chi non potrebbe più collegarle: permesso tolto dal ruolo, azienda tolta alla persona o disattivata,
utente disattivato. Ogni collegamento fa al massimo 120 letture al minuto: oltre, la chat deve aspettare un minuto.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per le Chat AI esterne decide che cosa si fa.

- **Sola lettura**: niente, l'app non compare.
- **Lavoro**: collega e scollega le proprie chat da «Le mie chat AI», se l'azienda ha acceso il collegamento.
- **Responsabile**: in più vede i collegamenti di tutti e li scollega, vede le chiamate e le chat conosciute.

Chi ha un ruolo riceve il livello del ruolo: con «Lavoro» può collegare la sua chat appena l'azienda accende il
collegamento. Le persone esterne, come i clienti del portale, non collegano chat qualunque sia il loro livello. Le
credenziali per Gemini Enterprise e i programmi e gli indirizzi ammessi valgono per tutte le aziende: li cambia solo il
Global Admin, qualunque sia il livello degli altri.
