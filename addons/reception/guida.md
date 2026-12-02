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
  giorno e ora previsti. Si filtra per chi riceve e per date di entrata o previste; la ricerca trova nome, azienda,
  email, motivo e badge. «Raggruppa per» divide per chi riceve o per azienda del visitatore; «Entrato alle» oggi fa un
  gruppo per ogni visita, non per giorno.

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

In «Chi incontri» ci sono tutti gli utenti attivi dell'azienda, tranne gli esterni. Chi viene scelto segue la visita e
riceve il messaggio per email, se ha un indirizzo, e nella posta di Discuss, se lo usate. Se il visitatore lascia «Non
lo so / la reception», il tablet dice «La reception sa che sei arrivato.», ma AdaBox non avvisa nessuno: la visita
compare solo in [Presenti ora](url:reception:presenti).

Chi esce senza toccare il suo nome resta tra i presenti, sul tablet e nella lista per l'evacuazione, anche nei giorni
dopo: AdaBox non chiude le visite da solo. Se sai che se n'è andato, tocca tu il suo nome sul Chiosco. Due visitatori
con lo stesso nome e la stessa iniziale hanno due pulsanti uguali.

### Registrare una visita attesa {permesso: reception.add_visita}

1. Apri [Visite](url:reception:visite_lista) e premi «Nuovo».
2. In «Visitatore» scrivi «Nome e cognome» come lo scriverà il visitatore sul tablet e, se li hai, «Azienda del
   visitatore», «Email» e «Telefono».
3. In «Visita» scegli «Chi lo riceve», scrivi il «Motivo» e in «Prevista il» giorno e ora.
4. Lascia vuoti «Entrato alle» e «Uscito alle» e premi «Salva».

Il giorno previsto la visita compare in [Presenti ora](url:reception:presenti) sotto «Attesi oggi». Quando il
visitatore si registra sul tablet con lo stesso nome (maiuscole e spazi in più non contano), AdaBox usa questa visita:
ciò che il visitatore scrive sul tablet prende il posto di azienda, motivo e chi lo riceve, ciò che lascia vuoto resta
com'era. Con un nome scritto in un altro modo, per esempio «Verdi Giulia» invece di «Giulia Verdi», nasce una visita
nuova e quella attesa resta tra gli «Attesi oggi».

Chi lo riceve non è avvisato quando registri la visita, solo all'arrivo. Chi la registra la segue: se c'è qualcuno in
«Chi lo riceve», all'arrivo il messaggio arriva anche a lui. Una visita attesa che non arriva resta «attesa» nel
registro, finché non si cancella con le visite vecchie.

> **Esempio.** Lunedì registri Giulia Verdi, attesa giovedì alle 10 da Laura. Giovedì Giulia scrive «giulia verdi» sul
> tablet e lascia vuoto «Chi incontri»: entra nella visita di lunedì, e Laura riceve l'avviso.

### Stampare la lista per l'evacuazione {permesso: reception.view_visita}

1. Apri [Presenti ora](url:reception:presenti).
2. Premi «Stampa per l'evacuazione»: si apre la stampa del browser.

Nella lista ci sono solo i visitatori, non i dipendenti. «Entrato alle» mostra solo l'ora, anche per chi è entrato un
altro giorno e non è mai uscito: prima di stampare fai uscire chi se n'è già andato. Oggi la pagina va in errore se tra
i presenti c'è un visitatore senza «Chi lo riceve», per esempio chi sul tablet ha scelto «Non lo so / la reception»:
finché non è corretto, chi ha il livello «Responsabile» apre la sua visita da [Visite](url:reception:visite_lista) e,
con «Modifica», sceglie chi lo riceve.

### Segnare entrata e uscita dalla scheda {permesso: reception.change_visita}

Per un visitatore che non usa il tablet:

1. Apri la visita da [Visite](url:reception:visite_lista) o dagli «Attesi oggi».
2. Premi «Segna entrata»: chi lo riceve viene avvisato come dal tablet. Da quel momento la scheda ha «Segna uscita».
3. Quando il visitatore se ne va premi «Segna uscita».

