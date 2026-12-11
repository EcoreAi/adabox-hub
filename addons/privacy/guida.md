Con Privacy tieni il registro dei consensi dei contatti, per esempio a ricevere la newsletter, e delle richieste che
le persone fanno sui propri dati. Dalla scheda di un contatto ne esporti i dati o lo anonimizzi; le regole di
conservazione cancellano da sole, ogni notte, i dati più vecchi del tempo che scegli. Questa guida descrive lo
strumento: che cosa chiede la legge nel tuo caso lo decide chi in azienda si occupa della privacy.

> **Esempio.** Mario Rossi telefona: non vuole più ricevere la newsletter. Apri la sua scheda in Contatti e, nella
> sezione «Privacy», alla riga «Comunicazioni commerciali e newsletter» scegli «Telefono» e premi «Revoca». La riga
> diventa «revocato», con la data e il tuo nome; la registrazione di quando aveva dato il consenso resta in
> [Consensi](url:privacy:consensi_lista).

## Le pagine

- [Consensi](url:privacy:consensi_lista): il registro, una riga per ogni registrazione, con «Il», «Contatto»,
  «Finalità», «Consenso dato», «Come» e «Registrato da». Una registrazione non si modifica e non si cancella: se la
  persona cambia idea se ne aggiunge una nuova, e per ogni finalità vale quella con la data più recente. Si filtra per
  finalità, consenso, modo e data, si cerca per nome o email del contatto e nelle note, si raggruppa per finalità,
  consenso o mese.
- [Richieste](url:privacy:richieste_lista): le richieste delle persone sui propri dati, con «Ricevuta il», «Chi la fa»,
  «Tipo», «Contatto», «Da evadere entro» ed «Evasa il». La scadenza è sempre 30 giorni dopo «Ricevuta il». Quelle
  ancora aperte stanno in cima, in ordine di scadenza, e il filtro «Aperta» le separa dalle altre. In fondo a ogni
  richiesta ci sono i messaggi e le attività, come nelle altre schede.
- [Finalità](url:privacy:finalita_lista): per che cosa si usano i dati; ogni consenso è per una finalità. All'inizio ci
  sono «Comunicazioni commerciali e newsletter», «Profilazione» e «Comunicazione a partner»: si possono cambiare o
  spegnere, e gli aggiornamenti di AdaBox non le rimettono come prima.
- [Conservazione](url:privacy:conservazione_lista): per quanti giorni si tengono certi dati prima che AdaBox li
  cancelli, con «Dati», «Giorni», «Attiva», «Ultima esecuzione» e «Cancellati l'ultima volta».

Finalità e regole di conservazione valgono per tutte le aziende: le crea, le cambia e le elimina solo chi ha l'accesso
tecnico completo (Global Admin); gli altri le leggono.

Nella scheda di un contatto, in [Contatti](url:contatti:contatti_lista), la sezione «Privacy» ha una riga per ogni
finalità attiva: «dato» in verde, «revocato» in rosso oppure «non chiesto», con la data, il modo e chi l'ha
registrato. Le finalità con la base giuridica «Esecuzione di un contratto» o «Obbligo di legge» non chiedono il
consenso: la riga non ha «Registra» né «Revoca» e, se non ci sono registrazioni, dice «non serve il consenso». In alto
ci sono «Esporta i dati» e «Anonimizza…», per chi può usarli. Un contatto anonimizzato lo dice in cima alla sezione,
con «Anonimizzato il …», e lì non si registra più nulla.

I consensi sono un registro: AdaBox non li guarda prima di mandare email, messaggi o automazioni, e non ferma nulla
per chi ha revocato. Anche le richieste non fanno nulla da sole e AdaBox non manda email quando la scadenza si
avvicina; con l'app Riepilogo, in [Il mio riepilogo](url:riepilogo:pagina), nella sezione «Da fare», trovi le richieste
da evadere entro 7 giorni, comprese quelle già scadute.

