Le Impostazioni fiscali raccolgono le aliquote IVA e i termini di pagamento che usano le altre app: prodotti,
preventivi e ordini, acquisti e fatture. Valgono per tutte le aziende di AdaBox.

> **Esempio.** Una fattura del 10 marzo con 1.000 € da incassare e il termine «30-60 giorni fine mese» ha due
> scadenze: 500 € il 30 aprile e 500 € il 31 maggio.

## Le pagine

- [Aliquote IVA](url:fiscale:aliquote_lista): le aliquote con codice, descrizione, percentuale, natura ed esigibilità
  IVA. All'installazione ci sono il 22%, il 10%, il 5% e il 4%, le aliquote allo 0% per ogni natura, da «N1 · Escluse
  ex art. 15» a «N7 · IVA assolta in altro stato UE», e quelle con la scissione dei pagamenti per la Pubblica
  Amministrazione (22S, 10S, 5S e 4S). Sui prodotti l'aliquota si sceglie in «Aliquota IVA», sulle righe dei
  documenti in «IVA».
- [Termini di pagamento](url:fiscale:termini_lista): come si divide il pagamento in rate, con la modalità di
  pagamento. All'installazione ci sono «Rimessa diretta», «30 giorni data fattura», «30 giorni fine mese», «60 giorni
  fine mese» e «30-60 giorni fine mese». Sui documenti il termine si sceglie in «Pagamento»: quando la fattura viene
  emessa, ne nascono le scadenze.

Il codice «22» ha un ruolo in più: è l'aliquota che AdaBox propone sui prodotti nuovi e mette sulle righe rimaste
senza IVA. Non cambiargli codice.

## Come si fa

### Aggiungere un'aliquota IVA {permesso: fiscale.add_aliquotaiva}

1. Apri [Aliquote IVA](url:fiscale:aliquote_lista) e premi «Nuovo».
2. Scrivi il «Codice» (per esempio 22, 10 o N4: due aliquote non possono avere lo stesso codice) e la «Percentuale».
3. Scrivi la «Descrizione»: è il nome che vedi quando scegli l'IVA su un prodotto o su una riga.
4. Per un'aliquota allo 0% scegli la «Natura»: è obbligatoria. Con una percentuale sopra lo zero la natura resta
   vuota. Il «Riferimento normativo» finisce nella fattura elettronica; se lo lasci vuoto, al suo posto va la
   descrizione della natura.
5. In «Esigibilità IVA» lascia «Immediata», oppure scegli «Differita» o «Scissione dei pagamenti». Premi «Salva».

> **Esempio.** Per le prestazioni sanitarie esenti: codice «N4-18», percentuale 0, descrizione «Esente art. 10 n. 18»,
> natura «N4 · Esenti», riferimento normativo «Art. 10 c.1 n.18 DPR 633/72».

### Creare un termine di pagamento {permesso: fiscale.add_terminepagamento}

1. Apri [Termini di pagamento](url:fiscale:termini_lista) e premi «Nuovo».
2. Scrivi il «Nome», come lo vedrai sui documenti, e scegli la «Modalità di pagamento», per esempio «Bonifico» o
   «RIBA». La modalità finisce sulle scadenze e nella fattura elettronica.
3. In «Rate» scrivi le rate tra parentesi quadre, una tra graffe per ogni rata: «giorni» dalla data del documento e
   «percentuale» dell'importo. Con `"fine_mese": true` la scadenza va all'ultimo giorno del mese.
4. Premi «Salva». Le percentuali devono fare 100: se non tornano, AdaBox te lo dice, per esempio «Le percentuali delle
   rate sommano a 90, non a 100.».

> **Esempio.** Metà a 30 giorni e metà a 60 giorni dalla data della fattura:
> `[{"giorni": 30, "percentuale": 50}, {"giorni": 60, "percentuale": 50}]`. L'ultima rata prende i centesimi che
> avanzano.

### Quando un'aliquota cambia {permesso: fiscale.add_aliquotaiva}

Un'aliquota già usata da un prodotto o da un documento non cambia percentuale, natura ed esigibilità, e non si
elimina: le fatture già fatte la leggono ancora, e il registro IVA le ricalcolerebbe. Crea un'aliquota nuova, con un
codice nuovo, e sceglila sui prodotti e sui documenti da quel momento in poi. Descrizione, riferimento normativo e
«Attiva» invece si cambiano.

Togli la spunta «Attiva» a un'aliquota, o «Attivo» a un termine, che non vuoi più usare: non compare più tra le scelte
dei prodotti e dei documenti nuovi, mentre quelli che la usano già la tengono e si salvano come prima.

Per i termini è diverso: le scadenze nascono quando la fattura viene emessa, quindi cambiare le rate di un termine
vale per le fatture emesse dopo; quelle già emesse tengono le loro scadenze. Un termine già usato da documenti o
contratti non si elimina.

#### Con la Fatturazione {app: fatturazione}

Alcune aliquote le sceglie AdaBox da solo, tra quelle con la spunta «Attiva»: quella con natura N3.5 per i clienti
con una dichiarazione d'intento valida, e quella con natura N1 per il bollo addebitato al cliente. Senza un'aliquota
N1 attiva, una fattura con il bollo a carico del cliente non si emette.

## Chiedilo ad Ada {app: ai}

Ada legge le aliquote IVA e i termini di pagamento.

> **Esempio.** «Quali aliquote allo 0% abbiamo e con quale natura?» · «Quali termini di pagamento hanno più di una
> rata?» · «Qual è il riferimento normativo dell'aliquota N6.7?»

## Per chi amministra {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Impostazioni fiscali decide che cosa si fa.

- **Sola lettura** e **Lavoro**: vedono aliquote e termini. All'installazione tutti gli utenti attivi li vedono.
- **Responsabile**: crea, cambia ed elimina aliquote e termini. Sono comuni a tutte le aziende: una modifica vale per
  tutte.

Quando l'app si aggiorna possono arrivare aliquote nuove; quelle che hai già, anche se le hai cambiate, restano come
sono.
