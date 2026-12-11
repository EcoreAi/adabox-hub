Con le Automazioni AdaBox fa da solo le cose che si ripetono: quando succede qualcosa (una scadenza non pagata, un
ticket nuovo, un preventivo senza risposta) e valgono le condizioni che hai scelto, manda un'email da un modello, dà
un'attività a un collega, scrive una nota o cambia il record. Ogni regola si legge come una frase: quando, se, allora.

> **Esempio.** Con la regola pronta «Sollecito gentile dopo 7 giorni», quando «Una scadenza non è stata pagata da 7
> giorni» AdaBox manda il modello «Sollecito gentile» al cliente. La fattura 12/2026 di Rossi Srl scadeva il 1°
> novembre e non è pagata: l'8 novembre, al primo controllo dopo le 8, Rossi riceve l'email «Sollecito di pagamento:
> Fattura 12/2026». Nei messaggi della fattura resta «Email «…» inviata a … dalla regola «…».», nello Storico c'è la
> riga «Fatta», e quella scadenza non riceve un secondo sollecito da questa regola.

## Le pagine

- [Regole](url:automazioni:regole): le regole dell'azienda, una scheda ciascuna, con «Accesa» o «Spenta», il quando,
  le azioni, quante volte ha agito, quante «con errori» e l'ultima volta. Sotto c'è «Regole pronte»: regole già
  scritte, da creare con un clic. Ci sono solo quelle sui record che vedi, delle app installate.
- [Modelli email](url:automazioni:modelli): i testi delle email. In alto, divisi per app, quelli che le app mandano da
  sole (per esempio l'invio della fattura al cliente o gli avvisi dell'Helpdesk): quelli che l'azienda ha cambiato
  hanno «Personalizzato». In «Per le automazioni» ci sono i modelli che le regole possono mandare, ognuno con il tipo
  di record su cui si usa.
- [Storico](url:automazioni:storico): «Tutto quello che le regole hanno fatto», dal più recente: per ogni volta il
  record, la regola, data e ora e l'esito di ogni azione. I filtri sono «Tutte», «Fatta», «Con errori» e «Saltata»;
  50 righe per pagina, con «Più recenti» e «Meno recenti». Sui record che non vedi c'è «un record che non puoi
  vedere», senza link e senza il dettaglio delle azioni.

Aprendo una regola vedi «Quando», «Se» («Sempre» se non ha condizioni) e «Allora», con i permessi di chi agisce («Le
azioni sui record usano i permessi di …, che ha salvato la regola per ultimo.»), il riquadro «Prova senza
conseguenze», il pulsante per accenderla o spegnerla e le «Ultime esecuzioni», le 30 più recenti.

## Come si fa

### Usare una regola pronta {permesso: automazioni.add_regola}

1. In [Regole](url:automazioni:regole), sotto «Regole pronte», scegli la regola e premi «Usa questa». Ci sono, per
   esempio, «Promemoria prima della scadenza», «Sollecito gentile dopo 7 giorni», «Secondo sollecito dopo 30 giorni»,
   «Avviso sui ticket urgenti», «Richiamare dopo il preventivo» e «Rinnovo dei contratti».
