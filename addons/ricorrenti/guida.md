Con i Contratti ricorrenti tieni i canoni che fatturi a periodi uguali: manutenzioni, hosting, licenze, assistenza.
AdaBox prepara da solo la fattura di ogni periodo, rinnova i contratti alla scadenza, avvisa prima dell'ultimo giorno
utile per la disdetta e ti dice quanto entra ogni mese.

> **Esempio.** Manutenzione da 100 € al mese dal 01/01/2026, durata 12 mesi, rinnovo tacito e 60 giorni di preavviso:
> all'inizio di ogni mese nasce la fattura in bozza. Per disdirlo c'è tempo fino al 01/11/2026; se nessuno lo disdice,
> dal 01/01/2027 riparte per altri 12 mesi.

## Le pagine

- [Ricavi ricorrenti](url:ricorrenti:cruscotto): quanto fatturano i contratti in corso, senza IVA: «Al mese»,
  «All'anno», «Contratti in corso» e quelli «Da attivare». Sotto ci sono le «Fatture previste nei prossimi 12 mesi»,
  mese per mese, i contratti «In scadenza entro 90 giorni» con «Che cosa succede» («Si rinnova da solo», «Non si
  rinnova» o «Disdetto») e i dieci clienti che pesano di più al mese. «Nuovo contratto» ne apre uno nuovo.