## Come si fa

### Registrare un consenso o una revoca {permesso: privacy.add_consenso}

1. Apri il contatto in [Contatti](url:contatti:contatti_lista) e scendi alla sezione «Privacy».
2. Nella riga della finalità scegli come l'hai saputo: «Modulo web», «Email», «Telefono», «Di persona», «Portale
   clienti», «Contratto firmato» o «Importazione».
3. Premi «Registra» se la persona dà il consenso, «Revoca» se lo toglie. AdaBox conferma con «Consenso «…»
   registrato.» e lo scrive anche tra i messaggi del contatto.

Il pulsante segue lo stato: con il consenso dato c'è «Revoca», altrimenti «Registra». La registrazione prende la data e
l'ora di adesso e il tuo nome.

Per una data passata, per una nota (per esempio il testo dell'informativa accettata o il riferimento dell'email) o per
un rifiuto di chi non aveva mai risposto, usa invece «Nuovo» in [Consensi](url:privacy:consensi_lista): scegli
«Contatto» e «Finalità», lascia spuntato «Consenso dato» oppure toglilo per una revoca o un rifiuto, poi «Come», «Il» e
«Note», e premi «Salva». Come dalla scheda, si scelgono solo le finalità attive e i contatti non anonimizzati, e la
registrazione compare tra i messaggi del contatto. Conta la data in «Il», non l'ordine in cui le inserisci: una revoca
registrata oggi con la data di ieri non vale su un consenso dato stamattina.

Da «Nuovo», da Ada e dalla API si registrano anche le finalità con «Esecuzione di un contratto» o «Obbligo di legge»,
che nella scheda non hanno «Registra»: per esempio come prova di un'informativa consegnata.

### Gestire la richiesta di una persona sui suoi dati {permesso: privacy.add_richiestainteressato}

1. In [Richieste](url:privacy:richieste_lista) premi «Nuovo».
2. Scrivi in «Chi la fa» il nome e l'email o un altro recapito, scegli il «Contatto» se è in anagrafica, il «Tipo» e
   la data in «Ricevuta il» (è proposta oggi).
3. Premi «Salva»: «Da evadere entro» diventa 30 giorni dopo «Ricevuta il».
4. Fai ciò che serve dalla scheda del contatto: esporta i dati, anonimizza il contatto (vedi sotto) o correggi
   l'anagrafica con «Modifica».
5. Torna alla richiesta, premi «Modifica», scrivi la data in «Evasa il» e che cosa hai fatto in «Esito», poi «Salva».

Il «Tipo» è solo un'etichetta: «Accesso ai dati», «Portabilità (esportazione)», «Rettifica», «Cancellazione»,
«Limitazione» oppure «Opposizione». Per «Limitazione» e «Opposizione» AdaBox non ha un comando apposito. Le richieste
ancora aperte sono quelle con «Evasa il» vuoto: stanno in cima alla lista, la prima è quella che scade prima, e con
il filtro «Aperta» su «Sì» vedi solo loro. Se poi anonimizzi il contatto, «Chi la fa» prende il nome che resta al
contatto, per esempio «Contatto anonimizzato» seguito da un numero, anche nel registro delle modifiche della
richiesta.

### Esportare i dati di un contatto {permesso: privacy.esporta_dati}

1. Apri il contatto e, nella sezione «Privacy», premi «Esporta i dati».
2. Si scarica un file JSON, che si apre con un editor di testo, con il nome del contatto: per esempio
   «dati-mario-rossi.json».
3. Tra i messaggi del contatto resta «Dati del contatto esportati (richiesta di accesso o portabilità).».

L'esportazione parte solo dal pulsante: un link copiato o aperto da un'anteprima non scarica nulla e non scrive nulla
tra i messaggi.

