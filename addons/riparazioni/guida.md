Con Riparazioni segui i beni che i clienti ti portano da aggiustare: l'ingresso, il preventivo, la lavorazione con i
ricambi presi dal magazzino, la riconsegna e la fattura. Se il bene l'avete consegnato voi, AdaBox capisce da sola se
è ancora in garanzia, partendo dalla consegna e, se c'è, dal numero di serie.

> **Esempio.** Il 15 gennaio 2026 avete consegnato a Rossi Srl il monitor con numero di serie SN001, che ha 24 mesi di
> garanzia. A giugno Rossi lo riporta perché non si accende: in Verifica garanzia scrivi SN001 e premi «Verifica», poi
> «Apri una riparazione». Il form ha già «In garanzia» spuntato; dopo il salvataggio la scheda dice «Garanzia fino al
> 15/01/2028». Con «Preventivo (o ripara se in garanzia)» la riparazione passa subito ad «Approvata»: niente preventivo
> e niente fattura.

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
  e quanti ne dà a te il fornitore. La leggono tutti i livelli; la cambia solo «Responsabile».

Gli stati di una riparazione sono «Ricevuta», «Preventivo inviato», «Approvata» (oppure «Preventivo rifiutato»), «In
lavorazione», «Pronta» e «Riconsegnata». In cima alla scheda ci sono tre riquadri: «Ricambi», «Manodopera» (ore per
tariffa) e «Al cliente», la loro somma senza IVA, oppure «In garanzia». Sotto ci sono «Garanzia fino al …» e il link
«Fattura della riparazione», quando ci sono: il link lo ha chi vede le fatture, gli altri leggono «Riparazione
fatturata». Ogni passaggio di stato lascia una nota nei messaggi della scheda.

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

AdaBox cerca la garanzia nella consegna. Con il numero di serie guarda la consegna di quel seriale del «Prodotto»
scelto (lo stesso codice può essere il seriale di due prodotti). Senza numero di serie, o con un numero che il
magazzino non conosce, guarda l'ultima consegna di quel prodotto a quel cliente. Alla data della consegna aggiunge i
mesi scritti in [Garanzie dei prodotti](url:riparazioni:garanzie_lista) e scrive «Garanzia fino al».

«In garanzia» vale come lo lasci nel form. Se apri la riparazione da «Apri una riparazione», il form te lo propone
già: spuntato se oggi la garanzia vale ancora. Se il guasto non è coperto (per esempio una caduta), togli la spunta
prima di salvare; se dai una garanzia vostra, mettila. Quando la consegna dice altro rispetto alla spunta, dopo il
salvataggio compare un avviso («Dalla consegna del … la garanzia vale fino al …, ma «In garanzia» non è spuntato.»,
o il contrario), ma la spunta resta come l'hai lasciata. Se «In garanzia» è spuntato e vale ancora anche la garanzia
del fornitore, la scheda dice «coperta anche dal fornitore: da recuperare»: è solo un promemoria, AdaBox non apre
nulla verso il fornitore.

La garanzia vale alla data «Ricevuta il», non a oggi: una riparazione registrata in ritardo resta in garanzia se il
bene è arrivato quando la garanzia valeva ancora. Se dopo il salvataggio correggi «Cliente», «Prodotto», «Numero di
serie» o «Ricevuta il», AdaBox rifà il calcolo: «Garanzia fino al» e il promemoria del fornitore cambiano e, se la
consegna dice altro rispetto a «In garanzia», compare lo stesso avviso. La spunta resta come l'hai lasciata; se la
cambi tu, cambia anche il promemoria del fornitore.

### Fare il preventivo {permesso: riparazioni.change_riparazione}

