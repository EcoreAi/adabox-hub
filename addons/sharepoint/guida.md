Con SharePoint una cartella dei Documenti resta allineata con una cartella di SharePoint (Microsoft 365): i file
arrivano da SharePoint, partono verso SharePoint o vanno nei due versi, con le sottocartelle. L'allineamento gira da
solo ogni 15 minuti.

> **Esempio.** L'ufficio commerciale tiene i contratti su SharePoint, nella cartella «Commerciale/Contratti». Il
> collegamento «Contratti su SharePoint» la lega alla cartella Contratti dei Documenti, nel verso «Da SharePoint ad
> adabox»: entro 15 minuti i file e le sottocartelle sono nei Documenti. Quando un collega aggiorna un contratto su
> SharePoint, al giro dopo il documento prende la versione nuova e quella di prima resta tra le versioni precedenti.

## Le pagine

- [Collegamenti](url:sharepoint:collegamenti_lista): le cartelle collegate dell'azienda, con «Nome», «Cartella dei
  Documenti», «Verso», «Modalità», «Attivo», «Da controllare», «Ultimo giro» e «Ultimo esito». Si filtrano per verso,
  modalità, attivo e «Da controllare», per trovare i collegamenti il cui ultimo giro non è riuscito.
- [File allineati](url:sharepoint:file_lista): quale documento corrisponde a quale file di SharePoint, con «Percorso su
  SharePoint», «Documento», «Collegamento», «Versione in adabox» e «Allineato il». Si filtrano per collegamento. Le
  righe nascono e si aggiornano da sole a ogni giro.

La scheda di un collegamento ha le sezioni «Collegamento», «Dove, su SharePoint» e «Credenziali, solo per un
collegamento vero», poi «Come funziona»: che cosa fa quel verso, quanti file sono allineati, l'esito dell'ultimo giro
e, sotto «Da guardare:», i file su cui l'ultimo giro ha qualcosa da dire, con il motivo. In cima a «Come funziona»
compare «Da controllare» quando l'ultimo giro non è riuscito. In prova c'è anche la sezione «Sulla SharePoint finta»,
con i file che ci sono.

I documenti che arrivano da SharePoint sono documenti dei [Documenti](url:documenti:archivio) come gli altri: li vede
solo chi vede la cartella collegata, e le sottocartelle create dall'allineamento ne prendono i permessi. Anche le
pagine di SharePoint seguono i permessi dei Documenti: chi ha accesso all'app vede tutti i collegamenti dell'azienda,
con il nome della cartella collegata, ma i nomi e i percorsi dei file solo delle cartelle che vede nei Documenti. In
«File allineati» le righe degli altri file non compaiono; sotto «Da guardare:» dei file delle cartelle che non vedi
leggi solo quanti sono, e i file della SharePoint finta li vede solo chi vede la cartella collegata con tutte le
sottocartelle. L'«Ultimo esito» non ha mai nomi di file: dice quanti sono da guardare.

## I tre versi