Nel file ci sono i campi dell'anagrafica, tutte le registrazioni dei consensi, i record delle altre app che citano il
contatto (indirizzi, opportunità, ticket, preventivi e ordini, fatture, accessi al portale, richieste, segmenti, anche
quelli in cui è aggiunto o escluso a mano, e così via, fino a 500 per tipo), le coordinate bancarie, le condizioni di
vendita o d'acquisto, la posizione fiscale del cliente, le domande che ha fatto all'assistente del portale, con le
risposte e, per quelle a cui l'assistente non ha saputo rispondere, la voce scritta per lo staff in «Domande senza
risposta» dello sportello, e i messaggi della scheda del contatto, fino a 500, note interne comprese. Ogni record ha i
suoi campi, anche quelli che non si scrivono a mano, come numero, stato e totale di una fattura, e gli elenchi dei
record a cui è collegato, come le categorie del contatto o le etichette di un'opportunità. Dove un record ne cita un
altro, accanto al numero c'è il nome: per esempio la società di una persona o la fase di un'opportunità. Degli utenti di
AdaBox, come il responsabile del contatto, il commerciale di un ordine o i partecipanti a un evento, c'è solo il numero.
Negli elenchi di contatti, come i contatti di un evento del calendario, i fornitori di una gara o i contatti aggiunti a
mano a un segmento, c'è solo il contatto del file: gli altri sono dati di altri. Se un elenco ha più di 500 righe, in
cima al file «elenchi_troncati» dice quale e quante righe ha in tutto, per esempio «solo i primi 500 di 812».

Non ci sono i file allegati e i messaggi scritti nelle schede degli altri record (per esempio nei ticket). Non ci sono
nemmeno gli ordini ai fornitori che spediscono direttamente al contatto, che sono documenti del fornitore con i prezzi
d'acquisto, né i costi accessori dei ricevimenti di Magazzino e i contratti dei veicoli di Flotta che hanno il
contatto come fornitore.

Il file è completo: comprende anche i record delle app in cui non hai accesso. Per questo lo scarica solo chi ha il
permesso «Esporta i dati di un contatto», cioè, con i ruoli, il livello Responsabile di Privacy.

Di un'azienda escono la sua scheda e i suoi record; delle persone collegate, quelle della sezione «Persone» della sua
scheda, solo i nomi, senza i loro dati e senza le domande che hanno fatto all'assistente del portale. Ciò che è scritto
nei record resta com'è: le note, i messaggi e i nomi e recapiti copiati, per esempio di chi ha aperto un ticket per
l'azienda. Rileggilo prima di consegnarlo.

### Anonimizzare un contatto {permesso: privacy.anonimizza_contatto}

1. Apri il contatto e, nella sezione «Privacy», premi «Anonimizza…».
2. La pagina «Anonimizza …» elenca, sotto «Si tolgono» e «Restano», che cosa si toglie e che cosa resta e, se ci
   sono, i documenti da conservare che citano il contatto, con il loro numero. Per un'azienda con delle persone
   collegate ricorda che loro restano come sono.
3. Scrivi ANONIMIZZA nel campo «Per procedere scrivi ANONIMIZZA» e premi «Anonimizza». «Annulla» torna alla scheda.
4. AdaBox conferma con «Contatto anonimizzato.» oppure, se ci sono documenti da conservare, «Contatto anonimizzato in
   parte: restano i dati dei documenti da conservare.». Nella sezione «Privacy» compare «Anonimizzato il …».

L'anonimizzazione non si annulla: i dati tolti non si recuperano, né dalla scheda né dal registro delle modifiche.
Serve anche poter modificare il contatto in Contatti. Il contatto non si cancella: resta, non attivo, perché altri
record lo citano.

#### Che cosa si toglie

