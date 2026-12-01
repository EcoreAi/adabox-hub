Con Fatturazione fai fatture e note di credito, le emetti con il loro numero e le mandi al cliente, anche come fattura
elettronica XML. Poi segui scadenze e incassi, e prepari il registro IVA e i file per il commercialista.

> **Esempio.** Una fattura nasce in «Bozza»: finché è in bozza la puoi cambiare. Con «Emetti» diventa «Emessa», prende
> il numero e le sue scadenze. Quando tutte le scadenze sono incassate, la fattura risulta incassata.

## Le pagine

- [Fatture](url:fatturazione:fatture_lista): fatture, note di credito, parcelle e autofatture, con stato, totale e la
  colonna «Incassata». Le note di credito hanno il totale con il segno meno. La vista «Kanban» mette le fatture in
  colonna per stato e dice di ognuna se è da emettere, quando scade, se è scaduta o se è incassata.
- [Scadenze](url:fatturazione:scadenze_lista): le rate da incassare, nate all'emissione dal pagamento della fattura;
  prima quelle aperte, per data. Nella scheda di una scadenza «Segna incassata» la chiude, «Modifica» ne sposta la data
  e nei messaggi tieni nota di solleciti e accordi con il cliente.
- [Scadenziario](url:fatturazione:scadenzario): quanto deve ogni cliente, diviso in «A scadere», «1-30 giorni», «31-60
  giorni», «61-90 giorni» e «Oltre 90 giorni». Premi il nome di un cliente per vedere le sue scadenze aperte; «CSV» e
  «PDF» scaricano la tabella.
- [Incassi](url:fatturazione:incassi_lista): il registro dei soldi arrivati: incassi, abbuoni, compensazioni con nota di
  credito e crediti del cliente usati. Qui si consultano; si registrano e si annullano dalla fattura.
- [Crediti dei clienti](url:fatturazione:crediti_lista): acconti e pagamenti in più non ancora legati a una fattura; la
  colonna «Da usare» dice quanto resta. Un acconto si registra con «Nuovo» e si usa dalla fattura. Un credito già usato
  non si cambia più.
