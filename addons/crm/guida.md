Il CRM segue le opportunità commerciali dal primo contatto al contratto. Le porti avanti nelle fasi della pipeline, le
segni vinte o perse e vedi quanto stai per vincere, mese per mese e rispetto agli obiettivi.

## Le pagine

- [Pipeline](url:crm:opportunita_kanban): le opportunità come schede, una colonna per fase. In cima a ogni colonna c'è il
  valore totale e quello ponderato (valore per probabilità). Ogni scheda mostra cliente, valore, probabilità, priorità e
  quando si chiude («Si chiude oggi», «Scaduta il…»). Le perse restano nella loro colonna ma non contano nei totali. La
  colonna della fase di vittoria parte ripiegata: premi la freccia accanto al nome per aprirla.
- [Opportunità](url:crm:opportunita_lista): l'elenco di tutte le opportunità, con cliente, fase, valore atteso,
  probabilità, punteggio, commerciale e chiusura prevista. Filtri per stato, fase, commerciale, etichette, priorità e
  chiusura prevista. In alto passi alle altre viste: Kanban, Calendario (per chiusura prevista), Grafico e Pivot.
- [Grafico](url:crm:opportunita_grafico): il valore atteso o il numero delle opportunità, a barre, a torta o a linee,
  per fase, commerciale, stato o mese di chiusura prevista.
- [Obiettivi e risultati](url:crm:risultati): le opportunità chiuse in un periodo (se non scegli le date,
  dall'inizio del trimestre a oggi): valore vinto, vinte e perse, tasso di vittoria e durata media. Per persona e per
  team vedi l'obiettivo e quanto è stato raggiunto; in fondo, i motivi di perdita.
- [Previsione](url:crm:previsione): i prossimi sei mesi. Per ogni mese, il già vinto più la pipeline aperta ponderata
  con la chiusura prevista in quel mese. Le opportunità aperte senza data o già scadute contano nel mese in corso.
- [Obiettivi](url:crm:obiettivi_lista): quanto vincere in un periodo, per una persona o per un team.
- [Team di vendita](url:crm:team_lista): i team, con responsabile e membri.
- [Fasi](url:crm:fasi_lista): le fasi della pipeline, con ordine, probabilità e colore.
- [Etichette](url:crm:etichette_lista): le etichette da mettere sulle opportunità, ognuna con il suo colore.
- [Motivi di perdita](url:crm:motivi_lista): i motivi tra cui scegliere quando un'opportunità è persa.
- [Moduli del sito](url:crm:moduli_lista): i moduli «contattaci» da mettere sul sito dell'azienda. Chi li compila
  diventa un'opportunità.

Nella scheda di un'opportunità aperta, «Punteggio» stima da 0 a 100 quanto è probabile vincerla, imparando dalle
trattative chiuse dell'azienda, e mostra i fattori che pesano di più. Si aggiorna da solo ogni sei ore, o subito con
«Ricalcola il punteggio». Servono almeno 10 trattative chiuse.

## Come si fa

### Aggiungere un'opportunità {permesso: crm.add_opportunita}

1. In Pipeline o in Opportunità premi «Nuovo».
2. Scrivi il «Titolo». Se il cliente è già in anagrafica, sceglilo in «Contatto». Se è un lead nuovo, compila la sezione
   «Lead»: «Nome del contatto», «Email» e «Telefono».
3. Indica «Valore atteso (€)», «Chiusura prevista» e «Commerciale»; se vuoi, anche «Priorità» ed «Etichette». La «Fase»
   parte dalla prima della pipeline.
4. Premi «Salva».
5. Quando il lead diventa un cliente, nella scheda premi «Crea contatto»: lo trovi tra i
   [Contatti](url:contatti:contatti_lista), con nome, email e telefono, collegato all'opportunità.

### Portare un'opportunità alla fase successiva {permesso: crm.change_opportunita}

1. Apri [Pipeline](url:crm:opportunita_kanban): ogni colonna è una fase.
2. Trascina la scheda nella colonna della nuova fase. Se l'azienda lo prevede, la «Probabilità (%)» diventa quella della
   fase.
3. Compare l'avviso «Spostata in…»: premi «Aggiungi una nota», scrivi perché l'hai spostata e premi «Salva la nota». La
   nota resta anche nei messaggi della scheda.
4. Dal telefono le schede non si trascinano: apri l'opportunità, premi «Modifica», cambia la «Fase» e premi «Salva».

### Segnare un'opportunità vinta o persa {permesso: crm.change_opportunita}

1. Apri la scheda dell'opportunità: nella Pipeline premi il titolo.
2. In alto premi «Vinta» o «Persa».
3. «Vinta» la porta nella fase di vittoria, con la probabilità al 100%: è come trascinarla in quella colonna della
   Pipeline. «Persa» mette la probabilità a 0. Tutte e due la chiudono con la data di oggi.
4. Se l'hai persa, premi «Modifica», scegli il «Motivo di perdita» nella sezione «Altro» (per esempio «Prezzo troppo
   alto» o «Scelto un concorrente») e premi «Salva».

> **Esempio.** Hai segnato vinta o persa l'opportunità sbagliata? Premi «Riapri»: torna aperta e perde il motivo di
> perdita. Se era vinta, torna nell'ultima fase della pipeline che non è di vittoria.

