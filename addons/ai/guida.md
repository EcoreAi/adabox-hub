Ada risponde alle tue domande con i dati della tua azienda: solo quelli che puoi vedere tu. Le chiedi le cose come le
chiederesti a un collega, e ti risponde con numeri, elenchi, grafici e tabelle, sempre con le fonti da cui li ha presi.

> **Esempio.** «Quanto abbiamo fatturato quest'anno?» · «Quali ordini sono in ritardo?» · «Fammi un grafico delle
> vendite per mese».

## La pagina in breve

![Schema della pagina della chat con cinque zone numerate](static:ai/guida/pagina.svg)

1. **La barra a sinistra**: [[icona ai-piu|Nuova chat]] per cominciare da capo, poi la cronologia delle chat, i
   Preferiti e le aree di lavoro.
2. **Il pannello**: si apre premendo un'icona della barra e mostra la cronologia, i Preferiti o le aree di lavoro.
3. **La risposta**: testo, grafici e tabelle. Sotto, le fonti da cui vengono i numeri.
4. **Il campo**: dove scrivi o detti la domanda. Accanto, i pulsanti per allegare file e scegliere come risponde Ada.
5. **La barra in alto**: con [[icona icon-help|Guida]] riapri questa pagina.

## Le icone

### Nel campo dove scrivi

| Icona | A che cosa serve |
|---|---|
| [[icona ai-piu|Allega]] | Allega PDF, Word, Excel, CSV, testo o immagini (fino a 5 file): Ada li legge. |
| [[icona ai-app|Una sola app]] | Limita la chat a un'app, per esempio Vendite: le risposte sono più mirate. |
| [[icona ai-freccia|Invia]] | Manda la domanda. Mentre Ada risponde, al suo posto c'è il pulsante per fermarla. |

#### Ricerca sul web {se: ai.ricerca_web}

[[icona ai-globo|Ricerca sul web]] è spenta di solito: Ada usa solo i dati dell'azienda. Accendila per un messaggio
quando ti serve un'informazione da fuori; la «Ricerca approfondita» legge più siti e prende più tempo.

#### Il modello {funzione: ai.piu_modelli}

[[icona ai-auto|Modello]] «Automatico» va bene quasi sempre. «Veloce» risponde prima; «Avanzato» è per le domande che
chiedono un ragionamento lungo.

#### La voce {se: ai.voce}

[[icona ai-microfono|Detta il messaggio]] scrive nel campo quello che dici: rileggilo prima di inviarlo.
[[icona ai-altoparlante|Risposta vocale]] fa leggere ad alta voce ogni nuova risposta.

### In cima alla chat

| Icona | A che cosa serve |
|---|---|
| [[icona ai-stella|Preferita]] | Mette la chat nei Preferiti. |
| [[icona icon-edit|Rinomina]] | Cambia il titolo della chat. |
| [[icona icon-download|Esporta]] | Scarica la chat. |
| [[icona icon-lock|Riservata]] | La chat diventa riservata: risponde solo un modello che gira nei server dell'azienda. |
| [[icona icon-trash|Elimina]] | Elimina la chat. |

### Su grafici e tabelle {funzione: ai.grafici}

| Icona | A che cosa serve |
|---|---|
| [[icona ai-stella|Salva]] | Lo mette nei Preferiti: lo riapri quando vuoi con i dati del giorno. |
| [[icona icon-refresh|Aggiorna]] | Lo ricalcola con i dati di oggi. |
| [[icona ai-artifact|Apri]] | Lo apre in una pagina sua, con i dati di oggi. |
| [[icona icon-download|Scarica]] | Scarica i dati in CSV, da aprire con Excel. |
| [[icona icon-share|Condividi]] | Lo condivide con i colleghi. |

#### Salva in Analisi {app: grafici} {permesso: grafici.add_grafico}

[[icona icon-bar-chart|Salva in Analisi]] mette il grafico nella Dashboard, nella dashboard di un'area di lavoro o in
una pagina di Analisi.

### Nella barra a sinistra

| Icona | A che cosa serve |
|---|---|
| [[icona ai-storico|Cronologia]] | Le tue chat, dalla più recente. |
| [[icona ai-stella|Preferiti]] | Le chat, i documenti, i grafici e le tabelle che hai salvato. |

#### Aree di lavoro {funzione: ai.aree_di_lavoro} {permesso: ai.view_progettochat}

[[icona ai-cartella|Aree di lavoro]] raccoglie le chat di un progetto, di un cliente o di un reparto, con le loro
istruzioni e i loro file.

#### Memoria {funzione: ai.memoria} {permesso: ai.view_memoriautente}

[[icona ai-scintilla|Memoria]] mostra ciò che Ada ricorda di te. Puoi correggere e togliere ogni ricordo.

#### Attività pianificate {funzione: ai.pianificate} {permesso: ai.view_pianificata}

[[icona ai-sveglia|Attività pianificate]]: le cose che Ada fa da sola a una scadenza, per esempio un riepilogo ogni
lunedì mattina.

## Da dove vengono i numeri

Sotto ogni risposta che usa i dati c'è il riquadro [[icona icon-search|fonti]] «N fonti lette»: premilo per vedere da
quali dati viene ogni numero. Ada risponde dai dati del gestionale, non a memoria: se un dato non c'è, te lo dice.
Quando una risposta è da controllare, il riquadro lo segnala.

