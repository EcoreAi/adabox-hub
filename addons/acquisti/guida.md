Gli Acquisti seguono ciò che compri dai fornitori: la richiesta, l'ordine, le approvazioni, l'arrivo della merce e la
fattura. Qui tieni anche i listini e i contratti dei fornitori, vedi che cosa riordinare e come lavora ogni fornitore.

## Le pagine

- [Ordini ai fornitori](url:acquisti:ordini_lista): le richieste e gli ordini, con il loro stato: «Richiesta»,
  «Richiesta inviata», «Da approvare», «Ordine confermato» o «Annullato». Con la vista «Kanban» li vedi in colonne,
  uno stato per colonna.
- [Da riordinare](url:acquisti:riordino): i beni sotto il punto di riordino, con la quantità da ordinare e il fornitore
  proposto. Funziona con il Magazzino, perché usa le giacenze.
- [Gare](url:acquisti:gare_lista): le richieste d'offerta a più fornitori, per confrontare i prezzi e scegliere
  l'offerta migliore.
- [Contratti quadro](url:acquisti:contratti_lista): prezzi e quantità concordati con un fornitore per un periodo.
  «Attiva» lo rende valido e gli dà il numero; «Crea un ordine di richiamo» prepara un ordine con ciò che resta, ai
  prezzi del contratto; «Avanzamento del contratto» mostra «Concordato», «Richiamato» e «Residuo». Un ordine collegato
  al contratto non si conferma oltre il residuo.
- [Listini fornitori](url:acquisti:listini_lista): il prezzo di ogni prodotto presso ogni fornitore. Più voci con «Da
  quantità» diverse fanno gli scaglioni, e la quantità più bassa è il minimo d'ordine. «Preferito» dice al riordino
  quale fornitore scegliere.