### Assegnare le opportunità {permesso: crm.change_opportunita}

1. Apri [Opportunità](url:crm:opportunita_lista) e spunta le righe che ti interessano.
2. Sopra la tabella, accanto a «Sulle righe selezionate:», premi «Assegna a me» oppure «Riassegna nel team (a chi ha
   meno lavoro)».
3. «Riassegna nel team» prende solo le opportunità aperte e le dà, una alla volta, al membro del team che ne ha meno
   aperte. Il team è quello di cui sei responsabile; se non lo sei, quello di cui fai parte; se non sei in nessun team,
   il primo team attivo.

### Fissare un obiettivo di vendita {permesso: crm.add_obiettivovendita}

1. Apri [Obiettivi](url:crm:obiettivi_lista) e premi «Nuovo».
2. Scegli la «Persona» oppure il «Team»: uno dei due, non tutti e due.
3. Indica «Dal» e «Al», il «Valore da vincere (€)» e, se vuoi, le «Opportunità da vincere».
4. Premi «Salva».
5. In [Obiettivi e risultati](url:crm:risultati) vedi l'obiettivo e la percentuale «Raggiunto». Se il periodo che
   guardi copre solo una parte dell'obiettivo, l'obiettivo conta in proporzione ai giorni in comune.

### Correggere la previsione di un mese {permesso: crm.change_rettificaprevisione}

1. Apri [Previsione](url:crm:previsione). Per un solo commerciale, sceglilo al posto di «Tutta l'azienda» e premi
   «Mostra».
2. Nella riga del mese, colonna «Rettifica», scrivi l'importo in euro e il motivo, poi premi «Salva».
3. La colonna «Previsione» mostra il tuo importo con la scritta «rettificata» e il motivo.
4. Per tornare alla previsione calcolata, svuota l'importo e premi «Salva».

## Chiedilo ad Ada {app: ai}

Ada risponde con i dati delle opportunità che puoi vedere: fase, stato, valore atteso, probabilità, commerciale,
chiusura prevista, motivo di perdita.

> **Esempio.** «Qual è il valore della pipeline per fase?» · «Quali opportunità chiudono questo mese?» · «Quali
> opportunità aperte hanno la chiusura prevista già passata?» · «Per quali motivi abbiamo perso le opportunità?»

## Per chi amministra {permesso: crm.change_fasecrm}

### Le fasi

In [Fasi](url:crm:fasi_lista) decidi le colonne della Pipeline. All'inizio sono «Nuova», «Qualificata», «Proposta»,
«Negoziazione» e «Vinta». Ogni fase ha:

- «Ordine»: la posizione nella Pipeline, dal numero più piccolo;
- «Probabilità (%)»: quella che prende un'opportunità quando entra nella fase;
- «Fase di vittoria»: un'opportunità che entra in questa fase è vinta, al 100%; il pulsante «Vinta» porta qui;
- «Colore»: il colore della colonna.

### Etichette e motivi di perdita {permesso: crm.change_motivoperdita}

In [Etichette](url:crm:etichette_lista) e [Motivi di perdita](url:crm:motivi_lista) aggiungi, rinomini o togli le voci
che i commerciali scelgono nelle opportunità: per le etichette anche il colore. Premi «Nuovo», scrivi il «Nome» e
premi «Salva».

### La probabilità dalla fase {permesso: core.change_parametro}

Nelle impostazioni del CRM (la voce «Impostazioni» in fondo al menu dell'app) c'è «Probabilità dalla fase». Accesa,
cambiando fase la probabilità prende quella della fase. Spenta, resta quella scritta nella scheda. La fase di vittoria
porta sempre al 100%.

### I team di vendita {permesso: crm.change_teamvendita}

In [Team di vendita](url:crm:team_lista) ogni team ha «Nome», «Responsabile», «Membri» e «Attivo». Un'opportunità nuova
con il commerciale prende da sola il team del commerciale. I team attivi servono anche a «Riassegna nel team» e alla
parte «Per team» di Obiettivi e risultati.

### Un modulo «contattaci» sul sito {permesso: crm.change_moduloweb}

1. Apri [Moduli del sito](url:crm:moduli_lista) e premi «Nuovo».
2. Nella sezione «Modulo» scrivi il «Nome» e, in «Siti ammessi», gli indirizzi del sito, uno per riga (per esempio
   https://www.miosito.it). Finché è vuoto, il modulo è spento. Scegli se «Chiede il telefono» e «Chiede l'azienda».
3. In «Chi lo riceve» scegli il «Commerciale» e, se vuoi, un'«Etichetta».
4. In «Testi» scrivi il «Messaggio di ringraziamento» e il link all'«Informativa privacy», che compare sotto il modulo.
5. Premi «Salva». Nella scheda, «Da incollare nel sito» contiene le righe da mettere nella pagina del sito: passale a
   chi lo cura.

Ogni richiesta diventa un'opportunità, con l'etichetta scelta e con l'origine «Modulo del sito:» seguita dal nome del
modulo. Se l'email è già in anagrafica, si collega a quel contatto. Il commerciale riceve l'opportunità e un'attività
per ricontattare.
