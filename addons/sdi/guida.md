Con lo SDI le fatture elettroniche passano dal Sistema di Interscambio dell'Agenzia delle Entrate: mandi le fatture
emesse e ne segui le ricevute, e ricevi quelle dei fornitori. Delle fatture ricevute tieni il registro degli acquisti,
i pagamenti e le ritenute d'acconto.

> **Esempio.** Una fattura emessa parte con «Invia allo SDI» ed è «Inviata, in attesa»; quando arriva la ricevuta di
> consegna diventa «Consegnata». La fattura di un fornitore arriva «Da verificare»: la controlli, premi «Registra» e
> le sue scadenze le trovi in «Da pagare».

## Le pagine

- [Fatture ricevute](url:sdi:passive_lista): le fatture dei fornitori, con numero, data, fornitore, totale, stato
  («Da verificare», «Registrata» o «Contestata») e la colonna «Pagata». Le note di credito hanno il totale con il segno
  meno. Il «Tipo» è il codice della fattura elettronica: TD01 è la fattura, TD04 la nota di credito. Con la vista
  «Grafico» vedi gli acquisti per mese o per fornitore.
- [Da pagare](url:sdi:pagamenti_lista): le scadenze delle fatture ricevute, prima quelle aperte, per data. La colonna
  «Da pagare» dice quanto resta di ogni scadenza; «Modalità» è il codice di pagamento scritto dal fornitore (MP05 è il
  bonifico).
- [Scadenziario fornitori](url:sdi:scadenzario): quanto devi a ogni fornitore, diviso in «A scadere», «1-30 giorni»,
  «31-60 giorni», «61-90 giorni» e «Oltre 90 giorni». Premi il nome di un fornitore per vedere le sue scadenze aperte;
  «CSV» e «PDF» scaricano la tabella. Le note di credito non contano come debiti.
- [Registro acquisti](url:sdi:registro_acquisti): il registro IVA degli acquisti, una riga per fattura registrata e
  aliquota, con imponibile e imposta (le note di credito in negativo). Conta il giorno in cui hai registrato la
  fattura, non la sua data. Si apre sul mese in corso: scegli anno e mese, o «Tutto l'anno», e premi «Mostra». Sotto
  c'è il «Riepilogo per aliquota»; «Esporta CSV» scarica il registro.
- [Ritenute](url:sdi:ritenute): le ritenute d'acconto trattenute ai professionisti e agli agenti, per mese di
  pagamento: conta quando paghi la fattura, non la sua data. In alto il totale da versare con l'F24 per mese e codice
  tributo (1040 per il lavoro autonomo, 1038 per le provvigioni). Con «Tutto l'anno» compare anche «Per la CU», con i
  totali dell'anno per fornitore e causale. I contributi INPS o ENASARCO trattenuti non ci sono.
- [Trasmissioni](url:sdi:trasmissioni_lista): ogni invio di una fattura allo SDI, con file, fattura, cliente, stato,
  canale e identificativo SDI. Dopo uno scarto la fattura ha un invio nuovo. Nella scheda, «Scarica l'XML» scarica il
  file mandato. Le trasmissioni non si modificano e non si eliminano.
- [Notifiche](url:sdi:notifiche_lista): i file arrivati dallo SDI, come «Ricevuta di consegna», «Notifica di scarto»
  o «Decorrenza termini», ognuno con la trasmissione a cui si riferisce.
- [Carica file dello SDI](url:sdi:carica): qui carichi a mano le notifiche e le fatture dei fornitori scaricate dal
  portale, anche in un archivio zip. Le fatture entrano solo se puoi aggiungere fatture ricevute; altrimenti l'esito
  dice «non caricato».

Nella scheda di una fattura emessa, il riquadro «Fattura elettronica · SDI» mostra i suoi invii, con stato ed errori.
Nella [Dashboard](url:core:dashboard) il riquadro dello SDI conta, tra l'altro, le fatture «scartate da correggere».

## Come si fa

### Inviare una fattura allo SDI {permesso: sdi.add_trasmissione}

1. Apri la fattura emessa da [Fatture](url:fatturazione:fatture_lista). Nel riquadro «Fattura elettronica · SDI» c'è
   scritto «Non ancora inviata allo SDI.».
2. Premi «Invia allo SDI». AdaBox prepara l'XML e lo controlla con lo schema FatturaPA: se qualcosa non va, te lo dice
   in cima alla pagina e la fattura non parte.
3. Con il canale PEC la fattura parte dalla casella PEC dell'azienda ed è «Inviata, in attesa».
4. Con il canale manuale è «Pronta da caricare»: premi «XML» per scaricare il file, caricalo sul portale «Fatture e
   Corrispettivi» e poi premi «Segna come caricata sul portale». Diventa «Inviata, in attesa». Ti accorgi di un errore
   prima di caricarla? Premi «Non l'ho caricata: annulla», correggi la fattura e premi «Reinvia allo SDI».
