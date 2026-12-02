Analitica ti dice dove si guadagna e dove si spende: per reparto, per commessa, per linea di prodotto. Metti le righe di
fatture, fatture ricevute e note spese su una «voce», poi leggi ricavi, costi e margine di ogni voce e li confronti con
il budget. I conti divisi in questo modo si chiamano contabilità analitica.

> **Esempio.** L'asse «Centro di costo» ha le voci «Produzione» e «Uffici»; l'asse «Commessa» ha la voce «C-12 Rossi».
> La fattura dell'affitto, 1.000 €, va per il 60% su «Produzione» e per il 40% su «Uffici». La fattura della lamiera
> va su «Produzione» come centro di costo e su «C-12 Rossi» come commessa: ogni asse si conta per conto suo. Nel
> «Report per asse» vedi quanto ha speso ogni reparto e quanto rende ogni commessa.

Tre parole da sapere: l'**asse** è il modo in cui dividi i conti (centro di costo, commessa…); la **voce** è una casella
dell'asse (il reparto Produzione, la commessa C-12); **imputare** una riga vuol dire metterla su una voce, tutta o in
parte.

## Le pagine

- [Report per asse](url:analitica:report): per ogni voce dell'asse scelto, nel periodo, «Ricavi», «Costi esterni»,
  «Note spese» e «Margine», con il «Totale». I costi hanno il segno meno, così il margine è la loro somma. Sotto, quanto
  non è ancora imputato su quell'asse per tipo di documento. «Esporta CSV» scarica la tabella.
- [Imputa le righe](url:analitica:imputa): le righe dei documenti con la colonna «Imputata a». Qui le metti su una
  voce, le dividi con un modello di ripartizione o le togli da un asse.
- [Budget](url:analitica:budget_lista): quanto prevedi di incassare e di spendere su una voce in un periodo. La scheda
  del budget mette a confronto il previsto con ciò che è successo davvero. La vista «Gantt» mostra i periodi dei budget
  come barre.
- [Voci](url:analitica:voci_lista): i reparti, le commesse e le altre voci, ognuna con il suo asse, il «Codice» e
  «Attiva». Una voce non attiva non si propone più per imputare, ma resta nel report se ha degli importi.
- [Assi](url:analitica:assi_lista): i modi in cui dividi i conti, per esempio «Centro di costo» o «Commessa».
  L'«Ordine» decide in che ordine compaiono.
- [Modelli di ripartizione](url:analitica:modelli_lista): divisioni che si ripetono, per esempio l'affitto 60%
  Produzione e 40% Uffici, da applicare a molte righe in un colpo.

Contano solo i documenti validi: le fatture «Emessa», senza la riga del bollo e senza le autofatture (sono acquisti),
con le note di credito in negativo; le fatture ricevute «Registrata»; le note spese «Approvata, da rimborsare» o
«Rimborsata». Le righe delle fatture contano per il loro importo senza IVA. Una fattura ricevuta appena arrivata
entra nei conti quando la registri.

Nella scheda di una fattura, e con le app SDI e Note spese anche in quella di una fattura ricevuta o di una nota spese,
la sezione «Analitica» mostra su quali voci va ogni riga. «Imputa» apre «Imputa le righe» su quel tipo di documento e
sul giorno del documento; per una nota spese dal giorno della prima spesa a quello dell'ultima, così ci sono tutte le
sue spese (e anche quelle delle altre note di quei giorni). Su un documento che non conta ancora, come una bozza o una
fattura «Da verificare», al posto di «Imputa» la sezione dice quando si potrà imputare.

## Come si fa

### Imputare le righe a una voce {permesso: analitica.add_imputazione}

1. Apri [Imputa le righe](url:analitica:imputa). Scegli i documenti («Fatture emesse», «Fatture ricevute» o «Note
   spese»), il periodo con «dal» e «al» e premi «Mostra». Di partenza vedi gli ultimi due o tre mesi.
2. Spunta «Solo da imputare» e premi di nuovo «Mostra» per vedere solo le righe che non hanno ancora nessuna voce.
3. Spunta le righe che vanno sulla stessa voce. La casella in testa alla tabella le sceglie tutte.
4. Scegli la voce in «Voce…»: ogni voce ha davanti il suo asse. Lascia 100 nella percentuale.
5. Premi «Imputa le scelte»: nella colonna «Imputata a» compare la voce.

La pagina mostra al massimo 300 righe, le ultime registrate: se te ne servono altre, restringi il periodo. Una riga che
era già su un'altra voce dello stesso asse passa sulla nuova; le voci degli altri assi restano.

> **Esempio.** Per le fatture di ottobre della commessa Rossi: «Fatture emesse», dal 1° al 31 ottobre, «Mostra»,
> spunta le righe di Rossi, scegli «Commessa · C-12 Rossi» e premi «Imputa le scelte».

### Dividere una riga fra più voci {permesso: analitica.add_imputazione}

1. In [Imputa le righe](url:analitica:imputa) spunta le righe, scegli la prima voce, scrivi la sua percentuale (per
   esempio 60) e premi «Imputa le scelte».
2. Spunta di nuovo le stesse righe, scegli la seconda voce e scrivi 40.
3. Spunta «Aggiungi una parte (non sostituire)» e premi «Imputa le scelte». Accanto alla riga vedi le due voci, ognuna
   con la sua percentuale.

Le parti di un asse insieme non superano il 100%: altrimenti AdaBox non imputa nulla e ti dice su quante righe si
andrebbe oltre. La parte che manca per arrivare al 100% resta non imputata.

Con un modello di ripartizione fai tutto in un passo: spunta le righe, scegli il modello in «…oppure un modello» e premi
«Imputa le scelte». Le righe prendono le voci e le percentuali del modello, al posto di quelle che avevano su
quell'asse. Quando scegli un modello, la voce e la percentuale non contano.

