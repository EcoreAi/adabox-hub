Il catalogo di ciò che vendi e compri: beni e servizi con codice, foto, prezzo, costo e IVA, e poi listini, varianti
(taglie, colori), confezioni e kit. Preventivi, ordini e fatture prendono dal prodotto descrizione, prezzo, IVA e unità
di misura.

## Le pagine

- [Prodotti](url:prodotti:prodotti_lista): il catalogo, con foto, nome, codice, tipo, categoria, prezzo di vendita,
  aliquota IVA e se il prodotto è attivo. Il campo «Cerca…» trova un prodotto anche dal codice a barre (suo, di una
  confezione o degli altri codici) e dal codice con cui lo chiama un cliente. In alto passi da «Lista» a «Kanban» (le
  schede con la foto, divise per categoria: se puoi modificare i prodotti, trascinando una scheda in un'altra colonna
  ne cambi la categoria), «Grafico» e «Pivot».
- [Listini](url:prodotti:listini_lista): i listini di prezzo, per esempio per i rivenditori o al pubblico: per ogni
  prodotto il prezzo, anche a scaglioni di quantità e con le date di validità.
- [Categorie](url:prodotti:categorie_lista): le categorie dei prodotti (Hardware, Accessori, Servizi…): servono a
  filtrare e raggruppare la lista e a dividere il kanban e il catalogo.
- [Attributi delle varianti](url:prodotti:attributi_lista): ciò per cui si distinguono le varianti di un prodotto
  (Taglia, Colore, Materiale), con i loro valori. Per ogni valore la «Sigla», che entra nel codice della variante, e il
  «Sovrapprezzo (€)».
- [Unità di misura](url:prodotti:unita_lista): le unità (pz, kg, h…) con la loro categoria e quanto valgono: tra unità
  della stessa categoria le quantità si convertono da sole.

## Come si fa

### Aggiungere un prodotto {permesso: prodotti.add_prodotto}

1. Apri [Prodotti](url:prodotti:prodotti_lista) e premi «Nuovo».
2. Nella sezione «Prodotto» scrivi il «Nome» e scegli il «Tipo»: «Bene» per ciò che tieni a magazzino, «Servizio» per
   lavori e ore. Lascia vuoto il «Codice»: viene assegnato in automatico.
3. Scegli la «Categoria» e l'«Unità»: è l'unità del magazzino, giacenze e movimenti sono in questa.
4. Nella sezione «Prezzi» scrivi «Prezzo di vendita (€)» e «Costo (€)» e controlla l'«Aliquota IVA».
5. Se vuoi, carica una foto in «Immagine» e, nella sezione «Altro», scrivi la «Descrizione per i documenti»: va nelle
   righe di preventivi, ordini e fatture al posto del nome.
6. Premi «Salva».

«Unità di vendita» e «Unità di acquisto» servono se vendi o compri in un'altra unità della stessa categoria: se le
lasci vuote, valgono come l'«Unità».

> **Esempio.** Compri le viti a dozzine e le vendi a pezzi: «Unità» pz, «Unità di acquisto» dz. Un ordine al fornitore
> di 10 dz, confermato, prepara in magazzino il ricevimento di 120 pz.

Un prodotto che vendi come un pezzo solo ma è fatto di altri prodotti è un kit: spunta «Kit» nella sezione «Altro» e
nella tabella «Componenti del kit» aggiungi ogni «Componente» con la sua «Quantità». In consegna escono i componenti,
che devono essere beni e non altri kit.

Quando cambi «Prezzo di vendita (€)», «Costo (€)», «Aliquota IVA» o «Attivo», nella scheda, in «Messaggi e attività»,
resta scritto chi l'ha cambiato, quando, il valore di prima e quello nuovo.

### Creare le varianti (taglie, colori) {permesso: prodotti.add_prodotto}

