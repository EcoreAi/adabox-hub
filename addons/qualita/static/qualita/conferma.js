// «Concludi il collaudo» chiede conferma. Il bottone è nella testata della scheda, disegnata dal kernel: l'elemento
// [data-conferma-bottone] della sezione «Esecuzione» dice l'indirizzo del suo form e la domanda (con i casi ancora
// «Da fare»). Annullando, il form non parte.
(function () {
  document.addEventListener('submit', (evento) => {
    const azione = evento.target.getAttribute && evento.target.getAttribute('action');
    if (!azione) return;
    for (const voce of document.querySelectorAll('[data-conferma-bottone]')) {
      if (voce.dataset.confermaBottone === azione && !window.confirm(voce.dataset.domanda)) {
        evento.preventDefault();
        return;
      }
    }
  });
})();
