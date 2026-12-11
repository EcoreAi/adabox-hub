Con le Note spese raccogli le spese che anticipi per l'azienda (pasti, viaggi, alberghi, chilometri con la tua auto)
con la foto della ricevuta. La nota va al tuo responsabile, che la approva; poi l'amministrazione la rimborsa e, se
serve, rifattura le spese al cliente.

> **Esempio.** Giovedì vai da un cliente a Torino con la tua auto: 180 km e un pranzo da 28 €. Scrivi la nota «Visita
> cliente Torino» con due spese, premi «Invia per l'approvazione» e la tua responsabile la approva. L'amministrazione
> ti rimborsa 103,60 € (75,60 € di chilometri a 0,42 €/km più il pranzo) e la nota diventa «Rimborsata».

## Le pagine

- [Note spese](url:spese:note_lista): le note, con «Numero», «Titolo», «Dipendente», «Totale», «Stato» e
  «Inviata il», e in fondo la somma dei totali. Gli stati sono «Bozza», «Da approvare», «Approvata, da rimborsare»,
  «Rifiutata» e «Rimborsata». Vedi le tue note e quelle dei dipendenti di cui sei responsabile, direttamente o come
  responsabile del loro reparto; con il livello «Responsabile» le vedi tutte. «Raggruppa per» le divide per stato,
  dipendente o mese dell'invio. Nella vista «Kanban» c'è una colonna per stato con il suo totale, e ogni scheda dice
  che cosa manca: «Da inviare», «Da approvare» o «Da rimborsare». Le note degli altri le correggi e le elimini solo
  con il livello «Responsabile»: chi le approva le vede in sola lettura.
- [Da riaddebitare](url:spese:riaddebiti): con l'app Fatturazione, le «Spese da riaddebitare»: le spese con un
  cliente in «Riaddebita a», di note approvate o rimborsate, non ancora in una fattura. Sono divise per cliente, prima
  chi ha il totale più alto, e da qui diventano una fattura in bozza. La pagina mostra le spese di tutti i dipendenti
  dell'azienda: la apre chi ha il livello «Responsabile» delle Note spese e può anche creare le fatture, e solo a
  lui compare la voce nel menu (senza Fatturazione non compare a nessuno).
- [Categorie](url:spese:categorie_lista): i tipi di spesa, con il limite per spesa, se la ricevuta è obbligatoria, se
  è un rimborso chilometrico e la tariffa al km.

Nella scheda di una nota, in alto, ci sono i pulsanti che puoi usare adesso, «Stampa» (il PDF della nota con le spese,
il totale e le firme: «Approvata da» con il nome di chi l'ha approvata, «Rifiutata da» se è rifiutata, la riga vuota
finché nessuno ha deciso) e, finché è in bozza, «Modifica» ed «Elimina» (su una nota non tua solo con il livello
«Responsabile»). Sotto trovi i dati della nota; in «Altre informazioni» «Numero», «Stato», «Totale», «Inviata il»,
«Decisa da», «Nota» e «Rimborsata il». Poi la tabella «Spese» con il «Totale» e la sezione **Ricevute**: ogni spesa
con categoria e importo, e un clic sul nome apre la ricevuta. «ricevuta mancante» segnala una spesa senza ricevuta in
una categoria che la vuole, «senza ricevuta» le altre; «riaddebito a …» dice a quale cliente si rifattura, con
«(fatturata)» quando è già in una fattura. In fondo, in «Messaggi e attività», restano l'invio, la decisione e il
rimborso.