Ada non cambia mai i dati da sola: quando le chiedi di creare o modificare qualcosa ti mostra prima che cosa farà, e
procede solo se premi «Conferma».

## Come si fa

### Salvare un grafico {funzione: ai.grafici}

1. Chiedi il grafico: «Fammi un grafico delle vendite per mese».
2. Premi [[icona ai-stella|la stella]] sopra il grafico: lo ritrovi nei Preferiti, e ogni volta che lo apri ha i dati
   del giorno.

#### Metterlo in dashboard {app: grafici} {permesso: grafici.add_grafico}

1. Sopra il grafico premi [[icona icon-bar-chart|Salva in Analisi]].
2. Scegli «Dashboard» (o la dashboard della tua area di lavoro) e premi «Salva».

### Creare un'area di lavoro {funzione: ai.aree_di_lavoro} {permesso: ai.add_progettochat}

1. Premi [[icona ai-cartella|Aree di lavoro]] nella barra a sinistra, poi «Nuova area di lavoro».
2. Dalle un nome e scrivi le istruzioni: valgono per ogni chat dell'area. Se non sai da dove partire, premi «Scrivi con
   Ada»: ti fa qualche domanda e scrive lei una bozza.
3. Allega i file che servono e, se vuoi, condividi l'area con i colleghi.

> **Esempio.** L'area «Offerte ai clienti» con il listino allegato e l'istruzione «rispondi in modo breve, prezzi sempre
> senza IVA».

### Usare le domande suggerite

Sotto il campo di una chat nuova ci sono domande pronte. Un clic mette il testo nel campo: lo ritocchi e lo mandi con
Invio; quelle segnate «Invia subito» partono da sole. Se ne vedono al massimo 8.

Nei posti liberi compaiono, con [[icona ai-storico|l'orologio]], le domande con cui hai cominciato almeno due chat
negli ultimi 90 giorni: solo le tue, mai quelle dei colleghi. Per toglierne una apri i suggerimenti con il link sotto
le domande e premi «Non suggerire più».

#### Nelle aree di lavoro {funzione: ai.aree_di_lavoro}

Ogni area di lavoro ha le sue domande, anche «Il mio spazio»: cambiando area cambiano, e le domande frequenti contano
area per area. Le sceglie chi ha creato l'area; i colleghi con cui è condivisa le vedono e le usano, da
«Suggerimenti dell'area». Nella pagina di un'area compaiono le sue domande e le tue più frequenti, non quelle
predefinite, che restano nella chat nuova.

#### Cambiarle {permesso: ai.change_progettochat}

1. Sotto le domande premi «Modifica suggerimenti».
2. Premi «Aggiungi suggerimento». Il titolo è quello che si vede sotto il campo; il testo, anche lungo, è quello che
   riceve Ada. Spunta «Invia subito» se vuoi che un clic lo mandi senza passare dal campo.
3. Con le frecce cambi l'ordine, con «Modifica» ed «Elimina» li cambi o li togli. Una domanda che fai spesso la tieni
   con «Fissa».
4. Per tornare alle domande di partenza premi «Ripristina i predefiniti»: la lista che hai fatto si cancella.

Una domanda già mandata la salvi com'è: sotto il tuo messaggio premi «Salva come suggerimento».

> **Esempio.** Titolo: Offerte aperte. Testo: elenca le offerte aperte per cliente, con importo e scadenza, dalla più
> vicina.

### Farti ricordare una cosa {funzione: ai.memoria} {permesso: ai.add_memoriautente}

1. Scrivi: «Ricorda che i prezzi li voglio sempre senza IVA».
2. Ada ti mostra che cosa ricorderà: conferma.
3. Il ricordo vale per tutte le tue chat; lo ritrovi in [[icona ai-scintilla|Memoria]].

### Farti mandare un riepilogo ogni settimana {funzione: ai.pianificate} {permesso: ai.add_pianificata}

1. Scrivi: «Ogni lunedì alle 8 mandami i preventivi in scadenza».
2. Ada ti mostra l'attività che preparerà: conferma.
3. La ritrovi in [[icona ai-sveglia|Attività pianificate]], dove puoi cambiarla o fermarla.

## Il giro guidato e i primi passi

Vuoi rivedere la pagina un pezzo alla volta? [Rifai il giro guidato](url:ai:chat?giro=1).

Nella barra a sinistra, [[icona icon-check|Primi passi]] è la lista delle prime cose da fare: si spuntano da sole
quando le fai. Hai nascosto la lista? [Mostra di nuovo i primi passi](url:ai:chat?primi_passi=1).

### Le tue preferenze {funzione: ai.memoria} {permesso: ai.add_memoriautente}

Dai primi passi trovi «Le tue preferenze»: di cosa ti occupi, come vuoi le risposte, del tu o del lei. Ada se le
ricorda in tutte le tue aziende; le ritrovi, e le correggi, in [[icona ai-scintilla|Memoria]].

## Chiedilo ad Ada

Non sai come si fa una cosa in un'app? Chiedilo ad Ada: per le domande su come si usa AdaBox risponde da queste guide.

> **Esempio.** «Come si salva un grafico in dashboard?» · «A cosa serve il lucchetto?» · «Come creo un'area di
> lavoro?»
