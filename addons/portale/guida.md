Il Portale clienti è l'area riservata in cui le persone dei tuoi clienti entrano con le loro credenziali e trovano
preventivi, ordini, fatture, richieste di assistenza e progetti della loro azienda. Ogni sezione viene dall'app che la
gestisce; qui decidi chi entra: inviti le persone, sospendi gli accessi e, se vuoi, le fai entrare con Google o
Microsoft.

> **Esempio.** Anna Rossi è tra le persone del cliente Rossi Srl. Nella sua scheda premi «Invita al portale»: Anna
> riceve un'email per scegliere la password ed entra con il nome utente anna@rossi.it. Nel portale vede i preventivi,
> gli ordini e le fatture di Rossi Srl, anche quelli intestati ai suoi colleghi, ma niente degli altri clienti.

## Le pagine

- [Accessi al portale](url:portale:accessi_lista): le persone dei clienti che hanno un accesso, con «Utente» (il nome
  utente, cioè l'email dell'invito), «Contatto», «Attivo» («sì» o «sospeso»), «Ultimo accesso» («mai» se non è
  ancora entrata) e «Invitato il». Qui non c'è «Nuovo»: si invita dalla scheda del contatto. Non c'è nemmeno
  «Modifica»: un accesso si sospende, si riattiva o si elimina.
- [Account collegati](url:portale:account_collegati_lista): gli account Google o Microsoft con cui i clienti entrano,
  con «Utente», «Servizio», «Email», «Collegata il» e «Ultimo accesso». Da qui si scollega un account con «Elimina»: al
  prossimo accesso la persona lo ricollega.
- [Google e Microsoft](url:portale:provider_lista): i servizi con cui i clienti possono entrare senza password.

Nella scheda di un contatto, la sezione «Portale clienti» dice se ha un accesso: «Accesso attivo», con l'ultimo
accesso o «non ancora entrato», oppure «Accesso sospeso.» o «Il contatto non ha accesso al portale.». Da lì si invita,
si rimanda l'invito e si sospende.

## Che cosa vede il cliente

Il cliente entra dalla stessa pagina di accesso di AdaBox e finisce nel portale: le app interne, la ricerca e la
guida gli restano chiuse. In alto ha «Home» e le sezioni; nel menu con il suo nome, il nome della sua azienda,
«Cambia password» ed «Esci». La home lo saluta per nome e mostra una scheda per sezione, con i numeri, le ultime voci e
«Apri».

Vede i documenti del suo cliente: l'azienda a cui è collegato il contatto invitato e tutte le persone collegate a
quell'azienda. Se inviti direttamente il contatto dell'azienda, vale lo stesso. Le sezioni dipendono dalle app
installate:

- **Preventivi e ordini**, con le Vendite: tutti tranne le bozze, con stato, totale e «PDF». Sui preventivi inviati e
  ancora senza risposta c'è «Rispondi», per accettarli o rifiutarli come dal link dell'email (vedi
  [la guida delle Vendite](guida:vendite#mandare-il-preventivo-al-cliente)).
- **Fatture**, con la Fatturazione: le fatture emesse, non le bozze né le annullate, con «Da pagare» (o «Pagata»),
  «Prossima scadenza» e «PDF». Con i pagamenti online c'è anche «Paga ora».
- **Richieste**, **Progetti** e **Guida**, con l'Assistenza: le richieste di assistenza dell'azienda, con «Nuova
  segnalazione» per aprirne una su un progetto che ha il supporto attivo; tutti i progetti di cui l'azienda è cliente,
  con l'avanzamento, le milestone, i rilasci e i soli compiti con «Visibile al cliente»; gli articoli pubblicati della
  guida dell'Helpdesk. Nelle richieste vede i messaggi, mai le note interne (vedi
  [la guida dell'Assistenza](guida:assistenza)).
- **Assistente**, con Discuss: c'è se uno sportello dell'assistente ha acceso «Risponde anche nel portale clienti».

## Come si fa

### Invitare una persona del cliente {permesso: portale.add_accessoportale}

1. Apri il contatto da [Contatti](url:contatti:contatti_lista): di solito una persona collegata all'azienda cliente
   (vedi [la guida dei Contatti](guida:contatti#collegare-le-persone-a-unazienda)). Deve avere l'«Email».
2. Nella sezione «Portale clienti» premi «Invita al portale». AdaBox conferma «Invito al portale mandato a …».
3. La persona riceve un'email con il link per scegliere la password e il suo nome utente, che è la sua email. Il link
   vale tre giorni: se scade, nella stessa sezione premi «Rimanda l'invito».

Ogni contatto ha un accesso solo. Se c'è già un utente che ha quell'email come nome utente, per esempio un collega o
un altro contatto già invitato, l'invito non parte: «Esiste già un utente …: non può diventare un accesso al
portale.». Fa eccezione il cliente rimasto senza accesso perché l'accesso o il contatto sono stati eliminati: l'invito
lo riattiva per questo contatto. La password di prima e gli account Google o Microsoft collegati non valgono più: la
persona sceglie una password nuova dal link. Per invitare devi anche poter vedere il contatto nei Contatti.

Se poi cambi l'email del contatto, premi «Rimanda l'invito»: il nome utente diventa il nuovo indirizzo, l'email
dell'invito parte lì e da lì in poi Google, Microsoft e le email di conferma usano quello. Come quando il contatto
passa a un'altra persona, la password di prima e gli account Google o Microsoft collegati non valgono più: la persona
sceglie una password nuova dal link e ricollega gli account al prossimo accesso. Finché non rimandi l'invito, l'accesso
resta con l'indirizzo e la password di prima.

Se il server di posta non risponde, l'invito non parte e non cambia niente: AdaBox risponde «L'invito non è partito:
il server di posta non risponde.». Riprova più tardi.

### Sospendere o riattivare un accesso {permesso: portale.delete_accessoportale}

1. Nella scheda del contatto, sezione «Portale clienti», premi «Sospendi l'accesso» e conferma.
2. AdaBox risponde «Accesso al portale di … sospeso.»: la persona non entra più, nemmeno con Google o Microsoft.
3. Per riaprirlo premi «Riattiva e invita»: l'accesso torna attivo e parte un nuovo invito. Per questo basta il
   permesso di invitare.

Anche «Elimina», in [Accessi al portale](url:portale:accessi_lista), toglie l'accesso: la persona non entra più e
sparisce dall'elenco. Lo stesso succede se elimini il contatto. Per farla rientrare invita di nuovo il contatto, o un
nuovo contatto con la stessa email: l'invito la riattiva. Se pensi che tornerà, meglio sospendere: l'accesso resta
nell'elenco come «sospeso».

### Aiutare un cliente che non riesce a entrare {permesso: portale.view_accessoportale}

1. Cerca la persona in [Accessi al portale](url:portale:accessi_lista). Se «Attivo» dice «sospeso», l'accesso va
   riattivato. Se «Ultimo accesso» dice «mai», probabilmente non ha scelto la password: rimandale l'invito.
2. Se ha dimenticato la password, nella pagina di accesso premi «Password dimenticata?».
3. Con Google o Microsoft entra solo se l'account ha la stessa email dell'invito; se no legge «Non c'è un accesso al
   portale per …: chiedi un invito a chi ti segue.».

La prima volta con Microsoft (e con Google, se Google non garantisce l'email) la persona riceve un'email con un link
che vale 24 ore: lo apre, preme «Conferma», poi accede di nuovo. Dalla volta dopo AdaBox riconosce l'account.

## Chiedilo ad Ada {app: ai}

Ada legge gli accessi al portale: quale persona di quale cliente ha un accesso, chi l'ha invitata e quando. A chi può
vederli, legge anche i servizi Google e Microsoft impostati, senza il segreto, e gli account collegati dei clienti della
tua azienda. Non sa se un accesso è attivo o sospeso né quando la persona è entrata l'ultima volta: guardalo in
[Accessi al portale](url:portale:accessi_lista). Non invita e non sospende: lo fai dalla scheda del contatto.

> **Esempio.** «Quali persone di Rossi Srl hanno l'accesso al portale?» · «Chi abbiamo invitato al portale questo
> mese?» · «Chi ha invitato Anna Rossi?»

## Per chi amministra {permesso: portale.change_provideraccesso}

### Entrare con Google o Microsoft

1. Nel servizio (la console di Google Cloud o Microsoft Entra) registra un'applicazione web per l'accesso con
   OpenID Connect e prendi il client ID e il client secret.
2. In [Google e Microsoft](url:portale:provider_lista) premi «Nuovo». Scegli il «Servizio» e scrivi «Client ID» e
   «Client secret». Per Microsoft, in «Tenant Microsoft» lascia «common» per tutti gli account, scrivi
   «organizations» per i soli account aziendali, o l'ID di un tenant. Lascia acceso «Attivo» e premi «Salva».
3. Nella scheda, «Da registrare nel servizio» mostra l'indirizzo di reindirizzamento (redirect URI): copialo
   nell'applicazione registrata sul servizio.

Da quel momento la pagina di accesso mostra, sotto «clienti del portale», «Accedi con Google» o «Accedi con
Microsoft». La vedono tutti, ma entrano solo i clienti già invitati, con la stessa email e l'accesso attivo: nessuno
si registra da solo e i colleghi continuano a entrare con la password. Il segreto si salva cifrato; per cambiarlo
scrivine uno nuovo, vuoto resta quello di prima. Ogni servizio si imposta una volta sola e vale per tutte le aziende
dell'istanza. Per spegnerlo togli «Attivo».

### Le email ai clienti

I testi sono in [Modelli email](url:automazioni:modelli): «Invito al portale clienti», con il link per scegliere la
password, e «Conferma dell'account Google o Microsoft», con il link di conferma.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per il Portale clienti decide che cosa si fa.

- **Sola lettura**: vede Accessi al portale e Account collegati. Non ha la sezione «Portale clienti» nei contatti,
  quindi non invita e non sospende.
- **Lavoro**: in più invita, sospende ed elimina gli accessi e vede e scollega gli account collegati. Non vede e non
  cambia Google e Microsoft: client ID e client secret valgono per tutte le aziende dell'istanza.
- **Responsabile**: può fare tutto, anche impostare Google e Microsoft.

Ciò che un cliente vede nel portale non dipende dai ruoli: lo decidono il suo accesso e le app installate.
