Con Analisi raccogli in pagine i grafici e gli indicatori (KPI) che ti servono. Le pagine sono schede della
[Dashboard](url:core:dashboard), accanto a quelle delle app. Un grafico salvato non è una fotografia: si ricalcola con i
dati di adesso, sempre con i permessi di chi lo guarda.

> **Esempio.** Vuoi tenere d'occhio le ore lavorate su ogni progetto. In Statistiche premi «Nuovo grafico», scegli la
> vista «Ore», la misura «Somma di ore», in «Raggruppa per» scegli progetto e come forma «Barre». In «Pagina» scegli
> «Nuova pagina…», scrivi Progetti e premi «Salva il grafico»: la pagina Progetti compare nella Dashboard, in «Le mie
> dashboard», con il grafico delle ore registrate fino a quel momento.

## Le pagine

- [Statistiche](url:grafici:pagine): la scheda della Dashboard da cui si parte. In «Le tue pagine» ci sono le pagine
  che hai creato tu o che ha preparato Ada, con quanti grafici hanno; «Nuova pagina» ne crea una vuota. «Schede delle
  app» elenca le schede delle app che hai già aperto, anche quelle nascoste. La «Libreria» ha i tuoi grafici e quelli
  che i colleghi hanno condiviso con te, con «Tipo», «Creato da» («Ada», «Da una lista» o «Costruttore») e
  «Aggiornato»: cercali con «Cerca un grafico…» o scegli «Indicatori», «Grafici» o «Previsioni». Se ne vedono 12, gli
  altri con «Mostra tutti». A destra «Grafici delle app» porta alle viste Grafico delle liste, «Condivise con te» alle
  pagine che i colleghi hanno condiviso con te e «Apri la chat» ad Ada. In alto ci sono «Grafici salvati» e «Nuovo
  grafico».
- [Grafici salvati](url:grafici:salvati_lista): l'elenco dei grafici che hai salvato tu (quelli condivisi con te sono
  solo nella Libreria), con «Titolo», «Tipo», «Origine» («Chiesto ad Ada», «Dalla vista Grafico» o «Costruttore») e
  «Dati aggiornati il». Si cerca per titolo, si filtra e si raggruppa per tipo e per origine. Qui non si crea un
  grafico: per vederlo disegnato, cambiarlo o condividerlo aprilo dalla «Libreria» di Statistiche. Dalla scheda di un
  grafico, «Modifica» cambia solo il «Titolo» e «Aggiorna ogni (ore)» (al massimo 720, cioè un mese); «Elimina» lo
  toglie anche dalle tue pagine.

In cima alla Dashboard e a ogni pagina di Analisi c'è la riga delle schede: «Dashboard», «Statistiche», «Le mie
dashboard» (le tue pagine e, sotto «Condivise con te», quelle dei colleghi), le schede delle app che hai personalizzato
(fino a tre, più quella aperta) e «Altre schede», con le altre app divise per area. «Nuova pagina», in fondo, crea una
pagina vuota. Ogni app con degli indicatori (Vendite, CRM, Helpdesk…) ha la sua scheda, con i suoi KPI e grafici di
partenza: è solo tua, e la personalizzi come le tue pagine.

Una pagina mostra i suoi widget in una griglia. In alto, nelle tue pagine, ci sono «Nuovo grafico», «Aggiungi widget»,
«Personalizza», «Aggiorna» e il menu [[icona icon-more|Altre azioni sulla pagina]], con titolo, icona, ordine,
condivisione ed «Elimina pagina» (i grafici restano nella Libreria); in quelle condivise con te c'è solo «Aggiorna»,
e così nelle tue se non puoi disporre le pagine (con «Sola lettura»). Ogni grafico ha il titolo, che cosa calcola,
l'ora dei numeri («dati delle …»; se non si riescono a calcolare, c'è l'errore), [[icona icon-refresh|Aggiorna]] e il
menu [[icona icon-more|Azioni]]: «Aggiorna ora», «Tipo», «Modifica la query», «Chiedi ad Ada», «Apri in grande»,
«Aggiungi ad altre pagine», «Condividi», «Scarica CSV», «Scarica PNG» e «Vai alla chat» o «Vai alla vista», da dove è
nato. «Tabella» mostra i numeri sotto il grafico. Un clic su una barra o su una fetta apre la lista filtrata su quei
record, quando la lista ha quel filtro («clic su una categoria: lista filtrata»).

