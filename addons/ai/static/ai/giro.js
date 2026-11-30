// Il giro guidato della chat (primo accesso). Le tappe arrivano da ai/giro.py in #ai-giro (json_script); la risposta
// d'esempio da #ai-giro-esempio. Ogni tappa illumina un pezzo vero della pagina con un riquadro accanto; Esc chiude,
// Tab resta nel riquadro, il fuoco torna dov'era. Un elemento che non si vede (telefono): riquadro al centro.
(() => {
  const chat = document.querySelector('[data-ai-chat]');
  const sorgente = document.getElementById('ai-giro');
  if (!chat || !sorgente) return;
  const conf = JSON.parse(sorgente.textContent);
  const tappe = conf.passi || [];
  if (!tappe.length) return;

  let indice = 0;
  let aperto = false;
  let primaDelGiro = null;
  let esempio = null;
  let pannelloAperto = null;
  let pannelloPrima = null;                       // il pannello di sinistra aperto prima del giro
  let ricordoPrima = null;                        // e quello che la chat ricordava (localStorage)
  const velo = document.createElement('div');
  velo.className = 'ai-giro-velo';
  const luce = document.createElement('div');
  luce.className = 'ai-giro-luce';
  const riquadro = document.createElement('div');
  riquadro.className = 'ai-giro-riquadro';
  riquadro.setAttribute('role', 'dialog');
  riquadro.setAttribute('aria-modal', 'true');
  riquadro.setAttribute('aria-labelledby', 'ai-giro-titolo');

  const csrf = () => {
    const campo = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return campo ? campo.value : '';
  };
  const icona = (id) => {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    use.setAttribute('href', `#${id}`);
    svg.appendChild(use);
    return svg;
  };
  const elemento = (tag, classe, testo) => {
    const el = document.createElement(tag);
    if (classe) el.className = classe;
    if (testo) el.textContent = testo;
    return el;
  };
  const bottone = (testo, classe, azione) => {
    const b = elemento('button', classe, testo);
    b.type = 'button';
    b.addEventListener('click', azione);
    return b;
  };

  function mettiEsempio() {
    if (esempio) return;
    const modello = document.getElementById('ai-giro-esempio');
    const messaggi = document.getElementById('ai-messaggi');
    if (!modello || !messaggi) return;
    esempio = modello.content.firstElementChild.cloneNode(true);
    messaggi.appendChild(esempio);
  }
  function togliEsempio() {
    if (esempio) esempio.remove();
    esempio = null;
  }
  function apriPannello(chiave) {
    const b = chat.querySelector(`[data-pannello="${chiave}"]`);
    if (b && b.getAttribute('aria-expanded') !== 'true' && b.offsetParent !== null) {
      b.click();
      pannelloAperto = b;
    }
  }
  function chiudiPannello() {
    if (pannelloAperto && pannelloAperto.getAttribute('aria-expanded') === 'true') pannelloAperto.click();
    pannelloAperto = null;
  }
  const visibile = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 ? r : null;
  };

  function posiziona(rett) {
    riquadro.classList.toggle('is-centro', !rett);
    if (!rett) {
      luce.hidden = true;
      velo.classList.add('is-pieno');
      riquadro.style.removeProperty('top');
      riquadro.style.removeProperty('left');
      return;
    }
    velo.classList.remove('is-pieno');
    luce.hidden = false;
    const margine = 6;
    luce.style.top = `${rett.top - margine}px`;
    luce.style.left = `${rett.left - margine}px`;
    luce.style.width = `${rett.width + 2 * margine}px`;
    luce.style.height = `${rett.height + 2 * margine}px`;
    const larghezza = riquadro.offsetWidth || 360;
    const altezza = riquadro.offsetHeight || 220;
    const spazioSotto = window.innerHeight - rett.bottom;
    let top = spazioSotto > altezza + 24 ? rett.bottom + 16 : rett.top - altezza - 16;
    top = Math.max(12, Math.min(top, window.innerHeight - altezza - 12));
    let left = rett.left;
    if (rett.right + larghezza + 24 < window.innerWidth && rett.height > altezza) left = rett.right + 16;
    left = Math.max(12, Math.min(left, window.innerWidth - larghezza - 12));
    riquadro.style.top = `${top}px`;
    riquadro.style.left = `${left}px`;
  }

  function mostraTappa() {
    const t = tappe[indice];
    chiudiPannello();
    if (t.esempio) mettiEsempio();
    if (t.pannello) apriPannello(t.pannello);
    riquadro.replaceChildren();
    riquadro.appendChild(Object.assign(elemento('h2', 'ai-giro-titolo', t.titolo), { id: 'ai-giro-titolo' }));
    if (t.testo) riquadro.appendChild(elemento('p', 'ai-giro-testo', t.testo));
    if (t.voci && t.voci.length) {
      const elenco = elemento('ul', 'ai-giro-voci');
      t.voci.forEach((v) => {
        const li = elemento('li');
        const segno = elemento('span', 'ai-giro-icona');
        segno.appendChild(icona(v.icona));
        const testo = elemento('span');
        testo.appendChild(elemento('strong', '', `${v.nome}. `));
        testo.appendChild(document.createTextNode(v.testo));
        li.append(segno, testo);
        elenco.appendChild(li);
      });
      riquadro.appendChild(elenco);
    }
    if (t.esempio_testo) {
      const p = elemento('p', 'ai-giro-esempio-testo');
      p.appendChild(elemento('strong', '', 'Esempio. '));
      p.appendChild(document.createTextNode(t.esempio_testo));
      riquadro.appendChild(p);
    }
    const piede = elemento('div', 'ai-giro-piede');
    piede.appendChild(elemento('span', 'ai-giro-conta', `${indice + 1} di ${tappe.length}`));
    piede.appendChild(elemento('span', 'ai-giro-spazio'));
    if (indice === 0) piede.appendChild(bottone('Salta il giro', 'ai-giro-secondario', () => chiudi(true)));
    else piede.appendChild(bottone('Indietro', 'ai-giro-secondario', () => { indice -= 1; mostraTappa(); }));
    const avanti = bottone(indice === tappe.length - 1 ? 'Fine' : 'Avanti', 'ai-giro-primario', () => {
      if (indice === tappe.length - 1) fine(); else { indice += 1; mostraTappa(); }
    });
    piede.appendChild(avanti);
    riquadro.appendChild(piede);
    const bersaglio = document.querySelector(t.selettore);
    if (bersaglio && bersaglio.scrollIntoView) bersaglio.scrollIntoView({ block: 'center' });
    posiziona(visibile(bersaglio));
    avanti.focus();
  }

  function fine() {
    chiudiPannello();
    rimettiPannello();
    togliEsempio();
    posiziona(null);
    riquadro.replaceChildren();
    riquadro.appendChild(Object.assign(elemento('h2', 'ai-giro-titolo', 'Fatto. Ora tocca a te.'), { id: 'ai-giro-titolo' }));
    riquadro.appendChild(elemento('p', 'ai-giro-testo', 'Hai visto le cose che servono ogni giorno. Il giro lo ritrovi quando vuoi nella Guida, con il «?» in alto.'));
    const azioni = elemento('div', 'ai-giro-piede is-fine');
    const prima = bottone('Fai la prima domanda', 'ai-giro-primario', () => {
      chiudi(true);
      const campo = chat.querySelector('.ai-composer .ai-input');
      if (campo) campo.focus();
    });
    azioni.appendChild(prima);
    if (conf.area) {
      const area = elemento('a', 'ai-giro-secondario', "Crea un'area di lavoro");
      area.href = conf.area;
      azioni.appendChild(area);
    }
    azioni.appendChild(bottone('Rifai il giro', 'ai-giro-secondario', () => { indice = 0; mostraTappa(); }));
    riquadro.appendChild(azioni);
    prima.focus();
    segnaVisto();
  }

  function segnaVisto() {
    if (!conf.visto) return;
    fetch(conf.visto, { method: 'POST', headers: { 'X-CSRFToken': csrf() }, credentials: 'same-origin' }).catch(() => {});
  }

  function chiudi(registra) {
    if (!aperto) return;
    aperto = false;
    chiudiPannello();
    rimettiPannello();
    togliEsempio();
    velo.remove();
    luce.remove();
    riquadro.remove();
    document.removeEventListener('keydown', tasti, true);
    window.removeEventListener('resize', riposiziona);
    if (registra) segnaVisto();
    if (primaDelGiro && primaDelGiro.focus && document.contains(primaDelGiro)) primaDelGiro.focus();
  }

  const CHIAVE_PANNELLO = 'ai-pannello-sinistra';
  function ricordaPannello() {
    pannelloPrima = chat.querySelector('[data-lato="sinistra"][aria-expanded="true"]');
    try { ricordoPrima = localStorage.getItem(CHIAVE_PANNELLO); } catch (e) { ricordoPrima = null; }
  }
  function rimettiPannello() {
    if (pannelloPrima && pannelloPrima.getAttribute('aria-expanded') !== 'true') pannelloPrima.click();
    try {
      if (ricordoPrima === null) localStorage.removeItem(CHIAVE_PANNELLO); else localStorage.setItem(CHIAVE_PANNELLO, ricordoPrima);
    } catch (e) { /* archivio non disponibile */ }
  }

  function tasti(e) {
    // Esc chiude solo il giro: fermato qui non arriva alla chat, che chiuderebbe anche il pannello di sinistra
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); chiudi(true); return; }
    if (e.key !== 'Tab') return;
    const fuochi = [...riquadro.querySelectorAll('button, a[href]')];
    if (!fuochi.length) return;
    const primo = fuochi[0];
    const ultimo = fuochi[fuochi.length - 1];
    if (e.shiftKey && document.activeElement === primo) { e.preventDefault(); ultimo.focus(); }
    else if (!e.shiftKey && document.activeElement === ultimo) { e.preventDefault(); primo.focus(); }
    else if (!riquadro.contains(document.activeElement)) { e.preventDefault(); primo.focus(); }
  }

  function riposiziona() {
    if (!aperto || !tappe[indice]) return;
    posiziona(visibile(document.querySelector(tappe[indice].selettore)));
  }

  function avvia(da) {
    if (aperto) return;
    aperto = true;
    indice = 0;
    // dove torna il fuoco: l'elemento attivo, o il pulsante che ha avviato il giro (un clic non sempre gli dà il fuoco)
    const attivo = document.activeElement;
    primaDelGiro = attivo && attivo !== document.body ? attivo : (da || null);
    ricordaPannello();
    document.body.append(velo, luce, riquadro);
    document.addEventListener('keydown', tasti, true);
    window.addEventListener('resize', riposiziona);
    mostraTappa();
  }

  document.querySelectorAll('[data-giro-avvia]').forEach((b) => b.addEventListener('click', () => avvia(b)));
  if (chat.hasAttribute('data-giro')) avvia(null);
  window.adaGiro = { avvia, chiudi };            // per la prova con jsdom
})();
