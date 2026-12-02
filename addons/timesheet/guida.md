Con il Timesheet registri le ore che lavori sui progetti e sui compiti: una settimana alla volta, con il cronometro o
una riga a mano. Chi è responsabile le approva e le vede per progetto e per persona; con le Commesse le ore diventano
fattura.

> **Esempio.** Lunedì lavori 3 ore sul compito «Pagina contatti» del progetto Portale. In Settimana scrivi 3 nella
> casella del lunedì e premi «Salva la settimana»: nella scheda del compito, la sezione «Ore» mostra «3,00 h
> registrate su 10,00 h previste».

## Le pagine

- [Settimana](url:timesheet:settimana): «La mia settimana», una griglia con i tuoi compiti sulle righe e i giorni, da
  lunedì a domenica, sulle colonne. Ci sono i compiti aperti assegnati a te nei progetti attivi, anche in quelli di
  cui non sei membro, e quelli su cui hai già ore in quella settimana. I compiti con sottocompiti non ci sono, perché
  le ore vanno sui sottocompiti; se uno ha già ore tue in quella settimana compare con le caselle bloccate.
  «‹ Precedente», «Questa settimana» e «Successiva ›» cambiano settimana. «Totale del giorno» e il totale in alto
  contano tutte le tue ore, anche quelle registrate senza compito.
- [Ore](url:timesheet:ore_lista): le righe di ore, con «Data», «Utente», «Progetto», «Compito», «Descrizione», «Ore»,
  «Fatturabile» e «Stato»: «Da approvare», «Approvata» o «Fatturata». In fondo c'è il totale delle ore. Se non hai il
  permesso di vedere le ore di tutti, vedi solo le tue, sui progetti che vedi. «Raggruppa per» le divide per progetto,
  utente, compito o mese; ci sono anche le viste «Calendario» e «Pivot».
- [Grafico](url:timesheet:ore_grafico): le ore in un grafico a barre, a torta o a linee, per progetto, per utente o per
  mese. Misura la somma delle ore o il numero di righe.

Nella scheda di un compito, la sezione «Ore» mostra le ore registrate su quelle previste, con «▶ Avvia il cronometro»
e «Registra ore»; su un compito con sottocompiti c'è invece «Le ore si registrano sui sottocompiti». Nella scheda di un progetto, la sezione «Ore» mostra le ore registrate e quelle fatturabili;
«Dettaglio per persona» apre le ore del progetto divise per persona. Le tue ore della settimana, di oggi e del mese
sono anche tra i numeri della [Dashboard](url:core:dashboard).

Se nell'ultimo mese hai registrato ore e nell'ultimo giorno lavorativo no, [Il mio riepilogo](url:riepilogo:pagina) te
lo ricorda nella sezione «Da fare». Non contano sabato, domenica e festività, né i giorni di ferie o di un'altra
assenza approvata per tutta la giornata in Personale. Lo Smart working e gli altri tipi di assenza con «È lavoro»
invece contano: quel giorno le ore si registrano.

## Come si fa

### Registrare le ore della settimana {permesso: timesheet.add_rigaore}

1. Apri [Settimana](url:timesheet:settimana). Per un'altra settimana usa «‹ Precedente» e «Successiva ›».
2. Nella riga del compito scrivi le ore nella casella del giorno: «2,5» sono due ore e mezza. Svuotare una casella
   cancella le ore di quel giorno su quel compito.
3. Premi «Salva la settimana». AdaBox conferma con «Ore della settimana salvate».

Ogni casella va da 0 a 24 ore, e le ore di un giorno, tutte insieme, non superano 24. Le caselle con ore approvate o
fatturate non si scrivono. Quando alzi una casella, la differenza diventa una riga nuova con descrizione «Dalla
settimana» e «Fatturabile» acceso; quando la abbassi, le ore si tolgono prima dalle righe «Dalla settimana», poi dalle
altre. Le righe che ci sono tengono descrizione e «Fatturabile». Le ore registrate su un ticket non si tolgono da qui:
si tolgono dal ticket. Se ti serve una descrizione o una riga non fatturabile, registrala da
[Ore](url:timesheet:ore_lista).

Se la griglia è vuota non hai compiti aperti assegnati nei progetti attivi: le ore senza compito si registrano da
[Ore](url:timesheet:ore_lista).

### Usare il cronometro {permesso: timesheet.add_rigaore}

1. Apri il compito su cui lavori, in un progetto attivo, e nella sezione «Ore» premi «▶ Avvia il cronometro».
2. Nella barra in alto compare il tempo che scorre, con «Ferma». Il cronometro continua anche se cambi pagina o chiudi
   AdaBox.
3. Quando hai finito premi «Ferma». Le ore si registrano nel giorno in cui hai avviato il cronometro, arrotondate per
   eccesso al quarto d'ora (o come ha scelto l'azienda), con descrizione «Dal cronometro». AdaBox conferma con
   «Registrate … ore su …».

Gira un cronometro alla volta: se ne avvii un altro, quello di prima si ferma e salva le sue ore. Se con quelle ore il
giorno supererebbe 24, o se intanto il compito ha avuto dei sottocompiti, AdaBox avvisa con «Ore non salvate (… h):
…», il cronometro si azzera e le ore vanno inserite a mano.

