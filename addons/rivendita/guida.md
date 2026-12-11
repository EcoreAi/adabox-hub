Rivendita è il portale di chi vende AdaBox. Ogni cliente ha un'istanza, con il suo piano, le suite e i moduli in più:
da qui decidi che cosa le spetta, e l'istanza lo riceve da sola, con una licenza firmata, senza che tu debba entrare
nel suo server. Qui arrivano anche le richieste dei clienti e i consumi dell'assistente AI da fatturare.

> **Esempio.** Rossi Srl ha il piano Base. Il suo amministratore, nella sua pagina «Applicazioni», preme «Richiedi
> l'installazione» sul Magazzino. In [Richieste](url:rivendita:richieste_lista) compare la richiesta del Magazzino per
> Rossi Srl, «Nuova». Premi «Approva e attiva» e, nella finestra, di nuovo «Approva e attiva»: il Magazzino entra nei
> «Moduli in più» dell'istanza e il canone sale del suo prezzo al mese. Alla sincronizzazione successiva l'istanza di
> Rossi scarica il Magazzino e lo installa; l'amministratore lo accende quando vuole, decidendo chi lo usa.

Come si legano le cose: un **modulo in vendita** nasce quando ne carichi il primo **pacchetto** (il file firmato di
una sua versione). Un **piano** è il prezzo base con le sue app; una **suite** è un gruppo di app per un reparto
(Vendite, Marketing…) che si compra accanto al piano. L'**istanza** di un cliente ha un piano, le suite comprate e i
moduli in più: la sua licenza comprende tutte queste app, più quelle di cui hanno bisogno per funzionare. Le
**richieste** sono le app e le suite che il cliente chiede dal suo catalogo.

## Le pagine