1. In [Attributi delle varianti](url:prodotti:attributi_lista) controlla che ci sia l'attributo che ti serve, per
   esempio Taglia, con i suoi valori. Se manca, premi «Nuovo» e aggiungi i «Valori» con «Aggiungi riga».
2. Apri il prodotto che fa da modello, premi «Modifica» e nella sezione «Varianti» spunta «Con varianti».
3. Nella tabella «Attributi delle varianti» premi «Aggiungi riga», scegli l'«Attributo» e i «Valori» in cui esiste il
   prodotto: una riga per ogni attributo.
4. Premi «Salva», poi nella scheda premi «Genera varianti».

Nasce una variante per ogni combinazione di valori, e la scheda del modello le elenca nella tabella «Varianti», con
codice, codice a barre, prezzo e se sono attive. Ognuna è un prodotto vero: il codice è quello del modello più le
sigle dei valori, il prezzo è quello del modello più il «Sovrapprezzo (€)» dei valori. Nelle righe di ordini e fatture
scegli la variante: il modello non si può usare.

Quando salvi il modello, categoria, aliquota IVA, unità di vendita e unità di acquisto passano alle varianti; se togli
«Attivo» al modello, si disattivano anche le varianti. Se togli un valore e premi di nuovo «Genera varianti», le
varianti rimaste senza combinazione si disattivano: non si cancellano.

> **Esempio.** La «Polo» con Colore: Rosso (sigla RO), Blu (sigla BL) e Taglia: S, M, L dà sei varianti, come
> «Polo (Rosso, S)» con il codice P00012-RO-S.

### Aggiungere confezioni e codici a barre {permesso: prodotti.change_prodotto}

1. Apri il prodotto e premi «Modifica».
2. Nella tabella «Confezioni» premi «Aggiungi riga»: scrivi la «Confezione» (Scatola, Cartone, Pallet…), quanti «Pezzi»
   contiene e il suo «Codice a barre», se ce l'ha.
3. Nella tabella «Altri codici a barre» aggiungi gli altri codici dello stesso articolo, per esempio l'EAN del
   produttore, con una «Nota».
4. Premi «Salva».

In magazzino il codice a barre di una confezione vale tutti i suoi pezzi, e le confezioni suggeriscono i colli della
consegna. Il «Codice a barre» del prodotto e gli «Altri codici a barre» valgono per un solo prodotto: se un codice è già
usato, ti viene detto di quale prodotto è. Il codice a barre si legge solo per i prodotti attivi.

Nella tabella «Codici dei clienti» scrivi, per un «Cliente», il «Codice del cliente»: come quel cliente chiama
l'articolo. Esce come «Vostro codice» sui documenti che gli mandi e nella fattura elettronica.

### Cambiare i prezzi di un listino {permesso: prodotti.change_listino}

1. Apri [Listini](url:prodotti:listini_lista), apri il listino e premi «Modifica». Per un listino nuovo premi «Nuovo» e
   dagli un «Nome».
2. Nella tabella «Prezzi» scrivi per ogni prodotto il «Prezzo (€)». Per gli sconti a quantità aggiungi un'altra riga
   dello stesso prodotto con «Aggiungi riga» e una «Da quantità» più alta.
3. Se un prezzo vale solo per un periodo, compila «Valido dal» e «Valido al».
4. Premi «Salva».

Nei preventivi e negli ordini con questo listino, una riga senza prezzo prende quello dello scaglione più alto raggiunto
dalla quantità, valido alla data del documento. Un prodotto che non è nel listino resta al suo «Prezzo di vendita (€)».
Per un prodotto con varianti basta la riga del modello: una variante senza una riga sua prende quel prezzo più la sua
differenza di prezzo dal modello. Spunta «Prezzi IVA inclusa» per un listino al pubblico: sui documenti il prezzo si
scorpora con l'aliquota della riga.