Sul contatto, se non ci sono documenti da conservare, si toglie tutto: il nome diventa «Contatto anonimizzato» seguito
da un numero e si svuotano email, PEC, telefono, cellulare, sito, ruolo, indirizzo, CAP, città, provincia, partita
IVA, codice fiscale, codice SDI e note; si tolgono «Società», «Responsabile» e «Fido». Restano il «Codice», il «Tipo»
(Azienda o Persona), la nazione e le spunte «Cliente», «Fornitore» e «Pubblica Amministrazione». Si cancellano anche
le coordinate bancarie (IBAN, BIC e banca), le condizioni di vendita o d'acquisto e la posizione fiscale del cliente,
e dal registro delle modifiche spariscono i loro valori di prima.

Se ci sono documenti da conservare l'anonimizzazione è in parte: restano nome, tipo, codice, partita IVA, codice
fiscale, indirizzo con CAP, città, provincia e nazione, codice SDI, PEC e le spunte «Cliente», «Fornitore» e «Pubblica
Amministrazione», e restano le coordinate bancarie, le condizioni di vendita o d'acquisto e la posizione fiscale. Si
tolgono email, telefono, cellulare, sito, ruolo, note, «Società», «Responsabile» e «Fido».

In tutti e due i casi:

- il contatto diventa non attivo e perde categorie e campi personalizzati;
- si cancellano gli indirizzi in più (in parte restano quelli di fatturazione) e i file allegati alla scheda;
- il testo dei messaggi e delle note della scheda diventa «[anonimizzato]»; restano i messaggi automatici di AdaBox;
- dal registro delle modifiche del contatto e degli indirizzi cancellati spariscono i valori di prima;
- i consensi dati diventano revocati, con la nota «revocato con l'anonimizzazione»; le registrazioni di prima restano;
- l'accesso al portale clienti, se c'era, si toglie: l'utente è disattivato, senza nome, email e password, e non entra
  più con Google o Microsoft. Si può invitare di nuovo la stessa email, come una persona nuova. Nello «Storico delle
  modifiche» dei record che ha cambiato dal portale, per esempio le richieste di assistenza che ha aperto, in «Chi» c'è
  «anonimizzato-» seguito da un numero al posto della sua email. Si cancellano anche le chat interne di Ada in cui
  l'assistente del portale ha scritto le risposte a quell'utente: resta solo quanto sono costate. Vale anche se
  l'accesso era già stato eliminato in «Accessi al portale»: l'utente rimasto con l'email del contatto come nome
  utente, o, per un contatto senza persone collegate, quello che ha fatto le domande all'assistente del portale, si
  tratta allo stesso modo;
- si cancellano le domande che ha fatto all'assistente del portale, con le risposte, anche quelle fatte per l'azienda
  di cui fa parte, e le voci che l'assistente ne ha scritto in «Domande senza risposta» dello sportello quando non
  sapeva rispondere;
- negli ordini ai fornitori che spediscono direttamente al contatto si svuota l'indirizzo di consegna copiato lì, e
  dalle «Note per il fornitore» si toglie la frase «Spedire direttamente a …» che AdaBox scrive quando crea l'ordine da
  una vendita, se ha ancora il nome del contatto e l'indirizzo dell'ordine; il resto della nota resta. Se
  l'anonimizzazione è in parte, indirizzo e frase restano quando è la sede o un indirizzo di fatturazione, che restano
  anche nella scheda. Gli ordini restano collegati al contatto;
- il contatto esce dai segmenti, dagli eventi del calendario e dalle gare dei fornitori, che cambiano anche per chi
  ci lavora;
- nelle opportunità e nei ticket che lo citano si svuotano email, telefono, cellulare e nome del contatto copiati lì;
- nelle prenotazioni che lo citano si svuotano email, telefono e azienda, e il nome diventa quello che resta al
  contatto; nelle richieste degli interessati lo diventa «Chi la fa»;
- negli eventi del calendario nati da quelle prenotazioni titolo e descrizione si riscrivono come li scrive la
  prenotazione, con il nome che resta al contatto e senza email, telefono e azienda; le note della prenotazione
  restano anche lì;