- [Valutazione fornitori](url:acquisti:valutazione): la pagella dei fornitori, calcolata dagli ordini confermati del
  periodo (di partenza l'ultimo anno; lo cambi con «Dal», «Al» e «Filtra»): puntualità, completezza, giorni medi,
  resi, fatture coerenti e prezzi rispetto ai listini. Nessun voto si scrive a mano.
- [Grafico](url:acquisti:ordini_grafico): gli ordini ai fornitori in un grafico a barre o a torta, per mese, per
  fornitore o per stato.
- [Condizioni fornitori](url:acquisti:condizioni_lista): pagamento, IVA, IBAN e giorni di consegna di ogni fornitore.
  Si propongono sugli ordini nuovi, che restano modificabili. L'IVA, se la indichi, vale al posto di quella del
  prodotto (per esempio per un fornitore estero).
- [Regole di riordino](url:acquisti:regole-riordino_lista): per ogni bene, sotto quale quantità riordinarlo («Riordina
  sotto»), fino a quanto («Riporta a») e da quale fornitore. Senza regola vale la scorta minima del prodotto.
- [Regole di approvazione](url:acquisti:approvazioni_lista): quali ordini devono essere approvati prima della
  conferma, e da chi.
- [Regole tra aziende del gruppo](url:acquisti:regole-gruppo_lista): per chi ha più aziende in AdaBox. Quando
  un'azienda conferma un ordine di vendita a un'altra azienda del gruppo, nell'azienda che compra nasce l'ordine al
  fornitore.

Nella scheda di un fornitore, la sezione «Acquisti» porta alle sue condizioni, alle sue voci di listino e ai contratti
attivi. Nella scheda di un prodotto, «Listini dei fornitori» mostra chi lo vende e a che prezzo.

## Come si fa

### Preparare e mandare un ordine al fornitore {permesso: acquisti.add_ordineacquisto}

1. In [Ordini ai fornitori](url:acquisti:ordini_lista) premi «Nuovo».
2. Scegli il «Fornitore». «Pagamento» e «Consegna prevista», se li lasci vuoti, arrivano dalle condizioni del
   fornitore; con «Buyer» vuoto il buyer sei tu. Se compri dentro un contratto, sceglilo in «Contratto quadro».
3. Nelle «Righe» scegli il «Prodotto» (o scrivi una «Descrizione») e la «Quantità». Se lasci vuoto «Prezzo (€)», vale
   il prezzo del contratto, poi quello del listino del fornitore, altrimenti il costo del prodotto. «Aggiungi riga» ne
   aggiunge un'altra.
4. Premi «Salva»: l'ordine prende il suo numero ed è una «Richiesta». Se una riga è sotto il minimo d'ordine del
   fornitore, il riquadro «Da controllare» lo segnala. «Stampa» apre il PDF dell'ordine.
5. Premi «Invia per email»: il fornitore riceve l'ordine con il link alla sua pagina, e lo stato diventa «Richiesta
   inviata». Serve l'email nella scheda del fornitore.
6. Premi «Conferma l'ordine»: diventa «Ordine confermato», oppure «Da approvare» se una regola di approvazione lo
   chiede. Da qui l'ordine non si modifica più, a meno che un'approvazione non lo rifiuti.

«Conferma l'ordine» non manda email e, dopo la conferma, «Invia per email» non c'è più: se il fornitore deve ricevere
l'ordine, invialo prima. «Annulla» ferma l'ordine, ma non quando la merce è già stata ricevuta in magazzino.

Il link dell'email porta il fornitore a una pagina sua, senza accesso: lì conferma la data di consegna («Confermo»),
segnala un ritardo («Segnala») o carica DDT e fattura («Carica»). Tutto finisce tra i messaggi e le attività
dell'ordine, e la «Consegna prevista» si aggiorna. Nella scheda dell'ordine, «apri la sua pagina» ti mostra che cosa
vede. Il link vale 120 giorni.

#### In triangolazione {app: vendite}

Nelle Vendite, una riga con «Spedisce il fornitore» crea, alla conferma dell'ordine di vendita, la richiesta al
fornitore con il cliente in «Spedire a (triangolazione)»: il fornitore spedisce direttamente al cliente e il magazzino
non si muove. Quando il fornitore ha spedito, nell'ordine al fornitore confermato premi «Spedito al cliente».

### Approvare o rifiutare un ordine

1. Un ordine che chiede un'approvazione resta «Da approvare». Se sei tra gli approvatori della regola, trovi
   l'attività «Approva l'ordine …» in [Le mie attività](url:core:attivita); in
   [Ordini ai fornitori](url:acquisti:ordini_lista) li trovi filtrando lo stato «Da approvare».
2. Apri l'ordine: la sezione «Approvazioni» mostra le regole che valgono, il livello e chi ha già deciso.
3. Premi «Approva» o «Rifiuta». I livelli si approvano in ordine, dal più basso: se ne manca un altro, l'ordine passa a
   chi decide dopo. All'ultima approvazione diventa «Ordine confermato».
4. Se rifiuti, l'ordine torna «Richiesta»: scrivi il motivo tra i messaggi. Chi l'ha preparato lo corregge e preme di
   nuovo «Conferma l'ordine», e le approvazioni ricominciano da capo.

Chi è il buyer dell'ordine, o ne ha chiesto la conferma, non può approvarlo. Oltre agli approvatori della regola decide
chi ha il permesso «Può approvare qualunque ordine al fornitore».

> **Esempio.** Una regola con «Da imponibile (€)» 5000 e livello 1: ogni ordine da 5.000 € di imponibile in su passa
> dai suoi approvatori prima della conferma.

### Chiedere offerte a più fornitori {permesso: acquisti.add_gara}

1. In [Gare](url:acquisti:gare_lista) premi «Nuovo». Scrivi il «Titolo», la data in «Offerte entro» e scegli i
   «Fornitori invitati».
2. In «Che cosa serve» metti il «Prodotto» (o una «Descrizione») e la «Quantità», poi premi «Salva».
3. Premi «Crea le richieste»: nasce una richiesta per ogni fornitore invitato, con le stesse righe. «Invia le
   richieste» le manda per email e ti dice quali fornitori non hanno l'email.
4. Quando arrivano le offerte, apri ogni richiesta dal «Confronto delle offerte» (premi il nome del fornitore),
   premi «Modifica» e scrivi i prezzi offerti.
5. Nel «Confronto delle offerte» il prezzo più basso di ogni riga è in grassetto e l'imponibile più basso ha «più
   bassa». Sotto l'offerta che scegli premi «Aggiudica».
6. L'offerta scelta si conferma, o va in approvazione se una regola lo chiede. Quando è confermata, la gara diventa
   «Aggiudicata» e le altre richieste si annullano.

«Annulla la gara» la chiude e annulla le sue richieste ancora aperte.

### Riordinare ciò che sta finendo {app: magazzino} {permesso: acquisti.add_ordineacquisto}

1. Apri [Da riordinare](url:acquisti:riordino). Il «Previsto» è la «Giacenza» più ciò che è «In arrivo» meno ciò che è
   «Impegnato»: così un prodotto già ordinato non torna due volte.
2. «Da ordinare» è la quantità che lo riporta alla scorta voluta, alzata al minimo d'ordine del fornitore se serve. Il
   «Fornitore» è quello della regola di riordino, altrimenti il preferito o il meno caro del listino.
3. Togli la spunta ai prodotti che non vuoi ordinare. Quelli «senza fornitore» non si scelgono: aggiungili a un listino
   o a una regola di riordino.
4. Premi «Crea le richieste»: nasce una richiesta per fornitore. Non parte nulla finché non la invii: la trovi in
   [Ordini ai fornitori](url:acquisti:ordini_lista).

> **Esempio.** Giacenza 4, in arrivo 10, impegnato 8: il previsto è 6. Con «Riordina sotto» 10 e «Riporta a» 30, da
> ordinare ce ne sono 24.

Se nella regola di riordino accendi «Crea da sola le richieste», la richiesta in bozza nasce da sola ogni mattina: tu
la controlli e la invii.

Qui le richieste ancora da inviare e gli ordini «Da approvare» contano già come merce chiesta: un prodotto con una
richiesta da inviare non torna in «Da riordinare» (e il mattino dopo non ne nasce un'altra), mentre nelle
[Giacenze](url:magazzino:giacenze) del Magazzino resta «sotto scorta» finché la richiesta non è inviata.

### Ricevere la merce {app: magazzino} {permesso: magazzino.change_ricevimento}

1. Quando confermi l'ordine, nel Magazzino nasce il ricevimento «Da ricevere» con i beni ordinati. Lo trovi nella
   sezione «Ricevimenti» dell'ordine o in [Ricevimenti](url:magazzino:ricevimenti_lista).
2. All'arrivo della merce apri il ricevimento, premi «Modifica», scrivi il «DDT del fornitore» e correggi in «Merce»
   le quantità arrivate davvero. Premi «Salva».
3. Premi «Ricevi la merce»: la merce entra in magazzino.
4. Nell'ordine, la sezione «Riscontro: ordine, merce, fattura» mostra per ogni riga «Ordinato», «Ricevuto», «Reso» e
   «Manca», con lo stato: «Da ricevere», «Ricevuto in parte», «Ricevuto» o «Ricevuto più dell'ordinato».
5. Se è arrivata solo una parte, nell'ordine premi «Ricevi ciò che manca»: si apre il ricevimento del resto. Per
   rimandare merce al fornitore premi «Reso al fornitore»: si apre il documento di reso con la merce arrivata, da
   correggere prima di spedirlo. La merce respinta al controllo qualità, che è in quarantena, si rende invece dalla sua
   non conformità nel Magazzino, con «Rendi al fornitore»: anche quel reso conta nel «Reso» del riscontro.

Servizi e righe senza prodotto non passano dal magazzino (nel riscontro risultano «fuori magazzino»), e nemmeno gli
ordini in triangolazione.

### Collegare la fattura del fornitore {app: sdi} {permesso: acquisti.change_ordineacquisto}

1. Quando la fattura arriva dallo SDI, AdaBox cerca da sola l'ordine confermato a cui va: se la fattura cita il
   numero dell'ordine (anche nella causale) o il DDT scritto nel ricevimento, la collega e lo segna con «collegata in
   automatico».
2. Altrimenti apri l'ordine confermato e, nella sezione «Riscontro: ordine, merce, fattura», scegli la fattura in
   «Collega una fattura…». Se all'ordine va solo una parte, scrivi l'importo (vuoto vuol dire tutto il resto), poi
   premi «Collega». Puoi farlo anche dalla fattura, in [Fatture ricevute](url:sdi:passive_lista), nella sezione
   «Ordini al fornitore».
3. Controlla il riscontro: «Valore ricevuto», «Fatturato» e «Scostamento», con l'esito «Fattura coerente con la
   merce», «Fatturato più del ricevuto» o «Fatturato meno del ricevuto».
4. Nella fattura, ogni riga confrontata con l'ordine ha il suo esito: «In linea», «Prezzo più alto», «Più del
   ricevuto», «Non nell'ordine» o «Prodotto non riconosciuto».
5. Se il blocco delle fatture fuori tolleranza è acceso, «Registra» ferma la fattura che non torna: premi «Contesta» e
   chiedi al fornitore una nota di credito, oppure chiedi a un responsabile di usare «Registra comunque».

Una fattura collegata all'ordine sbagliato si toglie con «Scollega».

## Chiedilo ad Ada {app: ai}

Ada risponde con i dati degli Acquisti che puoi vedere: ordini, listini, contratti e gare.

> **Esempio.** «Quali ordini ai fornitori sono da approvare?» · «Quanto abbiamo acquistato da ogni fornitore
> quest'anno?» · «Quali ordini confermati hanno la consegna prevista questa settimana?» · «Quale fornitore ha a listino
> il prezzo più basso per le viti M6?»

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Acquisti». Le due impostazioni valgono per l'azienda in cui lavori:

- **Scostamento ammesso tra fattura e merce ricevuta (%)**: oltre questa percentuale il riscontro dell'ordine segnala
  lo scostamento. Di partenza è 1.
- **Blocca la registrazione delle fatture fuori tolleranza**: una fattura con prezzi più alti dell'ordine o più
  quantità del ricevuto non si registra finché non si verifica o si forza. Di partenza è spento.

Il testo dell'email con cui parte l'ordine è il modello «Invio dell'ordine al fornitore», in
[Modelli email](url:automazioni:modelli).
