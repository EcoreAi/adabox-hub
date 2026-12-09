Con Connettori AdaBox lavora accanto al software che l'azienda ha già. Tiene allineati persone, aziende e opportunità
con HubSpot, Salesforce, Zoho CRM o Odoo; avvisa un altro programma, con un messaggio firmato, quando in AdaBox un
record nasce, cambia o si elimina (i webhook); ricorda a quale record esterno corrisponde ogni record di AdaBox.

> **Esempio.** Il commerciale inserisce in HubSpot la persona Giulia Ferrari, di Verdi Arredamenti Srl. Nel
> collegamento «HubSpot» comanda «Il sistema esterno: i dati arrivano qui»: al giro successivo, entro un quarto
> d'ora, tra i contatti di AdaBox ci sono l'azienda e la persona, collegata alla sua azienda. Se in HubSpot le
> cambiano il telefono, al giro dopo cambia anche in AdaBox; se lo cambi in AdaBox, in HubSpot resta quello di prima.

## Le pagine

- [Collegamenti](url:connettori:collegamenti_lista): i legami con i CRM, uno per sistema in ogni azienda, con
  «Sistema», «Modalità», «Chi comanda», «Attivo», «Ultimo giro» e «Ultimo esito». Nella scheda, «Come funziona»
  riassume che cosa passa davvero (le opportunità solo con l'app CRM; da Odoo anche appuntamenti e ordini di vendita,
  se li hai scelti) e in che verso, quanti record sono collegati («Collegati: … persone, … aziende, … opportunità») e
  l'ultimo esito. «Da controllare» vuol dire che l'ultimo giro o l'ultima scrittura non è riuscita per un motivo da
  sistemare, per esempio un token sbagliato, o che il giro ha saltato dei record con un collegamento esterno rotto. Se
  il sistema per un momento non risponde «Da controllare» non compare: «Ultimo esito» finisce con «si riprova più
  tardi» e AdaBox riprova da solo. In prova c'è anche «Sul sistema finto», con i record che contiene il CRM finto.
- [Webhook](url:connettori:webhook_lista): gli indirizzi da avvisare, con «Nome», «Indirizzo», «Attivo»,
  «Fallimenti di fila» e «Disattivato da solo il». Nella scheda c'è «Ultime consegne», le ultime dieci; chi può
  modificare i webhook vede anche «Chiave e firma», con la chiave con cui il sistema che riceve riconosce gli avvisi
  di AdaBox.
- [Consegne](url:connettori:consegne_lista): ogni avviso partito o da partire, con «Evento», «Webhook», «Stato» («In
  coda», «Consegnata», «Fallita» o «Saltata»), «Tentativi», «Risposta HTTP», «Errore», «Creata il» e «Consegnata il».
  Si filtra per stato, webhook e data e si cerca per evento ed errore. Le consegne non si cambiano e non si eliminano:
  dopo 30 giorni si cancellano da sole, tranne quelle ancora in coda.
- [Collegamenti esterni](url:connettori:riferimenti_lista): le corrispondenze tra un record di AdaBox e uno esterno,
  con «Sistema», «Tipo di record», «Record» (il numero del record in AdaBox), «Identificativo esterno» e «Creato il».
  Le scrive AdaBox a ogni giro; si possono anche aggiungere a mano.

Dal menu con il tuo nome, «I miei account esterni» è la pagina dove colleghi il tuo account di Odoo, quando l'azienda
lo usa con «Ogni utente con la sua chiave». Un ordine di vendita arrivato da Odoo ha in cima alla scheda «Da Odoo» e
l'avviso «Questo ordine arriva da Odoo e si aggiorna da lì…»: in AdaBox si consulta e basta.

## Come si fa

### Collegare un CRM {permesso: connettori.add_collegamentoesterno}

1. In [Collegamenti](url:connettori:collegamenti_lista) premi «Nuovo».
2. Scegli il «Sistema» («HubSpot», «Salesforce», «Zoho CRM» o «Odoo») e lascia la «Modalità» su «Prova, senza uscire
   in rete»: risponde un CRM finto, con lo stesso formato di quello vero.
