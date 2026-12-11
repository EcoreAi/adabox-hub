Previsioni stima che cosa è probabile nei prossimi mesi, partendo dai dati dell'azienda: quanto fatturerai o venderai,
a quali clienti e di quali prodotti, e quali articoli del magazzino stanno per finire, con la data entro cui
riordinarli. Ogni previsione ha una fascia di incertezza e un giudizio di affidabilità: è una stima, non una certezza.

> **Esempio.** Nella scheda «Vendite», «Fatturato previsto per mese» dice per marzo 42.000 (35.000 – 50.000). Il
> valore più probabile è 42.000; il fatturato vero dovrebbe restare tra 35.000 e 50.000, e solo circa una volta su
> dieci scendere sotto 35.000 (e una volta su dieci salire sopra 50.000).

## Le pagine

- [Previsioni](url:previsioni:pagina): una pagina a schede. **Vendite** ha tre previsioni dei prossimi 3 mesi:
  «Fatturato previsto per mese» (senza la Fatturazione diventa «Ordinato previsto per mese»), «Prodotti: quantità
  prevista, primi 10» e «Clienti: vendite previste, primi 10». **Magazzino** mostra i primi 10 «Articoli in
  esaurimento», prima quelli da riordinare o che finiscono prima, con «Vedi tutti» per la lista intera. **Le mie
  previsioni** raccoglie quelle che hai fatto tu con Ada o in Analisi. Vedi solo le schede che ti riguardano, e la
  barra delle schede compare solo se ne hai più di una. «Nuova previsione», in alto, c'è solo con Analisi, il permesso
  di creare grafici e il servizio di previsione configurato: quando non c'è, una nota sotto il titolo dice perché.
- [Articoli in esaurimento](url:previsioni:esaurimenti_lista): tutte le previsioni del magazzino, una riga per
  articolo, con «Giacenza prevista», «Consumo previsto al mese», «Riordino», «Esaurimento» (con la fascia, per esempio
  «12/03/2027 (08/03/2027 – 18/04/2027)»), «Stato» e «Affidabilità». In alto c'è la data dell'ultimo calcolo. Accanto
  a «Da riordinare:» i pulsanti «entro 7 giorni», «entro 30 giorni» ed «entro 90 giorni» tengono gli articoli da
  riordinare entro quella data e, tra quelli senza una soglia, quelli che finiscono entro quella data; «Tutti» li
  rimette tutti. La lista è solo da leggere: la ricalcola il modulo.

Fuori da queste pagine:

- nella scheda di un prodotto, la sezione «Previsioni» dice le «Vendite previste nei prossimi 3 mesi» (oppure «non
  tra i 10 più venduti», o che il prodotto è tra i 10 ma con meno di 6 mesi di storia) e, magazzino per magazzino, la
  giacenza prevista, il consumo previsto al mese e quando l'articolo finisce o va riordinato;
- nella [Dashboard](url:core:dashboard) puoi mettere come widget le tre previsioni delle Vendite.

## Da dove vengono i numeri

Le previsioni le calcola un servizio a parte: un modello statistico fatto per le serie storiche. AdaBox prepara la
storia dai dati dell'azienda, mese per mese (o settimana per settimana), e al servizio manda solo i numeri, mai nomi di
prodotti, clienti o aziende. Il servizio restituisce per ogni periodo futuro tre valori: il più probabile (la mediana)
e i due estremi della fascia 10–90 %. Sotto ogni previsione ci sono il nome del modello e la sua licenza. Nessun
numero della previsione viene da Ada.