2. AdaBox crea la regola spenta, con i suoi modelli di email in [Modelli email](url:automazioni:modelli), e dice
   «Regola creata, ancora spenta: guardala e accendila quando sei pronto.». Dove la regola parla di te (l'email del
   ticket urgente, l'attività di chiamare il cliente) c'è chi ha premuto «Usa questa».
3. Leggi la regola, cambia con «Modifica» ciò che non ti va, poi provala e accendila (vedi sotto).

Ogni «Usa questa» crea una regola nuova. I modelli di email invece li crea solo la prima volta: dopo, la regola
nuova usa quelli che ci sono già in [Modelli email](url:automazioni:modelli), anche se li hai cambiati.

### Creare una regola {permesso: automazioni.add_regola}

1. In [Regole](url:automazioni:regole) premi «Nuova regola» e scrivi il «Nome della regola».
2. In «Quando» scegli che cosa deve succedere: ci sono solo i tipi di record che vedi. Per gli eventi a tempo scrivi
   anche i giorni, per esempio «da 7 giorni» o «tra 3 giorni al massimo»: AdaBox propone un numero, che puoi cambiare.
3. In «Se» premi «Aggiungi una condizione» per ogni condizione: un dato del record, un confronto («è almeno», «è al
   massimo», «è uguale a», «contiene», «non contiene», «è vero», «non è vero», «è», «non è») e il valore. Devono valere
   tutte; senza condizioni la regola agisce sempre. Il testo si confronta senza badare a maiuscole e minuscole.
4. In «Allora» aggiungi una o più azioni con i pulsanti. Nei testi puoi mettere i dati del record, elencati sotto i
   pulsanti in «Nei testi puoi usare»: per esempio `{{ cliente }}` diventa il nome del cliente.
5. Premi «Salva». La regola si salva spenta: AdaBox dice «Regola «…» salvata.». Da quel momento agisce con i tuoi
   permessi (vedi sotto), anche se l'aveva scritta un altro.

Cambiare il «Quando» toglie le condizioni e le azioni già scritte. Al massimo si mettono 10 condizioni e 10 azioni.
Se cambi il «Quando» o i giorni di una regola accesa, AdaBox la spegne: «Hai cambiato il quando: la regola è spenta,
ricontrolla e riaccendila.».

#### Che cosa può succedere

Gli eventi sono divisi per tipo di record e ci sono solo quelli delle app installate e dei record che vedi:

- **Fattura**: «Una fattura viene emessa», «Una fattura è incassata tutta», «Una scadenza non è stata pagata» (a
  tempo), «Una scadenza si avvicina» (a tempo).
- **Ticket**: «Si apre un ticket», «Un ticket viene assegnato», «Un ticket viene chiuso», «Un ticket supera il tempo
  di risposta» (a tempo), «Un ticket è ancora aperto» (a tempo).
- **Preventivo o ordine**: «Un ordine viene confermato», «Un preventivo inviato sta per scadere» (a tempo), «Un
  preventivo inviato resta senza risposta» (a tempo).
- **Opportunità**: «Arriva una nuova opportunità», «Un'opportunità è vinta», «Un'opportunità è persa», «Un'opportunità
  ha passato la chiusura prevista» (a tempo).
- **Attività**: «Si crea un'attività», «Un'attività è in ritardo» (a tempo).
- **Contratto di assistenza**: «Un contratto sta per scadere» (a tempo).
- **Compito di progetto**: «Un compito è completato», «Un compito è in ritardo» (a tempo).
- **Gli altri elenchi delle app** (contatti, resi, note spese…): «Nasce un record: …», «Cambia un record: …» (a ogni
  salvataggio, anche se cambia un solo campo) e, se il record ha uno stato, «Cambia lo stato: …».

Non ci sono gli elenchi tecnici o che scrive il sistema da solo, come i webhook e le consegne dei Connettori, le quote
degli utenti dei Documenti, i file allineati con SharePoint o le importazioni della Banca, e nemmeno un secondo gruppo
per i contratti di assistenza, che hanno già il loro. Le regole salvate prima su questi elenchi continuano ad agire, e
aprendole con «Modifica» il loro «Quando» c'è ancora.

Gli eventi che non sono a tempo fanno agire la regola pochi secondi dopo il salvataggio del record, chiunque l'abbia
fatto, anche Ada. Gli eventi a tempo li controlla AdaBox ogni ora, dalle 8 di mattina in poi; solo «Un ticket supera il
tempo di risposta» anche di notte. Su ogni record e scadenza una regola a tempo agisce una volta sola, al massimo 100
volte a ogni controllo: le altre al controllo dopo. «Un ticket è ancora aperto» riparte se il ticket viene riaperto, e i
giorni si contano dalla riapertura. «Un preventivo inviato sta per scadere» e «Un preventivo inviato resta senza
risposta» non agiscono sui preventivi che il cliente ha già accettato o rifiutato online. Nella seconda i giorni si
contano dall'ultimo invio (**Inviato il** nella scheda del preventivo), e ogni volta che lo rimandi la regola riparte;
per i preventivi inviati prima che le Vendite segnassero l'invio, i giorni si contano dalla data del documento e la
regola riparte se il preventivo cambia data. Le azioni di una regola non fanno scattare altre regole. Una regola
appena salvata o accesa agisce sui salvataggi al più tardi dopo 10 secondi.

#### Che cosa può fare

- «Manda un'email»: manda un modello al cliente o al contatto del record, a una persona del record (il commerciale,
  chi ha il ticket o l'attività…), a «Una persona precisa» oppure a «Un indirizzo email». Vedi sotto.
- «Crea un'attività»: dà a una persona del record, o a «Una persona precisa», un'attività del tipo scelto, con il testo
  di «Che cosa deve fare» e la scadenza tra i giorni di «entro giorni» (0 è oggi). La persona la trova in
  [Le mie attività](url:core:attivita).
- «Scrivi una nota»: il testo resta tra i messaggi della scheda del record.
- «Assegna»: assegna il record alla persona scelta: il ticket, l'opportunità, il preventivo o l'attività diventa suo.
  Succede quello che succede assegnando dalla scheda: un'attività, per esempio, la segue chi la riceve, che trova nei
  messaggi la nota «Attività assegnata a @…» con la sua menzione.
- «Cambia un campo»: mette al valore scelto o scritto uno dei campi che si cambiano dal form della scheda. Non ci
  sono i collegamenti ad altri record, lo stato (si cambia con i pulsanti, come «Emetti») e i campi in sola lettura.
  Su un record che dalla scheda non si modifica più, come una fattura emessa, l'azione salta.
- «Premi un bottone»: preme uno dei pulsanti della scheda del record, per esempio «Prendi in carico» o «Emetti».
  Lo preme solo se in quel momento la scheda lo offre: «Emetti» su una fattura già emessa salta. Non ci sono i
  pulsanti che prima di partire chiedono di scrivere qualcosa, come «Rifiuta» con il motivo.
- «Chiama un webhook»: manda i dati del record all'indirizzo scritto, per un altro programma. L'indirizzo comincia
  con https:// ed è raggiungibile da internet, senza porta, nome utente o password: gli indirizzi della rete interna
  non sono ammessi, e lo Storico lo dice. Con il «Segreto per la firma (facoltativo)» la chiamata arriva firmata, così
  chi la riceve sa che viene da AdaBox.

«Assegna», «Cambia un campo» e «Premi un bottone» ci sono solo dove li potresti usare tu dalla scheda: se non modifichi
quel tipo di record, o il tuo ruolo ha il campo in sola lettura, AdaBox dice che non si assegna, che non ha campi da
cambiare o che non ha pulsanti quando aggiungi l'azione. Nei testi di attività, note e campi valgono i dati del record
e, come nelle email, `{{ azienda }}`, `{{ marchio }}` e `{{ sito }}`.

#### Con i permessi di chi l'ha salvata

«Manda un'email», «Crea un'attività», «Scrivi una nota», «Assegna», «Cambia un campo», «Premi un bottone» e «Chiama un
webhook» agiscono come se le facesse dalla scheda chi ha salvato la regola per ultimo: deve essere attivo, lavorare
nell'azienda e poter vedere il record (per «Assegna» e «Cambia un campo» anche modificarlo; per «Premi un bottone»
poter usare quel pulsante). Se non può, l'azione salta e lo Storico dice perché, per esempio «…, che ha salvato la
regola per ultimo, non può vedere questo record». Chi salva di nuovo la regola la fa agire con i suoi permessi. Le
regole scritte prima che AdaBox tenesse conto di chi le salva agiscono con i permessi di chi le aveva create.

