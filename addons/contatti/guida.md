L'anagrafica della tua azienda: clienti, fornitori e le persone che ci lavorano, con recapiti, indirizzi e dati
fiscali. Le altre app, come Vendite e Fatturazione, prendono i contatti da qui.

## Le pagine

- [Contatti](url:contatti:contatti_lista): aziende e persone, clienti e fornitori. Nel campo di ricerca trovi un
  contatto anche per codice, email, partita IVA, codice fiscale o città. La vista «Kanban» divide aziende e persone e su
  ogni scheda dice se il contatto è cliente, fornitore o non attivo. Nella scheda di un contatto ci sono anagrafica,
  recapiti, dati fiscali e altri indirizzi, e nelle aziende le persone che ci lavorano; «Scheda contatto» la stampa
  in PDF. La sezione «Andamento» mostra la «Classe ABC» e il «Fatturato ultimi 12 mesi», ricalcolati ogni notte:
  si leggono, non si cambiano.
- [Categorie](url:contatti:categorie_lista): le etichette colorate con cui raggruppi i contatti, per esempio Prospect,
  Partner o Pubblica amministrazione. Le scegli nel campo «Categorie» del contatto e le usi come filtro nella lista.
- [Segmenti](url:contatti:segmenti_lista): liste di contatti fatte con regole salvate (per esempio i clienti di alcune
  province o di una categoria). Quelli attivi si ricalcolano da soli ogni notte; nella lista dei Contatti li usi con il
  filtro «Segmenti».

## Come si fa

### Aggiungere un cliente o un fornitore {permesso: contatti.add_contatto}

1. In [Contatti](url:contatti:contatti_lista) premi «Nuovo».
2. In «Anagrafica» scegli il «Tipo», «Azienda» o «Persona», e scrivi il «Nome»: la ragione sociale, oppure nome e
   cognome.
3. Spunta «Cliente», «Fornitore» o tutti e due. Se ti servono, scegli le «Categorie» e il «Responsabile».
4. Compila «Recapiti» e «Dati fiscali». Per un contatto estero scrivi in «Nazione» la sigla del paese (per esempio DE):
   la partita IVA si controlla per quel paese. Se la partita IVA o il codice fiscale non sono validi, o se un altro
   contatto ha già la stessa partita IVA, il campo te lo segnala.
5. Per un ente pubblico spunta «Pubblica Amministrazione» e scrivi in «Codice SDI» il codice univoco ufficio, di 6
   caratteri (lo trovi su IndicePA). Per le aziende il codice SDI ha 7 caratteri.
6. Premi «Salva». Il «Codice» del contatto (per esempio C00012) lo assegna AdaBox.

### Collegare le persone a un'azienda {permesso: contatti.add_contatto}

1. Apri la scheda dell'azienda.
2. Nella sezione «Persone» premi «Aggiungi persona»: il nuovo contatto è già di tipo «Persona», con l'azienda nel campo
   «Società».
3. Scrivi nome e cognome, il «Ruolo» e i recapiti, poi premi «Salva».
4. La persona compare nella sezione «Persone» dell'azienda, con ruolo, email e telefono.

> **Esempio.** Una persona è già in anagrafica? Apri la sua scheda, premi «Modifica» e scegli l'azienda nel campo
> «Società».

### Aggiungere un indirizzo di consegna {permesso: contatti.add_indirizzocontatto}

L'indirizzo in anagrafica resta la sede legale. Gli altri indirizzi si aggiungono dalla scheda del contatto.

1. Apri la scheda del contatto e, nella sezione «Altri indirizzi», premi «Aggiungi indirizzo».
2. Scegli il «Tipo»: «Consegna», «Fatturazione», «Sede operativa» o «Altro».
3. In «Descrizione» scrivi un nome che lo faccia riconoscere (per esempio Magazzino di Bari); in «Presso» il c/o, il
   reparto o la persona.
4. Compila «Indirizzo», «CAP», «Città», «Provincia» e «Nazione».
5. Spunta «Predefinito» se deve essere proposto per primo per quel tipo, poi premi «Salva».

L'indirizzo di consegna si sceglie su ordini e consegne e va sul DDT.

