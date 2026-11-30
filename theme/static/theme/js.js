/* La classe «js» sull'elemento radice: gli stili sanno che gli script girano. File a sé (non in linea), così vale
   anche con la Content-Security-Policy applicata. */
document.documentElement.classList.add('js');
