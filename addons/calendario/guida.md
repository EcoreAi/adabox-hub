Con il Calendario fissi appuntamenti e riunioni: i colleghi che inviti ricevono l'invito per email, con il file da
aggiungere al loro calendario, e prima dell'inizio arriva un promemoria. Con i tipi di appuntamento i clienti
prenotano da soli, da una pagina pubblica, negli orari liberi delle persone che li ricevono.

> **Esempio.** Anna crea l'evento «Riunione budget» per giovedì dalle 10:00 alle 11:00, sceglie Bruno tra i
> «Partecipanti» e lascia il «Promemoria» a «15 minuti prima». Quando salva, Bruno riceve l'email «Invito: Riunione
> budget» con il file invito.ics, che mette la riunione nel suo calendario. Giovedì verso le 9:45 Anna e Bruno ricevono
> «Promemoria: Riunione budget».

## Le pagine

- [Calendario](url:calendario:eventi_calendario): gli eventi del mese in una griglia da lunedì a domenica, con l'ora di
  inizio e il titolo. In un giorno se ne vedono quattro, gli altri sono contati sotto. «‹» e «›» cambiano mese, «Oggi»
  torna al mese corrente e «Settimana» mostra una settimana sola, con tutti gli eventi di ogni giorno. Premendo il
  numero di un giorno crei un evento in quel giorno. Un evento di più giorni compare solo nel giorno in cui comincia.
- [Eventi](url:calendario:eventi_lista): gli eventi in una tabella, con «Titolo», «Inizio», «Fine», «Luogo» e
  «Organizzatore», dal più lontano nel futuro. Si filtrano per organizzatore, «Privato» e data di inizio e si cercano
  per titolo, luogo e descrizione. «Raggruppa per» li divide per organizzatore o per mese; ci sono anche le viste
  «Calendario», «Grafico» e «Pivot».
- [Prenotazioni](url:calendario:prenotazioni_lista): gli appuntamenti che i clienti hanno prenotato dalla pagina
  pubblica, con «Inizio», «Tipo», «Nome», «Email», «Operatore» (chi riceve il cliente) e «Stato»: «Confermata» o
  «Annullata». Si filtrano per stato, tipo, operatore e data e si cercano per nome, email, azienda e telefono; ci sono
  anche le viste «Calendario», «Grafico» e «Pivot». Qui non c'è «Nuovo»: le prenotazioni nascono solo dalla pagina
  pubblica.
- [Tipi di appuntamento](url:calendario:tipi-appuntamento_lista): gli appuntamenti che i clienti possono prenotare,
  con «Nome», «Indirizzo», «Durata (minuti)» e «Attivo». La pagina la vede chi li prepara (livello «Responsabile»).

Vedi gli eventi dell'azienda in cui lavori, di tutti i colleghi, tranne quelli con la spunta «Privato»: quelli li
vedono solo l'organizzatore e i partecipanti, e per gli altri non ci sono nemmeno nel calendario. La scheda di un
evento ha le sezioni «Evento» e «Persone», i pulsanti «Scarica .ics» e «Invia di nuovo l'invito» e, in fondo, i
messaggi, dove restano i cambi di titolo, inizio, fine e luogo. L'organizzatore, di solito chi ha creato l'evento,
lo vedi nella tabella degli [Eventi](url:calendario:eventi_lista), non nella scheda.

In [Il mio riepilogo](url:riepilogo:pagina), nella sezione «Oggi», trovi gli appuntamenti di oggi in cui sei
organizzatore o partecipante, con l'ora e il titolo dei primi cinque. Se oggi non ne hai, la voce conta gli eventi di
oggi di tutti i colleghi che vedi. Tra i widget della [Dashboard](url:core:dashboard) ci sono «appuntamenti nei
prossimi 30 giorni», «oggi», «domani» e il grafico «Appuntamenti dei prossimi 7 giorni»: contano tutti gli eventi
che vedi, non solo i tuoi.

