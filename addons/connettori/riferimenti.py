"""A quale record esterno corrisponde un record di adabox, e viceversa."""
from django.contrib.contenttypes.models import ContentType

from .models import CollegamentoEsterno, RiferimentoEsterno
from .sistemi.base import ErroreConnettore


class RiferimentoRotto(ErroreConnettore):
    """L'identificativo esterno è già collegato a un record che in adabox non c'è (numero sbagliato, record eliminato,
    record di un'altra azienda): il giro salta quel record e lo dice nell'esito, invece di fermarsi lì."""

    def __init__(self, id_esterno):
        self.id_esterno = id_esterno
        super().__init__(f"Il collegamento esterno {id_esterno} punta a un record che in adabox non c'è: correggilo o eliminalo "
                         "in «Collegamenti esterni».")


def _esiste(rif):
    modello = rif.content_type.model_class()
    return modello is not None and modello._default_manager.filter(pk=rif.object_id, azienda_id=rif.azienda_id).exists()


def controlla_libero(obj, sistema, id_esterno):
    """Un identificativo esterno va a un record solo: se è già di un altro, RiferimentoRotto (l'altro non c'è più) o
    ErroreConnettore. Da chiamare anche prima di scrivere nel sistema esterno un record trovato per email o per nome,
    per non sovrascrivere quello di un altro contatto."""
    altro = (RiferimentoEsterno.objects.filter(azienda_id=obj.azienda_id, sistema=sistema, content_type=ContentType.objects.get_for_model(obj),
                                               id_esterno=str(id_esterno))
             .exclude(object_id=obj.pk).select_related("content_type").first())
    if altro is None:
        return
    if not _esiste(altro):
        raise RiferimentoRotto(str(id_esterno))
    nome = dict(CollegamentoEsterno.SISTEMI).get(sistema, sistema)
    raise ErroreConnettore(f"Il record {id_esterno} di {nome} è già collegato a un altro record di adabox (numero {altro.object_id}): "
                           "controlla in «Collegamenti esterni».")


def collega(obj, sistema, id_esterno, nato_in_adabox=False):
    """Un record ha un solo identificativo per sistema: se cambia si aggiorna. Se l'identificativo è già di un altro
    record, l'errore di controlla_libero, mai un errore del database. `nato_in_adabox` vale solo per un collegamento
    nuovo: il record c'era già in adabox e si è appena scritto nel sistema con la chiave di chi l'ha salvato."""
    controlla_libero(obj, sistema, id_esterno)
    rif, _ = RiferimentoEsterno.objects.update_or_create(
        azienda_id=obj.azienda_id, sistema=sistema, content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk,
        defaults={"id_esterno": str(id_esterno)}, create_defaults={"id_esterno": str(id_esterno), "nato_in_adabox": nato_in_adabox})
    return rif


def id_esterno(obj, sistema):
    return (RiferimentoEsterno.objects.filter(azienda_id=obj.azienda_id, sistema=sistema, content_type=ContentType.objects.get_for_model(obj),
                                              object_id=obj.pk).values_list("id_esterno", flat=True).first())


def trova(modello, azienda, sistema, id_est):
    """Il record di adabox collegato all'identificativo esterno, sempre dentro l'azienda data."""
    pk = (RiferimentoEsterno.objects.filter(azienda=azienda, sistema=sistema, content_type=ContentType.objects.get_for_model(modello),
                                            id_esterno=str(id_est)).values_list("object_id", flat=True).first())
    return modello._default_manager.filter(pk=pk, azienda=azienda).first() if pk else None
