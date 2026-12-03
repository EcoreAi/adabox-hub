Con Qualità collaudi il software dei tuoi progetti prima di consegnarlo: scrivi i casi di test, li esegui uno alla
volta su un ambiente di prova e segni com'è andata. Da un caso fallito apri il difetto, che diventa un compito del
progetto. I controlli sulla merce che entra o esce sono un'altra cosa: stanno nel Magazzino (vedi
[la guida del Magazzino](guida:magazzino#controllare-la-qualita-della-merce)).

> **Esempio.** Per la versione 2.4.0 del progetto Gestionale crei «Collaudo 2.4.0» sull'ambiente Staging: entrano da
> soli i casi attivi del progetto, «Login» e «Stampa ordine». Il login va, la stampa dà un errore: premi «Superato» sul
> primo; sul secondo scrivi «Errore 500» nelle note, premi «Fallito» e poi «Apri difetto». Nel progetto nasce il
> compito «Collaudo: Stampa ordine», con i passi, il risultato atteso e «Errore 500».

## Le pagine

- [Collaudi](url:qualita:collaudi_lista): ogni collaudo è un giro di prove su un progetto, con «Nome», «Progetto»,
  «Rilascio», «Ambiente», «Responsabile», «Stato» («Aperto» o «Concluso») e «Creato il». C'è anche la vista «Kanban»,
  una colonna per stato: le schede non si trascinano. Nella scheda, la sezione «Esecuzione (…% eseguito)» ha la barra
  di avanzamento, l'esito e i conteggi, e il pulsante «Esegui i test» («Vedi gli esiti» quando è concluso, o se non
  puoi segnare gli esiti).
- [Casi di test](url:qualita:casi_lista): le prove da fare, con «Titolo», «Area», «Progetto», «Priorità» e «Attivo».
  «Raggruppa per» le divide per progetto, area o priorità; c'è anche la vista «Pivot».
- [Ambienti](url:qualita:ambienti_lista): dove si prova, con «Nome», «Progetto», «Tipo» («Sviluppo», «Collaudo» o
  «Produzione»), «Indirizzo» e «Versione installata».

Vedi collaudi, casi e ambienti dei progetti di cui sei responsabile o membro, o di tutti se in Progetti puoi vedere
tutti i progetti. Nella scheda di un rilascio la sezione «Collaudi» elenca i collaudi di quella versione, con il loro
esito, e a chi può creare collaudi offre «Nuovo collaudo»; nella scheda di un compito aperto da un collaudo, «Trovato
dal collaudo» porta al caso e mostra il suo esito di oggi, in verde se è «Superato».
I collaudi aperti di cui sei responsabile sono anche in [Il mio riepilogo](url:riepilogo:pagina), nella sezione «Da
fare».

L'esito di un collaudo è:

- «vuoto» se non ha casi;
- «fallito» appena un caso è «Fallito» o «Bloccato», anche se altri sono ancora da fare;
- «in corso» se ci sono casi «Da fare» e nessuno è fallito o bloccato;
- «superato» se almeno un caso è «Superato» e gli altri sono superati o saltati;
- «non eseguito» se tutti i casi sono «Saltato».

I casi «Saltato» restano fuori dal conto: non sono né superati né falliti e non entrano nella percentuale eseguita.
Nella riga dei conteggi si leggono a parte, per esempio «3 superati · 0 falliti · 0 bloccati · 1 da fare su 4 · 1
saltato, fuori dal conto».

## Come si fa

### Scrivere i casi di test {permesso: qualita.add_casotest}

1. In [Casi di test](url:qualita:casi_lista) premi «Nuovo».
2. Scrivi il «Titolo» e scegli il «Progetto». In «Area» scrivi la parte del programma (Ordini, Login, Stampe…): i
   casi si ordinano e si raggruppano per area. Scegli la «Priorità».
3. Scrivi le «Precondizioni», i «Passi», uno per riga (nel collaudo diventano un elenco numerato), e il «Risultato
   atteso».
4. Lascia acceso «Attivo» e premi «Salva».

