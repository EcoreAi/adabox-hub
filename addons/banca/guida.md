Con Banca porti in AdaBox i movimenti dei conti correnti, caricando l'estratto conto o lasciandoli arrivare da soli
dalla banca, e li abbini alle fatture: un'entrata registra l'incasso della fattura emessa, un'uscita paga la fattura
del fornitore. Banca non fa registrazioni contabili: quelle restano al commercialista.

> **Esempio.** Arriva un bonifico di 1.220 € con la causale «SALDO FATTURA 12/2026». In «Da abbinare» AdaBox propone
> la fattura 12/2026 con i motivi «Numero 12/2026 nella causale» e «Stesso importo». Premi «Abbina»: l'incasso è
> registrato nella fattura, con la data del bonifico.

## Le pagine

- [Da abbinare](url:banca:riconcilia): i movimenti ancora da abbinare o abbinati in parte, dal più recente, ognuno con
  le fatture che più gli somigliano. In cima trovi «Movimenti aperti», «Entrate», «Uscite» e «Abbinamenti sicuri»; con
  più conti scegli quale guardare da «Tutti i conti». La pagina ne mostra 40 alla volta: abbinandoli compaiono gli
  altri.
- [Movimenti](url:banca:movimenti_lista): tutti i movimenti dei conti, con lo stato: «Da abbinare», «Abbinato in
  parte», «Abbinato», «Ignorato» o «Classificato senza documento», e la categoria di quelli senza fattura. L'importo è
  positivo se entra e negativo se esce. I movimenti arrivano dalla banca: non si creano e non si modificano a mano.
  Nella scheda di un movimento, il riquadro «Abbinamenti» dice a che cosa è abbinato.
- [Importa estratto](url:banca:importa): carichi il file dell'estratto conto scaricato dall'home banking.
- [Importazioni](url:banca:importazioni_lista): gli estratti già importati, con conto, data, movimenti nuovi, già
  presenti e righe non lette. Non si modificano.
- [Conti](url:banca:conti_lista): i conti correnti dell'azienda, con IBAN, «Ultimo saldo dalla banca» e «Saldo al». Il
  saldo arriva dagli estratti che lo riportano e dalla lettura automatica: non si scrive a mano.
- [Regole dei movimenti](url:banca:regole_lista): le regole che classificano da sole i movimenti senza fattura, come
  commissioni, F24, stipendi e utenze.
- [Collegamenti](url:banca:collegamenti_lista): i conti letti in automatico, con lo stato del consenso, quando scade e
  l'ultima lettura. Si collegano dalla scheda del conto.
- [Lettura automatica](url:banca:aggregatori_lista): il servizio con cui AdaBox legge i conti direttamente dalla banca.

Quanti movimenti restano da abbinare lo vedi anche in [Il mio riepilogo](url:riepilogo:pagina) e tra i numeri della
Banca nella [Dashboard](url:core:dashboard). Il pacchetto di [Per il commercialista](url:fatturazione:commercialista)
contiene i movimenti del periodo, con stato, categoria e conto per lo studio, e i totali dei movimenti senza fattura
per categoria; nel file LEGGIMI ricorda quanti movimenti sono ancora da abbinare.

## Come si fa

### Importare un estratto conto {permesso: banca.add_importazione}

1. Scarica l'estratto dall'home banking in uno di questi formati: CAMT.053 (XML), MT940, CBI, CSV o Excel. Il file può
   pesare al massimo 10 MB.
2. Apri [Importa estratto](url:banca:importa), scegli il «Conto» e il «File» e premi «Importa».
3. AdaBox ti dice quanti sono i «Movimenti nuovi» e quanti erano «Già presenti, non ripetuti»: puoi caricare due volte
   lo stesso file, o due estratti che si sovrappongono, senza creare doppioni. Se alcune righe non si leggono te lo
   dice: quei movimenti non sono entrati, controllali nel file.
4. Si apre [Da abbinare](url:banca:riconcilia) con i movimenti di quel conto. Quelli che una regola riconosce sono già
   classificati e non compaiono.

Prima di importare AdaBox controlla il file. Se riporta l'IBAN o le coordinate di un altro conto, non importa nulla e
ti dice di controllare il conto scelto. Per MT940 e CBI il saldo iniziale più i movimenti deve dare il saldo finale:
se non torna, il file non entra. Da un CSV o da un Excel servono almeno le colonne della data e dell'importo, oppure
dare e avere.

### Abbinare i movimenti alle fatture {permesso: banca.add_abbinamento}

