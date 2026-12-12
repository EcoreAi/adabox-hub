I Progetti tengono in ordine il lavoro di squadra: ogni progetto ha i suoi compiti, che passano di fase in fase fino a
«Fatto», con chi li fa, la scadenza e le ore previste. Per i progetti più lunghi ci sono le milestone, gli sprint con il
loro burndown e i rilasci con le note generate dai compiti completati.

> **Esempio.** Il progetto «Sito Rossi» ha tre milestone (grafica, contenuti, messa online), sprint di due settimane e
> un rilascio «1.0» che raccoglie i compiti completati: ognuno vede nel kanban che cosa deve fare e a che punto si è.

## Le pagine

- [Progetti](url:progetti:progetti_lista): l'elenco dei progetti, con codice (per esempio PRJ/0007), cliente,
  responsabile, stato e fine prevista. Filtri per stato, responsabile e cliente. In alto passi alle altre viste: Kanban
  (una colonna per stato: «Attivo», «Sospeso», «Chiuso»), Gantt (una barra dall'«Inizio» alla «Fine prevista»; i
  progetti senza «Inizio» non compaiono) e Pivot.
- [Compiti](url:progetti:compiti_kanban): i compiti come schede, una colonna per fase. In cima a ogni colonna ci sono
  le ore previste. Ogni scheda mostra tipo, progetto, scadenza («Scade il…», «Scaduta il…»), punti e ore previste,
  le persone assegnate e una stella se la priorità è «Alta»; «Bloccato da 2 compiti» se altri compiti vanno finiti
  prima. La colonna dei compiti completati parte ripiegata: premi la freccia accanto al nome per aprirla. In alto
  passi alla Lista, al Calendario, al Grafico (numero, ore previste o punti per fase, tipo, progetto, sprint o
  priorità) e al Pivot.
- [Sprint](url:progetti:sprint_lista): i periodi di lavoro di un progetto, di solito di una o due settimane, con stato
  «Pianificato», «In corso» o «Chiuso». Anche come Kanban per stato e come Gantt.
- [Milestone](url:progetti:milestone_lista): i traguardi di un progetto, con la loro scadenza. Anche come Calendario.
  Nella scheda di una milestone, la sezione «Compiti della milestone» elenca i suoi compiti con fase e scadenza e dice
  quanti sono completati; quando lo sono tutti compare «Raggiunta».
- [Rilasci](url:progetti:rilasci_lista): le versioni da consegnare, con data prevista e stato («Pianificato» o
  «Rilasciato»). Anche come Calendario.
- [Calendario](url:progetti:compiti_calendario): i compiti nel giorno della loro scadenza, colorati per priorità.
- [Fasi](url:progetti:fasi_lista): le colonne del kanban dei compiti.
- [Tipi di lavoro](url:progetti:tipi_lista): i tipi da dare ai compiti, per esempio «Funzionalità» o «Bug».

Nella scheda di un progetto la sezione «Compiti» mostra quanti sono completati e la percentuale, con «Apri il kanban»
(solo i compiti di quel progetto) e «Nuovo compito». La sezione «Pianificazione» compare quando il progetto ha un
budget di ore, uno sprint in corso, delle milestone o dei rilasci pianificati: per ogni milestone vedi la percentuale
dei suoi compiti completati. Se l'azienda usa le altre app, nella scheda trovi anche le ore registrate
([guida del Timesheet](guida:timesheet)), la redditività ([guida delle Commesse](guida:commesse)) e la consegna
prevista ([guida di Capacità e consegne](guida:capacita)).

[Il mio riepilogo](url:riepilogo:pagina) ti segnala i compiti assegnati a te dall'ultima apertura, anche se esistevano
già, quelli in scadenza oggi, quelli scaduti e le milestone in scadenza oggi.

Vedi i progetti di cui sei responsabile o membro, i loro compiti e i compiti assegnati a te anche in altri progetti:
quelli li porti avanti e ci registri le ore come gli altri.
Chi può vedere tutti i progetti li vede tutti. Tra i widget della [Dashboard](url:core:dashboard) ci sono i numeri dei
Progetti (progetti attivi, compiti aperti, in ritardo e tuoi) e il grafico «Compiti per fase».

## Come si fa

### Aprire un progetto {permesso: progetti.add_progetto}

1. Apri [Progetti](url:progetti:progetti_lista) e premi «Nuovo».
2. Scrivi il «Nome» e, se è per un cliente, sceglilo in «Cliente». Se lasci vuoto «Responsabile», il responsabile sei
   tu.
