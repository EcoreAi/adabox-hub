Il Magazzino tiene il conto della merce: quanta ce n'è, dove si trova, che cosa entra e che cosa esce. Riceve la merce
degli ordini ai fornitori, prepara e spedisce con il DDT quella degli ordini dei clienti e ti avvisa quando un prodotto
sta finendo. Qui fai anche inventari, resi dei clienti, controlli qualità e giri di consegna con il tuo furgone.

> **Esempio.** Confermi un ordine di vendita di 10 sedie: nel Magazzino nasce la consegna «Da spedire». Prepari la
> merce, premi «Spedisci (emetti DDT)»: le sedie escono dalla giacenza e la consegna prende il numero DDT/2026/0001.

## Le pagine

- [Giacenze](url:magazzino:giacenze): per ogni bene attivo la quantità in ogni magazzino e il «Totale», poi
  «Impegnato», «In arrivo», «Previsto» e «Scorta minima», con «sotto scorta» in rosso. Con una data passata in «al» e
  «Filtra» vedi le quantità di quel giorno. Premi un prodotto per i suoi movimenti; «Rettifica» corregge una giacenza.
- [Per ubicazione](url:magazzino:per_ubicazione): la merce scaffale per scaffale in un magazzino. «Sposta» apre il
  trasferimento già compilato.
- [Trasferisci](url:magazzino:trasferisci): sposta merce tra magazzini o tra ubicazioni; il costo non cambia.
- [Lettura codici](url:magazzino:lettura): per lavorare dal telefono o con un lettore di codici a barre: «Sposta
  merce», una conta («Conta …»), un ricevimento («Ricevi da …») o una consegna («Prepara per …»). Il codice di una
  confezione vale tutti i suoi pezzi; «Fotocamera» legge i codici con il telefono, se il browser lo permette.
- [Inventari](url:magazzino:inventari_lista): le conte della merce, «In conta», «Approvato» o «Annullato». Quelle con
  «Conta ciclica» le prepara AdaBox ogni settimana, se chi amministra l'ha accesa.
- [Consegne](url:magazzino:consegne_lista): la merce che esce, con il DDT: «Da spedire», «Pronta», «Spedita» o
  «Annullata». Con le Vendite nascono alla conferma dell'ordine (solo i beni, non le righe che spedisce il fornitore);
  le altre le crei con «Nuovo». La vista «Kanban» le mette in colonne, una per stato.
- [Ricevimenti](url:magazzino:ricevimenti_lista): la merce che arriva: «Da ricevere», «Ricevuto» o «Annullato». Con
  gli Acquisti nascono quando confermi l'ordine al fornitore.
- [Viaggi](url:magazzino:viaggi_lista): i giri di consegna con il tuo mezzo, con le «Tappe» in ordine. «Parti
  (spedisci le consegne)» spedisce quelle ancora aperte e il viaggio va «In corso»; poi per ogni tappa premi
  «Consegnata» o «Non consegnata». Con «Non consegnata» la merce rientra in magazzino, la consegna si storna (il suo
  DDT resta, «Annullata», e non si fattura) e ne nasce una uguale «Da spedire», da caricare in un altro viaggio: la
  trovi con il link «da rifare» nella tappa. Con tutti gli esiti il viaggio è «Concluso». «Foglio di viaggio» va
  all'autista.
- [Imballi](url:magazzino:imballi_lista): scatole e bancali, con misure e «Tara (kg)», per i «Colli» delle consegne.
- [Resi](url:magazzino:resi_lista): i resi dei clienti, da «Richiesto» ad «Autorizzato», «Merce rientrata» e «Chiuso».
- [Controlli qualità](url:magazzino:controlli_lista): i controlli «Da fare», «Superato» o «Respinto»; nascono da soli.
- [Non conformità](url:magazzino:non-conformita_lista): la merce respinta al controllo del ricevimento, per fornitore.
  Nella scheda decidi che cosa farne: «Rendi al fornitore», «Scarta» o «Accetta comunque» (vedi «Controllare la
  qualità della merce»). Se l'hai risolta in un altro modo, per esempio con una nota di credito, con «Modifica» scrivi
  «Come si è chiusa» e metti «Stato» a «Chiusa».
