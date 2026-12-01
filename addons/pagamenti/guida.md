Con Pagamenti online i clienti pagano le fatture con carta o PayPal, da un link che ricevono per email o dal portale
clienti. Quando il fornitore di pagamento (Stripe o PayPal) conferma, l'incasso si registra da solo sulla fattura.

> **Esempio.** Mandi la fattura con «Invia per email»: nel testo c'è la frase «Può pagarla online da questo link». Il
> cliente apre il link, preme «Paga ora» e paga sulla pagina di Stripe. Quando torna, la fattura risulta incassata
> senza che tu faccia nulla.

## Le pagine

- [Pagamenti](url:pagamenti:pagamenti_lista): ogni tentativo di pagamento online, con «Avviato il», «Fattura»,
  «Importo», «Stato» («In corso», «Pagato» o «Non riuscito»), «Fornitore» e «Pagato il». Qui non si crea nulla:
  nascono quando il cliente preme «Paga ora», e quelli «Pagato» sono già incassi sulla fattura.
- [Fornitori](url:pagamenti:fornitori_lista): i conti con cui l'azienda incassa online: Stripe, PayPal o «Simulato
  (prove e demo)». La colonna «Chiave» dice se la chiave c'è («manca» se non c'è) e se è di prova.

Nella scheda di una fattura emessa, il riquadro «Pagamento online» mostra il link da mandare al cliente e gli ultimi
pagamenti tentati, con data, importo, stato ed eventuale nota.

## Come si fa

### Mandare al cliente il link per pagare

1. Apri la fattura emessa da [Fatture](url:fatturazione:fatture_lista).
2. Nel riquadro «Pagamento online», alla riga «Link per pagare online, da mandare al cliente», copia il link e mandalo
   come preferisci.
3. Oppure premi «Invia per email»: se la fattura si paga online, nel testo dell'email c'è già la frase con il link.

Il link c'è solo se la fattura si può pagare online: emessa, non una nota di credito, con qualcosa ancora da pagare e
con un fornitore attivo in [Fornitori](url:pagamenti:fornitori_lista). Il cliente paga tutto ciò che resta della
fattura, non una rata sola. Il link vale 90 giorni: dopo, il cliente legge «Link non valido» e ne serve uno nuovo,
da copiare di nuovo dalla scheda.

> **Esempio.** Dal link il cliente vede la fattura con «Da pagare» e il pulsante «Paga ora». Il pagamento avviene
> sulla pagina del fornitore: i dati della carta non passano da AdaBox. Se la fattura nel frattempo è stata pagata,
> legge «Questa fattura risulta pagata. Grazie!».

#### Dal portale clienti {app: portale}

I clienti che entrano nel portale trovano «Paga ora» accanto a ogni fattura da pagare, nella pagina «Fatture».

#### Nei promemoria e nei solleciti {app: automazioni}

In [Modelli email](url:automazioni:modelli), il modello «Invio della fattura al cliente» ha già la frase con il link.
Nei modelli delle fatture la aggiungi con «Frase con il link per pagare online (vuota se non si può)», oppure metti
solo il link con «Solo il link per pagare online (vuoto se non si può)». Le regole pronte «Promemoria prima della
scadenza», «Sollecito gentile dopo 7 giorni» e «Secondo sollecito dopo 30 giorni», in [Regole](url:automazioni:regole),
nascono già con la frase.

### Controllare com'è andato un pagamento {permesso: pagamenti.view_pagamento}

1. Apri [Pagamenti](url:pagamenti:pagamenti_lista) e, se serve, filtra per «Stato» o cerca il numero della fattura.
2. **Pagato**: l'incasso è già sulla fattura, con metodo «Carta» (o «PayPal») e nel riferimento il nome del
   fornitore. Lo trovi anche in [Incassi](url:fatturazione:incassi_lista).
3. **In corso**: il cliente ha aperto la pagina di pagamento, ma il fornitore non ha confermato: per esempio ha
   annullato o ha chiuso la pagina. In AdaBox non c'è nessun incasso.
4. **Non riuscito**: la pagina di pagamento non è partita. Apri il pagamento: nella «Nota» c'è l'errore del
   fornitore.

Al ritorno dal pagamento il cliente legge «Pagamento ricevuto, grazie!», «Pagamento annullato» (con «Torna alla
fattura» per riprovare) oppure «Pagamento in verifica», se il fornitore non ha ancora confermato.

### Sistemare un pagamento in più {permesso: pagamenti.view_pagamento}

Capita se il cliente paga online una fattura che nel frattempo hai già incassato, per esempio con un bonifico. AdaBox
registra solo ciò che restava da incassare e lo scrive nella «Nota» del pagamento.