- **«Da SharePoint ad adabox»**, di partenza: a ogni giro si leggono i file della cartella su SharePoint, con le
  sottocartelle, e quelli nuovi o cambiati si copiano nella cartella dei Documenti. Le sottocartelle di SharePoint
  diventano cartelle dei Documenti con lo stesso nome, accorciato a 120 caratteri se è più lungo (su SharePoint resta
  com'è, e i file restano lì). Ciò che cambi in AdaBox non parte verso SharePoint.
- **«Da adabox a SharePoint»**: a ogni giro i documenti della cartella e delle sue sottocartelle, nuovi o cambiati, si
  copiano su SharePoint; se la cartella su SharePoint manca, si crea. Ciò che cambi su SharePoint non torna in AdaBox.
- **«Nei due versi»**: a ogni giro prima si copia in AdaBox ciò che è cambiato su SharePoint, poi su SharePoint ciò
  che è cambiato in AdaBox.

Il verso si cambia quando vuoi: i file già allineati restano abbinati.

### Modifiche e conflitti

- Con «Da SharePoint ad adabox» e «Nei due versi», un file cambiato su SharePoint diventa una versione nuova del
  documento, e quella di prima resta tra le versioni precedenti; un file rinominato o spostato su SharePoint si porta
  dietro il documento, anche in un'altra sottocartella.
- Con «Da adabox a SharePoint» e «Nei due versi», un documento cambiato in AdaBox aggiorna il suo file su SharePoint,
  quello che il collegamento gli ha abbinato; un documento rinominato o spostato fa rinominare o spostare quel file,
  senza lasciare doppioni.
- Con «Da SharePoint ad adabox» un documento cambiato in AdaBox resta così finché il file non cambia su SharePoint:
  allora arriva il file di SharePoint e la tua versione resta tra le precedenti. Con «Da adabox a SharePoint» una
  modifica fatta su SharePoint resta lì finché il documento non cambia in AdaBox, che allora la sostituisce.
- Con «Nei due versi», se tra un giro e l'altro un file cambia da tutte e due le parti vince SharePoint: il documento
  prende il file di SharePoint e il tuo resta tra le versioni precedenti. Sotto «Da guardare:» c'è «… cambiato da
  entrambe le parti: tenuto quello di SharePoint, quello di adabox è tra le versioni precedenti».
- Un documento bloccato in AdaBox non prende le modifiche di SharePoint finché non si sblocca, e sotto «Da guardare:»
  c'è «… è bloccato in adabox da …: si aggiorna dopo lo sblocco». Con «Nei due versi», se intanto chi l'ha bloccato lo
  cambia, la sua versione non va su SharePoint e non sostituisce quella cambiata là: sotto «Da guardare:» c'è «…
  cambiato da entrambe le parti, ma è bloccato in adabox da …: non va su SharePoint, …». Dopo lo sblocco arriva il file
  di SharePoint e la versione di AdaBox resta tra le precedenti, o in una copia se i Documenti non tengono versioni.
- Un file nuovo su SharePoint con lo stesso nome di un documento bloccato della stessa cartella aspetta lo sblocco,
  invece di diventarne subito una versione nuova: sotto «Da guardare:» c'è «…: in adabox c'è un documento con lo
  stesso nome, bloccato da …: il file ne diventa una versione nuova dopo lo sblocco».
- Le versioni precedenti sono quelle che tengono i Documenti: al massimo quante ne dice l'impostazione «Versioni
  precedenti da tenere per ogni documento», di partenza 10. Con 0 non ne resta nessuna: il file che arriva da
  SharePoint sostituisce il documento. Se però il documento era cambiato anche in AdaBox dall'ultimo giro, il tuo
  contenuto non si perde: resta in un documento nuovo della stessa cartella, per esempio
  «Listino (copia di adabox).txt», e sotto «Da guardare:» c'è «… cambiato da entrambe le parti: tenuto quello di
  SharePoint, quello di adabox è nel documento …». Con «Nei due versi» nello stesso giro anche la copia va su
  SharePoint.
- Su SharePoint AdaBox non sostituisce mai un file che non è il suo: un documento che carica, rinomina o sposta e che
  là trova già un altro file con lo stesso nome nella stessa cartella prende un nome nuovo, per esempio
  «Offerta (2).pdf». Sotto «Da guardare:» c'è «… su SharePoint c'è già un altro file con questo nome, il documento è
  lì come …»; in AdaBox il nome resta com'è, e ai giri dopo il documento aggiorna il file con il nome nuovo. Anche i
  caratteri che SharePoint non ammette nei nomi diventano `_` solo su SharePoint.

### Eliminazioni

- Un file tolto da SharePoint, con «Da SharePoint ad adabox» o «Nei due versi», manda il documento nel cestino dei
  Documenti, da dove si recupera. Le cartelle dei Documenti restano, anche vuote.
- Da SharePoint AdaBox non toglie mai un file: un documento che cestini in AdaBox resta su SharePoint. Con «Da adabox
  a SharePoint» un file tolto da SharePoint torna al giro dopo, finché il documento c'è in AdaBox.
- Con «Da SharePoint ad adabox» o «Nei due versi» un documento che cestini in AdaBox resta nel cestino, ma se il file
  cambia su SharePoint la versione nuova finisce nel documento cestinato. Se lo elimini per sempre dal cestino, al giro
  dopo il file torna da SharePoint come documento nuovo. Per toglierlo davvero, toglilo da SharePoint.

### Che cosa non passa

- I file oltre la dimensione massima dei Documenti, o di un tipo che i Documenti non accettano, restano fuori; valgono
  anche le quote. L'esito dice quanti sono «Da guardare:», la scheda del collegamento quali e perché.
- A ogni giro si copiano al massimo 200 file per verso: con tanti file il primo allineamento richiede più giri. Se la
  cartella su SharePoint ha più di 5000 voci, se ne leggono solo le prime e non si cestina niente, e l'esito lo dice.
- Le sottocartelle vuote dei Documenti nascono su SharePoint solo quando ci entra un documento. I documenti che sono
  allegati dei record non partono verso SharePoint.

## Come si fa

### Collegare una cartella {permesso: sharepoint.add_collegamentosharepoint}

1. In [Collegamenti](url:sharepoint:collegamenti_lista) premi «Nuovo».
2. In «Collegamento» scrivi il «Nome», per riconoscerlo, e scegli la «Cartella dei Documenti» e il «Verso». La
   «Modalità» parte da «Prova, senza uscire in rete»: lasciala così per la prima prova (vedi sotto).
3. In «Dove, su SharePoint» scrivi il «Sito SharePoint», cioè l'indirizzo del sito, la «Raccolta documenti» (vuota vuol
   dire quella predefinita del sito) e la «Cartella su SharePoint» dentro la raccolta (vuota vuol dire tutta la
   raccolta), per esempio «Commerciale/Contratti».
