"""Che cosa di SharePoint vede e gestisce chi guarda, secondo i permessi dei Documenti (documenti.accesso).

- I nomi e i percorsi dei file («File allineati», gli avvisi dell'ultimo giro) solo delle cartelle che vede nei
  Documenti.
- Un collegamento lo crea, lo modifica, lo elimina e ne preme i pulsanti solo chi vede nei Documenti la sua cartella e
  tutte le sottocartelle: il collegamento le copia tutte su SharePoint, o ci scrive dentro.
- Gli altri vedono il collegamento (nome, cartella, verso, esito in breve) ma non i nomi dei file che non vedono.

I conti si fanno una volta per richiesta (pagina, chiamata di Ada)."""
from documenti import accesso
from documenti.models import Cartella


def cartelle(request):
    """Gli id delle cartelle dei Documenti che chi guarda vede."""
    if not hasattr(request, "_sharepoint_cartelle"):
        azienda = getattr(request, "azienda", None)
        request._sharepoint_cartelle = {c.pk for c in accesso.visibili(request.user, azienda)} if azienda else set()
    return request._sharepoint_cartelle


def gestibili(request):
    """Gli id delle cartelle che chi guarda vede nei Documenti insieme a tutte le loro sottocartelle."""
    if not hasattr(request, "_sharepoint_gestibili"):
        viste = cartelle(request)
        azienda = getattr(request, "azienda", None)
        padri = dict(Cartella.objects.filter(azienda=azienda).values_list("pk", "padre_id")) if azienda else {}
        escluse = set()
        for pk in padri:
            if pk in viste:
                continue
            c, passi = pk, 0                       # una cartella che non vede toglie lei e tutte quelle che la contengono
            while c is not None and c not in escluse and passi < 100:
                escluse.add(c)
                c, passi = padri.get(c), passi + 1
        request._sharepoint_gestibili = viste - escluse
    return request._sharepoint_gestibili


def gestisce(request, collegamento):
    return collegamento.cartella_id in gestibili(request)