### Mandare un'email con i dati del record {permesso: core.change_modelloemail}

1. In [Modelli email](url:automazioni:modelli), in fondo, scegli su che tipo di record si usa (per esempio
   «Fattura») e premi «Nuovo modello». Dalla regola ci arrivi anche con «Crealo in una nuova scheda», quando per quel
   tipo di record non c'è ancora un modello: tornando alla regola, il modello nuovo è già nell'elenco.
2. Scrivi «Nome del modello», «Oggetto» e «Testo». Per mettere un dato clicca il suo nome sotto «Clicca per inserire
   nel testo»: nel testo compare, per esempio, `{{ cliente }}`. A destra l'anteprima mostra l'email con valori
   d'esempio; un nome scritto male è segnalato con «Questi campi non esistono: …».
3. Premi «Salva»: «Modello salvato.». Riaprendo il modello, «Manda a me una prova» ti manda l'email con i valori
   d'esempio, al tuo indirizzo e a nessun altro (se il tuo utente non ha un'email: «Il tuo utente non ha un indirizzo
   email.»).
4. Nella regola premi «Manda un'email», scegli il modello e a chi va.

Quando la regola agisce, nei messaggi del record resta «Email «…» inviata a … dalla regola «…».». Se il destinatario
non ha un indirizzo, l'azione salta con «Il destinatario non ha un indirizzo email». Nelle fatture, «Data della
scadenza», «Importo della scadenza» e «Giorni di ritardo» si riempiono solo con «Una scadenza non è stata pagata» e
«Una scadenza si avvicina»: con gli altri eventi non sono in «Nei testi puoi usare», e la regola non si salva se un
testo o il modello dell'email li usa (per il modello: «Il modello «…» usa {{ … }}, che con «…» resta vuoto: scegli un
altro modello.»). L'editor del modello lo ricorda sotto i campi.