1. Apri [Da abbinare](url:banca:riconcilia). Accanto a ogni movimento ci sono fino a quattro proposte: per un'entrata
   le scadenze da incassare delle fatture emesse, per un'uscita quelle da pagare delle fatture ricevute. Ogni proposta
   dice quanto resta da incassare (o da pagare), la data della scadenza e perché somiglia: «Numero … nella causale»,
   «Stesso importo», «Partita IVA nella causale», «Nome di …».
2. Premi «Abbina» sulla proposta giusta. Per un'entrata si registra l'incasso nella fattura, con la data del movimento
   e il riferimento della banca; per un'uscita si registra il pagamento della scadenza del fornitore.
3. Se la fattura giusta non è tra le proposte, premi «Cerca a mano»: cerca per numero o nome, spunta una o più
   scadenze e premi «Abbina alle scelte». Con più scadenze il movimento le copre dall'alto verso il basso, finché basta.
4. Se il movimento non basta, la scadenza resta aperta per la differenza. Se invece avanza qualcosa, il movimento
   resta «Abbinato in parte», con la scritta «Restano … € da abbinare», finché non lo abbini al resto.

> **Esempio.** «Abbinamenti sicuri» conta i movimenti con il numero della fattura nella causale, lo stesso importo e
> un'unica fattura possibile. Sono evidenziati, e «Conferma i … sicuri» abbina insieme quelli della pagina. Gli altri
> aspettano sempre la tua conferma.

AdaBox impara dagli abbinamenti che confermi: se un cliente paga sempre dallo stesso IBAN o con la stessa causale, la
proposta lo dice, per esempio «Dallo stesso IBAN già 3 volte». Questo aiuta a proporre, ma da solo non rende sicuro un
abbinamento.

### Classificare un movimento senza fattura {permesso: banca.add_abbinamento}

Commissioni, F24, stipendi e utenze non hanno una fattura da abbinare: si classificano con una categoria.

1. In [Da abbinare](url:banca:riconcilia), sotto il movimento, apri «Senza fattura? Classificalo».
2. Scrivi la categoria, per esempio Commissioni bancarie, e, se lo conosci, il conto del piano dello studio nel campo
   «Conto per lo studio (facoltativo)».
3. Lascia la spunta su «Fai così anche con i prossimi uguali» se vuoi che nasca una regola: riconoscerà i movimenti
   con la stessa controparte (o, se manca, con le stesse prime parole della descrizione), compresi quelli già in
   attesa.
4. Premi «Classifica»: il movimento diventa «Classificato senza documento» e non chiede più di essere abbinato.

Classificato per errore? Apri la sua scheda da [Movimenti](url:banca:movimenti_lista): dice la categoria, il conto per
lo studio e la regola che l'ha classificato. «Ripristina» lo riporta da abbinare.

Un movimento che non va né abbinato né classificato si toglie dalla pagina con «Ignora»: resta nei movimenti come
«Ignorato». Per riportarlo da abbinare, apri la sua scheda e premi «Ripristina».

### Correggere un abbinamento {permesso: banca.add_abbinamento}

1. Apri il movimento da [Movimenti](url:banca:movimenti_lista): il riquadro «Abbinamenti» mostra le fatture a cui è
   abbinato, con l'importo.
2. Premi «Togli» accanto all'abbinamento sbagliato. Per una fattura emessa l'incasso si cancella, per una fattura
   ricevuta il pagamento si annulla: la scadenza torna aperta e il movimento torna da abbinare.
3. Premi «Abbina» e scegli la fattura giusta.

Un incasso registrato da Banca si può annullare anche dalla fattura: il movimento torna in «Da abbinare». Un pagamento
al fornitore registrato da Banca invece si toglie solo dal movimento. Anche altre app abbinano i movimenti, per
esempio il rimborso di una nota spese o la rata di un finanziamento: lì «Togli» scioglie solo il legame con il
movimento, e la nota o la rata restano pagate.

### Far arrivare i movimenti da soli {permesso: banca.add_collegamentoconto}

Serve il servizio di lettura automatica, che prepara chi amministra.

1. Apri il conto da [Conti](url:banca:conti_lista). Nel riquadro «Lettura automatica dalla banca» premi «Collega alla
   banca».
2. Cerca la banca nell'elenco, sceglila e premi «Vai alla banca».
3. Si apre il sito della banca: chi ha accesso al conto dà il consenso alla lettura (non ai pagamenti) e sceglie il
   conto con lo stesso IBAN.