Nella [Dashboard](url:core:dashboard) ci sono «note spese da approvare», «da rimborsare» (in euro, sulle note che
vedi) e «tue note in bozza». [Il mio riepilogo](url:riepilogo:pagina) mostra in «Da fare» le note da approvare e in
«Dall'ultima apertura» le tue note rimborsate: conta quando il rimborso è stato registrato, anche se «Rimborsata il» è
una data passata, come quella del movimento della banca. In
[Il mio profilo](url:personale:profilo) la sezione «Note spese» mostra le tue ultime cinque note. Dal telefono, nella
pagina «In tasca» (quella con cui di solito si apre l'app installata), «Nuova nota spese» apre subito una nota nuova:
la voce compare a chi ha una scheda di dipendente attiva nell'azienda in cui lavora, o il livello «Responsabile».

## Come si fa

### Scrivere una nota spese {permesso: spese.add_notaspese}

1. In [Note spese](url:spese:note_lista) premi «Nuovo».
2. Scrivi il «Titolo», per esempio «Trasferta Milano, fiera di ottobre», e se vuoi le «Note». Chi ha il livello
   «Responsabile» sceglie anche il «Dipendente» per cui scrive; gli altri scrivono sempre per sé.
3. Nella tabella «Spese» metti una riga per spesa: «Data» (è proposta oggi), «Categoria» (ci sono solo le categorie
   attive), «Descrizione» e «Importo (€)». Per una categoria di rimborso chilometrico scrivi invece i «Km» e lascia
   vuoto l'importo. «Aggiungi riga» aggiunge altre righe.
4. In «Ricevuta» allega la foto dello scontrino o il PDF della fattura: dal telefono il campo apre subito la
   fotocamera.
5. Se la spesa va rifatturata a un cliente, sceglilo in «Riaddebita a».
6. Premi «Salva». La nota nasce in «Bozza», con il suo numero (per esempio NS/2026/0001) e il totale delle spese.

Una riga non si salva se la data è nel futuro («La data è nel futuro.»), se manca l'importo («Indica l'importo.») o
se l'importo supera il limite della categoria («Oltre il limite di … € per …»). Nelle categorie che non sono di
rimborso chilometrico i «Km» restano vuoti: scritti, la riga non si salva («I km contano solo nelle categorie di
rimborso chilometrico: lascia vuoto il campo.»). Nel rimborso chilometrico l'importo lo calcola AdaBox, km per
tariffa al km arrotondato al centesimo. Senza km la riga non si salva («Indica i chilometri.»), e nemmeno con un
importo scritto a mano diverso da quel calcolo («Nel rimborso chilometrico l'importo è km × tariffa (… €): lascia
vuoto il campo.»); correggendo i km di una riga già salvata, l'importo si ricalcola da solo. Se la categoria non ha
la tariffa, la riga non si salva (««…» non ha la tariffa al km: chiedi a chi gestisce le categorie di scriverla.»).

Finché è in bozza la nota si corregge con «Modifica» e si cancella con «Elimina»: le tue le correggi tu, quelle degli
altri solo chi ha il livello «Responsabile». Per scrivere le tue note devi essere tra i dipendenti dell'azienda in cui
stai lavorando, collegato al tuo utente: se «Nuovo» non c'è, chiedilo a chi gestisce il personale. In un'altra azienda
che usi con lo stesso utente non scrivi note tue.

> **Esempio.** Per la visita a Torino metti una riga «Rimborso chilometrico» con 180 nei «Km» (diventano 75,60 €) e
> una riga «Vitto» con 28 nell'«Importo (€)» e la foto dello scontrino. Il totale della nota è 103,60 €. Una cena da
> 55 € in «Vitto» invece non si salva: il limite di partenza è 40 €.

### Mandarla in approvazione {permesso: spese.add_notaspese}

1. Apri la nota e premi «Invia per l'approvazione».
2. AdaBox controlla che ci sia almeno una spesa e che le spese delle categorie con la ricevuta obbligatoria abbiano
   la ricevuta. Se no, la nota resta in bozza e il messaggio dice che cosa manca: «La nota non ha spese.» oppure
   «Manca la ricevuta di «…».».
3. La nota diventa «Da approvare» e non si modifica più. Nei messaggi compare «Nota spese inviata per
   l'approvazione: … €.», e il tuo responsabile, che da quel momento segue la nota, lo riceve per email.

