# Primo accesso alla Chat AI (pacchetto 2 della guida) — piano

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** chi entra per la prima volta arriva nella Chat AI e trova un benvenuto con esempi sui suoi dati, i «Primi
passi», «Le tue preferenze», i suggerimenti al momento giusto e un giro guidato della pagina; tutto saltabile.

**Architecture:** il kernel segna il primo login della persona e chiede ai moduli dove mandarla (hook); il modulo `ai`
tiene lo stato in un modello `PrimoAccesso` (uno per utente) e calcola benvenuto, esempi, primi passi e suggerimenti
dai dati (risposte completate, grafici salvati, aree, ricordi). Il giro è un file JavaScript con le tappe scritte in
Python e passate con `json_script`.

**Tech Stack:** Django (Python 3.12), HTMX dove c'è già, JavaScript senza librerie (come `chat.js`).

**Spec:** `docs/superpowers/specs/2026-11-30-guida-e-primo-accesso-design.md`, sezione 3 (A, suggerimenti, «Primi
passi», «Le tue preferenze», B) e i due link della guida Chat AI in 3·C.

## Global Constraints

- Il kernel non importa `ai`: il primo login passa da `core.registry.hooks`.
- Nessuno script né gestore in linea nei template (CSP): codice in `ai/static/ai/*.js`, dati con `json_script`;
  `addons/ai/tests/test_interfaccia_chat.py::test_nessun_gestore_o_script_in_linea` copre già tutti i template di `ai`.
- Tutto saltabile: niente finestre che non si chiudono. Mai mostrare a una persona un pulsante, un esempio o un passo
  che il suo ruolo, la licenza (`core.funzioni` / `ai.funzioni`: `grafici`, `aree_di_lavoro`, `memoria`, `pianificate`)
  o le app installate non le consentono.
- Chi ha già almeno una risposta completata in chat quando nasce la sua riga `PrimoAccesso` trova tutto chiuso.
- Arrivo in chat **solo al primo login in assoluto** (`last_login` vuoto prima del login), mai con un `next`.
- Bersagli da 44 px; il giro si usa da tastiera (Esc chiude, Tab resta nel riquadro, il fuoco torna dov'era).
- Versioni: kernel `1.18.0` → `1.19.0`; AI `1.72.0` → `1.73.0`; migrazione `ai.0047_primo_accesso`.
- Test: `PYTHONPATH=../prova /opt/adabox-hub/.venv/bin/pytest --ds=prova_guida --reuse-db -q -p no:cacheprovider <file>`
  dalla radice del worktree per i giri mirati (`--create-db` dopo la migrazione nuova); controllo finale senza
  `--reuse-db`. Ramo `feat/primo-accesso-chat` nel worktree `wt-guida`.

## Review Focus

1. **Persona con più aziende**: le preferenze diventano ricordi in ognuna; salvarle di nuovo sostituisce i ricordi del
   pannello senza toccare quelli scritti a mano. Test in Task 5.
2. **Istanza senza dati** (nuovo amministratore, istanza appena installata): il benvenuto propone domande sulle guide,
   mai esempi che tornano vuoti. Test in Task 3.
3. **Utente che c'era già** (ha usato la chat prima dell'aggiornamento): nessun benvenuto, nessun «Primi passi»,
   nessun suggerimento, nessun arrivo forzato in chat. Test in Task 2 e Task 1.
4. **Lettore** (solo `ai.view_conversazione` e `ai.add_conversazione`): niente passo dell'area, niente esempio della
   pianificata, niente «Salva in Analisi»; il giro salta la tappa delle aree. Test in Task 3, 4, 7.