### Correggere o togliere un'imputazione {permesso: analitica.change_imputazione}

Spostare righe già imputate su un'altra voce vuole il permesso di modificare le imputazioni; toglierle quello di
eliminarle. Senza, AdaBox te lo dice e non cambia nulla.

1. In [Imputa le righe](url:analitica:imputa) trova le righe e spuntale.
2. Per spostarle su un'altra voce, sceglila e premi «Imputa le scelte» senza la spunta su «Aggiungi una parte»: la voce
   nuova prende il posto di quelle dello stesso asse.
3. Per toglierle del tutto da un asse, scegli l'asse nell'elenco accanto a «Togli dall'asse» e premilo. Le voci degli
   altri assi restano.

### Leggere ricavi, costi e margine {permesso: analitica.view_imputazione}

1. Apri [Report per asse](url:analitica:report). Scegli l'asse, il periodo con «dal» e «al» (di partenza dal 1°
   gennaio a oggi) e premi «Mostra».
2. Ogni voce ha i «Ricavi» delle fatture emesse, i «Costi esterni» delle fatture ricevute, le «Note spese» e il
   «Margine». Una riga divisa conta per la sua parte: il 60% di una fattura da 1.000 € vale 600 €.
3. Sotto la tabella, «Non ancora imputato su questo asse» dice quanto manca per fatture emesse, fatture ricevute e
   note spese. Ogni importo apre «Imputa le righe» proprio su quelle righe: quel tipo di documento, quel periodo e solo
   le righe ancora senza voce su quell'asse.
4. «Esporta CSV» scarica la tabella dell'asse e del periodo scelti.

### Preparare un budget e seguirlo {permesso: analitica.add_budget}

1. Apri [Budget](url:analitica:budget_lista) e premi «Nuovo».
2. In «Budget» scegli la «Voce», dai un «Nome» (per esempio «Budget 2026») e indica il periodo con «Dal» e «Al».
3. In «Previsto» metti una riga per categoria con il suo «Importo (€)»: «Ricavi (fatture emesse)», «Costi esterni
   (fatture ricevute)», «Note spese» o «Costo delle ore (dal timesheet)». «Aggiungi riga» ne aggiunge un'altra.
4. Premi «Salva». La scheda mostra «Previsto e consuntivo»: per ogni categoria «Previsto», «Consuntivo» (ciò che è
   imputato alla voce dall'inizio del periodo a oggi, o fino alla fine se è già passato), «%» e «Proiezione a fine
   periodo». In fondo c'è il «Margine».

La proiezione prosegue al ritmo di finora; un costo che a quel ritmo supera il previsto ha «oltre il previsto». Qui i
costi sono positivi. Il costo delle ore si calcola solo se la voce è collegata a un progetto e c'è l'app Commesse.

> **Esempio.** Budget di un anno con 50.000 € di costi esterni previsti. A metà anno ne hai imputati 30.000: la
> proiezione è di circa 60.000 € e la riga mostra «oltre il previsto».

## Chiedilo ad Ada {app: ai}

Ada legge gli assi, le voci, i modelli di ripartizione e i budget con le righe del previsto. Non legge le imputazioni:
per sapere quanto si è speso o incassato su una voce, guarda il [Report per asse](url:analitica:report) o la scheda del
budget.

> **Esempio.** «Quali voci ha l'asse Centro di costo?» · «Quanto abbiamo previsto di costi esterni nei budget del
> 2026?» · «Come divide l'affitto il modello di ripartizione?» · «Quali budget finiscono entro dicembre?»

## Per chi amministra {permesso: analitica.change_asse}

### Assi e voci

1. In [Assi](url:analitica:assi_lista) premi «Nuovo», scrivi il «Nome» (per esempio «Centro di costo») e, se vuoi,
   l'«Ordine». Premi «Salva».
2. In [Voci](url:analitica:voci_lista) premi «Nuovo», scegli l'«Asse» e scrivi «Codice» (facoltativo) e «Nome».
   Premi «Salva».
3. Una voce già usata in un'imputazione o in un modello non si elimina: se non serve più, togli la spunta da
   «Attiva».

Eliminare un asse elimina anche le sue voci, ed eliminare una voce elimina i suoi budget.

### Modelli di ripartizione {permesso: analitica.add_modelloripartizione}

1. In [Modelli di ripartizione](url:analitica:modelli_lista) premi «Nuovo» e scrivi il «Nome», per esempio «Affitto».
2. In «Ripartizione» metti una riga per voce, con la sua «Percentuale». «Aggiungi riga» ne aggiunge un'altra.
3. Premi «Salva».

Le voci di un modello sono dello stesso asse, ogni percentuale è sopra lo zero e insieme fanno al massimo 100: se no
AdaBox non salva il modello e ti dice che cosa sistemare.

### Collegare una voce a un progetto {app: commesse}

Nella voce, «Progetto» la collega a un progetto. Le fatture ricevute e le note spese imputate a quella voce entrano nei
costi del progetto («Costi esterni e spese» nella scheda del progetto), e il budget più recente della voce compare nella
scheda del progetto e nel [Portafoglio](url:commesse:portafoglio). La categoria «Costo delle ore (dal timesheet)»
del budget conta le ore registrate sul progetto con i [Costi orari](url:commesse:costi_lista).

### Ruoli {permesso: auth.change_user}

In «Utenti e ruoli» l'app ha due ruoli. «Analitica / Lettura» vede report, budget, voci, modelli e la sezione
«Analitica» dei documenti, ma non imputa e non cambia nulla. «Analitica / Responsabile» può fare tutto.