Le scadenze delle attività del To-Do non entrano nel Calendario: le vedi nella vista «Calendario» delle attività (vedi
[la guida del To-Do](guida:todo#le-pagine)).

### Con il tuo calendario Google o Microsoft {app: posta}

Se hai collegato la tua casella nella pagina «Posta e calendario», gli appuntamenti del tuo calendario Google o
Microsoft arrivano qui come eventi privati tuoi, senza promemoria (li manda già il tuo calendario), e gli eventi che
organizzi qui partono verso il tuo calendario. Gli eventi ricorrenti non passano, e non si cancella nulla in nessuno dei
due versi.

## Come si fa

### Creare un evento e invitare i colleghi {permesso: calendario.add_evento}

1. Apri il [Calendario](url:calendario:eventi_calendario) e premi «Nuovo». Se premi il numero di un giorno, in
   «Inizio» trovi già la data: aggiungi l'ora.
2. In «Evento» scrivi il «Titolo», l'«Inizio» e la «Fine» con data e ora (per esempio 07/12/2026 09:30) e, se vuoi,
   «Luogo» e «Descrizione». Se la fine viene prima dell'inizio, AdaBox avvisa con «La fine non può precedere l'inizio.».
3. In «Persone» scegli i «Partecipanti» tra i colleghi e, se vuoi, i «Contatti» (clienti, fornitori) che riguardano
   l'evento. Scegli il «Promemoria»: «Nessuno», «15 minuti prima» (di partenza), «1 ora prima» o «1 giorno prima».
4. Premi «Salva». L'organizzatore sei tu. Ogni partecipante con un'email riceve «Invito: …» con il file invito.ics:
   aprendolo, l'evento entra nel suo calendario (Outlook, Google, il telefono).

L'invito parte da solo una volta, quando crei l'evento, e solo ai partecipanti: non a te, se non ti aggiungi tra i
partecipanti, e mai ai contatti. A un cliente o a un fornitore manda tu il file: nella scheda premi «Scarica .ics» e
allegalo a un'email.

Spunta «Tutto il giorno» per un impegno di una giornata intera o di più giorni: l'evento occupa i giorni da «Inizio» a
«Fine», ultimo compreso, nell'invito e per le prenotazioni online, e basta scrivere le date. Spunta «Privato» perché
lo vedano solo organizzatore e partecipanti.

Il promemoria arriva per email all'organizzatore e ai partecipanti, una volta sola: AdaBox controlla ogni 5 minuti,
quindi può arrivare qualche minuto dopo. Se sposti l'inizio, il promemoria riparte per il nuovo orario.

> **Esempio.** Ferie di Bruno dal 22 al 24 dicembre: «Inizio» 22/12/2026, «Fine» 24/12/2026, spunta «Tutto il
> giorno» e «Promemoria» «Nessuno». In calendario l'evento compare il 22, il giorno in cui comincia; per le
> prenotazioni online Bruno è occupato tutti e tre i giorni (vedi sotto).

### Spostare o annullare un evento {permesso: calendario.change_evento}

1. Apri l'evento e premi «Modifica». Cambia ciò che serve, per esempio «Inizio» e «Fine», e premi «Salva».
2. Nessuno viene avvisato da solo: per mandare a tutti i partecipanti l'evento aggiornato premi «Invia di nuovo
   l'invito». Il messaggio è «Inviti inviati ai partecipanti.» (compare anche se l'evento non ha partecipanti).
3. Per annullarlo premi «Elimina». Ai partecipanti non arriva nessun avviso, e nei loro calendari l'evento resta:
   diglielo tu.

Un evento lo cambia o lo elimina chiunque abbia il livello «Lavoro» e lo veda, anche se l'ha organizzato un collega.
I partecipanti aggiunti dopo ricevono l'invito solo quando premi «Invia di nuovo l'invito».

Gli eventi nati da una prenotazione non si spostano e non si eliminano da qui: in «Modifica» «Inizio», «Fine» e
«Tutto il giorno» sono bloccati, e «Elimina» spiega che va annullata la prenotazione. Vedi
[Annullare o correggere una prenotazione](guida:calendario#annullare-o-correggere-una-prenotazione).

### Preparare un appuntamento prenotabile dai clienti {permesso: calendario.add_tipoappuntamento}

1. Apri [Tipi di appuntamento](url:calendario:tipi-appuntamento_lista) e premi «Nuovo».
2. In «Appuntamento» scrivi il «Nome» (per esempio «Consulenza di 30 minuti») e l'«Indirizzo», la parte finale del
   link pubblico (per esempio consulenza: lettere, numeri e trattini, senza spazi, diverso per ogni tipo). Scegli la
   «Durata (minuti)», almeno 5, e la «Pausa dopo (minuti)», il tempo libero tra un appuntamento e l'altro. Scrivi il
   «Luogo» (un indirizzo, un telefono o il link della videochiamata) e la «Descrizione», che il cliente legge sulla
   pagina.
3. In «Prenotazione» scegli gli «Operatori», cioè chi riceve i clienti, il «Preavviso minimo (ore)» (di partenza 2),
   «Prenotabile fino a (giorni)» (di partenza 30) e il «Promemoria» per il cliente (di partenza «1 giorno prima»).
   Lascia la spunta ad «Attivo».
4. In «Orari» premi «Aggiungi riga» per ogni fascia della settimana: «Giorno», «Dalle» e «Alle». Per mattina e
   pomeriggio dello stesso giorno servono due righe.
5. Premi «Salva». Nella scheda, la sezione «Pagina di prenotazione» mostra il link da mettere sul sito, nelle email o
   nella firma; «Apri la pagina di prenotazione» la apre. Senza la spunta ad «Attivo» la pagina non si apre.

Gli orari proposti partono da «Dalle» e si ripetono ogni durata più pausa, finché l'appuntamento finisce entro «Alle».
Un orario si propone se almeno un operatore è libero per tutto l'appuntamento più la pausa, cioè se non ha eventi in
calendario, come organizzatore o partecipante, anche privati e anche in altre aziende. Si propongono gli orari da
adesso più il preavviso fino a oggi più i giorni scelti. Tra gli operatori liberi, l'appuntamento va a chi quel giorno
ha meno prenotazioni confermate.

> **Esempio.** «Durata (minuti)» 30, «Pausa dopo (minuti)» 10, orario del lunedì dalle 9:00 alle 12:00: il cliente
> può scegliere le 9:00, le 9:40, le 10:20 e le 11:00.

Gli orari proposti sono veri solo se gli operatori tengono il calendario aggiornato. Un evento «Tutto il giorno»
toglie le giornate intere, da quella di «Inizio» a quella di «Fine» compresa, anche se scrivi solo le date: per le
ferie di un operatore basta un evento così dal primo all'ultimo giorno. Un tipo con delle prenotazioni non si elimina:
togli la spunta ad «Attivo».

#### Con il CRM {app: crm}

Spunta «Crea un'opportunità»: ogni prenotazione apre un'opportunità con il nome del tipo e del cliente, l'operatore
come commerciale e l'origine «Prenotazione online: …». Vedi [la guida del CRM](guida:crm).

### Ricevere le prenotazioni dei clienti {permesso: calendario.view_prenotazione}

1. Il cliente apre il link e sceglie il giorno, tra quelli con orari liberi, e l'orario. Scrive «Nome e cognome»,
   «Email» e, se vuole, «Telefono», «Azienda» e «Note», poi preme «Prenota».
2. Vede «Prenotazione confermata» e riceve l'email «Appuntamento confermato: …» con il file appuntamento.ics e il link
   per annullare. Le email ai clienti partono dal mittente dell'azienda, se chi amministra l'ha scritto.
3. In AdaBox nasce la prenotazione «Confermata» in [Prenotazioni](url:calendario:prenotazioni_lista) e, nel calendario
   dell'operatore, l'evento con il nome del tipo e del cliente, per esempio «Consulenza: Mario Rossi», con i dati del
   cliente nella descrizione. L'operatore riceve l'invito per email.
4. Il cliente diventa un contatto della tua azienda, senza la spunta «Cliente»; se tra i contatti c'è già qualcuno con
   la stessa email, la prenotazione si collega a lui.
5. Prima dell'appuntamento il cliente riceve «Promemoria: …», con il tempo scelto nel tipo; l'operatore riceve il
   promemoria dell'evento, con lo stesso tempo.

Se nel frattempo un altro cliente ha preso lo stesso orario, la pagina dice «L'orario scelto non è più libero:
scegline un altro.». Se non c'è nessun orario libero: «Al momento non ci sono orari liberi. Riprova più avanti.».

Il cliente può annullare dal link dell'email fino all'inizio dell'appuntamento: scrive, se vuole, il «Motivo
(facoltativo)» e preme «Annulla l'appuntamento». La prenotazione diventa «Annullata», l'evento sparisce dal
calendario e l'operatore riceve «Appuntamento annullato: …», con il motivo. Dopo l'inizio la pagina dice
«L'appuntamento è già passato.».

### Annullare o correggere una prenotazione {permesso: calendario.change_prenotazione}

1. Apri la prenotazione in [Prenotazioni](url:calendario:prenotazioni_lista).
2. Premi «Annulla e avvisa il cliente». Parte subito, senza chiedere conferma.
3. La prenotazione diventa «Annullata» e l'evento sparisce dal calendario. L'operatore riceve l'avviso; il cliente
   riceve «Appuntamento annullato: …» con il file per toglierlo dal suo calendario e il link per prenotarne un altro.

Con «Modifica» cambi solo «Operatore», «Telefono», «Azienda» e «Note»; «Operatore» non si lascia vuoto. Se cambi
l'operatore, nell'evento il nuovo prende il posto di quello di prima, come organizzatore e partecipante: il suo
calendario risulta occupato in quell'orario e quello di prima torna libero. Gli altri partecipanti restano. Nessuno
riceve un'email: avvisa tu il nuovo operatore e, se serve, il cliente. Per cambiare giorno o ora annulla la
prenotazione: il cliente riceve il link per prenotarne un'altra.

La prenotazione comanda il suo evento: dal Calendario, anche con Ada o dalla API, l'evento non si sposta e non si
elimina. Nella sua «Modifica» «Inizio», «Fine» e «Tutto il giorno» sono bloccati (gli altri campi si cambiano), e
«Elimina» dice che l'evento non si elimina dal Calendario e che per toglierlo va annullata la prenotazione. Annullando
la prenotazione l'evento sparisce.

## Chiedilo ad Ada {app: ai}

Ada legge gli eventi che puoi vedere: titolo, inizio e fine, se è tutto il giorno, luogo, organizzatore e
partecipanti, e sa quali sono già passati, in corso o da venire. Quando chiedi «che appuntamenti ho» guarda quelli in
cui sei organizzatore o partecipante; quelli dei colleghi li legge se lo chiedi. Guarda al massimo 62 giorni alla
volta. Legge anche le prenotazioni e i tipi di appuntamento, se li vedi.

> **Esempio.** «Che appuntamenti ho domani?» · «Trova un'ora libera giovedì» · «Riepiloga gli eventi della
> settimana» · «Che riunioni ha Bruno lunedì?» · «Quante prenotazioni abbiamo avuto questo mese, per tipo?»

Gli appuntamenti non sono le attività da fare: per quelle Ada guarda il To-Do (vedi
[la guida del To-Do](guida:todo#chiedilo-ad-ada)).

### Farle fissare un appuntamento {funzione: ai.scritture} {permesso: calendario.add_evento}

Puoi chiederle, per esempio, «Fissa una riunione con Bruno giovedì alle 10 per un'ora»: Ada prepara l'evento e lo
salva solo quando confermi, e come dalla pagina parte l'invito ai partecipanti. Può anche spostare un evento e premere
«Invia di nuovo l'invito» o, sulle prenotazioni, «Annulla e avvisa il cliente», se puoi farlo tu. Come dalla pagina,
non sposta e non elimina l'evento di una prenotazione e non crea prenotazioni.

### Prima di ogni appuntamento {funzione: ai.pianificate} {permesso: ai.add_pianificata}

Ada può lavorare da sola prima di ogni tuo appuntamento, per esempio «30 minuti prima di ogni appuntamento preparami
le ultime notizie sul cliente». Conta gli eventi in cui sei organizzatore o partecipante; di partenza lavora 30 minuti
prima. Come si crea un'attività pianificata lo spiega
[la guida di Ada](guida:ai#farti-mandare-un-riepilogo-ogni-settimana).

### A voce {se: ai.voce}

In «Parla con Ada», la prima volta nella giornata Ada ti dice quanti appuntamenti hai ancora oggi e a che ora è il
prossimo; quando torni, ti ricorda quello che comincia entro un'ora. Non conta gli eventi «Tutto il giorno».

## Per chi amministra {permesso: core.change_pianificazione}

Il Calendario non ha impostazioni sue. I tipi di appuntamento li prepara chi ha il livello «Responsabile»: vedi
[Preparare un appuntamento](guida:calendario#preparare-un-appuntamento-prenotabile-dai-clienti).

Le email ai clienti (conferma, promemoria, annullamento) partono dal mittente scritto nella scheda dell'azienda, nella
sezione «Email ai clienti»; senza, dal mittente di AdaBox. Gli inviti e i promemoria ai colleghi partono sempre dal
mittente di AdaBox.

### I promemoria

In «Impostazioni», «Lavori pianificati», il lavoro «Promemoria eventi» manda ogni 5 minuti i promemoria degli eventi e
«Promemoria prenotazioni» quelli ai clienti. «Fallo adesso» lo lancia subito; «Spegni» lo ferma, e finché non lo
riaccendi i promemoria non partono (quelli saltati non partono più, se l'appuntamento è già cominciato).

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per il Calendario decide che cosa si fa.

- **Sola lettura**: vede il calendario, gli eventi (tranne quelli privati dei colleghi) e le prenotazioni, e scarica
  il file .ics. Non crea e non cambia nulla.
- **Lavoro**: in più crea gli eventi, li cambia e li elimina, anche quelli organizzati dai colleghi che vede (degli
  eventi delle prenotazioni non cambia l'orario e non li elimina); corregge le prenotazioni e le annulla. Non ha la
  pagina dei tipi di appuntamento.
- **Responsabile**: in più prepara i tipi di appuntamento ed elimina le prenotazioni. Le prenotazioni non le crea
  nessuno dall'interno: nascono dalla pagina pubblica.

All'installazione tutte le persone attive ricevono il livello «Lavoro», tranne chi ha un ruolo: per loro vale il
livello del ruolo.
