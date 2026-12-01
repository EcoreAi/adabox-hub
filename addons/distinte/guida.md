Con le Distinte di pagamento prepari in una volta sola ciò che passa dalla banca: i bonifici SEPA ai fornitori, gli
addebiti diretti SDD e le ricevute bancarie (RiBa) ai clienti. Scegli le scadenze aperte, AdaBox prepara il file da
caricare nell'home banking e, quando la banca dà gli esiti, li segni qui: incassi e pagamenti si registrano da soli.

> **Esempio.** A fine mese crei una distinta di RiBa con le scadenze dei clienti, scarichi il file e lo carichi nella
> banca. Quando la banca ti dice che una RiBa è tornata indietro, la segni «Insoluta»: l'incasso si annulla e la
> scadenza torna aperta, pronta per un'altra distinta.

## Le pagine

- [Distinte](url:distinte:distinte_lista): le distinte preparate, con «Tipo», «Data», «Conto», quante «Voci», il
  «Totale» e lo «Stato»: «Da presentare», «Presentata alla banca» o «Chiusa». Qui non c'è «Nuovo»: le distinte nascono
  da «Nuova distinta».
- [Nuova distinta](url:distinte:nuova): scegli tipo, conto e data, e AdaBox mostra le scadenze aperte che si possono
  mettere in distinta.
- [Mandati SDD](url:distinte:mandati_lista): i mandati SEPA firmati dai clienti, con «Riferimento del mandato»,
  «Cliente», «IBAN del cliente», «Schema», «Firmato il» e «Attivo». Senza un mandato attivo il cliente non entra in una
  distinta SDD.

Nella scheda di una distinta, sotto i dati, c'è la tabella delle voci: «Scadenza», «Nome», «Fattura», «IBAN»,
«Importo» ed «Esito». In cima alla tabella, «Scarica il file per la banca» scarica il file da caricare. Nella scheda di
un cliente o di un fornitore, il riquadro «Coordinate bancarie» tiene il suo IBAN; nella scheda di un conto della
Banca, il riquadro «Distinte di pagamento» tiene i codici che servono per i file.

## Come si fa

### Preparare una distinta {permesso: distinte.add_distinta}

1. Apri [Nuova distinta](url:distinte:nuova).
2. Scegli il «Tipo»: «Bonifici SEPA ai fornitori», «Addebiti SDD ai clienti» o «Ricevute bancarie (RiBa)». In «Conto»
   scegli il conto dell'azienda da cui partono i bonifici o su cui arrivano gli incassi.
3. In «Data» metti la data di esecuzione dei bonifici o di addebito SDD, uguale per tutte le voci; per le RiBa la data
   di presentazione (ogni RiBa tiene la data della sua scadenza). Di partenza è fra due giorni.
4. Premi «Mostra le scadenze»: compaiono le scadenze aperte di quel tipo, con l'importo che resta da pagare.
5. Sono già spuntate le scadenze con la modalità di pagamento giusta; le altre hanno la nota «pagamento previsto con
   un'altra modalità» e le spunti tu, se servono. Le righe con un problema, per esempio «manca l'IBAN del fornitore»,
   non si scelgono: sistema prima il dato che manca e ricarica la pagina.
6. Premi «Crea la distinta». Si apre la distinta, «Da presentare», con una voce per ogni scadenza scelta.

«Cambia tipo» ricomincia da capo. Che cosa entra in ogni tipo:

- **Bonifici**: le scadenze da pagare delle fatture ricevute in stato «Registrata», senza le note di credito. Sono
  spuntate quelle che il fornitore chiede di pagare con bonifico o senza modalità. L'IBAN è quello scritto nella
  fattura del fornitore o, se manca, quello delle sue coordinate bancarie o delle sue condizioni negli Acquisti.
