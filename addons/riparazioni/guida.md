Con Riparazioni segui i beni che i clienti ti portano da aggiustare: l'ingresso, il preventivo, la lavorazione con i
ricambi presi dal magazzino, la riconsegna e la fattura. Se il bene l'avete consegnato voi, AdaBox capisce da sola se
è ancora in garanzia, partendo dalla consegna e, se c'è, dal numero di serie.

> **Esempio.** Il 15 gennaio 2026 avete consegnato a Rossi Srl il monitor con numero di serie SN001, che ha 24 mesi di
> garanzia. A giugno Rossi lo riporta perché non si accende: apri la riparazione con quel numero di serie e AdaBox
> spunta «In garanzia», con «Garanzia fino al 15/01/2028». Con «Preventivo (o ripara se in garanzia)» la riparazione
> passa subito ad «Approvata»: niente preventivo e niente fattura.

## Le pagine

- [Riparazioni](url:riparazioni:riparazioni_lista): gli ordini di riparazione, con «Numero» (per esempio
  RIP/2026/0001), «Ricevuta il», «Cliente», «Prodotto», «Numero di serie», «Stato», «In garanzia» e «Tecnico». Si
  filtrano per stato, garanzia e tecnico e si cercano per numero, cliente, numero di serie o bene. C'è anche la vista
  «Kanban», una colonna per stato: le schede non si trascinano, lo stato cambia solo con i pulsanti della scheda.
- [Verifica garanzia](url:riparazioni:verifica): scrivi un numero di serie e premi «Verifica». La risposta è «In
  garanzia» o «Garanzia scaduta», con il prodotto, quando e a chi è stato consegnato (con il numero del DDT), fino a
  quando è coperto e, se c'è, fino a quando lo copre il fornitore; sotto, le condizioni della garanzia. «Apri una
  riparazione» apre una riparazione nuova con cliente, prodotto e numero di serie già scritti.
- [Garanzie dei prodotti](url:riparazioni:garanzie_lista): per ogni prodotto, quanti mesi di garanzia dai al cliente
  e quanti ne dà a te il fornitore.

Gli stati di una riparazione sono «Ricevuta», «Preventivo inviato», «Approvata» (oppure «Preventivo rifiutato»), «In
lavorazione», «Pronta» e «Riconsegnata». In cima alla scheda ci sono tre riquadri: «Ricambi», «Manodopera» (ore per
tariffa) e «Al cliente», la loro somma senza IVA, oppure «In garanzia». Sotto ci sono «Garanzia fino al …» e il link
«Fattura della riparazione», quando ci sono. Ogni passaggio di stato lascia una nota nei messaggi della scheda.

## Come si fa

### Accettare un bene da riparare {permesso: riparazioni.add_riparazione}

1. In [Riparazioni](url:riparazioni:riparazioni_lista) premi «Nuovo», oppure premi «Apri una riparazione» in
   [Verifica garanzia](url:riparazioni:verifica).
2. In «Ingresso» scegli il «Cliente» e la data «Ricevuta il» (è proposta oggi). Se è un vostro prodotto scegli il
   «Prodotto» e scrivi il «Numero di serie»; se no descrivilo in «Bene». Scrivi il «Difetto segnalato» e, in
   «Consegnato con», che cosa ti ha lasciato il cliente: alimentatore, custodia…
3. In «Lavoro» scegli in «Ricambi da» il magazzino da cui prenderai i pezzi (è obbligatorio) e, se vuoi, il
   «Tecnico».
4. Premi «Salva». La riparazione prende il numero e lo stato «Ricevuta».

Al salvataggio AdaBox cerca la garanzia. Con il numero di serie guarda la consegna di quel seriale; senza, l'ultima
consegna di quel prodotto a quel cliente. Alla data della consegna aggiunge i mesi scritti in
[Garanzie dei prodotti](url:riparazioni:garanzie_lista): se oggi la garanzia vale ancora spunta «In garanzia», e in
ogni caso scrive «Garanzia fino al». Se vale ancora anche quella del fornitore, la scheda dice «coperta anche dal
fornitore: da recuperare»: è solo un promemoria, AdaBox non apre nulla verso il fornitore.

Attenzione a quattro cose:

