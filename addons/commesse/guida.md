Commesse guarda i progetti dal lato dei soldi. Per ogni progetto decidi come si fattura (a ore, a corpo o a tappe) e
AdaBox prepara le fatture in bozza dalle ore del timesheet, dagli acconti o dalle tappe raggiunte. Intanto confronta i
ricavi con il costo delle ore e con le altre spese, e ti dice quanto rende ogni progetto.

> **Esempio.** Il progetto «Portale Rossi» si fattura a ore, a 60 €/h. Anna ci lavora 10 ore e all'azienda un'ora di
> Anna costa 30 €. Nei ricavi entrano 600 € da fatturare, nei costi 300 €: il margine è 300 €, cioè il 50%.

## Le pagine

- [Da fatturare](url:commesse:da_fatturare): i progetti a ore con ore lavorate e non ancora in fattura, con «Ore» e
  «Importo», prima quelli che valgono di più. «Manca la tariffa» vuol dire che a qualcuno manca la tariffa oraria;
  «Fattura» apre la scelta delle ore. Contano solo le ore segnate come fatturabili e non ancora fatturate.
- [Portafoglio](url:commesse:portafoglio): i progetti in una tabella, con «Fatturazione», «Ricavi», «Costi», «Margine»,
  «%» e «Budget», e in alto i totali. Di partenza vedi i progetti non chiusi; «mostra anche i chiusi» aggiunge gli
  altri. La pagina mostra al massimo 150 progetti, in ordine di nome, e avvisa quando ce ne sono di più.
- [Condizioni dei progetti](url:commesse:condizioni_lista): come si fattura ogni progetto: «Fatturazione» («A ore», «A
  corpo», «A tappe (milestone o SAL)» o «Non si fattura»), tariffa oraria, importo a corpo, pagamento e IVA, più le
  tariffe delle persone e le tappe.
- [Costi orari](url:commesse:costi_lista): quanto costa all'azienda un'ora di ogni persona, da una certa data.

Nelle schede di altre app ci sono tre sezioni: **Redditività** in quella di un progetto (ricavi, costi, margine e i
pulsanti per fatturare; «Condizioni» apre le condizioni del progetto), **Ore sul ticket** in quella di un ticket e
**Monte ore** in quella di un contratto di assistenza con ore incluse: «Incluse», «Usate» e «Restano» (oppure «Oltre il
monte, si fatturano»); contano solo le ore fatturabili. Il cliente vede lo stesso conto nel portale dell'assistenza.

## Come si fa

### Decidere come si fattura un progetto {permesso: commesse.change_condizioni}

1. Apri il progetto da [Progetti](url:progetti:progetti_lista) e, nella sezione «Redditività», premi «Condizioni».
2. Premi «Modifica» e in «Fatturazione» scegli «A ore», «A corpo», «A tappe (milestone o SAL)» o «Non si fattura».
3. A ore: scrivi la «Tariffa oraria (€)». Per chi ha una tariffa diversa aggiungi una riga in «Tariffe delle persone»,
   con «Persona» e «Tariffa oraria (€)». A corpo o a tappe: scrivi in «Importo a corpo (€)» il valore del progetto.
4. Se vuoi, scegli «Pagamento» e «IVA» (vuota vale 22%): le fatture del progetto li prendono da qui.
5. Premi «Salva».

> **Esempio.** La tariffa del progetto è 50 €/h, ma Marco in «Tariffe delle persone» ha 80 €/h: le ore di Marco si
> fatturano a 80 €, quelle di tutti gli altri a 50 €.

Finché non lo cambi, un progetto si fattura «A ore» senza tariffa. Con «Non si fattura» le sue ore non compaiono mai
in [Da fatturare](url:commesse:da_fatturare).

### Fatturare le ore lavorate {permesso: fatturazione.add_fattura}

1. Apri [Da fatturare](url:commesse:da_fatturare) e premi «Fattura» accanto al progetto. Dalla scheda del progetto lo
   stesso pulsante si chiama «Fattura le ore».
2. Ogni riga è una registrazione di ore, con «Data», «Persona», «Attività», «Ore», «Tariffa» e «Importo». Sono tutte
   spuntate: togli la spunta a quelle da tenere per la prossima volta. In fondo vedi le ore e l'imponibile.