- [Contratti](url:ricorrenti:canoni_lista): i contratti con numero, cliente, «Si fattura ogni», «Importo per periodo»,
  stato, prossimo periodo e scadenza. Gli stati sono «Da attivare», «Attivo», «Sospeso», «Disdetto, in corso fino al
  termine» e «Concluso». Nella scheda, sotto le righe, «A periodo», «Al mese» e «All'anno»; la sezione «Andamento»
  (dopo l'attivazione) mostra il «Prossimo periodo», quando si rinnova, scade o cessa, il giorno entro cui disdirlo e
  i «Periodi fatturati», ognuno con la sua fattura e il suo stato.
- [Adeguamento ISTAT](url:ricorrenti:adeguamento): i contratti in corso con «Adeguamento ISTAT», per aumentare i prezzi
  di più contratti insieme della stessa percentuale.

Un contratto in corso è «Attivo» o «Disdetto, in corso fino al termine»: solo questi si fatturano e contano nei ricavi.
Nella [Dashboard](url:core:dashboard) puoi aggiungere i numeri dei Contratti ricorrenti e il grafico delle fatture
previste. In [Il mio riepilogo](url:riepilogo:pagina) trovi i contratti da confermare o disdire entro 30 giorni e quelli
disdetti che cessano entro 30 giorni.

## Come si fa

### Creare un contratto {permesso: ricorrenti.add_canone}

1. In [Contratti](url:ricorrenti:canoni_lista) premi «Nuovo».
2. In «Contratto» scrivi il «Nome» (per esempio Manutenzione del sito) e scegli «Cliente», «Responsabile» (riceve
   l'avviso prima della scadenza) e «Pagamento».
3. In «Periodi» scegli «Inizio» e «Si fattura ogni»: «Mensile», «Bimestrale», «Trimestrale», «Semestrale» o «Annuale».
   Con «Fattura anticipata» la fattura nasce all'inizio di ogni periodo; senza, alla fine. «Prossimo periodo da
   fatturare, dal» lascialo vuoto: lo mette AdaBox all'attivazione.
4. In «Durata» scrivi «Durata (mesi)» (0 vuol dire senza scadenza; dev'essere un multiplo del periodo) e «Preavviso di
   disdetta (giorni)», poi spunta, se valgono, «Rinnovo tacito» e «Adeguamento ISTAT».
5. In «Fatture» decidi se «Emetti le fatture da solo» e, solo con questa, «Inviale al cliente per email». Senza, le
   fatture restano in bozza da controllare. Queste due spunte le cambia solo chi può emettere le fatture.
6. In «Righe» scegli un prodotto o scrivi una descrizione, poi quantità, «Prezzo per periodo (€)», sconto e IVA. Prezzo
   e IVA vuoti li prende dal prodotto; senza prodotto l'IVA vuota diventa il 22%. «Aggiungi riga» ne aggiunge
   un'altra.
7. Premi «Salva»: il contratto prende il numero (per esempio CT/2026/0001) ed è «Da attivare». Finché non lo attivi non
   parte nessuna fattura.

### Attivare il contratto {permesso: ricorrenti.change_canone} {permesso: fatturazione.add_fattura}

1. Apri il contratto «Da attivare» e premi «Attiva». Serve almeno una riga con un importo.
2. Il contratto diventa «Attivo» e si fattura dal periodo in corso, o dall'inizio se l'inizio è nel futuro.
3. I periodi già passati non si fatturano da soli. Per fatturarli premi «Modifica» e riporta «Prossimo periodo da
   fatturare, dal» al primo periodo che vuoi: deve essere l'inizio di un periodo del contratto.
4. Da qui «Inizio» e «Si fattura ogni» non cambiano più, perché contano i periodi già fatturati: per cambiarli serve un
   contratto nuovo.

> **Esempio.** Un contratto trimestrale dal 15/01/2026 attivato il 10/05/2026 si fattura dal periodo del 15/04/2026.
> Per fatturare anche il primo trimestre, riporta «Prossimo periodo da fatturare, dal» al 15/01/2026.

### Le fatture dei periodi

1. Ogni ora AdaBox guarda i contratti in corso. Quando arriva il giorno della fattura di un periodo (l'inizio, o la
   fine senza «Fattura anticipata»), la crea; se è rimasto fermo qualche giorno, recupera i periodi persi.
2. La fattura ha il cliente e il pagamento del contratto, il nome del contratto e il periodo nella causale («dal … al
   …») e il numero del contratto come riferimento. Per ogni periodo nasce una fattura sola.
3. Senza «Emetti le fatture da solo» la trovi in bozza in [Fatture](url:fatturazione:fatture_lista): controllala ed
   emettila. Con l'emissione automatica AdaBox la emette da solo; se non si può, resta in bozza e il motivo finisce tra
   i messaggi del contratto. Con «Inviale al cliente per email» parte anche l'email, se il cliente ha l'indirizzo.
4. Per fatturare subito, anche in anticipo, premi «Fattura ora il prossimo periodo» nella scheda del contratto: nasce
   la fattura in bozza e si apre. Al giro successivo quel periodo non si fattura di nuovo. Il pulsante c'è per chi può
   creare fatture.

Come si emette una bozza lo trovi nella
[guida della Fatturazione](guida:fatturazione#emettere-la-fattura-e-mandarla-al-cliente).

#### Rifare la fattura di un periodo {permesso: ricorrenti.change_canone} {permesso: fatturazione.add_fattura}

Se elimini una bozza nata da un contratto, AdaBox non la ricrea e lo scrive tra i messaggi del contratto, con la data
da cui ripartire. Nemmeno una fattura annullata, o stornata con una nota di credito, si rifà da sola.

1. Apri il contratto e premi «Modifica».
2. Riporta «Prossimo periodo da fatturare, dal» all'inizio del periodo da rifare (le date sono in «Andamento»).
3. Premi «Salva». Entro un'ora nasce la nuova fattura, oppure premi «Fattura ora il prossimo periodo». I periodi che
   hanno già una fattura valida si saltano.

### Sospendere, disdire o riprendere un contratto {permesso: ricorrenti.change_canone}

Per un contratto con scadenza il «Responsabile» riceve un'email 30 giorni prima del giorno entro cui disdirlo (i giorni
li decide chi amministra), una volta per ogni scadenza: è il momento di sentire il cliente.

1. «Sospendi» ferma le fatture di un contratto «Attivo». «Riprendi» lo riattiva dal periodo in corso: i periodi della
   sospensione non si fatturano (se servono, riporta indietro «Prossimo periodo da fatturare, dal»).
2. Quando il cliente disdice, premi «Registra la disdetta di oggi». Il contratto diventa «Disdetto, in corso fino al
   termine» e si fattura fino a «Cessa il».
3. Se la disdetta arriva entro il giorno indicato in «Disdetta entro il», il contratto cessa alla scadenza; dopo, se
   c'è il rinnovo tacito, cessa alla fine del termine successivo. Un contratto senza scadenza cessa alla fine del
   periodo in cui finisce il preavviso.
4. Dopo l'ultimo periodo il contratto diventa «Concluso» e non si modifica più. Se il cliente ci ripensa prima,
   «Revoca la disdetta» lo riporta «Attivo».

«Attiva», «Riprendi», «Revoca la disdetta» e «Fattura ora il prossimo periodo» fanno nascere fatture: li vede solo chi
può creare fatture, come il campo «Prossimo periodo da fatturare, dal». Chi lavora sui contratti senza la Fatturazione
li crea, li modifica, li sospende e registra le disdette.

Un contratto senza rinnovo tacito si conclude da solo alla scadenza.

> **Esempio.** Durata 12 mesi dal 01/01/2026, preavviso 60 giorni. Disdetto il 01/11/2026, cessa il 31/12/2026.
> Disdetto il 15/11/2026, il preavviso è passato: si fattura e cessa il 31/12/2027.

### Adeguare i prezzi all'ISTAT {permesso: ricorrenti.change_canone}

1. Nei contratti da adeguare spunta «Adeguamento ISTAT».
2. Apri [Adeguamento ISTAT](url:ricorrenti:adeguamento): per ogni contratto vedi l'importo «A periodo» e l'«Ultimo
   adeguamento». Quelli adeguati da meno di un anno hanno «Meno di un anno fa» e partono senza spunta.
3. Scrivi la «Percentuale», per esempio 1,5, e lascia la spunta in «Applica» sui contratti da adeguare.
4. Premi «Applica ai contratti scelti»: i prezzi delle righe cambiano di quella percentuale e valgono dalle prossime
   fatture. Nella scheda del contratto restano una nota e la riga «Adeguamenti».

AdaBox non scarica l'indice ISTAT: la percentuale la scrivi tu, come dice il contratto, da -100 a 100 (negativa se
l'indice è sceso, mai zero). Lo stesso contratto si adegua al massimo una volta al giorno.

> **Esempio.** Un canone da 100 € a periodo, con l'1,5%, diventa 101,50 € dalla fattura successiva.

## Chiedilo ad Ada {app: ai}

Ada legge i contratti ricorrenti che puoi vedere: cliente, stato, periodicità, importo per periodo, prossimo periodo,
scadenza, rinnovo tacito e adeguamento ISTAT. Se hai i permessi, può anche premere per te i pulsanti del contratto, come
«Sospendi» o «Registra la disdetta di oggi»: prima ti mostra che cosa farà e aspetta la tua conferma.

> **Esempio.** «Quali contratti scadono nei prossimi tre mesi?» · «Quanto fatturiamo ogni mese con i contratti
> attivi?» · «Quali contratti di Rossi Srl sono senza rinnovo tacito?» · «Quali contratti sono ancora da attivare?»

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Contratti ricorrenti»:

- **Avvisa della scadenza con quanti giorni di anticipo**: quanti giorni prima dell'ultimo giorno utile per la disdetta
  parte l'email al responsabile del contratto. Di partenza 30; vale per l'azienda in cui lavori.

Il testo dell'email è il modello «Avviso interno sul contratto in scadenza», in
[Modelli email](url:automazioni:modelli). Se il contratto non ha un responsabile con l'email, l'avviso non parte.

### Numerazione dei contratti {permesso: core.change_sequenza}

I contratti prendono il numero dalla numerazione «ricorrenti.contratto» (per esempio CT/2026/0001, da capo ogni anno).
La cambi dal menu con il tuo nome: «Impostazioni», poi «Numerazioni».
