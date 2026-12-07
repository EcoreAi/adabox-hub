"""Consensi, esportazione dei dati di un contatto, anonimizzazione e conservazione.

Anonimizzare non cancella i documenti: i record legati al contatto con PROTECT (fatture, ordini, consegne, contratti,
mandati) vanno conservati per legge, quindi se ce ne sono restano i dati che servono a loro (ragione sociale, partita
IVA, codice fiscale, indirizzo di fatturazione, codice SDI e PEC) e i record legati uno a uno al contatto (coordinate
bancarie, condizioni, posizione fiscale), e si toglie tutto il resto. Senza documenti da conservare l'anonimizzazione è
completa e anche quei record si cancellano.

Le persone che hanno il contatto in «Società» sono altri interessati: anonimizzare un'azienda non le tocca, ed
esportarne i dati dà solo i loro nomi."""
import datetime
import json
from decimal import Decimal

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
from django.db import models, transaction
from django.utils import timezone

from core import chatter
from core.viste.interroga import SENSIBILE

from .models import Anonimizzazione, Consenso, Finalita, RegolaConservazione

DATI_FISCALI = {"nome", "partita_iva", "codice_fiscale", "indirizzo", "cap", "citta", "provincia", "nazione", "codice_sdi",
                "pec", "pubblica_amministrazione", "tipo", "codice", "azienda", "cliente", "fornitore"}
PERSONALI_COLLEGATI = ("email", "telefono", "cellulare", "nome_contatto", "email_cliente", "nome_cliente")
SEGNAPOSTO = "Contatto anonimizzato"


# ---------- consensi

def stato_consensi(contatto):
    """[(finalità, ultima registrazione o None)] per le finalità attive."""
    ultimi = {}
    for c in Consenso.objects.filter(contatto=contatto).select_related("registrato_da"):
        ultimi.setdefault(c.finalita_id, c)
    return [(f, ultimi.get(f.pk)) for f in Finalita.objects.filter(attiva=True)]


def registra(contatto, finalita, dato, fonte="persona", utente=None, note=""):
    c = Consenso.objects.create(azienda=contatto.azienda, contatto=contatto, finalita=finalita, dato=dato, fonte=fonte,
                                note=note[:250], registrato_da=utente)
    chatter.scrivi(contatto, utente, f"Consenso «{finalita}» {'dato' if dato else 'revocato'} ({c.get_fonte_display().lower()}).",
                   tipo="sistema")
    return c


def ha_consenso(contatto, finalita):
    ultimo = Consenso.objects.filter(contatto=contatto, finalita=finalita).first()
    return bool(ultimo and ultimo.dato)


# ---------- esportazione

def _valore(v):
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, models.Model):
        return str(v)
    if hasattr(v, "name") and hasattr(v, "url"):           # file
        return v.name or ""
    if isinstance(v, (list, tuple)):
        return [_valore(x) for x in v]
    return v


def _collegato(obj, campo):
    """Una chiave esterna: il numero e il nome del record collegato, con «id» e «descrizione» come i record del file.
    Per gli utenti di AdaBox resta solo il numero: il loro nome è un dato di altri."""
    pk = campo.value_from_object(obj)
    if pk is None or campo.related_model is get_user_model():
        return pk
    try:
        return {"id": pk, "descrizione": str(getattr(obj, campo.name))}
    except ObjectDoesNotExist:                             # chiave senza vincolo verso un record che non c'è più
        return {"id": pk, "descrizione": ""}


def _record(obj):
    """Un record con tutti i suoi campi, anche quelli che non si scrivono a mano (codice, numero, stato, totali, date
    calcolate), ma mai segreti e valori cifrati."""
    dati = {f.name: _collegato(obj, f) if f.is_relation else _valore(f.value_from_object(obj))
            for f in obj._meta.concrete_fields if not SENSIBILE.search(f.name)}
    return {"tipo": str(obj._meta.verbose_name), "id": obj.pk, "descrizione": str(obj), "dati": dati}


def _persone_collegate(rel, contatto):
    """La relazione inversa di «Società»: le persone (e le società controllate) che hanno il contatto come azienda."""
    return rel.related_model is contatto._meta.model


