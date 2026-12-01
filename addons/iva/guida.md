Con IVA prepari la liquidazione dell'IVA di ogni mese o trimestre, senza contabilità: AdaBox somma l'IVA delle
fatture emesse e quella delle fatture ricevute registrate, porta crediti e debiti da un periodo all'altro e prepara il
file della Comunicazione LIPE. Il versamento con l'F24 e la dichiarazione annuale restano a te e al commercialista.

> **Esempio.** A gennaio le fatture emesse hanno 2.200 € di IVA e quelle ricevute registrate 1.400 €: la liquidazione
> dice 800 € da versare entro il 16/02, F24 codice 6001. Se a febbraio l'IVA detratta supera quella a debito, la
> differenza resta a credito e scala il debito di marzo.

## Le pagine

- [Liquidazione](url:iva:liquidazione): i periodi dell'anno, dal più recente, fino a quello in corso. Per ognuno «IVA a
  debito», «IVA detratta», «Riporti» (il credito o il debito che arriva dal periodo prima), «Da versare», «A credito»,
  la «Scadenza» con il codice F24 e lo «Stato»: «aperta», «chiusa» o «versata il …». Scegli l'anno e premi «Mostra»;
  premi un periodo per aprirlo. «Esporta CSV» scarica tutti i righi dell'anno.
- [Comunicazione LIPE](url:iva:lipe): la comunicazione delle liquidazioni di un trimestre, da scaricare come file XML.
  Chi liquida ogni mese ha un modulo per mese, chi liquida ogni trimestre un modulo solo; le colonne sono i righi VP2,
  VP3, VP4, VP5 e VP14.

Se la liquidazione è mensile o trimestrale lo decide chi amministra, nelle impostazioni. Nella scheda di una fattura
ricevuta, in [Fatture ricevute](url:sdi:passive_lista), la sezione «IVA detraibile» dice quanta della sua IVA si detrae.
Il pacchetto di [Per il commercialista](url:fatturazione:commercialista) contiene anche le liquidazioni IVA del periodo
scelto, e il file LEGGIMI elenca quelle non ancora chiuse.

## Come si fa

### Controllare la liquidazione di un periodo

1. Apri [Liquidazione](url:iva:liquidazione), scegli l'anno e premi il nome del periodo, per esempio «Marzo 2026».
2. Sotto il titolo vedi se è aperta («Aperta: si ricalcola dai registri») o chiusa, e la scadenza del versamento con il
   codice F24.
3. «Risultato» ha i righi della LIPE, da VP2 a VP14, e in fondo «Importo da versare», «Importo a credito» o «Niente da
   versare». Un debito sotto il versamento minimo non si versa ora: passa al periodo successivo.
4. «IVA a debito» divide per aliquota le fatture emesse con data nel periodo, con le note di credito in meno. «IVA a
   credito» fa lo stesso con le fatture ricevute registrate nel periodo e mostra la parte «Non detraibile». «Registro
   vendite» e «Registro acquisti» aprono i documenti uno per uno.
5. Un numero non torna? Correggi le fatture: finché il periodo è aperto, la liquidazione si ricalcola da sola.

Una fattura ricevuta entra nel mese in cui la registri in AdaBox, cioè il giorno in cui premi «Registra», non in quello
della sua data. L'IVA in scissione dei pagamenti non entra: la versa il cliente. Le fatture emesse a esigibilità
differita entrano quando le incassi, in proporzione, e comunque tutte dopo un anno dalla loro data; quelle ricevute
quando le paghi. Le autofatture d'integrazione (TD16–TD20 e TD28) vanno sia a debito sia a credito.

> **Esempio.** Una fattura ricevuta con 22 € di IVA, detraibile al 50%: 11 € vanno nell'IVA detratta e 11 € nella riga
> «Non detraibile».

Nell'ultimo mese di ogni trimestre (in ogni trimestre, se liquidi a trimestre) la sezione «Imposta di bollo» conta le
fatture elettroniche con il bollo del trimestre e dà importo, codice F24 e scadenza. L'importo esatto lo calcola
l'Agenzia nell'area Fatture e corrispettivi.

### Aggiungere le voci che non stanno nei registri {permesso: iva.change_liquidazione}

Alcune cifre non stanno nelle fatture: le scrivi tu, con i numeri che ti dà il commercialista.

1. Apri un periodo aperto e scendi a «Voci che non stanno nei registri».
2. Compila ciò che serve: «Credito dell'anno prima usato», «Crediti d'imposta usati», «Versamenti auto UE» e, solo
   nell'ultimo periodo dell'anno, «Acconto di dicembre versato» con il «Metodo dell'acconto». In «Note» scrivi da dove
   vengono le cifre.
3. Premi «Salva»: il «Risultato» si aggiorna.

L'acconto si scrive in dicembre (o nel quarto trimestre), da 103,29 € in su, con il metodo: «1 · Storico», «2 ·
Previsionale», «3 · Analitico» o «4 · Soggetti particolari». Se i crediti d'imposta superano il dovuto, AdaBox ne usa
solo quanto basta ad azzerarlo e te lo dice in cima alla pagina. In un periodo chiuso queste voci si leggono soltanto:
per cambiarle riaprilo.