Il tuo responsabile è quello scritto nella tua scheda di dipendente o, se manca, il responsabile del tuo reparto. Se
non c'è nessuno, la nota la approva chi ha il livello «Responsabile» delle Note spese, ma nessuno riceve l'email: la
trova tra le note da approvare. Se il tuo responsabile ha solo il livello «Sola lettura» delle Note spese riceve
l'email ma non può approvare: la nota la approva chi ha il livello «Responsabile». Chi ha il livello «Responsabile»
può inviare anche le note degli altri.

#### Correggere una nota rifiutata

1. Una nota rifiutata è «Rifiutata» e nei messaggi c'è «Nota spese rifiutata.»: guarda lì se chi ha deciso ha scritto
   il motivo.
2. Premi «Riporta in bozza». AdaBox risponde «Nota riportata in bozza: correggi e reinvia.».
3. Correggi con «Modifica» e premi di nuovo «Invia per l'approvazione».

Una nota rifiutata non si modifica finché non la riporti in bozza. Lo può fare il dipendente della nota o chi ha il
livello «Responsabile». Riportata in bozza, la nota non ha più «Decisa da» né «Nota»: il rifiuto e il suo motivo
restano nei messaggi.

### Approvare o rifiutare una nota {permesso: spese.add_notaspese}

Le note che aspettano te le trovi nella [Dashboard](url:core:dashboard) («note spese da approvare»), in
[Il mio riepilogo](url:riepilogo:pagina) o in [Note spese](url:spese:note_lista) con «Stato» su «Da approvare».

1. Apri la nota e controlla le spese. Nella sezione «Ricevute» un clic sul nome di una spesa apre la sua ricevuta.
2. Premi «Approva»: la nota diventa «Approvata, da rimborsare» e nei messaggi compare «Nota spese approvata: sarà
   rimborsata.». Oppure premi «Rifiuta»: si apre una finestra dove puoi scrivere il motivo in
   «Motivo del rifiuto (facoltativo)»; poi premi di nuovo «Rifiuta» e la nota diventa «Rifiutata».
3. Il motivo va nei messaggi dopo «Nota spese rifiutata.», così arriva per email a chi ha scritto la nota, e resta
   sulla nota come «Nota di chi ha deciso» finché la nota non torna in bozza.

Approva il responsabile del dipendente (quello della sua scheda o, se manca, quello del suo reparto), se ha almeno il
livello «Lavoro» delle Note spese, e chi ha il livello «Responsabile». Con «Sola lettura» il responsabile vede le note
dei suoi collaboratori, ma non ha i pulsanti e non le trova tra quelle da approvare. Le note dei collaboratori non le
correggi e non le elimini: se c'è da cambiare qualcosa, rifiutala e scrivi nei messaggi che cosa. Il responsabile del
reparto di un dipendente che ha già un responsabile nella scheda vede le sue note, ma non le decide: non ha i pulsanti
e non gli risultano tra quelle da approvare. Nessuno approva le proprie note: fa eccezione solo chi ha l'accesso
tecnico completo (Global Admin).

### Rimborsare una nota approvata {permesso: spese.vedi_tutte_note}

1. In [Note spese](url:spese:note_lista) metti «Stato» su «Approvata, da rimborsare», oppure guarda quella colonna
   nel «Kanban».
2. Apri la nota e premi «Segna rimborsata». Se non c'è niente da scegliere, né il movimento della banca né la cassa
   (vedi sotto), la nota diventa subito «Rimborsata» con la data di oggi e AdaBox risponde «… rimborsata.»; se no si
   apre la pagina «Rimborso di …».
3. Nei messaggi compare «Rimborsati … € il …» e chi ha scritto la nota lo riceve per email.

Le tue note non le segni rimborsate tu: lo fa un altro con il livello «Responsabile», e sulla tua nota «Segna
rimborsata» non c'è. Se nell'azienda nessun altro ha quel livello, né l'accesso tecnico completo, le segni tu e nei
messaggi della nota resta «L'ha segnata rimborsata il dipendente della nota, perché nessun altro poteva farlo.».

