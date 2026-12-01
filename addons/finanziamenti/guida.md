Finanziamenti tiene i mutui e i finanziamenti dell'azienda con il loro piano delle rate: quanto pagare e quando, quanta
parte della rata è capitale e quanta interessi, quanto debito resta. Qui segni le rate pagate, anche abbinandole al
movimento della banca, e chiudi un finanziamento in anticipo.

> **Esempio.** Un mutuo di 120.000 € al 4% in 10 anni, con rate mensili, ha 120 rate. Con l'ammortamento «Francese
> (rata costante)» ogni rata è di 1.214,94 €: la prima ha 400 € di interessi e 814,94 € di capitale, poi gli interessi
> calano e il capitale cresce. Con «Italiano (quota capitale costante)» il capitale è di 1.000 € ogni mese e la rata
> scende: la prima è di 1.400 €.

## Le pagine

- [Finanziamenti](url:finanziamenti:finanziamenti_lista): mutui e finanziamenti con «Tipo» («Mutuo», «Finanziamento
  bancario», «Finanziamento soci» o «Altro»), ente finanziatore, capitale, tasso, durata e stato: «In corso» o
  «Estinto». In fondo alla lista c'è il totale del capitale. Nella scheda, il «Piano delle rate» dice in testa il
  debito residuo, quante rate sono pagate, gli interessi ancora da pagare e le rate scadute; sotto, per ogni rata,
  scadenza, capitale, interessi, spese, rata e residuo, con «Paga» accanto a quelle da pagare.
- [Rate](url:finanziamenti:rate_lista): le rate di tutti i finanziamenti in ordine di scadenza, con quota capitale,
  quota interessi, importo, «Debito residuo dopo la rata» e «Pagata». In fondo i totali. Con le viste «Calendario»,
  «Grafico» (importo o interessi per mese, per anno o per finanziamento) e «Pivot» vedi quanto pesano le rate nel
  tempo. Le rate non si creano a mano: nascono dal piano.

Con l'app Riepilogo, in [Il mio riepilogo](url:riepilogo:pagina), nella sezione «Da fare», trovi le rate da pagare entro
7 giorni, comprese quelle già scadute.

## Come si fa

### Inserire un mutuo o un finanziamento {permesso: finanziamenti.add_finanziamento}

1. In [Finanziamenti](url:finanziamenti:finanziamenti_lista) premi «Nuovo».
2. In «Finanziamento» scrivi il «Nome» (per esempio «Mutuo capannone») e scegli il «Tipo». Indica l'«Ente
   finanziatore» (un contatto, per esempio la banca), il «Numero di contratto», il «Capitale», il «Tasso annuo (%)»,
   la data in «Erogato il» e, se vuoi, il «Responsabile».
3. In «Piano» scrivi la «Durata (mesi)» e scegli ogni quanto si pagano le «Rate»: «Mensile», «Trimestrale»,
   «Semestrale» o «Annuale». Poi l'«Ammortamento», le eventuali «Rate di preammortamento», la data della «Prima rata»,
   le «Spese per rata» e il «Conto di addebito (IBAN)».
4. Premi «Salva»: AdaBox calcola il piano e lo mostra nella scheda, nel «Piano delle rate».

La durata deve essere un multiplo delle rate (per esempio 36 mesi a rate trimestrali fanno 12 rate), la prima rata non
viene prima dell'erogazione e il preammortamento lascia almeno una rata in cui si restituisce il capitale.