### Chiudere il periodo e segnare il versamento {permesso: iva.change_liquidazione}

1. Controlla il periodo e premi «Chiudi il periodo». I periodi si chiudono in ordine (prima gennaio, poi febbraio…),
   perché il credito o il debito di uno entra nel successivo.
2. Da chiuso, i numeri restano quelli anche se una fattura cambia: sotto il titolo c'è «Chiusa il …» con il nome di chi
   l'ha chiusa. Se dopo la chiusura i registri cambiano, un avviso in cima mostra le cifre di prima e quelle di ora.
3. Quando hai pagato l'F24, scrivi la data in «Versata il» e premi «Salva»: in [Liquidazione](url:iva:liquidazione) lo
   stato diventa «versata il …». Per toglierla, svuota la data e premi «Salva».
4. Per correggere un periodo chiuso premi «Riapri»: torna a ricalcolarsi dai registri e la data del versamento si
   toglie (la riscrivi quando lo richiudi). Si riapre a partire dall'ultimo: se il periodo dopo è chiuso, riapri prima
   quello.

### Detrarre solo una parte dell'IVA di una fattura ricevuta {permesso: iva.change_detraibilita}

1. Apri la fattura da [Fatture ricevute](url:sdi:passive_lista): deve essere «Da verificare» o «Registrata».
2. Nella sezione «IVA detraibile» scrivi la «Percentuale» (di partenza 100) e il motivo, per esempio «auto aziendale»,
   poi premi «Salva».
3. La fattura entra nella liquidazione del periodo in cui è registrata con quella percentuale; il resto finisce in «Non
   detraibile».

La pagina dà come esempi auto 40%, telefoni 50% e rappresentanza 0%: la percentuale giusta per i tuoi casi la decide il
commercialista. Se nell'anno ci sono periodi già chiusi, non cambiano finché non li riapri.

### Preparare la Comunicazione LIPE

1. Chiudi le liquidazioni del trimestre. Non è obbligatorio, ma finché un periodo è aperto i numeri possono cambiare e
   la pagina lo avvisa.
2. Apri [Comunicazione LIPE](url:iva:lipe), scegli anno e trimestre e premi «Mostra». Sotto il titolo c'è la data entro
   cui inviarla.
3. Leggi i riquadri in cima: quelli rossi fermano il file (per esempio la partita IVA dell'azienda non valida o il
   codice fiscale di chi firma che manca), quelli gialli sono avvisi.
4. Senza errori premi «Scarica il file»: un XML con la partita IVA, l'anno e il trimestre nel nome. Aprendo «Contenuto
   del file» lo vedi prima di scaricarlo.
5. Prima di inviarlo passalo nel software di controllo gratuito dell'Agenzia delle Entrate, o lascialo controllare allo
   studio. Si invia da Fisconline/Entratel o tramite l'intermediario: AdaBox non lo invia.

## Chiedilo ad Ada {app: ai}

Ada non legge le liquidazioni e la LIPE: i numeri del periodo guardali in [Liquidazione](url:iva:liquidazione). Ti
spiega però come si fa, da questa guida, e legge le fatture emesse e ricevute che puoi vedere.

> **Esempio.** «Come chiudo la liquidazione di marzo?» · «Che cosa serve per scaricare la LIPE?» · «Quali fatture
> ricevute sono ancora da verificare?» · «Come segno che l'IVA di una fattura è detraibile solo in parte?»

## Per chi amministra {permesso: core.change_parametro}

Dal menu con il tuo nome, «Impostazioni», scheda «IVA». Tutte, tranne il versamento minimo, valgono per l'azienda in cui
lavori:

- **Liquidazione IVA**: «Mensile» (di partenza) o «Trimestrale (con l'1% di interessi)». Decide quali periodi vedi e se
  ai primi tre trimestri si aggiungono gli interessi. Sceglila con il commercialista prima di cominciare: le
  liquidazioni fatte con l'altra periodicità non entrano nei conti della nuova.
- **Codice fiscale di chi firma la LIPE**: il legale rappresentante, obbligatorio per le società (16 caratteri).
- **Codice carica di chi firma**: di partenza 1, il rappresentante legale (dalla tabella dei codici carica
  dell'Agenzia).
- **Codice fiscale dell'intermediario che invia la LIPE**: lo studio che trasmette il file; vuoto se lo invia l'azienda.
- **Versamento minimo dell'IVA**: di partenza 100 €. Sotto questa cifra il debito passa al periodo dopo; quello di
  novembre e dicembre (o del terzo e del quarto trimestre) si versa comunque. Vale per tutte le aziende.

### I dati dell'azienda {permesso: core.change_azienda}

Partita IVA e codice fiscale della LIPE vengono dall'anagrafica dell'azienda: dalla [Dashboard](url:core:dashboard)
premi «Tutte le app», poi «Aziende». Se mancano o non sono validi, il file non si genera.