3. Indica «Inizio» e «Fine prevista» e, se vuoi tenere d'occhio le ore, il «Budget di ore» (vuoto o 0 vuol dire senza
   budget).
4. In «Membri» scegli chi ci lavora: solo responsabile e membri vedono il progetto, oltre a chi può vedere tutti i
   progetti.
5. Premi «Salva»: il progetto prende il suo codice, per esempio PRJ/0007.

### Aggiungere un compito {permesso: progetti.add_compito}

1. Nella scheda del progetto premi «Nuovo compito», oppure in [Compiti](url:progetti:compiti_kanban) premi «Nuovo».
2. Scrivi il «Titolo» e scegli «Progetto» e «Tipo». La «Fase» parte dalla prima, «Da fare».
3. Indica «Scadenza», «Priorità» («Normale» o «Alta»), «Ore previste» e, in «Assegnatari», chi lo fa.
4. Nella sezione «Pianificazione», se serve, scegli «Sprint», «Milestone» e «Rilascio» dello stesso progetto e la stima
   in «Punti (stima)». Con «Compito padre» ne fai un pezzo di un compito più grande (da quel momento le ore si
   registrano sui pezzi, non sul compito grande); in «Bloccato da» metti i compiti da finire prima.
5. Premi «Salva».

> **Esempio.** «Pubblicare il sito» è bloccato da «Testi della home» e «Foto dei prodotti»: finché questi due non sono
> completati, «Pubblicare il sito» non può andare in «Fatto». La scheda lo mostra nella sezione «Dipendenze».

«Visibile al cliente» fa comparire il compito nella pagina del progetto del portale clienti, se l'azienda lo usa.

### Portare avanti un compito {permesso: progetti.change_compito}

1. Apri [Compiti](url:progetti:compiti_kanban). Per un solo progetto, apri il progetto e premi «Apri il kanban».
2. Trascina la scheda nella colonna della nuova fase, per esempio da «Da fare» a «In corso». Compare l'avviso
   «Spostata in…»: se vuoi, aggiungi una nota. Dal telefono apri il compito, premi «Modifica», cambia la «Fase» e premi
   «Salva».
3. Quando hai finito, trascinalo in «Fatto» oppure, nella scheda del compito, premi «Segna come completato». Il compito
   prende la data in «Completato il» e conta nella percentuale del progetto, della milestone e dello sprint.
4. Se il compito è bloccato da altri non ancora completati, non si completa: il messaggio dice quali vanno finiti prima.

Riportare un compito in una fase precedente lo riapre e toglie «Completato il». Le modifiche a fase, scadenza,
priorità, sprint, milestone e rilascio restano nei messaggi della scheda.

### Lavorare a sprint {permesso: progetti.add_sprint} {permesso: progetti.change_sprint}

1. Apri [Sprint](url:progetti:sprint_lista) e premi «Nuovo». Scegli «Nome», «Progetto», «Inizio» e «Fine» e scrivi
   l'«Obiettivo». Premi «Salva»: lo sprint è «Pianificato».
2. Nei compiti da fare in questo periodo scegli lo sprint in «Sprint» e la stima in «Punti (stima)».
3. Il primo giorno, nella scheda dello sprint, premi «Avvia lo sprint»: lo stato diventa «In corso». In un progetto
   c'è uno sprint in corso alla volta: chiudi il precedente prima di avviarne un altro.
4. La sezione «Avanzamento» mostra i punti completati e il burndown: la linea tratteggiata è l'andamento ideale, la
   linea blu i punti ancora da completare. I compiti senza stima contano 1 punto.
5. Alla fine premi «Chiudi lo sprint»: i compiti non completati passano al prossimo sprint «Pianificato» dello stesso
   progetto o, se non c'è, restano senza sprint. Una nota nei messaggi dello sprint dice quanti ne sono stati spostati.

Lo stato cambia solo con «Avvia lo sprint» e «Chiudi lo sprint»: non con «Modifica» né trascinando la scheda nel
kanban degli sprint.

> **Esempio.** «Sprint 3» finisce venerdì con due compiti ancora in corso: premi «Chiudi lo sprint» e i due compiti
> passano a «Sprint 4». La nota dice quanti punti dello sprint sono stati completati, per esempio «5 punti completati
> su 9».

### Pubblicare un rilascio {permesso: progetti.add_rilascio} {permesso: progetti.change_rilascio}

