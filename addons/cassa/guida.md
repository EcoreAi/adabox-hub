Con Cassa tieni i contanti dell'azienda: la cassa della sede, la piccola cassa dell'ufficio, quella di un negozio.
Registri le entrate e le uscite e ogni tanto chiudi la cassa: conti i soldi e AdaBox li confronta con il saldo atteso.

> **Esempio.** La piccola cassa parte con 200 €. Paghi 12,50 € di francobolli e registri una «Spesa pagata in
> contanti»: il saldo atteso scende a 187,50 €. A fine mese conti 185 €: alla chiusura AdaBox registra un ammanco di
> 2,50 €.

## Le pagine

- [Casse](url:cassa:casse_lista): le casse dell'azienda, con il «Saldo» atteso, il «Responsabile» e quale è la
  «Predefinita». Nella scheda di una cassa, il riquadro «Contanti» mostra «Saldo atteso», «Entrate da chiudere»,
  «Uscite da chiudere» e «Movimenti da chiudere»; sotto ci sono i movimenti non ancora chiusi e quelli degli ultimi 30
  giorni, con «Chiuso» accanto a quelli già entrati in una chiusura.
- [Movimenti](url:cassa:movimenti_lista): le entrate e le uscite in contanti di tutte le casse, con la causale,
  l'importo (positivo se entra, negativo se esce), «Da o per chi» e la chiusura in cui sono entrati. In fondo c'è il
  totale.
- [Chiusure](url:cassa:chiusure_lista): le chiusure fatte, con «Saldo di apertura», «Entrate», «Uscite», «Saldo
  atteso», «Contanti contati» e «Differenza».

Le causali sono «Incasso», «Rimborso spese», «Spesa pagata in contanti», «Versamento in banca», «Prelievo dalla
banca», «Differenza di cassa» e «Altro».

## Come si fa

### Registrare un'entrata o un'uscita {permesso: cassa.add_movimentocassa}

1. In [Movimenti](url:cassa:movimenti_lista) premi «Nuovo», oppure apri la cassa e premi «Nuovo movimento».
2. Scegli la «Cassa» (è già proposta la predefinita), la «Data» e la «Causale».
3. Scrivi l'«Importo». Per «Rimborso spese», «Spesa pagata in contanti» e «Versamento in banca» basta l'importo:
   escono comunque. «Prelievo dalla banca» entra sempre. Con «Incasso» e «Altro» l'importo resta come lo scrivi:
   positivo se entra, negativo se esce.
4. Aggiungi «Descrizione» e «Da o per chi» e premi «Salva».

La data non può essere prima di «In uso dal» della cassa né entro l'ultima chiusura. «Differenza di cassa» non si
sceglie: la registra AdaBox alla chiusura. Finché la cassa non è chiusa a quella data, un movimento si corregge con
«Modifica».

### Chiudere la cassa {permesso: cassa.add_chiusuracassa}

1. Apri la cassa da [Casse](url:cassa:casse_lista) e premi «Chiudi la cassa».
2. Guarda l'«Apertura» (i contanti contati alla chiusura precedente, o il saldo iniziale), il saldo atteso e i
   «Movimenti che entrano nella chiusura».
3. In «Chiusura al» scegli il giorno (dopo l'ultima chiusura e non dopo oggi) e premi «Mostra»: saldo atteso e
   movimenti si aggiornano a quel giorno. Conta i soldi e scrivi il totale in «Contanti contati (€)»; in «Nota» puoi
   spiegare una differenza.
4. Premi «Chiudi». Se i conti tornano, AdaBox lo conferma. Altrimenti registra la differenza come movimento
   «Differenza di cassa»: «Eccedenza» se in cassa c'è più dell'atteso, «Ammanco» se c'è meno.

Dopo la chiusura i movimenti fino a quel giorno non si modificano e non si cancellano, e non se ne aggiungono con
una data precedente.

> **Esempio.** Saldo atteso 187,50 €, contati 190 €: la chiusura registra un'eccedenza di 2,50 € e la prossima
> chiusura parte da 190 €.

### Annullare una chiusura {permesso: cassa.delete_chiusuracassa}

1. Apri la chiusura da [Chiusure](url:cassa:chiusure_lista). Si annulla solo l'ultima chiusura di ogni cassa.
2. Premi «Annulla la chiusura». La differenza registrata sparisce e i movimenti tornano modificabili.
3. Correggi i movimenti e chiudi di nuovo la cassa.

### Incassare una fattura in contanti {permesso: fatturazione.change_scadenza}

1. Nella fattura emessa registra l'incasso con «Metodo» «Contanti», come spiega la
   [guida della Fatturazione](guida:fatturazione#registrare-un-incasso).
2. Il movimento entra da solo nella cassa «Predefinita», con la causale «Incasso», la fattura nella descrizione e il
   cliente in «Da o per chi». Se la cassa è già chiusa a quel giorno, prende il giorno dopo l'ultima chiusura.
3. Questo movimento non si modifica e non si cancella dalla cassa. Se annulli l'incasso nella fattura, il movimento
   sparisce; se la cassa era già chiusa, resta, perché quei soldi c'erano.

Senza una cassa predefinita e attiva, gli incassi in contanti restano solo nella fattura. Gli abbuoni non entrano in
cassa.

#### Rimborsare una nota spese in contanti {app: spese}

Quando rimborsi una nota spese approvata, in [Note spese](url:spese:note_lista) puoi scegliere di pagarla dalla
cassa, per esempio «Dalla Piccola cassa»: l'uscita si registra qui come «Rimborso spese», con la nota nella
descrizione e il dipendente in «Da o per chi». Questo movimento non si modifica e non si elimina dalla cassa.

## Chiedilo ad Ada {app: ai}

Ada legge le casse, i movimenti di cassa e le chiusure che puoi vedere, e il saldo di oggi di ogni cassa attiva, lo
stesso della scheda. Non chiude la cassa e non annulla le chiusure: quelle si fanno dalle loro pagine.

> **Esempio.** «Quanto c'è in cassa?» · «Quanto abbiamo speso in contanti questo mese?» · «Quali chiusure di cassa
> hanno avuto una differenza?» · «Quali movimenti della piccola cassa non sono ancora chiusi?» · «Quanti rimborsi
> spese abbiamo pagato in contanti quest'anno?»

### Farle registrare un movimento {funzione: ai.scritture} {permesso: cassa.add_movimentocassa}

Puoi chiederle anche di registrare un movimento, per esempio «Registra una spesa di 12,50 € per i francobolli nella
piccola cassa»: Ada prepara il movimento e lo salva solo quando confermi.

## Per chi amministra {permesso: cassa.add_cassa}

1. In [Casse](url:cassa:casse_lista) premi «Nuovo».
2. Scrivi il «Nome», per esempio Piccola cassa ufficio, e scegli il «Responsabile».
3. In «Saldo iniziale» scrivi i contanti presenti il giorno in cui cominci, e quel giorno in «In uso dal»: prima di
   quella data non si registrano movimenti. Dopo la prima chiusura questi due campi non si cambiano più.
4. Spunta «Predefinita» sulla cassa in cui devono entrare da soli gli incassi delle fatture in contanti. Ce n'è una
   sola per azienda: sceglierne una toglie la spunta alle altre.
5. Premi «Salva».

Per non usare più una cassa togli la spunta da «Attiva»: non si sceglie più nei movimenti nuovi e non riceve più gli
incassi in contanti. Oltre alle chiusure di cassa vale il periodo chiuso dell'azienda: i movimenti con una data nel
periodo chiuso non si creano, non si spostano e non si cancellano.