5. Ogni notifica dello SDI aggiorna lo stato, per esempio a «Consegnata», e lascia una nota tra i messaggi della
   fattura.

> **Esempio.** Lo stato «Non recapitata (disponibile nel cassetto fiscale)» non è un errore: la fattura è valida e il
> cliente la trova nel suo cassetto fiscale. Mandagliene una copia di cortesia, per esempio con «Invia per email».

### Correggere una fattura scartata {permesso: sdi.add_trasmissione}

1. Con il canale PEC le notifiche arrivano da sole. Con il canale manuale scaricale dal portale e caricale in
   [Carica file dello SDI](url:sdi:carica).
2. Se lo SDI scarta la fattura, nel riquadro «Fattura elettronica · SDI» l'invio è «Scartata» e sotto compaiono gli
   errori, con codice e descrizione.
3. Correggi ciò che lo SDI segnala, per esempio i dati del cliente in [Contatti](url:contatti:contatti_lista) o i dati
   fiscali dell'azienda in [Dati fiscali](url:fatturazione:dati_lista).
4. Premi «Reinvia allo SDI»: AdaBox rifà l'XML con i dati corretti e un nome di file nuovo. Il numero della fattura
   resta lo stesso.

«Reinvia allo SDI» compare anche dopo un «Errore di invio», per esempio quando la PEC non ha funzionato. Una fattura
«Rifiutata dalla PA» invece non si reinvia: si storna con una nota di credito.

### Ricevere le fatture dei fornitori {permesso: sdi.add_notificasdi} {permesso: sdi.add_fatturapassiva}

Con il canale PEC le fatture dei fornitori arrivano da sole. Altrimenti:

1. Scarica le fatture dal portale «Fatture e Corrispettivi», anche tutte insieme in un file zip.
2. Apri [Carica file dello SDI](url:sdi:carica), scegli i file (.xml, .p7m o .zip) e premi «Carica».
3. Sotto, «Esito» dice per ogni file che cosa è diventato: «Fattura ricevuta», con il link, «già presente» se l'avevi
   già caricata, «non caricato» con il motivo, o «non riconosciuto». Le notifiche vengono abbinate al loro invio.

Entrano solo le fatture intestate alle aziende in cui lavori, e le notifiche dei loro invii. Una fattura emessa dalla
tua azienda, caricata qui per sbaglio, non diventa una fattura ricevuta.

AdaBox cerca il fornitore in Contatti per partita IVA o codice fiscale; se non c'è, lo crea con i dati della fattura.
Le scadenze vengono dai dati di pagamento della fattura; se non ce ne sono, ne nasce una sola, alla data della fattura.

### Controllare e registrare una fattura ricevuta {permesso: sdi.change_fatturapassiva}

1. In [Fatture ricevute](url:sdi:passive_lista) filtra lo stato «Da verificare» e apri una fattura.
2. Controlla «Fattura», «Importi» e le «Righe», con il riepilogo per aliquota sotto. «Scarica il file» scarica il file
   ricevuto dallo SDI.
3. Premi «Registra»: la fattura diventa «Registrata», con la data di oggi in «Registrata il», ed entra nel registro
   acquisti di quel mese.
4. Se la fattura non va, premi «Contesta»: diventa «Contestata» e resta fuori dal registro. Chiedi al fornitore una
   nota di credito. Contestata per sbaglio? «Rimetti da verificare» la riporta indietro.

Più fatture insieme: selezionale nella lista e premi «Registra». Si registrano solo quelle «Da verificare».
«Modifica» serve a scrivere le «Note» della fattura.

#### Con gli ordini ai fornitori {app: acquisti}

