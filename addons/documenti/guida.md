Con i Documenti tieni in ordine i file dell'azienda: cartelle con i loro permessi, spazi di lavoro personali e
condivisi, tag, versioni e cestino. Puoi chiedere un documento a un collega e far arrivare dei file anche a chi è fuori
dall'azienda, con un link che scade.

> **Esempio.** Devi mandare tre documenti al notaio. Nell'archivio li spunti e premi «Condividi con un link»: nasce un
> link valido 30 giorni. Lo copi dalla sezione «Link pubblico» e lo mandi per email; il notaio scarica i file senza
> accedere ad AdaBox e in «Ultimi accessi» vedi quando l'ha fatto.

## Le pagine

- [Documenti](url:documenti:archivio): l'archivio. A sinistra l'albero delle cartelle, diviso in «I miei spazi»,
  «Spazi condivisi» e «Archivio aziendale» (le cartelle dell'azienda fuori dagli spazi), con «Tutti i documenti» in
  cima e il «Cestino» in fondo; accanto a ogni voce il numero dei documenti. Al centro i documenti della cartella
  scelta, con dimensione, data e tag: «Cerca nei documenti…» cerca nel nome e nella descrizione, non dentro i file, e
  «Tutti i tag» li filtra per tag. Si vedono al massimo 500 documenti alla volta, dal più recente: quando sono di
  più, in alto c'è il numero vero e sopra i documenti «Mostrati i primi 500 di … documenti, dal più recente», e gli
  altri li trovi cercando o scegliendo un tag o una cartella. Un clic su un documento apre a destra l'anteprima
  (immagini e PDF) con «Scarica», «Scheda e messaggi», nome, descrizione e tag da cambiare e le «Versioni
  precedenti». In alto c'è lo spazio occupato e la dimensione massima di un file.
- [Richieste](url:documenti:richieste_lista): i documenti chiesti ai colleghi, con «Documento richiesto», «Richiesto
  a», «Entro il», «Stato» («Aperta», «Completata» o «Annullata»), «Dove va archiviato» e «Richiesto da». C'è anche la
  vista a colonne, una per stato. Ci sono le richieste che hai fatto, quelle fatte a te e quelle che vanno in una
  cartella che vedi; i responsabili dei Documenti le vedono tutte.
- [Condivisioni](url:documenti:condivisioni_lista): i link pubblici, con «Nome», «Cartella», «Scade il», «Stato»
  (attiva, scaduta o revocata), «Chi ha il link può caricare file» e «Creata da». Ci sono i link che hai creato e
  quelli che mostrano solo cartelle e documenti che vedi; i responsabili dei Documenti li vedono tutti. Nella scheda,
  la sezione «Link pubblico» ha l'indirizzo da copiare e gli «Ultimi accessi»: quando, che cosa (visita, download o
  caricamento), quale documento e da quale indirizzo. L'indirizzo c'è solo se vedi la cartella e i documenti del
  link; altrimenti la sezione dice «L'indirizzo lo vede solo chi vede la cartella e i documenti condivisi.».
- [Spazi](url:documenti:spazi_lista): gli spazi di lavoro che gestisci, con «Tipo» («Personale» o «Condiviso»),
  «Proprietario» e «Spazio usato». Chi è responsabile dei Documenti vede tutti gli spazi condivisi e i suoi; gli spazi
  personali dei colleghi solo se l'impostazione «I responsabili dei documenti vedono gli spazi personali» è accesa.
- [Quote](url:documenti:quote_lista): le persone che hanno una quota diversa da quella di tutti per i loro spazi
  personali, con «Quota (MB)» e «Usati».
- [Cartelle](url:documenti:cartelle_lista): le cartelle che vedi nell'archivio, con il loro percorso, per deciderne
  nome, posto, permessi e gli allegati che raccolgono.
- [Tag](url:documenti:tag_lista): le etichette colorate dei documenti, con «Nome» e «Colore». All'inizio ci sono
  «Contratto», «Fattura», «Da rivedere» e «Riservato». I tag sono gli stessi per tutte le aziende.

Nella scheda di ogni elemento di AdaBox (un cliente, una fattura, un ticket) la sezione «Documenti» elenca i documenti
collegati che puoi vedere: sono gli allegati di quell'elemento, raccolti da una cartella che un responsabile ha
collegato a quel tipo di elemento.