- Se AdaBox trova la consegna, «In garanzia» lo decide lei: la spunta che hai messo o tolto nel form, alla creazione,
  non conta. Se il guasto non è coperto (per esempio una caduta), dopo il salvataggio premi «Modifica» e togli la
  spunta. Se la consegna non c'è, o il prodotto non ha una garanzia impostata, resta come l'hai messa tu.
- Un numero di serie che il magazzino non conosce non dà garanzia, anche se il prodotto è stato consegnato a quel
  cliente: AdaBox non ripiega sulle consegne del prodotto.
- La garanzia si calcola rispetto a oggi, non alla data «Ricevuta il».
- Si calcola una volta sola, alla creazione: se dopo correggi prodotto, numero di serie o cliente non cambia. Sistema
  «In garanzia» a mano.

### Fare il preventivo {permesso: riparazioni.change_riparazione}

1. Apri la riparazione e premi «Modifica». Scrivi le «Ore di lavoro» previste e la «Tariffa oraria (€)» (di partenza
   40). In «Ricambi» metti una riga per pezzo, con «Ricambio», «Quantità» e, se vuoi, «Prezzo (€)»: vuoto vale il
   prezzo di vendita del prodotto. Premi «Salva».
2. Controlla i riquadri in cima: «Al cliente» è l'importo del preventivo, senza IVA.
3. Premi «Preventivo (o ripara se in garanzia)». Lo stato diventa «Preventivo inviato» e nei messaggi resta la nota
   «Preventivo di … € comunicato al cliente.». AdaBox non manda e non stampa nulla: il preventivo lo comunichi tu, per
   telefono o con un messaggio dalla scheda.
4. Quando il cliente risponde, premi «Il cliente approva» oppure «Il cliente rifiuta».

Se la riparazione è «In garanzia», lo stesso pulsante la porta direttamente ad «Approvata», con la nota «In garanzia:
nessun preventivo, si ripara.». L'importo non resta fermo: se dopo l'approvazione cambi ore, tariffa o ricambi, «Al
cliente» e la fattura seguono i valori nuovi.

> **Esempio.** Schermo nero sul PC di un cliente: 1,5 ore a 40 €/h e una scheda video da 80 €. «Al cliente» fa
> 140,00 €, ed è la cifra che comunichi.

### Riparare e riconsegnare {permesso: riparazioni.change_riparazione}

1. Con il preventivo approvato (o in garanzia) premi «Avvia la lavorazione»: lo stato diventa «In lavorazione».
2. Con «Modifica» aggiorna le ore e i ricambi usati davvero e scrivi «Diagnosi e lavoro fatto».
3. A lavoro finito premi «Pronta». I ricambi escono dal magazzino scelto in «Ricambi da», con la causale «Ricambio
   per RIP/…», e AdaBox conferma «Pronta: i ricambi sono scaricati dal magazzino.».
4. Quando il cliente ritira il bene premi «Riconsegna al cliente»: lo stato diventa «Riconsegnata», con la data in
   «Riconsegnata il».

Con il preventivo rifiutato si passa direttamente a «Riconsegna al cliente»: il bene torna com'è, senza fattura.

«Pronta» lo vede solo chi nel Magazzino può muovere la merce. I ricambi escono una volta sola, quando premi
«Pronta», e qui ci sono dei limiti da conoscere:

- un ricambio seguito per numero di serie blocca la riparazione: «Pronta» risponde «… si segue per numero di serie:
  scrivi sulla riga quali escono.», ma la riga del ricambio non ha dove scriverlo. Lo stesso succede con un ricambio
  seguito per lotto, se nei lotti non scaduti non c'è abbastanza merce;