- [Punti di controllo](url:magazzino:punti-controllo_lista): che cosa controllare, su quali prodotti e quando.
- [Movimenti](url:magazzino:movimenti_lista): ogni «Carico», «Scarico», «Rettifica» e «Trasferimento», con costo
  unitario e valore. Non si modificano né si eliminano: un errore si corregge con una rettifica o con «Storna».
- [Valore di magazzino](url:magazzino:valore): quantità, costo e valore di ogni bene a una data («Alla data», «Mostra»).
  Un avviso segnala le giacenze negative, che falsano il valore. «Ricalcola i costi» riallinea i costi dopo un cambio
  di metodo o un movimento con data passata. Nessuna scrittura contabile: il CSV è per lo studio.
- [Costi accessori](url:magazzino:accessori_lista): trasporti e dazi da aggiungere al costo della merce. Scegli i
  «Ricevimenti» già ricevuti, l'«Importo (€)» e la «Ripartizione» (per valore, quantità o peso), guarda
  l'«Anteprima della ripartizione» e premi «Applica al costo della merce»: i costi si ricalcolano, anche delle uscite
  già fatte. «Annulla la ripartizione» torna indietro.
- [Anzianità](url:magazzino:anzianita): da quanto è ferma la merce. La giacenza di oggi si attribuisce agli ultimi
  carichi, in fasce da «Fino a 30 giorni» a «Oltre un anno», con il valore di ogni fascia.
- [Magazzini](url:magazzino:magazzini_lista): i magazzini dell'azienda, con quello predefinito.
- [Scorte per magazzino](url:magazzino:scorte_lista): per un bene in un magazzino preciso, sotto quale quantità
  riordinarlo («Riordina sotto») e fino a quanto («Riporta a»).
- [Ubicazioni](url:magazzino:ubicazioni_lista): zone, scaffali e celle, una dentro l'altra. Nella scheda, «Merce in …»
  mostra che cosa contiene e «Sposta da qui» la sposta.
- [Lotti e seriali](url:magazzino:lotti_lista): lotti e numeri di serie, con «Scadenza» e «Giacenza». Nascono quando
  ricevi la merce; la scadenza la scrivi tu nella scheda del lotto, dove «Tracciabilità» dice da quale fornitore è
  arrivato e a quali clienti è andato.

Nella scheda di un bene, «Costo di magazzino» mostra giacenza, costo e valore. Negli ordini di vendita e ai fornitori,
le sezioni «Consegne» e «Ricevimenti» portano ai documenti di magazzino.

## Come si fa

### Ricevere la merce {permesso: magazzino.change_ricevimento}

1. Apri il ricevimento «Da ricevere» da [Ricevimenti](url:magazzino:ricevimenti_lista), o premi «Nuovo».
2. Premi «Modifica», scrivi il «DDT del fornitore» e correggi in «Merce» le quantità arrivate davvero. «Costo unitario
   (€)» vuoto vuol dire il prezzo dell'ordine, al netto dello sconto; «Metti in» vuoto, l'ubicazione predefinita.
3. Per i beni tracciati scrivi in «Lotti o seriali» quali arrivano: lotto e quantità, o un numero di serie per riga.
4. Premi «Salva», poi «Ricevi la merce»: la merce entra in giacenza (o in quarantena, se va controllata).

> **Esempio.** Arrivano 8 scatole di vernice da due lotti: in «Lotti o seriali» scrivi `L24A:5, L24B:3`. I lotti
> devono sommare alla quantità della riga.