3. Premi «Crea la fattura in bozza». Si apre la fattura, con una riga per compito e persona e con il pagamento e l'IVA
   delle condizioni: controllala ed emettila (vedi
   [la guida di Fatturazione](guida:fatturazione#emettere-la-fattura-e-mandarla-al-cliente)).

Se a qualcuno manca la tariffa la fattura non nasce: «Tariffe», in alto nella pagina, apre le condizioni. Le ore
fatturate hanno lo stato «Fatturata» in [Ore](url:timesheet:ore_lista): non si modificano e non si fatturano due
volte. Se la fattura si annulla, si elimina o si storna per intero con una nota di credito, tornano da fatturare.

### Fatturare un progetto a corpo, anche in acconti {permesso: fatturazione.add_fattura}

1. Apri la scheda del progetto. Nella sezione «Redditività», «Restano» dice quanto c'è ancora da fatturare.
2. Per un acconto scrivi l'importo in «Acconto (vuoto = tutto)»; per fatturare tutto ciò che resta, lascialo vuoto.
3. Premi «Crea la fattura a corpo». Si apre la fattura in bozza, con la riga «Acconto su…», «Saldo di…» oppure, se
   fatturi tutto in una volta, con il nome del progetto. Controllala ed emettila.

Non puoi fatturare più di quanto resta. Contano anche le fatture del progetto ancora in bozza, non quelle annullate.

> **Esempio.** Progetto da 10.000 €: all'avvio scrivi 3.000 e premi «Crea la fattura a corpo». A fine lavori lasci il
> campo vuoto e premi di nuovo: nasce la fattura «Saldo di…» da 7.000 €.

### Fatturare una tappa raggiunta {permesso: fatturazione.add_fattura}

In un progetto «A tappe (milestone o SAL)» il valore si fattura a pezzi, quando il lavoro arriva a un punto stabilito:
una consegna (milestone) o uno stato di avanzamento lavori (SAL).

1. Nelle condizioni del progetto, in «Tappe (per i progetti a tappe)», metti una riga per tappa: il nome in «Tappa»,
   la percentuale in «% del valore» oppure l'importo in «Oppure importo (€)» (uno dei due) e, se vuoi, «Prevista il».
2. Quando la tappa è raggiunta, apri la scheda del progetto: nella sezione «Redditività» c'è la tabella delle tappe,
   con «Prevista», «Valore» e «Fattura».
3. Premi «Completata: fattura» sulla riga della tappa. Nasce la fattura in bozza e nei messaggi del progetto resta una
   nota. Controllala ed emettila.

Ogni tappa si fattura una volta sola: se la sua fattura si annulla, il pulsante ricompare. Le tappe insieme non possono
valere più dell'«Importo a corpo (€)», e quelle in percentuale lo vogliono: se no le condizioni non si salvano e il
messaggio dice che cosa correggere. Una tappa da 0 € non si fattura.

> **Esempio.** Progetto da 20.000 €: «Analisi consegnata» al 30% e «Rilascio» al 70%. Consegnata l'analisi, premi
> «Completata: fattura» e nasce la fattura da 6.000 €.

### Registrare le ore su un ticket {permesso: timesheet.add_rigaore}

1. Apri il ticket: la sezione «Ore sul ticket» mostra le ore già registrate.
2. Scrivi le «Ore» (per esempio 1,5) e «Cosa hai fatto» e premi «Registra»; oppure premi «▶ Avvia il cronometro» e
   fermalo quando hai finito. Le ore vanno nel timesheet, sul progetto del ticket.

Il ticket deve essere collegato a un progetto: lo vedi in «Progetto», nella sezione «Assistenza» del ticket. Se il
contratto di assistenza del cliente ha un «Monte ore incluso», le ore si scalano da lì nell'ordine in cui sono
registrate: quelle comprese nel monte non si fatturano, quelle oltre sì. Il contratto è quello valido nel giorno delle
ore: un'ora registrata con una data passata va sul contratto valido quel giorno, anche se ora è scaduto. Una
registrazione con una data passata arriva per ultima e non toglie ore del monte a quelle registrate prima. Le ore
senza «Fatturabile» non consumano il monte.
In «Fattura le ore» una registrazione coperta solo in parte ha accanto «in parte nel monte ore».

> **Esempio.** Contratto «Premium 2026» con 40 ore incluse: dopo 38 ore di ticket ne restano 2. Un intervento da 3 ore
> ne prende 2 dal monte, e 1 ora va da fatturare.

### Capire se un progetto rende {permesso: commesse.view_condizioni}

Apri la scheda del progetto e guarda la sezione «Redditività»:

- **Ricavi**: il fatturato (l'imponibile delle fatture emesse del progetto, meno le loro note di credito) più ciò che
  resta da fatturare: le ore nei progetti a ore, le tappe non ancora fatturate in quelli a tappe, la parte del valore
  non ancora fatturata in quelli a corpo. Una fattura in bozza conta tra «Da fatturare» finché non la emetti.
- **Costo delle ore**: tutte le ore lavorate sul progetto, fatturabili o no, ognuna al costo orario che la persona
  aveva quel giorno.
- **Costi esterni e spese**: con l'app Analitica, le fatture ricevute e le note spese imputate alla voce collegata al
  progetto (vedi [la guida di Analitica](guida:analitica#collegare-una-voce-a-un-progetto)). Se la voce ha un
  budget, la sezione mostra il margine previsto dal più recente e quello a fine periodo, al ritmo di finora.
- **Margine**: i ricavi meno tutti i costi. **Margine %**: il margine diviso i ricavi. Sotto, la barra divide i
  ricavi in «Fatturato» e «Da fatturare», e la tabella dice le ore di ogni persona e, a chi vede i costi orari, il
  loro costo.

> **Esempio.** Ricavi 10.000 € (8.000 fatturati e 2.000 di ore da fatturare), costo delle ore 6.000 €, la fattura di
> un grafico da 1.000 € imputata al progetto: margine 3.000 €, Margine % 30%.

#### Far contare una fattura fatta a mano {permesso: commesse.change_condizioni}

Una fattura fatta direttamente in [Fatture](url:fatturazione:fatture_lista) non conta per nessun progetto. In fondo
alla sezione «Redditività» sceglila e premi «Collega al progetto»: l'elenco propone le fatture emesse del cliente del
progetto che non sono ancora su un progetto, senza le note di credito.

## Chiedilo ad Ada {app: ai}

Ada legge le condizioni dei progetti: come si fattura ogni progetto, tariffa oraria, importo a corpo, pagamento e IVA.
Quando apre le condizioni di un progetto vede anche le tariffe delle persone e le tappe, ma non se una tappa è già
fatturata. I costi orari li legge solo se tu puoi vederli. Ricavi, margini e ore da fatturare non li legge: li trovi
nella sezione «Redditività», in [Portafoglio](url:commesse:portafoglio) e in [Da fatturare](url:commesse:da_fatturare).

> **Esempio.** «Quali progetti si fatturano a corpo?» · «Qual è la tariffa oraria del progetto Portale Rossi?» · «Che
> tappe ha il progetto Portale Rossi e quando sono previste?» · «Da quando vale il costo orario di Anna?»

## Per chi amministra {permesso: commesse.add_costoorario}

### Costi orari

Il costo orario è quanto costa all'azienda un'ora di lavoro di una persona: lo calcoli tu, per esempio dividendo il
costo annuo della persona per le ore che lavora in un anno.

1. Apri [Costi orari](url:commesse:costi_lista) e premi «Nuovo».
2. In «Costo» scegli la «Persona», scrivi il «Costo orario (€)» e la data «In vigore dal» (di partenza oggi).
3. Premi «Salva».

Quando un costo cambia non correggere quello vecchio: aggiungi una riga con la data da cui vale il nuovo. Ogni ora
conta al costo in vigore il giorno in cui è stata lavorata, così i margini passati non cambiano. Le ore di chi non ha
un costo orario contano zero, e il margine viene più alto del vero. Gli stessi costi valgono per la riga «Costo delle
ore (dal timesheet)» dei budget di Analitica.

> **Esempio.** Anna costa 30 €/h dal 1° gennaio e 33 €/h dal 1° luglio: le sue ore di marzo contano 30 €, quelle di
> settembre 33 €.

### Fatturare solo le ore approvate {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Commesse»: **Fattura solo le ore approvate**. Di partenza è spenta;
accesa, le ore non ancora approvate non compaiono tra quelle da fatturare e non contano nei ricavi da fatturare. Vale
per l'azienda in cui lavori. Le ore si approvano in [Ore](url:timesheet:ore_lista) con «Approva».

### L'avviso sul monte ore

Quando le ore fatturabili dei ticket arrivano all'80% e poi al 100% del monte ore di un contratto, AdaBox manda
un'email (una volta per soglia) ai responsabili dell'assistenza e dei progetti che in
[Supporto dei progetti](url:assistenza:supporto_lista) usano quel contratto: scritto in «Contratto» o, con «Contratto»
vuoto o scaduto, perché è quello valido del cliente del progetto. Se non c'è nessuno a cui mandarlo, l'avviso aspetta
e parte quando c'è. Il testo è il modello «Avviso interno sul monte ore», in [Modelli email](url:automazioni:modelli).

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Commesse decide che cosa si fa.

- **Sola lettura** e **Lavoro**: vedono Da fatturare, Portafoglio, le condizioni e, nei progetti che possono vedere,
  la sezione «Redditività» con le ore di ogni persona. Non vedono i costi orari, né la pagina né il costo di ogni
  persona.
- **Responsabile**: può fare tutto nell'app e crea le fatture in bozza. Per emetterle serve anche la Fatturazione, per
  registrare le ore sui ticket il Timesheet.

All'installazione tutte le persone attive ricevono il livello «Lavoro».