- [Dichiarazioni d'intento](url:fatturazione:dichiarazioni_lista): le dichiarazioni dei clienti esportatori abituali,
  con protocollo, validità, plafond, «Utilizzato» e «Residuo». Finché la dichiarazione è valida, le fatture di quel
  cliente vanno in N3.5, senza IVA, fino al plafond; una fattura che supera il residuo non si emette.
- [Posizioni fiscali](url:fatturazione:posizioni_lista): come cambiano le aliquote per certi clienti, per esempio i
  clienti UE con partita IVA o quelli fuori dall'UE. La posizione di un cliente la vedi, e la cambi, nella sua scheda,
  nel riquadro «Fiscale».
- [Registro IVA](url:fatturazione:registro_iva): i documenti emessi nel periodo, una riga per documento e aliquota, con
  imponibile e imposta (le note di credito in negativo). Si apre sul mese in corso: scegli anno e mese, o «Tutto
  l'anno», e premi «Mostra». Sotto c'è il «Riepilogo per aliquota»; «Esporta CSV» scarica il registro.
- [Per il commercialista](url:fatturazione:commercialista): scegli anno e mese, o «Tutto l'anno», e premi «Scarica il
  pacchetto»: un file ZIP con il registro IVA delle vendite, le fatture emesse in XML, gli incassi del periodo, i
  crediti aperti a oggi e un file LEGGIMI con ciò che è da controllare.
- [Dati fiscali](url:fatturazione:dati_lista): i dati dell'azienda che emette le fatture: regime fiscale, IBAN, bollo e
  REA. Servono per la fattura elettronica.

## Come si fa

### Fare una fattura {permesso: fatturazione.add_fattura}

1. Apri [Fatture](url:fatturazione:fatture_lista) e premi «Nuovo».
2. In «Documento» scegli il cliente, il tipo di documento (di solito «Fattura»), la data e il pagamento: dal pagamento
   nasceranno le scadenze.
3. In «Righe» scegli un prodotto o scrivi una descrizione, poi quantità, prezzo, sconto e IVA. Se scegli un prodotto e
   lasci vuoti descrizione, prezzo e IVA, li prende dal prodotto. Per un'altra riga premi «Aggiungi riga».
4. Premi «Salva». La fattura è in «Bozza», con imponibile, IVA e totale calcolati: finché resta in bozza la cambi con
   «Modifica».

«Imposta di bollo» parte da «Automatica (oltre 77,47 € senza IVA)»; puoi scegliere anche «Sempre» o «Mai». Quando è
dovuto, il bollo compare nei totali come «Bollo virtuale».

> **Esempio.** Per un professionista compila anche «Cassa previdenziale» e «Ritenute». Per una «Fattura differita (con
> DDT)» indica almeno un DDT in «DDT (fatture differite)».

### Fatturare un ordine confermato {permesso: fatturazione.add_fattura}

1. Apri l'ordine da [Preventivi e ordini](url:vendite:ordini_lista): deve essere in «Ordine confermato».
2. Nel riquadro «Fatture» della scheda premi «Crea la fattura».
3. Si apre la fattura in bozza, con le righe e il pagamento dell'ordine e il numero dell'ordine nella causale:
   controllala ed emettila.

Un ordine già fatturato non si fattura di nuovo: per rifare la fattura, stornala prima con una nota di credito.

#### Da più consegne spedite {app: magazzino}

1. Apri [Consegne](url:magazzino:consegne_lista) e seleziona le consegne «Spedita» dello stesso cliente.
2. Accanto a «Sulle righe selezionate:» premi «Crea fattura differita».
3. Nasce una «Fattura differita (con DDT)» in bozza, con le righe spedite e i DDT già indicati: controllala ed emettila.

### Emettere la fattura e mandarla al cliente {permesso: fatturazione.change_fattura}

1. Apri la fattura in bozza, controlla righe e totali e premi «Emetti».
2. Prima AdaBox controlla che la fattura sia completa: che abbia righe, che il cliente abbia partita IVA o codice
   fiscale, che nello stesso anno non ci sia già una fattura emessa con una data successiva. Se manca qualcosa, te lo
   dice in cima alla pagina.
3. La fattura passa in «Emessa» e prende il numero (per esempio 12/2026) e le scadenze del pagamento. Da qui non si
   modifica più.
4. «Stampa» apre il PDF. «Invia per email» la manda all'indirizzo email del cliente, con il PDF allegato; nei messaggi
   della scheda resta una nota dell'invio.
5. «Fattura elettronica (XML)» scarica il file XML. Se mancano dati, per esempio i dati fiscali dell'azienda o
   l'indirizzo completo del cliente, AdaBox ti dice quali.

### Registrare un incasso {permesso: fatturazione.change_scadenza}

1. Apri la fattura emessa. Nel riquadro «Pagamento e collegamenti» vedi «Da pagare», «Incassato», «Residuo» e le
   scadenze.
2. Sotto le scadenze, «Importo» propone già il residuo: cambialo se il cliente ha pagato solo una parte. Indica «Data»,
   «Tipo» («Incasso» o «Abbuono»), «Metodo» e, se vuoi, il «Riferimento», per esempio il CRO del bonifico.
3. Premi «Registra». L'importo copre le scadenze dalla più vecchia; quando il residuo arriva a zero, la fattura è
   incassata.
4. Hai sbagliato? Premi «Annulla» accanto all'incasso.

> **Esempio.** Il cliente ha pagato più del dovuto? Spunta «Se paga di più, il resto resta come suo credito»: la
> differenza va in [Crediti dei clienti](url:fatturazione:crediti_lista). Senza la spunta, AdaBox non accetta più del
> residuo. Se il cliente ha già un credito, sotto compare «Usa il credito su questa fattura».

Più scadenze insieme: nella lista [Scadenze](url:fatturazione:scadenze_lista) selezionale e premi «Segna incassate».
Ognuna si chiude per tutto il residuo, con la data di oggi.

### Correggere o annullare una fattura {permesso: fatturazione.change_fattura}

Una bozza che non serve più si annulla con «Annulla»: passa in «Annullata». Una fattura emessa invece non si annulla e
non si modifica: si storna con una nota di credito.

1. Apri la fattura emessa e premi «Nota di credito». Le autofatture e le note di credito non hanno questo pulsante.
2. Si apre una nota di credito in bozza con tutte le righe della fattura. Se lo storno è solo in parte, premi
   «Modifica», correggi le righe e premi «Salva».
3. Premi «Emetti». Se la fattura ha ancora scadenze aperte, la nota scala il suo importo da quelle, a partire
   dall'ultima: negli incassi la trovi come «Compensazione con nota di credito».
4. Nella fattura, il riquadro «Pagamento e collegamenti» mostra «Stornata da» con il link alla nota.

### Inviare la fattura allo SDI {app: sdi} {permesso: sdi.add_trasmissione}

1. Apri la fattura emessa. Nel riquadro «Fattura elettronica · SDI» c'è scritto «Non ancora inviata allo SDI.».
2. Premi «Invia allo SDI». AdaBox prepara l'XML e lo controlla con lo schema FatturaPA: se qualcosa non va, te lo dice
   in cima alla pagina.
3. Nel riquadro compare l'invio con il suo stato, per esempio «Inviata, in attesa», «Consegnata» o «Scartata», e il
   pulsante «XML» per scaricare il file. Gli errori dello SDI compaiono sotto, con codice e descrizione.
4. Se lo stato è «Pronta da caricare», scarica l'«XML», caricalo sul portale «Fatture e Corrispettivi» e premi «Segna
   come caricata sul portale».
5. Dopo uno scarto o un «Errore di invio» compare «Reinvia allo SDI».

## Chiedilo ad Ada {app: ai}

Ada legge le fatture, le scadenze e gli incassi che puoi vedere. Per lei il fatturato è l'imponibile delle fatture
emesse meno quello delle note di credito.

> **Esempio.** «Quanto abbiamo fatturato quest'anno, mese per mese?» · «Quanto ci deve ancora ogni cliente?» · «Chi ha
> pagamenti scaduti?» · «Quante fatture sono ancora in bozza?»

## Per chi amministra {permesso: fatturazione.change_datifiscali}

### Dati fiscali

In [Dati fiscali](url:fatturazione:dati_lista) ogni azienda ha i suoi dati per la fattura elettronica: senza, l'XML non
si genera.

1. Premi «Nuovo», oppure apri i dati di un'azienda e premi «Modifica».
2. In «Emittente» scegli l'azienda e il regime fiscale e scrivi IBAN e banca. «Addebita il bollo al cliente» aggiunge
   alla fattura una riga esclusa da IVA con i 2 € del bollo.
3. In «Registro delle imprese» scrivi il REA (provincia dell'ufficio e numero), il capitale sociale e i soci.
4. Premi «Salva».

Gli stessi dati li trovi nella scheda dell'azienda, nel riquadro «Dati per la fatturazione».

### Posizioni fiscali {permesso: fatturazione.change_posizionefiscale}

All'installazione ci sono «Cliente UE con partita IVA» e «Cliente fuori dall'UE», che si applicano da sole in base a
nazione e partita IVA del cliente. La loro nota ricorda di controllare con il commercialista che le nature vadano bene
per i tuoi casi.

1. Apri [Posizioni fiscali](url:fatturazione:posizioni_lista) e premi «Nuovo», oppure apri una posizione e premi
   «Modifica».
2. Dai un nome e scegli in «Si applica» quando vale: «Solo ai clienti a cui la assegni», «Automatica: clienti UE con
   partita IVA» o «Automatica: clienti fuori dall'UE».
3. In «Regole» indica per che cosa vale («Beni e servizi», «Beni» o «Servizi»), l'aliquota di partenza (vuota vuol dire
   qualsiasi aliquota con IVA) e quella in cui «diventa».
4. Premi «Salva». Per non usarla più, togli la spunta da «Attiva».

Cambiano solo le aliquote con IVA: un'esenzione già scelta resta.

### Numerazione delle fatture {permesso: core.change_parametro} {permesso: core.change_sequenza}

Le fatture prendono il numero dalla numerazione «fatturazione.fattura» (per esempio 12/2026, da capo ogni anno), le
autofatture da «fatturazione.autofattura» (per esempio AF12/2026). Le cambi dal menu con il tuo nome: «Impostazioni»,
poi «Numerazioni». Abbassare il numero può creare doppioni: fallo solo se sai che quei numeri non esistono.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Fatturazione decide chi fa le fatture e registra
gli incassi. Installare l'app non dà questi permessi a nessuno: chi non ha un ruolo li riceve solo se glieli assegni.
