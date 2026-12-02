Con il Parco auto tieni l'elenco dei veicoli aziendali: a chi sono assegnati, quanti chilometri hanno e quando scadono
assicurazione, bollo, revisione e tagliando. Per ogni veicolo registri i costi (carburante, manutenzioni, multe…) e, se
è a noleggio o in leasing, il contratto con il canone mensile.

> **Esempio.** La Panda AB123CD è assegnata a Mario Rossi. Mario fa il pieno e registra 60 € di «Carburante o ricarica»
> con «Km al momento» 10.450: i chilometri della Panda diventano 10.450. Nella scheda della Panda, la sezione «Costi del
> 2026 fino a oggi» somma le spese dell'anno e, per chi vede i contratti, i canoni del noleggio già caduti.

## Le pagine

Chi ha il livello «Responsabile» vede tutti i veicoli dell'azienda. Gli altri vedono i veicoli assegnati a loro (in
«Assegnato a» c'è la loro scheda di Personale) e quelli senza «Assegnato a», con i loro costi.

- [Veicoli](url:flotta:veicoli_lista): i veicoli con «Targa», «Marca e modello», «Assegnato a», «Possesso»,
  «Chilometri», «Assicurazione fino al», «Prossima revisione» e «In uso». Si filtrano per possesso, alimentazione e
  «In uso»; la ricerca trova la targa, il modello e il cognome di chi ha il veicolo.
- [Costi](url:flotta:costi_lista): i costi dei veicoli con «Data», «Veicolo», «Tipo», «Importo (€)», «Km al momento» e
  «Chi», e in fondo il totale degli importi. Si filtrano per tipo e per veicolo (con «Sola lettura» e «Lavoro» il
  filtro è «Targa», con le targhe dei costi che vedi); «Raggruppa per» li divide per tipo, per veicolo o per mese, e
  c'è anche la vista «Pivot».
- [Contratti](url:flotta:contratti_lista): i contratti di noleggio a lungo termine e di leasing, con «Veicolo»,
  «Società», «Dal», «Al», «Canone mensile (€)» e «Km compresi». La vista «Gantt» mostra ogni contratto come una barra,
  sei mesi alla volta.

Nella scheda di un veicolo, sotto i suoi dati, la sezione «Costi del … fino a oggi» guarda l'anno in corso, dal 1°
gennaio a oggi:

- **Spese**: i costi registrati quest'anno con la data fino a oggi, divisi per tipo nella riga sotto.
- **Canoni**: un canone mensile per ogni canone già caduto quest'anno; quelli dei mesi che devono ancora venire non
  contano. I mesi si contano da «Dal»: il canone cade ogni mese nello stesso giorno (l'ultimo del mese, nei mesi più
  corti) finché non si supera «Al», e conta nell'anno in cui cade.
- **Totale**: spese più canoni, tutti e due fino a oggi.

«Canoni» e «Totale» li vede solo chi vede i contratti (la pagina Contratti), con sotto il titolo «Canoni già caduti:
quelli dei mesi che verranno non contano»; agli altri la sezione mostra le sole «Spese».

Sotto ci sono le scadenze vicine: assicurazione, bollo, revisione e tagliando entro 30 giorni o già passate (queste in
rosso), e «Tagliando ai km» quando mancano 500 km o meno al chilometraggio del tagliando. Chi può registrare i costi
trova anche «Registra un costo», se il veicolo è in uso.

In [Il mio riepilogo](url:riepilogo:pagina), chi vede i veicoli trova le stesse scadenze nella sezione «Da fare», solo
per i veicoli «In uso» che vede: per esempio «AB123CD · Assicurazione il 15/12» oppure «AB123CD · Revisione il 01/12
(scaduta)». Nella scheda di un dipendente, in Personale, la riga «Veicoli assegnati:» elenca i suoi veicoli in uso tra
quelli che vedi, con «(uso anche privato)» accanto a quelli che usa anche per sé.

## Come si fa

### Aggiungere un veicolo {permesso: flotta.add_veicolo}

1. Apri [Veicoli](url:flotta:veicoli_lista) e premi «Nuovo».
2. Scrivi la «Targa»: spazi e minuscole non contano, «ab 123 cd» diventa «AB123CD». Poi «Marca e modello», e scegli
   «Possesso» («Di proprietà», «Noleggio a lungo termine» o «Leasing») e «Alimentazione».
3. In «Assegnato a» scegli il dipendente che lo usa. Spunta «Uso anche privato» se lo usa anche per sé: è un fringe
   benefit in busta paga, da comunicare al consulente.