«Apri in grande» apre la pagina del grafico: il grafico con la tabella dei numeri, «Aggiorna», «CSV» e «PNG»; a lato
«In quali pagine» e, sui tuoi grafici, «Condividi con» e «Impostazioni», con «Titolo», «Ricalcolo automatico»,
«Modifica la query» ed «Elimina grafico». Un grafico di un collega lo vedi con i numeri che i tuoi permessi
consentono: lo aggiorni e lo scarichi, ma non lo cambi; se l'ha condiviso con te, lo metti anche nelle tue pagine.
Uno che vedi solo in una sua pagina condivisa invece no: nelle tue pagine non comparirebbe, e «In quali pagine» non
c'è. Grafici e pagine si trovano anche con **Cerca ovunque**, nella barra in alto.

## Come si fa

### Costruire un grafico o un KPI {permesso: grafici.add_grafico}

1. In [Statistiche](url:grafici:pagine) premi «Nuovo grafico». Se lo premi in una pagina (c'è se puoi disporre le
   pagine), nella «Pagina» trovi già scelta quella.
2. In «Vista» scegli i dati (le liste delle app che puoi vedere) e in «Misura» che cosa contare: «Numero di record», o
   la somma o la media di un importo o di una quantità.
3. Scegli la forma: «Barre», «Barre orizzontali», «Linee», «Area», «Torta» o «KPI». Per un grafico scegli in
   «Raggruppa per» un campo, o una data per mese, settimana, anno o giorno; poi quante «Categorie» mostrare e, se vuoi,
   «Ordina per valore».
4. Se serve, restringi i dati con i «Filtri» della lista e scrivi un «Obiettivo (facoltativo)»: sul grafico è una
   linea, sul KPI una barra con la percentuale raggiunta.
