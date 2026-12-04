// Chat dell'assistente: pannelli laterali dalle icone, composer (Invio invia), suggerimenti,
// scelta dell'app a cui limitare la chat, scorrimento in fondo dopo ogni risposta.
(function () {
  const chat = document.querySelector('[data-ai-chat]');
  if (!chat) return;
  const scorri = chat.querySelector('#ai-scorri');
  const messaggi = chat.querySelector('#ai-messaggi');
  const form = chat.querySelector('.ai-composer');
  const input = form.querySelector('.ai-input');
  const invia = form.querySelector('.ai-invia');
  const fermaComposer = form.querySelector('[data-ferma-composer]');

  const campoFile = form.querySelector('[data-file]');
  const inFondo = () => { scorri.scrollTop = scorri.scrollHeight; };

  // --- pannelli: un'icona apre il suo contenuto; di nuovo (o Esc, o la X) lo richiude. Il pannello aperto di
  //     ogni lato si ricorda; la prima volta, su schermi larghi, la cronologia è aperta ---
  const LARGO = window.matchMedia('(min-width: 1200px)');
  const ricorda = (lato, chiave) => {
    try { localStorage.setItem(`ai-pannello-${lato}`, chiave); } catch (e) { /* archivio non disponibile */ }
  };
  const ricordato = (lato) => {
    try { return localStorage.getItem(`ai-pannello-${lato}`); } catch (e) { return null; }
  };
  const chiudi = (lato, salva = true) => {
    const pannello = chat.querySelector(`#ai-pannello-${lato}`);
    if (!pannello) return;
    pannello.hidden = true;
    pannello.querySelectorAll('section').forEach((s) => { s.hidden = true; });
    chat.querySelectorAll(`[data-lato="${lato}"]`).forEach((b) => b.setAttribute('aria-expanded', 'false'));
    if (salva) ricorda(lato, '');
  };
  const apri = (lato, chiave, salva = true) => {
    const bottone = chat.querySelector(`[data-lato="${lato}"][data-pannello="${chiave}"]`);
    const sezione = chat.querySelector(`#ai-pannello-${lato} [data-contenuto="${chiave}"]`);
    if (!bottone || !sezione) return;
    chiudi(lato, false);
    chat.querySelector(`#ai-pannello-${lato}`).hidden = false;
    sezione.hidden = false;
    bottone.setAttribute('aria-expanded', 'true');
    if (salva) ricorda(lato, chiave);
  };
  chat.querySelectorAll('[data-pannello]').forEach((bottone) => {
    bottone.addEventListener('click', () => {
      const lato = bottone.dataset.lato;
      if (bottone.getAttribute('aria-expanded') === 'true') chiudi(lato); else apri(lato, bottone.dataset.pannello);
    });
  });
  chat.querySelectorAll('[data-chiudi]').forEach((x) => x.addEventListener('click', () => {
    chiudi(x.closest('.ai-pannello').id.replace('ai-pannello-', ''));
  }));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') chiudi('sinistra');
  });
  if (chat.getAttribute('data-apri-primi-passi') === 'forza') apri('sinistra', 'primi-passi');   // chiesta dalla guida
  else if (LARGO.matches) {                       // su schermi stretti i pannelli coprono la chat: chiusi
    const sinistra = ricordato('sinistra');
    // dentro un progetto (sua pagina o sua chat) si vede la sua cartella, se il pannello di sinistra è aperto
    if (chat.hasAttribute('data-in-progetto') && sinistra !== '') apri('sinistra', 'progetti', false);
    else if (sinistra === null) apri('sinistra', chat.hasAttribute('data-apri-primi-passi') ? 'primi-passi' : 'storico');
    else if (sinistra) apri('sinistra', sinistra);
  }

  // --- composer: cresce con il testo; Invio invia, Maiusc+Invio va a capo ---
  const aggiorna = () => {
    input.style.height = 'auto';
    input.style.height = `${Math.min(input.scrollHeight, 260)}px`;
    invia.disabled = (!input.value.trim() && !(campoFile && campoFile.files.length)) || !!messaggi.querySelector('[data-flusso]');
    statoFerma();
  };
  // mentre Ada risponde, al posto di Invia c'è Ferma (stesso punto, stessa misura)
  function statoFerma() {
    if (!fermaComposer) return;
    const inCorso = !!messaggi.querySelector('[data-flusso]');
    invia.hidden = inCorso;
    fermaComposer.hidden = !inCorso;
    if (!inCorso) fermaComposer.disabled = false;
  }
  if (fermaComposer) fermaComposer.addEventListener('click', () => {
    const bolla = messaggi.querySelector('[data-flusso]');
    if (!bolla) return;
    fermaComposer.disabled = true;
    fetch(bolla.dataset.stop, { method: 'POST', headers: { 'X-CSRFToken': csrf } });
  });
  input.addEventListener('input', aggiorna);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
      // sul telefono Invio va a capo, come in ogni app di messaggi: si invia con il bottone
      if (window.matchMedia && window.matchMedia('(pointer: coarse) and (hover: none) and (max-width: 820px)').matches) return;
      e.preventDefault();
      // tenuto premuto, o premuto di nuovo mentre il messaggio parte: una richiesta sola (prima nella chat nuova
      // nascevano due chat uguali, con due risposte pagate)
      if (e.repeat || invia.disabled) return;
      if (input.value.trim() || (campoFile && campoFile.files.length)) form.requestSubmit();
    }
  });

  // --- bozza: ciò che si sta scrivendo resta, per conversazione, se l'invio porta all'accesso (sessione scaduta) o
  // la pagina si ricarica; si toglie quando il messaggio è partito ---
  const chiaveBozza = `ai-bozza-${form.getAttribute('action') || ''}`;
  try {
    const bozza = sessionStorage.getItem(chiaveBozza);
    if (bozza && !input.value) { input.value = bozza; aggiorna(); }
  } catch (err) { /* senza storage niente bozza */ }
  input.addEventListener('input', () => { try { sessionStorage.setItem(chiaveBozza, input.value); } catch (err) { /* idem */ } });
  form.addEventListener('htmx:afterRequest', (e) => {
    // partito: 200 con il messaggio, o la chat nuova aperta (204 verso la conversazione). Un rifiuto (204 con un
    // avviso) o la pagina di accesso (sessione scaduta) tengono la bozza
    const xhr = e.detail.xhr;
    const verso = (xhr && xhr.getResponseHeader('HX-Redirect')) || '';
    if (xhr && (xhr.status === 200 || (xhr.status === 204 && verso.includes('/ai/chat/')))) {
      try { sessionStorage.removeItem(chiaveBozza); } catch (err) { /* idem */ }
    }
  });

  // --- suggerimenti dell'area: un clic mette il testo completo nella casella (si vede solo il titolo); quelli con
  //     «Invia subito» lo mandano. La zona si ricarica dopo ogni modifica (ai-suggerimenti-cambiati) ---
  const listaSugg = () => chat.querySelector('[data-suggerimenti]');
  const collegaSuggerimenti = () => {
    const lista = listaSugg();
    if (!lista) return;
    lista.querySelectorAll('[data-sugg]').forEach((b) => b.addEventListener('click', () => {
      input.value = 'testo' in b.dataset ? b.dataset.testo : b.textContent.trim();
      aggiorna();
      if ('invia' in b.dataset) form.requestSubmit(); else input.focus();
    }));
  };
  collegaSuggerimenti();

  chat.querySelectorAll('[data-focus-campo]').forEach((a) => a.addEventListener('click', (e) => {
    e.preventDefault();
    input.focus();
  }));

  // --- esempi del benvenuto (primo accesso): un clic manda la domanda; quello del documento la scrive e apre la scelta
  //     del file, perché senza il file la domanda non ha senso ---
  chat.querySelectorAll('[data-sugg-invia], [data-sugg-allega]').forEach((b) => b.addEventListener('click', () => {
    input.value = b.dataset.testo || '';
    aggiorna();
    if ('suggAllega' in b.dataset) { if (campoFile) campoFile.click(); input.focus(); } else form.requestSubmit();
  }));

  // --- app a cui limitare la chat: dalle icone sotto il campo (chat nuova) o dal bottone «App» nel campo (sempre).
  //     Una sola alla volta, mostrata dal chip; in una chat già avviata vale dal messaggio successivo ---
  // i suggerimenti per ogni app stanno nel JSON della zona, riletto ogni volta: la zona può essere stata ricaricata
  const datiSuggerimenti = () => {
    const dati = document.getElementById('ai-suggerimenti-app');
    try { return dati ? JSON.parse(dati.textContent) : {}; } catch (err) { return {}; }
  };
  const SVG = 'http://www.w3.org/2000/svg';
  const bottoneSugg = (v) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = v.tipo === 'usato' ? 'ai-sugg ai-sugg-usato' : 'ai-sugg';
    b.dataset.sugg = '';
    b.dataset.testo = v.testo;
    if (v.invia) b.dataset.invia = '';
    if (v.testo !== v.titolo) b.title = v.testo.length > 300 ? `${v.testo.slice(0, 299)}…` : v.testo;
    if (v.tipo === 'usato') {                         // le domande che fai spesso: il segno dell'orologio
      const icona = document.createElementNS(SVG, 'svg');
      icona.setAttribute('aria-hidden', 'true');
      const uso = document.createElementNS(SVG, 'use');
      uso.setAttribute('href', '#ai-storico');
      icona.appendChild(uso);
      b.appendChild(icona);
    }
    b.append(v.titolo);
    return b;
  };
  const campoAmbito = form.querySelector('[data-ambito]');
  const chip = form.querySelector('[data-chip-ambito]');
  const mostraSuggerimenti = (slug) => {
    const lista = listaSugg();
    if (!lista) return;
    const dati = datiSuggerimenti();
    const voci = dati[slug] || dati[''] || [];
    lista.replaceChildren(...voci.map((v) => {
      const li = document.createElement('li');
      li.appendChild(bottoneSugg(v));
      return li;
    }));
    lista.hidden = !voci.length;
    collegaSuggerimenti();
  };
  // dopo una modifica nella finestra la zona torna dal server: si ridisegna per l'app scelta
  document.body.addEventListener('htmx:afterSwap', (e) => {
    if (e.detail.target && e.detail.target.id === 'ai-suggerimenti-zona') mostraSuggerimenti(campoAmbito ? campoAmbito.value : '');
  });
  // finestra «Modifica suggerimenti»: il contenuto arriva con HTMX in #ai-sugg-corpo e la apre; nei form il primo campo
  // prende il fuoco. Si chiude con Chiudi, la X, Esc o un clic fuori
  const dialogoSugg = document.getElementById('ai-sugg-dialogo');
  if (dialogoSugg) {
    document.body.addEventListener('htmx:afterSwap', (e) => {
      if (!e.detail.target || e.detail.target.id !== 'ai-sugg-corpo') return;
      if (!dialogoSugg.open) dialogoSugg.showModal();
      const campo = dialogoSugg.querySelector('[data-sugg-form] input:not([type=hidden]):not([type=checkbox]), [data-sugg-form] textarea');
      if (campo) campo.focus();
    });
    // fuori si chiude solo con un clic che comincia e finisce sullo sfondo: una selezione partita nel testo e finita
    // fuori non deve far perdere quello che si sta scrivendo
    let giuSulloSfondo = false;
    dialogoSugg.addEventListener('mousedown', (e) => { giuSulloSfondo = e.target === dialogoSugg; });
    dialogoSugg.addEventListener('click', (e) => {
      if ((e.target === dialogoSugg && giuSulloSfondo) || e.target.closest('[data-chiudi-sugg]')) dialogoSugg.close();
    });
  }
  const scegli = (slug, focus = true) => {
    campoAmbito.value = slug;
    chat.querySelectorAll('[data-ambito-app]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.ambitoApp === slug)));
    const fonte = slug && chat.querySelector(`[data-ambito-app="${slug}"][data-nome]`);
    if (chip) {
      chip.hidden = !fonte;
      if (fonte) {
        chip.querySelector('[data-chip-nome]').textContent = fonte.dataset.nome;
        const img = chip.querySelector('img');
        img.hidden = !fonte.dataset.icona;
        if (fonte.dataset.icona) img.src = fonte.dataset.icona;
      }
    }
    mostraSuggerimenti(slug);
    if (focus) input.focus();
  };
  // icone sotto il campo: un clic sceglie, un altro clic sulla stessa toglie la scelta
  chat.querySelectorAll('.ai-ambito[data-ambito-app]').forEach((b) => b.addEventListener('click', () => {
    scegli(b.getAttribute('aria-pressed') === 'true' ? '' : b.dataset.ambitoApp);
  }));
  const togli = form.querySelector('[data-togli-ambito]');
  if (togli) togli.addEventListener('click', () => scegli(''));

  // bottone «App» nel campo: apre la scheda con le app; si chiude scegliendo, con Esc o cliccando fuori
  const apriApp = form.querySelector('[data-apri-app]');
  const scheda = form.querySelector('#ai-scheda-app');
  const chiudiScheda = () => {
    if (!scheda || scheda.hidden) return;
    scheda.hidden = true;
    apriApp.setAttribute('aria-expanded', 'false');
    chat.classList.remove('con-scheda');
  };
  // larga come il menu della testata: si apre sotto il campo (chat nuova) o sopra (conversazione), dentro lo schermo
  const posiziona = () => {
    const campo = form.getBoundingClientRect();
    const larghezza = Math.min(1040, window.innerWidth - 32);
    const sinistra = Math.max(16, Math.min(campo.left + campo.width / 2 - larghezza / 2, window.innerWidth - larghezza - 16));
    Object.assign(scheda.style, { width: `${larghezza}px`, left: `${sinistra}px` });
    const testata = document.querySelector('.ui-header');
    const cima = testata ? testata.getBoundingClientRect().bottom : 0;      // mai sotto la testata della pagina
    const sotto = window.innerHeight - campo.bottom > campo.top - cima;
    scheda.style.top = sotto ? `${campo.bottom + 10}px` : 'auto';
    scheda.style.bottom = sotto ? 'auto' : `${window.innerHeight - campo.top + 10}px`;
    scheda.style.maxHeight = `${(sotto ? window.innerHeight - campo.bottom : campo.top - cima) - 26}px`;
  };
  if (apriApp && scheda) {
    apriApp.addEventListener('click', (e) => {
      e.stopPropagation();
      const aperta = !scheda.hidden;
      if (aperta) { chiudiScheda(); return; }
      posiziona();
      scheda.hidden = false;
      chat.classList.add('con-scheda');
      apriApp.setAttribute('aria-expanded', 'true');
      (scheda.querySelector('[aria-pressed="true"]') || scheda.querySelector('button')).focus();
    });
    window.addEventListener('resize', () => { if (!scheda.hidden) posiziona(); });
    scheda.querySelectorAll('[data-ambito-app]').forEach((b) => b.addEventListener('click', () => {
      scegli(b.dataset.ambitoApp);
      chiudiScheda();
    }));
    document.addEventListener('click', (e) => { if (!scheda.contains(e.target)) chiudiScheda(); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !scheda.hidden) { chiudiScheda(); apriApp.focus(); }
    });
  }

  // le icone sotto il campo si nascondono con un clic sul titolo (scelta ricordata)
  const interruttore = chat.querySelector('[data-interruttore-ambiti]');
  if (interruttore) {
    const griglia = chat.querySelector('#ai-ambiti-griglia');
    const imposta = (visibili) => {
      griglia.hidden = !visibili;
      interruttore.setAttribute('aria-expanded', String(visibili));
      document.documentElement.toggleAttribute('data-ai-ambiti-nascosti', !visibili);   // vedi ai/chat_avvio.js
    };
    let nascoste = false;
    try { nascoste = localStorage.getItem('ai-ambiti-nascosti') === '1'; } catch (e) { /* archivio non disponibile */ }
    imposta(!nascoste);
    interruttore.addEventListener('click', () => {
      const visibili = griglia.hidden;
      imposta(visibili);
      try { localStorage.setItem('ai-ambiti-nascosti', visibili ? '0' : '1'); } catch (e) { /* idem */ }
    });
  }
  if (campoAmbito.value) scegli(campoAmbito.value, false);

  // --- allegati: il «+» apre la scelta, i nomi restano nel campo finché non si invia ---
  const listaFile = form.querySelector('[data-allegati]');
  const avviso = chat.querySelector('[data-errore]');
  const mostraErrore = (testo) => { avviso.textContent = testo; avviso.hidden = !testo; };
  function mostraFile() {
    listaFile.replaceChildren(...[...campoFile.files].map((f, i) => {
      const li = document.createElement('li');
      const chipFile = document.createElement('span');
      chipFile.className = 'ai-chip';
      chipFile.textContent = f.name;
      const x = document.createElement('button');
      x.type = 'button'; x.className = 'ai-chip-x'; x.textContent = '×'; x.setAttribute('aria-label', `Togli ${f.name}`);
      x.addEventListener('click', () => {
        const dt = new DataTransfer();
        [...campoFile.files].forEach((g, j) => { if (j !== i) dt.items.add(g); });
        campoFile.files = dt.files;
        mostraFile();
        aggiorna();
      });
      chipFile.appendChild(x);
      li.appendChild(chipFile);
      return li;
    }));
    listaFile.hidden = !campoFile.files.length;
    aggiornaConferma();
  }
  // immagini verso un modello cloud: l'azienda lascia decidere all'utente, immagine per immagine
  const boxConferma = form.querySelector('[data-conferma-box]');
  const campoConferma = form.querySelector('[data-conferma-campo]');
  const conImmagini = () => [...campoFile.files].some((f) => f.type.startsWith('image/'));
  const daConfermare = () => Boolean(boxConferma) && conImmagini() && campoConferma.value !== '1';
  function aggiornaConferma() {
    if (!boxConferma) return;
    if (!conImmagini()) campoConferma.value = '';
    const fatta = campoConferma.value === '1';
    boxConferma.hidden = !conImmagini();
    boxConferma.classList.toggle('is-confermata', fatta);
    boxConferma.querySelector('[data-conferma-domanda]').hidden = fatta;
    boxConferma.querySelector('[data-conferma-fatta]').hidden = !fatta;
    boxConferma.querySelector('[data-conferma-bottoni]').hidden = fatta;
  }
  if (boxConferma) {
    boxConferma.querySelector('[data-conferma-si]').addEventListener('click', () => { campoConferma.value = '1'; aggiornaConferma(); aggiorna(); input.focus(); });
    boxConferma.querySelector('[data-conferma-togli]').addEventListener('click', () => {
      const dt = new DataTransfer();
      [...campoFile.files].forEach((f) => { if (!f.type.startsWith('image/')) dt.items.add(f); });
      campoFile.files = dt.files;
      mostraFile();
      aggiorna();
      input.focus();
    });
    // senza conferma non si invia: si mostra di nuovo il riquadro
    const ferma = (e) => {
      if (!daConfermare()) return;
      e.preventDefault();
      boxConferma.classList.remove('is-richiamo'); void boxConferma.offsetWidth; boxConferma.classList.add('is-richiamo');
      boxConferma.querySelector('[data-conferma-si]').focus();
    };
    form.addEventListener('submit', ferma, true);
    document.body.addEventListener('htmx:beforeRequest', (e) => { if (e.detail.elt === form) ferma(e); });
  }
  form.querySelector('[data-allega]').addEventListener('click', () => campoFile.click());
  // file scelti di nuovo: la conferma delle immagini vale per quelle viste, si chiede ancora
  campoFile.addEventListener('change', () => { mostraErrore(''); if (campoConferma) campoConferma.value = ''; mostraFile(); aggiorna(); });
  document.body.addEventListener('ai-errore', (e) => { mostraErrore(e.detail.value); aggiorna(); });

  // --- azioni sui messaggi: copia (anche senza HTTPS, dove il browser non dà gli appunti), modifica, rigenera ---
  const copia = (testo, bottone) => {
    const originale = bottone.dataset.etichetta || bottone.textContent;
    bottone.dataset.etichetta = originale;
    const avvisa = (scritta) => { bottone.textContent = scritta; setTimeout(() => { bottone.textContent = originale; }, 1200); };
    const ripiego = () => {                       // senza HTTPS, o se il browser nega gli appunti
      const area = document.createElement('textarea');
      area.value = testo; area.style.position = 'fixed'; area.style.opacity = '0';
      document.body.appendChild(area); area.select();
      let riuscito = false;
      try { riuscito = document.execCommand('copy'); } catch (err) { /* non permesso */ }
      area.remove();
      avvisa(riuscito ? 'Copiato' : 'Non copiato');
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(testo).then(() => avvisa('Copiato'), ripiego);
    else ripiego();
  };
  function decoraCodice(radice) {
    radice.querySelectorAll('pre').forEach((pre) => {
      if (pre.querySelector('[data-copia-codice]')) return;
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'ai-copia-codice'; b.dataset.copiaCodice = ''; b.textContent = 'Copia';
      b.addEventListener('click', () => copia(pre.querySelector('code').innerText, b));
      pre.appendChild(b);
    });
  }
  function decora() {
    decoraCodice(messaggi);
    if (window.adaboxGrafici) window.adaboxGrafici.tutti(messaggi);     // i grafici arrivati con la risposta
    const risposte = messaggi.querySelectorAll('.ai-msg-assistente:not(.is-in-corso)');
    messaggi.querySelectorAll('[data-solo-ultima]').forEach((f) => { f.hidden = true; });
    const ultima = risposte[risposte.length - 1];
    const dopo = ultima && !messaggi.querySelector('[data-flusso]') && ultima.querySelector('[data-solo-ultima]');
    if (dopo) dopo.hidden = false;
  }
  // --- fonti: il clic su una citazione apre accanto alla chat il testo citato, evidenziato. Ctrl/Cmd o il tasto
  //     centrale aprono il link come sempre; se il link non è una fonte del turno (404) si va alla pagina ---
  const pannelloFonte = chat.querySelector('#ai-fonte');
  const chiudiFonte = () => {
    if (!pannelloFonte) return;
    pannelloFonte.hidden = true;
    pannelloFonte.innerHTML = '';
    messaggi.querySelectorAll('a.is-citata').forEach((a) => a.classList.remove('is-citata'));
  };
  const apriFonte = async (articolo, link) => {
    const href = link.getAttribute('href');
    const indirizzo = pannelloFonte.dataset.urlFonte.replace(/0\/$/, `${articolo.dataset.messaggio}/`);
    let risposta;
    // se la fonte non si apre nel pannello: il link del testo va in una scheda nuova, come senza pannello (la chat
    // resta dov'è); quello della scheda delle fonti nella stessa finestra, come prima
    const altrove = () => { if (link.target === '_blank') window.open(href, '_blank', 'noopener'); else window.location.href = href; };
    try {
      risposta = await fetch(`${indirizzo}?url=${encodeURIComponent(href)}`, { headers: { 'X-Requested-With': 'fetch' } });
    } catch (err) { altrove(); return; }
    if (!risposta.ok) { altrove(); return; }
    pannelloFonte.innerHTML = await risposta.text();
    pannelloFonte.hidden = false;
    messaggi.querySelectorAll('a.is-citata').forEach((a) => a.classList.remove('is-citata'));
    link.classList.add('is-citata');
    const primo = pannelloFonte.querySelector('mark') || pannelloFonte.querySelector('[data-aperta]');
    if (primo) primo.scrollIntoView({ block: 'center' });
  };
  if (pannelloFonte) {
    pannelloFonte.addEventListener('click', (e) => { if (e.target.closest('[data-chiudi-fonte]')) chiudiFonte(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !pannelloFonte.hidden) chiudiFonte(); });
  }
  // Un link del testo è una citazione se punta a una delle fonti elencate sotto la risposta (stesso indirizzo, o lo
  // stesso record con un'altra pagina o sezione): si apre nel pannello accanto, come dalla scheda delle fonti. Gli
  // altri link del testo restano com'erano, in una scheda nuova. (Prima il controllo era sul target, e il testo ha
  // sempre target="_blank": le citazioni non aprivano mai il pannello.)
  const senzaCoda = (indirizzo) => indirizzo.split('#')[0].split('?')[0];
  const eUnaFonte = (articolo, link) => {
    const href = link.getAttribute('href');
    return [...articolo.querySelectorAll('.ai-pv-card a[href^="/"]')].some((a) => {
      const fonte = a.getAttribute('href');
      return fonte === href || senzaCoda(fonte) === senzaCoda(href);
    });
  };
  messaggi.addEventListener('click', (e) => {
    const link = e.target.closest('.ai-msg-testo a[href^="/"], .ai-pv-card a[href^="/"]');
    const conLink = link && link.closest('[data-messaggio]');
    if (!pannelloFonte || !conLink || e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return;
    const nelTesto = !!link.closest('.ai-msg-testo');
    if (nelTesto ? !eUnaFonte(conLink, link) : link.target === '_blank') return;
    e.preventDefault();
    apriFonte(conLink, link);
  });
  messaggi.addEventListener('click', (e) => {
    const articolo = e.target.closest('[data-messaggio]');
    if (!articolo) return;
    const bottone = e.target.closest('[data-copia]');
    if (bottone) copia(articolo.querySelector('.ai-msg-testo').innerText, bottone);
    const moduloModifica = articolo.querySelector('[data-modifica]');
    if (e.target.closest('[data-apri-modifica]')) { moduloModifica.hidden = false; moduloModifica.querySelector('textarea').focus(); }
    if (e.target.closest('[data-annulla-modifica]')) moduloModifica.hidden = true;
  });
  const apriRinomina = chat.querySelector('[data-apri-rinomina]');
  if (apriRinomina) apriRinomina.addEventListener('click', () => {
    const modulo = chat.querySelector('[data-rinomina]');
    modulo.hidden = false;
    chat.querySelector('[data-titolo]').hidden = true;
    modulo.querySelector('input[name="titolo"]').select();
  });

  // --- risposta in diretta: la bolla "in corso" segue il turno con Server-Sent Events ---
  const csrf = form.querySelector('input[name="csrfmiddlewaretoken"]').value;
  const NOMI = {
    leggi_immagine: "leggo l'immagine sul server", scrivi_documento: 'scrivo il documento', leggi_documento_chat: 'leggo il documento', modifica_documento: 'modifico il documento',
    data_e_ora: 'controllo data e ora', app_disponibili: 'guardo le app disponibili',
    elenco_viste: 'guardo dove sono i dati', descrivi_vista: 'leggo la struttura dei dati',
    cerca_record: 'cerco i record', leggi_record: 'leggo il record', aggrega_record: 'calcolo i totali',
    crea_record: 'preparo il nuovo record', modifica_record: 'preparo la modifica',
    elimina_record: "preparo l'eliminazione", esegui_bottone: "preparo l'operazione",
    esegui_azione: "preparo l'operazione", pianifica_attivita: "preparo l'attività",
    grafico: 'disegno il grafico', tabella: 'preparo la tabella',
    crea_pianificata: "preparo l'attività pianificata", elenco_pianificate: 'guardo le attività pianificate',
    cerca_conoscenza: 'cerco nei documenti e nelle note', leggi_documento: 'leggo il documento',
    leggi_foglio: 'leggo il foglio', leggi_allegato: "leggo l'allegato", cerca_web: 'cerco sul web', leggi_pagina: 'leggo la pagina', ricorda: 'preparo il ricordo', previsione: 'calcolo la previsione', classifica: 'valuto il testo',
    elenco_esperti: 'guardo quali esperti ci sono', chiedi_esperto: "chiedo all'esperto", riassunto: 'riassumo la conversazione',
  };
  const segui = (bolla) => {
    if (!bolla || bolla.dataset.seguita) return;
    bolla.dataset.seguita = '1';
    invia.disabled = true;
    statoFerma();
    const coda = bolla.querySelector('[data-coda]');
    const reso = bolla.querySelector('[data-reso]');
    const avanzamento = bolla.querySelector('[data-avanzamento]');
    const sorgente = new EventSource(bolla.dataset.flusso);
    // flusso caduto per sempre (es. 502 dal proxy): la risposta è comunque nel database, si ricarica la pagina
    sorgente.addEventListener('error', () => {
      if (sorgente.readyState === EventSource.CLOSED) setTimeout(() => window.location.reload(), 3000);
    });
    sorgente.addEventListener('testo', (e) => {
      const vicinoAlFondo = scorri.scrollHeight - scorri.scrollTop - scorri.clientHeight < 120;
      coda.textContent += JSON.parse(e.data).delta;
      if (vicinoAlFondo) inFondo();
    });
    // il testo formattato arriva già pronto e sicuro dal server: nel browser non si interpreta Markdown
    sorgente.addEventListener('html', (e) => {
      const vicinoAlFondo = scorri.scrollHeight - scorri.scrollTop - scorri.clientHeight < 120;
      reso.innerHTML = JSON.parse(e.data).html;
      coda.textContent = '';
      decoraCodice(reso);
      if (vicinoAlFondo) inFondo();
    });
    sorgente.addEventListener('avanzamento', (e) => {
      const voci = JSON.parse(e.data);
      const ultima = voci[voci.length - 1];
      if (!ultima) return;
      const nomi = ultima.strumento ? [ultima.strumento] : (ultima.fatti || []).map((f) => f.strumento);
      avanzamento.textContent = ultima.strumento
        ? `${NOMI[ultima.strumento] || `uso «${ultima.strumento}»`}…`
        : `fatto: ${nomi.map((n) => NOMI[n] || n).join(', ')}`;
    });
    sorgente.addEventListener('fine', (e) => {
      sorgente.close();
      document.dispatchEvent(new CustomEvent('ai:risposta-finita'));
      const dati = JSON.parse(e.data);
      // in fondo solo se chi legge era già in fondo, e il cursore nel campo solo se non sta scrivendo altrove: prima a
      // fine risposta la pagina tornava giù e il cursore saltava nel campo anche mentre si leggeva o si scriveva altro
      const eraInFondo = scorri.scrollHeight - scorri.scrollTop - scorri.clientHeight < 120;
      if (dati.html) bolla.outerHTML = dati.html; else bolla.remove();
      if (window.htmx) window.htmx.process(messaggi);
      decora();
      aggiorna();
      if (eraInFondo) inFondo();
      const attivo = document.activeElement;
      if (!attivo || attivo === document.body || attivo === input) input.focus();
    });
  };
  const seguiInCorso = () => messaggi.querySelectorAll('[data-flusso]').forEach(segui);

  // --- dopo l'invio (HTMX): campo vuoto, conversazione in fondo, risposta in diretta ---
  document.body.addEventListener('htmx:afterSwap', (e) => {
    if (e.detail.target !== messaggi) return;
    input.value = '';
    if (campoConferma) campoConferma.value = '';
    if (campoFile) { campoFile.value = ''; mostraFile(); }
    form.querySelectorAll('[data-menu-icona][data-reimposta]').forEach((m) => m.scegli && m.scegli(''));
    decora();
    aggiorna();
    inFondo();
    seguiInCorso();
  });
  document.body.addEventListener('htmx:beforeRequest', (e) => {
    // non se l'invio è stato fermato (immagine da confermare): senza richiesta non arriva afterRequest a riaccenderlo
    if (e.detail.elt === form && !e.defaultPrevented) invia.disabled = true;
  });
  document.body.addEventListener('htmx:afterRequest', (e) => {
    if (e.detail.elt === form && !messaggi.querySelector('[data-flusso]')) { aggiorna(); input.focus(); }
  });

  // --- menu a icona (ricerca sul web, modello): l'icona mostra la scelta, il menu le opzioni ---
  document.querySelectorAll('[data-menu-icona]').forEach((menu) => {
    const bottone = menu.querySelector('[data-apri-menu]');
    const tendina = menu.querySelector('[role=menu]');
    const valore = menu.querySelector('[data-valore]');
    const opzioni = [...tendina.querySelectorAll('[data-opzione]')];
    const chiudi = () => { tendina.hidden = true; bottone.setAttribute('aria-expanded', 'false'); };
    menu.scegli = (v) => {
      const scelta = opzioni.find((o) => o.dataset.opzione === v) || opzioni[0];
      valore.value = scelta.dataset.opzione;
      opzioni.forEach((o) => o.setAttribute('aria-checked', String(o === scelta)));
      bottone.querySelector('use').setAttribute('href', `#${scelta.dataset.icona}`);
      bottone.dataset.tip = scelta.dataset.etichetta;
      bottone.setAttribute('aria-label', scelta.dataset.etichetta);
      bottone.classList.toggle('is-attivo', scelta.dataset.opzione !== '');
    };
    menu.scegli(valore.value);
    bottone.addEventListener('click', (e) => {
      e.stopPropagation();
      const aperta = !tendina.hidden;
      document.querySelectorAll('[data-menu-icona] [role=menu]').forEach((t) => { t.hidden = true; });
      if (aperta) { chiudi(); return; }
      tendina.hidden = false;
      bottone.setAttribute('aria-expanded', 'true');
      (opzioni.find((o) => o.getAttribute('aria-checked') === 'true') || opzioni[0]).focus();
    });
    opzioni.forEach((o) => o.addEventListener('click', () => { menu.scegli(o.dataset.opzione); chiudi(); bottone.focus(); }));
    tendina.addEventListener('keydown', (e) => {
      const i = opzioni.indexOf(document.activeElement);
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        opzioni[(i + (e.key === 'ArrowDown' ? 1 : opzioni.length - 1)) % opzioni.length].focus();
      }
    });
    document.addEventListener('click', (e) => { if (!menu.contains(e.target)) chiudi(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !tendina.hidden) { chiudi(); bottone.focus(); } });
  });

  // --- colonna di sinistra: le sottocartelle di un progetto si caricano quando lo si apre ---
  const caricaAlbero = (dettagli) => {
    const contenitore = dettagli.querySelector('[data-albero-contenuto]');
    if (!contenitore || contenitore.dataset.caricato || !window.htmx) return;
    contenitore.dataset.caricato = '1';
    window.htmx.ajax('GET', dettagli.dataset.albero, { target: contenitore, swap: 'innerHTML' });
  };
  document.querySelectorAll('details[data-albero]').forEach((dettagli) => {
    dettagli.addEventListener('toggle', () => { if (dettagli.open) caricaAlbero(dettagli); });
    if (dettagli.open) caricaAlbero(dettagli);
  });
  const ricaricaAlbero = (dentro) => {
    const dettagli = dentro.closest('details[data-albero]');
    const contenitore = dettagli && dettagli.querySelector('[data-albero-contenuto]');
    if (!contenitore) return;
    const aperti = [...contenitore.querySelectorAll('.ai-albero-gruppo[open]')].map((g) => g.dataset.gruppo);
    delete contenitore.dataset.caricato;
    caricaAlbero(dettagli);
    contenitore.addEventListener('htmx:afterSettle', () => {           // le sottocartelle aperte restano aperte
      aperti.forEach((g) => { const d = contenitore.querySelector(`.ai-albero-gruppo[data-gruppo="${g}"]`); if (d) d.open = true; });
    }, { once: true });
  };
  // eliminare dall'albero: chiede conferma; se è la chat o il documento aperti si torna alla pagina del progetto
  document.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-elimina]');
    if (!b) return;
    e.preventDefault();
    if (!window.confirm(b.dataset.conferma)) return;
    b.disabled = true;
    const r = await fetch(b.dataset.elimina, { method: 'POST', headers: { 'X-CSRFToken': csrf }, redirect: 'manual' });
    const dettagli = b.closest('details[data-albero]');
    const apertoQui = b.hasAttribute('data-corrente') || (b.dataset.elimina.includes('/elimina/documento/') && document.querySelector('[data-tela]')
      && b.closest('li').querySelector('a').href.endsWith(`?documento=${document.querySelector('[data-tela]').dataset.documento}`));
    if (apertoQui && dettagli) { window.location.href = dettagli.querySelector('summary a').href; return; }
    if (!r.ok && r.type !== 'opaqueredirect') { b.disabled = false; window.alert('Non è stato possibile eliminarlo.'); return; }
    ricaricaAlbero(b);
  });
  // caricare file o una cartella intera dall'albero (sottocartella File)
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-carica-albero]');
    if (!b) return;
    e.preventDefault(); e.stopPropagation();                        // non apre né chiude la sottocartella
    b.closest('.ai-albero-gruppo').querySelector(`[data-albero-caricamento] input[data-tipo="${b.dataset.caricaAlbero}"]`).click();
  });
  document.addEventListener('change', async (e) => {
    const campo = e.target.closest('[data-albero-caricamento] input[type=file]');
    if (!campo || !campo.files.length) return;
    const gruppo = campo.closest('.ai-albero-gruppo');
    const stato = gruppo.querySelector('[data-albero-stato]');
    const dati = new FormData();
    [...campo.files].forEach((f) => { dati.append('file', f); dati.append('percorso', f.webkitRelativePath || ''); });
    stato.hidden = false; stato.textContent = `Carico ${campo.files.length} file…`;
    try {
      const r = await fetch(campo.form.getAttribute('action'), { method: 'POST', body: dati, headers: { 'X-CSRFToken': csrf } });
      const j = await r.json();
      if (!r.ok && !j.caricati) throw new Error(j.errore || (j.errori || []).join(' ') || 'Caricamento non riuscito.');
      if (j.errori && j.errori.length) window.alert(j.errori.join('\n'));
      ricaricaAlbero(gruppo);
    } catch (err) { stato.textContent = err.message; }
  });
  // dopo una risposta (chat nuova, documento, grafico) l'albero aperto si aggiorna
  document.addEventListener('ai:risposta-finita', () => setTimeout(() => {
    document.querySelectorAll('details[data-albero][open] [data-albero-contenuto]').forEach((c) => ricaricaAlbero(c));
  }, 400));

  // --- colonna di sinistra: Preferiti e Aree di lavoro si filtrano nella pagina (le voci ci sono già tutte), per
  //     parole senza accenti né maiuscole, come la pagina Applicazioni. I gruppi senza risultati spariscono, quelli con
  //     risultati si aprono e ne dicono il numero; a campo vuoto tutto torna com'era, anche i gruppi chiusi ---
  const piano = (t) => (t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  document.querySelectorAll('[data-filtra]').forEach((sezione) => {
    const campo = sezione.querySelector('[data-filtra-campo]');
    if (!campo) return;
    const vuoto = sezione.querySelector('[data-filtra-vuoto]');
    const gruppi = [...sezione.querySelectorAll('[data-filtra-gruppo]')];
    let aperti = null;                                  // i gruppi aperti prima di cercare, per rimetterli com'erano
    const filtra = () => {
      const parole = piano(campo.value).split(/\s+/).filter(Boolean);
      const cerco = parole.length > 0;
      if (cerco && !aperti) aperti = gruppi.map((g) => g.open);
      let trovate = 0;
      sezione.querySelectorAll('[data-cerca]').forEach((voce) => {
        const testo = piano(voce.dataset.cerca);
        voce.hidden = cerco && !parole.every((parola) => testo.includes(parola));
        if (!voce.hidden) trovate += 1;
      });
      sezione.querySelectorAll('[data-filtra-nascondi]').forEach((riga) => { riga.hidden = cerco; });
      gruppi.forEach((gruppo, i) => {
        const qui = gruppo.querySelectorAll('[data-cerca]:not([hidden])').length;
        const conta = gruppo.querySelector(':scope > summary .ai-conta');
        if (conta) {
          if (conta.dataset.totale === undefined) conta.dataset.totale = conta.textContent;
          conta.textContent = cerco ? qui : conta.dataset.totale;
        }
        gruppo.hidden = cerco && qui === 0;
        if (cerco && qui) gruppo.open = true;
        else if (!cerco && aperti) gruppo.open = aperti[i];
      });
      if (!cerco) aperti = null;
      if (vuoto) vuoto.hidden = !cerco || trovate > 0;
    };
    campo.addEventListener('input', filtra);
    campo.addEventListener('search', filtra);
  });

  // --- «Salva nei Documenti»: documenti scritti con Ada, grafici e tabelle nell'archivio, nella cartella scelta ---
  const salvaDoc = document.getElementById('ai-salva-doc');
  const mostraSalva = () => {
    if (salvaDoc) document.querySelectorAll('[data-salva-documenti][hidden]').forEach((b) => { b.hidden = false; });
  };
  if (salvaDoc) {
    const esito = salvaDoc.querySelector('[data-salva-esito]');
    const conferma = salvaDoc.querySelector('[data-salva-conferma]');
    document.addEventListener('click', (e) => {
      const b = e.target.closest('[data-salva-documenti]');
      if (!b) return;
      salvaDoc.dataset.url = b.dataset.salvaDocumenti;
      salvaDoc.querySelector('[data-salva-cosa]').textContent = `Salva ${b.dataset.cosa}.`;
      esito.hidden = true; esito.replaceChildren(); conferma.hidden = false; conferma.disabled = false;
      salvaDoc.querySelector('[data-salva-chiudi]').textContent = 'Annulla';
      salvaDoc.showModal();
    });
    conferma.addEventListener('click', async () => {
      conferma.disabled = true;
      const dati = new FormData();
      dati.append('cartella', salvaDoc.querySelector('[data-salva-cartella]').value);
      try {
        const r = await fetch(salvaDoc.dataset.url, { method: 'POST', body: dati, headers: { 'X-CSRFToken': csrf } });
        const j = await r.json();
        if (!r.ok) throw new Error(j.errore || 'Salvataggio non riuscito.');
        const link = document.createElement('a');
        link.href = j.url; link.className = 'ui-link'; link.textContent = 'Apri nei Documenti';
        esito.replaceChildren(document.createTextNode(`${j.messaggio} `), link);
        conferma.hidden = true;
        salvaDoc.querySelector('[data-salva-chiudi]').textContent = 'Chiudi';
      } catch (err) {
        esito.textContent = err.message; conferma.disabled = false;
      }
      esito.hidden = false;
    });
  }
  document.body.addEventListener('htmx:afterSettle', mostraSalva);
  document.addEventListener('ai:risposta-finita', () => setTimeout(mostraSalva, 80));
  mostraSalva();

  // --- documento accanto alla chat: leggi o modifica, niente modifiche perse ---
  const tela = () => document.querySelector('[data-tela]');
  let modificato = false;
  const modo = (quale) => {
    const t = tela();
    if (!t) return;
    t.querySelectorAll('[data-modo]').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.modo === quale)));
    t.querySelector('[data-letto]').hidden = quale !== 'leggi';
    t.querySelector('[data-scrittura]').hidden = quale !== 'modifica';
    if (quale === 'modifica') t.querySelector('textarea[name=testo]').focus();
  };
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-tela] [data-modo]');
    if (b) modo(b.dataset.modo);
  });
  document.addEventListener('input', (e) => {
    if (e.target.closest('[data-tela] [data-scrittura]')) modificato = true;
  });
  document.body.addEventListener('htmx:afterSwap', (e) => {
    // dopo un conflitto il testo non salvato è solo nel riquadro «da ricopiare»: conta ancora come modifica in sospeso,
    // altrimenti la prossima risposta ricarica il documento e quel testo si perde
    if (e.detail.target && e.detail.target.id === 'ai-tela') modificato = !!document.querySelector('#ai-tela .ai-tela-perso');
  });
  document.body.addEventListener('htmx:afterSettle', (e) => {
    const t = tela();
    if (t && e.detail.target === t && t.querySelector('[role=alert]') && t.querySelector('.ai-tela-perso')) modo('modifica');
  });
  // dopo una risposta di Ada il documento si ricarica, se non ci sono modifiche da salvare
  document.addEventListener('ai:risposta-finita', () => {
    const t = tela();
    if (!t || !window.htmx) return;
    if (modificato) {
      if (!t.querySelector('[data-avviso-cambiato]')) {
        const p = document.createElement('p');
        p.className = 'ai-avviso'; p.dataset.avvisoCambiato = '';
        p.textContent = 'Ada potrebbe aver cambiato il documento: salvando le tue modifiche ti avviserò se c\'è un conflitto.';
        t.querySelector('.ai-tela-schede').before(p);
      }
      return;
    }
    window.htmx.ajax('GET', t.dataset.url, { target: '#ai-tela', swap: 'outerHTML' });
  });
  window.addEventListener('beforeunload', (e) => { if (modificato) { e.preventDefault(); e.returnValue = ''; } });

  // --- voce: dettatura (Whisper sul server) e lettura delle risposte ---
  const statoVoce = document.querySelector('[data-voce-stato]');
  const dici = (testo) => { if (!statoVoce) return; statoVoce.textContent = testo || ''; statoVoce.hidden = !testo; };
  const microfono = document.querySelector('[data-microfono]');
  if (microfono) {
    let registratore = null; let pezzi = []; let timer = null; let secondi = 0;
    const ferma = () => { if (registratore && registratore.state === 'recording') registratore.stop(); };
    microfono.addEventListener('click', async () => {
      if (registratore && registratore.state === 'recording') { ferma(); return; }
      if (!navigator.mediaDevices || !window.MediaRecorder) { dici('Il browser non permette di usare il microfono su questa pagina (serve https).'); return; }
      let flusso;
      try { flusso = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch (err) { dici('Microfono non disponibile o non permesso.'); return; }
      pezzi = []; secondi = 0;
      registratore = new MediaRecorder(flusso);
      registratore.addEventListener('dataavailable', (e) => { if (e.data.size) pezzi.push(e.data); });
      registratore.addEventListener('stop', async () => {
        clearInterval(timer); flusso.getTracks().forEach((t) => t.stop());
        microfono.classList.remove('is-attivo'); microfono.setAttribute('aria-pressed', 'false');
        const audio = new Blob(pezzi, { type: registratore.mimeType || 'audio/webm' });
        if (!audio.size) { dici(''); return; }
        dici('Trascrivo…');
        const dati = new FormData();
        dati.append('audio', audio, 'voce.' + ((audio.type.split('/')[1] || 'webm').split(';')[0]));
        if (microfono.dataset.conversazione) dati.append('conversazione', microfono.dataset.conversazione);   // chat riservata: solo in locale
        try {
          const r = await fetch(microfono.dataset.url, { method: 'POST', body: dati, headers: { 'X-CSRFToken': csrf } });
          const j = await r.json();
          if (!r.ok) throw new Error(j.errore || 'Trascrizione non riuscita.');
          input.value = (input.value ? input.value.replace(/\s*$/, ' ') : '') + j.testo;
          input.dispatchEvent(new Event('input', { bubbles: true }));
          input.focus(); dici('');
        } catch (err) { dici(err.message); }
      });
      registratore.start();
      microfono.classList.add('is-attivo'); microfono.setAttribute('aria-pressed', 'true');
      dici('Ti ascolto… 0:00 · tocca di nuovo il microfono per finire');
      timer = setInterval(() => {
        secondi += 1;
        dici(`Ti ascolto… ${Math.floor(secondi / 60)}:${String(secondi % 60).padStart(2, '0')} · tocca di nuovo il microfono per finire`);
        if (secondi >= 120) ferma();
      }, 1000);
    });
  }

  let lettura = null;                                   // {bottone, audio, fermo}
  const fermaLettura = () => {
    if (!lettura) return;
    lettura.fermo = true; lettura.audio.pause();
    lettura.bottone.setAttribute('aria-pressed', 'false'); lettura.bottone.textContent = 'Ascolta';
    lettura = null;
  };
  const leggi = async (bottone) => {
    fermaLettura();
    const corrente = { bottone, audio: new Audio(), fermo: false };
    lettura = corrente;
    bottone.setAttribute('aria-pressed', 'true'); bottone.textContent = 'Ferma';
    try {
      const r = await fetch(bottone.dataset.ascolta);
      const j = await r.json();
      if (!r.ok) throw new Error(j.errore || 'Lettura non disponibile.');
      const indirizzo = (i) => bottone.dataset.audio.replace(/0\/$/, `${i}/`);
      for (let i = 0; i < j.parti && !corrente.fermo; i += 1) {
        if (i + 1 < j.parti) fetch(indirizzo(i + 1));       // il pezzo dopo si prepara mentre si ascolta questo
        corrente.audio.src = indirizzo(i);
        await new Promise((fatto, errore) => {
          corrente.audio.onended = fatto; corrente.audio.onerror = () => errore(new Error('Audio non disponibile.'));
          corrente.audio.onpause = () => { if (corrente.fermo) fatto(); };
          corrente.audio.play().catch(errore);
        });
      }
    } catch (err) { dici(err.message); }
    if (lettura === corrente) fermaLettura();
  };
  const mostraAscolta = () => {
    if (!chat || !chat.hasAttribute('data-lettura')) return;
    document.querySelectorAll('[data-ascolta][hidden]').forEach((b) => { b.hidden = false; });
  };
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-ascolta]');
    if (!b) return;
    if (lettura && lettura.bottone === b) fermaLettura(); else leggi(b);
  });
  const automatica = document.querySelector('[data-voce-automatica]');
  const attivaAutomatica = () => automatica && automatica.getAttribute('aria-pressed') === 'true';
  if (automatica) {
    const segna = (si) => {
      automatica.setAttribute('aria-pressed', String(si));
      automatica.classList.toggle('is-attivo', si);
      automatica.dataset.tip = si ? 'Risposta vocale accesa: leggo ogni nuova risposta' : 'Risposta vocale: leggi ad alta voce ogni nuova risposta';
    };
    segna(localStorage.getItem('ai-voce-automatica') === '1');
    automatica.addEventListener('click', () => {
      const si = !attivaAutomatica();
      segna(si);
      localStorage.setItem('ai-voce-automatica', si ? '1' : '0');
      if (!si) fermaLettura();
    });
  }
  document.addEventListener('ai:risposta-finita', () => setTimeout(() => {
    mostraAscolta();
    if (!attivaAutomatica()) return;
    const tutti = messaggi.querySelectorAll('.ai-msg-assistente [data-ascolta]');
    if (tutti.length) leggi(tutti[tutti.length - 1]);
  }, 60));
  document.body.addEventListener('htmx:afterSwap', mostraAscolta);
  mostraAscolta();

  decora();
  // card di dettaglio sotto la risposta (fonti, dati protetti, token): una aperta alla volta, Esc o clic fuori le chiude
  document.addEventListener('toggle', (e) => {
    const aperta = e.target;
    if (!aperta.matches || !aperta.matches('.ai-pv') || !aperta.open) return;
    document.querySelectorAll('.ai-pv[open]').forEach((d) => { if (d !== aperta) d.open = false; });
  }, true);
  document.addEventListener('click', (e) => {
    if (!e.target.closest('.ai-pv')) document.querySelectorAll('.ai-pv[open]').forEach((d) => { d.open = false; });
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') document.querySelectorAll('.ai-pv[open]').forEach((d) => { d.open = false; });
  });

  aggiorna();
  inFondo();
  seguiInCorso();
  input.focus();
})();

