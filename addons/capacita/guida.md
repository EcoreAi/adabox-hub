Capacità e consegne calcola quando finirà ogni compito e ogni progetto: mette in fila le ore che restano da fare sul
tempo libero di chi le deve fare, tenendo conto di orari, ferie, festività e dipendenze tra compiti. Così vedi in
anticipo quali consegne promesse sono a rischio, chi ha troppo lavoro e che cosa succederebbe accettando un lavoro
nuovo.

> **Esempio.** Il progetto Portale ha la «Fine prevista» al 12 giugno. I compiti che restano, messi in fila sulle ore
> libere di Anna e Luca, finiscono il 19 giugno: in Consegne il progetto ha «⚠ 7 giorni di ritardo».

## Le pagine

Le pagine si ricalcolano ogni volta che le apri e non salvano nulla: una stima cambiata, un'ora registrata o
un'assenza approvata spostano subito le date. Vedi i progetti e i compiti che vedi anche nei Progetti, ma il calcolo
tiene conto di tutto il lavoro dell'azienda, perché le stesse persone lavorano su più progetti.

- [Consegne](url:capacita:consegne): un riquadro per ogni progetto attivo con compiti aperti, prima i più in ritardo. In
  alto «Progetti in ritardo», «Senza ritardo», «Compiti oltre la scadenza» e «Compiti senza data». Ogni riquadro mostra
  «Prevista» (quando finisce l'ultimo compito), «Promessa» (la «Fine prevista» del progetto), «Compiti in piano» e
  «Fatto», con l'esito: «⚠ … giorni di ritardo», «✓ In tempo, … giorni di margine» o «Nessuna data promessa». Sotto, se
  ci sono, le «Milestone» con la data prevista e quella promessa (la «Scadenza» della milestone) e quanti loro
  compiti sono senza data, i «Compiti oltre la scadenza» e quelli «Da sistemare per avere una data».
- [Carico](url:capacita:carico): quanto è piena, in percentuale, ognuna delle prossime otto settimane di ogni persona.
  Passando sopra una casella leggi le ore impegnate su quelle disponibili e i compiti; «—» vuol dire che quella
  settimana la persona non ha ore disponibili. Nessuno supera il 100%: il lavoro in più slitta avanti, e «Libera dal»
  dice il primo giorno lavorativo in cui la persona non ha più compiti in piano.
- [Gantt](url:capacita:gantt): le prossime 16 settimane, progetto per progetto, con una barra per compito da quando
  comincia a quando finisce e chi lo segue. Le barre con ⚠ finiscono oltre la «Scadenza» del compito; la linea di «Oggi»
  segna dove sei. Per spostare una barra si cambia il compito, non il Gantt.
- [E se…](url:capacita:simula): prova un lavoro nuovo prima di accettarlo: quando sarebbe pronto e quali compiti
  slitterebbero. Non salva nulla.
- [Capacità delle persone](url:capacita:persone_lista): per ogni persona le «Ore lavorate al giorno», la «Quota per i
  compiti (%)» e se lavora il sabato o la domenica.

Nella scheda di un progetto attivo con compiti aperti, la sezione «Consegna prevista» riassume «Prevista», «Promessa» e
«Fatto», con l'esito; il titolo porta a Consegne. I progetti in ritardo sulla consegna promessa compaiono anche in
[Il mio riepilogo](url:riepilogo:pagina), nella sezione «Da fare».

## Come nascono le date

- **Quali compiti.** Quelli non ancora completati dei progetti con stato «Attivo». Un compito con sottocompiti non conta
  da solo: contano i suoi sottocompiti.
- **Quante ore restano.** Le «Ore previste» del compito meno le ore già registrate nel Timesheet su quel compito, da
  chiunque. Un compito che ha già consumato tutta la stima conta come se finisse oggi. Su un compito con sottocompiti
  il Timesheet non accetta ore: vanno sui sottocompiti, così scalano le loro stime. Le ore registrate prima su un
  compito padre non scalano nessuna stima.
- **In che ordine.** Prima i compiti con «Priorità» «Alta», poi quelli con la «Scadenza» più vicina, poi quelli senza
  scadenza; a parità, quello creato prima. Un compito con «Bloccato da» comincia il giorno dopo la fine prevista dei
  compiti che lo bloccano (per un compito padre, dei suoi sottocompiti), e intanto chi lo segue lavora agli altri.
- **Quanto tempo c'è.** Ogni giorno una persona dà ai compiti le sue «Ore lavorate al giorno» per la «Quota per i
  compiti (%)». Chi non ha una scheda vale 8 ore all'80%, cioè 6,4 ore, dal lunedì al venerdì. Sabato e domenica
  contano solo per chi li ha spuntati. Non si lavora nelle festività nazionali: 1° e 6 gennaio, Pasqua e lunedì di
  Pasqua, 25 aprile, 1° maggio, 2 giugno, 15 agosto, 1° novembre, 8, 25 e 26 dicembre. Il piano parte da oggi.
- **Chi lo fa.** Con più «Assegnatari» le ore si dividono in parti uguali, e il compito finisce quando finisce l'ultimo.
- **Fatto.** La parte delle ore stimate già lavorata: i compiti completati contano per intero, quelli aperti per le ore
  registrate, fino alla loro stima.

Un compito resta senza data quando è «Senza stima delle ore», «Senza assegnatario», finirebbe «Oltre due anni:
controlla la capacità di chi lo segue» o «Aspetta un compito senza data» (uno di quelli che lo bloccano). Lo trovi in
«Da sistemare per avere una data», e la data del progetto non lo conta.

> **Esempio.** Anna ha 8 ore al giorno e quota 75%: 6 ore al giorno per i compiti. Un compito da 30 ore previste, con
> 6 già registrate, ne ha 24 da fare: se comincia lunedì e Anna non ha altro, finisce giovedì.

### Ferie e permessi {app: personale}

Contano le assenze approvate in [Assenze](url:personale:assenze_lista) dei dipendenti collegati a un utente (il campo
«Utente» nella scheda del dipendente). Nei giorni di assenza la persona non ha ore per i compiti; un permesso a ore
toglie quelle ore dalla giornata, prima della quota. Le richieste ancora «Da approvare» non contano, e nemmeno i tipi
di assenza con «È lavoro», come lo Smart working: quei giorni sono di lavoro, con tutte le ore.

## Come si fa

### Capire perché un progetto è in ritardo

1. Apri [Consegne](url:capacita:consegne): i progetti più in ritardo sono in cima.
2. Nel riquadro del progetto guarda «Compiti oltre la scadenza»: per ognuno leggi quando finisce e quando doveva finire.
   Se c'è la nota «La data non conta … senza stima o assegnatario», la consegna reale può essere ancora più tardi.
3. Apri [Carico](url:capacita:carico) e cerca chi segue quei compiti: settimane al 100% e un «Libera dal» lontano dicono
   che quella persona ha troppo lavoro.
4. In [Gantt](url:capacita:gantt) vedi in che ordine arrivano i compiti e quali partono solo dopo altri.

### Rimettere in tempo una consegna {permesso: progetti.change_compito}

1. Apri il compito (premi il suo titolo in Consegne o nel Gantt) e premi «Modifica».
2. Cambia ciò che decide la data: «Priorità» «Alta» lo fa passare davanti ai compiti normali; un altro nome in
   «Assegnatari» sposta il lavoro su chi è più libero, una persona in più divide le ore. Correggi le «Ore previste» se
   la stima era sbagliata e togli da «Bloccato da» i compiti che non deve davvero aspettare.
3. Premi «Salva» e torna in Consegne: le date sono già ricalcolate.

La data promessa è la «Fine prevista» del progetto (per una milestone, la sua «Scadenza»): se non si può tenere, va
cambiata lì, da chi può modificare il progetto o la milestone.

### Dare una data ai compiti che non ce l'hanno {permesso: progetti.change_compito}

1. In [Consegne](url:capacita:consegne), nel riquadro del progetto, guarda «Da sistemare per avere una data»: accanto a
   ogni compito c'è che cosa manca.
2. Apri il compito e premi «Modifica».
3. Per «Senza stima delle ore» scrivi le «Ore previste»; per «Senza assegnatario» scegli almeno una persona in
   «Assegnatari». Premi «Salva».
4. Per «Oltre due anni» guarda la scheda di chi lo segue in [Capacità delle persone](url:capacita:persone_lista): con
   ore al giorno o quota a zero non c'è tempo per nessun compito. Se la scheda va bene, quella persona ha davanti più
   di due anni di lavoro: dividi il compito, aggiungi assegnatari o sposta altri compiti su altre persone.

### Provare un lavoro nuovo prima di accettarlo

1. Apri [E se…](url:capacita:simula).
2. Scegli il «Progetto», in «Chi lo fa» la persona, e scrivi le «Ore» (fino a 5000). In «Priorità» lascia «Normale» o
   scegli «Alta: passa davanti».
3. Premi «Prova». In alto leggi «Sarebbe pronto il …», con «Inizierebbe il», «Compiti che slittano» e «Nuovi ritardi».
4. La tabella mostra i compiti che slitterebbero, dal più spostato: «Prima», «Dopo», di quanti giorni («Slitta») e la
   «Scadenza», con «⚠ Nuovo ritardo» per quelli che finirebbero oltre.

Il lavoro nuovo non ha scadenza: con «Normale» viene dopo i compiti ad alta priorità, quelli con una scadenza e quelli
già in coda; con «Alta» va prima dei compiti a priorità normale. In «Chi lo fa» ci sono le persone attive con una
scheda in Capacità delle persone o con compiti in piano. La prova non crea nessun compito: se accetti il lavoro,
aggiungilo nei [Compiti](url:progetti:compiti_kanban).

> **Esempio.** Un cliente chiede 40 ore entro fine mese. Con Luca il lavoro sarebbe pronto dopo la fine del mese; con
> Anna prima, ma due compiti del Portale avrebbero «⚠ Nuovo ritardo». Ora sai che cosa promettere.

## Chiedilo ad Ada {app: ai}

Ada legge le schede di [Capacità delle persone](url:capacita:persone_lista): ore lavorate al giorno, quota per i
compiti, sabato e domenica. Le date previste, il carico, il Gantt e le prove di «E se…» si calcolano solo in queste
pagine: Ada non li vede. Compiti, stime, scadenze e assegnatari li legge dai Progetti, se li vedi.

> **Esempio.** «Quante ore al giorno dedica Anna ai compiti?» · «Chi lavora il sabato?» · «Quali compiti aperti del
> progetto Portale non hanno una stima delle ore?» · «Quali compiti aperti non hanno un assegnatario?»

### Farle cambiare una scheda {funzione: ai.scritture} {permesso: capacita.change_capacita}

Puoi chiederle anche di cambiare una scheda, per esempio «Porta la quota per i compiti di Luca al 60%»: Ada prepara la
modifica e la salva solo quando confermi.

## Per chi amministra {permesso: capacita.add_capacita}

1. In [Capacità delle persone](url:capacita:persone_lista) premi «Nuovo».
2. Scegli la «Persona».
3. In «Ore lavorate al giorno» scrivi l'orario della persona, per esempio 8, o 4 per un part-time.
4. In «Quota per i compiti (%)» scrivi la parte della giornata che resta per i compiti: il resto va in riunioni,
   assistenza e imprevisti. Di partenza è 80.
5. Spunta «Lavora il sabato» o «Lavora la domenica» se serve, e premi «Salva».

Ogni persona ha una sola scheda per azienda. Chi non ce l'ha vale 8 ore all'80%, dal lunedì al venerdì: la scheda serve
per chi lavora in modo diverso.

### Chi può fare che cosa {permesso: auth.change_user}

In «Utenti e ruoli» il livello del ruolo per Capacità e consegne decide che cosa si fa:

- **Sola lettura** e **Lavoro**: vedono Consegne, Carico, Gantt, E se…, le schede delle persone e la «Consegna prevista»
  nei progetti.
- **Responsabile**: in più crea, cambia ed elimina le schede in Capacità delle persone.

Progetti e compiti si vedono come nei Progetti: chi non vede un progetto non lo trova in Consegne né nel Gantt.