def esporta(contatto):
    """Tutti i dati del contatto, in ogni app, anche dove chi esporta non ha accesso: anagrafica, consensi, i record che
    lo citano, quelli legati uno a uno (coordinate bancarie, condizioni, posizione fiscale) e i messaggi. Delle persone
    collegate a un'azienda solo i nomi: le loro schede sono dati di altri."""
    collegati, persone = {}, []
    for rel in contatto._meta.related_objects:
        modello = rel.related_model
        if modello is Consenso:
            continue
        if _persone_collegate(rel, contatto):
            persone = list(modello._default_manager.filter(**{rel.field.name: contatto})
                           .values_list("nome", flat=True)[:500])
            continue
        try:
            if rel.one_to_one:
                righe = list(modello._default_manager.filter(**{rel.field.name: contatto}))
            else:
                righe = list(getattr(contatto, rel.get_accessor_name()).all()[:500])
        except Exception:                                  # noqa: BLE001 - relazione senza manager leggibile
            continue
        if righe:
            collegati[str(modello._meta.verbose_name_plural)] = [_record(r) for r in righe]
    dati = {
        "esportato_il": timezone.now().isoformat(), "contatto": _record(contatto),
        "consensi": [{"finalita": c.finalita.nome, "dato": c.dato, "il": c.il.isoformat(), "come": c.get_fonte_display(),
                      "note": c.note} for c in Consenso.objects.filter(contatto=contatto).select_related("finalita")],
        "collegati": collegati,
        "messaggi": [{"il": m.creato.isoformat(), "tipo": m.get_tipo_display(), "testo": m.corpo,
                      "modifiche": m.modifiche} for m in chatter.messaggi_di(contatto)[:500]],
    }
    if persone:
        dati["persone"] = persone
    return dati


def esporta_json(contatto):
    return json.dumps(esporta(contatto), ensure_ascii=False, indent=2, default=str)


# ---------- anonimizzazione

def documenti_da_conservare(contatto):
    """{nome dei record: quanti} legati al contatto con PROTECT: documenti che la legge chiede di conservare."""
    trovati = {}
    for rel in contatto._meta.related_objects:
        if (rel.one_to_many or rel.one_to_one) and getattr(rel, "on_delete", None) is models.PROTECT:
            n = rel.related_model._default_manager.filter(**{rel.field.name: contatto}).count()
            if n:
                trovati[str(rel.related_model._meta.verbose_name_plural)] = n
    return trovati


def _cancella(righe, contatto):
    """Cancella i record, e il registro delle modifiche non tiene più i loro valori di prima (per esempio l'IBAN o un
    indirizzo), neanche nel nome del record. Restituisce quanti erano."""
    from core.generici import ct_di
    from core.models import RegistroModifica
    modello = righe.model
    pk = list(righe.values_list("pk", flat=True))
    if pk:
        modello._default_manager.filter(pk__in=pk).delete()
        RegistroModifica.objects.filter(content_type=ct_di(modello), object_id__in=pk).update(   # anche «eliminato»
            modifiche=[], oggetto=f"{contatto}: {modello._meta.verbose_name}"[:200])
    return len(pk)


def _cancella_legati(modello, righe, contatto, tolti):
    """I record legati uno a uno al contatto (coordinate bancarie, condizioni…) si cancellano, con i loro valori di
    prima nel registro delle modifiche."""
    if _cancella(righe, contatto):
        tolti.append(str(modello._meta.verbose_name))


def _pulisci_collegati(contatto, tolti, parziale):
    """Nei record non fiscali che citano il contatto si tolgono email, telefoni e nomi copiati (opportunità, ticket…);
    nell'anonimizzazione completa si cancellano i record legati uno a uno a lui. Le persone collegate a un'azienda
    (quelle che l'hanno in «Società») non si toccano: sono altri interessati, e restano collegate."""
    for rel in contatto._meta.related_objects:
        modello = rel.related_model
        if modello in (Consenso, Anonimizzazione) or _persone_collegate(rel, contatto):
            continue
        if rel.many_to_many:
            # Sulla tabella di collegamento e non con l'accessor: con related_name="+" l'accessor non esiste.
            n, _ = rel.through._default_manager.filter(**{rel.field.m2m_reverse_field_name(): contatto}).delete()
            if n:
                tolti.append(f"collegamenti con {modello._meta.verbose_name_plural}")
            continue
        if getattr(rel, "on_delete", None) is models.PROTECT:
            continue
        righe = modello._default_manager.filter(**{rel.field.name: contatto})
        if rel.one_to_one and getattr(rel, "on_delete", None) is models.CASCADE:
            if not parziale:                              # con documenti da conservare servono a loro (es. pagamenti)
                _cancella_legati(modello, righe, contatto, tolti)
            continue
        campi = [f.name for f in modello._meta.concrete_fields if f.name in PERSONALI_COLLEGATI]
        if campi:
            n = righe.update(**{c: "" for c in campi})
            if n:
                tolti.append(f"{', '.join(campi)} in {n} {modello._meta.verbose_name_plural}")


def _anonimizza_portale(contatto, tolti):
    """L'utente del portale del contatto: disattivato, senza password né account Google o Microsoft collegati, con
    email e nomi vuoti e un nome utente che non è più la sua email (anonimizzato-<numero>); il registro delle modifiche
    dell'accesso non lo nomina più. L'email si può invitare di nuovo, come un utente nuovo."""
    from django.utils.crypto import get_random_string

    from core.generici import ct_di
    from core.models import RegistroModifica
    from portale.models import AccessoPortale, IdentitaEsterna
    for a in AccessoPortale.objects.filter(contatto=contatto).select_related("utente"):
        utente_portale = a.utente
        utente_portale.username = f"anonimizzato-{utente_portale.pk}"
        utente_portale.is_active, utente_portale.email, utente_portale.first_name, utente_portale.last_name = False, "", "", ""
        utente_portale.set_password(get_random_string(32))
        utente_portale.save()
        IdentitaEsterna.objects.filter(utente=utente_portale).delete()
        RegistroModifica.objects.filter(content_type=ct_di(a), object_id=a.pk).update(modifiche=[], oggetto=str(a)[:200])
        a.delete()
        tolti.append("accesso al portale")


