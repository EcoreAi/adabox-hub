Le Vendite raccolgono i preventivi e gli ordini dei clienti: li prepari con listini, sconti e IVA, li mandi per email
e il cliente li può accettare online. Preventivo e ordine sono lo stesso documento: nasce come preventivo e, quando lo
confermi, diventa un ordine con un suo numero. Qui trovi anche le regole di sconto, i modelli di preventivo e le
provvigioni dei commerciali.

## Le pagine

- [Preventivi e ordini](url:vendite:ordini_lista): tutti i documenti, dal preventivo all'ordine, con cliente, data,
  stato, totale e commerciale. Da qui fai un nuovo preventivo; il filtro per stato separa i preventivi aperti dagli
  ordini confermati.
- [Pipeline](url:vendite:ordini_kanban): gli stessi documenti in colonne per stato («Preventivo», «Preventivo inviato»,
  «Ordine confermato», «Annullato»), con il valore di ogni colonna. Ogni scheda mostra cliente, totale, commerciale,
  fino a quando vale il preventivo e se il cliente l'ha accettato o rifiutato online. Le schede non si trascinano: lo
  stato cambia con i pulsanti del documento.
- [Grafico](url:vendite:ordini_grafico): il totale o il numero dei documenti per mese, commerciale, cliente o stato, a
  barre, a linee o a torta. Con i filtri guardi, per esempio, solo gli ordini confermati.
- [Regole di sconto](url:vendite:sconti_lista): gli sconti automatici sulle righe, per un cliente o per tutti, su un
  prodotto o una categoria, da una quantità minima e in un periodo. Quando valgono più regole, vince la più precisa.
- [Modelli di preventivo](url:vendite:modelli_lista): i preventivi che si ripetono, con righe (anche opzionali), testo
  per il cliente e giorni di validità già pronti.
- [Estratto provvigioni](url:vendite:estratto_provvigioni): per un periodo, il venduto, le provvigioni, la quota
  dell'obiettivo, la maggiorazione e il totale, con l'elenco dei movimenti. Vedi il tuo; chi gestisce le provvigioni
  sceglie il commerciale.
- [Provvigioni](url:vendite:provvigioni_lista): le provvigioni una per una, con commerciale, venduto, importo e stato
  («Maturata», «Liquidata», «Annullata»). Se non gestisci le provvigioni, vedi solo le tue.
- [Piani provvigionali](url:vendite:piani-provvigioni_lista): quanto prende ogni commerciale sul venduto: percentuale di
  base, percentuali per prodotto o categoria, quando matura e quanto in più a quota raggiunta.

## Come si fa

### Fare un preventivo

1. Apri [Preventivi e ordini](url:vendite:ordini_lista) e premi «Nuovo».
2. Nella sezione «Documento» scegli il **Cliente**. Se lasci vuoto **Commerciale**, il preventivo è tuo. Se il
   preventivo ha una scadenza, compila **Valido fino al**.
3. Il **Listino** lascialo vuoto per usare quello del cliente, se ne ha uno. **Indirizzo di consegna** vuoto vuol dire
   la sede del cliente o il suo indirizzo di consegna predefinito.
4. In «Righe» scegli il **Prodotto** e la **Quantità**. Lascia vuoto **Prezzo (€)** e a zero **Sconto %**: il prezzo
   arriva dal listino o dal prodotto, lo sconto dalle regole di sconto o dallo sconto generale del cliente. Per una
   riga senza prodotto basta la **Descrizione**.
5. Spunta **Opzionale** sulle righe che il cliente può scegliere: non contano nel totale finché non le sceglie. Con
   «Aggiungi riga» aggiungi altre righe, con [[icona icon-trash|Elimina la riga]] ne togli una.
6. Premi «Salva»: il preventivo prende il suo numero (per esempio PV/2026/0007) e lo stato «Preventivo». Nella scheda
   trovi imponibile, IVA e totale; [[icona icon-download|Stampa]] apre il PDF.

> **Esempio.** Un preventivo per Rossi Srl con due righe di consulenza e una riga «Opzionale» per la formazione: il
> cliente, quando lo accetta online, decide se aggiungerla.