Come nasce il piano: le scadenze partono dalla prima rata e seguono ogni mese, trimestre, semestre o anno, nello stesso
giorno (o l'ultimo del mese, se il mese è più corto). Gli interessi di ogni rata sono il debito residuo per il tasso
annuo diviso per le rate dell'anno; le spese per rata si aggiungono a ogni rata e l'ultima rata chiude il debito al
centesimo.

> **Esempio.** Con 6 «Rate di preammortamento» su 120 rate mensili, le prime 6 sono di soli interessi e il capitale si
> restituisce nelle altre 114.

### Pagare una rata {permesso: finanziamenti.change_ratafinanziamento}

1. Nella scheda del finanziamento, nel «Piano delle rate», premi «Paga» accanto alla rata. Puoi anche aprire la rata
   da [Rate](url:finanziamenti:rate_lista) e premere «Paga».
2. Controlla «Pagata il», il giorno in cui la rata è partita: se non ci sono movimenti della banca da scegliere,
   propone oggi.
3. Premi «Segna pagata». Nel piano la rata risulta «Pagata il …», il debito residuo scende della sua quota capitale e
   tra i messaggi del finanziamento resta una nota.
4. Quando è pagata l'ultima rata, il finanziamento diventa «Estinto».

Le rate si pagano in ordine: se una rata prima è ancora da pagare, AdaBox te lo dice.

Se la banca sposta una scadenza, apri la rata, premi «Modifica» e cambia la «Scadenza»: è l'unico dato della rata che
si cambia a mano.

#### Con il movimento della banca {app: banca} {permesso: banca.add_abbinamento}

1. Premi «Paga» sulla rata. In «Movimento bancario che la paga» trovi le uscite dei conti, entro 45 giorni dalla
   scadenza, che possono coprire la rata: prima quelle dell'importo esatto e più vicine alla data. Se la prima ha
   l'importo esatto, è già scelta.
2. Scegli il movimento, oppure «Nessuno» se la rata è stata pagata in un altro modo.
3. Lascia vuoto «Pagata il» per usare la data del movimento e premi «Segna pagata». In Banca il movimento risulta
   abbinato alla rata (in parte, se è più grande della rata).

### Annullare un pagamento {permesso: finanziamenti.change_ratafinanziamento}

1. Apri la rata da [Rate](url:finanziamenti:rate_lista).
2. Premi «Annulla il pagamento»: la rata torna da pagare. Se era abbinata a un movimento della banca, l'abbinamento si
   toglie; se il finanziamento era «Estinto», torna «In corso». Si riapre dall'ultima rata pagata.

Se la rata è abbinata a un movimento della banca, per annullare il pagamento serve anche il permesso di abbinare i
movimenti in Banca. Se invece togli l'abbinamento dalla Banca, la rata resta pagata: per riaprirla usa «Annulla il
pagamento».

### Cambiare le condizioni del finanziamento {permesso: finanziamenti.change_finanziamento}

1. Apri il finanziamento e premi «Modifica».
2. Cambia ciò che serve, per esempio il «Tasso annuo (%)» dopo una rinegoziazione, e premi «Salva».
3. Se hai cambiato capitale, tasso, durata, rate, ammortamento, prima rata, preammortamento o spese per rata, le rate
   non pagate si ricalcolano dal debito residuo. Quelle già pagate restano come sono. Un finanziamento «Estinto» non
   si ricalcola.

I cambi di capitale, tasso, durata e prima rata restano tra i messaggi della scheda. «Ricalcola il piano» rifà le rate
non pagate senza cambiare le condizioni e ti dice quante sono. Attenzione: rimette anche le scadenze spostate a mano
con «Modifica».

### Estinguere un finanziamento in anticipo {permesso: finanziamenti.change_finanziamento}

1. Apri il finanziamento e premi «Estinzione anticipata»: la pagina mostra il debito residuo e il tasso.
2. Scegli la «Data dell'estinzione» (di partenza oggi, non prima dell'ultima rata pagata) e scrivi la «Penale (€)»
   chiesta dalla banca, anche zero.
3. Premi «Crea la rata di estinzione». Le rate non pagate si tolgono e ne resta una sola, alla data scelta: il debito
   residuo come capitale, gli interessi maturati dalla scadenza dell'ultima rata pagata (o dall'erogazione) e la
   penale tra le spese.
4. Quando la banca addebita l'importo, premi «Paga» su quella rata: il finanziamento diventa «Estinto».

Gli interessi sono il debito residuo per il tasso annuo, per i giorni passati diviso 365. Finché non paghi la rata di
estinzione il finanziamento resta «In corso» e il piano non si ricalcola: «Ricalcola il piano» non c'è, e se cambi le
condizioni si salvano ma le rate restano. Per cambiare data o penale premi di nuovo «Estinzione anticipata». Se
l'estinzione non si fa più, premi «Annulla l'estinzione»: la rata di estinzione si toglie e torna il piano normale.

> **Esempio.** Debito residuo 50.000 €, tasso 4%, 30 giorni dall'ultima rata pagata, penale 500 €: gli interessi sono
> 164,38 € e la rata di estinzione è di 50.664,38 €.

## Chiedilo ad Ada {app: ai}

Ada legge i finanziamenti e le loro rate: scadenze, quote di capitale e di interessi, debito residuo dopo ogni rata e se
sono pagate. Non segna le rate pagate e non fa l'estinzione anticipata: quelle le fai tu dalla pagina.

> **Esempio.** «Quali rate scadono questo mese?» · «Quanti interessi paghiamo quest'anno sui finanziamenti?» · «Qual è
> il debito residuo del mutuo capannone?» · «Ci sono rate scadute e non pagate?»

## Per chi amministra {permesso: auth.change_user}

Finanziamenti non ha impostazioni. In «Utenti e ruoli» l'app ha due ruoli:

- **Finanziamenti / Utente**: vede finanziamenti e rate, segna pagate le rate, ne annulla il pagamento e ne sposta la
  scadenza.
- **Finanziamenti / Responsabile**: in più inserisce e cambia i finanziamenti, ricalcola il piano e fa l'estinzione
  anticipata.

Per scegliere il movimento della banca quando si paga una rata, serve anche poter abbinare i movimenti in Banca
(livello «Responsabile» della Banca).