- **Vendite**: con la Fatturazione, l'imponibile delle fatture emesse meno le note di credito, per data della
  fattura; senza, l'imponibile degli ordini di vendita confermati, per data dell'ordine. Per i prodotti contano le
  quantità degli ordini confermati, nell'unità del prodotto: le righe in un'unità che non si converte restano fuori,
  e la previsione lo dice («… righe in un'altra unità senza fattore, escluse»). I «primi 10» sono i prodotti e i
  clienti che hanno venduto di più in tutta la storia.
- **Magazzino**: il consumo di ogni articolo, cioè le uscite: consegne e scarichi, rettifiche in meno (non gli
  inventari) e, per un singolo magazzino, i trasferimenti verso un altro magazzino. Si prevedono 12 mesi, o 52
  settimane se l'azienda ha meno di un anno di movimenti.

### Quanta storia serve

- Il periodo in corso non conta, perché non è finito: la storia arriva alla fine del mese scorso (o della settimana
  scorsa).
- Servono almeno 6 periodi di storia: per le Vendite, 6 mesi. Un prodotto o un cliente con meno storia resta fuori
  dalla sua tabella, che allora ha meno di 10 righe («… gruppi esclusi per poca storia»). Un articolo di magazzino
  compare solo se ha avuto almeno un'uscita e dopo 6 mesi (o 6 settimane) dal suo primo movimento.
- Con meno di 12 periodi l'affidabilità è sempre «bassa»; per una previsione solida ne servono almeno 24.

### Quanto fidarsi

L'affidabilità («alta», «media» o «bassa») la calcola AdaBox, non il modello, guardando tre cose: quanta storia c'è,
quanto è larga la fascia 10–90 % rispetto al valore più probabile (va bene fino a ±25 %, è debole oltre ±50 %) e
quanto avrebbe sbagliato il modello sugli ultimi periodi già noti (va bene fino al 15 %, è debole oltre il 35 %).
Basta una cosa debole per «bassa»; «alta» vuole tutte e tre buone. La prova sul passato si fa solo per le previsioni di
una serie sola, come «Fatturato previsto per mese»: le tabelle per prodotto e per cliente e il magazzino arrivano al
massimo a «media». Accanto al livello c'è il motivo principale, per esempio «Storia: 9 mesi (per una previsione solida
ne servono almeno 24)».

Il totale di più periodi è la somma dei valori più probabili; la sua fascia è prudente, più larga di quella vera. Il
modello vede solo i numeri del passato: non sa di promozioni, listini nuovi, clienti arrivati o persi. Se il futuro
cambia rispetto al passato, la previsione non se ne accorge.

### Quando si ricalcolano

- Le previsioni delle Vendite e del magazzino si calcolano ogni notte, alle 2, e si salvano: la pagina le mostra con la
  data del calcolo. Chi è responsabile le ricalcola subito con «Aggiorna».
- Se nelle Vendite o nella Fatturazione vedi solo una parte dei dati (per esempio una regola ti mostra solo i tuoi
  clienti, o hai dei campi nascosti), le previsioni salvate non fanno per te: le tue si calcolano al momento, sui dati
  che vedi. Per qualche secondo compare «Calcolo in corso…», poi la previsione con «calcolata ora»; il risultato resta
  buono per dieci minuti.
- Le previsioni fatte con Ada o in Analisi si calcolano quando le crei e si aggiornano come gli altri grafici.

### Se il servizio non risponde