Per molte note insieme spunta le righe nella lista e, accanto a «Sulle righe selezionate:», premi «Segna rimborsate»
(c'è solo con il livello «Responsabile»): diventano «Rimborsata» con la data di oggi, senza movimento della banca e
senza cassa. AdaBox lo dice, «Note rimborsate: …, con la data di oggi, senza movimento della banca e senza cassa.», e
dice quante ne ha saltate: «Non approvate, restano come sono: …» e «Tue, le rimborsa un altro: …». Se potresti
scegliere il movimento della banca o la cassa, il messaggio ricorda di usare «Segna rimborsata» nella nota.

#### Con il movimento della banca {app: banca}

Se vedi i movimenti della Banca, «Segna rimborsata» apre la pagina «Rimborso di …».

1. In «Movimento bancario che lo paga» scegli l'uscita con cui hai pagato il dipendente. Ci sono fino a 10 uscite
   «Da abbinare» o «Abbinato in parte» con ancora da coprire almeno il totale della nota, da 45 giorni prima a 45
   giorni dopo oggi; prima quelle dell'importo esatto. Se la prima ha l'importo esatto è già scelta. Le uscite le
   vedi solo se in Banca puoi anche abbinare i movimenti: se no, accanto a «Nessuno» c'è «per scegliere il movimento
   serve poter abbinare i movimenti in Banca». Se non c'è un'uscita adatta, c'è «non c'è un'uscita da abbinare che
   copra … € tra il … e il …».
2. Quando ci sono uscite da scegliere, «Rimborsata il» è vuoto: vale la data del movimento che scegli o, con
   «Nessuno», oggi. Se scrivi una data, vale quella. Quando non ci sono uscite, c'è già la data di oggi.
3. Premi «Segna rimborsata». AdaBox risponde «… rimborsata, abbinata al movimento del …» e nella sezione «Ricevute»
   compare «Rimborso pagato con il movimento del …».

Con «Nessuno» la nota diventa rimborsata senza movimento, e dopo non si abbina più a un movimento, né dalla nota né da
Banca: la pagina lo ricorda sotto le uscite. Se in Banca togli l'abbinamento con «Togli», la nota resta rimborsata.

#### In contanti dalla cassa {app: cassa}

Se puoi registrare i movimenti di cassa, «Segna rimborsata» apre la pagina «Rimborso di …» anche senza l'app Banca o
senza i suoi permessi, e lì c'è «Pagata in contanti»: scegli la cassa («Dalla …», con il suo saldo) e premi «Segna
rimborsata». L'uscita si registra nella cassa come «Rimborso spese», con la nota nella descrizione e il dipendente in
«Da o per chi»; il movimento della banca, anche se scelto, non conta. AdaBox risponde «… rimborsata, in contanti da
…». Con «No» la nota diventa rimborsata e la cassa non si muove.

### Rifatturare le spese al cliente {permesso: fatturazione.add_fattura} {permesso: spese.vedi_tutte_note}

1. Nella riga della spesa, chi scrive la nota sceglie il cliente in «Riaddebita a».
2. Quando la nota è approvata, o già rimborsata, la spesa compare in [Da riaddebitare](url:spese:riaddebiti), nel
   riquadro di quel cliente. Contano solo le spese con un importo.
3. Lascia la spunta sulle spese da fatturare adesso e premi «Crea la fattura in bozza».
4. Si apre la fattura in bozza, con la causale «Riaddebito spese» e una riga per spesa («Spesa del …: … (…)»), con
   quantità 1, IVA 22% e come prezzo l'importo della spesa senza l'IVA. AdaBox ricorda «Fattura in bozza per …
   creata: i prezzi sono gli importi delle spese con l'IVA scorporata. Controlla le aliquote (se ne cambi una,
   ricalcola il prezzo), poi emettila.».