1. Apri la riparazione e premi «Modifica». Scrivi le «Ore di lavoro» previste e la «Tariffa oraria (€)» (di partenza
   quella delle impostazioni, 40 se nessuno l'ha cambiata). In «Ricambi» metti una riga per pezzo, con «Ricambio»,
   «Quantità» e, se vuoi, «Prezzo (€)»: vuoto vale il prezzo di vendita del prodotto. Premi «Salva».
2. Controlla i riquadri in cima: «Al cliente» è l'importo del preventivo, senza IVA.
3. Premi «Preventivo (o ripara se in garanzia)». Lo stato diventa «Preventivo inviato» e nei messaggi resta una nota
   con l'importo: «Preventivo di … € senza IVA (ricambi … €, manodopera … €). AdaBox non lo manda: comunicalo tu al
   cliente.». Il preventivo lo comunichi tu, per telefono o con un messaggio dalla scheda: AdaBox non stampa nulla.
4. Quando il cliente risponde, premi «Il cliente approva» oppure «Il cliente rifiuta». Approvando, nei messaggi resta
   l'importo approvato: «Il cliente approva il preventivo: … € senza IVA.».

Se la riparazione è «In garanzia», lo stesso pulsante la porta direttamente ad «Approvata», con la nota «In garanzia:
nessun preventivo, si ripara.». L'importo non resta fermo: se dopo l'approvazione cambi ore, tariffa o ricambi, «Al
cliente» e la fattura seguono i valori nuovi. Ogni cambio resta nei messaggi della scheda: «Ore di lavoro» e «Tariffa
oraria (€)» con il valore di prima e quello nuovo; i «Ricambi», dopo «Preventivo», con quelli di prima e, se cambia,
«Al cliente» di prima e di adesso.

> **Esempio.** Schermo nero sul PC di un cliente: 1,5 ore a 40 €/h e una scheda video da 80 €. «Al cliente» fa
> 140,00 €, ed è la cifra che comunichi.

### Riparare e riconsegnare {permesso: riparazioni.change_riparazione}

1. Con il preventivo approvato (o in garanzia) premi «Avvia la lavorazione»: lo stato diventa «In lavorazione».
2. Con «Modifica» aggiorna le ore e i ricambi usati davvero e scrivi «Diagnosi e lavoro fatto». Per un ricambio
   seguito per numero di serie scrivi in «Lotti o seriali» quali escono, per esempio SN001 (più seriali separati da
   virgole, uno per pezzo). Per un ricambio a lotti puoi scrivere il lotto e la quantità, per esempio L24A:2, o
   lasciare vuoto: escono i lotti che scadono prima.
3. A lavoro finito premi «Pronta». I ricambi escono dal magazzino scelto in «Ricambi da», con la causale «Ricambio
   per RIP/…», e AdaBox conferma «Pronta: i ricambi sono scaricati dal magazzino.».
4. Quando il cliente ritira il bene premi «Riconsegna al cliente»: lo stato diventa «Riconsegnata», con la data in
   «Riconsegnata il».

Con il preventivo rifiutato si passa direttamente a «Riconsegna al cliente»: il bene torna com'è, senza fattura.

«Pronta» scarica i ricambi come una spedizione del Magazzino: un kit esce come i suoi componenti, la merce in
quarantena non esce e, se «Consenti giacenze negative» è spento, senza merce sufficiente «Pronta» si ferma con
«Merce insufficiente: …». Si ferma anche se manca il seriale di un ricambio («… si segue per numero di serie: scrivi
sulla riga quali escono.») o se nei lotti non scaduti non c'è abbastanza merce. L'errore compare in rosso, nulla esce
dal magazzino e la riparazione resta «In lavorazione»: correggi la riga e premi di nuovo «Pronta».

Dopo «Pronta» i ricambi si leggono soltanto: sono nella scheda, ma in «Modifica» la tabella «Ricambi» non c'è più, e
non si cambiano nemmeno da Ada o con un'importazione. Per cambiarli premi «Riporta in lavorazione»: i ricambi già
scaricati rientrano nel magazzino da cui erano usciti, con la causale «Rientro dei ricambi di RIP/…», e la
riparazione torna «In lavorazione». Correggi i ricambi e premi di nuovo «Pronta»: escono quelli nuovi.

«Riporta in lavorazione» c'è solo con la riparazione «Pronta» e senza una fattura valida: se c'è una fattura in
bozza, prima annullala o eliminala. Una riparazione «Riconsegnata» non torna in lavorazione: se i suoi ricambi erano
sbagliati, correggi la fattura in bozza e la giacenza dal Magazzino (vedi
[la guida del Magazzino](guida:magazzino#correggere-una-giacenza)).

«Pronta» e «Riporta in lavorazione» li vede solo chi nel Magazzino può muovere la merce.

### Fatturare la riparazione {app: fatturazione} {permesso: fatturazione.add_fattura}

1. Con la riparazione «Pronta» o «Riconsegnata» premi «Crea la fattura».
2. Si apre la fattura in bozza al cliente, con la causale «Riparazione RIP/…», una riga per ricambio (al prezzo della
   riga o, se è vuoto, al prezzo di vendita del prodotto) e la riga «Manodopera riparazione RIP/… (… ore)» alla
   tariffa oraria.
3. Controlla il «Pagamento»: è quello dell'ultima fattura emessa a quel cliente o, se non ce n'è, è vuoto e lo scegli
   tu. Controlla l'IVA ed emetti la fattura (vedi
   [la guida di Fatturazione](guida:fatturazione#emettere-la-fattura-e-mandarla-al-cliente)). Nella scheda della
   riparazione compare «Fattura della riparazione».

Una riparazione «In garanzia» non ha «Crea la fattura». L'IVA segue il cliente su tutte le righe: i ricambi partono
dall'aliquota del prodotto, la manodopera dal 22%. Con una dichiarazione d'intento valida le righe vanno senza IVA
(N3.5); con una posizione fiscale (per esempio un'impresa di un altro paese UE) la manodopera prende l'aliquota che la
posizione dà ai servizi.

Con la fattura fatta «Crea la fattura» sparisce. Torna se la fattura si annulla o se la bozza si elimina: allora
premilo di nuovo per farne una nuova. Il link «Fattura della riparazione» porta alla fattura che c'è, con
«(annullata)» se è annullata, e sparisce se la bozza è stata eliminata.

## Chiedilo ad Ada {app: ai}

Ada legge le riparazioni che puoi vedere: numero, cliente, prodotto o bene, numero di serie, difetto, stato, tecnico,
ore, tariffa, diagnosi, «In garanzia», «Garanzia fino al» e «Da recuperare dal fornitore». Quando apre una
riparazione vede anche i ricambi, con quantità, prezzo e lotti o seriali. Legge le garanzie dei prodotti. Non conosce
il totale «Al cliente» e non fa la verifica da un numero di serie: per quella usa
[Verifica garanzia](url:riparazioni:verifica).

> **Esempio.** «Quali riparazioni sono pronte da riconsegnare?» · «Quante riparazioni in garanzia abbiamo ricevuto
> quest'anno?» · «Quali riparazioni ha in carico Marco?» · «Quanti mesi di garanzia ha il monitor M27?»

### Farle aprire o portare avanti una riparazione {funzione: ai.scritture} {permesso: riparazioni.change_riparazione}

Puoi chiederle di aprire una riparazione («Apri una riparazione per Rossi Srl: il PC non si accende») o di premere un
pulsante, come «Avvia la lavorazione» o «Riconsegna al cliente». Ada prepara l'operazione e la esegue solo quando premi
«Conferma». Quando Ada apre una riparazione, «In garanzia» è come lo chiedi tu (se non lo dici, non spuntato): la
consegna non lo propone, ma la scheda mostra lo stesso «Garanzia fino al». La «Tariffa oraria (€)», se non la dici, è
quella di partenza delle impostazioni.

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

### Impostazioni {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Riparazioni». Vale per l'azienda in cui lavori:

- **Tariffa oraria di partenza (€)**: la «Tariffa oraria (€)» proposta nelle riparazioni nuove, anche quelle aperte da
  Ada. Di partenza 40. Cambiarla non tocca le riparazioni già aperte; in ognuna la tariffa si cambia con «Modifica».

### Numerazioni {permesso: core.change_parametro} {permesso: core.change_sequenza}

Le riparazioni prendono il numero da «riparazioni.riparazione» (RIP/2026/0001), da capo ogni anno. Lo cambi da
«Impostazioni», poi «Numerazioni». Abbassare il numero può creare doppioni.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Riparazioni decide che cosa si fa.

- **Sola lettura**: vede le riparazioni con i ricambi e le garanzie dei prodotti e usa Verifica garanzia. Non cambia
  nulla.
- **Lavoro**: apre e modifica le riparazioni, con i ricambi fino a «Pronta», e preme i pulsanti del flusso. Cambia
  anche la «Tariffa oraria (€)» e «In garanzia», cioè il prezzo e la gratuità della riparazione: ogni cambio resta nei
  messaggi della scheda. Legge le garanzie dei prodotti ma non le cambia, e non elimina le riparazioni.
- **Responsabile**: in più elimina le riparazioni e imposta le garanzie dei prodotti.

Una riparazione aperta per sbaglio si elimina con «Elimina» nella scheda, ma non se è «Pronta» o «Riconsegnata», se
ha una fattura (anche annullata) o se i suoi ricambi sono già usciti dal magazzino, anche se poi sono rientrati con
«Riporta in lavorazione». In quei casi la scheda dice «Questa riparazione non si elimina: …» e «Elimina», invece di
chiedere conferma, ripete il motivo: la riparazione resta, perché i movimenti di magazzino e la fattura portano a lei.
Anche Ada, se le chiedi di eliminarla, risponde con lo stesso motivo.

Nessun livello di Riparazioni basta per «Pronta», «Riporta in lavorazione» e «Crea la fattura»: i primi due vogliono
anche il livello «Lavoro» nel Magazzino, il terzo il permesso di creare fatture nella Fatturazione.