5. L'«Anteprima» si ridisegna a ogni scelta. Scrivi il «Titolo» (vuoto, lo scrive AdaBox da che cosa calcola), scegli
   la «Pagina» («Dashboard», una tua pagina, la scheda di un'app, «Nuova pagina…» o «Solo in libreria») e il
   «Ricalcolo automatico». Le pagine che hai già, con le schede delle app e la dashboard di un'area di lavoro, ci sono
   se puoi disporre le pagine, «Nuova pagina…» se puoi crearle; lo stesso vale per la «Pagina» di «Salva in Analisi».
6. Premi «Salva il grafico». AdaBox apre la pagina scelta (con «Solo in libreria», il grafico) e conferma con
   «Grafico «…» salvato in «…».».

Un «KPI» è un numero solo. Con un «Campo data del periodo» e un «Periodo» (giorno, settimana, mese o anno) mostra il
valore del periodo in corso, la variazione in percentuale rispetto allo stesso tratto del periodo prima e l'andamento
degli ultimi 12 periodi; con «Nessuno: solo il totale» mostra il totale. Il periodo in corso conta fino a oggi, e così
il confronto: il 9 del mese, dal 1° al 9 del mese scorso; di mercoledì, da lunedì a mercoledì della settimana scorsa;
per l'anno, dal 1° gennaio allo stesso giorno dell'anno scorso. Sotto il numero la card lo dice, per esempio «questo
mese · stessi giorni del mese scorso».

Se l'azienda ha il servizio di previsione, tra le forme c'è anche «Previsione»: dalla storia di un campo data (almeno 6
periodi, quello in corso escluso) prevede i prossimi 3, 6, 12 o 24 periodi, con la mediana e la fascia 10–90 %. Con
«Raggruppa per» fa una riga per gruppo (prodotto, cliente…), per i «Primi» che scegli. Chi lavora per più aziende ha
anche «Aziende»: con «Tutte le mie aziende (consolidato)» i valori delle aziende si sommano.

#### Da una lista

1. Apri la vista Grafico di una lista (in Statistiche, «Grafici delle app»), scegli tipo, misura e raggruppamento e
   metti i filtri che ti servono.
2. Premi «Salva in Analisi», correggi il «Titolo» se vuoi e scegli la «Pagina».
3. Premi «Salva». Il grafico tiene i filtri del momento, e AdaBox apre la pagina scelta (con «Solo in libreria»,
   Statistiche).

#### Dalla chat {app: ai}

Sotto un grafico o una tabella di Ada premi [[icona icon-bar-chart|Salva in Analisi]], come spiega la
[guida della Chat](guida:ai#salva-in-analisi). Nella chat di un'area di lavoro la prima scelta è la dashboard
dell'area: la vedono e la dispongono tutti i suoi membri, ognuno con i numeri che i suoi permessi consentono.

### Mettere un grafico in una pagina {permesso: grafici.change_pagina}

1. Apri la pagina e premi «Aggiungi widget»: si apre «Aggiungi alla pagina», con i grafici della Libreria e i KPI e i
   grafici delle app che non sono già sulla pagina. Cerca con «Cerca un widget…» e premi quello che vuoi; «Crea un
   grafico nuovo» apre il costruttore.
2. Per metterli in ordine premi «Personalizza»: trascina i riquadri o usa le frecce, «⤢» cambia la larghezza e «×»
   toglie il grafico dalla pagina (resta nella Libreria e nelle altre pagine). Le modifiche si salvano da sole.

Puoi anche partire da un grafico della tua Libreria: nel menu [[icona icon-more|Azioni]] premi «Aggiungi ad altre
pagine», spunta in «In quali pagine» le pagine che vuoi, anche «Dashboard», e premi «Salva le pagine». Lo stesso
grafico può stare in più pagine. Nella [Dashboard](url:core:dashboard) i tuoi grafici sono anche tra quelli di
«Aggiungi widget» (vedi [la guida di AdaBox](guida:adabox#la-dashboard)).

Nella scheda di un'app che hai personalizzato c'è anche «Ripristina»: rimette i KPI e i grafici di partenza dell'app,
senza chiedere conferma. Le tue pagine non hanno una disposizione di partenza, e lì «Ripristina» non c'è.

### Cambiare tipo, periodo e filtri {permesso: grafici.change_grafico}

Sui tuoi grafici, nella pagina o aperti in grande:

- **Tipo**: nel menu [[icona icon-more|Azioni]], in «Tipo», scegli «Barre», «Barre orizzontali», «Linee», «Area» o
  «Torta»: il grafico si ridisegna subito e resta così. KPI, previsioni e tabelle non cambiano tipo.
- **Periodo**: sui grafici che hanno una data, i pulsanti «Mese», «Trimestre» e «Anno» tengono solo i dati del periodo
  in corso, «Anno scorso» quelli dell'anno prima; «Sempre», dove c'è, toglie il periodo. «Confronta» aggiunge lo
  stesso periodo un anno prima (non sulle torte).
- **Filtri**: «Filtra» apre un menu per ogni filtro, con i valori che ci sono nei dati. Il filtro scelto compare
  accanto, e la «×» lo toglie.
- **La query**: «Modifica la query» riapre il costruttore con le scelte del grafico; cambi quello che serve e premi
  «Salva le modifiche». Il resto resta com'è, anche quello che il costruttore non mostra: i filtri e la ricerca messi
  da Ada, i filtri scelti con «Filtra», il periodo e «Confronta». Il costruttore li elenca sotto i «Filtri» («Restano
  anche, senza comparire qui») e l'«Anteprima» ne tiene già conto. Se cambi vista, i filtri e la ricerca della vista
  di prima non valgono più: AdaBox li toglie e te lo dice dopo il salvataggio; lo stesso fa con il periodo e il
  confronto se il grafico non è più raggruppato per una data. Sui grafici che Ada fa sulle misure dell'azienda
  (fatturato, ordinato…) e sulle tabelle salvate dalla chat «Modifica la query» non c'è; sulle previsioni c'è finché
  l'azienda ha il servizio di previsione.

Il grafico è uno solo: quello che cambi vale in tutte le pagine in cui sta, anche per i colleghi con cui l'hai
condiviso. Il titolo e il «Ricalcolo automatico» si cambiano in «Impostazioni», nella pagina del grafico, con «Salva».

### Tenere aggiornati i numeri

Un tuo grafico tiene gli ultimi numeri calcolati, con la loro ora. Quando apri una pagina, i grafici con numeri più
vecchi di 15 minuti (o di quanto ha scelto l'azienda) si ricalcolano; [[icona icon-refresh|Aggiorna]] e «Aggiorna ora»
lo fanno subito, e «Aggiorna» in alto lo fa per tutti i tuoi grafici della pagina. Con il «Ricalcolo automatico»
(«Ogni ora», «Ogni 6 ore», «Ogni giorno» o «Ogni settimana»), che scegli nel costruttore o nelle «Impostazioni» del
grafico, AdaBox lo ricalcola anche da solo, con i tuoi permessi. I grafici dei colleghi invece si calcolano ogni volta
che li apri.

I numeri tenuti da parte valgono per l'azienda in cui sono stati calcolati: se lavori per più aziende, dopo il cambio
di azienda un tuo grafico si ricalcola per quella, anche in «Scarica CSV». Il «Ricalcolo automatico» lavora
nell'azienda in cui hai aperto o salvato il grafico l'ultima volta (se non ci lavori più, nella tua azienda
predefinita).

### Condividere con i colleghi {permesso: grafici.change_grafico}

#### Una pagina {permesso: grafici.condividi_pagina}

1. Apri la pagina e, nel menu [[icona icon-more|Altre azioni sulla pagina]], vai a «Condividi».
2. Scegli «Tutta l'azienda», oppure «Solo alcuni ruoli o gruppi» e spunta i ruoli (o, in «Gruppi dei moduli», i
   gruppi).
3. Premi «Salva la condivisione». Con «Solo io» la pagina torna solo tua.

I colleghi la trovano in «Le mie dashboard», sotto «Condivise con te», e in Statistiche. Vedono i tuoi grafici con i
numeri che i loro permessi consentono, ma non cambiano la pagina. Si condividono le pagine che hai creato, non le
schede delle app.

#### Un grafico {permesso: grafici.change_grafico}

1. Nel menu [[icona icon-more|Azioni]] del grafico premi «Condividi».
2. In «Condividi con» spunta i colleghi e premi «Salva la condivisione».

Lo trovano nella loro Libreria, con i numeri che i loro permessi consentono, e lo possono mettere nelle loro pagine;
non lo modificano. Chi ha un'email riceve un messaggio con il link. L'elenco ha i colleghi attivi dell'azienda in cui
lavori, senza gli utenti esterni.

#### Per email, a scadenza {permesso: core.add_reportpianificato}

1. Nel menu [[icona icon-more|Altre azioni sulla pagina]] di una tua pagina premi «Invia per email periodicamente…».
2. Si apre un report pianificato con la pagina già scelta, in PDF: scegli la frequenza, il giorno e l'ora, scrivi i
   destinatari e salva.

Il PDF ha i grafici disegnati, i KPI come numeri e le tabelle, calcolati al momento dell'invio con i tuoi permessi.

### Personalizzare la scheda di un'app {permesso: grafici.change_pagina}

1. Apri la scheda dell'app dalla riga delle schede: quelle che non sono in vista stanno in «Altre schede».
2. Premi «Personalizza» e «Aggiungi widget», come in ogni pagina: puoi mettere anche i tuoi grafici. Una scheda
   personalizzata resta in vista nella riga (fino a tre).
3. Nel menu [[icona icon-more|Altre azioni sulla pagina]] puoi cambiarle il titolo e premere «Salva».

Per toglierla dalla riga premi «Nascondi questa scheda», nello stesso menu. La ritrovi in Statistiche, in «Schede delle
app»: «Mostra» la rimette.

## Chiedilo ad Ada {app: ai}

Ada legge le pagine di Analisi che vedi, le tue e quelle condivise con te, con i numeri calcolati in quel momento con i
tuoi permessi: i KPI, i grafici salvati con che cosa calcolano e le previsioni. Le può commentare anche in
un'attività pianificata.

> **Esempio.** «Riassumimi la pagina Direzione» · «Com'è andato il mese nei KPI della scheda Vendite?» · «Fammi una
> dashboard delle vendite» · «Salva questo grafico nella pagina Direzione»

### Farle preparare grafici e pagine {permesso: grafici.add_grafico}

- **Un grafico o un KPI**: dopo un grafico o una tabella della chat, oppure dicendo che cosa vuoi, chiedile di
  salvarlo in Analisi. Ada mostra il titolo, che cosa calcola, il tipo e dove andrà, e lo salva quando premi
  «Conferma». Se la pagina che nomini non c'è, la crea, se puoi creare pagine; in una pagina che hai già, nella scheda
  di un'app o nella dashboard dell'area di lavoro lo mette se puoi disporre le pagine.
- **Una dashboard**: se puoi creare pagine, con «Fammi una dashboard delle vendite» Ada prepara una pagina nuova con
  2–8 pezzi, prima gli indicatori e poi i grafici, calcolati subito con i tuoi permessi; quelli senza dati li toglie e
  ti dice perché. Nella scheda di conferma ogni pezzo ha la sua spunta: togli quelli che non vuoi e premi «Conferma».
  Il titolo deve essere nuovo: se hai già una pagina con quel nome, Ada te lo dice.
- **Una pagina vuota**: Ada la crea dopo la tua conferma.

### Fartelo spiegare {permesso: askada.add_domanda}

Nel menu [[icona icon-more|Azioni]] di un grafico, «Chiedi ad Ada» apre la finestra di Chiedi ad Ada con la domanda già
scritta: «Spiegami «…»: cosa dice e cosa mi conviene guardare.». Premi «Chiedi»: Ada risponde con i numeri della
pagina che hai davanti.

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Analisi»:

- **Dati dei grafici ricalcolati dopo (minuti)**: quando qualcuno apre una pagina, i suoi grafici con numeri più
  vecchi di così si ricalcolano; quelli più recenti mostrano i numeri già calcolati. «Aggiorna ora» ricalcola sempre.
  Di partenza è 15. Vale per tutte le aziende.

### Il ricalcolo automatico {permesso: core.change_pianificazione}

In «Impostazioni», «Lavori pianificati», il lavoro «Ricalcolo dei grafici di Analisi» passa ogni 15 minuti e
ricalcola i grafici con un «Ricalcolo automatico» scaduto, al massimo 200 per volta, ognuno con i permessi di chi
l'ha creato, nell'azienda dei suoi ultimi numeri (o nella sua predefinita, se lì non lavora più); quelli delle persone
disattivate no, e non occupano quei 200 posti. Un grafico che non si riesce a calcolare tiene i numeri di prima, con
la loro ora, e riprova una scadenza dopo il tentativo. «Fallo adesso» lo lancia subito; «Spegni» lo ferma, e finché
non lo riaccendi i grafici si ricalcolano solo quando qualcuno li apre.

### Chi può fare che cosa {permesso: auth.change_user}

In «Utenti e ruoli» il livello del ruolo per Analisi decide che cosa si fa. Pagine e grafici sono personali: a ogni
livello ognuno vede i suoi e quelli che i colleghi gli condividono.

- **Sola lettura**: vede Statistiche, le schede delle app, le pagine e i grafici condivisi con lui; li aggiorna e li
  scarica. Non crea pagine né grafici, non dispone le schede e non mette grafici nelle pagine: «Aggiungi widget»,
  «Personalizza», il menu della pagina e «In quali pagine» non ci sono.
- **Lavoro**: crea pagine e grafici (con il costruttore, da una lista o con Ada), li dispone, li cambia e li elimina;
  condivide i suoi grafici con i colleghi. Non condivide le pagine.
- **Responsabile**: in più condivide le sue pagine con tutta l'azienda o con ruoli e gruppi: è il permesso «Può
  condividere una pagina con tutta l'azienda».

All'installazione tutte le persone attive ricevono il livello «Lavoro», tranne chi ha un ruolo: per loro vale il
livello del ruolo.