4. Lascia acceso «Attivo» e premi «Salva».

La cartella può essere dell'archivio o di uno spazio condiviso, non di uno spazio personale. Nella «Cartella dei
Documenti» compaiono solo le cartelle che vedi nei Documenti insieme a tutte le loro sottocartelle: il collegamento le
porta tutte su SharePoint, o ci scrive dentro. Una cartella sta in un solo collegamento, con le sue sottocartelle: se
è già dentro un altro collegamento, o lo contiene, AdaBox non salva e dice quale.

Un collegamento su una cartella che non vedi nei Documenti, o di cui non vedi qualche sottocartella, lo vedi ma non
lo modifichi, non lo elimini e non ne premi i pulsanti: lo gestisce chi vede tutte le sue cartelle.

### Provare senza SharePoint {permesso: sharepoint.change_collegamentosharepoint}

In «Prova, senza uscire in rete» risponde una SharePoint finta, dentro AdaBox: serve a vedere che cosa farà il
collegamento prima di usare quella vera.

1. Apri il collegamento e premi «Verifica il collegamento»: sulla SharePoint finta nasce la cartella, con il file
   Benvenuto.txt.
2. Premi «Simula un file nuovo su SharePoint» o «Simula una modifica su SharePoint», poi «Sincronizza ora».
3. Guarda «Sulla SharePoint finta», l'esito in «Come funziona» e la cartella nei [Documenti](url:documenti:archivio).

Anche in prova l'allineamento gira ogni 15 minuti e i documenti che arrivano sono veri. Nei versi verso SharePoint,
invece, sulla SharePoint finta tornano solo i file della prova (Benvenuto.txt e quelli simulati) quando li cambi in
AdaBox: gli altri documenti della cartella partono con il collegamento vero, e l'esito dice quanti sono («In prova i
documenti veri non vanno sulla SharePoint finta: … partiranno con il collegamento vero.»).

### Passare al collegamento vero {permesso: sharepoint.change_collegamentosharepoint}