### Verificare la partita IVA nel VIES

1. Apri la scheda di un contatto con la partita IVA di un paese dell'Unione europea, Italia compresa: in alto c'è il
   pulsante «Verifica nel VIES».
2. Premi «Verifica nel VIES»: AdaBox chiede al VIES, il registro europeo degli operatori intracomunitari, se la partita
   IVA è attiva. Se non lo è, niente operazioni intracomunitarie senza IVA.
3. L'esito resta nella sezione «Dati fiscali»: «Valida nel VIES» e la data della «Verifica VIES».

Se il VIES non risponde, AdaBox te lo dice: riprova più tardi.

### Creare un segmento {permesso: contatti.add_segmento}

1. In [Segmenti](url:contatti:segmenti_lista) premi «Nuovo» e scrivi il «Nome» e, se vuoi, una «Descrizione».
2. In «Chi» scegli le regole: «Solo clienti» (già spuntato), «Solo fornitori», «Tipo», «Con responsabile», «Con una di
   queste categorie», «Province» (sigle separate da virgola, per esempio MI, MB, CO) e «Nazione». Entrano i contatti
   attivi che rispettano tutte le regole che compili.
3. In «Fatturato e acquisti» puoi usare «Classi ABC» (A è il primo 80% del fatturato degli ultimi 12 mesi, B arriva
   al 95%, C è il resto; per esempio A oppure AB), «Fatturato 12 mesi da (€)», «Fatturato 12 mesi fino a (€)», «Ha
   comprato negli ultimi (giorni)» e «Non compra da almeno (giorni)», che trova i clienti dormienti. Queste regole
   usano le fatture emesse nell'app Fatturazione: senza quell'app nessun contatto ha una classe ABC né un fatturato.
4. In «A mano», chi metti in «Aggiunti a mano» entra sempre, chi metti in «Esclusi a mano» resta sempre fuori.
5. Premi «Salva»: il segmento si calcola subito. Quanti contatti contiene lo vedi nella lista dei Segmenti, nella
   colonna «Contatti».
6. Nella scheda del segmento, «Vedi i contatti» apre la lista dei Contatti con solo quelli del segmento; «Ricalcola» lo
   aggiorna subito, senza aspettare la notte.

### Impostare il fido di un cliente {app: vendite} {permesso: vendite.view_ordinevendita} {permesso: contatti.change_contatto}

1. Apri la scheda del cliente e premi «Modifica».
2. Nella sezione «Fido» scrivi nel campo «Fido» quanto può avere aperto il cliente, IVA compresa. Se lo lasci vuoto, il
   fido non si controlla.
3. Spunta «Blocca oltre il fido» se, oltre il fido, gli ordini non si devono poter confermare. Senza la spunta la
   conferma avvisa, ma l'ordine parte.
4. Premi «Salva». Nella scheda, il riquadro «Fido» mostra il fido concesso, le scadenze aperte, gli ordini confermati da
   fatturare e quanto resta «Disponibile».

## Chiedilo ad Ada {app: ai}

Ada risponde con i contatti che puoi vedere tu: chiedile quanti sono, dove sono e chi ci lavora.

> **Esempio.** «Quanti clienti abbiamo in provincia di Bari?» · «Trova i contatti senza email» · «Chi lavora presso
> Rossi S.r.l.?» · «Quanti contatti ha il segmento Dormienti?» · «Quali clienti sono in classe A?»

## Per chi amministra {permesso: core.change_parametro}

### Il codice dei contatti {permesso: core.change_sequenza}

Dal menu con il tuo nome apri «Impostazioni», poi «Numerazioni». La riga «contatti.contatto» decide il codice dei nuovi
contatti: cambia «Formato» o «Prossimo» e premi «Salva»; la colonna «Prossimo numero» mostra il codice che verrà.

### Il ricalcolo di ogni notte {permesso: core.change_pianificazione}

In «Impostazioni», «Lavori pianificati», il lavoro «Classi ABC e segmenti» ricalcola ogni notte le classi ABC dei
clienti (con l'app Fatturazione) e i segmenti attivi. «Fallo adesso» lo lancia subito; «Spegni» lo ferma finché non
lo riaccendi.