- **Addebiti SDD**: le scadenze aperte delle fatture emesse con la modalità SEPA Direct Debit, RID o domiciliazione
  bancaria, più quelle dei clienti che hanno un mandato SDD attivo. L'IBAN è quello del mandato.
- **RiBa**: le scadenze aperte delle fatture emesse con la modalità RIBA. Il cliente deve avere le coordinate bancarie,
  con un IBAN italiano.

La modalità di una fattura emessa viene dal suo pagamento, cioè dalla «Modalità di pagamento» del termine scelto in
[Termini di pagamento](url:fiscale:termini_lista). Una scadenza già messa in un'altra distinta non compare più: torna
nell'elenco se in quella distinta è stata segnata insoluta o respinta, o se quella distinta è stata eliminata.

### Presentare la distinta alla banca {permesso: distinte.change_distinta}

1. Apri la distinta da [Distinte](url:distinte:distinte_lista) e premi «Scarica il file per la banca». Per bonifici e
   SDD è un file XML SEPA, per le RiBa un file di testo nel tracciato CBI.
2. Prima di preparare il file AdaBox controlla che ci sia tutto: per gli SDD l'identificativo del creditore SEPA sul
   conto, per le RiBa il codice SIA e un conto italiano. I file SEPA passano anche dal controllo con lo schema
   ufficiale ISO 20022. Se qualcosa non va, te lo dice in cima alla pagina.
3. Carica il file nell'home banking o nel corporate banking.
4. Torna nella distinta e premi «Segna come presentata»: diventa «Presentata alla banca», con la data in «Presentata
   il». Se il file per la banca non si genererebbe, AdaBox te lo dice e la distinta resta «Da presentare».

Finché è «Da presentare», una distinta sbagliata si toglie con «Elimina» e le sue scadenze tornano libere; dopo non si
elimina più. Tipo, conto e data non si cambiano: «Modifica» cambia solo le «Note».

> **Esempio.** Per gli SDD la data di addebito deve essere almeno il giorno lavorativo dopo quello in cui scarichi il
> file, altrimenti AdaBox non lo prepara. Se la data è troppo vicina, elimina la distinta finché è «Da presentare» e
> rifalla.

### Segnare gli esiti della banca {permesso: distinte.change_distinta}

1. Apri la distinta «Presentata alla banca». Ogni voce è «in attesa».
2. Per una voce andata a buon fine premi «Incassata» (SDD e RiBa) o «Eseguito» (bonifici). «Incassata» registra
   l'incasso sulla fattura del cliente; «Eseguito» segna pagata la scadenza del fornitore.
3. Per una voce tornata indietro scrivi, se vuoi, il «motivo» e premi «Insoluta» (SDD e RiBa) o «Respinto»
   (bonifici): l'incasso si annulla, o il pagamento al fornitore si toglie, e la scadenza torna aperta.
4. Se è andato tutto bene, «Tutte incassate» (o «Tutti eseguiti» per i bonifici) segna in un colpo le voci ancora in
   attesa.
5. Quando ogni voce ha il suo esito, la distinta diventa «Chiusa».

Gli esiti si segnano solo dopo «Segna come presentata». Per SDD e RiBa serve anche il permesso di registrare gli
incassi della Fatturazione, e per segnare insoluta una voce già incassata quello di annullarli; per i bonifici serve il
permesso di pagare le scadenze dei fornitori. Senza, AdaBox te lo dice. Un esito sbagliato si corregge con l'altro
pulsante della voce.

> **Esempio.** Una RiBa segnata «Incassata» compare in [Incassi](url:fatturazione:incassi_lista) con metodo «RIBA» e
> riferimento «Distinta 7»; un addebito SDD con metodo «Addebito SEPA». Nella fattura del cliente la scadenza risulta
> incassata.

### Registrare un mandato SDD {permesso: distinte.add_mandato}