1. Apri il collegamento, premi «Modifica» e in «Modalità» scegli «Vera».
2. In «Credenziali, solo per un collegamento vero» scrivi «Tenant (ID della directory)», «Client id (ID
   dell'applicazione)» e «Client secret» dell'app registrata in Microsoft Entra ID (vedi
   [Le credenziali di Microsoft 365](guida:sharepoint#le-credenziali-di-microsoft-365)). Controlla «Sito SharePoint»,
   «Raccolta documenti» e «Cartella su SharePoint» e premi «Salva».
3. Premi «Verifica il collegamento». Se AdaBox risponde che il collegamento funziona, premi «Sincronizza ora» o
   aspetta il giro.

Salvando, AdaBox mette nel cestino dei Documenti i file della prova arrivati nella cartella, Benvenuto.txt e quelli
simulati, così non finiscono sulla SharePoint vera, e lo dice: «Nel cestino dei Documenti i file della prova: …».
Quelli bloccati restano («Restano, perché bloccati: …»): toglili tu dopo lo sblocco.

Il «Client secret» si salva cifrato e non si rivede: per non cambiarlo lascia il campo vuoto. Cambiare modalità,
sito, raccolta, cartella su SharePoint o cartella dei Documenti azzera gli abbinamenti dei file: al giro dopo tutto si
riallinea da capo. Un file che arriva da SharePoint con lo stesso nome di un documento della cartella ne diventa una
versione nuova (un documento nuovo, se l'azienda non tiene le versioni); un documento che parte verso SharePoint e là
trova un file con il suo nome prende un nome nuovo, come «Offerta (2).pdf».

### Allineare subito e leggere l'esito {permesso: sharepoint.change_collegamentosharepoint}

1. Apri il collegamento e premi «Sincronizza ora». AdaBox risponde «Allineamento accodato: l'esito compare qui sotto.»;
   su un collegamento spento dice «Il collegamento è spento.»
2. Dopo poco, in «Come funziona», leggi l'esito: per esempio «… file copiati da SharePoint, … file copiati su
   SharePoint.».
3. Se l'esito dice «Da guardare: … file, nella scheda del collegamento.», sotto c'è l'elenco con il motivo: i file che
   non sono passati, quelli cambiati da entrambe le parti, i documenti che su SharePoint hanno preso un nome nuovo.
   Dei file in cartelle che non vedi nei Documenti leggi solo quanti sono. Se c'è «Da controllare» l'ultimo giro non è
   riuscito, e l'esito dice che cosa sistemare: per esempio «Accesso a Microsoft rifiutato: controlla tenant, client
   id e client secret (…).»

Nessuno riceve un avviso quando un giro non riesce: guarda ogni tanto [Collegamenti](url:sharepoint:collegamenti_lista),
filtrando per «Da controllare».

### Fermare o togliere un collegamento {permesso: sharepoint.change_collegamentosharepoint}

1. Per fermarlo apri il collegamento, premi «Modifica», spegni «Attivo» e premi «Salva»: i giri si fermano, documenti e
   file restano dove sono. Quando lo riaccendi riparte da dove era.
2. Per toglierlo premi «Elimina»: i documenti restano nei Documenti e i file su SharePoint, si perdono solo gli
   abbinamenti.

Finché è collegata, la cartella dei Documenti non si elimina.

## Chiedilo ad Ada {app: ai}

Ada legge i collegamenti che puoi vedere: nome, cartella dei Documenti, verso, modalità, se è attivo, sito, raccolta e
cartella su SharePoint, ultimo giro e ultimo esito (in breve, senza nomi di file: l'elenco «Da guardare:» è solo nella
scheda). Legge anche i file allineati delle cartelle che vedi nei Documenti: percorso su SharePoint, documento,
collegamento, versione e quando è stato allineato. Non preme «Sincronizza ora», «Verifica il collegamento» né i
pulsanti della prova.

> **Esempio.** «Com'è andato l'ultimo giro del collegamento Contratti?» · «Quali file sono stati allineati oggi?» ·
> «Quali cartelle sono collegate a SharePoint, e in che verso?»

Se un file allineato è di una cartella dei Documenti riservata per l'assistente, o un collegamento ne contiene una, la
chat che apre quel file o quel collegamento diventa riservata: da lì risponde solo un modello che gira nei server
dell'azienda. Lo stesso se la chat cerca o conta tra i file allineati o i collegamenti finché ce n'è uno così. Le chat
AI esterne collegate ad AdaBox non li leggono.

### Farle cambiare un collegamento {funzione: ai.scritture} {permesso: sharepoint.change_collegamentosharepoint}

Puoi chiederle di spegnere un collegamento o di cambiarne il verso: Ada prepara la modifica e la salva solo quando
confermi. Valgono le regole della pagina: solo i collegamenti che puoi modificare, e come cartella solo una che vedi
con tutte le sottocartelle. Il «Client secret» scrivilo tu nel collegamento, non nella chat.

## Per chi amministra {permesso: sharepoint.change_collegamentosharepoint}

### Ogni quanto si allinea

Ogni 15 minuti il lavoro pianificato «Allineamento con SharePoint» mette in coda un giro per ogni collegamento attivo,
anche in prova: uno lento o in errore non ferma gli altri. Un collegamento fa un giro alla volta. Quando SharePoint o
la rete non rispondono il giro si riprova da solo, fino a tre tentativi; gli errori che chiedono una persona
(credenziali, sito, permessi) restano nell'«Ultimo esito» fino al primo giro che riesce.

### Le credenziali di Microsoft 365

Per il collegamento vero serve un'app registrata in Microsoft Entra ID della vostra organizzazione, con l'accesso al
sito: quali permessi le servono lo dicono l'aiuto del campo «Client secret» e la sezione «Come funziona» della
scheda. Con «Da SharePoint ad adabox» basta leggere il sito; con gli altri due versi serve anche scriverci. Il tenant
è nella panoramica di Microsoft Entra ID; va bene anche il dominio che finisce in .onmicrosoft.com. AdaBox entra a
nome dell'app, non di una persona, e vede solo i siti a cui l'app ha accesso.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per SharePoint decide che cosa si fa.

- **Sola lettura** e **Lavoro**: vedono «Collegamenti», «File allineati» e la scheda di ogni collegamento, senza
  cambiare niente. Vedono tutti i collegamenti dell'azienda, ma i nomi dei file solo delle cartelle che vedono nei
  Documenti.
- **Responsabile**: crea, modifica, spegne ed elimina i collegamenti, preme «Sincronizza ora», «Verifica il
  collegamento» e i pulsanti della prova, ed elimina le righe dei file allineati (al giro dopo il file si riabbina).
  Nella «Cartella dei Documenti» sceglie solo tra le cartelle dell'archivio e degli spazi condivisi che vede nei
  Documenti con tutte le sottocartelle, e i collegamenti su cartelle che non vede tutte li guarda soltanto. Senza
  l'accesso ai Documenti non collega nessuna cartella.