3. In «Chi comanda» scegli il verso dei dati: «Il sistema esterno: i dati arrivano qui» oppure «Adabox: i dati partono
   da qui» (vedi sotto).
4. Scegli che cosa passa. Le persone passano sempre; «Anche le aziende» e «Anche le opportunità» sono accese di
   partenza, e le opportunità servono all'app CRM. Per Odoo vedi anche
   [le scelte solo per Odoo](guida:connettori#le-scelte-solo-per-odoo).
5. Premi «Salva», poi nella scheda premi «Verifica il collegamento»: AdaBox risponde «… risponde: il collegamento
   funziona.» oppure dice che cosa non va.

In prova, «Simula un cliente nuovo» crea sul CRM finto una persona e, se il collegamento le comprende, la sua azienda
e un'opportunità: li vedi in «Sul sistema finto». Premi «Sincronizza ora»: AdaBox risponde «Lettura accodata: l'esito
compare qui sotto.» e poco dopo i record sono in AdaBox. «Simula una modifica» cambia il ruolo di una persona e porta
un'opportunità alla fase dopo. Le simulazioni servono quando comanda il sistema esterno: quando comanda AdaBox, ciò che
nasce sul CRM finto non arriva, e i due pulsanti non ci sono.

Quando sei pronto premi «Modifica», metti la «Modalità» su «Vera» e riempi «Credenziali, solo per un collegamento
vero». L'aiuto sotto ogni campo dice dove trovare i dati in ogni sistema:

- **HubSpot**: il token di un'app privata, in «Token o refresh token».
- **Salesforce**: il My Domain in «Indirizzo», poi «Client id» e «Client secret» della Connected App.
- **Zoho CRM**: il data center in «Indirizzo» (com, eu e così via), poi «Client id», «Client secret» e, in «Token o
  refresh token», il refresh token del Self Client.
- **Odoo**: l'indirizzo https di Odoo in «Indirizzo», il nome del «Database» se l'indirizzo ne serve più d'uno e, in
  «Token o refresh token», la chiave API di un utente tecnico. Con «Ogni utente con la sua chiave» la chiave tecnica
  non serve: ognuno mette la sua.

Token e segreti si salvano cifrati e non si mostrano più: la volta dopo, sotto il campo, c'è «Già inserito: lascia
vuoto per non cambiarlo.». Se cambi «Sistema», quelli salvati si cancellano. Passando da prova a vera AdaBox toglie le
persone, le aziende e le opportunità che il giro in prova ha creato dal CRM finto (con nomi come Giulia Ferrari e
indirizzi email di example.com), dimentica i collegamenti ai record finti e rilegge tutto da capo. Dopo il salvataggio
un messaggio elenca che cosa ha tolto: «Tolti i record arrivati dal sistema finto durante la prova: …». Restano i
record che altri dati usano, per esempio con un ordine, una nota o un allegato, con le aziende delle persone che
restano: il messaggio li elenca dopo «Restano, perché altri dati li usano: …», e se non servono li elimini a mano.
Restano anche i contatti che c'erano già in AdaBox e che la prova ha solo agganciato.

Ogni azienda ha un collegamento per sistema: se il sistema c'è già AdaBox avvisa «Questo sistema è già collegato:
modifica il collegamento che c'è.». Per fermare un collegamento senza perderlo togli la spunta ad «Attivo».

#### Quando comanda il sistema esterno

Ogni 15 minuti AdaBox legge i record cambiati nel CRM e li copia qui: prima le aziende, poi le persone, poi le
opportunità. La prima volta legge tutto; se i record sono tanti, il resto arriva nei giri successivi. «Sincronizza
ora» fa partire subito un giro, e «Ultimo esito» dice com'è andato, per esempio «Creati 3, aggiornati 1, uguali 40».

- Una persona si riconosce dal collegamento, poi dall'email e, senza email, dal nome tra le persone della sua azienda.
  Per email si cerca solo tra i contatti di tipo persona: un'azienda di AdaBox con la stessa email (per esempio
  l'indirizzo generico della ditta) non si tocca. Se non c'è, nasce un contatto nuovo, segnato come cliente e
  collegato alla sua azienda. Passano nome, email, telefoni, ruolo e indirizzo.
- Un'azienda si riconosce dal collegamento, poi dalla partita IVA (arriva solo da Odoo), poi dal nome. Passano nome,
  telefono, indirizzo, sito e nazione; da Odoo anche email, partita IVA e codice fiscale.
- Un'opportunità porta titolo, valore atteso, chiusura prevista, fase e cliente: l'azienda o, se manca, la persona.
  Le fasi si abbinano per nome; se un nome non c'è, alla fase con la probabilità più vicina. Chiusa vinta diventa
  vinta, chiusa persa diventa persa. Le opportunità nuove hanno come «Origine» il nome del sistema. Le fasi sono
  quelle del CRM di AdaBox (vedi [la guida del CRM](guida:crm#le-fasi)): se non ce ne sono, le opportunità si saltano.

Le modifiche che fai in AdaBox non partono verso il CRM e, quando quel record cambia di là, i campi che arrivano
tornano al valore di là.

Se un record del CRM ha un collegamento esterno che punta a un record che in AdaBox non c'è (un numero sbagliato
scritto a mano, o un contatto arrivato dal CRM e poi eliminato in AdaBox), il giro salta quel record e va avanti con
gli altri. Il collegamento mostra «Da controllare» e «Ultimo esito» finisce con «saltati … record con un collegamento
esterno a un record che in adabox non c'è (…): correggili o eliminali in «Collegamenti esterni»», con gli
identificativi esterni tra parentesi: cercali in [Collegamenti esterni](url:connettori:riferimenti_lista).

#### Quando comanda AdaBox

Ogni contatto salvato in AdaBox (le persone con un'email e, con «Anche le aziende», le aziende) e, con «Anche le
opportunità», ogni opportunità si scrive nel CRM poco dopo, con le associazioni: la persona alla sua azienda,
l'opportunità al cliente. Di là una persona si cerca per email; un'azienda per partita IVA (solo in Odoo), poi per
dominio del sito, poi per nome; se non c'è si crea. Le persone senza email non partono. Se la persona o l'azienda
trovata di là è già collegata a un altro contatto di AdaBox (per esempio due contatti con la stessa email), AdaBox non
la cambia e «Ultimo esito» dice «Il record … è già collegato a un altro record di adabox (numero …): controlla in
«Collegamenti esterni».». Se di là ci sono più persone con la stessa email, AdaBox non ne crea un'altra e lo dice:
«Su … ci sono più persone con l'email …: collegane una a mano.». «Sincronizza ora» manda di là tutti i contatti e le
opportunità dell'azienda: «Scrittura
accodata per … contatti e … opportunità.». Le modifiche fatte nel CRM non tornano qui, e i giri ogni 15 minuti non ci
sono.

#### Che cosa vale sempre

- Non si cancella mai nulla, in nessun verso, e un campo vuoto non cancella un valore. Attività ed email non passano.
- Se una chiave porta a più record (due contatti con la stessa email, due aziende con lo stesso nome) AdaBox non
  sceglie a caso: salta il record e lo dice in «Ultimo esito», per esempio «saltati 1 (senza nome o con più contatti
  per la stessa email)». Quando nel CRM ci sono due aziende con lo stesso nome, o due persone con la stessa email,
  l'errore finisce con «collegane una a mano.»: vedi più sotto come si fa.
- Quello che arriva dal CRM non riparte verso il CRM e non fa partire i webhook.

### Collegare il tuo account esterno

1. Dal menu con il tuo nome apri «I miei account esterni». C'è un riquadro per ogni sistema che l'azienda usa con
   «Ogni utente con la sua chiave»; se non ce n'è nessuno, la pagina dice «La tua azienda non ha collegamenti da
   attivare con il tuo account.».
2. In Odoo crea una chiave API: il tuo nome in alto a destra, «Preferenze», «Sicurezza dell'account», «Nuova chiave
   API».
3. Incollala in «La tua chiave API di Odoo» e premi «Collega». AdaBox chiede a Odoo chi sei: se la chiave va bene
   risponde «Account di Odoo collegato: i tuoi dati arrivano tra poco.», altrimenti «La chiave non funziona: …».
4. Il riquadro mostra «Collegato» e, finita la prima lettura, «Ultimo giro …» con ciò che è arrivato.

Da quel momento, ogni 15 minuti, arrivano con la tua chiave i contatti e le opportunità che Odoo mostra a te (e, se
l'azienda li ha scelti, appuntamenti e ordini di vendita): in AdaBox li vedi tu e chi li vede in Odoo. «Sincronizza
ora» fa un giro subito; in «Cambia la chiave API» incolli una chiave nuova e premi «Aggiorna». «Scollega» dimentica la
chiave: i dati arrivati restano, ma non li vedi più; per togliere del tutto l'accesso revoca la chiave anche in Odoo.
Un account di Odoo si collega a una sola persona: se l'ha già collegato un altro, AdaBox risponde «Questo account di
Odoo è già collegato da …».

«Da ricollegare» vuol dire che l'ultimo giro non è riuscito per un motivo da sistemare, di solito la chiave scaduta o
revocata: serve una chiave nuova. Quando Odoo per un momento non risponde non compare: l'esito finisce con «si riprova
più tardi» e AdaBox riprova da solo.

Se l'azienda ha acceso «Le modifiche fatte in adabox tornano lì», i contatti e le opportunità che salvi in AdaBox si
scrivono in Odoo con la tua chiave, quindi con i tuoi permessi di Odoo. Se Odoo rifiuta, nei messaggi del record
compare «Non scritto in Odoo con l'account di …: …». Se non hai collegato il tuo account, le tue modifiche restano
solo in AdaBox e il record lo dice: «Non scritto in Odoo: … non ha collegato il suo account in «I miei account
esterni».». Lo stesso quando il record lo salva un lavoro automatico: «Non scritto in Odoo: l'ha salvato un lavoro
automatico, che non ha la chiave di un utente.». Un contatto o un'opportunità nati in AdaBox, una volta scritti in
Odoo con la tua chiave, restano visibili ai colleghi come prima.

### Avvisare un altro programma con un webhook {permesso: connettori.add_webhook}

1. In [Webhook](url:connettori:webhook_lista) premi «Nuovo» e scrivi un «Nome».
2. In «Indirizzo» scrivi l'indirizzo che riceve gli avvisi: deve iniziare con https:// e non avere un numero di porta
   particolare, altrimenti AdaBox risponde «Indirizzo non valido: …». Deve essere raggiungibile da Internet.
3. In «Eventi» scrivi, uno per riga, che cosa ascoltare. Un evento è app, tipo di record e azione («creato»,
   «aggiornato» o «eliminato»), in minuscolo: per esempio `contatti.contatto.creato`, `crm.opportunita.aggiornato`,
   `vendite.ordinevendita.creato`. L'asterisco vale per qualsiasi cosa: `contatti.contatto.*` sono tutti gli eventi
   dei contatti, `*.eliminato` ogni eliminazione, `*` tutto.
4. Lascia «Attivo» acceso e premi «Salva»: AdaBox crea la chiave del webhook.
5. Premi «Invia una prova». AdaBox risponde «Prova accodata per …: l'esito è tra le consegne.» e in «Ultime consegne»
   compare l'evento `connettori.prova`.

Quando nell'azienda del webhook un record nasce, cambia o si elimina, parte un avviso per ogni webhook attivo che
ascolta quell'evento. Valgono i record di un'azienda che hanno una pagina in AdaBox, tranne quelli che custodiscono
chiavi, come i webhook stessi. I dati si leggono al momento di spedire: più modifiche ravvicinate fanno un avviso
solo, con i dati più recenti; di un record eliminato parte solo il numero. Il messaggio porta il nome dell'evento,
l'azienda e i dati del record, gli stessi che dà l'API di AdaBox. Un evento in maiuscolo o con spazi non si salva
(«Eventi non validi: …»), e nemmeno un nome che non esiste, come `contatti.contatti.creato` («Eventi che non
esistono: …»): l'aiuto sotto «Eventi» elenca i tipi di record che mandano avvisi. Scegli solo gli eventi che servono:
con `*` partono anche i dati del personale e delle fatture.

Dai a chi programma il sistema che riceve la sezione «Chiave e firma»: dice come verificare che l'avviso venga da
AdaBox e come non contarlo due volte. «Cambia la chiave» apre una finestra che avvisa che la chiave di adesso smette
subito di valere: premi «Cambia la chiave» per confermare, oppure «Annulla». AdaBox risponde «Nuova chiave generata:
aggiornala anche sul sistema che riceve.»: fino a quando il sistema che riceve non la aggiorna, i suoi controlli
scartano gli avvisi.

Per chiamare un indirizzo solo quando una regola lo decide (per esempio quando un ordine supera una cifra) c'è anche
«Chiama un webhook» nelle [Regole](url:automazioni:regole) delle Automazioni: è un'altra cosa, con il suo segreto
facoltativo, e i suoi avvisi non compaiono in [Consegne](url:connettori:consegne_lista).

### Seguire le consegne e riprovare quelle fallite {permesso: connettori.view_consegnawebhook}

1. Apri [Consegne](url:connettori:consegne_lista) e filtra per «Stato», per esempio «Fallita», o per webhook. Le
   ultime dieci di ogni webhook sono anche in «Ultime consegne», nella sua scheda.
2. Apri la consegna: «Errore» e «Risposta HTTP» dicono che cosa è successo, per esempio «Risposta 500» o un errore di
   rete.
3. Sistemato il problema dall'altra parte, premi «Riprova»: la consegna torna «In coda» con i tentativi azzerati e
   AdaBox risponde «Consegna rimessa in coda.». Il pulsante c'è solo sulle consegne «Fallita», per chi può modificare
   i webhook.

Una consegna riesce se il sistema che riceve risponde con un codice tra 200 e 299 entro 10 secondi; un reindirizzamento
non si segue e conta come errore. Se non riesce resta «In coda» e AdaBox riprova da solo dopo 1 minuto, 5 minuti, 30
minuti e altri 30 minuti: al quinto tentativo andato male diventa «Fallita». Se l'indirizzo non è raggiungibile da
Internet, in «Errore» compare «Indirizzo rifiutato: …».

Dopo 20 tentativi falliti di fila, contando tutte le consegne del webhook, il webhook si spegne da solo: «Attivo» si
toglie, «Disattivato da solo il» dice quando e nella scheda compare «Spento». Una consegna riuscita azzera il conto.
Mentre il webhook è spento gli avvisi non nascono: ciò che cambia in quel periodo non arriverà mai. Le consegne già in
coda diventano «Saltata», con errore «webhook disattivato». «Saltata» con «record non più presente» vuol dire che il
record è stato eliminato prima della spedizione.

Per riaccendere un webhook premi «Modifica», spunta «Attivo» e salva: «Fallimenti di fila» riparte da zero,
«Disattivato da solo il» si svuota e «Spento» sparisce dalla scheda. Conviene prima sistemare il sistema che riceve,
poi riaccendere e premere «Invia una prova». Anche «Riprova» va premuto a webhook acceso: su un webhook spento AdaBox
risponde «Il webhook è spento: riaccendilo prima (in «Modifica» spunta «Attivo»), poi premi «Riprova».» e la consegna
resta «Fallita».

### Collegare a mano un record a quello esterno {permesso: connettori.add_riferimentoesterno}

Serve quando AdaBox salta un record perché non sa quale scegliere, o per agganciare un contatto che c'è già invece di
crearne un doppione.

1. Prendi l'identificativo del record nel CRM (il CRM lo mostra, di solito nell'indirizzo della sua pagina) e il numero
   del record in AdaBox: è il numero in fondo all'indirizzo della sua scheda (in /contatti/contatti/42/ è 42).
2. In [Collegamenti esterni](url:connettori:riferimenti_lista) premi «Nuovo».
3. In «Sistema» scegli «HubSpot», «Salesforce», «Zoho CRM» o «Odoo».
4. Scegli il «Tipo di record» (per esempio «Contatti | contatto» o «CRM | opportunità») e scrivi «Record» e
   «Identificativo esterno». Per un contatto di tipo azienda scrivi `companies:` davanti all'identificativo, per
   esempio `companies:4711`: così AdaBox distingue le aziende dalle persone. Se lo dimentichi AdaBox non salva e
   risponde «Il contatto … è un'azienda: scrivi companies: davanti all'identificativo, …»; davanti all'identificativo
   di una persona risponde invece «… companies: va solo davanti agli identificativi delle aziende.».
5. Ricontrolla e premi «Salva».

Se il record non c'è, o è di un'altra azienda, AdaBox risponde «Il record non esiste in questa azienda.». Un record
ha un solo collegamento per sistema, e un record esterno uno solo per tipo: se c'è già, AdaBox non salva e lo dice.
Che il numero sia quello giusto, invece, AdaBox non lo può sapere: con il numero di un altro contatto i dati del CRM
finiscono su quello, quindi ricontrolla. Se elimini un collegamento, la prossima volta che il record passa AdaBox
prova a riconoscerlo di nuovo (per email, partita IVA o nome) e, se non ci riesce, ne crea uno nuovo.

## Chiedilo ad Ada {app: ai}

Ada legge, se puoi vederli, i collegamenti (sistema, modalità, chi comanda, se è attivo, ultimo giro e ultimo esito),
i webhook (nome, indirizzo, eventi, se è attivo, fallimenti di fila e quando si è spento da solo), le consegne
(evento, webhook, stato, tentativi, risposta, errore e date) e i collegamenti esterni. Non legge chiavi, token e
segreti. Non preme i pulsanti di Connettori: «Invia una prova», «Cambia la chiave», «Riprova», «Sincronizza ora»,
«Verifica il collegamento» e le simulazioni li premi tu dalla pagina.

> **Esempio.** «Quali consegne sono fallite questa settimana, e con quale errore?» · «C'è un webhook che si è spento
> da solo?» · «Com'è andato l'ultimo giro con HubSpot?» · «Quanti contatti sono collegati a Salesforce?»

Con un collegamento a Odoo con «Ogni utente con la sua chiave», anche Ada ti mostra solo i contatti, le opportunità,
gli appuntamenti e gli ordini arrivati da Odoo che vedi tu.

### Farle preparare un webhook {funzione: ai.scritture} {permesso: connettori.add_webhook}

Puoi chiederle di creare un webhook o di cambiarne gli eventi, per esempio «Crea un webhook Magazzino che avvisa
https://… quando nasce un ordine di vendita»: Ada prepara la scheda e la salva solo quando confermi. Allo stesso modo
prepara collegamenti esterni e collegamenti ai CRM; token e segreti scrivili tu nella scheda, non nella chat.

## Per chi amministra {permesso: connettori.change_collegamentoesterno}

### Le scelte solo per Odoo

Nel collegamento con Odoo ci sono quattro scelte in più; con gli altri sistemi AdaBox le rifiuta, per esempio con
«Il calendario per ora arriva solo da Odoo.».

- **Anche il calendario**: gli appuntamenti di Odoo arrivano nel calendario di AdaBox, con organizzatore e
  partecipanti interni (solo chi ha collegato il suo account) e i clienti invitati, se sono già arrivati da Odoo.
  Arrivano senza promemoria e da AdaBox non parte nessun invito. Serve l'app Calendario.
- **Anche gli ordini di vendita**: gli ordini di Odoo arrivano in Vendite con le righe, in sola lettura: in AdaBox si
  consultano, ma si modificano, si consegnano e si fatturano in Odoo. Un ordine arriva solo se il suo cliente è già
  arrivato da Odoo. I prodotti delle righe che AdaBox non riconosce per codice o codice a barre si creano nel catalogo.
  Serve l'app Vendite.
- **Ogni utente con la sua chiave**: AdaBox non legge con la chiave di un utente tecnico, ma con quella che ognuno
  collega in «I miei account esterni». Con questa scelta comanda sempre Odoo: altrimenti AdaBox risponde «Con «ogni
  utente con la sua chiave» per ora comanda il sistema esterno: i dati arrivano qui.».
- **Le modifiche fatte in adabox tornano lì**: vale solo con «Ogni utente con la sua chiave». Contatti e opportunità
  salvati in AdaBox si scrivono in Odoo con la chiave di chi li salva; i salvataggi dei lavori automatici e di chi
  non ha collegato l'account restano in AdaBox, e il record lo dice nei suoi messaggi.

Con «Ogni utente con la sua chiave» ogni giro legge, con la chiave di ognuno, ciò che Odoo mostra a lui, con le sue
regole di Odoo: un venditore che in Odoo vede solo le sue opportunità, in AdaBox vede solo quelle. Un record arrivato
da Odoo esiste una volta sola in AdaBox, ma lo vede solo chi lo vede in Odoo: nelle liste, nelle ricerche, nelle
esportazioni, nell'API e per Ada. Vale per contatti, opportunità, appuntamenti e ordini; i prodotti sono un catalogo
comune e li vedono tutti. I record nati in AdaBox seguono le regole di sempre, anche dopo che si scrivono in Odoo con
la chiave di chi li salva.

Chi non ha collegato il suo account non vede nessuno dei record arrivati da Odoo, a meno che abbia il permesso «Vede
anche i dati esterni che il sistema mostra ad altri utenti», che ha chi in Connettori è «Responsabile». Il
venditore di un'opportunità o di un ordine diventa il commerciale in AdaBox, e l'organizzatore di un appuntamento
l'organizzatore, se ha collegato il suo account.
«Verifica il collegamento» qui controlla soltanto che all'indirizzo risponda Odoo («Odoo risponde all'indirizzo. La
chiave la prova ognuno quando collega il suo account in «I miei account esterni».»). «Sincronizza ora» fa partire un
giro per ogni account collegato («Lettura accodata per … account collegati: ognuno vede l'esito in «I miei account
esterni».»); se nessuno ha collegato il suo account risponde «Nessun account collegato: …».

Il filtro vale finché il record ha il suo collegamento esterno, anche se togli la spunta ad «Attivo» o a «Ogni
utente con la sua chiave», o elimini il collegamento: ognuno continua a vedere solo ciò che vedeva. I record che
arrivano dopo senza «Ogni utente con la sua chiave» seguono le regole di sempre. Per rendere visibile a tutti un
record arrivato con la chiave di qualcuno elimina il suo collegamento esterno in
[Collegamenti esterni](url:connettori:riferimenti_lista). Cambiare «Ogni utente con la sua chiave» fa anche
rileggere tutto da capo.

### I lavori pianificati {permesso: core.change_pianificazione}

In «Impostazioni», «Lavori pianificati»:

- **Sincronia con i sistemi esterni**, ogni 15 minuti: un giro per ogni collegamento attivo in cui comanda il sistema
  esterno e, con «Ogni utente con la sua chiave», uno per ogni account collegato di una persona attiva. Se lo spegni i
  dati non arrivano più da soli: resta «Sincronizza ora».
- **Pulizia delle consegne vecchie**, ogni giorno: cancella le consegne di più di 30 giorni, tranne quelle in coda.

«Fallo adesso» lancia un lavoro subito; «Spegni» lo ferma finché non premi «Accendi».

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Connettori decide che cosa si fa.

- **Sola lettura** e **Lavoro**: vedono collegamenti, webhook, consegne e collegamenti esterni, e nella scheda di un
  webhook «Ultime consegne». Non vedono la chiave dei webhook, non creano, non cambiano e non eliminano nulla e non
  premono i pulsanti. Dei dati arrivati da Odoo con «Ogni utente con la sua chiave» vedono solo quelli che Odoo
  mostra a loro.
- **Responsabile**: fa tutto: collegamenti e credenziali, webhook (con la loro chiave), «Riprova» sulle consegne,
  collegamenti a mano. Vede anche tutti i dati arrivati da Odoo con «Ogni utente con la sua chiave»: ha il permesso
  «Vede anche i dati esterni che il sistema mostra ad altri utenti».

Token, refresh token e client secret dei CRM non li vede nessuno, nemmeno il Responsabile: si scrivono nel
collegamento e si salvano cifrati. I ruoli di partenza «Collaboratore» e «Supervisore» hanno «Lavoro» ovunque: chi
amministra le integrazioni va portato a «Responsabile» in Connettori.

«I miei account esterni» la usa ognuno per sé, con qualunque livello, anche «Nessun accesso».