1. Apri [Mandati SDD](url:distinte:mandati_lista) e premi «Nuovo».
2. Scegli il «Cliente» e scrivi il «Riferimento del mandato»: il codice univoco (UMR) scritto sul mandato firmato, fino
   a 35 caratteri tra lettere, numeri e i segni + ? / - : ( ) . , '. Nella stessa azienda non si ripete.
3. Scrivi l'«IBAN del cliente» (il «BIC» è facoltativo), la data in «Firmato il» e scegli lo «Schema»: «CORE
   (consumatori e imprese)» o «B2B (solo imprese)».
4. Premi «Salva». Il mandato è «Attivo»: da qui le scadenze del cliente entrano nelle distinte SDD.

Se il cliente revoca il mandato, aprilo, premi «Modifica» e scrivi la data in «Revocato il»: il mandato smette di
essere attivo. Se un cliente ha più mandati attivi, vale quello firmato più di recente. I cambi di «Attivo», «Revocato
il» e IBAN restano nei messaggi della scheda.

### Salvare le coordinate bancarie di un contatto {permesso: distinte.change_coordinatebancarie}

1. Apri il cliente o il fornitore da [Contatti](url:contatti:contatti_lista).
2. Nel riquadro «Coordinate bancarie» scrivi l'IBAN, il BIC (facoltativo) e la banca con la filiale.
3. Premi «Salva». AdaBox controlla che l'IBAN sia valido.

Le coordinate servono per i bonifici al fornitore, quando la sua fattura non porta l'IBAN, e per le RiBa del cliente:
dall'IBAN AdaBox ricava ABI e CAB della sua banca. Per toglierle, svuota l'IBAN e premi «Salva». In cima al riquadro
vedi anche quanti mandati SDD attivi ha il contatto.

## Chiedilo ad Ada {app: ai}

Ada legge le distinte (tipo, data, conto, stato, quando sono state presentate) e i mandati SDD che puoi vedere. Il file
per la banca e gli esiti restano nella scheda della distinta.

> **Esempio.** «Quali distinte sono ancora da presentare?» · «Quante distinte di RiBa abbiamo presentato quest'anno?» ·
> «Quali clienti hanno un mandato SDD attivo?» · «Quali mandati sono stati revocati?»

## Per chi amministra {permesso: distinte.change_configconto}

### I codici del conto

Le distinte partono da un conto dell'azienda in [Conti](url:banca:conti_lista). Apri il conto: nel riquadro «Distinte
di pagamento» metti i codici che la banca ti dà quando attivi il servizio.

1. «Codice SIA»: 5 lettere o cifre. Serve per le RiBa.
2. «Identificativo del creditore SEPA», per esempio IT66ZZZ0123456789. Serve per gli addebiti SDD; AdaBox ne controlla
   le cifre di controllo.
3. «Versione dei file SEPA»: «ISO 20022 2019 (pain.001.001.09, pain.008.001.08)» va bene quasi ovunque; scegli «ISO
   20022 2009 (pain.001.001.03, pain.008.001.02)» solo se la tua banca non accetta ancora la più recente.
4. Premi «Salva».

Per i bonifici basta l'IBAN del conto. Se il conto non ha il BIC, nei file SEPA la banca risulta «NOTPROVIDED»: va bene
per i conti nell'area SEPA. Le RiBa partono solo da un conto con IBAN italiano. In «Nuova distinta» compaiono i conti
attivi.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Distinte di pagamento decide che cosa si fa.

- **Sola lettura** e **Lavoro**: vedono distinte, mandati, coordinate bancarie e codici dei conti, e scaricano i file
  per la banca.
- **Responsabile**: prepara, presenta ed elimina le distinte, segna gli esiti, gestisce mandati, coordinate e codici
  dei conti. Ha anche i permessi per registrare e annullare gli incassi delle fatture e per pagare le scadenze dei
  fornitori.

Per scegliere il conto in «Nuova distinta» serve anche vedere i conti della Banca (almeno «Sola lettura»): senza,
l'elenco dei conti resta vuoto.