1. Apri [Rilasci](url:progetti:rilasci_lista) e premi «Nuovo». Scegli il «Progetto», scrivi la «Versione» (per esempio
   2.4.0) e la «Data prevista». Lascia vuote le «Note di rilascio» se vuoi che le scriva AdaBox. Premi «Salva».
2. Nei compiti che fanno parte della versione scegli il rilascio in «Rilascio».
3. Nella scheda del rilascio, «Compiti del rilascio» mostra le note che verranno generate: i titoli dei compiti
   completati, raggruppati per tipo di lavoro («Altro» per quelli senza tipo).
4. Quando la versione è pronta premi «Rilascia»: lo stato diventa «Rilasciato», con la data e l'ora in «Rilasciato il».
   Se le note erano vuote, si riempiono con quelle generate. Un rilascio si pubblica una volta sola.

### Seguire le ore e il budget {app: timesheet}

1. Nella scheda del compito, la sezione «Ore» mostra le ore registrate rispetto alle «Ore previste». Premi «Avvia il
   cronometro» mentre lavori, oppure «Registra ore» per scriverle a mano. I compiti aperti assegnati a te nei progetti
   attivi li trovi anche in [Settimana](url:timesheet:settimana). Un compito con sottocompiti non ha questi pulsanti:
   le ore si registrano sui sottocompiti.
2. Nella scheda del progetto, la sezione «Ore» mostra le ore registrate e quelle fatturabili; «Dettaglio per persona»
   le divide per chi le ha fatte.
3. Se il progetto ha un «Budget di ore», in «Pianificazione» vedi le ore registrate sul budget, in percentuale, con
   «quasi esaurito» dall'80% e «superato» dal 100%, e le ore previste nei compiti.
4. La prima volta che le ore superano l'80% e il 100% del budget, nei messaggi del progetto compare una nota: «Budget di
   ore quasi esaurito» o «Budget di ore superato», con le ore e la percentuale. La nota cita il responsabile del
   progetto, che così riceve l'avviso. Vale anche quando abbassi il «Budget di ore» sotto le ore già registrate.

## Chiedilo ad Ada {app: ai}

Ada legge progetti, compiti, sprint, milestone, rilasci, fasi e tipi di lavoro, con gli stessi permessi che hai tu:
anche lei vede solo i progetti che vedi tu.

> **Esempio.** «Quali compiti sono in ritardo?» · «A che punto è ogni progetto attivo?» · «Chi ha più compiti
> aperti?» · «Quali compiti ad alta priorità scadono questa settimana?» · «Quali rilasci sono pianificati questo mese?»

## Per chi amministra {permesso: progetti.change_fasecompito}

### Le fasi

In [Fasi](url:progetti:fasi_lista) decidi le colonne del kanban dei compiti. All'inizio sono «Da fare», «In corso»,
«In revisione» e «Fatto». Ogni fase ha:

- «Nome»;
- «Ordine»: la posizione nel kanban, dal numero più piccolo; un compito nuovo parte dalla prima fase;
- «Compito completato»: un compito che entra in questa fase è completato. Il pulsante «Segna come completato» porta il
  compito nella prima fase con questa spunta. Nel kanban la colonna è verde e parte ripiegata.

Le fasi valgono per tutte le aziende. Una fase che ha dei compiti non si elimina: prima sposta i compiti in un'altra.

### I tipi di lavoro {permesso: progetti.change_tipocompito}

In [Tipi di lavoro](url:progetti:tipi_lista) ogni tipo ha «Nome», «Colore» (per esempio #ff3b30, quello
dell'etichetta sulla scheda), «Ordine» (anche l'ordine dei gruppi nelle note di rilascio) ed «È un difetto»: spuntalo
per i tipi che sono bug. I compiti che nascono dai collaudi falliti (app Qualità) o dai ticket dei clienti segnalati
come bug (app Assistenza clienti) prendono il primo tipo con questa spunta. All'inizio ci sono «Funzionalità», «Bug»,
«Miglioramento» e «Attività».

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli». Con «Sola lettura» si vedono i progetti di cui si è responsabili o membri
e i loro compiti, senza cambiare nulla. Con «Lavoro» si creano e si modificano anche i compiti. Solo con
«Responsabile» si creano progetti, sprint, milestone e rilasci, si avviano e si chiudono gli sprint, si pubblicano i
rilasci, si gestiscono fasi e tipi di lavoro e si vedono tutti i progetti, anche quelli di cui non si è membri.
All'installazione tutte le persone attive ricevono i permessi di «Lavoro»: controlla i ruoli subito dopo.