AdaBox prova a collegare da sola la fattura al suo ordine: lo vedi in «Ordini al fornitore», nella scheda della
fattura. Se il blocco delle fatture fuori tolleranza è acceso, «Registra» ferma la fattura che non torna con l'ordine;
«Registra comunque» la registra lo stesso e lascia una nota, e lo vede solo il livello «Responsabile». I dettagli
sono nella [guida degli Acquisti](guida:acquisti#collegare-la-fattura-del-fornitore).

#### L'IVA detraibile {app: iva}

Nella scheda della fattura, «IVA detraibile» dice quanta IVA porti in detrazione: scrivi la «Percentuale» e il motivo
(per esempio un'auto aziendale al 40%) e premi «Salva». Vale nella [Liquidazione](url:iva:liquidazione) del periodo in
cui la fattura è registrata.

### Pagare un fornitore {permesso: sdi.change_scadenzapassiva}

1. Apri [Da pagare](url:sdi:pagamenti_lista) e la scadenza da pagare.
2. Hai pagato tutto? Premi «Segna pagata»: il residuo risulta pagato oggi, con bonifico.
3. Hai pagato solo una parte, o il fornitore ti fa uno sconto? Premi «Pagamento parziale o abbuono». Scegli il «Tipo»
   («Pagamento» o «Abbuono del fornitore»); «Importo (€)» propone già il residuo. Indica «Data», «Metodo» e, se vuoi,
   il «Riferimento», per esempio il CRO del bonifico. Premi «Registra».
4. Quando tutte le scadenze della fattura sono pagate, la fattura risulta «Pagata».

Più scadenze insieme: selezionale nella lista e premi «Segna pagate»: ognuna si chiude per tutto il residuo, con la
data di oggi. Non si paga più del residuo. Un pagamento sbagliato si toglie con «Annulla», nella pagina di «Pagamento
parziale o abbuono»; quando la scadenza è pagata del tutto, la stessa pagina si apre con «Vedi o annulla i pagamenti».

#### Dall'estratto conto {app: banca}

In [Da abbinare](url:banca:riconcilia) un'uscita dell'estratto conto si abbina alla scadenza del fornitore e la
paga. Un pagamento nato da un movimento della banca si annulla dalla Banca, non da qui.

### Preparare i dati per il commercialista {permesso: sdi.view_fatturapassiva}

1. In [Registro acquisti](url:sdi:registro_acquisti) scegli il periodo e premi «Esporta CSV».
2. In [Ritenute](url:sdi:ritenute) scegli il mese, o «Tutto l'anno» per la CU, e premi «Esporta CSV per lo studio».
   L'F24 e la CU li prepara e li trasmette il commercialista: qui ci sono i dati di partenza.
3. Oppure scarica tutto insieme da [Per il commercialista](url:fatturazione:commercialista): nello ZIP, la cartella
   «acquisti» ha il registro acquisti, i file delle fatture ricevute registrate, le ritenute e i debiti aperti a oggi.
   Il file LEGGIMI elenca le fatture ricevute non ancora registrate.

## Chiedilo ad Ada {app: ai}

Ada legge le fatture ricevute, le scadenze da pagare, le trasmissioni e le notifiche che puoi vedere. Può anche
proporti di registrare o contestare una fattura e di segnare pagata una scadenza: lo fa solo se premi «Conferma».

> **Esempio.** «Quali fatture dei fornitori sono ancora da verificare?» · «Quali fatture inviate allo SDI sono state
> scartate?» · «Quanto abbiamo speso con ogni fornitore quest'anno?»

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «SDI». Le impostazioni valgono per l'azienda in cui lavori:

- **Canale di trasmissione**: «Manuale: scarico l'XML e lo carico sul portale Fatture e Corrispettivi» (di partenza),
  «PEC: invio e ricevo con la casella PEC aziendale» o «Prova: simula lo SDI (solo per demo e test)». Con «Prova» non
  parte nulla: ogni fattura risulta subito consegnata.
- **Indirizzo PEC dell'azienda**: la casella da cui partono le fatture.
- **Server di invio della PEC** e **Casella della PEC da leggere**: gli indirizzi dei server del tuo gestore PEC, con
  utente e password, per esempio `smtps://utente:password@smtps.pec.provider.it:465` e
  `imaps://utente:password@imaps.pec.provider.it:993/INBOX`. Si salvano cifrati e non si rileggono: per cambiarne uno
  riscrivilo intero; se lasci il campo vuoto resta quello di prima.
- **Indirizzo PEC dello SDI**: di partenza `sdi01@pec.fatturapa.it`. Il primo invio va lì; lo SDI risponde con
  l'indirizzo da usare, che si aggiorna da solo.

Con il canale PEC, AdaBox legge la casella ogni 15 minuti: prende i messaggi non letti, registra notifiche e fatture
dei fornitori e li segna come letti. Per mandare le fatture servono anche i dati fiscali dell'azienda, in
[Dati fiscali](url:fatturazione:dati_lista).

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per SDI decide che cosa si fa.

- **Sola lettura**: vede fatture ricevute, scadenze, registro acquisti, ritenute, trasmissioni e notifiche, e
  scarica i file XML.
- **Lavoro**: in più invia le fatture allo SDI, carica i file, registra e contesta le fatture ricevute e segna i
  pagamenti ai fornitori.
- **Responsabile**: può tutto; in più usa «Registra comunque» ed elimina le fatture ricevute non ancora registrate
  (una registrata è nel registro acquisti e non si elimina).

Installare l'app non dà questi permessi a nessuno: chi non ha un ruolo li riceve solo se glieli assegni.
