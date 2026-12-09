La Wiki raccoglie le procedure e le conoscenze dell'azienda in pagine scritte da voi, ordinate ad albero dentro gli
spazi. Ogni modifica resta tra le versioni. Con l'assistente AI fai domande alla wiki e scopri quali pagine mancano.

> **Esempio.** Nello spazio «Procedure» la pagina «Resi dei clienti» ha due sezioni, «Autorizzazione» e «Rimborso».
> Un collega scrive in «Chiedi alla wiki» «come si rimborsa un reso?»: Ada risponde con quello che dice la sezione
> «Rimborso» e il link della citazione apre la pagina proprio lì.

## Le pagine

- [Pagine](url:wiki:pagine_lista): le pagine degli spazi che puoi leggere, con «Titolo», «Spazio», «Sotto la pagina»,
  «Aggiornata il» e «Aggiornata da». Si filtrano per spazio e si cercano nel titolo e nel testo.
- [Spazi](url:wiki:spazi_lista): gli spazi che puoi leggere, con «Nome» e «Tutta l'azienda legge». Ci sono quelli
  aperti a tutti e quelli di cui sei membro; i responsabili della Wiki li vedono tutti.
- [Chiedi alla wiki](url:wiki:chiedi): una domanda all'assistente, che risponde solo con le pagine che puoi leggere
  (la pagina dice quante sono).
- [Domande senza risposta](url:wiki:domande_lista): le domande fatte alla wiki senza trovare nulla, con «Domanda»,
  «Volte», «L'ultima volta» e «Risolta». In cima quelle aperte, prima le più chieste.

Nella scheda di una pagina, sopra il testo, c'è lo spazio con le pagine madri, da cliccare per risalire. Sotto il testo
ci sono «Pagine qui sotto», il riquadro «Hai una domanda?» per chiedere alla wiki, «Citata da: …» con le pagine dello
stesso spazio che la collegano, e le «Versioni», le ultime 15, con data, autore e titolo. In fondo ci sono i messaggi
e le note della pagina, come in ogni scheda.

## Come si fa

### Scrivere una pagina {permesso: wiki.add_paginawiki}

1. In [Pagine](url:wiki:pagine_lista) premi «Nuovo». Da una pagina, «Pagina qui sotto» apre una pagina nuova con
   spazio e pagina madre già scelti.
2. Scrivi il «Titolo» e scegli lo «Spazio»: ci sono solo quelli in cui scrivi.
3. Se la pagina sta sotto un'altra, sceglila in «Sotto la pagina»: dev'essere dello stesso spazio («La pagina sopra è
   di un altro spazio.»). «Ordine» decide il posto tra le pagine sorelle: prima i numeri più bassi (di partenza 10).
4. Scrivi il «Testo» in markdown e premi «Salva». La pagina ha la sua prima versione.

Nel testo:

- `# Titolo` e `## Sottotitolo` dividono la pagina in sezioni: Ada cita la sezione da cui prende ogni informazione;
- `**grassetto**` e le righe che cominciano con `- ` fanno il grassetto e gli elenchi;
- `[Rossi Srl](/contatti/contatti/42/)` collega un elemento di AdaBox, qui un contatto: copia l'indirizzo dalla sua
  scheda;
- `[[Resi dei clienti]]` collega un'altra pagina dello stesso spazio, `[[Resi dei clienti|i resi]]` con un altro
  testo. Se la pagina non c'è ancora, il link diventa «… (da scrivere)» e apre una pagina nuova con quel titolo.

Scrivi solo negli spazi in cui sei membro con «Legge e scrive»; i responsabili della Wiki scrivono in tutti. Se lo
«Spazio» è vuoto, chiedi a un responsabile di aggiungerti a uno spazio.

### Cambiare una pagina e tornare a una versione {permesso: wiki.change_paginawiki}

1. Apri la pagina e premi «Modifica». Cambia titolo, testo, spazio o pagina madre e premi «Salva».
2. Se hai cambiato il titolo o il testo, nasce una versione nuova, con te come autore.
3. Per tornare indietro, nelle «Versioni» premi «Ripristina» accanto a una versione precedente: AdaBox dice
   «Ripristinata la versione …: è diventata quella attuale.». Il ripristino è a sua volta una versione nuova, quindi
   non si perde niente.

Se sposti una pagina in un altro spazio, la seguono tutte le pagine che stanno sotto di lei, con le loro sottopagine:
chi non legge il nuovo spazio non le vede più. Una pagina la elimina solo un responsabile della Wiki, con le sue
versioni; le pagine che stavano sotto di lei restano e salgono in cima allo spazio.

### Creare uno spazio e sceglierne i membri {permesso: wiki.add_spaziowiki}

1. In [Spazi](url:wiki:spazi_lista) premi «Nuovo».
2. Scrivi «Nome» e «Descrizione». Lascia spuntato «Tutta l'azienda legge» perché tutti quelli che usano la Wiki leggano
   le pagine; togli la spunta perché le leggano solo i membri.