Allo stesso modo cambi i testi che le app mandano da sole: apri il modello, cambia oggetto e testo e premi «Salva».
Alcuni campi sono necessari e AdaBox non salva senza: «Il testo deve contenere {{ … }}: senza, chi riceve l'email non
può proseguire.». «Ripristina il testo originale» torna al testo dell'app; per i modelli delle regole c'è invece
«Elimina il modello», che non si può usare finché una regola lo manda («Lo usa la regola «…»: cambiala prima di
eliminare il modello.»).

### Provare e accendere una regola {permesso: automazioni.change_regola}

1. Apri la regola e, in «Prova senza conseguenze», premi «Prova»: vedi che cosa farebbe su un record vero, con il
   testo delle email, senza mandare né scrivere nulla. Un'azione che salterebbe compare con il motivo.
2. Premi «Accendi la regola». AdaBox dice «Regola «…» accesa.».
3. Se la regola è a tempo e ci sono già dei record che la riguardano, AdaBox li elenca («In questo momento la regola
   riguarda già … record.») e chiede: «Solo da ora in poi», e quei record restano fuori, oppure «Anche su questi», e
   partono al prossimo controllo, al massimo 100 per volta.

«Prova» usa solo i record che vedi. Le regole a tempo provano sul primo record in attesa; se non ce n'è nessuno: «Al
momento non c'è nessun record su cui provarla.». Le altre provano sul record più recente per cui le condizioni
valgono, tra gli ultimi 200 di quel tipo. Se non valgono per nessuno, AdaBox lo dice («Le condizioni non valgono per
nessuno degli ultimi 200 record: adesso la regola non farebbe nulla.») e mostra che cosa farebbe sull'ultimo record se
valessero.

### Capire perché una regola non è partita {permesso: automazioni.view_regola}

1. Apri la regola: deve essere «Accesa». Se c'è «Questa regola usa un modulo non più attivo: non scatta.», l'app
   dell'evento non è più attiva.
2. Guarda le «Ultime esecuzioni» o lo [Storico](url:automazioni:storico) con il filtro «Con errori» o «Saltata». Sotto
   ogni riga c'è l'esito di ogni azione: per esempio «Il destinatario non ha un indirizzo email», «Non c'è una persona
   a cui dare l'attività», «Chi ha salvato la regola per ultimo non è più attivo: va salvata di nuovo», «…, che ha
   salvato la regola per ultimo, non può vedere questo record», oppure «Errore: …».