Tra i numeri della [Dashboard](url:core:dashboard) ci sono «documenti», «caricati negli ultimi 7 giorni», «spazio
usato» (come nell'archivio: documenti, versioni e cestino) e «documenti richiesti a te».
[Il mio riepilogo](url:riepilogo:pagina) ti dice in «Dall'ultima apertura» quali documenti nuovi ti hanno chiesto, in
«Oggi» quelli da consegnare oggi e in «Da fare» quelli in ritardo.

## Come si fa

### Caricare e ordinare i documenti {permesso: documenti.add_documento}

1. Apri [Documenti](url:documenti:archivio) e scegli nell'albero una cartella in cui puoi caricare: con «Tutti i
   documenti» il pulsante non c'è.
2. Premi «Carica» e scegli uno o più file, oppure trascinali sopra i documenti. AdaBox conferma con «Documenti
   caricati: …».
3. Per una sottocartella scrivi il nome in «Nuova sottocartella», in fondo all'albero, e premi Invio: nasce dentro la
   cartella aperta e ne prende i permessi.
4. Per spostare o etichettare, spunta i documenti: compare una barra con «Sposta in…» e «Sposta», «Tag…» e «Aggiungi
   tag», «Scarica zip», «Condividi con un link» e «Cestina». Nome, descrizione e tag di un documento si cambiano
   anche nell'anteprima, con «Salva».

Non si caricano i file più grandi della dimensione scritta in alto, «file fino a … MB» (di partenza 20), né programmi
e script, per esempio i file .exe o .js. Se carichi un file con lo stesso nome di un documento della cartella, non
nasce un doppione: diventa la versione nuova di quel documento (vedi
[Versioni, blocco e cestino](guida:documenti#versioni-blocco-e-cestino)).

Le cartelle in cima all'archivio aziendale le crea solo chi gestisce le cartelle: agli altri, senza una cartella aperta,
«Nuova cartella» non compare, come «Nuova sottocartella» nelle cartelle dove non puoi caricare. Spostando dei documenti
in un altro spazio contano le quote di quello spazio (non lo spazio totale dell'azienda, che li conta già): se non
bastano, AdaBox lo dice con «Spostamento non fatto: …». Vale anche quando cambi la «Cartella» con «Modifica», nella
scheda del documento: si sceglie tra quelle in cui puoi caricare. I documenti bloccati da un collega o in cartelle che
puoi solo leggere restano dove sono, e AdaBox li conta in «Documenti esclusi perché bloccati o in cartelle di sola
lettura: …».

### Lavorare negli spazi di lavoro {permesso: documenti.add_documento}

Il tuo spazio personale, «Il mio spazio», nasce la prima volta che apri i Documenti ed è solo tuo: i responsabili lo
vedono solo se l'azienda lo ha deciso nelle impostazioni. Uno spazio condiviso è dei suoi membri, ognuno con il suo
ruolo; i responsabili dei Documenti vedono e modificano tutti gli spazi condivisi.

1. Per un altro spazio personale scrivi il nome in «Nuovo spazio di lavoro», nell'albero, e premi Invio: si apre la
   sua cartella. Chi può creare spazi condivisi spunta prima «condiviso»: AdaBox dice «Spazio «…» creato: aggiungi i
   membri.» e apre lo spazio.
2. Per scegliere i membri di uno spazio condiviso che gestisci, premi «membri e quota» accanto allo spazio
   nell'albero, oppure apri lo spazio da [Spazi](url:documenti:spazi_lista) e premi «Modifica».
3. In «Membri (solo per gli spazi condivisi)» aggiungi una riga per persona, con l'«Utente» e il «Ruolo»: «Legge»,
   «Legge e scrive» o «Gestisce (anche i membri)». Premi «Salva».

Chi crea uno spazio condiviso ne è il primo membro, con «Gestisce (anche i membri)». Uno spazio personale non ha membri:
lo vede solo il proprietario, e la sezione dei membri non c'è, né nella scheda né quando lo modifichi. La «Quota (MB)»
di uno spazio condiviso la decide un responsabile: gli altri la vedono senza poterla cambiare. In uno spazio personale
non la cambia nessuno, nemmeno un responsabile: vale la quota della persona, in [Quote](url:documenti:quote_lista). Se
cambi il nome di uno spazio in [Spazi](url:documenti:spazi_lista), cambia anche quello della sua cartella nell'albero.
Gli spazi della Wiki sono un'altra cosa, con i loro membri (vedi
[la guida della Wiki](guida:wiki#creare-uno-spazio-e-sceglierne-i-membri)).

> **Esempio.** Lo spazio condiviso «Gara Comune di Sassari» ha Marta con «Gestisce (anche i membri)», Luca con
> «Legge e scrive» e il commercialista interno con «Legge»: Luca carica le offerte, il commercialista le scarica
> soltanto, Marta aggiunge e toglie le persone.

### Chiedere un documento a un collega {permesso: documenti.add_richiesta}

1. In [Richieste](url:documenti:richieste_lista) premi «Nuovo».
2. Scrivi il «Documento richiesto», scegli a chi in «Richiesto a» e la data in «Entro il» (è proposta tra 7 giorni).
3. In «Dove va archiviato» scegli la cartella in cui deve finire, tra quelle che vedi, e scrivi i «Dettagli» se
   servono.
4. Premi «Salva». Il collega trova l'attività «Carica il documento: …» con la tua scadenza in
   [Le mie attività](url:core:attivita) e segue la richiesta.

Finché è «Aperta», la richiesta la modificano chi l'ha fatta e i responsabili dei Documenti; «Annulla la richiesta»
la chiude e toglie l'attività al collega. La annullano chi l'ha fatta, chi la deve consegnare o un responsabile dei
Documenti. Se cambi la persona o la data con «Modifica», l'attività passa alla persona e alla data nuove, e la
persona nuova segue la richiesta. In «Dove va archiviato» resta la cartella scelta, anche se nel frattempo non la vedi
più.

### Consegnare un documento che ti hanno chiesto

1. Apri la richiesta: dall'attività, da [Richieste](url:documenti:richieste_lista) o da
   [Il mio riepilogo](url:riepilogo:pagina).
2. Nella sezione «Carica il documento richiesto» scegli il file e premi «Carica e chiudi la richiesta».
3. AdaBox dice ««…» archiviato in …. Richiesta completata.»: il documento è nella cartella scelta da chi l'ha chiesto,
   anche se di solito lì non puoi caricare, con la descrizione «Richiesto: …». La richiesta diventa «Completata», la
   tua attività sparisce e tra i messaggi della richiesta resta «Documento caricato: …».

La richiesta fatta a te la apri e la consegni anche con il livello «Sola lettura» dei Documenti, o senza un livello.
Valgono la dimensione massima dei file e le quote della cartella.

### Condividere file con un link {permesso: documenti.add_condivisione}

1. Nell'archivio spunta i documenti e premi «Condividi con un link»: nasce «Condivisione del …», valida 30 giorni.
   Oppure, in [Condivisioni](url:documenti:condivisioni_lista), premi «Nuovo», scrivi «Nome» e «Scade il» e scegli
   una «Cartella», dei «Documenti» o tutti e due.
2. Per ricevere dei file spunta «Chi ha il link può caricare file»: serve una cartella in cui puoi caricare.
3. Nella scheda della condivisione copia l'indirizzo dalla sezione «Link pubblico» e mandalo a chi deve aprirlo.

Chi ha il link apre una pagina con il nome della condivisione, «Condiviso da …» e la data di scadenza, e scarica i
file uno per uno con «Scarica», senza accedere. Con una cartella vede i documenti che ci sono in quel momento, anche
quelli arrivati dopo, ma non quelli delle sottocartelle. Se può caricare, in «Invia dei file» sceglie fino a 20 file
alla volta e preme «Invia»: arrivano nella cartella come documenti nuovi, anche con lo stesso nome di uno che c'è,
con la descrizione «Caricato dal link «…»». Anche gli altri che hanno lo stesso link li vedono.

Scaduto il link, la pagina dice «Questo link non è più valido: è scaduto o è stato revocato.». Per chiuderlo prima
c'è «Revoca il link», che non si annulla; nome e scadenza si cambiano con «Modifica». Tutti e due li usa chi ha creato
il link, anche con il livello «Lavoro», e i responsabili dei Documenti su tutti i link.

### Versioni, blocco e cestino {permesso: documenti.change_documento}

- **Versioni**: quando carichi un file con lo stesso nome nella stessa cartella, il file di prima finisce in
  «Versioni precedenti», nell'anteprima, con «Scarica» e «Ripristina». «Ripristina» rimette quel contenuto come
  versione nuova, senza perdere nulla: ««…»: ripristinata la versione 2 (ora è la 4).». Si tengono le ultime 10
  versioni, o quante ne ha scelte l'azienda.
- **Blocco**: nella scheda del documento premi «Blocca»: ««…» bloccato: ora lo modificano solo tu e i responsabili
  dei Documenti.». Finché non premi «Sblocca», gli altri non lo rinominano, non lo spostano, non lo cestinano e non ne
  caricano una versione nuova (AdaBox risponde «… è bloccato da …: non si sovrascrive»). Nell'archivio il documento
  ha il [[icona icon-lock|lucchetto]].
- **Cestino**: «Cestina» nella barra o «Sposta nel cestino» nella scheda lo mettono nel «Cestino». Da lì, spuntato,
  «Ripristina» lo rimette nella sua cartella ed «Elimina definitivamente» lo cancella con le sue versioni, dopo la
  conferma. Si elimina solo dal cestino.

Il cestino non si svuota da solo e i documenti che contiene continuano a occupare spazio, come le versioni.

## Chiedilo ad Ada {app: ai}

Ada conosce l'elenco dei documenti che vedi nell'archivio, con nome, cartella, tag, chi li ha caricati, quando e
quanto pesano, e legge le richieste e le condivisioni che vedi nelle loro pagine.

> **Esempio.** «Quali documenti ho caricato questa settimana?» · «Quali richieste di documenti sono in ritardo?» ·
> «Che cosa dice il contratto quadro sulla durata?» · «Cerca nei miei documenti la polizza dell'auto»

### Cercare dentro i documenti {funzione: ai.conoscenza}

Ada legge il testo dei PDF, dei file Word ed Excel, dei file di testo, CSV e Markdown, la descrizione dei documenti e
i messaggi della loro scheda. Cerca le parole anche in un'altra forma («contratti» trova «contratto») e, se chi
installa AdaBox ha acceso la ricerca semantica, anche le frasi che dicono la stessa cosa con altre parole. Risponde
citando i documenti con un numero: il link apre il documento, i PDF alla pagina dell'estratto. Se serve, legge un
documento per intero o le righe di un foglio Excel o CSV. Nella stessa ricerca trova anche le note e i testi delle
altre app che vedi, comprese le pagine della Wiki (vedi [la guida della Wiki](guida:wiki#cercare-nelle-pagine)).

Nella domanda puoi restringere la ricerca:

- **a un periodo**: conta il giorno in cui il documento è stato caricato la prima volta, non la data scritta dentro;
- **a un cliente o fornitore**: valgono solo i documenti allegati a un suo record (una fattura, un ticket) e raccolti
  in una cartella degli allegati; un file caricato nell'archivio non ha un cliente e con questo filtro non esce;
- **a una cartella o a un tag**: basta una parte del nome, e valgono anche le sottocartelle («nei Contratti»);
- **ai tuoi documenti**: «nei miei documenti» cerca solo nei tuoi spazi personali.

In un'area di lavoro collegata a una cartella dei Documenti, Ada vede l'elenco dei suoi documenti e può cercare solo
lì (vedi [la guida dell'assistente](guida:ai#creare-unarea-di-lavoro)).

Ada trova solo ciò che vedi tu nell'archivio, con le stesse regole: cartelle, spazi condivisi e spazi personali,
privati anche per i responsabili se l'azienda non decide altrimenti. Non cerca nel cestino. Un documento caricato,
spostato, rinominato o cestinato si aggiorna nelle sue ricerche entro pochi minuti. Le scansioni senza testo non le
legge. La sezione «Per l'assistente» della scheda dice com'è andata: «Non ancora letto dall'assistente: succede entro
pochi minuti dal caricamento.», quante pagine e quanti pezzi citabili ha trovato, oppure «Nessun testo nel file:
probabilmente è una scansione. L'assistente non lo può leggere.» o «Documento molto lungo: l'assistente ne conosce
solo la prima parte.».

Una cartella «Riservata per l'assistente», con le sue sottocartelle, Ada la legge solo con i modelli locali, quelli
installati in azienda: la chat che ne apre un documento continua solo con quelli, e senza un modello locale Ada si
ferma. Finché nell'azienda c'è una cartella riservata vale anche per «Chiedi ad Ada» da tutte le pagine dei Documenti,
che mostrano i nomi delle cartelle e dei documenti che vedi, riservati compresi: l'archivio con qualunque cartella o
ricerca, le liste, le richieste, le condivisioni (vedi [la guida di Chiedi ad Ada](guida:askada)); e per
«Riassumi con Ada» sulla scheda di una richiesta o di una condivisione. Fanno eccezione la scheda di un documento e
quella di una cartella che non stanno in una cartella riservata.

Con una cartella riservata nell'azienda, o dove è detto in un'altra delle tue aziende, «Chiedi ad Ada» risponde
solo con i modelli locali anche da queste pagine:

- «Cerca ovunque», sempre: tra i risultati ci sono anche i nomi dei documenti e delle cartelle;
- la «Posta in arrivo» di Discuss, sempre: le notifiche delle richieste di documenti restano anche quando la richiesta
  è chiusa, e chi segue un documento ne riceve le modifiche, nome compreso. Conta anche una cartella riservata di
  un'altra delle tue aziende, perché la posta raccoglie le notifiche di tutte;
- la scheda di un record di un'altra app (un cliente, un ordine…) quando la sua sezione «Documenti» ha un documento
  che sta in una cartella riservata, per esempio un allegato raccolto da una cartella dentro quella riservata;
- «Le mie attività» e «Il mio riepilogo», che mostrano il titolo delle richieste di documenti fatte a te, finché ce
  n'è una aperta che va in una cartella riservata, in questa o in un'altra delle tue aziende;
- la tua Dashboard e le pagine di Analisi con un grafico o una tabella salvati su una lista dei Documenti (per
  esempio i documenti per cartella), perché mostrano nomi di documenti e cartelle; i KPI, che sono numeri, restano
  liberi.

#### Far dimenticare un documento ad Ada {permesso: ai.add_obliodocumento}

Nella scheda del documento, in «Per l'assistente», premi «Fai dimenticare ad Ada…», scrivi il «Motivo» e premi «Fai
dimenticare». Il documento esce dalle ricerche e, nelle chat di tutti in cui Ada lo aveva letto, le risposte diventano
una nota. Il file resta nell'archivio. «Riammetti nell'assistente» lo rimette nelle ricerche; le chat già ripulite
restano così.

### Salvare nei Documenti ciò che prepara Ada {permesso: documenti.add_documento}

Su un documento scritto con Ada, un grafico o una tabella della chat c'è «Salva nei Documenti»: scegli la «Cartella»,
tra quelle in cui puoi caricare, e premi «Salva». Il documento arriva come Word, il grafico come PDF, la tabella come
CSV; se nella cartella c'è già un file con lo stesso nome, diventa la sua versione nuova.

### Farle sistemare i documenti {funzione: ai.scritture} {permesso: documenti.change_documento}

Puoi chiederle di creare una richiesta di documento o di premere per te i pulsanti della scheda, per esempio «Blocca»
o «Sposta nel cestino»: Ada prepara la modifica e la salva solo quando confermi.

## Per chi amministra {permesso: documenti.change_cartella}

### Le impostazioni {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Documenti». Valgono per l'azienda in cui lavori.

- **Spazio totale dell'azienda (MB)**: 0, cioè senza limite, di partenza. Contano i documenti, le versioni e il
  cestino; non contano gli allegati dei record raccolti nelle cartelle, che restano dei record.
- **Quota di default di ogni utente per i suoi spazi personali (MB)**: 1024 di partenza; 0 vuol dire solo il limite
  dell'azienda. Per una persona diversa: [Quote](url:documenti:quote_lista).
- **Dimensione massima di un file (MB)**: 20 di partenza, entro il tetto del server (di solito 200).
- **Versioni precedenti da tenere per ogni documento**: 10 di partenza. Con 0 non ci sono versioni: un file con lo
  stesso nome diventa un documento nuovo. Se abbassi il numero, le versioni in più di un documento si cancellano
  quando ne arriva una nuova.
- **I responsabili dei documenti vedono gli spazi personali**: spenta di partenza. Spenta, gli spazi personali sono
  privati del loro proprietario, anche in [Spazi](url:documenti:spazi_lista) e nelle ricerche di Ada; accesa, i
  responsabili li trovano nell'albero in «Spazi personali degli utenti» e in [Spazi](url:documenti:spazi_lista).

Non ci sono lavori pianificati: il cestino non si svuota da solo e i link scaduti restano nell'elenco.

### Le cartelle e i loro permessi

1. Apri [Cartelle](url:documenti:cartelle_lista) e premi «Nuovo».
2. Scrivi il «Nome» e, per una sottocartella, scegli in «Dentro a» la cartella madre.
3. In «Permessi» scegli i gruppi di «Chi la vede» e di «Chi ci carica e modifica». Vuoti, valgono quelli della
   cartella madre; in cima, la vedono tutti quelli che usano i Documenti e ci carica chi la vede.
4. Spunta «Riservata per l'assistente» se Ada deve leggerla solo con i modelli locali.
5. In «Raccoglie gli allegati di» scegli un tipo di record, per esempio le fatture, se la cartella deve raccogliere i
   loro allegati. Premi «Salva».

Chi ha un gruppo di «Chi ci carica e modifica» vede anche la cartella. I responsabili dei Documenti vedono e
modificano tutte le cartelle dell'archivio aziendale, qualunque gruppo abbiano. Le cartelle di uno spazio di lavoro
seguono i membri dello spazio, non i gruppi. Una cartella con dei documenti o delle sottocartelle non si elimina.

Una cartella che raccoglie gli allegati di un tipo di record riceve ogni file allegato a quei record, anche quelli
già caricati prima: nell'albero ha «· allegati». Per ogni tipo di record ce n'è una sola («Un'altra cartella
raccoglie già gli allegati di questo tipo di record.»). Questi documenti restano allegati al record: non occupano
spazio nelle quote e compaiono nella sezione «Documenti» della sua scheda.

### Spazi condivisi e quote {permesso: documenti.change_quotautente}

- Gli spazi condivisi li crea chi è responsabile dei Documenti, da «Nuovo spazio di lavoro» con «condiviso»: poi
  sceglie i membri e può affidare a uno di loro «Gestisce (anche i membri)».
- La quota di uno spazio condiviso è la sua «Quota (MB)», in [Spazi](url:documenti:spazi_lista): 0 vuol dire solo il
  limite dell'azienda.
- Per dare a una persona una quota diversa per i suoi spazi personali, in [Quote](url:documenti:quote_lista) premi
  «Nuovo», scegli l'«Utente» e scrivi la «Quota (MB)» (0 = solo il limite dell'azienda).

Quando una quota è piena, il caricamento si ferma con «spazio dell'azienda esaurito», «quota personale esaurita» o
«quota dello spazio «…» esaurita», con il limite in MB.

### I tag {permesso: documenti.change_tag}

In [Tag](url:documenti:tag_lista) premi «Nuovo», scrivi «Nome» e «Colore» e premi «Salva». Valgono in tutte le
aziende dell'istanza.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per i Documenti decide che cosa si fa. In più, ogni
cartella e ogni spazio decidono chi li vede e chi ci scrive.

- **Sola lettura**: vede, apre e scarica i documenti delle cartelle e degli spazi che può vedere; vede le richieste
  fatte a lui o che vanno in quelle cartelle e i link pubblici su ciò che vede. Non carica e non ha uno spazio
  personale, ma consegna i documenti che gli chiedono.
- **Lavoro**: in più carica, ordina, blocca e cestina i documenti dove può scrivere e li elimina dal cestino; ha i
  suoi spazi personali, chiede documenti ai colleghi e modifica le richieste che ha fatto, crea i link pubblici e
  revoca o proroga i suoi, sceglie i membri degli spazi condivisi in cui ha «Gestisce (anche i membri)».
- **Responsabile**: può fare tutto: vede e modifica tutte le cartelle dell'archivio aziendale e tutti gli spazi
  condivisi, crea cartelle in cima e spazi condivisi, decide permessi, quote e tag, vede e modifica tutte le
  richieste e tutti i link, e revoca i link. Gli spazi personali dei colleghi, con i loro documenti, li vede (anche in
  [Spazi](url:documenti:spazi_lista)) solo se l'impostazione «I responsabili dei documenti vedono gli spazi personali»
  è accesa.

All'installazione tutte le persone attive ricevono il livello «Lavoro», tranne chi ha un ruolo: per loro vale il
livello del ruolo.