3. In «Membri» aggiungi una riga per persona, con la «Persona» e il «Ruolo»: «Legge» o «Legge e scrive». Premi «Salva».

In uno spazio aperto a tutti, «Legge» non aggiunge nulla: serve negli spazi chiusi. Scrivono sempre e solo i membri con
«Legge e scrive» e i responsabili della Wiki, che leggono e scrivono anche negli spazi chiusi.

Gli spazi della Wiki non sono gli spazi di lavoro dei Documenti: membri e permessi si decidono a parte (vedi
[la guida dei Documenti](guida:documenti#lavorare-negli-spazi-di-lavoro)).

### Fare una domanda alla wiki {funzione: ai.conoscenza}

1. Apri [Chiedi alla wiki](url:wiki:chiedi), oppure usa «Hai una domanda?» in fondo a una pagina.
2. Scrivi la domanda, per esempio «come si gestisce un reso di un cliente?», e premi «Chiedi».
3. Si apre la chat di Ada, limitata alla Wiki: Ada cerca solo nelle pagine che puoi leggere e nei loro messaggi e
   risponde citando le sezioni. Il link di ogni citazione apre la pagina a quella sezione.

Se la wiki non dice nulla sull'argomento, Ada lo dice invece di inventare. Quando la ricerca non trova proprio nessun
testo nella wiki, la domanda finisce in [Domande senza risposta](url:wiki:domande_lista), senza il nome di chi l'ha
fatta. Se invece trova pagine che parlano d'altro, Ada risponde che la wiki non lo dice ma la domanda non si registra.
Senza l'assistente, la pagina dice «Per fare domande alla wiki serve l'assistente AI: chiedi all'amministratore di
attivarlo per te.».

### Chiudere le domande senza risposta {permesso: wiki.change_domandawiki}

1. Apri [Domande senza risposta](url:wiki:domande_lista): in cima ci sono le domande aperte fatte più volte.
2. Scrivi la pagina che risponde, o completa quella che c'è.
3. Apri la domanda, premi «Modifica», spunta «Risolta» e premi «Salva».

La domanda non si chiude da sola quando qualcuno scrive la pagina. Le stesse parole, anche in un altro ordine, contano
come la stessa domanda: se qualcuno la rifà, «Volte» cresce e la domanda si riapre, anche se era «Risolta». Le domande
che non meritano una pagina si eliminano.

## Chiedilo ad Ada {app: ai}

Ada legge le pagine degli spazi che puoi leggere, con titolo, spazio, pagina madre, testo, chi le ha aggiornate e
quando, e legge gli spazi. Le domande senza risposta non le legge e non le cita come fonti: chi è responsabile della
Wiki le trova in [Domande senza risposta](url:wiki:domande_lista).

> **Esempio.** «Che cosa dice la wiki sui resi?» · «Quali pagine della wiki sono state aggiornate questo mese?» ·
> «Chi ha aggiornato la pagina sui resi?»

### Cercare nelle pagine {funzione: ai.conoscenza}

Ada cerca nel testo intero delle pagine, diviso alle sezioni: ogni pezzo porta il suo percorso, per esempio
«Procedure › Magazzino › Resi», e la citazione apre la pagina alla sezione giusta. Una pagina salvata o eliminata si
aggiorna nelle sue ricerche entro pochi istanti. Nella chat di sempre Ada trova le pagine della wiki insieme ai
documenti, alle note e agli altri dati che vedi; in «Chiedi alla wiki» cerca solo nella wiki. Per i file dei Documenti
vedi [la guida dei Documenti](guida:documenti#cercare-dentro-i-documenti).

### Farle scrivere una pagina {funzione: ai.scritture} {permesso: wiki.add_paginawiki}

Puoi chiederle di scrivere o aggiornare una pagina in uno spazio in cui scrivi: Ada prepara la pagina e la salva solo
quando confermi. Resta tra le versioni come le altre, con te come autore.

## Per chi amministra

La Wiki non ha impostazioni né lavori pianificati: chi legge e chi scrive lo decidono gli spazi e i livelli.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per la Wiki decide che cosa si fa. In più, si scrive
solo negli spazi in cui si è membri con «Legge e scrive»: il livello «Lavoro» da solo non basta.

- **Sola lettura**: legge le pagine degli spazi aperti e di quelli di cui è membro, con le loro versioni, e fa
  domande alla wiki. Non scrive e non ripristina le versioni, nemmeno dove è membro con «Legge e scrive».
- **Lavoro**: in più scrive e cambia le pagine degli spazi in cui è membro con «Legge e scrive». Non elimina pagine,
  non crea spazi e non vede le domande senza risposta.
- **Responsabile**: può fare tutto: legge e scrive in tutti gli spazi, anche in quelli chiusi, crea gli spazi e ne
  sceglie i membri, elimina le pagine, vede e chiude le domande senza risposta.

All'installazione la Wiki non dà un livello a nessuno: chi ha un ruolo riceve il livello del suo ruolo, agli altri lo
si assegna da «Utenti e ruoli».