@transaction.atomic
def anonimizza(contatto, utente=None):
    """Toglie i dati personali del contatto (vedi il docstring del modulo). Irreversibile; restituisce l'Anonimizzazione."""
    if hasattr(contatto, "anonimizzazione"):
        raise ValueError("Questo contatto è già stato anonimizzato.")
    documenti = documenti_da_conservare(contatto)
    parziale = bool(documenti)
    tolti = []
    for f in contatto._meta.concrete_fields:
        if f.primary_key or f.name in ("azienda",) or (parziale and f.name in DATI_FISCALI):
            continue
        if isinstance(f, (models.CharField, models.TextField, models.EmailField, models.URLField)) and getattr(contatto, f.name):
            if f.name == "nome":
                setattr(contatto, f.name, f"{SEGNAPOSTO} {contatto.pk}")
            elif f.name == "nazione":
                continue
            else:
                setattr(contatto, f.name, "")
            tolti.append(str(f.verbose_name))
        elif f.name in ("responsabile", "societa", "fido") and getattr(contatto, f.name) is not None:
            setattr(contatto, f.name, None)
            tolti.append(str(f.verbose_name))
    if getattr(contatto, "proprieta", None):
        contatto.proprieta = {}
        tolti.append("campi personalizzati")
    contatto.attivo = False
    contatto.save()
    contatto.categorie.clear()
    indirizzi = contatto.indirizzi.all()
    if parziale:
        indirizzi = indirizzi.exclude(tipo="fatturazione")
    n = _cancella(indirizzi, contatto)
    if n:
        tolti.append(f"{n} indirizzi")
    _pulisci_collegati(contatto, tolti, parziale)
    if apps.is_installed("portale"):
        _anonimizza_portale(contatto, tolti)
    from core import allegati
    from core.models import Messaggio
    for allegato in allegati.di(contatto):
        allegato.file.delete(save=False)
        allegato.delete()
    messaggi = chatter.messaggi_di(contatto).exclude(tipo=Messaggio.SISTEMA)
    if messaggi.update(corpo="[anonimizzato]", autore_email=""):
        tolti.append("testo dei messaggi")
    Messaggio.objects.filter(pk__in=chatter.messaggi_di(contatto).filter(tipo=Messaggio.TRACCIAMENTO).values("pk")).update(modifiche=[])
    for finalita, ultimo in stato_consensi(contatto):
        if ultimo is not None and ultimo.dato:
            Consenso.objects.create(azienda=contatto.azienda, contatto=contatto, finalita=finalita, dato=False,
                                    fonte="persona", note="revocato con l'anonimizzazione", registrato_da=utente)
    from core.generici import ct_di
    from core.models import RegistroModifica
    RegistroModifica.objects.filter(content_type=ct_di(contatto), object_id=contatto.pk).update(   # i valori vecchi
        modifiche=[], oggetto=str(contatto)[:200])
    tolti.append("valori precedenti nel registro delle modifiche")
    esito = Anonimizzazione.objects.create(contatto=contatto, da=utente, parziale=parziale, dettagli=tolti)
    chatter.scrivi(contatto, utente, "Contatto anonimizzato" + (
        f": restano i dati che servono a {', '.join(documenti)} da conservare per legge." if parziale else "."), tipo="sistema")
    return esito


# ---------- conservazione

def applica_conservazione():
    """Lavoro pianificato: per ogni regola attiva cancella i record più vecchi dei giorni scelti."""
    from . import conservazione
    tipi, totale = conservazione.tipi(), 0
    for regola in RegolaConservazione.objects.filter(attiva=True, giorni__gt=0):
        voce = tipi.get(regola.chiave)
        if voce is None:
            continue
        modello = apps.get_model(voce["modello"])
        limite = timezone.now() - datetime.timedelta(days=regola.giorni)
        campo = modello._meta.get_field(voce["campo_data"])
        valore = limite.date() if isinstance(campo, models.DateField) and not isinstance(campo, models.DateTimeField) else limite
        qs = modello._default_manager.filter(**{f"{voce['campo_data']}__lt": valore})
        if voce["filtro"]:
            qs = voce["filtro"](qs)
        n, _ = qs.delete()
        regola.ultima_esecuzione, regola.cancellati = timezone.now(), n
        regola.save(update_fields=["ultima_esecuzione", "cancellati"])
        totale += n
    return totale