L'importo di una spesa è quello della ricevuta, IVA compresa: il prezzo della riga è l'importo diviso per 1,22, così
prezzo più IVA tornano all'importo e il cliente non paga l'IVA due volte. Un pranzo da 40 € diventa 32,79 € più
7,21 € di IVA. Se una spesa vuole un'altra aliquota, cambiala e ricalcola il prezzo prima di emettere la fattura (vedi
[la guida di Fatturazione](guida:fatturazione#emettere-la-fattura-e-mandarla-al-cliente)). Le spese in fattura non
compaiono più tra quelle da riaddebitare; se la fattura si annulla, si elimina o si storna per intero con una nota di
credito, tornano da riaddebitare.

### Imputare le spese a un centro di costo o a un progetto {permesso: analitica.view_imputazione}

Con l'app Analitica la scheda della nota ha la sezione «Analitica»: su quali voci, per esempio un centro di costo o
una commessa, va ogni spesa. Una nota conta da quando è approvata: prima la sezione dice «Non conta ancora: si imputa
quando è approvata». Chi può imputare ha il pulsante «Imputa», che apre «Imputa le righe» sulle note spese dal giorno
della prima spesa a quello dell'ultima: ci sono tutte le spese della nota, e anche quelle delle altre note di quei
giorni. Come si fa è nella
[guida di Analitica](guida:analitica#imputare-le-righe-a-una-voce). Le spese imputate a una voce collegata a un
progetto entrano nei costi del progetto (vedi [la guida delle Commesse](guida:commesse#capire-se-un-progetto-rende)).

## Chiedilo ad Ada {app: ai}

Ada legge le note spese che puoi vedere: le tue, quelle dei dipendenti di cui sei responsabile o, con il livello
«Responsabile», tutte. Conosce numero, titolo, dipendente, totale, stato, quando è stata inviata, chi l'ha decisa e
quando è stata rimborsata. Quando apre una nota vede anche le spese: data, categoria, descrizione, km, importo, il
cliente a cui si riaddebitano e se c'è la ricevuta, ma non legge la ricevuta. Legge anche le categorie, con il limite
e la tariffa al km. Non legge la pagina [Da riaddebitare](url:spese:riaddebiti) né il movimento della banca che ha
pagato un rimborso.

> **Esempio.** «Quali note spese sono da approvare?» · «Quanto dobbiamo ancora rimborsare, per dipendente?» ·
> «Quanto abbiamo rimborsato a ottobre?» · «Che spese ci sono nella nota NS/2026/0012?» · «Qual è il limite per il
> vitto?»

### Farle preparare una nota {funzione: ai.scritture} {permesso: spese.add_notaspese}

Puoi chiederle di scrivere una nota con le sue spese, per esempio «Fammi una nota spese "Visita Torino" con 180 km
di oggi e un pranzo da 28 €»: Ada la prepara e la salva solo quando confermi. Le ricevute dalla chat non si
allegano: aggiungile con «Modifica» prima di inviare la nota.

Ada può anche premere per te i pulsanti della nota che puoi usare («Invia per l'approvazione», «Approva», «Rifiuta»,
«Riporta in bozza», «Segna rimborsata»), sempre dopo la tua conferma; a «Rifiuta» dà il motivo, se glielo dici. Se il
pulsante non riesce (per esempio una nota senza spese da inviare), la proposta risulta «Non riuscita», con il motivo.
Quando per te «Segna rimborsata» apre la pagina «Rimborso di …» (per scegliere il movimento della banca o la cassa),
Ada non rimborsa e lo dice: la proposta risulta «Non riuscita», la nota resta «Approvata, da rimborsare» e la finisci
tu da quella pagina.

## Per chi amministra {permesso: spese.change_categoriaspesa}

### Le categorie di spesa

1. Apri [Categorie](url:spese:categorie_lista) e premi «Nuovo», oppure apri una categoria e premi «Modifica».
2. Scrivi il «Nome» e, se serve, il «Limite per spesa (€)»: vuoto vuol dire nessun limite. Una spesa sopra il limite
   non si salva.
3. «Ricevuta obbligatoria»: senza la ricevuta, una nota con quella spesa non si invia.
4. Per i chilometri accendi «Rimborso chilometrico» e scrivi la «Tariffa al km (€)»: chi scrive la nota indica i km e
   l'importo è km per tariffa. Senza tariffa la categoria non si salva («Indica la tariffa al km: senza, le spese di
   questa categoria valgono 0 €.»).
5. Premi «Salva».

Le categorie sono le stesse per tutte le aziende. All'installazione ci sono «Vitto» (limite 40 €), «Alloggio» (150 €),
«Treno, aereo, bus», «Taxi e parcheggi» e «Altro», tutte con la ricevuta obbligatoria, più «Rimborso chilometrico» a
0,42 €/km, senza ricevuta. Limite e tariffa nuovi valgono per le righe che si scrivono o si correggono da quel momento:
le righe già salvate tengono il loro importo. Per non usare più una categoria togli la spunta ad «Attiva»: non si
sceglie più nelle spese, e le righe che la usano già la tengono. Una categoria già usata in una nota non si elimina
(«Impossibile eliminare «…»: altri dati vi fanno riferimento.»).

### Chi approva {permesso: personale.change_dipendente}

Una nota la approva il «Responsabile» scritto nella scheda del dipendente, in
[Dipendenti](url:personale:dipendenti_lista); se è vuoto, il «Responsabile» del suo reparto, in
[Reparti](url:personale:reparti_lista). Il responsabile deve essere collegato al suo utente con il campo «Utente»
della sua scheda di dipendente e avere almeno il livello «Lavoro» delle Note spese; anche chi scrive le proprie note
deve essere collegato al suo utente, e deve essere un dipendente attivo dell'azienda in cui scrive. Senza nessun
responsabile, approva solo chi ha il livello «Responsabile» delle Note spese.

### Numerazione delle note spese {permesso: core.change_parametro} {permesso: core.change_sequenza}

Le note prendono il numero dalla numerazione «spese.nota» (per esempio NS/2026/0001, da capo ogni anno) quando si
salvano la prima volta, non quando si inviano: una bozza eliminata lascia un buco. La cambi dal menu con il tuo nome:
«Impostazioni», poi «Numerazioni».

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per le Note spese decide che cosa si fa. Chi approva
le note di chi, invece, lo decide il «Responsabile» nella scheda di dipendente, nel Personale. All'installazione tutti
gli utenti attivi ricevono il livello «Lavoro», tranne chi ha un ruolo, che prende il livello del suo ruolo.

- **Sola lettura**: vede le proprie note e quelle dei dipendenti di cui è responsabile, con le ricevute; non scrive
  note, non le invia, non le riporta in bozza e non approva né rifiuta quelle dei suoi collaboratori.
- **Lavoro**: in più scrive le proprie note, le corregge o le elimina finché sono in bozza, le invia e le riporta in
  bozza. Se è il responsabile di qualcuno ne approva e rifiuta le note, che vede in sola lettura: non le corregge e
  non le elimina.
- **Responsabile**: vede tutte le note dell'azienda, le scrive anche per altri, le corregge e le elimina finché sono
  in bozza, le invia, le approva e le rifiuta (non le proprie), le segna rimborsate (le proprie solo se nessun altro
  può farlo) e cambia le categorie. È il permesso «Vede, approva e rimborsa le note spese di tutti».

Chi approva per i suoi collaboratori ha bisogno del livello «Lavoro». Per abbinare il rimborso a un movimento della
banca servono anche i permessi di Banca, per pagarlo dalla cassa quelli di Cassa; per rifatturare le spese da
[Da riaddebitare](url:spese:riaddebiti) servono il livello «Responsabile» e poter creare le fatture.