/* Larghezza della chat: tre misure (Normale, Larga, Piena) e una maniglia sul bordo destro della colonna da
   trascinare (doppio clic: normale; frecce da tastiera: ±40 px). La scelta resta nel browser. */
(function () {
  const chat = document.querySelector('.ai-chat');
  const centro = document.querySelector('.ai-centro');
  const maniglia = document.querySelector('[data-maniglia]');
  const bottoni = Array.from(document.querySelectorAll('[data-larghezze] [data-larghezza]'));
  if (!chat || !centro || !maniglia) return;
  const NORMALE = 760, MINIMA = 560, LARGA = 1100, CHIAVE = 'ai-larghezza';
  function massima() { return Math.max(MINIMA, centro.clientWidth - 40); }
  function applica(valore, salva) {
    const px = valore === 'piena' ? massima() : Math.max(MINIMA, Math.min(Number(valore) || NORMALE, massima()));
    chat.style.setProperty('--ai-larghezza', (valore === 'piena' ? '100vw' : px + 'px'));
    chat.classList.toggle('is-larga', px > 900);
    chat.classList.toggle('is-piena', valore === 'piena');
    const scelto = valore === 'piena' ? 'piena' : px >= LARGA - 60 && px <= LARGA + 60 ? String(LARGA) : px === NORMALE ? String(NORMALE) : '';
    bottoni.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.larghezza === scelto)));
    maniglia.setAttribute('aria-valuenow', String(px));
    if (salva) { try { localStorage.setItem(CHIAVE, String(valore)); } catch (e) { /* senza storage: solo per ora */ } }
  }
  let salvata = null;
  try { salvata = localStorage.getItem(CHIAVE); } catch (e) { /* idem */ }
  applica(salvata || NORMALE, false);
  bottoni.forEach((b) => b.addEventListener('click', () => applica(b.dataset.larghezza, true)));
  let trascino = false;
  function da_mouse(x) { const r = centro.getBoundingClientRect(); return Math.round(2 * (x - (r.left + r.width / 2))); }
  maniglia.addEventListener('pointerdown', (e) => {
    trascino = true; maniglia.setPointerCapture(e.pointerId); maniglia.classList.add('is-attiva'); document.body.classList.add('ai-trascino');
  });
  maniglia.addEventListener('pointermove', (e) => { if (trascino) applica(da_mouse(e.clientX), false); });
  function fine(e) {
    if (!trascino) return;
    trascino = false; maniglia.classList.remove('is-attiva'); document.body.classList.remove('ai-trascino');
    applica(da_mouse(e.clientX), true);
  }
  maniglia.addEventListener('pointerup', fine);
  maniglia.addEventListener('pointercancel', fine);
  maniglia.addEventListener('dblclick', () => applica(NORMALE, true));
  maniglia.addEventListener('keydown', (e) => {
    const ora = Number(maniglia.getAttribute('aria-valuenow')) || NORMALE;
    if (e.key === 'ArrowRight') { e.preventDefault(); applica(ora + 40, true); }
    if (e.key === 'ArrowLeft') { e.preventDefault(); applica(ora - 40, true); }
  });
  window.addEventListener('resize', () => { let v = null; try { v = localStorage.getItem(CHIAVE); } catch (e) { /* idem */ } applica(v || NORMALE, false); });
})();
