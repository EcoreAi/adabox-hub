/* Sul telefono la chat si apre con «Parla con Ada», come in adabox v2: la prima volta nella sessione e dopo mezz'ora
   lontano. Dalla pagina vocale «Apri nella chat» riporta qui senza rimbalzare. L'indirizzo arriva dall'attributo
   data-parla del tag script (niente script in linea: con la Content-Security-Policy non girerebbe). */
(function () {
  var parla = document.currentScript && document.currentScript.dataset.parla;
  try {
    if (!parla || !window.matchMedia('(pointer: coarse)').matches || new URLSearchParams(location.search).has('scritta')) return;
    var ora = Date.now(), ultima = Number(localStorage.getItem('ai-chat-ultima') || 0);
    localStorage.setItem('ai-chat-ultima', String(ora));
    if (sessionStorage.getItem('ai-parla-vista') && ora - ultima < 30 * 60 * 1000) return;
    location.replace(parla);
  } catch (e) { /* senza storage resta la chat scritta */ }
})();