#### Partire da un modello {permesso: vendite.change_ordinevendita}

1. Nella scheda del preventivo, alla voce «Parti da un modello:» (c'è se esistono modelli attivi), scegli il modello.
2. Premi «Aggiungi le sue righe»: le righe del modello si aggiungono a quelle che ci sono già. Il testo del modello va
   nelle note, se sono vuote, e la validità si calcola dai giorni del modello, se manca.
3. Controlla le righe e, se serve, premi «Modifica» per correggerle.

#### Partire da un'opportunità {app: crm}

1. Apri l'opportunità da [Opportunità](url:crm:opportunita_lista).
2. Nel riquadro «Preventivi e ordini» premi «Crea preventivo»: nasce un preventivo per il contatto dell'opportunità,
   collegato a lei.
3. Aggiungi le righe e premi «Salva». Quando confermi l'ordine, l'opportunità diventa vinta.

### Mandare il preventivo al cliente

1. Nella scheda del preventivo premi «Invia per email». Serve un cliente con l'indirizzo email e almeno una riga.
2. Il cliente riceve il preventivo in PDF e un link per accettarlo o rifiutarlo online; lo stato diventa «Preventivo
   inviato». In «Altre informazioni», **Inviato il** dice data e ora dell'ultimo invio: se lo mandi di nuovo, cambia.
3. Nel riquadro «Risposta del cliente» vedi com'è andata: «Accettato online», con il nome di chi ha accettato, oppure
   «Rifiutato online», con il motivo se l'ha scritto. Al commerciale del preventivo arriva anche un'email di avviso.
4. Se il cliente accetta, l'ordine si conferma da solo, con le righe opzionali che ha spuntato, e il cliente riceve il
   numero dell'ordine. Se però il fido del cliente blocca la conferma, l'accettazione resta registrata e l'ordine va
   confermato a mano.

> **Esempio.** Hai corretto un prezzo dopo l'invio? Il link già mandato non vale più: premi di nuovo «Invia per
> email». Lo stesso dopo un rifiuto, se vuoi che il cliente possa rispondere ancora.

### Confermare l'ordine

1. Apri il preventivo, nello stato «Preventivo» o «Preventivo inviato», e premi «Conferma l'ordine».
2. Lo stato diventa «Ordine confermato» e il documento prende il numero d'ordine (per esempio OV/2026/0004). Le righe
   opzionali che il cliente non ha scelto si tolgono.
3. Da qui l'ordine non si modifica più. Con «Invia per email» mandi al cliente la conferma d'ordine, con il PDF
   dell'ordine; con «Annulla» lo annulli.

Se con questo ordine il cliente supera il suo fido, la scheda mostra il riquadro «Fido». Con «Da valutare» la conferma
passa, con un avviso; con «Conferma bloccata» l'ordine non si conferma finché non si riduce quanto il cliente ha già
aperto o non si aumenta il fido nella sua scheda (campi **Fido** e **Blocca oltre il fido**).

Alla conferma, se l'azienda usa il Magazzino nasce la consegna dei beni (riquadro «Consegne»); con gli Acquisti, le
righe con **Spedisce il fornitore** diventano una richiesta al fornitore, che spedisce direttamente al cliente. Se il
commerciale ha un piano provvigionale che matura alla conferma, nasce anche la sua provvigione.

### Creare la fattura dell'ordine {app: fatturazione} {permesso: fatturazione.add_fattura}

1. Apri l'ordine confermato.
2. Nel riquadro «Fatture» premi «Crea la fattura».
3. Si apre la fattura in bozza con le righe e il pagamento dell'ordine: controllala e prosegui in
   [Fatture](url:fatturazione:fatture_lista).

Un ordine già fatturato non si fattura di nuovo: per rifare la fattura, va prima stornata con una nota di credito.

### Annullare o tornare al preventivo

1. Nella scheda premi «Annulla»: vale per un preventivo e per un ordine confermato. Lo stato diventa «Annullato».
2. Con un ordine confermato si annullano anche le consegne non ancora spedite, le fatture in bozza e le provvigioni non
   ancora liquidate. Se la merce è già spedita o c'è una fattura emessa, l'ordine non si annulla e il messaggio ti dice
   perché.
3. «Riporta in bozza» rimette un preventivo inviato o annullato nello stato «Preventivo», per correggerlo. Un documento
   che è stato confermato come ordine non torna in bozza.

### Dare a un cliente il suo listino e il suo sconto {app: contatti} {permesso: vendite.change_ordinevendita}

1. Apri il cliente da [Contatti](url:contatti:contatti_lista).
2. Nel riquadro «Listino e sconto» scegli il listino (o «Listino base (prezzi dei prodotti)») e scrivi lo sconto
   generale in percentuale.
3. Premi «Salva»: valgono per i prossimi ordini. Lo sconto generale vale sulle righe senza una regola di sconto più
   precisa.

## Chiedilo ad Ada {app: ai}

Ada legge preventivi, ordini, righe vendute e provvigioni, con gli stessi permessi che hai tu.

> **Esempio.** «Quanti preventivi aperti abbiamo e quanto valgono?» · «Quali preventivi inviati scadono entro fine
> mese?» · «Quanto abbiamo venduto per commerciale quest'anno?» · «Quali sono i prodotti più venduti negli ultimi tre
> mesi?»

## Per chi amministra {permesso: vendite.change_regolasconto}

Sconti, modelli e provvigioni si decidono da queste pagine.

### Le regole di sconto

1. Apri [Regole di sconto](url:vendite:sconti_lista) e premi «Nuovo».
2. Scrivi il **Nome** e lo **Sconto %**. Lascia vuoto **Cliente** per una regola che vale per tutti i clienti.
3. Scegli un **Prodotto** o una **Categoria** (vale se non c'è il prodotto). Con **Da quantità** lo sconto parte da
   quella quantità; **Dal** e **Al** limitano il periodo.
4. Premi «Salva». Togli la spunta da **Attiva** quando la regola non deve più valere.

Lo sconto si mette da solo sulle nuove righe con il prezzo dal listino; uno sconto scritto a mano resta. Vince la
regola più precisa: prima quella del cliente, poi quella del prodotto, poi quella della categoria, poi quella con la
quantità più alta. Senza regole vale lo sconto generale del cliente.

### I modelli di preventivo {permesso: vendite.change_modellopreventivo}

1. Apri [Modelli di preventivo](url:vendite:modelli_lista) e premi «Nuovo».
2. Scrivi il **Nome**, **Valido per giorni** e il **Testo per il cliente**, che va nelle note del preventivo.
3. In «Righe» metti prodotti o descrizioni con la quantità. Lascia vuoto **Prezzo (€)** per prenderlo dal listino;
   spunta **Opzionale** per le righe a scelta del cliente.
4. Premi «Salva». Nei preventivi compaiono solo i modelli con **Attivo**.

### I piani provvigionali {permesso: vendite.change_pianoprovvigioni}

1. Apri [Piani provvigionali](url:vendite:piani-provvigioni_lista) e premi «Nuovo».
2. Scegli il **Commerciale** (vuoto vuol dire tutti i commerciali senza un piano proprio) e la
   **Provvigione di base (%)**.
3. In **Matura** scegli «Alla conferma dell'ordine» oppure «All'incasso della fattura»: nel secondo caso la provvigione
   matura man mano che il cliente paga le fatture dell'ordine.
4. **In più a quota raggiunta (%)** sono i punti in più sul venduto del periodo, se il commerciale raggiunge il suo
   obiettivo di vendita nel CRM.
5. In «Percentuali per prodotto o categoria» metti le eccezioni: la percentuale del prodotto vince su quella della
   categoria, e questa su quella di base.
6. Premi «Salva». **Valido dal**, **Valido fino al** e **Attivo** decidono quando il piano vale.

### Liquidare le provvigioni {permesso: vendite.change_provvigione}

1. Apri [Estratto provvigioni](url:vendite:estratto_provvigioni).
2. Scegli il commerciale e il periodo (dal, al) e premi «Mostra».
3. Controlla i movimenti e premi «Segna liquidate (… €)»: le provvigioni maturate del periodo passano a «Liquidata»,
   con la data di oggi.
