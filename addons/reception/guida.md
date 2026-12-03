Con la Reception registri chi viene a trovarvi. Il visitatore entra ed esce da solo dal tablet all'ingresso, il
Chiosco; chi lo riceve viene avvisato, e in ogni momento sai quali visitatori sono dentro, anche per stampare la lista
in caso di evacuazione.

> **Esempio.** Mario Rossi di Acme arriva per una riunione con Laura. Sul tablet scrive il suo nome, sceglie Laura in
> «Chi incontri», spunta l'informativa e preme «Sono arrivato»: Laura riceve il messaggio «Mario Rossi (Acme) è
> arrivato in reception per: Riunione.». Quando se ne va, Mario tocca «Mario R.» sotto «Stai uscendo?».

## Le pagine

- [Chiosco](url:reception:chiosco): la pagina da lasciare aperta sul tablet. In «Benvenuto» il visitatore si registra;
  in «Stai uscendo?» c'è un pulsante per ogni visitatore presente, con il nome e l'iniziale del cognome, per esempio
  «Mario R.»: sulla pagina del Chiosco non compaiono né cognomi né aziende.
- [Presenti ora](url:reception:presenti): «Visitatori presenti», cioè entrati e non ancora usciti, con «Visitatore»,
  «Azienda», «Chi lo riceve», «Entrato alle» e «Badge». Sotto, «Attesi oggi»: le visite previste per oggi e non ancora
  entrate. «Stampa per l'evacuazione» stampa la pagina.
- [Visite](url:reception:visite_lista): il registro di tutte le visite, con «Nome e cognome», «Azienda del visitatore»,
  «Chi lo riceve», «Entrata», «Uscito alle» e «Motivo». Una visita attesa ha in «Entrata» la parola «attesa» con
  giorno e ora previsti. Si filtra per chi riceve (tra le persone delle visite che vedi) e per date di entrata o
  previste; la ricerca trova nome, azienda, email, motivo e badge. «Raggruppa per» divide per chi riceve, per giorno di
  entrata («Entrato alle (giorno)», per esempio «mercoledì 2 dicembre 2026») o per azienda del visitatore.

La visita non è collegata ai Contatti né al Calendario: l'azienda del visitatore è un testo, e le visite attese non
compaiono nel calendario di chi le riceve.

## Come si fa

### Entrare e uscire dal tablet {permesso: reception.add_visita}

Sul Chiosco lo fa il visitatore da solo:

1. Scrive «Nome e cognome», l'unico campo obbligatorio, e se vuole «Azienda» e «Motivo».
2. In «Chi incontri» sceglie la persona; se non lo sa lascia «Non lo so / la reception».
3. Spunta «Ho letto l'informativa sulla privacy» (il testo si apre toccando «Informativa sulla privacy») e preme
   «Sono arrivato». Senza la spunta il tablet risponde «Per entrare serve accettare l'informativa.».
4. Il tablet saluta, per esempio «Benvenuto, Mario! Laura Bianchi sa che sei arrivato.», ed è pronto per il prossimo.
5. Quando se ne va, il visitatore tocca il suo nome sotto «Stai uscendo?» e il tablet risponde «Arrivederci, Mario!».

In «Chi incontri» ci sono gli utenti attivi dell'azienda che possono ricevere un visitatore: non gli esterni, non
l'utente del tablet (chi ha soltanto il livello «Solo chiosco») e non i superutenti senza nome e cognome, cioè gli
account tecnici. Chi viene scelto segue la visita e riceve il messaggio per email, se ha un indirizzo, e nella posta
di Discuss, se lo usate.

Se il visitatore lascia «Non lo so / la reception», il messaggio, con in fondo «Non ha indicato chi incontra.», va a
chi sta in reception, cioè chi ha il livello «Lavoro» o «Responsabile» della Reception nell'azienda (non agli
esterni né al tablet), e a chi segue già la visita, e il
tablet dice «La reception sa che sei arrivato.». Se non c'è nessuno a cui mandarlo, il tablet dice soltanto «La tua
visita è registrata.» e la visita compare in [Presenti ora](url:reception:presenti).