4. Tornato in AdaBox, il collegamento è «Attivo» e i movimenti fino a 90 giorni indietro sono già letti. Da qui AdaBox
   legge i movimenti nuovi ogni 6 ore, con le stesse regole e senza doppioni.

Il consenso dura di solito 90 giorni. Dieci giorni prima della scadenza [Il mio riepilogo](url:riepilogo:pagina) ti
avvisa: premi «Rinnova il consenso» e rifai i passi 2 e 3. Nel riquadro vedi lo stato: «In attesa del consenso» (con il
link per aprire la pagina della banca), «Attivo», «Consenso scaduto» o «Errore», con il motivo sotto. «Leggi adesso»
legge subito i movimenti nuovi; «Scollega» toglie il collegamento, e i movimenti già letti restano.

## Chiedilo ad Ada {app: ai}

Ada legge i conti con l'ultimo saldo arrivato dalla banca, i movimenti con lo stato e la categoria, le regole dei
movimenti e lo stato dei collegamenti alla banca, se puoi vederli. Non abbina i movimenti: quello si fa in
[Da abbinare](url:banca:riconcilia).

> **Esempio.** «Quanti movimenti sono ancora da abbinare?» · «Qual è l'ultimo saldo di ogni conto?» · «Quanto abbiamo
> pagato di commissioni bancarie quest'anno?» · «Quali entrate di ottobre sono ancora da abbinare?» · «Quando scade il
> consenso della banca?»

## Per chi amministra {permesso: banca.add_conto}

### I conti

1. In [Conti](url:banca:conti_lista) premi «Nuovo».
2. Scrivi il «Nome», per esempio Conto principale, la «Banca», l'«IBAN» e, se lo hai, il «BIC». AdaBox controlla che
   l'IBAN sia scritto giusto; lo stesso IBAN non può stare in due conti della stessa azienda.
3. Premi «Salva».

Un conto con dei movimenti non si elimina. Per non usarlo più togli la spunta da «Attivo»: non si sceglie più in
«Importa estratto» e i suoi movimenti restano. Con l'app Distinte, nella scheda del conto c'è anche il riquadro
«Distinte di pagamento»: lo spiega la [guida delle Distinte](guida:distinte).

### Le regole dei movimenti {permesso: banca.add_regolamovimento}

1. In [Regole dei movimenti](url:banca:regole_lista) premi «Nuovo».
2. In «Quando» scrivi come si riconosce il movimento: «La descrizione contiene» (più testi separati da | valgono in
   alternativa), «La controparte contiene» o l'«IBAN della controparte». Ne serve almeno uno; maiuscole e minuscole
   non contano.
3. In «Movimenti» scegli «Uscite», «Entrate» o «Entrate e uscite». Con «Importo da» e «Importo fino a» limiti
   l'importo, senza segno.
4. In «Allora» scrivi il «Nome», la «Categoria» e, se lo conosci, il «Conto per lo studio». Premi «Salva».

> **Esempio.** «La descrizione contiene» COMMISSIONI|SPESE TENUTA, «Movimenti» Uscite, «Categoria» Commissioni
> bancarie: ogni addebito di commissioni arriva già classificato.

Le regole valgono per i movimenti nuovi, importati o letti dalla banca. Per quelli già in attesa premi «Applica le
regole» in [Da abbinare](url:banca:riconcilia). Se più regole riconoscono lo stesso movimento vince quella con
l'«Ordine» più basso. Per fermare una regola togli la spunta da «Attiva»: i movimenti già classificati restano come
sono.

### La lettura automatica {permesso: banca.change_aggregatore}

AdaBox legge i conti tramite GoCardless Bank Account Data, un servizio autorizzato alla lettura dei conti (PSD2).

1. Nel portale di GoCardless Bank Account Data, in «User secrets», prendi il Secret ID e la Secret Key.
2. In [Lettura automatica](url:banca:aggregatori_lista) premi «Nuovo». In «Servizio» scegli «GoCardless Bank Account
   Data», scrivi «Secret ID» e «Secret Key» e premi «Salva».
3. Premi «Prova le chiavi»: se tutto va bene, AdaBox ti dice quante banche italiane sono disponibili.

La Secret Key si salva cifrata e non si rilegge: per cambiarla scrivine una nuova, e se lasci il campo vuoto resta
quella di prima. Se ci sono più servizi attivi, AdaBox usa il primo. «Simulato (prove e demo)» collega una banca
finta, senza chiavi: serve per provare.