4. Scrivi i «Chilometri» di oggi e, se la sai, la data in «Immatricolato il».
5. In «Scadenze» metti le date di «Assicurazione fino al», «Bollo fino al», «Prossima revisione» e «Prossimo
   tagliando»; se il tagliando va fatto a un chilometraggio, scrivilo in «Tagliando ai km».
6. Premi «Salva».

Nella stessa azienda due veicoli non possono avere la stessa targa. In «Assegnato a» ci sono i dipendenti attivi
dell'azienda in cui lavori; un veicolo assegnato a chi non è più attivo lo tiene finché non lo cambi. Quando con
«Modifica» cambi «Assegnato a» o «Chilometri», il cambio resta tra i messaggi del veicolo: così sai chi l'ha avuto e
quando.

Per caricare tanti veicoli insieme usa «Dati», «Importa da CSV o Excel…». Ciò che il file non dice prende i valori
di partenza, come nel form: un veicolo nuovo senza le colonne «In uso», «Possesso» e «Chilometri» è in uso, di
proprietà e a 0 km. Con «Aggiorna i record esistenti con lo stesso targa» una riga con una targa già presente aggiorna
quel veicolo invece di crearne uno nuovo; anche qui spazi e minuscole non contano, «AB 123 CD» è AB123CD. Senza quella
spunta una targa già presente è un errore, e lo è anche una targa che compare in due righe del file: la «Prova a secco»
li elenca con il numero della riga, e finché ci sono errori non si salva nulla.

### Tenere aggiornate le scadenze {permesso: flotta.change_veicolo}

AdaBox non sposta le date da solo: registrare un costo di tipo «Assicurazione» o «Bollo» non cambia la scadenza.

1. Quando rinnovi l'assicurazione, paghi il bollo o fai revisione e tagliando, apri il veicolo e premi «Modifica».
2. In «Scadenze» scrivi la data nuova. Dopo un tagliando a chilometri, scrivi in «Tagliando ai km» quello successivo.
3. Premi «Salva». La scadenza sparisce dalla scheda e dal riepilogo quando la data nuova è a più di 30 giorni.

> **Esempio.** L'assicurazione della Panda scade il 15 dicembre: dal 15 novembre la scheda mostra «Assicurazione
> 15/12/2026». Rinnovata la polizza, scrivi 15/12/2027 in «Assicurazione fino al» e l'avviso sparisce.

### Registrare un costo {permesso: flotta.add_costoveicolo}

1. Nella scheda del veicolo premi «Registra un costo»: il veicolo è già scelto. Oppure, in
   [Costi](url:flotta:costi_lista), premi «Nuovo» e scegli il «Veicolo» tra quelli in uso che vedi.
2. Controlla la «Data» (è proposta oggi), scegli il «Tipo» e scrivi l'«Importo (€)».
3. Se li sai, scrivi i «Km al momento» e, per carburante o ricarica, i «Litri o kWh». In «Chi» scegli il dipendente
   tra quelli attivi (con «Lavoro» solo te stesso, se hai una scheda in Personale) e, se serve, scrivi una
   «Descrizione».
4. Premi «Salva».

Se i «Km al momento» sono più dei chilometri del veicolo, il veicolo prende questi e il cambio resta tra i messaggi del
veicolo, con «Dal costo «…» del …» e il nome di chi l'ha registrato. Se ne hai scritti troppi, chi ha il livello
«Responsabile» corregge o cancella il costo: il veicolo torna ai chilometri che aveva prima, o a quelli più alti degli
altri suoi costi, e anche questo resta tra i messaggi. Se nel frattempo «Chilometri» è cambiato nel veicolo, o un altro
costo l'ha alzato di più, il veicolo resta com'è.

Un costo registrato qui serve a sapere quanto costa il veicolo: non rimborsa nessuno e non va in contabilità. Se l'ha
pagato un dipendente di tasca sua, il rimborso passa dalle note spese.

### Registrare un contratto di noleggio o leasing {permesso: flotta.add_contrattoveicolo}

1. Apri [Contratti](url:flotta:contratti_lista) e premi «Nuovo».
2. Scegli il «Veicolo» e, in «Società», il contatto della società di noleggio o di leasing.
3. Scrivi «Dal» e «Al» (se la fine viene prima dell'inizio AdaBox risponde «La fine viene dopo l'inizio.»), il
   «Canone mensile (€)» e, se ci sono, «Km compresi» e «Riscatto (€)».
4. Premi «Salva».

