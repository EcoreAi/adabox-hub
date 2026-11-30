// Prima che la pagina della chat si disegni (script sincrono nel <head>): la larghezza scelta e le icone delle app
// nascoste, ricordate nel browser. chat.js, che parte dopo, le rimette uguali e le aggiorna; senza questo, ricaricando,
// per un attimo si vedeva la chat di partenza (colonna stretta, icone aperte) che poi cambiava.
(function () {
  try {
    var radice = document.documentElement;
    var larghezza = localStorage.getItem('ai-larghezza');
    if (larghezza) {
      radice.style.setProperty('--ai-larghezza-salvata', larghezza === 'piena' ? '100vw' : Math.max(560, Number(larghezza) || 760) + 'px');
    }
    if (localStorage.getItem('ai-ambiti-nascosti') === '1') radice.setAttribute('data-ai-ambiti-nascosti', '');
  } catch (e) { /* archivio non disponibile: la pagina parte com'è */ }
})();