5. **Login con `next`** (link da un'email) al primo accesso: si va al `next`, e dopo nessun arrivo in chat a sorpresa.
   Test in Task 1.

---

### Task 1: Il primo login (kernel)

**Files:**
- Create: `core/primo_accesso.py`
- Modify: `core/registry/hooks.py` (registro `_primo_accesso`, due funzioni sotto)
- Modify: `core/apps.py` (`ready()`: `primo_accesso.collega()`)
- Modify: `core/views.py` (`home`: prima della prima pagina, `primo_accesso.destinazione(request)`)
- Modify: `core/__init__.py` (`1.19.0`)
- Test: `core/tests/test_primo_accesso.py`

**Interfaces:**
- Produces:
  - `core.registry.hooks.pagina_primo_accesso(funzione: str, modulo: str) -> None` e
    `hooks.pagine_primo_accesso() -> list[str]` (dei moduli non spenti); `funzione(request) -> str | None`.
  - `core.primo_accesso.CHIAVE = "primo_accesso"` (chiave di sessione).
  - `core.primo_accesso.segna(sender, request, user, **kw)`: con `user.last_login is None` e senza `next` in
    `request.POST`/`request.GET`, `request.session[CHIAVE] = True`.
  - `core.primo_accesso.collega()`: collega `segna` a `user_logged_in` **prima** di `update_last_login` di Django
    (che va scollegato con `dispatch_uid="update_last_login"` e ricollegato dopo con lo stesso `dispatch_uid`).
  - `core.primo_accesso.destinazione(request) -> str | None`: toglie la chiave dalla sessione; se c'era, il primo
    indirizzo non vuoto degli hook.

- [ ] **Step 1: Test che falliscono**

```python
def test_il_primo_login_porta_alla_pagina_del_modulo(client, db, hook_prova): ...
    # utente nuovo (last_login None): POST al login senza next → GET "/" redirige a "/pagina-di-prova/"; un secondo GET "/" no
def test_dal_secondo_login_vale_la_prima_pagina(client, db, hook_prova): ...
    # utente con last_login già valorizzato: dopo il login "/" non va a "/pagina-di-prova/"
def test_con_next_si_va_al_next_e_poi_niente_sorprese(client, db, hook_prova): ...
    # primo login con next=/profilo/ → redirect a /profilo/; poi "/" non va a "/pagina-di-prova/"
def test_l_hook_di_un_modulo_spento_non_conta(client, db, hook_prova, monkeypatch): ...
def test_last_login_si_aggiorna_ancora(client, db): ...   # update_last_login resta collegato
```

`hook_prova` registra con `hooks.pagina_primo_accesso("core.tests.test_primo_accesso._pagina", "ai")` una funzione
che restituisce `"/pagina-di-prova/"`, e la toglie alla fine.

- [ ] **Step 2: Lanciali e verifica che falliscano.** Expected: FAIL (`ImportError` / nessun redirect).
- [ ] **Step 3: Implementa** con le firme sopra.
- [ ] **Step 4: Lanciali con `core/tests/test_home.py` e `core/tests/test_due_fattori.py`.** Expected: PASS.
- [ ] **Step 5: Commit** — `feat(kernel): il primo login può portare a una pagina di un modulo`

---

### Task 2: Lo stato del primo accesso (ai)

**Files:**
- Modify: `addons/ai/models.py` (modello `PrimoAccesso`)
- Create: `addons/ai/migrations/0047_primo_accesso.py` (con `makemigrations ai --name primo_accesso` e `ADDONS_FORCE`)
- Create: `addons/ai/primo_accesso.py`
- Modify: `addons/ai/apps.py` (`hooks.pagina_primo_accesso("ai.primo_accesso.pagina", "ai")`)
- Test: `addons/ai/tests/test_primo_accesso.py`

**Interfaces:**
- Produces:
  - `ai.models.PrimoAccesso`: `utente` (OneToOne, `related_name="primo_accesso_ai"`), `creato`, `benvenuto_chiuso`,
    `giro_visto`, `preferenze_fatte`, `primi_passi_finiti` (DateTime null), `primi_passi_nascosti` (bool),
    `suggerimenti_visti` (JSON lista di chiavi), `preferenze` (JSON: `{"occupazione", "risposte", "tu_lei",
    "ricordi": {"<azienda_id>": [id, …]}}`).
  - `ai.primo_accesso.SUGGERIMENTI = ("grafico", "fonti", "area")`.
  - `ai.primo_accesso.stato(utente) -> PrimoAccesso`: la riga, creata se manca; alla creazione, con una risposta
    completata in chat (`Turno` `compito="chat"`, `stato=COMPLETATO`), tutto chiuso: `benvenuto_chiuso=now`,
    `primi_passi_nascosti=True`, `suggerimenti_visti=list(SUGGERIMENTI)`.
  - `ai.primo_accesso.ha_risposte(utente) -> bool`.
  - `ai.primo_accesso.mostra_benvenuto(utente, s: PrimoAccesso) -> bool`: `False` se chiuso; con una risposta
    completata lo chiude (salva) e dà `False`.
  - `ai.primo_accesso.pagina(request) -> str | None`: `reverse("ai:chat")` se la persona vede l'app `ai` e ha
    `ai.add_conversazione`.

- [ ] **Step 1: Test che falliscono** — `test_un_utente_nuovo_ha_tutto_aperto`, `test_chi_ha_gia_usato_la_chat_trova_tutto_chiuso`,
  `test_il_benvenuto_si_chiude_alla_prima_risposta`, `test_al_primo_login_si_arriva_in_chat` (login vero: utente nuovo
  con i permessi della chat → `/` redirige a `/ai/chat/`), `test_chi_non_ha_la_chat_non_ci_arriva`.
- [ ] **Step 2: Lanciali e verifica che falliscano.**
- [ ] **Step 3: Implementa** modello, migrazione, servizio e registrazione.
- [ ] **Step 4: Lanciali** (`--create-db` la prima volta). Expected: PASS.
- [ ] **Step 5: Commit** — `feat(ai): lo stato del primo accesso`

---

### Task 3: Il benvenuto con gli esempi (A)

**Files:**
- Create: `addons/ai/benvenuto.py`
- Create: `addons/ai/templates/ai/_benvenuto.html`
- Modify: `addons/ai/templates/ai/chat.html` (nella chat vuota, al posto di `.ai-saluto` quando `benvenuto`)
- Modify: `addons/ai/pagine.py` (contesto `benvenuto`, `esempi_benvenuto`; vista `salta_benvenuto`)
- Modify: `addons/ai/urls.py` (`primo-accesso/salta/` → `ai:salta_benvenuto`, POST)
- Modify: `addons/ai/static/ai/chat.js` (`[data-sugg-invia]`, `[data-sugg-allega]`)
- Modify: `addons/ai/static/ai/chat.css`
- Test: `addons/ai/tests/test_primo_accesso.py`

**Interfaces:**
- Consumes: `stato`, `mostra_benvenuto` (Task 2).
- Produces:
  - `ai.benvenuto.Esempio` — dataclass `capacita: str` (`"grafico" | "numero" | "pianificata" | "documento" | "guida"`),
    `domanda: str`, `sotto: str`, `icona: str` (id dello sprite), `allega: bool = False`.
  - `ai.benvenuto.esempi(request) -> list[Esempio]` — al massimo quattro, uno per capacità, in quest'ordine: grafico,
    numero, pianificata (solo con `ai.add_pianificata` e la funzione `pianificate`), documento (allega). Le domande di
    grafico e numero vengono dalla prima app visibile della tabella `ESEMPI` **in cui la persona vede almeno un
    record** (`core.dashboard.queryset(request, modello).exists()`); senza nessuna, al loro posto due domande sulle
    guide: «Che cosa sai fare con i dati di AdaBox?» e «Come inserisco il primo cliente?».
  - `ESEMPI` (app, modello, grafico, numero, pianificata), in quest'ordine:
    - `fatturazione`, `fatturazione.Fattura`, «Fammi un grafico del fatturato per mese di quest'anno», «Quanto abbiamo
      fatturato quest'anno?», «Ogni lunedì alle 8 mandami le fatture scadute non pagate»;
    - `vendite`, `vendite.OrdineVendita`, «Fammi un grafico dei preventivi per stato», «Quanti preventivi abbiamo
      inviato questo mese?», «Ogni lunedì alle 8 mandami i preventivi in scadenza»;
    - `crm`, `crm.Opportunita`, «Fammi un grafico delle opportunità per fase», «Qual è il valore della pipeline?»,
      «Ogni lunedì alle 8 mandami le opportunità che chiudono questa settimana»;
    - `helpdesk`, `helpdesk.Ticket`, «Fammi un grafico dei ticket aperti per team», «Quali ticket hanno lo SLA
      scaduto?», «Ogni mattina alle 8 mandami i ticket urgenti»;
    - `todo`, `todo.Attivita`, «Fammi un grafico delle attività aperte per tag», «Quali attività sono scadute?»,
      «Ogni mattina alle 8 mandami le attività in scadenza»;
    - `contatti`, `contatti.Contatto`, «Fammi un grafico dei contatti per categoria», «Quanti clienti abbiamo?»,
      «Ogni lunedì alle 8 mandami i clienti che non sento da un mese».
    Senza app adatta per la pianificata: «Ogni lunedì alle 8 mandami il riepilogo della settimana».
  - Il benvenuto (bozza A): «Primo accesso», «Salta, faccio da solo» (POST, chiude il benvenuto), «Ciao <nome>, sono
    Ada.», «Rispondo alle tue domande con i dati della tua azienda: solo quelli che puoi vedere tu. Scegli un esempio e
    guarda che cosa succede.», gli esempi come pulsanti (`data-sugg-invia` mette la domanda nel campo e invia;
    `data-sugg-allega` la mette e apre la scelta del file), «Fammi fare un giro della pagina» (`data-giro-avvia`, Task 7).

- [ ] **Step 1: Test che falliscono** — `test_il_benvenuto_c_e_per_chi_entra_la_prima_volta`, `test_dopo_salta_il_benvenuto_non_torna`,
  `test_gli_esempi_vengono_dalle_app_con_dati` (superutente con una fattura → la domanda del fatturato),
  `test_senza_dati_gli_esempi_sono_domande_sulla_guida`, `test_il_lettore_non_ha_l_esempio_della_pianificata`.
- [ ] **Step 2: Lanciali e verifica che falliscano.**
- [ ] **Step 3: Implementa.**
- [ ] **Step 4: Lanciali con `addons/ai/tests/test_interfaccia_chat.py`.** Expected: PASS.
- [ ] **Step 5: Commit** — `feat(ai): il benvenuto con gli esempi`

---

### Task 4: «Primi passi»

**Files:**
- Modify: `addons/ai/primo_accesso.py` (`Passo`, `primi_passi`)
- Modify: `addons/ai/pagine.py` (contesto; `PANNELLI_SINISTRA` con `("primi-passi", "Primi passi", "icon-check")` se la
  lista è visibile; viste `nascondi_primi_passi`, `mostra_primi_passi`)
- Modify: `addons/ai/urls.py` (`primo-accesso/primi-passi/nascondi/`, `primo-accesso/primi-passi/mostra/`, POST)
- Create: `addons/ai/templates/ai/_primi_passi.html`
- Modify: `addons/ai/templates/ai/chat.html` (la sezione del pannello, il contatore sull'icona, `data-apri-primi-passi`)
- Modify: `addons/ai/static/ai/chat.js` (alla prima visita, su schermo largo, si apre «Primi passi» invece della
  cronologia; `[data-focus-campo]`)
- Test: `addons/ai/tests/test_primo_accesso.py`

**Interfaces:**
- Produces:
  - `ai.primo_accesso.Passo` — dataclass `chiave`, `titolo`, `fatto: bool`, `url: str`, `azione: str = ""`
    (`"campo"` per mettere il fuoco sul campo).
  - `ai.primo_accesso.primi_passi(request, s) -> list[Passo]`:
    1. `domanda` «Fai la prima domanda» — `ha_risposte`; azione `campo`;
    2. `stella` «Salva un grafico con la stella» (funzione `grafici`) — un `Artifact` della persona con `salvato=True`;
       url `/guida/ai/#salvare-un-grafico`;
    3. `dashboard` «Metti un grafico in dashboard» (app `grafici` visibile e `grafici.add_grafico`) — un
       `grafici.Grafico` della persona; url `/guida/ai/#metterlo-in-dashboard`;
    4. `area` «Crea la tua area di lavoro» (funzione `aree_di_lavoro` e `ai.add_progettochat`) — un `ProgettoChat`
       della persona con `personale=False`; url `reverse("ai:progetti_nuovo")`;
    5. `preferenze` «Le tue preferenze» (con la funzione `memoria`; senza: «Le tue impostazioni») — `preferenze_fatte`
       o (con `memoria`) un `MemoriaUtente` della persona; url `reverse("ai:preferenze")` (Task 5).
  - `ai.primo_accesso.lista_visibile(s, passi) -> bool`: no se nascosta; con tutto fatto, la prima volta segna
    `primi_passi_finiti` e mostra «Hai finito i primi passi», dalla volta dopo no.
  - con `?primi_passi=1` la sezione si vede anche nascosta, con «Rimetti nella barra» (POST `mostra`).

- [ ] **Step 1: Test che falliscono** — `test_i_primi_passi_si_spuntano_dai_dati`, `test_il_lettore_ha_solo_i_passi_che_puo_fare`,
  `test_nascondi_toglie_la_lista`, `test_finiti_si_vedono_una_volta`, `test_chi_c_era_gia_non_li_vede`,
  `test_la_lista_si_puo_riavere_dalla_guida` (`?primi_passi=1` e POST `mostra`).
- [ ] **Step 2–4:** come sopra. **Step 5: Commit** — `feat(ai): i primi passi`

---

### Task 5: «Le tue preferenze»

**Files:**
- Create: `addons/ai/preferenze.py` (form e salvataggio)
- Create: `addons/ai/templates/ai/preferenze.html` (pagina con «Torna alla chat»)
- Modify: `addons/ai/pagine.py`, `addons/ai/urls.py` (`preferenze/` → `ai:preferenze`, GET e POST con `post_con_accesso` come le altre)
- Test: `addons/ai/tests/test_primo_accesso.py`

**Interfaces:**
- Produces:
  - `ai.preferenze.TESTI = {"brevi": "Voglio risposte brevi e dirette.", "spiegate": "Voglio risposte con qualche
    spiegazione.", "dettagliate": "Voglio risposte dettagliate.", "tu": "Dammi del tu.", "lei": "Dammi del lei."}`;
    l'occupazione diventa «Mi occupo di: <testo>.» (testo al massimo 150 caratteri).
  - `ai.preferenze.salva(utente, s, occupazione: str, risposte: str, tu_lei: str) -> None`: per ogni azienda di
    `core.azienda.consentite(utente)` cancella i ricordi con id in `s.preferenze["ricordi"][str(azienda.pk)]`, poi crea
    i ricordi nuovi (vuoti saltati; un ricordo uguale già presente non si crea e non si registra); registra gli id
    creati, le risposte date e `preferenze_fatte`.
  - la pagina: «Di cosa ti occupi?», «Come vuoi le risposte?», «Ti do del tu o del lei?» (solo con la funzione
    `memoria` e `ai.add_memoriautente`), poi i collegamenti al profilo: azienda predefinita (se più aziende),
    «Quando apri l'app», verifica in due passaggi. Senza `memoria`: solo i collegamenti e «Fatto».

- [ ] **Step 1: Test che falliscono** — `test_le_preferenze_diventano_ricordi_in_ogni_azienda`,
  `test_salvare_di_nuovo_sostituisce_i_ricordi_del_pannello`, `test_i_ricordi_scritti_a_mano_restano`,
  `test_senza_memoria_solo_i_collegamenti`, `test_la_pagina_riapre_con_le_risposte_date`.
- [ ] **Step 2–4.** **Step 5: Commit** — `feat(ai): le tue preferenze`

---

### Task 6: I suggerimenti al momento giusto

**Files:**
- Modify: `addons/ai/primo_accesso.py` (`suggerimento(request, messaggio) -> dict | None`)
- Modify: `addons/ai/templatetags/ai.py` (`{% suggerimento_primo_accesso m %}`, inclusione di `ai/_suggerimento.html`)
- Create: `addons/ai/templates/ai/_suggerimento.html`
- Modify: `addons/ai/templates/ai/_messaggi.html` (dopo `_provenienza.html`)
- Modify: `addons/ai/pagine.py`, `addons/ai/urls.py` (`primo-accesso/suggerimento/<chiave>/` → `ai:suggerimento_visto`, POST, risposta vuota; `hx-swap="delete"`)
- Test: `addons/ai/tests/test_primo_accesso.py`

**Interfaces:**
- Produces: `suggerimento(request, m)`: solo sull'ultimo messaggio dell'assistente della conversazione e per chiavi non
  in `suggerimenti_visti`; al massimo uno per messaggio, in quest'ordine:
  - `grafico` — il messaggio ha un grafico o una tabella (funzione `grafici`): «Ti servirà ancora? Salvalo con la stella
    qui sopra: lo ritrovi nei Preferiti, con i dati del giorno.» e, con Grafici e `grafici.add_grafico`, «Per vederlo
    appena entri, mettilo in dashboard con «Salva in Analisi».»;
  - `fonti` — la provenienza ha delle fonti: «Premi «fonti lette» per vedere da quali dati viene ogni numero.»;
  - `area` — la persona ha almeno 3 chat fuori da un'area non personale (funzione `aree_di_lavoro` e
    `ai.add_progettochat`): «Lavori spesso su questo argomento? Raccogli le chat in un'area di lavoro, con le sue
    istruzioni e i suoi file.» con il link a `ai:progetti_nuovo`.

- [ ] **Step 1: Test che falliscono** — `test_sotto_il_primo_grafico_il_suggerimento_della_stella`, `test_ho_capito_non_lo_fa_tornare`,
  `test_solo_sull_ultima_risposta`, `test_chi_c_era_gia_non_vede_suggerimenti`.
- [ ] **Step 2–4.** **Step 5: Commit** — `feat(ai): i suggerimenti al momento giusto`

---

### Task 7: Il giro guidato (B)

**Files:**
- Create: `addons/ai/giro.py`
- Create: `addons/ai/static/ai/giro.js`, `addons/ai/static/ai/giro.css`
- Create: `addons/ai/templates/ai/_giro_esempio.html` (risposta d'esempio in un `<template id="ai-giro-esempio">`)
- Modify: `addons/ai/templates/ai/chat.html` (carica `giro.js`/`giro.css`, `json_script` delle tappe, `data-giro` con `?giro=1`)
- Modify: `addons/ai/pagine.py`, `addons/ai/urls.py` (`primo-accesso/giro/` → `ai:giro_visto`, POST)
- Test: `addons/ai/tests/test_primo_accesso.py`; prova del JavaScript con jsdom (`/opt/adabox-pii/extension/node_modules/jsdom`), non nella CI

**Interfaces:**
- Produces:
  - `ai.giro.passi(request, con_aree: bool) -> list[dict]` — `{"chiave", "selettore", "titolo", "testo", "voci":
    [{"icona", "nome", "testo"}], "esempio": bool, "pannello": str}`; sei tappe: `campo` (`.ai-composer textarea`),
    `pulsanti` (`.ai-composer-barra`; voci: Allega, Web (solo se `ricerca_disponibile`), Una sola app, Modello (solo con
    `piu_modelli`), Detta (solo se `dettatura`)), `fonti` (nella risposta d'esempio), `grafici` (azioni del grafico
    d'esempio; voce «Salva in Analisi» solo con Grafici), `preferiti` (`[data-pannello="preferite"]`, pannello
    `preferite`), `aree` (`[data-pannello="progetti"]`, solo con `con_aree`). Testi come la bozza B.
  - `giro.js`: parte con un clic su `[data-giro-avvia]` o se la chat ha `data-giro`; inserisce la risposta d'esempio
    (marcata «Esempio», nomi «Cliente A»…) solo per le tappe con `esempio` e la toglie alla fine; illumina l'elemento;
    riquadro con «Indietro», «Avanti»/«Fine», «Salta il giro», contatore «N di M»; Esc chiude, Tab resta nel riquadro,
    il fuoco torna dov'era; elemento invisibile (telefono) → riquadro al centro senza evidenziare; alla fine
    «Fai la prima domanda», «Crea un'area di lavoro» (se c'è il link), «Rifai il giro»; POST a `ai:giro_visto` con il
    token CSRF quando finisce o si salta.

- [ ] **Step 1: Test che falliscono** — `test_le_tappe_seguono_la_persona` (lettore senza aree: 5 tappe, nessuna voce
  «Salva in Analisi»), `test_con_giro_1_la_chat_parte_con_il_giro`, `test_il_giro_visto_si_registra`.
- [ ] **Step 2–4**, più la prova con jsdom: si apre, «Avanti» passa alle tappe, Esc chiude, la risposta d'esempio sparisce
  alla fine, la tappa senza elemento va al centro.
- [ ] **Step 5: Commit** — `feat(ai): il giro guidato della chat`

---

### Task 8: I link della guida Chat AI

**Files:**
- Modify: `core/guida/formato.py` (i link `url:` accettano una query: `url:ai:chat?giro=1`; `riferimenti` dà il solo nome)
- Modify: `addons/ai/guida.md` (sezione «Il giro guidato e i primi passi» con «Rifai il giro guidato» →
  `url:ai:chat?giro=1` e «Mostra di nuovo i primi passi» → `url:ai:chat?primi_passi=1`)
- Modify: `docs/guida-moduli.md` (una riga sulla query)
- Test: `core/tests/test_guida.py`, `core/tests/test_guida_valide.py`

- [ ] **Step 1: Test che fallisce** — `test_un_link_al_menu_puo_avere_una_query` (`[Giro](url:vendite:ordini_lista?giro=1)` →
  `href="/vendite/ordini/?giro=1"`; `riferimenti(...)["url"] == ["vendite:ordini_lista"]`).
- [ ] **Step 2–4.** **Step 5: Commit** — `docs(ai): giro guidato e primi passi nella guida`

---

### Task 9: Verifica finale e PR

- [ ] Versione AI `1.73.0`; test su database nuovo di `core/tests`, `theme/tests`, `addons/ai/tests`; revisione
  dell'intero ramo con un revisore nuovo; correzioni con test; PR «feat(kernel, ai): il primo accesso alla Chat AI»
  con «Dopo l'unione: ff, `modulo aggiorna --tutti` (migrazione `ai.0047`), `collectstatic`, ricarica di gunicorn».
