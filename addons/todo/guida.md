Con il To-Do tieni le cose da fare, tue e quelle che dai ai colleghi: ogni attività ha un numero, una scadenza, chi
la deve fare (l'assegnatario), uno stato e, se servono, dei tag. Ogni mattina AdaBox manda a ognuno le sue attività in
scadenza.

> **Esempio.** Lucia crea l'attività «Richiamare Rossi per il preventivo» con scadenza venerdì, assegnatario Marco e
> tag «Cliente». L'attività prende il numero ATT/2026/0042 ed è «Aperta». Da mercoledì, due giorni prima della
> scadenza, Marco riceve ogni mattina l'email «Attività in scadenza: 1». Venerdì, fatta la telefonata, preme «Segna
> fatta».

## Le pagine

- [Attività](url:todo:attivita_lista): le attività in una tabella, con «Titolo», «Numero», «Scadenza», «Assegnatario»
  e «Stato»: «Aperta», «In corso», «Fatta» o «Annullata». In alto ci sono quelle con la scadenza più vicina, prima
  le scadute; quelle senza scadenza sono in fondo. Si filtrano per stato, assegnatario e tag e si cercano per titolo,
  descrizione e numero. «Raggruppa per» le divide per stato, assegnatario o mese di scadenza. Ci
  sono anche le viste «Kanban», «Calendario», «Grafico» e «Pivot».
- [Tag](url:todo:tag_lista): le etichette delle attività, con «Nome», «Colore» e «Azienda». Vedi i tag dell'azienda in
  cui lavori e quelli comuni a tutte, con «Tutte (comune)»: all'inizio «Urgente», «Cliente» e «Interno». I tag comuni
  li cambia o li elimina solo il Global Admin.

Nel «Kanban» c'è una colonna per stato; «Fatta» e «Annullata» partono ripiegate. Ogni scheda mostra numero, tag,
assegnatario e scadenza: «Scade il …», in arancio se mancano 7 giorni o meno, «Scaduta il …» in rosso, oppure «Senza
data». Trascinando una scheda in un'altra colonna cambi lo stato. Il menu in cima a ogni colonna ordina le schede
anche per «Scadenza», «Più recenti» o «Ultimo spostamento». Nel «Calendario» ogni attività sta nel giorno della
scadenza, con il colore del suo stato; premendo il numero di un giorno crei un'attività che scade quel giorno.

Vedi le attività assegnate a te e quelle che hai creato tu, più quelle che non hanno né un assegnatario né un autore.
Chi ha il livello «Responsabile» le vede tutte. Un'attività che crei senza assegnatario, quindi, la vedi solo tu: per
farla vedere a un collega, assegnagliela.

La scheda di un'attività ha le sezioni «Generale», «Classificazione» e «Altre informazioni», dove ci sono
«Numero» e «Creato il». I pulsanti sono «Segna fatta», sulle attività aperte o in corso, e «Scheda attività», che
scarica la scheda in PDF; in fondo ci sono i messaggi, dove restano i cambi di stato, assegnatario e scadenza.
Queste attività non sono quelle pianificate sui documenti (una chiamata a un cliente, un'email da mandare), che
trovi in [Le mie attività](url:core:attivita).

Ogni mattina alle 7:30 chi ha attività «Aperta» o «In corso» assegnate a sé, con la scadenza entro i prossimi due
giorni o già passata, riceve l'email «Attività in scadenza: …» con l'elenco e il link a ognuna. L'email torna ogni
mattina finché l'attività non è fatta o annullata. I giorni di preavviso li sceglie chi amministra. Chi è disattivato
non la riceve, e le attività di un'azienda in cui la persona non lavora più non entrano nell'elenco.

In [Il mio riepilogo](url:riepilogo:pagina) trovi, in «Dall'ultima apertura», le attività che da allora un collega
(o una regola delle Automazioni) ti ha assegnato, anche quelle che esistevano già; quelle che ti assegni da solo non
contano. In «Oggi» ci sono le tue attività in scadenza oggi, in «Da fare» le tue attività scadute. Tra i widget della
[Dashboard](url:core:dashboard) ci sono «da fare», «oggi», «scadute» e il grafico «Attività per stato»: contano
tutte le attività che vedi, non solo le tue.

Le scadenze delle attività non entrano nel Calendario degli appuntamenti (vedi
[la guida del Calendario](guida:calendario#le-pagine)): le vedi nella vista «Calendario» delle attività.

## Come si fa

### Creare un'attività e assegnarla {permesso: todo.add_attivita}

1. In [Attività](url:todo:attivita_lista) premi «Nuovo».
2. In «Generale» scrivi il «Titolo», scegli la «Scadenza» e l'«Assegnatario» tra i colleghi dell'azienda e, se vuoi,
   scrivi la «Descrizione».
3. In «Classificazione» scegli i «Tag» e lo «Stato»: di partenza «Aperta».
4. Premi «Salva». L'attività prende il numero, per esempio ATT/2026/0042, e tu la segui.

Quando dai l'attività a un collega, alla creazione o dopo con «Modifica», lui la segue e ne è avvisato: nei messaggi
della scheda resta la nota «Attività assegnata a @…» che lo menziona, e la menzione gli arriva nella posta in arrivo
di Discuss o, senza Discuss, per email. Da quel momento gli arrivano anche i «Messaggio» scritti nella scheda,
perché li ricevono le persone che la seguono. La trova anche nel suo riepilogo e, quando si avvicina la scadenza,
nell'email del mattino.

### Lavorarla e chiuderla {permesso: todo.change_attivita}

1. Quando cominci, porta lo «Stato» a «In corso», con «Modifica» oppure trascinando la scheda nel «Kanban».
2. Quando hai finito, premi «Segna fatta» nella scheda. AdaBox conferma con il titolo e «segnata come fatta.».
3. Se non va più fatta, porta lo «Stato» ad «Annullata». Per più attività insieme vedi sotto.

Puoi cambiare ogni attività che vedi, anche quella creata da un collega. Se passi a un altro un'attività che non hai
creato tu, non la vedi più. «Segna fatta» c'è solo sulle attività «Aperta» o «In corso»: per riaprire un'attività
fatta o annullata, cambia lo «Stato» con «Modifica».

### Annullare più attività insieme {permesso: todo.change_attivita}

1. In [Attività](url:todo:attivita_lista) spunta le righe.
2. Accanto a «Sulle righe selezionate:» premi «Annulla».
3. AdaBox conferma con «Attività annullate: …», cioè quante ne ha annullate.

Diventano «Annullata» solo le attività «Aperta» o «In corso». Quelle «Fatta» restano fatte e quelle già annullate
restano come sono: se tra le righe ce n'erano, il messaggio lo dice. Per togliere dalla vista le attività finite,
filtra per «Stato» o raggruppa per stato. Eliminare un'attività con «Elimina» può solo chi ha il livello
«Responsabile».

### Creare un tag {permesso: todo.add_tag}

1. Apri [Tag](url:todo:tag_lista) e premi «Nuovo».
2. Scrivi il «Nome», al massimo 40 caratteri, diverso dagli altri tag dell'azienda e da quelli comuni, e il «Colore»
   come codice esadecimale, per esempio #d70015 per il rosso.
3. Premi «Salva». Il tag è dell'azienda in cui lavori: compare tra le scelte delle sue attività, insieme a quelli
   comuni, e con il suo colore sulle schede del «Kanban». Le altre aziende non lo vedono, e possono avere un tag
   con lo stesso nome.

## Chiedilo ad Ada {app: ai}

Ada legge le attività che puoi vedere: numero, titolo, descrizione, scadenza, assegnatario, stato e tag. Quando
chiedi «cosa devo fare» guarda quelle assegnate a te ancora aperte o in corso.

> **Esempio.** «Quali attività sono scadute?» · «Cosa devo fare oggi?» · «Raggruppa le attività aperte per tag» ·
> «Fammi un grafico delle attività aperte per assegnatario»

Le attività non sono gli appuntamenti: per riunioni e impegni con un orario Ada guarda il Calendario (vedi
[la guida del Calendario](guida:calendario#chiedilo-ad-ada)).

### Farle creare e chiudere le attività {funzione: ai.scritture} {permesso: todo.add_attivita}

Puoi chiederle, per esempio, «Crea un'attività per Marco: richiamare Rossi entro venerdì, con il tag Cliente»: Ada
prepara l'attività e la salva solo quando confermi. Può anche cambiare scadenza, stato o assegnatario, premere «Segna
fatta» o annullare più attività insieme (come «Annulla», solo quelle aperte o in corso).

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «To-Do»:

- **Giorni di preavviso**: quanti giorni prima della scadenza l'assegnatario riceve il promemoria del mattino. Di
  partenza è 2. Vale per l'azienda in cui lavori.

### Il promemoria del mattino {permesso: core.change_pianificazione}

In «Impostazioni», «Lavori pianificati», il lavoro «Promemoria scadenze» parte ogni giorno alle 7:30. «Fallo adesso»
lo lancia subito; «Spegni» lo ferma finché non lo riaccendi. Un'email per persona raccoglie le attività di tutte le
aziende in cui lavora.

### Il numero delle attività {permesso: core.change_sequenza}

Dal menu con il tuo nome apri «Impostazioni», poi «Numerazioni»: la riga `todo.attivita` decide il numero delle
attività nuove. Di partenza è ATT/anno/numero a quattro cifre, e il numero riparte ogni anno.

### Gli avvisi con le Automazioni {app: automazioni} {permesso: automazioni.add_regola}

In [Regole](url:automazioni:regole) la ricetta «Attività in ritardo» manda un'email a chi ha l'attività dopo un giorno
di ritardo. Con l'evento «Si crea un'attività» puoi avvisare l'assegnatario appena l'attività nasce.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per il To-Do decide che cosa si fa.

- **Sola lettura**: vede le attività assegnate a lui o create da lui e i tag. Non crea e non cambia nulla.
- **Lavoro**: in più crea le attività, le assegna, le cambia, le segna fatte e le annulla. Non le elimina e non
  crea i tag.
- **Responsabile**: in più vede le attività di tutti (il permesso «Può vedere le attività di tutti»), le elimina e
  gestisce i tag della sua azienda; quelli comuni a tutte li cambia solo il Global Admin.

All'installazione tutte le persone attive ricevono il livello «Lavoro», tranne chi ha un ruolo: per loro vale il
livello del ruolo.