- «Pronta» non guarda l'impostazione «Consenti giacenze negative» del Magazzino: la giacenza può andare sotto zero;
- una riga aggiunta o aumentata dopo «Pronta» non esce dal magazzino, ma va in fattura; una riga tolta non fa rientrare
  la merce. In questi casi correggi la giacenza dal Magazzino (vedi
  [la guida del Magazzino](guida:magazzino#correggere-una-giacenza)).

### Fatturare la riparazione {app: fatturazione} {permesso: fatturazione.add_fattura}

1. Con la riparazione «Pronta» o «Riconsegnata» premi «Crea la fattura».
2. Si apre la fattura in bozza al cliente, con la causale «Riparazione RIP/…», una riga per ricambio (al prezzo della
   riga o, se è vuoto, al prezzo di vendita del prodotto) e la riga «Manodopera riparazione RIP/… (… ore)» alla
   tariffa oraria.
3. Scegli il «Pagamento», che è vuoto, controlla l'IVA ed emetti la fattura (vedi
   [la guida di Fatturazione](guida:fatturazione#emettere-la-fattura-e-mandarla-al-cliente)). Nella scheda della
   riparazione compare «Fattura della riparazione».

Una riparazione «In garanzia» non ha «Crea la fattura». La riga della manodopera prende sempre l'IVA al 22%, anche se
il cliente ha una posizione fiscale diversa: i ricambi invece la prendono dal prodotto e dal cliente. Dopo la prima
fattura il pulsante sparisce e non torna, nemmeno se la fattura si annulla o si elimina: in quel caso la nuova fattura
va fatta a mano in [Fatture](url:fatturazione:fatture_lista).

## Chiedilo ad Ada {app: ai}

Ada legge le riparazioni che puoi vedere: numero, cliente, prodotto o bene, numero di serie, difetto, stato, tecnico,
ore, tariffa, diagnosi, «In garanzia», «Garanzia fino al» e «Da recuperare dal fornitore». Quando apre una
riparazione vede anche i ricambi, con quantità e prezzo. Legge le garanzie dei prodotti. Non conosce il totale «Al
cliente» e non fa la verifica da un numero di serie: per quella usa [Verifica garanzia](url:riparazioni:verifica).

> **Esempio.** «Quali riparazioni sono pronte da riconsegnare?» · «Quante riparazioni in garanzia abbiamo ricevuto
> quest'anno?» · «Quali riparazioni ha in carico Marco?» · «Quanti mesi di garanzia ha il monitor M27?»

### Farle aprire o portare avanti una riparazione {funzione: ai.scritture} {permesso: riparazioni.change_riparazione}

Puoi chiederle di aprire una riparazione («Apri una riparazione per Rossi Srl: il PC non si accende») o di premere un
pulsante, come «Avvia la lavorazione» o «Riconsegna al cliente». Ada prepara l'operazione e la esegue solo quando premi
«Conferma».

## Per chi amministra {permesso: riparazioni.change_garanziaprodotto}

### Le garanzie dei prodotti

1. In [Garanzie dei prodotti](url:riparazioni:garanzie_lista) premi «Nuovo».
2. Scegli il «Prodotto» e scrivi i «Mesi di garanzia al cliente» (di partenza 24) e, se il fornitore ti copre, i
   «Mesi di garanzia del fornitore».
3. In «Condizioni» scrivi che cosa copre e che cosa no: si leggono in Verifica garanzia. Premi «Salva».

Ogni prodotto ha una garanzia sola. Un prodotto senza garanzia impostata non è mai «In garanzia» da solo. La garanzia
parte dalla consegna fatta con il Magazzino: per seguire i singoli pezzi, il prodotto va tracciato «Per numero di
serie» e il seriale scritto sulla riga della consegna (vedi [la guida del Magazzino](guida:magazzino)).

> **Esempio.** Monitor con 24 mesi al cliente e 12 del fornitore, consegnato il 15/01/2026. Una riparazione aperta a
> giugno 2026 è «In garanzia» e da recuperare dal fornitore; una aperta a marzo 2027 è ancora «In garanzia», ma non
> più da recuperare.

### Numerazioni {permesso: core.change_parametro} {permesso: core.change_sequenza}

Le riparazioni prendono il numero da «riparazioni.riparazione» (RIP/2026/0001), da capo ogni anno. Lo cambi da
«Impostazioni», poi «Numerazioni». Abbassare il numero può creare doppioni.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Riparazioni decide che cosa si fa.

- **Sola lettura**: vede le riparazioni con i ricambi e usa Verifica garanzia. Non cambia nulla.
- **Lavoro**: apre e modifica le riparazioni, con i ricambi, e preme i pulsanti del flusso. Non elimina le
  riparazioni e non ha Garanzie dei prodotti nel menu.
- **Responsabile**: in più elimina le riparazioni e imposta le garanzie dei prodotti.

Nessun livello di Riparazioni basta per «Pronta» e «Crea la fattura»: il primo vuole anche il livello «Lavoro» nel
Magazzino, il secondo il permesso di creare fatture nella Fatturazione.