- [Istanze](url:rivendita:istanze_lista): un'istanza per cliente, con «Cliente», «Piano», «Canone al mese»,
  «Scadenza della licenza», «Ultimo contatto», «Utenti attivi», «Ospitata da noi» e «Attiva». Il canone è il prezzo
  del piano, più il prezzo per utente moltiplicato per gli utenti, più le suite e i moduli in più (un modulo in più
  che l'istanza ha già dal piano o da una suite comprata non si conta due volte); l'assistente a consumo è a parte.
  «Ultimo contatto» è l'ultima volta che l'istanza si è collegata al portale, «Utenti attivi» quanti utenti attivi ha
  riferito. Si cerca per cliente, email e indirizzo; «Raggruppa per» le divide per piano, per «Ospitata da noi» o per
  mese di scadenza. Nella scheda, in «Stato», «Moduli presenti» elenca i moduli installati sull'istanza con la loro
  versione, come li ha riferiti all'ultimo contatto. Tra messaggi e attività restano i cambi di piano, scadenza,
  utenti, «Attiva» e formula dell'assistente.
- [Richieste](url:rivendita:richieste_lista): le richieste arrivate dalle istanze, dalla più recente, con «Chiesta
  il», «Istanza», «Nome», «Tipo» («Installazione», «Demo» o «Suite»), «Chiesta da» e «Stato» («Nuova», «Approvata» o
  «Rifiutata»). Non si creano, non si cambiano e non si eliminano da qui: arrivano dai clienti e si decidono con i
  pulsanti.
- [Consumi AI](url:rivendita:consumi_ai_lista): l'assistente AI di ogni istanza, una riga per mese, come la riferisce
  l'istanza: «Formula», «Costo dei modelli ($)», «Di cui sul piano ($)», «Sulla quota», «Da fatturare (€)», «Di cui
  voce cloud ($)», «Voce oltre la quota, da fatturare (€)», «Persone in chat» e «Turni». In fondo c'è il «Totale».
  Non si cambia nulla: si legge.
- [Piani](url:rivendita:piani_lista): i piani, con «Prezzo al mese (€)», «Prezzo per utente al mese (€)», «Utenti
  inclusi», «Assistente AI» e «Attivo».
- [Suite](url:rivendita:suite_lista): le suite per reparto, con «Slug», «Prezzo al mese (€)», «Persone incluse»,
  «Visibile nel catalogo dei clienti» e «Ordine».
- [Moduli in vendita](url:rivendita:moduli_lista): il catalogo, con «Categoria», «Prezzo al mese (€)», «È un'app»,
  «Visibile nel catalogo dei clienti» e «Su misura». Non c'è «Nuovo»: un modulo nasce caricando il suo primo pacchetto.
- [Pacchetti](url:rivendita:pacchetti_lista): le versioni caricate di ogni modulo, con «Versione», «Kernel minimo»,
  «Dimensione (byte)», «Pubblicato» e «Caricato il». Di un pacchetto si cambia solo «Pubblicato».
- [Carica un pacchetto](url:rivendita:carica): la pagina per caricare il file .zip firmato di un modulo.

Tra i widget della [Dashboard](url:core:dashboard) ci sono «istanze attive», «canoni al mese», «assistente a consumo,
mese in corso» (la somma di «Da fatturare (€)» e di «Voce oltre la quota, da fatturare (€)»), «richieste nuove»,
«licenze in scadenza entro 60 giorni» (da oggi, senza quelle già scadute) e il grafico «Istanze per piano». Tutti
tranne «richieste nuove» contano solo le istanze attive.

## Come si fa

### Preparare un piano {permesso: rivendita.add_piano}

1. In [Piani](url:rivendita:piani_lista) premi «Nuovo». Scrivi il «Nome», il «Prezzo al mese (€)» e, se vendi a
   utente, il «Prezzo per utente al mese (€)»: si moltiplica per gli utenti dell'istanza e si somma al prezzo al mese.
2. In «Utenti inclusi» metti il tetto di utenti attivi (0 = senza tetto) e in «Moduli inclusi» scegli le app.
3. In «Assistente AI» scegli come lo vendi (vedi sotto) e premi «Salva».

Un cambio al piano vale per tutte le sue istanze alla loro sincronizzazione successiva: un'app tolta dal piano si
disinstalla dalle istanze che non la hanno anche in altro modo (i dati restano, e tornano se il cliente la ricompra).
Un piano
con delle istanze non si elimina: AdaBox risponde «Impossibile eliminare «…»: altri dati vi fanno riferimento.».
Spegnere «Attivo» non toglie il piano a chi lo ha, ma non si può più scegliere nella scheda di un'istanza: chi lo ha
già lo tiene, anche salvando la scheda.

#### L'assistente AI

- **Chiave del cliente**: il cliente usa le sue chiavi dei modelli; non c'è niente da fatturare.
- **Inclusa nel canone, con una quota**: i modelli li fornisci tu, con la tua chiave, fino alla «Quota AI per utente
  al mese ($)» e alla «Quota AI dell'istanza al mese ($)» (0 = senza quota). Finita la quota, i modelli che fornisci
  si fermano fino al mese dopo.
- **A consumo: canone più utilizzo**: i modelli li fornisci tu e si fattura quanto costano, con il «Ricarico sull'AI a
  consumo (%)». La «Quota AI dell'istanza al mese ($)» qui è il tetto massimo; la quota per utente non conta.

Le quote sono in dollari di costo dei modelli. La «Quota della voce cloud al mese ($)», con qualunque formula, è la
voce cloud compresa nel canone: oltre la quota la voce continua e il di più si fattura con il ricarico (0 = per la voce
non si fattura nulla).

#### Le funzioni dei moduli

Alcuni moduli hanno funzioni che si vendono a parte. In «Funzioni dei moduli» scegli i «Moduli con le funzioni
scelte»: di questi il piano comprende solo le «Funzioni comprese» che spunti, anche nessuna; gli altri moduli le hanno
tutte. Un'istanza può avere «Funzioni in più». Le funzioni si accendono e si spengono alla sincronizzazione, senza
installare nulla. Arrivano con i pacchetti: quelle che una versione nuova del modulo non ha più spariscono anche dai
piani.

> **Esempio.** Il piano Base ha la Chat tra i «Moduli con le funzioni scelte» e solo «Memoria» tra le «Funzioni
> comprese»: i clienti Base hanno l'assistente senza ricerca sul web e senza aree di lavoro.

### Preparare una suite {permesso: rivendita.add_suite}

1. In [Suite](url:rivendita:suite_lista) premi «Nuovo». Scrivi «Nome» e «Slug»: lo slug è il nome tecnico che va in
   licenza, e non va più cambiato dopo averla venduta.
2. Scegli le «App incluse», il «Prezzo al mese (€)» e le «Persone incluse»: quante persone del cliente possono usarne
   le app (0 = senza tetto).
3. Scrivi «Che cosa offre», il testo che il cliente legge nel suo catalogo. Con «Visibile nel catalogo dei clienti»
   spento la vedono solo i clienti che l'hanno già comprata; «Ordine» decide dove compare. Premi «Salva».

Sull'istanza una suite comprata fa nascere un reparto con le sue app; le app del piano sono comuni a tutti i reparti.
Una suite che un'istanza ha comprato non si elimina: AdaBox risponde «Questa suite non si elimina: …» con le istanze
che l'hanno. Per non venderla più spegni «Visibile nel catalogo dei clienti».

### Creare e seguire l'istanza di un cliente {permesso: rivendita.add_istanza}

1. In [Istanze](url:rivendita:istanze_lista) premi «Nuovo». In «Cliente» scrivi il nome, l'«Email di riferimento» e,
   per vostra memoria, l'«Indirizzo dell'istanza» e se è «Ospitata da noi».
2. In «Licenza» scegli il «Piano» e la «Scadenza della licenza». «Utenti» vuoto vuol dire quelli del piano, 0 senza
   tetto. «Giorni di grazia» (di partenza 30) sono i giorni dopo la scadenza prima che l'istanza vada in sola lettura.
   Aggiungi, se ci sono, «Suite comprate», «Moduli in più» e «Funzioni in più».
3. In «Assistente AI (vuoto = come il piano)» scrivi solo ciò che per questo cliente è diverso dal piano. Premi
   «Salva».
4. Premi «Genera il token» e, nella finestra che si apre, di nuovo «Genera il token»: il messaggio «Token di …» lo
   mostra una volta sola. Copialo e consegnalo a chi configura l'istanza del cliente: senza, l'istanza non si collega.

Da lì l'istanza si collega da sola, di partenza ogni ora: riferisce i moduli e gli utenti attivi e riceve licenza e
catalogo. Ogni cambio che fai nella scheda arriva al collegamento successivo. Un modulo nuovo arriva sul cliente
installato ma spento, e lo accende il suo amministratore (solo al primo avvio dell'istanza le app del piano sono già
accese); un modulo tolto si disinstalla, i dati restano. Dalla scadenza l'istanza non installa e non toglie più
moduli; finiti i giorni di grazia va in sola lettura e non scarica più i pacchetti. Per rinnovare basta spostare la
«Scadenza della licenza». Se «Ultimo contatto» è vecchio di giorni, l'istanza non si sta collegando.

Attenzione a tre cose:

- «Genera il token» chiede conferma, perché il token di prima smette subito di valere: l'istanza resta scollegata
  finché non riceve quello nuovo. Premilo solo per una nuova istanza o se il token è stato perso o rubato. Nella
  finestra puoi scrivere perché lo generi: tra i messaggi della scheda resta una nota con chi l'ha generato e il
  perché (il token no).
- Spegnere «Attiva» non revoca niente: il portale smette di rispondere e l'istanza tiene l'ultima licenza ricevuta
  fino alla sua scadenza. Per togliere un modulo, toglilo dalla licenza.
- Un'istanza con consumi AI o richieste non si elimina: AdaBox risponde «Questa istanza non si elimina: …» e ti
  suggerisce di togliere la spunta ad «Attiva», così i consumi da fatturare restano. Un'istanza senza consumi né
  richieste si elimina con «Elimina»; il cliente intanto resta con l'ultima licenza ricevuta.

### Rispondere a una richiesta {permesso: rivendita.change_richiesta}

1. Apri [Richieste](url:rivendita:richieste_lista) e filtra lo «Stato» «Nuova». Nella scheda leggi la «Nota» che ha
   scritto il cliente e chi l'ha mandata («Chiesta da»).
2. Per un'«Installazione» premi «Approva e attiva»: il modulo entra nei «Moduli in più» dell'istanza («… aggiunto a
   …: l'istanza lo installa alla prossima sincronizzazione.»). Per una «Suite» lo stesso pulsante la aggiunge alle
   «Suite comprate». In tutti e due i casi il canone sale del prezzo al mese del modulo o della suite.
3. Per una «Demo» organizza la demo con il cliente, poi premi «Demo gestita»: la licenza non cambia, e la richiesta
   si chiude anche sull'istanza del cliente, che può chiederne un'altra.
4. Se non la accogli premi «Rifiuta».

I pulsanti ci sono solo sulle richieste «Nuova». Ognuno apre una finestra che dice che cosa succede, dove puoi
scrivere una nota facoltativa che resta tra i messaggi della richiesta: la decisione parte solo quando premi di nuovo
il pulsante nella finestra, e non si annulla. Per tornare indietro togli il modulo o la suite dalla scheda
dell'istanza. Se intanto il modulo o la suite non sono più in vendita, AdaBox risponde per esempio «Il modulo … non è
più in vendita.»; se il modulo non ha un pacchetto pubblicato risponde «… non ha un pacchetto pubblicato: …», perché
l'istanza non avrebbe niente da installare. Il cliente vede l'esito alla sincronizzazione successiva: un modulo
rifiutato torna da richiedere, una suite rifiutata è segnata «Non accolta», e una demo gestita o rifiutata non è più
«Demo richiesta»: torna «Richiedi una demo». La richiesta di una suite che non è nel catalogo dei clienti arriva già
«Rifiutata», con il messaggio «Rifiutata dal portale: la suite non è nel catalogo dei clienti.», e il cliente la vede
«Non accolta». Allo stesso modo la richiesta di un modulo su misura arriva già «Rifiutata», con il messaggio
«Rifiutata dal portale: il modulo è su misura e non è nel catalogo dei clienti.», e sull'istanza del cliente si
chiude. Le richieste nuove si contano nella Dashboard, in «richieste nuove».

### Mettere in vendita un modulo {permesso: rivendita.change_pacchetto}

1. Apri [Carica un pacchetto](url:rivendita:carica), scegli il file .zip del modulo e premi «Pubblica». Il pacchetto
   lo prepara e lo firma chi sviluppa il modulo: senza firma AdaBox risponde «Pacchetto rifiutato: …». Se va bene, «…
   pubblicato: le istanze licenziate lo ricevono alla prossima sincronizzazione.».
2. Al primo pacchetto il modulo compare in [Moduli in vendita](url:rivendita:moduli_lista), con nome, riassunto,
   categoria e icona presi dal modulo e, per i moduli di AdaBox, una scheda commerciale di partenza.
3. Apri il modulo e premi «Modifica»: scegli il «Prezzo al mese (€)», se è «Visibile nel catalogo dei clienti» e se è
   «Su misura», poi in «Scheda nel catalogo» scrivi «Che cosa fa», le «Funzioni» (una per riga) e il «Link alla
   demo» (vuoto vale il link generale del portale, se c'è). Premi «Salva».
4. Aggiungilo a un piano, a una suite o ai «Moduli in più» di un'istanza.

Il cliente vede nel suo catalogo il nome, il riassunto, l'icona, «Che cosa fa» nella finestra «Informazioni», le
funzioni e «Guarda la demo»; il prezzo no. Non vede i moduli che non sono app, quelli non visibili nel catalogo e quelli
su misura, se non li ha. Un modulo «Su misura» è di un cliente: lo riceve solo chi lo ha tra i «Moduli in più», mai da
un piano o da una suite, e non si può chiedere.

Per una versione nuova carica il suo pacchetto: le istanze che hanno il modulo si aggiornano alla sincronizzazione.
Una versione già caricata non si carica di nuovo, perché chi la ha già non la scaricherebbe: AdaBox risponde
«Pacchetto rifiutato: la versione … è già sul portale: …». Per delle modifiche serve un pacchetto con una versione
più alta. I pacchetti dopo il primo cambiano solo l'icona del modulo: nome, riassunto, categoria, «È un'app», prezzo,
catalogo, su misura e scheda restano i tuoi. In [Pacchetti](url:rivendita:pacchetti_lista), spegnere «Pubblicato»
ritira una versione: le istanze ricevono l'ultima versione ancora pubblicata (se non ce n'è nessuna, il modulo non
arriva più a chi non l'ha) e chi ha già quella ritirata la tiene. «Elimina» toglie il pacchetto e il suo file.

Un modulo in vendita che è in un piano, in una suite o nei «Moduli in più» di un'istanza (anche spenta), o di cui ha
bisogno l'ultima versione pubblicata di un altro modulo, non si elimina: AdaBox risponde «Questo modulo non si
elimina: …» e dice dove è usato. Per non venderlo più ai clienti nuovi spegni «Visibile nel catalogo dei clienti».

### Leggere i consumi AI {permesso: rivendita.view_consumoai}

Ogni ora le istanze con l'assistente incluso nel canone o a consumo mandano i numeri del mese in corso e di quello
prima: costo dei modelli, parte sui modelli che fornisci tu, turni e persone. Niente nomi, niente testi. Con «Chiave
del cliente» non arriva niente, salvo la voce cloud.

1. Apri [Consumi AI](url:rivendita:consumi_ai_lista) e filtra il «Mese», o raggruppa per mese o per istanza.
2. Con «A consumo: canone più utilizzo» guarda «Da fatturare (€)»: «Di cui sul piano ($)» per il cambio
   dollaro-euro, più il ricarico.
3. Con «Inclusa nel canone, con una quota» guarda «Sulla quota»: quanta parte della quota del mese è stata usata. Non
   c'è niente da fatturare.
4. Con una quota della voce, «Voce oltre la quota, da fatturare (€)» è il di più da fatturare.

La riga del mese in corso si riscrive a ogni invio, con le condizioni e il cambio di quel momento. Al primo invio
dopo la fine del mese la riga fissa le condizioni di allora: formula, quote, ricarico e cambio. Nella scheda della riga
ricarico e cambio sono in «Condizioni», con «Condizioni fissate il» (nei mesi chiusi prima di Rivendita 1.7 ricarico
e cambio sono vuoti: non si registravano). Da lì, se a dicembre cambi il ricarico, la formula, una quota o il cambio,
la riga di novembre non cambia; se l'istanza manda ancora numeri di novembre arrivati in ritardo (lo fa fino alla fine
di dicembre), cambiano i consumi, ma si contano con le condizioni fissate. Poi la riga resta ferma. Il portale non
emette fatture: le fai tu, con questi numeri.

> **Esempio.** Rossi Srl ha l'assistente a consumo con un ricarico del 20% e il cambio a 0,90. A novembre «Di cui sul
> piano ($)» è 10: «Da fatturare (€)» è 10 × 0,90 × 1,20 = 10,80 €.

## Chiedilo ad Ada {app: ai}

Ada legge le istanze (cliente, piano, scadenza, giorni di grazia, utenti, utenti attivi, ultimo contatto, moduli
presenti, suite, moduli e funzioni in più, condizioni dell'assistente, note), le richieste, i consumi AI, i piani, le
suite, i moduli in vendita e i pacchetti. Il token no.

> **Esempio.** «Quali licenze scadono entro marzo?» · «Quali istanze non si collegano da più di una settimana?» ·
> «Quanto c'è da fatturare per l'assistente a consumo a novembre, per cliente?» · «Quali richieste sono ancora nuove?»

### Farle fare le modifiche {funzione: ai.scritture} {permesso: rivendita.change_istanza}

Puoi chiederle di cambiare un'istanza, per esempio «Sposta la scadenza di Rossi Srl al 31 dicembre 2027», o di
premere «Approva e attiva», «Demo gestita» o «Rifiuta» su una richiesta: Ada prepara la modifica e la fa solo quando
confermi. «Genera il token» non lo preme mai.

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «Rivendita»:

- **Cambio dollaro → euro per l'assistente a consumo**: quanti euro vale un dollaro. I costi dei modelli sono in
  dollari, gli importi ai clienti in euro. Di partenza è 1.00: va tenuto aggiornato a mano. Vale per tutte le
  aziende e cambia «Da fatturare (€)» e «Voce oltre la quota, da fatturare (€)» del mese in corso dal successivo
  invio delle istanze: i mesi chiusi tengono il cambio fissato alla loro chiusura.
- **Chi vende, nell'avviso della licenza scaduta**: il nome che le istanze dei clienti mostrano quando la licenza è
  scaduta e sono in sola lettura, in «Contatta … per rinnovarla.». Arriva con la licenza, alla sincronizzazione
  successiva. Vuoto, l'avviso dice «il tuo fornitore».

### Chi può fare che cosa {permesso: auth.change_user}

Dal menu con il tuo nome, «Utenti e ruoli»: il livello del ruolo per Rivendita decide che cosa si fa.

- **Sola lettura**: vede tutte le pagine (istanze, richieste, consumi, piani, suite, moduli in vendita e pacchetti),
  ma non cambia nulla, non decide le richieste e non carica pacchetti.
- **Lavoro** e **Responsabile**: possono fare tutto: istanze, token, richieste, piani, suite, moduli e pacchetti.
  Rivendita ha un solo gruppo, quindi «Lavoro» vale come «Responsabile»: dallo solo a chi deve gestire licenze e
  token.