- nei suoi consensi si svuotano le note;
- nel registro delle modifiche dei suoi consensi, di quelle prenotazioni, richieste ed eventi il nome di prima
  diventa quello che resta al contatto; spariscono le voci dei campi svuotati e quelle del contatto e, nelle
  prenotazioni, dell'evento, che mostrano il nome di allora; le altre voci restano.

Le persone collegate a un'azienda, quelle che l'hanno in «Società», non si toccano: restano con i loro dati, comprese
le domande all'assistente del portale, e collegate all'azienda anonimizzata. Fanno eccezione le domande di chi aveva
già perso l'accesso al portale: quelle fatte per l'azienda si cancellano con lei. Per anonimizzare anche le persone
apri le loro schede (vedi [Collegare le persone a un'azienda](guida:contatti#collegare-le-persone-a-unazienda)).

#### Che cosa resta

- I documenti da conservare per legge, con tutto ciò che c'è dentro: fatture e note di credito o di debito emesse,
  fatture ricevute, consegne spedite (i DDT), ricevimenti della merce già ricevuta, dichiarazioni d'intento e crediti
  dei clienti. Sono loro a rendere l'anonimizzazione in parte.
- Gli altri record che citano il contatto, con tutto ciò che c'è dentro, che però non rendono l'anonimizzazione in
  parte: preventivi e ordini, fatture in bozza, consegne non ancora spedite, resi, ordini e contratti dei fornitori,
  contratti di assistenza e ricorrenti, riparazioni, finanziamenti, mandati SDD.
- Le persone collegate a un'azienda, con i loro dati.
- Nelle prenotazioni restano le note, anche nella descrizione dei loro eventi; nei ticket oggetto e descrizione,
  nelle opportunità titolo e note, e in tutti e due i messaggi; negli ordini ai fornitori che spediscono direttamente
  al contatto ciò che è scritto a mano nelle «Note per il fornitore», e anche la frase «Spedire direttamente a …» se
  da allora sono cambiati il nome del contatto o l'indirizzo dell'ordine.
- Se l'anonimizzazione è in parte, le coordinate bancarie, le condizioni di vendita o d'acquisto e la posizione
  fiscale.
- I messaggi e il registro delle modifiche degli altri record, per esempio negli ordini ai fornitori il messaggio
  «Il fornitore ha spedito a …» e le note di prima, se sono state cambiate a mano; le chat con Ada tue e dei
  colleghi e ciò che è già uscito da AdaBox, come le email inviate e i file esportati.
- I costi accessori dei ricevimenti di Magazzino e i contratti dei veicoli di Flotta che hanno il contatto come
  fornitore: sono dati commerciali.

### Decidere per quanto si tengono i dati {permesso: privacy.add_regolaconservazione}

Le regole valgono per tutte le aziende: le crea, le cambia e le elimina solo chi ha l'accesso tecnico completo (Global
Admin). Con il livello Responsabile le leggi in [Conservazione](url:privacy:conservazione_lista).

1. In [Conservazione](url:privacy:conservazione_lista) premi «Nuovo».
2. In «Dati» scegli che cosa: accanto c'è il tempo consigliato, per esempio «Email ricevute nella casella delle
   risposte (consigliati 365 giorni)».
3. Scrivi i «Giorni», lascia spuntato «Attiva» e premi «Salva».

Ogni notte AdaBox cancella, per sempre, i dati più vecchi dei giorni scelti; «Ultima esecuzione» e «Cancellati l'ultima
volta» dicono quando e quanti. Si può scegliere:

- «Email ricevute nella casella delle risposte» (consigliati 365 giorni): l'elenco delle email arrivate in risposta ai
  messaggi di AdaBox, abbinate o no, contate da quando sono arrivate. I messaggi che hanno portato nelle schede restano;
- «Lavori in background conclusi» (90): i lavori già finiti;
- «Registro delle modifiche» (3650): le righe del registro di tutte le schede;
- «Richieste degli interessati evase» (1825): le richieste con «Evasa il», contate da «Evasa il»;
- «Chat con l'assistente» (730), con l'Assistente AI: le chat con Ada di tutte le persone, non aggiornate da quei
  giorni, con i loro messaggi.

Ogni tipo di dati ha una sola regola, e le regole valgono per tutte le aziende. Senza regole, con «Attiva» spenta o con
0 giorni, non si cancella niente.

## Chiedilo ad Ada {app: ai}

Ada legge, se li puoi vedere, il registro dei consensi, le richieste, le finalità e, se sei responsabile, le regole di
conservazione. Non esporta i dati e non anonimizza: si fa solo dalla scheda del contatto.

> **Esempio.** «Chi ha revocato il consenso alla newsletter questo mese?» · «Quali richieste privacy sono ancora da
> evadere?» · «Quali richieste scadono entro venerdì?» · «Quanti consensi abbiamo registrato dal portale clienti?»

### Farle registrare consensi e richieste {funzione: ai.scritture} {permesso: privacy.add_consenso}

Puoi chiederle di registrare un consenso o una revoca, o di aprire o chiudere una richiesta, per esempio «Registra
che Mario Rossi ha revocato per email il consenso alla newsletter»: Ada prepara la registrazione e la salva solo quando
confermi. Come con «Nuovo» in [Consensi](url:privacy:consensi_lista), la registrazione compare tra i messaggi del
contatto, e solo per una finalità attiva e un contatto non anonimizzato.

## Per chi amministra {permesso: privacy.change_finalita}

### Le finalità

Le finalità valgono per tutte le aziende: le crea, le cambia e le elimina solo chi ha l'accesso tecnico completo
(Global Admin). Con il livello Responsabile le leggi in [Finalità](url:privacy:finalita_lista).

1. In [Finalità](url:privacy:finalita_lista) premi «Nuovo».
2. Scrivi il «Nome», scegli la «Base giuridica» («Consenso», «Esecuzione di un contratto», «Obbligo di legge» o
   «Legittimo interesse») e scrivi la «Descrizione», come la legge chi dà il consenso.
3. Premi «Salva».

Ogni finalità con «Attiva» compare nella sezione «Privacy» di ogni contatto. Con «Esecuzione di un contratto» o
«Obbligo di legge» la riga non ha «Registra» né «Revoca» e, senza registrazioni, dice «non serve il consenso»; per il
resto AdaBox non usa la base giuridica per decidere nulla. Togliendo «Attiva» la finalità sparisce dalle schede dei
contatti e da «Nuovo» in [Consensi](url:privacy:consensi_lista), ma le sue registrazioni restano. Una finalità con dei
consensi non si elimina.

### Il lavoro di ogni notte {permesso: core.change_pianificazione}

In «Impostazioni», «Lavori pianificati», il lavoro «Applica i tempi di conservazione» gira ogni giorno alle 3:15 e
applica le regole attive di [Conservazione](url:privacy:conservazione_lista). «Fallo adesso» lo lancia subito;
«Spegni» lo ferma finché non lo riaccendi.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Privacy decide che cosa si fa.

- **Sola lettura**: vede la sezione «Privacy» dei contatti, i consensi, le richieste e le finalità. Non registra
  nulla.
- **Lavoro**: in più registra consensi e revoche, apre e aggiorna le richieste. Non esporta, non anonimizza, non
  elimina le richieste e non vede Conservazione.
- **Responsabile**: esporta i dati, anonimizza, elimina le richieste e legge finalità e regole di conservazione, che
  crea, cambia ed elimina solo il Global Admin. Esportare e anonimizzare sono i permessi «Esporta i dati di un
  contatto» e «Anonimizza un contatto».

Per esportare serve anche poter vedere il contatto in Contatti, per anonimizzare poterlo modificare.