> **Esempio.** Avvii il cronometro alle 9:00 e lo fermi alle 9:50: con l'arrotondamento al quarto d'ora si registra
> 1 ora.

#### Dal ticket {app: commesse}

Nella scheda di un ticket collegato a un progetto, la sezione «Ore sul ticket» ha anche «▶ Avvia il cronometro»: le
ore, quando lo fermi, finiscono sul ticket con descrizione «Ticket …» (se il compito del ticket ha dei sottocompiti,
restano sul ticket e sul progetto senza compito). Lì puoi anche scrivere le ore a mano, in «Ore» e
«Cosa hai fatto», e premere «Registra». Come si scalano dal monte ore del contratto lo spiega la
[guida delle Commesse](guida:commesse#registrare-le-ore-su-un-ticket).

### Registrare una riga a mano {permesso: timesheet.add_rigaore}

1. In [Ore](url:timesheet:ore_lista) premi «Nuovo», oppure premi «Registra ore» nella scheda del compito: progetto e
   compito sono già scelti.
2. Scegli la «Data» (è proposta oggi), le «Ore» (da 0,01 a 24), il «Progetto» e, se vuoi, il «Compito». Nel «Progetto»
   ci sono i progetti attivi che vedi, più quelli dove hai compiti assegnati (lì solo su quei compiti), e il compito
   deve essere di quel progetto. Nel «Compito» non ci sono i compiti con sottocompiti: le ore vanno su uno di quelli
   («… ha dei sottocompiti: registra le ore su uno di quelli»). Una riga registrata prima su un compito che poi ha
   avuto dei sottocompiti resta dov'è e si può ancora correggere.
3. Scrivi la «Descrizione» e togli la spunta a «Fatturabile» se quelle ore non vanno fatturate al cliente.
4. Premi «Salva».

Una riga «Da approvare» si corregge con «Modifica» e si cancella con «Elimina»; una riga «Approvata» o «Fatturata» no.

#### Per un collega {permesso: timesheet.vedi_tutte_ore}

Chi può vedere e registrare le ore di tutti ha anche il campo «Utente»: scegli la persona per cui registri. Vuoto vuol
dire te.

### Approvare le ore {permesso: timesheet.approva_ore}

1. Apri [Ore](url:timesheet:ore_lista) e filtra le righe: per esempio «Progetto», «Utente» e, in «Approvata», «No».
2. Spunta le righe e, accanto a «Sulle righe selezionate:», premi «Approva». AdaBox dice quante righe ha approvato.
3. Le righe diventano «Approvata»: non si cambiano e non si cancellano più, nemmeno dalla settimana.
4. Per correggerne una, spuntala e premi «Riapri»: torna «Da approvare». Le righe «Fatturata» non si riaprono.

Per approvare le ore dei colleghi devi poterle vedere: serve anche il permesso di vedere le ore di tutti. Il livello
«Responsabile» del Timesheet li ha tutti e due.

### Dalle ore alla fattura {app: commesse}

Le ore «Fatturabile» dei progetti che si fatturano a ore compaiono in [Da fatturare](url:commesse:da_fatturare). Quando
entrano in una fattura diventano «Fatturata» e non si cambiano più; se la fattura si annulla, si elimina o si storna per
intero con una nota di credito, tornano da fatturare. Se nelle impostazioni delle Commesse è acceso «Fattura solo le
ore approvate», entrano solo le righe approvate. Il resto è nella
[guida delle Commesse](guida:commesse#fatturare-le-ore-lavorate).

## Chiedilo ad Ada {app: ai}

Ada legge le righe di ore che puoi vedere: le tue, o quelle di tutti se hai il permesso di vederle. Conosce data,
persona, progetto, compito, descrizione, ore, se sono fatturabili e se sono approvate o già fatturate.

> **Esempio.** «Quante ore ho registrato questa settimana?» · «Quante ore abbiamo lavorato sul progetto Portale questo
> mese, per persona?» · «Quante ore non fatturabili abbiamo registrato a novembre?» · «Su quali compiti ho lavorato
> ieri?»

### Farle registrare le ore {funzione: ai.scritture} {permesso: timesheet.add_rigaore}

Puoi chiederle anche di registrare delle ore, per esempio «Registra 2 ore di oggi sul compito Pagina contatti del
progetto Portale»: Ada prepara la riga e la salva solo quando confermi.

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Timesheet»:

- **Arrotonda il cronometro ai minuti**: quando fermi il cronometro, le ore si arrotondano per eccesso a questo multiplo
  di minuti. Di partenza è 15, cioè al quarto d'ora; 0 vuol dire al minuto. Vale per l'azienda in cui lavori e non
  cambia le ore già registrate.

### Chi può fare che cosa {permesso: auth.change_user}

In «Utenti e ruoli» il livello del ruolo per il Timesheet decide che cosa si fa. All'installazione tutti gli utenti
attivi possono registrare le proprie ore.

- **Sola lettura**: vede le proprie ore e il grafico, non registra nulla.
- **Lavoro**: registra le proprie ore (dalla settimana, con il cronometro o a mano) e le corregge finché non sono
  approvate o fatturate.
- **Responsabile**: in più vede e registra le ore di tutti, le approva e le riapre. Sono i permessi «Può vedere e
  registrare le ore di tutti» e «Può approvare e riaprire le ore».