Il canone entra nei «Canoni» della scheda del veicolo. «Km compresi» e «Riscatto (€)» sono un promemoria: AdaBox non
confronta i chilometri fatti con quelli compresi e non conta il riscatto tra i costi. Il «Possesso» del veicolo non
cambia da solo. Due contratti dello stesso veicolo non possono avere giorni in comune: AdaBox risponde «Il veicolo ha
già un contratto dal … al …: due contratti dello stesso veicolo non si sovrappongono.». Un rinnovo comincia il giorno
dopo la fine del contratto di prima.

> **Esempio.** Noleggio dal 15 marzo 2026 al 14 marzo 2029 a 400 € al mese: il 20 marzo 2026 i «Canoni» sono 400 €, il
> canone del 15 marzo; il 20 dicembre sono 4.000 €, dieci canoni dal 15 marzo al 15 dicembre. Nel 2027 e nel 2028
> sono dodici, nel 2029 due, il 15 gennaio e il 15 febbraio: in tutto 36 canoni per un contratto di 36 mesi.

### Quando un veicolo esce dal parco {permesso: flotta.change_veicolo}

Apri il veicolo, premi «Modifica», togli la spunta a «In uso» e premi «Salva». Il veicolo resta con i suoi costi e
contratti, ma le sue scadenze non arrivano più nel riepilogo, non si sceglie più nei costi e nei contratti nuovi e non
compare più in «Veicoli assegnati:»; per ritrovarlo, in [Veicoli](url:flotta:veicoli_lista) filtra «In uso» su «No».
Se arriva un costo dopo, per esempio una multa, rimetti la spunta, registra il costo e toglila di nuovo.

Un veicolo con costi o contratti non si elimina: non ha «Elimina», e nella sezione «Costi del …» chi potrebbe
eliminarlo legge «Un veicolo con costi o contratti non si elimina: quando esce dal parco togli la spunta a «In uso».».
«Elimina» c'è solo per un veicolo senza costi né contratti, per esempio inserito per sbaglio, e non si può
annullare.

## Chiedilo ad Ada {app: ai}

Ada legge i veicoli e i costi che puoi vedere, con le stesse regole delle pagine, e i contratti se hai la pagina
Contratti: targa, modello, a chi è assegnato, chilometri, date delle scadenze, tipo e importo di ogni costo. Conta,
somma e raggruppa i costi per veicolo, tipo o mese. Non calcola la sezione «Costi del …» con i canoni e non legge gli
avvisi del riepilogo: le scadenze le trova cercando tra le date.

> **Esempio.** «Quali veicoli hanno l'assicurazione in scadenza entro gennaio?» · «Quanto abbiamo speso di carburante
> quest'anno, per veicolo?» · «A chi è assegnata la AB123CD?» · «Quali veicoli sono a uso anche privato?»

### Farle registrare un costo {funzione: ai.scritture} {permesso: flotta.add_costoveicolo}

Puoi chiederle anche di registrare un costo, per esempio «Registra 60 € di carburante di oggi sulla AB123CD, a 10.450
km»: Ada prepara il costo e lo salva solo quando confermi. I chilometri del veicolo si aggiornano come dal form, e
come dal form il costo va solo su un veicolo che vedi.

## Per chi amministra {permesso: auth.change_user}

Il Parco auto non ha impostazioni sue: che cosa può fare ognuno lo decide il ruolo.

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per il Parco auto decide che cosa si fa.

- **Sola lettura**: vede Veicoli e Costi, ma solo i veicoli assegnati a lui e quelli senza «Assegnato a», con i loro
  costi. Nella sezione «Costi del …» della scheda vede le sole «Spese», senza «Canoni» e «Totale». Non ha la pagina
  Contratti e non registra nulla.
- **Lavoro**: vede come «Sola lettura» e in più registra i costi, solo sui veicoli che vede e, in «Chi», solo a nome
  suo. Non li corregge e non li cancella: un costo sbagliato lo sistema chi ha il livello «Responsabile». Non cambia i
  veicoli.
- **Responsabile**: vede tutti i veicoli e tutti i costi dell'azienda e può fare tutto: veicoli, scadenze, contratti,
  costi e importazione.

Un veicolo è assegnato a una persona quando in «Assegnato a» c'è la sua scheda di Personale, quella con il suo utente in
«Utente». Chi non ha una scheda collegata vede solo i veicoli senza «Assegnato a». Le stesse regole valgono per i
filtri, le esportazioni, la vista «Pivot», le scadenze del riepilogo, Ada e la API: con «Sola lettura» e «Lavoro» le
multe e i costi dei veicoli dei colleghi non si vedono. La riga «Veicoli assegnati:» nella scheda di un dipendente la
vede chi vede sia i veicoli sia quella scheda in Personale, e mostra solo i veicoli che vede.