Chi esce senza toccare il suo nome resta tra i presenti, sul tablet e nella lista per l'evacuazione, fino alla notte:
alle 3:30 il lavoro «Cancella le visite vecchie» chiude d'ufficio le visite entrate nei giorni prima e mai uscite, con
«Uscito alle» alle 23:59 del giorno di entrata e, nei messaggi della visita, «Visita chiusa d'ufficio: il visitatore
non risultava uscito a fine giornata.». Se sai che se n'è andato, tocca tu il suo nome sul Chiosco: l'ora di uscita è
quella giusta e la lista per l'evacuazione è vera subito. Vale anche per chi alle 3:30 è ancora dentro, entrato il
giorno prima: chi resta la notte va registrato di nuovo.

Due visitatori presenti con lo stesso nome e la stessa iniziale hanno sul pulsante anche l'ora di entrata, per esempio
«Mario R. (09:15)» e «Mario R. (10:40)».

### Registrare una visita attesa {permesso: reception.add_visita}

1. Apri [Visite](url:reception:visite_lista) e premi «Nuovo».
2. In «Visitatore» scrivi «Nome e cognome» come lo scriverà il visitatore sul tablet e, se li hai, «Azienda del
   visitatore», «Email» e «Telefono».
3. In «Visita» scegli «Chi lo riceve» (le persone attive dell'azienda, non gli esterni), scrivi il «Motivo» e in
   «Prevista il» giorno e ora.
4. Lascia vuoti «Entrato alle» e «Uscito alle» e premi «Salva».

Il giorno previsto la visita compare in [Presenti ora](url:reception:presenti) sotto «Attesi oggi». Quando il
visitatore si registra sul tablet con lo stesso nome (maiuscole e spazi in più non contano), AdaBox usa questa visita:
ciò che il visitatore scrive sul tablet prende il posto di azienda, motivo e chi lo riceve, ciò che lascia vuoto resta
com'era. Con un nome scritto in un altro modo, per esempio «Verdi Giulia» invece di «Giulia Verdi», nasce una visita
nuova e quella attesa resta tra gli «Attesi oggi».

Chi lo riceve non è avvisato quando registri la visita, solo all'arrivo. Chi la registra la segue, quindi all'arrivo
riceve anche lui il messaggio; con «Segna entrata», solo se c'è qualcuno in «Chi lo riceve». Una visita attesa che non
arriva resta «attesa» nel registro, finché non si cancella con le visite vecchie.

> **Esempio.** Lunedì registri Giulia Verdi, attesa giovedì alle 10 da Laura. Giovedì Giulia scrive «giulia verdi» sul
> tablet e lascia vuoto «Chi incontri»: entra nella visita di lunedì, e Laura riceve l'avviso.

### Stampare la lista per l'evacuazione {permesso: reception.view_visita}

1. Apri [Presenti ora](url:reception:presenti).
2. Premi «Stampa per l'evacuazione»: si apre la stampa del browser.

Nella lista ci sono solo i visitatori, non i dipendenti. «Entrato alle» mostra l'ora e, per chi è entrato un altro
giorno e non è ancora stato chiuso dal lavoro di notte, anche la data. Prima di stampare fai uscire chi se n'è già
andato. Chi non ha «Chi lo riceve», per esempio chi sul tablet ha scelto «Non lo so / la reception», ha «—» in quella
colonna.

### Segnare entrata e uscita dalla scheda {permesso: reception.change_visita}

Per un visitatore che non usa il tablet:

1. Apri la visita da [Visite](url:reception:visite_lista) o dagli «Attesi oggi». Se il visitatore non è registrato,
   crea prima la visita con «Nuovo».
2. Premi «Segna entrata»: entra proprio quella visita, che abbia «Prevista il» oggi, un altro giorno o vuoto. Chi lo
   riceve viene avvisato come dal tablet. Da quel momento la scheda ha «Segna uscita».
3. Quando il visitatore se ne va premi «Segna uscita».

«Segna entrata» non tocca «Informativa accettata»: si spunta da sola solo quando il visitatore accetta l'informativa
sul tablet. Se gliela fai leggere tu, per esempio su carta, spunta «Informativa accettata» con «Modifica». Senza «Chi
lo riceve», «Segna entrata» non avvisa nessuno: l'entrata la stai segnando tu.

Per chiudere in una volta le visite di chi è uscito senza dirlo: in [Visite](url:reception:visite_lista) spunta le
righe e, accanto a «Sulle righe selezionate:», premi «Segna uscita». AdaBox risponde, per esempio, «Uscite registrate:
2.»: contano solo le visite entrate e non ancora uscite. Il badge consegnato si scrive in «Badge», con «Modifica».

Con «Modifica» si correggono anche «Entrato alle» e «Uscito alle»: «Uscito alle» vuole anche «Entrato alle» e non può
venire prima, altrimenti la visita non si salva e sotto il campo compare il motivo.

## Chiedilo ad Ada {app: ai}

Ada legge il registro delle visite che puoi vedere: nome, azienda, email e telefono del visitatore, chi lo riceve,
motivo, quando era prevista, quando è entrato e uscito, badge. Per sapere chi è dentro cerca le visite entrate e non
ancora uscite.

> **Esempio.** «Chi è presente ora?» · «Quante visite ha ricevuto Laura a novembre?» · «Quando è venuto l'ultima volta
> qualcuno di Acme?» · «Chi è atteso domani?»

### Farle registrare una visita {funzione: ai.scritture} {permesso: reception.add_visita}

Puoi chiederle anche di registrare una visita attesa, per esempio «Registra la visita di Giulia Verdi di Acme, attesa
domani alle 10 da Laura»: Ada prepara la visita e la salva solo quando confermi. Chi ha il livello «Lavoro» o
«Responsabile» può chiederle anche di segnare entrata o uscita: vale quello che fanno i pulsanti «Segna entrata» e
«Segna uscita».

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Reception». Valgono per l'azienda in cui lavori:

- **Informativa privacy per i visitatori**: il testo che il visitatore apre sul tablet prima di spuntare
  l'informativa, anche su più righe: gli a capo restano sul tablet. Dove scrivi `{giorni}`, sul tablet compare il
  numero dei «Giorni di conservazione delle visite»: quello di partenza finisce con «li conserviamo per {giorni} giorni
  e poi li cancelliamo.», e di partenza sul tablet si legge «per 365 giorni». Aggiungi chi è il titolare dei dati.
  Finché non lo cambi resta quello di partenza, anche se salvi la scheda per cambiare un'altra impostazione: se una
  versione nuova della Reception lo corregge, la correzione arriva anche a te.
- **Giorni di conservazione delle visite**: di partenza 365. Ogni notte, alle 3:30, il lavoro «Cancella le visite
  vecchie» prima chiude d'ufficio le visite entrate nei giorni prima e mai uscite, con «Uscito alle» alle 23:59 del
  giorno di entrata, poi cancella le visite registrate da più giorni di così, contati da «Registrata il», se il
  visitatore è uscito o non è mai entrato. Si scrive un numero da 1 a 3650: fuori da lì la scheda non si salva e
  sotto il campo compare l'errore, così il registro non si svuota per un errore di battitura.

### Il lavoro di ogni notte {permesso: core.change_pianificazione}

In «Impostazioni», «Lavori pianificati», il lavoro «Cancella le visite vecchie»: «Fallo adesso» lo lancia subito;
«Spegni» lo ferma, e finché non lo riaccendi le visite vecchie restano e quelle rimaste aperte non si chiudono da
sole.

### Preparare il tablet {permesso: auth.change_user}

1. In «Utenti e ruoli» crea un utente solo per il tablet, con un ruolo che dà alla Reception il livello «Solo
   chiosco» e «Nessun accesso» alle altre app.
2. Nella scheda dell'utente, in «Prima pagina», scegli il Chiosco.
3. Sul tablet entra con quell'utente e lascia aperto il Chiosco.

Con «Solo chiosco» la barra in alto ha solo il Chiosco: dal tablet non si aprono Presenti ora e Visite, e nessuno
legge nomi, email e telefoni degli altri visitatori. Non dargli «Lavoro» o «Responsabile»: vedrebbe il registro e
riceverebbe anche lui il messaggio di chi non sa chi incontrare. L'utente del tablet non compare tra le persone di
«Chi incontri», purché il suo ruolo gli dia soltanto «Solo chiosco» (alla Reception e, se serve, al Personale) e
«Nessun accesso» alle altre app.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per la Reception decide che cosa si fa.

- **Solo chiosco**: per l'utente del tablet: solo il Chiosco, dove i visitatori entrano ed escono.
- **Sola lettura**: vede Presenti ora e Visite, senza il Chiosco.
- **Lavoro**: chi sta in reception. In più usa il Chiosco e registra visite nuove, anche attese; modifica le visite,
  scrive il badge, segna entrata e uscita dalla scheda o su più visite insieme e riceve il messaggio dei visitatori
  che sul tablet lasciano «Non lo so / la reception». Non cancella le visite.
- **Responsabile**: può fare tutto, anche cancellare le visite, e come «Lavoro» riceve il messaggio di chi non sa chi
  incontrare.