Le previsioni salvate restano quelle dell'ultimo calcolo riuscito, e la scheda «Vendite» o «Magazzino» (per il
magazzino anche la lista e la scheda del prodotto) mostra l'avviso «Previsioni non aggiornate dal …: l'ultimo calcolo,
il …, non è riuscito.» con il motivo («Previsioni non calcolate» se non ce n'è ancora nessuna). Si riprova la notte
dopo, o con «Aggiorna». Se il servizio ha rifiutato la richiesta (per esempio per una chiave sbagliata), il motivo
dice il codice dell'errore e che i dettagli sono nel registro del server. Una previsione da calcolare al momento dice
invece «Il servizio di previsione non risponde: riprova tra poco.».

Se il servizio non è configurato, la pagina avvisa «Il servizio di previsione non è configurato: si vedono le ultime
previsioni salvate.»: «Aggiorna» e «Nuova previsione» non ci sono, Ada non fa previsioni e Analisi non propone la
forma «Previsione».

## Come si fa

### Leggere la previsione delle vendite

1. Apri [Previsioni](url:previsioni:pagina), scheda «Vendite». Ogni previsione si carica da sola: intanto dice
   «Calcolo in corso…».
2. In «Fatturato previsto per mese» la linea continua è la storia, quella tratteggiata la previsione e l'area colorata
   la fascia 10–90 %. Sotto, la tabella dà per ogni mese la «Previsione (10–90 %)»: in grassetto il valore più
   probabile, tra parentesi la fascia. In fondo c'è il «Totale» dei 3 mesi.
3. Nelle previsioni dei prodotti e dei clienti ogni riga è un «Gruppo», con gli ultimi 3 mesi veri, i 3 mesi previsti
   (il valore più probabile), il «Totale previsto (10–90 %)» e l'«Affidabilità».
4. Prima di usare un numero guarda l'affidabilità e il suo motivo, sotto il grafico o nell'ultima colonna.

Al posto dei numeri può esserci un messaggio: «Previsione non ancora calcolata: si calcola stanotte, o subito con
«Aggiorna».» vuol dire che il calcolo non c'è ancora stato; «Servono almeno 6 mesi di storia…» o «Nessun gruppo ha
abbastanza storia…» che i dati sono troppo pochi: la previsione compare da sola quando bastano.

### Capire quali articoli finiscono e quando riordinare

1. Apri [Articoli in esaurimento](url:previsioni:esaurimenti_lista). In cima ci sono gli articoli da riordinare o
   che finiscono prima: conta la data di «Riordino» o, per chi non ha una soglia, quella di «Esaurimento». In fondo
   quelli senza nessuna delle due.
2. Premi «entro 7 giorni» (o 30, o 90) per tenere solo quelli da riordinare entro quella data e, tra quelli senza
   una soglia, quelli che finiscono entro quella data: conta la stessa data del punto 1. Puoi anche filtrare per
   «Magazzino» o «Stato» e cercare per nome o codice.
3. Leggi lo «Stato»: **Riordina ora** (la giacenza prevista è già sotto la soglia di riordino), **Finito** (è a zero o
   meno), **In ordine** (oggi non serve riordinare: «Riordino» ed «Esaurimento» dicono quando servirà), **Senza soglia
   di riordino** (finisce prima della fine della previsione, ma senza una soglia non c'è una data di riordino: guarda
   «Esaurimento»), **Oltre l'orizzonte** (con il consumo previsto la merce basta oltre la fine della previsione) o
   **Nessun consumo previsto**.
4. Per sapere quanto ordinare apri il prodotto: la sezione «Previsioni» dice «Riordina entro il …» oppure
   «Riordina ora», con la quantità suggerita.

> **Esempio.** Un articolo ha giacenza prevista 120, consuma circa 40 al mese e la sua soglia di riordino è 50: la
> giacenza scende sotto 50 tra poco meno di due mesi, e quella è la data di «Riordino»; a zero arriva dopo circa tre
> mesi, la data di «Esaurimento».

La «Giacenza prevista» è la giacenza al momento del calcolo, più la merce in arrivo (ricevimenti da ricevere e, con gli
Acquisti, ordini ai fornitori inviati e non ancora ricevuti, non quelli da inviare o da approvare) meno quella impegnata
nelle consegne aperte.
La data di riordino è il giorno in cui la giacenza prevista scende sotto «Riordina sotto» delle
[Scorte per magazzino](url:magazzino:scorte_lista); per un articolo senza scorte per magazzino vale la regola di
[Regole di riordino](url:acquisti:regole-riordino_lista) o, senza, la «Scorta minima» del prodotto. Senza una soglia
non c'è data di riordino, solo quella di esaurimento. La data non tiene conto dei tempi di consegna del fornitore:
mettili nella soglia. La quantità suggerita porta la giacenza fino a «Riporta a», se c'è; altrimenti è il consumo
previsto dei 3 mesi dopo il riordino.

«Esaurimento» è il giorno in cui, con il consumo più probabile, la giacenza arriva a zero. Tra parentesi c'è la fascia:
dal giorno in cui finirebbe con un consumo alto a quello in cui finirebbe con un consumo basso («oltre …» se va oltre
la fine della previsione). Un articolo con le scorte per magazzino ha una riga per ciascuno di quei magazzini; gli
altri hanno una riga sola, «Tutti i magazzini», sul totale. Se in Magazzino vedi solo alcuni magazzini, vedi solo le
righe di quei magazzini e i totali degli articoli che si muovono soltanto lì.

### Creare una previsione su misura {app: grafici} {permesso: grafici.add_grafico}

1. In [Previsioni](url:previsioni:pagina) premi «Nuova previsione»: si apre «Nuovo grafico» di Analisi, con la forma
   «Previsione».
2. Scegli la «Vista» e la «Misura» (per esempio il numero di ticket o la somma di un importo), poi il «Campo data della
   serie», il «Periodo» (mese, settimana o giorno) e l'«Orizzonte», da 3 a 24 periodi.
3. In «Raggruppa per» lascia «Nessuno: una sola serie» per una linea sola, oppure scegli un campo (per esempio il
   cliente) e quanti «Primi» prevedere. Se serve, restringi i dati con i filtri.
4. Guarda l'anteprima, scrivi il «Titolo», scegli la «Pagina» e premi «Salva il grafico». La previsione compare anche
   in «Le mie previsioni».

Se il servizio di previsione non è configurato, «Nuova previsione» non c'è e la nota sotto il titolo lo dice: senza il
servizio Analisi non propone la forma «Previsione».

### Ritrovare le tue previsioni

1. In [Previsioni](url:previsioni:pagina) apri la scheda «Le mie previsioni»: il numero accanto dice quante sono. Ci
   sono le previsioni che hai fatto in chat con Ada nell'azienda in cui lavori e quelle che hai salvato in Analisi,
   queste in tutte le tue aziende.
2. Cerca per titolo, etichetta o argomento (l'app da cui vengono i dati), o usa le tendine: argomento, tipo
   («Andamento» o «Classifica»), origine («Chat» o «Analisi») ed etichetta. «Solo salvate» tiene quelle di Analisi e
   quelle della chat salvate con la stella, che hanno accanto «Salvata». «Azzera i filtri» toglie tutto.
3. «Apri» apre la previsione nella chat o in Analisi. «Rinomina» cambia il titolo, anche nella chat e in Analisi;
   «Etichetta» le dà un'etichetta tua, fino a 60 caratteri, per raggrupparle (vuota la toglie). Scrivi e premi «Salva».

La scheda c'è solo con l'Assistente AI o con Analisi, e mostra le 200 previsioni più recenti: se ce ne sono di più lo
dice sotto la tabella.

### Ricalcolare subito {permesso: previsioni.change_previsionepronta}

1. Nella scheda «Vendite» o «Magazzino» di [Previsioni](url:previsioni:pagina), oppure nella sezione «Previsioni» di un
   prodotto, premi «Aggiorna».
2. AdaBox risponde «Aggiornamento avviato: le previsioni saranno pronte tra poco.»: il calcolo va avanti da solo e può
   durare qualche minuto.
3. Ricarica la pagina: c'è la data del nuovo calcolo oppure l'avviso che dice perché non è riuscito.

Vendite e Magazzino si ricalcolano ognuno con il suo pulsante. «Aggiorna» c'è solo con il servizio configurato.

### Mettere una previsione nella Dashboard {permesso: previsioni.view_previsionepronta}

1. Apri la [Dashboard](url:core:dashboard) e premi «Personalizza».
2. Con «Aggiungi widget» scegli una delle previsioni delle Vendite: sono quelle dell'app Previsioni.
3. Il riquadro si carica quando arriva in vista, con «Calcolo in corso…», e mostra la stessa previsione della pagina.

## Chiedilo ad Ada {app: ai}

Con il servizio di previsione acceso, Ada fa previsioni in chat. Dille che cosa prevedere (il fatturato, il numero di
ordini, di ticket o di fatture…) e, se vuoi, il periodo (mese, settimana o giorno), quanti periodi (di partenza 3, fino
a 24) e un raggruppamento, per esempio i primi 10 clienti (fino a 50). La storia viene dai dati che vedi tu, i numeri
li calcola il servizio: sotto la risposta compare il grafico, o una tabella se hai chiesto un raggruppamento. Ada
riporta il valore più probabile con la fascia 10–90 % e l'affidabilità con il motivo principale. Per una previsione di
una serie sola, nel riquadro delle fonti sotto la risposta c'è anche «Affidabilità: …»: premilo per tutti i motivi.
La previsione finisce anche in «Le mie previsioni».

Ada legge anche gli [Articoli in esaurimento](url:previsioni:esaurimenti_lista), se li vedi tu: giacenza prevista,
consumo, date di riordino e di esaurimento, quantità suggerita, stato e affidabilità. Le previsioni salvate delle
Vendite invece non le legge: se le chiedi, ne calcola una nuova con i dati di adesso.

> **Esempio.** «Prevedi il fatturato dei prossimi 6 mesi» · «Quanti ticket arriveranno nelle prossime 4 settimane?» ·
> «Previsione delle vendite per cliente, primi 5, per i prossimi 3 mesi» · «Quali articoli vanno riordinati entro 30
> giorni?» · «Perché l'affidabilità di questa previsione è bassa?»

## Per chi amministra {permesso: core.change_parametro}

Previsioni non ha voci in «Impostazioni»: i periodi delle previsioni salvate sono fissi (3 mesi per le Vendite, 12 mesi
o 52 settimane per il magazzino); con Ada e in Analisi li sceglie chi crea la previsione, fino a 24. L'indirizzo del
servizio di previsione e la sua chiave valgono per tutta l'installazione, cioè per tutte le aziende: li cambia solo chi
ha l'accesso tecnico completo (Global Admin).

### Il servizio di previsione {permesso: previsioni.change_servizioprevisioni}

1. Dal menu con il tuo nome apri «Servizio di previsione»: la pagina mostra l'indirizzo e se la chiave è impostata.
2. In «Indirizzo del servizio» scrivi dove si trova il servizio che calcola le previsioni: di solito è quello accanto
   ad AdaBox, per esempio http://adabox-forecast-1:8080, oppure un servizio remoto, con https://. Vuoto vuol dire
   previsioni spente.
3. Se il servizio chiede una chiave d'accesso, scrivila in «Nuova chiave» (o spunta «Togli la chiave»), poi premi
   «Salva».

A questo indirizzo vanno le serie di numeri di tutte le aziende e, se c'è, la chiave: scrivi solo l'indirizzo del
vostro servizio. La chiave si salva cifrata e non si rilegge più. Se c'è una chiave e l'indirizzo comincia con http://
verso un server fuori dalla rete interna, la pagina avvisa «La chiave viaggia in chiaro»: usa un indirizzo https://.

### Il calcolo di ogni notte {permesso: core.change_pianificazione}

In «Impostazioni», «Lavori pianificati», il lavoro «Previsioni della notte» gira ogni giorno alle 02:00: per ogni
azienda attiva in cui valgono Previsioni e l'app, ricalcola le previsioni delle Vendite e quelle del magazzino (se
l'azienda ha movimenti). Se un'azienda non riesce, le altre vanno avanti. «Fallo adesso» lo lancia subito; «Spegni»
lo ferma, e le previsioni salvate restano quelle dell'ultimo calcolo.

Per vedere tutta l'azienda il calcolo usa il primo utente attivo con l'accesso tecnico completo (Global Admin): se non
ce n'è nessuno non si calcola nulla, e l'avviso dice «Serve un Global Admin attivo: il calcolo usa il suo accesso per
vedere tutta l'azienda.».

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Previsioni decide che cosa si fa.

- **Sola lettura** e **Lavoro**: vedono la pagina Previsioni, gli Articoli in esaurimento, la sezione «Previsioni» dei
  prodotti, i widget della Dashboard e le proprie previsioni.
- **Responsabile**: in più ricalcola subito con «Aggiorna».

Le previsioni seguono anche i permessi delle altre app. Quelle delle Vendite le vede solo chi vede i dati da cui
vengono (le fatture per il fatturato, gli ordini di vendita per l'ordinato, i prodotti e i clienti), e ognuno le ha
calcolate sui dati che vede. Quelle del magazzino le vede chi vede le [Giacenze](url:magazzino:giacenze), con le
stesse regole sulle righe delle liste Magazzini, Movimenti e Prodotti: si calcolano su tutta l'azienda, ma chi in
Magazzino vede solo alcuni magazzini vede solo le righe di quei magazzini e i totali degli articoli che si muovono
soltanto lì. Il totale di un articolo che ha movimenti (o merce in arrivo o impegnata) anche in un magazzino che non
vede non gli compare: per dargli la previsione di quell'articolo nel suo magazzino, mettine la scorta in
[Scorte per magazzino](url:magazzino:scorte_lista), e dal calcolo dopo l'articolo ha una riga per ogni magazzino con
la scorta.