> **Esempio.** Listino «Rivenditori»: Monitor 27 pollici a 245,65 € da quantità 1 e a 231,20 € da quantità 10. Chi ne
> ordina 3 li paga 245,65 € l'uno, chi ne ordina 12 li paga 231,20 €.

### Dare il listino a un cliente {app: vendite} {permesso: vendite.change_ordinevendita}

1. Apri il cliente in [Contatti](url:contatti:contatti_lista).
2. Nella sezione «Listino e sconto» scegli il listino (ci sono quelli con «Attivo») e premi «Salva».

I suoi prossimi ordini nascono con questo listino.

### Aggiornare i prezzi da un file Excel {permesso: prodotti.add_prodotto} {permesso: prodotti.change_prodotto}

1. Apri [Prodotti](url:prodotti:prodotti_lista), premi «Dati» e scarica la lista in «Excel (.xlsx)».
2. Nel file tieni le colonne «Codice» e «Prezzo di vendita (€)», cambia i prezzi e cancella le altre colonne.
3. Torna in «Dati», premi «Importa da CSV o Excel…», scegli il file e premi «Carica».
4. Controlla che ogni colonna sia associata al campo giusto e spunta «Aggiorna i record esistenti con lo stesso codice».
5. Premi «Prova a secco» e, se non ci sono errori, «Importa … righe».

I campi che non sono nel file restano come sono. Se anche una sola riga ha un errore non si salva nulla: correggi il
file e riprova.

### Stampare il catalogo

1. Apri [Prodotti](url:prodotti:prodotti_lista) e, se vuoi, filtra la lista, per esempio per «Categoria».
2. Spunta i prodotti da mettere nel catalogo: la casella in testa alla tabella seleziona tutti quelli della pagina.
3. Sopra la tabella, in «Sulle righe selezionate:», premi «Stampa il catalogo».

Ne esce un PDF con i prodotti a griglia, divisi per categoria, con foto e prezzo di vendita più IVA. Per la scheda di un
solo prodotto, aprilo e premi «Scheda prodotto»: foto, prezzo, codice a barre, confezioni, descrizione, contenuto del
kit e altre immagini.

## Chiedilo ad Ada {app: ai}

Ada legge i prodotti, i listini, le categorie e gli attributi che puoi vedere: chiedile un prezzo, un codice o un
conteggio.

> **Esempio.** «Quanti prodotti attivi abbiamo per categoria?» · «Quali servizi costano più di 100 euro?» · «A quale
> prodotto corrisponde il codice a barre 8001234567890?» · «Che prezzi ha il listino Rivenditori?»

## Per chi amministra {permesso: prodotti.change_unitamisura}

### Le unità di misura

Le più comuni ci sono già (pz, dz, kg, g, l, m, m2, h, min…). Per aggiungerne una:

1. Apri [Unità di misura](url:prodotti:unita_lista) e premi «Nuovo».
2. Scrivi «Simbolo» e «Nome» e scegli la «Categoria».
3. In «Vale» scrivi quante unità di riferimento della categoria (kg, pz, l, m, m², h) vale una di queste.
4. Premi «Salva».

Le unità della stessa categoria si convertono tra loro; quelle in «Altro (non si converte)» no. Unità, categorie e
attributi delle varianti sono comuni a tutte le aziende: un cambio vale per tutte.

> **Esempio.** «dz» (Dozzine) è nella categoria «Pezzi» e vale 12; «g» (Grammi) è in «Peso» e vale 0,001.

### Il codice automatico dei prodotti {permesso: core.change_parametro} {permesso: core.change_sequenza}

Un prodotto salvato con il «Codice» vuoto prende il codice dalla numerazione dell'azienda: di partenza P00001, P00002…
Per cambiarla, dal menu con il tuo nome apri «Impostazioni», poi «Numerazioni»: nella riga `prodotti.prodotto` cambia
«Formato» o «Prossimo» e premi «Salva». Non abbassare il «Prossimo»: possono nascere codici doppi.