1. Apri il pagamento da [Pagamenti](url:pagamenti:pagamenti_lista) e leggi la «Nota».
2. «Pagati … €, ne restavano …: il resto è da rimborsare.» vuol dire che una parte va restituita; «La fattura
   risultava già incassata: da rimborsare o da verificare.» vuol dire che va restituito tutto, o controllato.
3. Il rimborso si fa dal pannello di Stripe o di PayPal: AdaBox non lo fa.

### Il cliente dice di aver pagato, ma il pagamento è «In corso» {permesso: pagamenti.view_pagamento}

Succede se il cliente chiude la pagina prima di tornare e il webhook non è impostato (vedi sotto, «Per chi
amministra»).

1. Apri il pagamento da [Pagamenti](url:pagamenti:pagamenti_lista) e premi «Chiedi al fornitore com'è andato».
2. Se per Stripe o PayPal è pagato, l'incasso si registra da solo sulla fattura e il pagamento diventa «Pagato».
3. Se no, AdaBox ti dice che per il fornitore non è ancora pagato: controlla nel suo pannello.

Se poi la conferma arriva lo stesso, AdaBox non incassa due volte: scrive nella «Nota» che la fattura risultava già
incassata.

## Chiedilo ad Ada {app: ai}

Ada legge i pagamenti online e i fornitori che puoi vedere, mai le chiavi. «Prova la chiave» non la usa: la premi tu
nella scheda del fornitore.

> **Esempio.** «Quanti pagamenti online sono arrivati questo mese, e per quanto?» · «Quali pagamenti online sono ancora
> in corso?» · «Ci sono pagamenti online non riusciti questa settimana?» · «Quale fornitore di pagamento è attivo?»

## Per chi amministra {permesso: pagamenti.change_fornitorepagamento}

Le chiavi si scrivono in [Fornitori](url:pagamenti:fornitori_lista), si salvano cifrate e non si rileggono: nella
scheda non compaiono più e la colonna «Chiave» le mostra solo in parte. Per cambiarne una scrivi quella nuova; se
lasci vuoto il campo, resta quella di prima.

### Collegare Stripe

1. In [Fornitori](url:pagamenti:fornitori_lista) premi «Nuovo». In «Fornitore» scegli «Stripe» e dai un «Nome».
2. In «Chiave segreta» incolla la chiave segreta del tuo conto Stripe: quella che comincia con sk_test_ per le prove,
   con sk_live_ per incassare davvero. Va bene anche una chiave limitata (rk_test_ o rk_live_). Premi «Salva».
3. Nella scheda premi «Prova la chiave»: «Chiave valida: Stripe risponde.» vuol dire che è tutto a posto.
4. Nel riquadro «Webhook di Stripe» copia l'indirizzo. Su Stripe, in Sviluppatori → Webhook, aggiungi un endpoint con
   quell'indirizzo e l'evento checkout.session.completed.
5. Copia il segreto dell'endpoint (comincia con whsec_), premi «Modifica», incollalo in «Segreto dei webhook» e premi
   «Salva».

### Collegare PayPal

1. Nel portale sviluppatori di PayPal crea un'app e prendi il suo Client ID e il suo Secret.
2. In [Fornitori](url:pagamenti:fornitori_lista) premi «Nuovo», scegli «PayPal», scrivi il «Client ID» e incolla il
   Secret in «Chiave segreta». Per le prove spunta «Ambiente di prova» e usa le credenziali della sandbox.
3. Premi «Salva», poi «Prova la chiave».
4. Nel riquadro «Webhook di PayPal» copia l'indirizzo. Nell'app di PayPal aggiungi un webhook con quell'indirizzo e
   gli eventi Checkout order approved e Payment capture completed.
5. Copia l'ID del webhook, premi «Modifica», incollalo in «Segreto dei webhook» e premi «Salva».

Senza webhook l'incasso si registra comunque quando il cliente torna dalla pagina di pagamento: il webhook serve
quando la chiude prima.

### Quale fornitore si usa

AdaBox usa un solo fornitore: quello attivo creato per primo. Per passare a un altro, togli la spunta «Attivo» a
quello che non usi più. Senza fornitori attivi, il link e «Paga ora» spariscono.

> **Esempio.** «Simulato (prove e demo)» non chiede chiavi e mostra al cliente una pagina con «Paga (simulato)» e
> «Annulla». Serve per provare il giro completo, ma «Paga (simulato)» registra l'incasso sulla fattura come un
> pagamento vero, senza soldi veri: spegnilo prima di mandare link ai clienti.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli». Con il livello «Sola lettura» o «Lavoro» per Pagamenti online si vedono i
pagamenti e, nella scheda delle fatture, il riquadro «Pagamento online» con il link. Solo con il livello «Responsabile»
si gestiscono anche i fornitori e le loro chiavi.