Con «Leggi i codici» leggi i pezzi uno per uno e premi «Salva e ricevi»; se è arrivata solo una parte, scegli «Il resto
va in un nuovo documento, da evadere dopo». Un ricevimento sbagliato si annulla con «Storna». Per l'ordine al
fornitore vedi la [guida degli Acquisti](guida:acquisti#ricevere-la-merce).

### Preparare e spedire una consegna {permesso: magazzino.change_consegna}

1. Apri la consegna «Da spedire» da [Consegne](url:magazzino:consegne_lista). Con «Modifica» controlli
   «Destinatario», «Luogo di destinazione» (vuoto: la sede del destinatario), «Causale del trasporto» e «Vettore».
2. Premi «Prelievo e colli»: la merce è in ordine di ubicazione, il giro da fare, con i lotti suggeriti. «Stampa la
   lista» la stampa.
3. In «Prelevati» scrivi ciò che hai preso e in «Collo» dove l'hai messo. Se ne hai preso meno, scegli se «la consegna
   parte con quelli» o se «il resto va in una nuova consegna».
4. Premi «Conferma: merce pronta»: la consegna è «Pronta» e i colli del DDT sono quanti numeri di collo hai usato.
5. Premi «Spedisci (emetti DDT)»: la merce esce e la consegna prende il numero. «DDT» apre il PDF da far firmare.

Senza «Preleva da» la merce esce da dove ce n'è di più; senza lotti escono quelli che scadono prima, mai quelli
scaduti. I numeri di serie vanno scritti. Se le giacenze negative non sono consentite, senza merce non si spedisce.
«Storna» annulla una consegna spedita, ma non se il DDT è in una fattura: prima serve la nota di credito.

#### Fatturare più consegne insieme {app: fatturazione} {permesso: fatturazione.add_fattura}

Nell'elenco delle consegne seleziona quelle «Spedita» dello stesso cliente e premi «Crea fattura differita»: i passi
sono nella [guida della Fatturazione](guida:fatturazione#da-piu-consegne-spedite).

### Spostare la merce {permesso: magazzino.add_movimento}

1. Apri [Trasferisci](url:magazzino:trasferisci) o premi «Sposta» in [Per ubicazione](url:magazzino:per_ubicazione).
2. Scegli il «Prodotto» e scrivi la «Quantità»; per un bene tracciato anche il «Lotto o seriale».
3. In «Da» e «A» scegli magazzino o ubicazione di partenza e d'arrivo. La «Causale» è facoltativa.
4. Premi «Trasferisci»: nascono un'uscita e un'entrata di tipo «Trasferimento».

### Fare l'inventario {permesso: magazzino.change_inventario}

1. In [Inventari](url:magazzino:inventari_lista) chi può crearli preme «Nuovo», sceglie «Magazzino» e «Data» e, se
   serve, «Solo l'ubicazione» o «Solo la categoria». Con «Salva» prende il numero (per esempio INV/2026/001) e
   fotografa la giacenza di ogni bene: il «Teorico».
2. Premi «Conta» e scrivi il «Contato», lasciando vuoto ciò che non hai contato. Il teorico non si vede, per non farsi
   influenzare («Mostra il teorico» lo mostra). «Salva il contato» salva, e puoi riprendere dopo.
3. Oppure usa «Conta con il lettore» (i pezzi letti si sommano al contato) o «Importa il contato da un CSV», con codice
   o codice a barre e quantità (sostituisce il contato di quei prodotti). Un prodotto con più lotti si conta per lotto.
4. Chi crea gli inventari (il livello «Responsabile») preme «Approva e rettifica»: ogni riga contata diversa dalla
   giacenza diventa una rettifica. Le non contate restano come sono, a meno di spuntare «Ciò che non ho contato non
   c'è (va a zero)».

> **Esempio.** All'inizio le viti M6 sono 50. Durante la conta ne spediscono 5 e tu ne conti 44: la rettifica è −1,
> perché il contato si confronta con la giacenza al momento dell'approvazione, non con il teorico.

Dopo l'approvazione la pagina mostra le «Differenze» e il loro valore. «Annulla» chiude l'inventario senza rettifiche.

### Correggere una giacenza {permesso: magazzino.add_movimento}

1. In [Giacenze](url:magazzino:giacenze) premi «Rettifica» (o «Nuovo» in [Movimenti](url:magazzino:movimenti_lista)).
2. Scegli «Prodotto» e «Magazzino»; «Ubicazione» e «Lotto o seriale» se servono.
3. In «Quantità» scrivi quanto entra (positiva) o esce (negativa). «Costo unitario (€)» vale solo per ciò che entra:
   vuoto vuol dire il costo attuale. Scrivi la «Causale» e premi «Salva».

> **Esempio.** Due cartoni si sono rotti: «Quantità» −2, «Causale» «Rotti in magazzino».

### Tenere d'occhio le scorte {permesso: magazzino.view_movimento}

1. Apri [Giacenze](url:magazzino:giacenze) e spunta «Solo sotto scorta».
2. Guarda il «Previsto»: giacenza più «In arrivo» meno «Impegnato». «Impegnato» sono le consegne «Da spedire» e
   «Pronta»; «In arrivo» i ricevimenti «Da ricevere» e, con gli Acquisti, gli ordini ai fornitori in «Richiesta
   inviata». Una «Richiesta» non ancora inviata o un ordine «Da approvare» non contano: la merce non è ordinata.
3. Un bene è sotto scorta se il previsto è sotto la «Scorta minima» della sua scheda o, in un magazzino, sotto il
   «Riordina sotto» di [Scorte per magazzino](url:magazzino:scorte_lista): allora l'etichetta dice quale magazzino.

> **Esempio.** Giacenza 40 sedie, una consegna aperta da 25 e un ricevimento da ricevere di 10: «Impegnato» 25,
> «In arrivo» 10, «Previsto» 40 + 10 − 25 = 25. Con «Scorta minima» 30 la sedia è sotto scorta: ne mancano 5.

I prodotti sotto scorta sono anche nella [Dashboard](url:core:dashboard). Per ordinarli c'è
[Da riordinare](url:acquisti:riordino): vedi la [guida degli Acquisti](guida:acquisti#riordinare-cio-che-sta-finendo).

### Gestire un reso del cliente {permesso: magazzino.change_reso}

1. Nella consegna «Spedita» premi «Crea un reso»: nasce il reso «Richiesto» con le righe del DDT. Oppure premi
   «Nuovo» in [Resi](url:magazzino:resi_lista).
2. Con «Modifica» lascia la merce che torna, scegli il «Motivo» e scrivi la «Descrizione del problema».
3. Premi «Autorizza» (o «Rifiuta»).
4. Quando la merce arriva, con «Modifica» scegli l'«Esito» di ogni riga, «Rimessa a magazzino» o «Scartata», e per i
   beni tracciati i «Lotti o seriali». Premi «Salva».
5. Premi «Merce rientrata»: le righe rimesse a magazzino tornano in giacenza, al costo di magazzino; le scartate no.

#### La nota di credito {app: fatturazione} {permesso: fatturazione.add_fattura}

Dopo «Merce rientrata» premi «Nota di credito»: nasce in bozza con le sole righe rese, al prezzo e all'IVA della
fattura, e il reso diventa «Chiuso». La fattura è quella che cita il DDT o, se manca, quella dell'ordine; se AdaBox non
la trova, la nota di credito va fatta a mano dalla fattura.

### Controllare la qualità della merce {permesso: magazzino.change_controlloqualita}

1. Quando ricevi un bene con un punto di controllo «Al ricevimento», la merce va nell'ubicazione «QUARANTENA» e nasce il
   controllo «Da fare». La merce in quarantena non esce con le consegne: solo con il reso al fornitore.
2. Apri il controllo da [Controlli qualità](url:magazzino:controlli_lista) e controlla la merce.
3. Se va bene premi «Superato»: superati tutti i controlli del prodotto, la merce passa nell'ubicazione predefinita.
4. Se no, con «Modifica» scrivi nelle «Note» che cosa non va, premi «Salva» e poi «Respinto»: la merce resta in
   quarantena e nasce una [non conformità](url:magazzino:non-conformita_lista) verso il fornitore.
5. Nella scheda della non conformità decidi che cosa fare della merce respinta. Ogni scelta chiude la non conformità
   e scrive «Come si è chiusa»:
   - «Rendi al fornitore» apre il documento di reso, che preleva la merce dalla quarantena (anche il lotto giusto) e
     non tocca quella buona: controllalo e premi «Spedisci (emetti DDT)». Se la merce viene da un ordine d'acquisto,
     il reso compare nel riscontro dell'ordine.
   - «Scarta» la scarica dalla quarantena.
   - «Accetta comunque» la passa nell'ubicazione predefinita, come un controllo superato.

I controlli «Prima della spedizione» nascono quando la consegna diventa «Pronta» o la spedisci: finché non sono
superati, la consegna non parte. Se ne respingi uno, sistema la merce e nella scheda del controllo premi «Rifai il
controllo»: ne nasce uno nuovo da fare, e quello respinto resta nell'elenco.

## Chiedilo ad Ada {app: ai}

Ada legge ciò che del Magazzino puoi vedere: movimenti, consegne, ricevimenti, inventari, lotti con le scadenze,
ubicazioni, resi, controlli qualità, non conformità, costi accessori e viaggi. Conosce i «Prodotti sotto scorta»,
calcolati come nelle giacenze, con quanto manca per ognuno. Può proporti di premere un pulsante, come «Ricevi la merce»
o «Spedisci (emetti DDT)»: lo fa solo se premi «Conferma». Prelievo, lettura dei codici e conta restano a te.

> **Esempio.** «Quali prodotti sono sotto scorta?» · «Quali consegne sono ancora da spedire?» · «Quali lotti scadono
> entro marzo?» · «Quanti pezzi della sedia Oslo sono usciti quest'anno?» · «Ci sono controlli qualità da fare?»

## Per chi amministra {permesso: magazzino.change_magazzino}

### Magazzini e ubicazioni

1. All'installazione c'è il «Magazzino principale». Per aggiungerne altri, in [Magazzini](url:magazzino:magazzini_lista)
   premi «Nuovo». Consegne e ricevimenti degli ordini e la conta ciclica vanno nel magazzino con «Predefinito».
2. In [Ubicazioni](url:magazzino:ubicazioni_lista) premi «Nuovo»: scegli il «Magazzino», scrivi «Codice» e
   «Descrizione» e, in «Dentro a», l'ubicazione che la contiene.
3. Spunta «Predefinita» dove va la merce che entra senza ubicazione; togli «Attiva» a quelle che non usi più.

> **Esempio.** Zona «A», dentro lo scaffale «A-01», dentro il ripiano «A-01-3», «Scaffale 1, ripiano 3».

L'ubicazione «QUARANTENA» la crea AdaBox al primo ricevimento di un bene da controllare.

### Scorte, lotti e metodo di costo

La «Scorta minima» si scrive nella scheda del bene e vale sul totale dei magazzini. Per un magazzino preciso (un
negozio, un furgone) usa [Scorte per magazzino](url:magazzino:scorte_lista): «Riordina sotto» è la soglia, «Riporta a»
la quantità a cui il riordino degli Acquisti la riporta. Nella scheda del bene, in «Costo di magazzino», scegli il
«Metodo di costo» del solo bene e il «Tracciamento» («Nessuno», «Per lotto» o «Per numero di serie»), ognuno con il suo
«Salva». Per tracciare un bene che ha già merce senza lotto, azzerala con una rettifica e ricaricala con i lotti.

### Controlli qualità e imballi {permesso: magazzino.change_puntocontrollo}

In [Punti di controllo](url:magazzino:punti-controllo_lista) premi «Nuovo»: «Nome», «Quando» («Al ricevimento» o
«Prima della spedizione»), un «Prodotto» o una «Categoria» (vuoti entrambi: tutti i beni) e «Come si controlla». Le
scatole e i bancali si aggiungono in [Imballi](url:magazzino:imballi_lista).

### Impostazioni {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Magazzino». Valgono per l'azienda in cui lavori:

- **Consenti giacenze negative**: se è spento, non si spedisce, non si sposta e non si storna un ricevimento senza la
  merce che serve. Di partenza è acceso.
- **Metodo di costo del magazzino**: «Costo medio ponderato» (di partenza), «FIFO (primo entrato, primo uscito)» o
  «Costo standard del prodotto». Dopo un cambio premi «Ricalcola i costi» in
  [Valore di magazzino](url:magazzino:valore).
- **Conta ciclica: quanti prodotti contare ogni settimana**: ogni settimana, alle 6, nasce un inventario dei beni
  contati da più tempo nel magazzino predefinito, se il precedente non è più in conta. 0 (di partenza) la spegne.

### Numerazioni {permesso: core.change_parametro} {permesso: core.change_sequenza}

I DDT prendono il numero da «magazzino.ddt» (DDT/2026/0001), gli inventari da «magazzino.inventario» (INV/2026/001) e
i resi da «magazzino.reso» (RES/2026/0001), da capo ogni anno. Le cambi da «Impostazioni», poi «Numerazioni».
Abbassare il numero può creare doppioni.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli». «Sola lettura» vede giacenze, documenti e report. «Lavoro» riceve, spedisce,
sposta e rettifica la merce, conta gli inventari, gestisce resi e lotti. Solo «Responsabile» crea e approva gli
inventari, sceglie tracciamento e metodo di costo dei prodotti, ricalcola i costi e gestisce viaggi, controlli qualità,
non conformità, costi accessori, scorte per magazzino, magazzini, ubicazioni, punti di controllo e imballi.
All'installazione tutte le persone attive ricevono il livello «Lavoro».