3. Se non c'è nessuna riga, la regola non ha trovato nulla da fare: l'evento non è successo, le condizioni non
   valevano (in quel caso nello Storico non resta traccia), non sono ancora le 8, i record in attesa erano più di 100
   e toccano al controllo dopo, oppure il record era già in attesa quando l'hai accesa con «Solo da ora in poi»
   (allora la riga c'è, «Saltata», con «Era già in attesa quando la regola è stata accesa»).
4. Corretto il problema, nello [Storico](url:automazioni:storico) premi «Riprova» sulla riga (serve poter cambiare le
   regole).

«Riprova» c'è solo sulle righe non riuscite dei record che vedi e rifà solo le azioni che non erano riuscite: un'email
già partita non riparte. Il risultato resta nella stessa riga dello Storico: «Rifatte le azioni non riuscite: …». Se
le condizioni non valgono più, AdaBox risponde «Le condizioni della regola non valgono più per questo record: nessuna
azione.» e la riga resta com'era; lo stesso se nel frattempo hai cambiato il «Quando» della regola su un altro tipo di
record («La regola ora scatta su un altro tipo di record: nessuna azione.»). Se un record dà un errore durante il
controllo delle regole a tempo, la riga c'è, «Con errori», e gli altri record del controllo non ne risentono.

### Spegnere o eliminare una regola {permesso: automazioni.change_regola}

1. Apri la regola e premi «Spegni la regola»: «Regola «…» spenta.». Da quel momento non agisce più.
2. Per riprenderla premi «Accendi la regola»: se è a tempo, con «Solo da ora in poi» quello che è maturato mentre era
   spenta resta fuori.
3. Per toglierla del tutto premi «Elimina» e conferma «Eliminare questa regola e il suo storico?»: con la regola se ne
   va anche il suo Storico. Serve il permesso di eliminare le regole.

## Chiedilo ad Ada {app: ai}

Ada non legge le regole, i modelli email e lo Storico: ti spiega però come si fa, da questa guida. Le modifiche che le
fai fare, quando le confermi, fanno agire le regole come quelle fatte a mano: se chiedi ad Ada di aprire un ticket
urgente, la regola «Avviso sui ticket urgenti» manda la sua email.

> **Esempio.** «Come faccio a mandare un promemoria ai clienti tre giorni prima della scadenza?» · «Che cosa vuol dire
> Saltata nello Storico delle automazioni?»

## Per chi amministra {permesso: core.change_pianificazione}

### Le regole a tempo

In «Impostazioni», «Lavori pianificati», il lavoro «Regole a tempo» controlla ogni ora le regole a tempo accese di
tutte le aziende. «Fallo adesso» lo lancia entro un minuto (prima delle 8 controlla solo i ticket oltre il tempo di
risposta). «Spegni» lo ferma: nessun promemoria e nessun sollecito parte finché non lo riaccendi; dopo, partono quelli
rimasti in attesa, 100 per regola a ogni controllo.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per le Automazioni decide che cosa si fa.
All'installazione l'app la ricevono solo le persone con un ruolo, secondo il livello del ruolo, e chi ha l'accesso
tecnico completo.

- **Sola lettura** e **Lavoro**: vedono regole, Storico e modelli email e usano «Prova». Non creano, non cambiano,
  non accendono e non eliminano le regole e non scrivono i modelli email.
- **Responsabile**: crea, cambia, accende, spegne ed elimina le regole, usa «Riprova», scrive ed elimina i modelli
  email, anche i testi che mandano le altre app.

Chi scrive una regola sceglie solo tra i tipi di record che vede, e assegna, cambia campi o preme pulsanti solo dove
lo potrebbe fare lui dalla scheda. La regola agisce poi con i permessi di chi l'ha salvata per ultimo: se li perde, o
non è più attivo, le sue azioni sui record saltano finché un altro Responsabile non la salva di nuovo. Una regola su
record che non vedi la apri e la spegni, ma non la cambi, non la accendi, non la provi e non usi «Riprova»: «Questa
regola è su «…», record che non vedi: la cambia solo chi li vede.».
