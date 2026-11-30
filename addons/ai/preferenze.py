"""«Le tue preferenze»: di cosa ti occupi, come vuoi le risposte, del tu o del lei. Diventano ricordi di Ada
(MemoriaUtente) in tutte le aziende della persona: riguardano lei, non l'azienda. Salvare di nuovo sostituisce i
ricordi che il pannello aveva creato e che la persona non ha cambiato (id e testo restano in PrimoAccesso.preferenze),
mai quelli scritti o corretti a mano."""
from django.db import transaction
from django.utils import timezone

from .models import MemoriaUtente

TESTI = {"brevi": "Voglio risposte brevi e dirette.", "spiegate": "Voglio risposte con qualche spiegazione.",
         "dettagliate": "Voglio risposte dettagliate.", "tu": "Dammi del tu.", "lei": "Dammi del lei."}
RISPOSTE = [("brevi", "Brevi e dirette"), ("spiegate", "Con qualche spiegazione"), ("dettagliate", "Dettagliate")]
TU_LEI = [("tu", "Del tu"), ("lei", "Del lei")]
OCCUPAZIONE_MASSIMA = 150


def _uguale(testo):
    return " ".join(testo.split()).casefold()


def testi(occupazione, risposte, tu_lei):
    occupazione = " ".join((occupazione or "").split())[:OCCUPAZIONE_MASSIMA].rstrip(".")
    scelti = [f"Mi occupo di: {occupazione}." if occupazione else "", TESTI.get(risposte, ""), TESTI.get(tu_lei, "")]
    return [t[:MemoriaUtente.LUNGHEZZA] for t in scelti if t]


@transaction.atomic
def salva(utente, s, occupazione, risposte, tu_lei):
    from core.azienda import consentite
    nuovi = testi(occupazione, risposte, tu_lei)
    creati_prima = (s.preferenze or {}).get("ricordi", {})
    ricordi = {chiave: voci for chiave, voci in creati_prima.items() if isinstance(voci, dict)}   # anche le aziende tolte
    for azienda in consentite(utente):
        prima = ricordi.get(str(azienda.pk), {})
        for ricordo in MemoriaUtente.objects.filter(utente=utente, azienda=azienda, pk__in=[int(pk) for pk in prima]):
            if ricordo.testo == prima[str(ricordo.pk)]:            # com'era: si sostituisce; corretto a mano resta
                ricordo.delete()
        presenti = {_uguale(t) for t in MemoriaUtente.objects.filter(utente=utente, azienda=azienda).values_list("testo", flat=True)}
        creati = [MemoriaUtente.objects.create(utente=utente, azienda=azienda, testo=t) for t in nuovi if _uguale(t) not in presenti]
        ricordi[str(azienda.pk)] = {str(r.pk): r.testo for r in creati}
    s.preferenze = {"occupazione": " ".join((occupazione or "").split())[:OCCUPAZIONE_MASSIMA], "risposte": risposte,
                    "tu_lei": tu_lei, "ricordi": ricordi}
    s.preferenze_fatte = timezone.now()
    s.save(update_fields=["preferenze", "preferenze_fatte"])