«Segna entrata» funziona come il tablet: cerca tra le visite previste per oggi quella con lo stesso nome o la stessa
email. Su una visita con «Prevista il» oggi, entra quella. Su una visita senza «Prevista il», o prevista per un altro
giorno, AdaBox crea una visita nuova già entrata, e quella che hai aperto resta in attesa con il suo «Segna entrata».
In tutti e due i casi la visita entrata risulta con «Informativa accettata», anche se il visitatore non l'ha vista:
fagliela leggere tu.

Per chiudere in una volta le visite di chi è uscito senza dirlo: in [Visite](url:reception:visite_lista) spunta le
righe e, accanto a «Sulle righe selezionate:», premi «Segna uscita». AdaBox risponde, per esempio, «Uscite registrate:
2.»: contano solo le visite entrate e non ancora uscite. Il badge consegnato si scrive in «Badge», con «Modifica».

## Chiedilo ad Ada {app: ai}

Ada legge il registro delle visite che puoi vedere: nome, azienda, email e telefono del visitatore, chi lo riceve,
motivo, quando era prevista, quando è entrato e uscito, badge. Per sapere chi è dentro cerca le visite entrate e non
ancora uscite.

> **Esempio.** «Chi è presente ora?» · «Quante visite ha ricevuto Laura a novembre?» · «Quando è venuto l'ultima volta
> qualcuno di Acme?» · «Chi è atteso domani?»

### Farle registrare una visita {funzione: ai.scritture} {permesso: reception.add_visita}

Puoi chiederle anche di registrare una visita attesa, per esempio «Registra la visita di Giulia Verdi di Acme, attesa
domani alle 10 da Laura»: Ada prepara la visita e la salva solo quando confermi. Chi ha il livello «Responsabile» può
chiederle anche di segnare entrata o uscita: vale quello che fanno i pulsanti «Segna entrata» e «Segna uscita».

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Reception». Valgono per l'azienda in cui lavori:

- **Informativa privacy per i visitatori**: il testo che il visitatore apre sul tablet prima di spuntare
  l'informativa. Quello di partenza dice che i dati si conservano «per il tempo indicato», ma il tempo non lo indica:
  scrivi tu per quanti giorni li tenete e chi è il titolare dei dati.
- **Giorni di conservazione delle visite**: di partenza 365. Ogni notte, alle 3:30, il lavoro «Cancella le visite
  vecchie» cancella le visite registrate da più giorni di così, contati da «Registrata il», se il visitatore è uscito
  o non è mai entrato. Le visite ancora aperte non si cancellano mai, per vecchie che siano: chiudile con «Segna
  uscita». Scrivi un numero maggiore di zero: 0 vale come 365.

### Il lavoro di ogni notte {permesso: core.change_pianificazione}

In «Impostazioni», «Lavori pianificati», il lavoro «Cancella le visite vecchie»: «Fallo adesso» lo lancia subito;
«Spegni» lo ferma, e le visite vecchie restano finché non lo riaccendi.

### Preparare il tablet {permesso: auth.change_user}

1. In «Utenti e ruoli» crea un utente solo per il tablet, con un ruolo che dà alla Reception il livello «Lavoro» e
   «Nessun accesso» alle altre app.
2. Nella scheda dell'utente, in «Prima pagina», scegli il Chiosco.
3. Sul tablet entra con quell'utente e lascia aperto il Chiosco.

La barra in alto resta sullo schermo: con il livello «Lavoro» dal tablet si aprono anche Presenti ora e Visite, con
nomi, aziende, email e telefoni di tutti i visitatori. Tienine conto quando scegli dove mettere il tablet. L'utente del
tablet compare anche tra le persone di «Chi incontri».

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per la Reception decide che cosa si fa.

- **Sola lettura**: vede Presenti ora e Visite, senza il Chiosco.
- **Lavoro**: in più usa il Chiosco, entrate e uscite comprese, e registra visite nuove, anche attese. Non modifica e
  non cancella le visite e non ha «Segna entrata» e «Segna uscita» nella scheda: le visite dimenticate le chiude
  toccando il nome sul Chiosco, e per scrivere il badge serve «Responsabile».
- **Responsabile**: può fare tutto: modifica (badge compreso), cancella, segna entrata e uscita, anche su più visite
  insieme.
