Con Studio adatti le pagine delle app senza programmare: quali colonne, filtri e totali ha una lista, come sono
disposti i campi di una scheda e con quali nomi. In [Campi personalizzati](url:core:campi_lista) aggiungi campi nuovi
ai contatti, ai prodotti e agli altri elementi che li accettano. Una vista adattata vale per tutti, in tutte le aziende.

> **Esempio.** Nella lista dei Contatti vuoi il cellulare al posto del codice. In [Viste](url:studio:indice) apri
> «Contatti»: nella scheda «Lista», in «Colonne», togli «Codice» con ✕, scegli «Cellulare» da «+ Aggiungi…» e premi
> «Salva». Da quel momento tutti vedono la lista così; se cambi idea, «Ripristina l'originale» la riporta com'era.

## Le pagine

- [Viste](url:studio:indice): la pagina «Studio», con tutte le viste di AdaBox divise per app, con il nome dell'app
  come nel menu; le viste di base (aziende, catene di approvazione, modelli di stampa…) stanno sotto «AdaBox». Una
  vista è una lista con le sue schede, per esempio «Contatti» o «Preventivi e ordini». Quelle già adattate hanno
  «personalizzata», con la data e chi le ha cambiate per ultimo, e «campi nuovi» se un aggiornamento dell'app ha
  portato campi da collocare nel form. Il nome della vista apre l'editor. In alto c'è «Esporta» e, per chi può
  cambiare le viste, «Importa…» (vedi [Per chi amministra](guida:studio#per-chi-amministra)).
- [Campi personalizzati](url:core:campi_lista): i campi aggiunti, con «Etichetta», «Nome tecnico», «Modello», «Tipo»,
  «Azienda», «Mostra nella lista» e «Filtrabile». Si filtrano per modello, tipo e azienda. Chi non ha l'accesso
  tecnico completo (Global Admin) vede solo i campi validi per tutte le aziende e quelli delle aziende in cui lavora,
  e il filtro «Azienda» propone solo le aziende dei campi che vede; il Global Admin li vede tutti.

L'editor di una vista ha in alto «Apri la vista», che apre la lista in un'altra scheda del browser, «Ripristina
l'originale» se la vista è personalizzata, e «Salva». Sotto ci sono le schede:

- «Lista»: «Colonne», «Filtri», «Ricerca nei campi» (dove cerca la casella di ricerca), «Raggruppamenti» (le voci di
  «Raggruppa per»), «Totali» (le colonne di numeri sommate in fondo), «Ordinamento predefinito» e «Righe per pagina»,
  da 10 a 500;
- «Form»: le sezioni e le righe di campi della scheda;
- «Etichette»: i nomi dei campi;
- «Kanban», solo nelle viste che hanno anche la vista «Kanban»: «Campi nella card»;
- «Storico»: le versioni salvate prima.

Chi vede le viste senza poterle cambiare apre l'editor in sola lettura, con «Sola lettura: vedi com'è adattata la
vista, ma non la cambi.»: le schede mostrano la vista com'è adattata, senza «Salva», «Ripristina l'originale», i
«Ripristina» dello «Storico» e i comandi per aggiungere, spostare e togliere.

Le modifiche non toccano i dati: cambiano solo come si vedono. Come si usano filtri, «Raggruppa per» ed esportazione lo
spiega [la guida di base](guida:adabox#le-liste). Chi apre le Viste trova tra i widget della
[Dashboard](url:core:dashboard) anche «viste personalizzate» e «campi personalizzati», che conta i campi che vede in
[Campi personalizzati](url:core:campi_lista).

## Come si fa

### Cambiare colonne, filtri e ordine di una lista {permesso: studio.change_personalizzazione}

1. In [Viste](url:studio:indice) premi il nome della vista, per esempio «Contatti».
2. Nella scheda «Lista», in ogni riquadro: ✕ toglie una voce, ◀ e ▶ la spostano (oppure trascinala), «+ Aggiungi…» ne
   aggiunge una. In «Ordinamento predefinito» la freccia ↑ o ↓ di una voce ne inverte la direzione.
3. Premi «Salva». AdaBox conferma con «Vista «…» salvata.»; «Apri la vista» ti mostra il risultato.

La lista deve avere almeno una colonna («La lista deve avere almeno una colonna.»). Nei «Filtri» e nei
«Raggruppamenti» si scelgono i campi Sì/No, le date, i campi con un elenco di scelte e quelli collegati a un altro
elemento; nella «Ricerca nei campi» i campi di testo; nei «Totali» i numeri. Un campo che in un riquadro non si può
usare ferma il salvataggio: il messaggio nomina il riquadro e i campi come li vedi, per esempio «Colonne» e «questi
campi qui non si possono usare: …». Le colonne decidono anche che cosa esce con l'esportazione in CSV o Excel della
lista: i campi delle colonne, compresi i campi personalizzati, ma non le colonne calcolate.

### Disporre i campi della scheda {permesso: studio.change_personalizzazione}

1. Apri la vista in [Viste](url:studio:indice) e passa alla scheda «Form».
2. Ogni sezione ha un titolo che puoi riscrivere e le sue righe: i campi della stessa riga stanno affiancati.
   «+ Campo…» aggiunge un campo alla riga, ✕ lo toglie, ◀ e ▶ lo spostano nella riga; trascinandolo lo porti in
   un'altra riga. «+ Riga» aggiunge una riga, «Nuova sezione» una sezione; le frecce ↑ e ↓ e la ✕ accanto a righe e
   sezioni le spostano o le eliminano.
3. Premi «Salva». Le righe e le sezioni vuote spariscono.

I campi obbligatori sono evidenziati e non si lasciano fuori: finché ne manca uno, in alto c'è «Campi obbligatori da
collocare: …» e il salvataggio non riesce («Il form deve contenere i campi obbligatori: …»).

Il form decide anche la scheda: un campo dell'app che togli non si vede più né quando modifichi né quando apri
l'elemento, non si importa da file e non lo compila neanche Ada. I valori già scritti però restano, e ricompaiono
quando lo rimetti. Tra i campi da collocare c'è anche «Tutti i campi personalizzati»: lì vanno i campi personalizzati
che non hai messo uno per uno; senza, finiscono in una sezione «Altre informazioni» in fondo. Un campo personalizzato
quindi con Studio non si nasconde: resta nel form finché non lo elimini.

Nell'editor, tra le «Colonne» e i campi da collocare, i campi personalizzati sono quelli che vedi in
[Campi personalizzati](url:core:campi_lista): chi non è Global Admin trova solo quelli validi per tutte le aziende e
quelli delle aziende in cui lavora. Un campo di un'altra azienda già messo nella vista resta dov'è quando salvi.

Alcune viste hanno un form scritto dall'app: nella scheda «Form» c'è «Il form di questa vista è scritto dal modulo e
non si personalizza.».

### Cambiare il nome di un campo {permesso: studio.change_personalizzazione}

1. Apri la vista e passa alla scheda «Etichette».
2. Nella riga del campo, che in «Campo» ha il nome che gli dà l'app, scrivi il nome nuovo in «Etichetta». Vuota vuol
   dire il nome dell'app.
3. Premi «Salva».

Il nome nuovo compare nelle colonne della lista, nel form, nella scheda, nell'esportazione, nei filtri e in «Raggruppa
per», e Ada chiama il campo così. Il nome dei campi personalizzati si cambia in
[Campi personalizzati](url:core:campi_lista), con «Etichetta».

### Tornare indietro {permesso: studio.change_personalizzazione}

1. Per tornare alla vista com'è nell'app premi «Ripristina l'originale», in alto nell'editor, e conferma «Tornare alla
   vista originale del modulo?». AdaBox dice «Vista riportata all'originale.».
2. Per tornare a una versione di prima apri la scheda «Storico»: ci sono le versioni dalla più recente, con la data e
   chi l'aveva salvata; «originale del modulo» indica la vista di partenza. Premi «Ripristina» accanto a quella che
   vuoi: «Versione ripristinata.».

Ogni salvataggio, anche un ripristino, mette nello «Storico» la versione di prima: anche dopo «Ripristina l'originale»
riprendi la personalizzazione che avevi. Si tengono le ultime 20 versioni.

Ogni parte che cambi (le colonne, i filtri, il form, le etichette…) resta come l'hai salvata, mentre quelle che non
tocchi seguono gli aggiornamenti dell'app; un campo che l'app toglie sparisce da solo. Se hai cambiato il form, un
campo nuovo che arriva con un aggiornamento compare in fondo, nella sezione «Campi nuovi»: in
[Viste](url:studio:indice) la vista ha «campi nuovi» e nella scheda «Form» dell'editor si legge «Campi nuovi arrivati
con un aggiornamento dell'app, messi in fondo nella sezione «Campi nuovi»: …». Spostali dove vuoi, o toglili, e premi
«Salva»: un campo tolto così resta fuori anche dopo. Un campo obbligatorio nuovo invece c'è sempre, perché senza non
si salverebbero gli elementi.

### Aggiungere un campo personalizzato {permesso: core.add_campopersonalizzato}

1. In [Campi personalizzati](url:core:campi_lista) premi «Nuovo».
2. In «Modello» scegli dove aggiungerlo: ci sono solo gli elementi che accettano campi personalizzati, come contatti,
   prodotti, opportunità, ticket, progetti e compiti, preventivi e ordini, fatture e dipendenti.
3. Scrivi l'«Etichetta», il nome che vedono tutti, e il «Nome tecnico»: minuscole, cifre e _, cominciando con una
   lettera (per esempio settore). I valori si salvano con il nome tecnico: non cambiarlo su un campo già usato.
4. Scegli il «Tipo»: «Testo», «Numero intero», «Numero decimale», «Sì/No», «Data», «Scelta da elenco», «Utente» o
   «Collegamento a un record». Per una scelta scrivi in «Scelte» una voce per riga, come valore|etichetta (per esempio
   edile|Edilizia); per un collegamento scegli in «Collega a» il tipo di record. «Ordine» decide la posizione tra i
   campi personalizzati, «Testo di aiuto» compare sotto il campo.
5. In «Comportamento» spunta, se servono, «Obbligatorio», «Mostra nella lista» e «Filtrabile» (solo per scelte, Sì/No
   e utenti). Lascia vuota l'«Azienda» perché valga per tutte, oppure scegline una: chi non è Global Admin sceglie
   solo tra le aziende in cui lavora. Premi «Salva».

Il campo compare subito, per chi lavora nell'azienda giusta:

- nel form e nella scheda, nella sezione «Altre informazioni» in fondo, oppure dove l'hai messo con Studio;
- nella lista, come ultima colonna, se è spuntato «Mostra nella lista»; per metterlo in un altro punto aggiungilo alle
  «Colonne» della vista. Su questa colonna non si ordina;
- tra i filtri della lista, se è «Filtrabile»;
- per Ada, che lo legge, lo compila e lo usa per filtrare, raggruppare e contare.

Esce nell'esportazione in CSV o Excel quando è una colonna della lista (con «Mostra nella lista» o messo tra le
«Colonne»), e si importa da file: in «Importa da CSV o Excel…», nel menu «Dati» della lista, il campo è tra quelli da
associare alle colonne, con la sua etichetta, ed è già scelto se la colonna si chiama
come l'etichetta o come il nome tecnico. Se aggiorni elementi già esistenti, i campi personalizzati che non associ a
una colonna restano come sono. Per importare elementi nuovi un campo «Obbligatorio» va associato a una colonna con i
valori: altrimenti la «Prova a secco» dà, per ogni riga, «Questo campo è obbligatorio.» con il nome del campo.

Se elimini un campo, sparisce dalle pagine ma i valori restano negli elementi: ricreandolo sullo stesso modello con lo
stesso nome tecnico ricompaiono.

## Chiedilo ad Ada {app: ai}

Ada usa le viste come le hai adattate: quando elenca gli elementi di una vista mostra, di partenza, le colonne della
lista e cerca nei campi di «Ricerca nei campi». I campi tolti dal form non li compila, e chiama i campi con le
etichette che hai dato. Legge i campi personalizzati che vedi e li usa anche per filtrare, raggruppare e contare; le
somme e le medie le fa sui campi dell'app. Le viste non le cambia: Studio si usa solo da qui.

> **Esempio.** «Quali campi personalizzati ci sono sui contatti?» · «Che settore ha Rossi Srl?» · «Quanti contatti
> ci sono per settore?» · «Mostrami gli ultimi dieci prodotti con i loro campi personalizzati»

### Farle compilare i campi personalizzati {funzione: ai.scritture}

Quando crea o modifica un elemento, Ada può compilare anche i suoi campi personalizzati, per esempio «Scrivi Edilizia
nel settore di Rossi Srl»: prepara la modifica e la salva solo quando confermi. Serve il permesso di modificare
quell'elemento.

## Per chi amministra {permesso: studio.change_personalizzazione}

### Portare le personalizzazioni in un'altra installazione

1. In [Viste](url:studio:indice) premi «Esporta»: si scarica il file «studio-personalizzazioni.json», con le viste
   personalizzate e i campi personalizzati che vedi in [Campi personalizzati](url:core:campi_lista), anche quelli di
   una sola azienda.
2. Nell'altra installazione, nella stessa pagina, premi «Importa…» e scegli il file: l'importazione parte subito.
3. AdaBox dice «Importati: …» con il numero e, se ci sono, «Saltati: …» con le viste e i campi che lì non vanno,
   ognuno con il motivo.

L'importazione aggiorna i campi con lo stesso nome tecnico e sostituisce le personalizzazioni delle stesse viste (quella
di prima va nello «Storico»). Un campo «Collegamento a un record» porta con sé il tipo di record. Un campo di una sola
azienda va nell'azienda con la stessa partita IVA o, senza partita IVA, con lo stesso nome; chi non è Global Admin lo
importa solo in un'azienda in cui lavora. Se il tipo di record o l'azienda lì non ci sono, il campo è tra i «Saltati».
Un file che non è di Studio dà «Importazione non riuscita: …».

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Studio decide che cosa si fa.

- **Sola lettura** e **Lavoro** sono uguali: aprono le Viste e l'editor in sola lettura, vedono com'è adattata ogni
  vista e il suo «Storico», scaricano il file con «Esporta» e vedono l'elenco dei campi personalizzati. Non salvano,
  non ripristinano, non importano e non creano, cambiano o eliminano campi personalizzati.
- **Responsabile**: adatta tutte le viste di tutte le app, per tutti e in ogni azienda, le riporta a una versione di
  prima, importa le personalizzazioni e crea, cambia ed elimina i campi personalizzati.

Una vista adattata cambia le pagine di tutti: dai «Responsabile» in Studio solo a chi deve farlo. Chi amministra utenti,
ruoli e impostazioni gestisce i campi personalizzati anche senza Studio.
