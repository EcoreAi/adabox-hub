"""Riaddebito al cliente: le spese approvate con un cliente diventano righe di una fattura in bozza (se c'è
Fatturazione). Il rimborso al dipendente si può abbinare al movimento bancario che lo paga (se c'è Banca)."""
from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import NotaSpese, RigaSpesa


def disponibile():
    return apps.is_installed("fatturazione")


PERMESSI = ["spese.vedi_tutte_note", "fatturazione.add_fattura"]


def voce_visibile(user, azienda):
    """La voce di menu «Da riaddebitare» (condizione del manifest) compare solo a chi la pagina la apre davvero: con
    Fatturazione installata, in un'azienda, con il livello «Responsabile» delle Note spese e il permesso di creare le
    fatture (anche al superutente serve Fatturazione)."""
    return disponibile() and azienda is not None and user.has_perms(PERMESSI)


def da_riaddebitare(azienda):
    """Le spese con un cliente, di note approvate o rimborsate, non ancora in una fattura valida."""
    return (RigaSpesa.objects.filter(nota__azienda=azienda, nota__stato__in=(NotaSpese.APPROVATA, NotaSpese.RIMBORSATA),
                                     cliente__isnull=False, riaddebitata_in__isnull=True, importo__gt=0)
            .select_related("cliente", "categoria", "nota__dipendente").order_by("cliente__nome", "data", "pk"))


def per_cliente(azienda):
    """[{cliente, righe, totale}] per la pagina «Da riaddebitare»."""
    gruppi = {}
    for r in da_riaddebitare(azienda):
        g = gruppi.setdefault(r.cliente_id, {"cliente": r.cliente, "righe": [], "totale": 0})
        g["righe"].append(r)
        g["totale"] += r.importo
    return sorted(gruppi.values(), key=lambda g: -g["totale"])


def aliquota_riaddebito():
    """L'aliquota delle righe di riaddebito: quella che la Fatturazione mette sulle righe senza prodotto (il 22%)."""
    return apps.get_model("fiscale", "AliquotaIva").objects.filter(codice="22").first()


@transaction.atomic
def fattura(azienda, cliente, pk_righe):
    """Fattura in bozza al cliente con le spese scelte, una riga per spesa. L'importo di una spesa è quello della
    ricevuta, IVA compresa: il prezzo della riga è l'importo con l'IVA scorporata (come i listini IVA inclusa), così
    imponibile più IVA tornano all'importo e il cliente non paga l'IVA due volte. Aliquota e prezzo si correggono nella
    bozza. Le spese restano legate alla fattura finché vale."""
    if not disponibile():
        raise ValidationError("Serve il modulo Fatturazione.")
    from fatturazione.posizioni import scorporo
    Fattura, RigaFattura = apps.get_model("fatturazione", "Fattura"), apps.get_model("fatturazione", "RigaFattura")
    righe = list(da_riaddebitare(azienda).select_for_update(of=("self",)).filter(cliente=cliente, pk__in=pk_righe))
    if not righe:
        raise ValidationError("Scegli almeno una spesa ancora da riaddebitare.")
    iva = aliquota_riaddebito()
    f = Fattura.objects.create(azienda=azienda, cliente=cliente, causale="Riaddebito spese")
    for r in righe:
        RigaFattura.objects.create(fattura=f, descrizione=f"Spesa del {r.data:%d/%m/%Y}: {r.descrizione} ({r.categoria})"[:250],
                                   prezzo=scorporo(r.importo, iva), aliquota=iva, quantita=1)
    RigaSpesa.objects.filter(pk__in=[r.pk for r in righe]).update(riaddebitata_in=f.pk)
    f.ricalcola()
    return f


def libera(fattura_pk):
    RigaSpesa.objects.filter(riaddebitata_in=fattura_pk).update(riaddebitata_in=None)


def fattura_cambiata(sender, instance, **kwargs):
    """Fattura annullata, o stornata per intero da una nota di credito emessa: le spese tornano da riaddebitare."""
    if instance.stato == instance.ANNULLATA:
        libera(instance.pk)
    elif instance.stato == instance.EMESSA and instance.tipo == instance.NOTA_CREDITO and instance.fattura_origine_id \
            and instance.fattura_origine.stornata:
        libera(instance.fattura_origine_id)


def fattura_eliminata(sender, instance, **kwargs):
    libera(instance.pk)


# ---------- rimborso abbinato alla banca

def casse_per(request):
    """Le casse attive dell'azienda, se c'è il modulo Cassa: un rimborso si può pagare in contanti."""
    if not apps.is_installed("cassa"):
        return []
    from cassa.operazioni import casse_attive
    return list(casse_attive(getattr(request, "azienda", None)))


def banca_disponibile():
    return apps.is_installed("banca")


def scelte_rimborso(request):
    """(banca, casse): se offrire il movimento della banca (c'è Banca e se ne vedono i movimenti) e le casse da cui
    pagarlo in contanti (c'è Cassa e si registrano i suoi movimenti). Senza nessuna delle due il rimborso si segna e basta."""
    banca = banca_disponibile() and request.user.has_perm("banca.view_movimentobanca")
    casse = casse_per(request) if request.user.has_perm("cassa.add_movimentocassa") else []
    return banca, casse


GIORNI_MOVIMENTI = 45


def finestra_movimenti(oggi):
    """Il periodo in cui si cercano le uscite che possono pagare il rimborso: da 45 giorni prima a 45 dopo oggi."""
    import datetime
    return oggi - datetime.timedelta(days=GIORNI_MOVIMENTI), oggi + datetime.timedelta(days=GIORNI_MOVIMENTI)


def movimenti_per(nota):
    if not banca_disponibile():
        return []
    from banca import abbina
    return abbina.candidati_uscita(nota.azienda, nota.totale, giorni=GIORNI_MOVIMENTI)


def pagamento_di(nota):
    """Il movimento bancario abbinato al rimborso, o None."""
    if not banca_disponibile():
        return None
    from banca import abbina
    a = abbina.abbinamenti_di(nota).first()
    return a.movimento if a else None
