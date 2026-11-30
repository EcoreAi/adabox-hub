# Guida per gli utenti e primo accesso alla Chat AI

Data: 2026-11-30 · Progetto · Strada scelta dall'utente il 2026-11-30 («si procedi con il tuo suggerimento»: benvenuto
con esempi + giro guidato + guida del modulo). Bozze grafiche: canvas «Primo accesso alla Chat AI» (artifact privato
dell'utente, quattro schermate A, A2, B, C). Documento approvato dall'utente il 2026-11-30 («procedi»); le risposte alle domande
della revisione (licenza, posto dei «Primi passi», preferenze per azienda, «Le pagine», primo login, esempi senza dati,
app senza guida) sono scelte mie, segnalate all'utente.

## Perché

Chi entra in AdaBox per la prima volta non è quasi mai il Global Admin: è il nuovo amministratore dell'applicazione, un
manager, un supervisore, un lettore. Oggi non c'è nessuna guida per chi usa l'applicazione (`docs/guida-moduli.md` è per
chi sviluppa) e la Chat AI, la parte che più mostra il potenziale del prodotto, si apre su un «Ciao, nome» e un campo
vuoto. Le persone non capiscono che cosa può fare Ada, che cosa vogliono dire le icone, a cosa servono aree di lavoro e
Preferiti, come si salva un grafico o lo si mette in dashboard.

L'utente vuole:
1. una guida d'uso **per ogni modulo**; se il modulo non è attivo, la sua guida non c'è;
2. chi si collega per la prima volta guidato nella Chat AI: come funziona, il suo potenziale, la prima area di lavoro e
   le impostazioni personali. Il percorso **si può saltare**;
3. qualcosa di visivo e facile da capire, con esempi.

## Obiettivi

- **Guide dei moduli.** Ogni modulo con app ha una guida che viaggia con il modulo. Ogni persona vede le guide delle app
  che vede nel menu, e dentro ogni guida solo le parti che può usare. Un «?» nella barra in alto apre la guida dell'app
  in cui ci si trova.
- **Ada risponde dalle guide.** A «come faccio un preventivo?» o «a cosa serve la stella?» Ada legge la guida e risponde
  da lì, con il link alla pagina della guida; se la guida non lo dice, lo dice.
- **Primo accesso alla Chat AI**, saltabile in ogni momento:
  - **A · benvenuto con esempi** nella chat vuota, adatti alle app della persona;
  - **suggerimenti al momento giusto**, una volta sola (per esempio «salvalo con la stella» sotto il primo grafico);
  - **«Primi passi»**, una lista di cinque cose nella colonna di sinistra, che si spuntano da sole facendole;
  - **B · giro guidato** della pagina in sei tappe, dal benvenuto e dalla guida;
  - **C · guida della Chat AI**, la pagina permanente da cui rifare il giro.
- **Prima area di lavoro e impostazioni personali** dentro i «Primi passi»: la creazione dell'area con «Scrivi con Ada»
  e un pannello «Le tue preferenze».
- **Le guide di tutti i moduli**, scritte leggendo il codice e rilette da chi conosce il prodotto prima di uscire.

## Non obiettivi

- Schermate fotografate: sul server non c'è un browser e le immagini invecchierebbero a ogni modifica dell'interfaccia.
  Al loro posto icone vere, schemi disegnati e esempi.
- Video, traduzioni (i clienti sono italiani), guide modificabili dal cliente (le procedure interne vanno nella Wiki).
- Percorsi di primo accesso per gli altri moduli: solo la Chat AI.
- Statistiche su chi legge che cosa.

## Anti-obiettivi (fallimento anche se «funziona»)

- Un percorso che blocca il lavoro: niente finestre che non si chiudono, niente passi obbligatori.
- Mostrare a una persona pulsanti, esempi o sezioni che il suo ruolo non le consente (un lettore che legge «crea
  un'area» e poi non trova il pulsante).
- Guide che descrivono cose che non esistono o che funzionano in un altro modo: la stessa regola di Ada, «non inventare».
- Esempi che non funzionano sui dati della persona (un esempio sulle fatture a chi non vede Fatturazione).

## Vincoli

- **Il kernel non importa `ai`.** Le guide sono del kernel (valgono anche senza la Chat AI); la Chat AI le usa.
- **Nessuno script né gestore in linea** (Content-Security-Policy, come la #53): il codice in file `.js`, i dati con
  `json_script`; il test `test_nessun_gestore_o_script_in_linea` si estende ai template nuovi.
- **I moduli restano indipendenti:** il passo «metti in dashboard» esiste solo se Grafici è installato e la persona ha
  `grafici.add_grafico`; «crea l'area» solo con `ai.add_progettochat`; l'esempio della pianificata solo con
  `ai.add_pianificata`.
- **Oltre ai permessi, la licenza e le impostazioni dell'azienda.** La Chat AI si può avere senza alcune funzioni
  (`memoria`, `grafici`, `aree_di_lavoro`, `pianificate`, `documenti`, `ricerca_web`, `piu_modelli`, `voce`, nel manifest
  di `ai`), e ricerca sul web e voce si accendono per azienda. Benvenuto, suggerimenti, «Primi passi», giro e sezioni
  delle guide seguono le stesse condizioni che la chat usa già per mostrare o nascondere i suoi pulsanti (per esempio
  `funzioni.ai.memoria`, `con_aree`): mai una cosa che la persona non ha comprato o che la sua azienda ha spento.
- Regole del repository (CLAUDE.md): Python 3.12, un ramo e una PR per pacchetto da `origin/main`, test dei moduli
  toccati, versione del kernel e dei moduli alzata, migrazioni con `ADDONS_FORCE`.
- Testi in italiano semplice, nelle parole dell'interfaccia («Preferiti», «Aree di lavoro», «Primi passi»). Mai «Ada
  ERP».
- Accessibilità: bersagli da 44 px, il giro si usa da tastiera (Esc chiude, Tab resta nel riquadro, il fuoco torna dove
  era), `aria-label` sulle icone.

## Strade considerate

**Per il primo accesso** (scelta dell'utente: la terza).

| Strada | A favore | Contro |
|---|---|---|
| Solo il giro guidato (B) | Uguale per tutti, funziona anche senza modello | Passivo: si clicca «Avanti» e si dimentica |
| Solo la guida (C) | Sempre disponibile, costa poco | Da sola non la apre nessuno |
| **Benvenuto con esempi (A) + giro (B) + guida (C)** | Mostra il potenziale sui dati veri; il giro per chi vuole; la guida resta | Più lavoro; i testi di B e C vanno tenuti allineati |

**Per dove stanno le guide** (scelta mia).

| Strada | Contro |
|---|---|
| **File `guida.md` dentro ogni modulo** (scelta) | Le modifiche ai testi passano da una PR |
| Pagine della Wiki | Non seguono l'installazione dei moduli; la Wiki è un modulo, non c'è sempre |
| Righe nel database | Vanno caricate e allineate a ogni versione; fuori dal controllo del codice |

## Il progetto

### 1. Le guide

**Dove.** `addons/<slug>/guida.md` per ogni modulo con `application: True`; `core/guida.md` per le basi comuni a tutti
(«AdaBox: le basi»: entrare, il menu, la dashboard, la ricerca, il profilo, le approvazioni). Il file viaggia con il
modulo: modulo non installato, spento, non ammesso dal dipartimento o non ammesso per l'azienda corrente → guida
assente.

**Chi vede quale guida.** La stessa regola del menu: `core.registry.modules.app_visibili(user)` (installata, non spenta,
ammessa dai dipartimenti e dall'azienda, con almeno una voce di menu permessa). Più la guida del kernel, per tutti.
Una guida non visibile non compare nell'elenco e il suo indirizzo risponde 404.

**Il formato.** Markdown con poche aggiunte, pensate per chi scrive i testi:
- titolo e prima riga: il nome dell'app dal manifest e un paragrafo «a cosa serve»;
- elenchi numerati = passi (resi come nella bozza C, con i numeri tondi);
- `> **Esempio.** …` = riquadro di esempio;
- icone vere dentro il testo: `:icona:stella:` → l'SVG dello sprite (`icon-*` del tema, `ai-*` della chat), con
  l'etichetta per i lettori di schermo; un'icona inesistente è un errore nei test;
- immagini dalla cartella statica del modulo: `![Schema della pagina](static:ai/guida/pagina.svg)` (schemi disegnati,
  non schermate);
- link alle pagine dell'applicazione per nome: `[Nuova fattura](url:fatturazione:fattura_nuova)`; se non si risolve o la
  persona non ha il permesso della vista, resta testo;
- sezioni condizionate: un titolo che finisce con `{permesso: ai.add_progettochat}`, `{app: grafici}`,
  `{funzione: ai.memoria}` (funzione compresa nella licenza) o `{se: ai.ricerca_web}` (una condizione con nome che il
  modulo dichiara, per ciò che dipende dalle impostazioni dell'azienda) sparisce, con il suo contenuto fino al titolo
  successivo dello stesso livello, a chi non la soddisfa;
- **«Le pagine» seguono il menu vero della persona:** una voce d'elenco che comincia con un link `url:` compare solo se
  la persona vede quella voce nel menu (permessi, licenza, voci nascoste da chi amministra) e prende l'etichetta che il
  menu mostra in quell'istanza (anche se rinominata); la descrizione dopo il link resta quella scritta nella guida.

Il disegno del markdown sta nel kernel (`core`), non in `ai.markdown`; se conviene condividere codice tra i due, lo
decide chi costruisce, senza che il kernel importi `ai`.

**La pagina «Guida».** Kernel, `/guida/` e `/guida/<slug>/` (bozza C): a sinistra l'elenco delle guide visibili,
raggruppate per categoria del manifest, e un campo «Cerca nella guida» che cerca nei testi delle guide visibili; al centro
la guida. In fondo, se la persona vede la Chat AI, il riquadro «Non trovi quello che cerchi? Chiedilo ad Ada» (apre una
chat nuova con la domanda già scritta). `/guida/` apre «AdaBox: le basi».

**Il «?» nella barra in alto** (`theme/partials/_header.html`), per tutti gli utenti collegati: apre la guida dell'app
della pagina corrente (dal namespace dell'URL) se è visibile e ha una guida, altrimenti `/guida/`.

**Regole per chi sviluppa i moduli.** `modulo nuovo` crea una `guida.md` di partenza; `modulo controlla` dà un avviso
(non un errore) a un modulo con app senza `guida.md`; un test del kernel rende la guida di ogni modulo installato e fa
fallire link `url:` irrisolvibili, icone inesistenti, immagini mancanti e permessi scritti male. `docs/guida-moduli.md`
spiega il formato.

### 2. Ada legge le guide

Nuovo strumento di sola lettura `guida` (modulo `ai`), con `app` (facoltativo) e `cerca` (facoltativo): restituisce il
testo della guida di un'app visibile alla persona, senza le sezioni che il suo ruolo non vede, o le sezioni più vicine a
`cerca` tra tutte le guide visibili, con l'indirizzo della pagina della guida. Regola nel prompt di sistema: per le
domande su come si usa AdaBox o un'app (come si fa, dove si trova, a cosa serve un pulsante) Ada legge la guida e
risponde da lì; se la guida non lo dice, lo dice. La regola vale per le app che hanno una guida: per le altre (finché
le loro guide non arrivano, e per i moduli fuori dal repository senza guida) Ada risponde come oggi, dalle descrizioni
delle viste. Ammesso anche nelle chat riservate (le guide non contengono dati dell'azienda).

### 3. Il primo accesso alla Chat AI

**Lo stato.** Nuovo modello `ai.PrimoAccesso`, uno per utente (non per azienda): benvenuto chiuso il, giro visto il,
preferenze fatte il, «Primi passi» nascosti, suggerimenti già visti (elenco di chiavi). Migrazione `ai.0047`. La riga
nasce alla prima apertura della chat; **chi ha già almeno una risposta completata in chat in quel momento** (le persone
che usano la chat da prima dell'aggiornamento) la trova con tutto chiuso: niente benvenuto e niente «Primi passi»; giro e
guida restano disponibili dalla Guida.

**Al primo accesso si arriva nella chat.** Al **primo login in assoluto** della persona (nessun accesso precedente:
`last_login` vuoto prima di questo login), se può usare la chat e il login non porta un `next`, si apre la chat invece
della prima pagina, anche se chi amministra ne ha scelta una per il suo ruolo. Una volta sola; dal login successivo vale
di nuovo la prima pagina scelta. Chi c'era già prima dell'aggiornamento non viene spostato: trova il benvenuto quando
apre la chat, se non l'ha mai usata. Il kernel non conosce la Chat AI: il modulo `ai` si aggancia con il meccanismo dei
moduli (registro degli hook), non con un import nel kernel.

**A · Il benvenuto** (bozza A). Nella chat vuota, finché il benvenuto non è chiuso, al posto del «Ciao, nome»:
- «Primo accesso» e «Salta, faccio da solo» (chiude il benvenuto per sempre);
- «Ciao <nome>, sono Ada.» e una riga: rispondo con i dati della tua azienda, solo quelli che puoi vedere tu;
- quattro esempi, uno per capacità: **un grafico**, **un numero con le sue fonti**, **un'attività pianificata** (solo con
  `ai.add_pianificata`), **un documento allegato** (apre la scelta del file con la domanda già scritta, non invia). La
  domanda di ogni esempio si sceglie dalle app visibili alla persona, in un ordine fisso di preferenza (Vendite,
  Fatturazione, CRM, Contatti, Magazzino, Progetti, Helpdesk, Calendario, To-do…), da una tabella di esempi per app e
  capacità accanto a quella delle domande suggerite (`ai/suggerimenti.py`). Un esempio si propone solo se la persona
  vede almeno un record nell'app che legge (una sola interrogazione «esiste?» per app candidata, con i suoi permessi):
  su un'istanza appena installata, senza dati, gli esempi diventano domande a cui Ada risponde dalle guide («Come
  inserisco il primo cliente?», «Che cosa sai fare?») più quello della pianificata. Ogni esempio deve funzionare con gli
  strumenti, la licenza e i dati che quella persona ha;
- «Fammi fare un giro della pagina» (apre B).
Premere un esempio invia la domanda come le domande suggerite di oggi. Il benvenuto si chiude da solo alla prima
risposta completata.

**I suggerimenti al momento giusto** (bozza A2). Riquadri piccoli dentro la risposta, una volta sola per persona,
chiusi con «Ho capito»:
- sotto il primo grafico o tabella: «Ti servirà ancora? Salvalo con la stella» (con Grafici: «o mettilo in dashboard con
  Salva in Analisi»);
- sotto la prima risposta con le fonti: «Premi le fonti per vedere da dove viene ogni numero»;
- alla terza chat fuori da un'area (solo con `ai.add_progettochat`): «Raccogli le chat di un argomento in un'area di
  lavoro».

**«Primi passi»** (bozze A e A2). Le bozze mostrano una colonna di sinistra sempre aperta; la chat vera ha invece una
barra stretta di icone, ognuna apre la sua sezione in un pannello unico che di solito è chiuso. Non si rifà la colonna:
«Primi passi» diventa **una sezione di quel pannello con la sua icona nella barra**, con un piccolo contatore («2/5»)
finché la lista non è finita o nascosta, e **si apre da sola alla prima visita della chat** (quando il pannello non ha
ancora una sezione ricordata). Le voci si spuntano dai dati, non da un clic:
1. **Fai la prima domanda**: una risposta completata in chat;
2. **Salva un grafico con la stella**: un grafico o una tabella salvati;
3. **Metti un grafico in dashboard** (solo con Grafici e `grafici.add_grafico`): un grafico salvato in Analisi;
4. **Crea la tua area di lavoro** (solo con `ai.add_progettochat` e la funzione `aree_di_lavoro`): un'area non
   personale creata dalla persona;
5. **Le tue preferenze**: il pannello delle preferenze salvato, o almeno un ricordo. Senza la funzione `memoria` (i
   ricordi non arriverebbero ad Ada) la voce diventa «Le tue impostazioni», il pannello ha solo i collegamenti al
   profilo e la voce si spunta aprendolo.

Ogni voce porta al punto giusto (il campo, la sezione della guida, «Nuova area» con «Scrivi con Ada», il pannello). Con
tutto fatto compare «Hai finito i primi passi» e alla visita dopo la lista sparisce. «Nascondi» la toglie; la guida della
Chat AI ha «Mostra di nuovo i primi passi».

**Le tue preferenze** (pannello nella chat, voce 5):
- «Di cosa ti occupi?» (facoltativo, testo breve);
- «Come vuoi le risposte?»: brevi e dirette / con qualche spiegazione / dettagliate;
- «Ti do del tu o del lei?»;
- i collegamenti alle impostazioni del profilo, senza rifarle: azienda predefinita (se ne ha più di una), pagina con cui
  si apre l'app sul telefono, accesso in due passaggi.
Le risposte diventano ricordi di Ada (`MemoriaUtente`, entro la lunghezza massima e senza doppioni, con la stessa regola
di `strumenti/memoria.py`), salvati subito perché li ha scritti la persona; si vedono e si correggono in «Memoria».
Riguardano la persona, non l'azienda: si salvano **in tutte le aziende che la persona può usare**. Il pannello riapre
con le risposte date, e salvarlo di nuovo **sostituisce** i ricordi che aveva creato (i loro id restano in
`PrimoAccesso`; quelli già cancellati a mano non tornano), così «del lei» non convive con un vecchio «del tu».

**B · Il giro guidato** (bozza B, cliccabile). Sei tappe: il campo; i pulsanti del campo (allega, web, una sola app,
modello, voce); le fonti; salvare grafici e tabelle (stella, Salva in Analisi se c'è Grafici, aggiorna, scarica,
condividi); i Preferiti; le aree di lavoro. Ogni tappa illumina il pezzo vero della pagina e ha «Indietro», «Avanti»,
«Salta il giro». Le tappe 3 e 4 hanno bisogno di una risposta con un grafico, che al primo accesso non c'è: il giro mostra
per la durata del giro una **risposta di esempio** dichiarata («Esempio», nomi generici come «Cliente A»), con le icone
vere del grafico, e la toglie alla fine. Le tappe su pulsanti che la persona non ha (Grafici assente, nessun permesso
per le aree, funzione non compresa nella licenza) si saltano. Le tappe dei Preferiti e delle aree illuminano la loro
icona nella barra e aprono la sezione del pannello. Sul telefono, dove barra e pannello sono nel menu, il riquadro di una
tappa senza elemento visibile si mostra al centro senza evidenziare. Fine: «Fai la prima domanda», «Crea un'area di lavoro» (se può),
«Rifai il giro». Il giro si riapre da `/ai/chat/?giro=1` e dalla guida.

**C · La guida della Chat AI** (bozza C): `addons/ai/guida.md`. La pagina in breve (schema numerato in SVG), le icone
divise in «nel campo», «su grafici, tabelle e chat», «in alto a sinistra», tre «come si fa» (salvare un grafico e
metterlo in dashboard, creare un'area di lavoro, farsi ricordare una cosa), «Rifai il giro guidato», «Mostra di nuovo i
primi passi».

**Correzione rispetto alle bozze.** Nelle bozze il pulsante per la dashboard è un'icona «Metti in dashboard». Nel prodotto
è il pulsante **«Salva in Analisi»** (icona grafico a barre) del modulo Grafici, che offre «Dashboard», la dashboard
dell'area, le schede delle app e le pagine di Analisi. Guida, giro e suggerimenti usano icona ed etichetta vere.

### 4. Le guide di tutti i moduli

Ogni guida, breve e con lo stesso schema:
- **A cosa serve** (due o tre righe);
- **Le pagine**: una riga per voce di menu;
- **Come si fa**: da tre a sei operazioni frequenti, a passi numerati;
- **Chiedilo ad Ada** (se la Chat AI c'è): tre o quattro domande d'esempio che funzionano su quell'app;
- **Per chi amministra** `{permesso: …}`: impostazioni del modulo, se ne ha.

Le scrivo io leggendo menu, viste, campi e flussi del modulo; prima di uscire le rilegge chi conosce il prodotto.

## Consegna

Una PR per pacchetto, ognuna da `origin/main` (o dalla precedente, se dipende da lei), unite da una persona:

1. **Infrastruttura delle guide**: pagina Guida, «?» nella barra, formato e disegno, visibilità, `modulo nuovo` e
   `modulo controlla`, test dei link e delle icone, strumento `guida` di Ada e regola nel prompt; guide «AdaBox: le basi»
   e «Chat AI». Kernel e AI alzati.
2. **Primo accesso alla Chat AI**: `PrimoAccesso` (migrazione `ai.0047`), arrivo nella chat al primo login, benvenuto,
   suggerimenti, «Primi passi», «Le tue preferenze», giro guidato.
3. **Guide dei moduli**, a gruppi per categoria del manifest (per esempio commerciale; amministrazione; operativi;
   collaborazione e il resto), una PR per gruppo. L'ordine dei gruppi lo decide chi costruisce.

## Prove che servono

- Guida di un modulo non installato, spento, non ammesso dal dipartimento o dall'azienda: assente dall'elenco, 404
  all'indirizzo, invisibile allo strumento `guida`.
- Sezione con `{permesso: …}` o `{app: …}`: presente per chi ce l'ha, assente per chi no (pagina e strumento).
- Ogni guida dei moduli installati si rende; link `url:`, icone, immagini e permessi tutti validi.
- Il «?» porta alla guida dell'app corrente, o a `/guida/`.
- Primo accesso: arrivo nella chat solo al primo login in assoluto, mai con un `next`, mai per chi aveva già fatto
  accesso; chi ha già usato la chat non vede benvenuto né «Primi passi».
- Esempi del benvenuto: solo di app, funzioni e capacità che la persona ha, e di app in cui vede dei record; senza dati,
  gli esempi dalle guide.
- Licenza: senza `memoria`, `aree_di_lavoro`, `pianificate`, `ricerca_web` o `voce` spariscono le parti relative da
  benvenuto, suggerimenti, «Primi passi», giro e guide.
- «Le pagine»: una voce che la persona non vede nel menu non compare nella guida; una voce rinominata usa il nome nuovo.
- Voci dei «Primi passi» spuntate dai dati; voci assenti senza l'app o il permesso.
- Preferenze: ricordi salvati in tutte le aziende della persona, niente doppioni, lunghezza rispettata; salvarle di
  nuovo sostituisce i ricordi creati prima dal pannello.
- Nessuno script o gestore in linea nei template nuovi; le parti JavaScript (giro, filtro della guida) provate con jsdom.

## Lasciato a chi costruisce

Disegno CSS e nomi dei file; implementazione del markdown della guida e della ricerca nelle guide (il punteggio di
`helpdesk/guida.py` è un buon punto di partenza); il meccanismo esatto con cui `ai` si aggancia al login; i testi
esatti dei suggerimenti e dei passi del giro, fedeli alle bozze; l'ordine dei gruppi di guide.