Un caso con «Attivo» spento non entra nei collaudi nuovi; in quelli che lo hanno già resta. Un caso già entrato in un
collaudo non si elimina, perché se ne andrebbero i suoi esiti: nella sua scheda un avviso dice «Questo caso non si
elimina», e «Elimina», invece di chiedere conferma, ripete il motivo. Per non usarlo più, con «Modifica» togli la
spunta ad «Attivo». Si elimina solo un caso che non è in nessun collaudo. Anche Ada, se le chiedi di eliminarlo,
risponde con lo stesso motivo.

Molti casi insieme si portano da un foglio di calcolo con «Dati», importando un file (vedi
[le basi comuni](guida:adabox#le-liste)). Se scegli di aggiornare quelli che ci sono, AdaBox riconosce un caso dal
«Progetto» e dal «Titolo» insieme: un «Login» del file aggiorna il «Login» dello stesso progetto, e in un progetto che
non ce l'ha diventa un caso nuovo. Per aggiornare servono nel file tutte e due le colonne.

### Preparare un collaudo {permesso: qualita.add_collaudo}

1. In [Collaudi](url:qualita:collaudi_lista) premi «Nuovo». Dalla scheda di un rilascio, «Nuovo collaudo» scrive già
   progetto, rilascio e nome («Collaudo» e la versione).
2. Scrivi il «Nome» e scegli il «Progetto». Se vuoi scegli il «Rilascio» e l'«Ambiente», che devono essere dello
   stesso progetto («Scegli un rilascio dello stesso progetto.»). Se lasci vuoto il «Responsabile», sei tu.
3. Premi «Salva»: nel collaudo entrano da soli tutti i casi attivi del progetto, «Da fare».

Se scrivi altri casi dopo, nella scheda del collaudo premi «Aggiungi i casi nuovi»: AdaBox risponde «Aggiunti … casi.»
o «Nessun caso nuovo da aggiungere.». Se il collaudo non ha casi, la sezione «Esecuzione» lo dice e, a chi può
scrivere i casi, porta a scriverli.

Il «Progetto» si cambia con «Modifica» finché nessun caso ha un esito, delle note o un difetto: escono i casi del
progetto di prima ed entrano quelli attivi del nuovo. Dopo, AdaBox risponde «Il collaudo ha già degli esiti: il progetto
non si cambia.»: per provare un altro progetto crea un collaudo nuovo.

#### L'ambiente {permesso: qualita.add_ambiente}

In [Ambienti](url:qualita:ambienti_lista) premi «Nuovo»: «Nome», «Progetto», «Tipo», l'«Indirizzo» da aprire e la
«Versione installata», un rilascio dello stesso progetto. Nelle «Note» metti accessi e dati di prova, mai password vere.
L'indirizzo compare in cima alla pagina dei test, e si apre con un clic.

### Eseguire i test {permesso: qualita.change_esecuzione}

1. Nella scheda del collaudo premi «Esegui i test». I casi sono uno sotto l'altro, per area: precondizioni, passi e
   «Atteso:».
2. Segui i passi. In «Note (cosa è successo)» scrivi che cosa vedi, soprattutto quando qualcosa non va.
3. Premi l'esito: «Superato», «Fallito», «Bloccato» (non si riesce nemmeno a provare) o «Saltato». Il caso prende il
   tuo nome e l'ora; le note si salvano insieme all'esito.
4. Per rifarlo da capo premi «Azzera»: torna «Da fare».

Ogni pulsante salva solo il suo caso. A collaudo concluso gli esiti non si cambiano: la pagina li mostra, con le
note, finché il collaudo non viene riaperto.

### Aprire un difetto {permesso: progetti.add_compito}

1. Su un caso «Fallito» o «Bloccato» premi «Apri difetto». AdaBox conferma «Difetto «…» aperto.».
2. Nel progetto (e nel rilascio) del collaudo nasce il compito «Collaudo: …» con il titolo del caso. Ha il primo tipo
   di lavoro segnato «È un difetto» in [Tipi di lavoro](url:progetti:tipi_lista) (di partenza «Bug») e priorità «Alta»
   se il caso ha priorità alta, altrimenti «Normale». La descrizione dice da quale collaudo e su quale ambiente viene e
   riporta precondizioni, passi, risultato atteso e le note come «Risultato ottenuto».
3. Sotto il caso compare «Difetto:» con il compito e la sua fase. Il compito non è assegnato a nessuno: assegnalo da
   Progetti, con «Modifica» e «Assegnatari». Chi apre il difetto segue il compito.

Se in [Tipi di lavoro](url:progetti:tipi_lista) nessun tipo è segnato «È un difetto», il compito nasce senza tipo e
AdaBox lo avvisa («Il compito è senza tipo: …»): scegli il «Tipo» da Progetti, con «Modifica».

Ogni caso ha un difetto solo: premendo ancora non ne nasce un altro. Le note cambiate dopo non arrivano nel compito.
Il difetto si apre anche a collaudo concluso. Quando è risolto, se il collaudo è ancora aperto rifai la prova e segna
il nuovo esito: il collegamento al difetto resta.

### Concludere un collaudo {permesso: qualita.change_collaudo}

1. Nella scheda del collaudo premi «Concludi il collaudo». AdaBox chiede conferma e dice quanti casi sono ancora «Da
   fare»: concludendo restano non eseguiti.
2. Conferma: AdaBox risponde «Collaudo concluso: esito …». Nei messaggi del collaudo resta una nota con quanti casi
   sono superati, falliti, bloccati, saltati e non eseguiti.

Un collaudo concluso non si modifica: nella scheda non c'è «Modifica» e gli esiti non si cambiano.

#### Riaprire un collaudo concluso {permesso: qualita.change_collaudo}

Se un collaudo è stato concluso per sbaglio, o va completato, nella sua scheda premi «Riapri il collaudo». AdaBox
risponde «Collaudo riaperto: gli esiti si possono di nuovo cambiare.» e nei messaggi resta una nota con i conteggi del
momento. Per un nuovo giro di prove su un'altra versione, invece, crea un collaudo nuovo.

## Chiedilo ad Ada {app: ai}

Ada legge collaudi, casi di test e ambienti dei progetti che vedi: nome, progetto, rilascio, ambiente, responsabile e
stato dei collaudi; titolo, area, passi, risultato atteso, priorità e «Attivo» dei casi. Non legge gli esiti dei
singoli casi né la percentuale eseguita: li trovi in «Esegui i test».

> **Esempio.** «Quali collaudi sono ancora aperti?» · «Quanti casi di test ha il progetto Gestionale, per area?» ·
> «Su quale ambiente si collauda la versione 2.4.0?» · «Quali casi di priorità alta non sono attivi?»

### Farle scrivere i casi {funzione: ai.scritture} {permesso: qualita.add_casotest}

Puoi chiederle di scrivere un caso di test, per esempio «Scrivi un caso di test per il logout del progetto
Gestionale». Ada prepara il caso e lo salva solo quando premi «Conferma». Allo stesso modo, a chi può, prepara un
collaudo o preme «Aggiungi i casi nuovi», «Concludi il collaudo» e «Riapri il collaudo». Gli esiti dei casi li segni
tu.

## Per chi amministra {permesso: auth.change_user}

Qualità non ha impostazioni proprie: conta il livello del ruolo e, per ciò che si vede, i progetti di cui una persona
è responsabile o membro.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Qualità decide che cosa si fa.

- **Sola lettura**: vede collaudi, casi, ambienti ed esiti. Non segna esiti e non apre difetti: nella scheda del
  collaudo ha «Vedi gli esiti».
- **Lavoro**: in più scrive e corregge i casi di test, segna gli esiti e apre i difetti. Non crea collaudi né
  ambienti (nella scheda del rilascio non ha «Nuovo collaudo») e non preme «Aggiungi i casi nuovi», «Concludi il
  collaudo» né «Riapri il collaudo».
- **Responsabile**: può fare tutto, anche riaprire un collaudo concluso ed eliminare collaudi, ambienti e i casi che
  non sono in nessun collaudo.

Per seguire i difetti aperti serve anche Progetti: il compito si vede e si porta avanti da lì.
