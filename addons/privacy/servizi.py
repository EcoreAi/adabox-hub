"""Consensi, esportazione dei dati di un contatto, anonimizzazione e conservazione.

Anonimizzare non cancella i record legati al contatto con PROTECT (preventivi, ordini, fatture, consegne, contratti…):
restano, con ciò che c'è dentro. Tra questi, i documenti che la legge chiede di conservare (DA_CONSERVARE: fatture e
note emesse e ricevute, DDT, dichiarazioni d'intento, crediti dei clienti) tengono sul contatto i dati che servono a
loro (ragione sociale, partita IVA, codice fiscale, indirizzo di fatturazione, codice SDI e PEC) e i record legati uno a
uno al contatto (coordinate bancarie, condizioni, posizione fiscale), e si toglie tutto il resto. Senza documenti da
conservare l'anonimizzazione è completa e anche quei record si cancellano; «Codice» e «Tipo» restano sempre.

Le persone che hanno il contatto in «Società» sono altri interessati: anonimizzare un'azienda non le tocca, ed
esportarne i dati dà solo i loro nomi.

Si guardano tutte le relazioni verso il contatto, anche quelle nascoste (related_name="+"), che Django non mette in
`_meta.related_objects`: ognuna di queste è decisa qui sotto, e un test fallisce se ne compare una nuova."""
import datetime
import json
import operator
from collections import Counter
from decimal import Decimal
from functools import reduce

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
RESTANO_SEMPRE = {"azienda", "codice", "tipo", "nazione"}       # anche nell'anonimizzazione completa
PERSONALI_COLLEGATI = ("email", "telefono", "cellulare", "nome_contatto", "email_cliente", "nome_cliente")
# Le copie del nome e dell'azienda della persona in record di altri moduli, decise modello per modello (non ogni campo
# «nome» è il nome di una persona): si svuotano come i campi di PERSONALI_COLLEGATI, e quelle obbligatorie prendono il
# nome che il contatto ha dopo l'anonimizzazione. Il registro delle modifiche di questi record prende il loro nome di
# adesso (_pulisci_registro). I testi liberi restano: oggetto e descrizione dei ticket, titolo e note delle
# opportunità, note delle prenotazioni, messaggi. Gli eventi nati dalle prenotazioni si riscrivono (_riscrivi_eventi).
COPIE_DEL_CONTATTO = {
    "calendario.Prenotazione": ("nome", "societa"),
    "privacy.RichiestaInteressato": ("richiedente",),     # «Chi la fa»
}
PRENOTAZIONI = "calendario.Prenotazione"
SEGNAPOSTO = "Contatto anonimizzato"

# I documenti che la legge chiede di conservare, tra i record legati al contatto con PROTECT, con il filtro di quelli
# che contano (emessi, non le bozze): se il contatto ne ha, l'anonimizzazione è in parte. Ogni relazione PROTECT verso
# il contatto è decisa qui o in NON_DA_CONSERVARE, e un test fallisce se ne compare una nuova.
DA_CONSERVARE = {
    "fatturazione.Fattura.cliente": models.Q(stato="emessa"),          # fatture e note di credito e di debito emesse
    "sdi.FatturaPassiva.fornitore": models.Q(),                         # fatture ricevute
    "magazzino.Consegna.cliente": models.Q(stato="fatto"),             # DDT delle consegne spedite
    "magazzino.Ricevimento.fornitore": models.Q(stato="fatto"),        # merce ricevuta, con il DDT del fornitore
    "fatturazione.DichiarazioneIntento.cliente": models.Q(),            # dichiarazioni d'intento
    "fatturazione.CreditoCliente.cliente": models.Q(),                  # acconti ed eccedenze di pagamento
}
NON_DA_CONSERVARE = {                                    # restano, con ciò che c'è dentro, ma non tengono i dati fiscali
    "vendite.OrdineVendita.cliente",                     # preventivi e ordini
    "acquisti.OrdineAcquisto.fornitore",                 # ordini ai fornitori
    "acquisti.ContrattoQuadro.fornitore",
    "magazzino.Reso.cliente",                            # richieste di reso
    "assistenza.Contratto.cliente",
    "ricorrenti.Canone.cliente",
    "riparazioni.Riparazione.cliente",
    "finanziamenti.Finanziamento.ente",
    "distinte.Mandato.contatto",
}

# Le relazioni nascoste verso il contatto, decise una per una. Quelle non elencate qui, nascoste o no, escono nel file
# e si puliscono tutte allo stesso modo (vedi esporta e _pulisci_collegati).
DOMANDE_PORTALE = "discuss.DomandaPortale.cliente"       # dati della persona: nel file e cancellate (_domande_portale)
CONSEGNE_DIRETTE = "acquisti.OrdineAcquisto.consegna_a"  # ordini del fornitore, con i prezzi d'acquisto: non nel file;
                                                         # si svuotano l'indirizzo copiato e la frase delle note
                                                         # con nome e indirizzo (_pulisci_consegne_dirette)
NASCOSTE_ESCLUSE = {                                     # dati commerciali di un fornitore: né nel file né toccati
    "magazzino.CostoAccessorio.fornitore",               # costi accessori dei ricevimenti
    "flotta.ContrattoVeicolo.fornitore",                 # contratti dei veicoli aziendali
}
NASCOSTE_COME_LE_ALTRE = {                               # i segmenti in cui il contatto è aggiunto o escluso a mano
    "contatti.Segmento.aggiunti",
    "contatti.Segmento.esclusi",
}
NASCOSTE_DECISE = {DOMANDE_PORTALE, CONSEGNE_DIRETTE, *NASCOSTE_ESCLUSE, *NASCOSTE_COME_LE_ALTRE}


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
    scrivi_registrato(c, utente)
    return c


def scrivi_registrato(consenso, utente):
    """Il messaggio tra quelli del contatto, per ogni registrazione: dalla sezione «Privacy», da «Nuovo» e da Ada."""
    chatter.scrivi(consenso.contatto, utente, f"Consenso «{consenso.finalita}» {'dato' if consenso.dato else 'revocato'} "
                                              f"({consenso.get_fonte_display().lower()}).", tipo="sistema")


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


def _molti(obj, campo, contatto):
    """Un molti a molti in avanti (le categorie di un contatto, le etichette di un'opportunità…): la lista dei record
    collegati, ognuno come una chiave esterna. Degli utenti di AdaBox solo i numeri; dei contatti solo quello del file:
    gli altri (gli altri partecipanti a un evento, i membri di un segmento, i fornitori di una gara) sono dati di altri."""
    righe = getattr(obj, campo.name).order_by("pk")
    if campo.related_model is get_user_model():
        return list(righe.values_list("pk", flat=True))
    if campo.related_model is contatto._meta.model:
        righe = righe.filter(pk=contatto.pk)
    return [{"id": r.pk, "descrizione": str(r)} for r in righe]


def _record(obj, contatto):
    """Un record con tutti i suoi campi, anche quelli che non si scrivono a mano (codice, numero, stato, totali, date
    calcolate) e i molti a molti in avanti, ma mai segreti e valori cifrati."""
    dati = {f.name: _collegato(obj, f) if f.is_relation else _valore(f.value_from_object(obj))
            for f in obj._meta.concrete_fields if not SENSIBILE.search(f.name)}
    dati.update({f.name: _molti(obj, f, contatto) for f in obj._meta.many_to_many if not SENSIBILE.search(f.name)})
    return {"tipo": str(obj._meta.verbose_name), "id": obj.pk, "descrizione": str(obj), "dati": dati}


def _relazioni(contatto):
    """Le relazioni verso il contatto, anche quelle nascoste, senza le tabelle di collegamento che Django crea per i
    molti a molti (quelli si trattano dalla loro relazione)."""
    return [rel for rel in contatto._meta.get_fields(include_hidden=True)
            if isinstance(rel, models.ForeignObjectRel) and not rel.related_model._meta.auto_created]


def _chiave(rel):
    return f"{rel.related_model._meta.label}.{rel.field.name}"


def _righe(rel, contatto):
    """I record che citano il contatto in questa relazione: dal modello, perché le relazioni nascoste non hanno un
    accessor sul contatto."""
    return rel.related_model._default_manager.filter(**{rel.field.name: contatto})


def _persone_collegate(rel, contatto):
    """La relazione inversa di «Società»: le persone (e le società controllate) che hanno il contatto come azienda."""
    return rel.related_model is contatto._meta.model


def _utenti_senza_accesso(contatto):
    """Gli utenti esterni del portale del contatto rimasti senza accesso: «Elimina» in «Accessi al portale», Ada o la
    API tolgono l'accesso e portale.segnali disattiva soltanto l'utente, che tiene nome utente, email e nome. Sono
    quello con l'email del contatto come nome utente, cioè quello che un nuovo invito riprenderebbe (portale.inviti),
    e, se il contatto non ha persone collegate, quelli che hanno fatto domande all'assistente del portale con lui come
    cliente (con persone collegate possono essere di una di loro: altri interessati). Mai un utente interno o con un
    accesso. Da chiamare prima di togliere l'email al contatto."""
    if not apps.is_installed("portale"):
        return []
    from portale.inviti import solo_esterno
    criteri = []
    if contatto.email:
        criteri.append(models.Q(username__iexact=contatto.email))
    if apps.is_installed("discuss") and not contatto.persone.exists():
        from discuss.models import DomandaPortale
        criteri.append(models.Q(pk__in=DomandaPortale.objects.filter(cliente=contatto).values("utente")))
    if not criteri:
        return []
    utenti = get_user_model().objects.filter(reduce(operator.or_, criteri), accesso_portale__isnull=True).distinct()
    return [u for u in utenti if solo_esterno(u)]


def _domande_portale(contatto, senza_accesso=None):
    """Le domande della persona all'assistente del portale, con le risposte: quelle fatte con il suo accesso o dal
    suo utente rimasto senza accesso (_utenti_senza_accesso), anche come persona di un'azienda (che allora è il
    «cliente» della domanda), e quelle con lei come cliente fatte da chi non ha più un accesso. Non quelle fatte con
    l'accesso di un altro contatto, come le persone collegate a un'azienda: sono dati di altri."""
    from discuss.models import DomandaPortale
    if not apps.is_installed("portale"):
        return DomandaPortale.objects.filter(cliente=contatto)
    from portale.models import AccessoPortale
    if senza_accesso is None:
        senza_accesso = _utenti_senza_accesso(contatto)
    return DomandaPortale.objects.filter(
        models.Q(utente__in=AccessoPortale.objects.filter(contatto=contatto).values("utente"))
        | models.Q(utente__in=[u.pk for u in senza_accesso])
        | models.Q(cliente=contatto, utente__accesso_portale__isnull=True))


def _senza_risposta(domande):
    """Le domande senza risposta che l'assistente del portale ha scritto per lo staff, con il nome del cliente e la
    domanda («[portale, <cliente>] <domanda>»), quando non ha saputo rispondere a queste domande: sono collegate alla
    domanda da cui nascono (quelle di prima le ha collegate la migrazione discuss.0019)."""
    from discuss.models import DomandaSenzaRisposta
    return DomandaSenzaRisposta.objects.filter(domanda_portale__in=domande)


LIMITE = 500                                             # righe per elenco nel file: oltre, il file lo dice


def _primi(qs, nome, troncati):
    """Le prime LIMITE righe; se ce ne sono di più, in `troncati` il nome dell'elenco con quante sono in tutto."""
    righe = list(qs[:LIMITE + 1])
    if len(righe) > LIMITE:
        troncati[nome] = f"solo i primi {LIMITE} di {qs.count()}"
        righe = righe[:LIMITE]
    return righe


def esporta(contatto):
    """Tutti i dati del contatto, in ogni app, anche dove chi esporta non ha accesso: anagrafica, consensi, i record che
    lo citano, quelli legati uno a uno (coordinate bancarie, condizioni, posizione fiscale) e i messaggi; con le domande
    all'assistente del portale, quelle senza risposta che ne sono nate. Delle persone collegate a un'azienda solo i
    nomi: le loro schede sono dati di altri. Ogni elenco ha al massimo LIMITE righe: quelli più lunghi sono in
    «elenchi_troncati», in cima al file, con quante righe hanno in tutto."""
    collegati, persone, troncati = {}, [], {}
    relazioni = _relazioni(contatto)
    per_modello = Counter(rel.related_model for rel in relazioni)
    for rel in relazioni:
        modello, chiave = rel.related_model, _chiave(rel)
        if modello is Consenso or chiave in NASCOSTE_ESCLUSE or chiave == CONSEGNE_DIRETTE:
            continue
        if _persone_collegate(rel, contatto):
            persone = _primi(_righe(rel, contatto).values_list("nome", flat=True), "persone", troncati)
            continue
        nome = str(modello._meta.verbose_name_plural)
        if rel.hidden and per_modello[modello] > 1:        # es. «segmenti (esclusi a mano)» accanto a «segmenti»
            nome += f" ({rel.field.verbose_name})"
        righe = _primi(_domande_portale(contatto) if chiave == DOMANDE_PORTALE else _righe(rel, contatto), nome, troncati)
        if righe:
            collegati[nome] = [_record(r, contatto) for r in righe]
        if chiave == DOMANDE_PORTALE:
            senza = _senza_risposta(_domande_portale(contatto))
            righe = _primi(senza, str(senza.model._meta.verbose_name_plural), troncati)
            if righe:
                collegati[str(senza.model._meta.verbose_name_plural)] = [_record(r, contatto) for r in righe]
    messaggi = [{"il": m.creato.isoformat(), "tipo": m.get_tipo_display(), "testo": m.corpo, "modifiche": m.modifiche}
                for m in _primi(chatter.messaggi_di(contatto), "messaggi", troncati)]
    dati = {"esportato_il": timezone.now().isoformat()}
    if troncati:
        dati["elenchi_troncati"] = troncati
    dati.update({
        "contatto": _record(contatto, contatto),
        "consensi": [{"finalita": c.finalita.nome, "dato": c.dato, "il": c.il.isoformat(), "come": c.get_fonte_display(),
                      "note": c.note} for c in Consenso.objects.filter(contatto=contatto).select_related("finalita")],
        "collegati": collegati,
        "messaggi": messaggi,
    })
    if persone:
        dati["persone"] = persone
    return dati


def esporta_json(contatto):
    return json.dumps(esporta(contatto), ensure_ascii=False, indent=2, default=str)


# ---------- anonimizzazione

def documenti_da_conservare(contatto):
    """{nome dei record: quanti} dei documenti che la legge chiede di conservare e che citano il contatto (DA_CONSERVARE):
    emessi o ricevuti, non bozze, preventivi, ordini, contratti, riparazioni o finanziamenti."""
    trovati = {}
    for rel in _relazioni(contatto):
        filtro = DA_CONSERVARE.get(_chiave(rel))
        if filtro is not None:
            n = _righe(rel, contatto).filter(filtro).count()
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


def _pulisci_registro(modello, pk, campi):
    """Il registro delle modifiche dei record `pk`, che restano: il nome del record (`oggetto`) diventa quello di adesso
    e spariscono le voci dei `campi` (i campi puliti e quelli che mostrano il nome del contatto di allora), con i loro
    valori di prima; le altre voci restano. Le voci hanno l'etichetta del campo (core.registro): se ne va anche quella
    di un altro campo con la stessa etichetta, come «azienda» delle prenotazioni. Con update(), riga per riga."""
    from core.generici import ct_di
    from core.models import RegistroModifica
    etichette = {str(modello._meta.get_field(c).verbose_name) for c in campi}
    nomi = {o.pk: str(o)[:200] for o in modello._default_manager.filter(pk__in=list(pk))}
    for riga in RegistroModifica.objects.filter(content_type=ct_di(modello), object_id__in=list(nomi)):
        RegistroModifica.objects.filter(pk=riga.pk).update(
            oggetto=nomi[riga.object_id], modifiche=[m for m in riga.modifiche if m.get("campo") not in etichette])


def _riscrivi_eventi(prenotazioni, tolti):
    """Gli eventi del calendario nati dalle prenotazioni: titolo e descrizione si riscrivono come li scrive
    calendario.prenotazioni.prenota, con i valori che restano alla prenotazione dopo la pulizia (il nome che resta al
    contatto, niente email, telefono e azienda) e le sue note, che restano come nella prenotazione. Il registro delle
    modifiche dell'evento perde titolo e descrizione di prima. Con update(), come il resto della pulizia."""
    from calendario.models import Evento
    eventi = []
    for p in prenotazioni.filter(evento__isnull=False).select_related("tipo"):
        prenotato = (f"Prenotato da {p.nome}" + (f" <{p.email}>" if p.email else "")
                     + (f", tel. {p.telefono}" if p.telefono else ""))
        dettagli = "\n".join(r for r in [prenotato, f"Azienda: {p.societa}" if p.societa else "", p.note] if r)
        Evento.objects.filter(pk=p.evento_id).update(titolo=f"{p.tipo.nome}: {p.nome}"[:200], descrizione=dettagli)
        eventi.append(p.evento_id)
    if eventi:
        _pulisci_registro(Evento, eventi, ("titolo", "descrizione"))
        tolti.append(f"titolo e descrizione in {len(eventi)} {Evento._meta.verbose_name_plural}")


def _cancella_legati(modello, righe, contatto, tolti):
    """I record legati uno a uno al contatto (coordinate bancarie, condizioni…) si cancellano, con i loro valori di
    prima nel registro delle modifiche."""
    if _cancella(righe, contatto):
        tolti.append(str(modello._meta.verbose_name))


def _indirizzi_che_restano(contatto):
    """Gli indirizzi che l'anonimizzazione in parte lascia: la sede dell'anagrafica e gli indirizzi di fatturazione,
    scritti come li copia la triangolazione negli ordini ai fornitori (acquisti.triangolazione)."""
    c = contatto
    sede = ", ".join(x for x in (c.indirizzo, f"{c.cap} {c.citta}".strip(), c.provincia,
                                 c.nazione if c.nazione != "IT" else "") if x)
    return [sede, *(str(i) for i in c.indirizzi.filter(tipo="fatturazione"))]


def _pulisci_consegne_dirette(rel, contatto, tolti, parziale, nome):
    """Negli ordini ai fornitori che spediscono direttamente al contatto si svuota l'indirizzo di consegna copiato lì, e
    dalle «Note per il fornitore» si toglie la frase con il nome (`nome`, quello di prima dell'anonimizzazione) e lo
    stesso indirizzo che la triangolazione vi ha scritto, se c'è identica; il resto della nota resta. In parte restano
    la sede e gli indirizzi di fatturazione, con la loro frase, come negli ordini e nelle consegne del contatto, che
    dopo l'anonimizzazione in parte puntano solo a quelli. L'ordine resta collegato al contatto. Con update(), come
    gli altri record puliti qui: il registro delle modifiche non prende i valori di prima."""
    from acquisti.triangolazione import senza_nota_consegna_diretta
    ordini = _righe(rel, contatto).exclude(indirizzo_consegna="")
    if parziale:
        ordini = ordini.exclude(indirizzo_consegna__in=_indirizzi_che_restano(contatto))
    n = 0
    for pk, indirizzo, note in ordini.values_list("pk", "indirizzo_consegna", "note"):
        n += rel.related_model._default_manager.filter(pk=pk).update(
            indirizzo_consegna="", note=senza_nota_consegna_diretta(note, nome, indirizzo))
    if n:
        tolti.append(f"indirizzo di consegna in {n} {rel.related_model._meta.verbose_name_plural}")


def _pulisci_collegati(contatto, tolti, parziale, nome, senza_accesso=()):
    """Nei record non fiscali che citano il contatto si tolgono email, telefoni e nomi copiati (opportunità, ticket,
    prenotazioni, richieste degli interessati: PERSONALI_COLLEGATI e COPIE_DEL_CONTATTO; da chiamare dopo aver salvato
    il contatto, che dà il nome alle copie obbligatorie), e per COPIE_DEL_CONTATTO anche il nome di prima nel loro
    registro delle modifiche e negli eventi nati dalle prenotazioni; nell'anonimizzazione completa si cancellano i
    record legati uno a uno a lui. Le domande all'assistente del portale si cancellano sempre, con le domande senza
    risposta che ne sono nate. Le persone collegate a un'azienda (quelle che l'hanno in «Società») non si toccano: sono
    altri interessati, e restano collegate."""
    for rel in _relazioni(contatto):
        modello, chiave = rel.related_model, _chiave(rel)
        if modello in (Consenso, Anonimizzazione) or chiave in NASCOSTE_ESCLUSE or _persone_collegate(rel, contatto):
            continue
        if chiave == DOMANDE_PORTALE:                      # prima di togliere l'accesso, che dice di chi sono
            domande = _domande_portale(contatto, list(senza_accesso))
            senza = _senza_risposta(domande)               # prima delle domande, con cui se ne andrebbero
            if _cancella(senza, contatto):
                tolti.append(str(senza.model._meta.verbose_name_plural))
            if _cancella(domande, contatto):
                tolti.append(str(modello._meta.verbose_name_plural))
            continue
        if chiave == CONSEGNE_DIRETTE:
            _pulisci_consegne_dirette(rel, contatto, tolti, parziale, nome)
            continue
        if rel.many_to_many:
            # Sulla tabella di collegamento e non con l'accessor: con related_name="+" l'accessor non esiste.
            n, _ = rel.through._default_manager.filter(**{rel.field.m2m_reverse_field_name(): contatto}).delete()
            if n:
                tolti.append(f"collegamenti con {modello._meta.verbose_name_plural}")
            continue
        if getattr(rel, "on_delete", None) is models.PROTECT:
            continue
        righe = _righe(rel, contatto)
        if rel.one_to_one and getattr(rel, "on_delete", None) is models.CASCADE:
            if not parziale:                              # con documenti da conservare servono a loro (es. pagamenti)
                _cancella_legati(modello, righe, contatto, tolti)
            continue
        copie = COPIE_DEL_CONTATTO.get(modello._meta.label, ())
        campi = {f.name: "" if f.blank or f.name in PERSONALI_COLLEGATI else str(contatto)[:f.max_length]
                 for f in modello._meta.concrete_fields if f.name in PERSONALI_COLLEGATI or f.name in copie}
        if campi:
            n = righe.update(**campi)
            if n:
                tolti.append(f"{', '.join(campi)} in {n} {modello._meta.verbose_name_plural}")
        if copie:                           # il contatto e l'evento della prenotazione portano il nome di allora
            nominano = [*campi, rel.field.name, *(["evento"] if modello._meta.label == PRENOTAZIONI else [])]
            _pulisci_registro(modello, righe.values_list("pk", flat=True), nominano)
        if modello._meta.label == PRENOTAZIONI:
            _riscrivi_eventi(righe, tolti)


def _anonimizza_utente_portale(utente_portale, tolti):
    """L'utente del portale: disattivato, senza password né account Google o Microsoft collegati, con email e nomi
    vuoti e un nome utente che non è più la sua email (anonimizzato-<numero>); le righe del registro che ha scritto lui
    (per esempio aprendo una richiesta di assistenza dal portale) portano come autore il nome utente nuovo. Si
    cancellano le sue chat nascoste di Ada con le risposte dell'assistente del portale: i turni restano come righe di
    costo, senza testo (ai.segnali). Mai le chat di altri utenti: l'utente del portale è sempre esterno
    (portale.inviti). L'email si può invitare di nuovo, come un utente nuovo. Il registro si corregge con update(),
    come il resto della pulizia."""
    from django.utils.crypto import get_random_string

    from core.models import RegistroModifica
    from portale.models import IdentitaEsterna
    utente_portale.username = f"anonimizzato-{utente_portale.pk}"
    utente_portale.is_active, utente_portale.email, utente_portale.first_name, utente_portale.last_name = False, "", "", ""
    utente_portale.set_password(get_random_string(32))
    utente_portale.save()
    IdentitaEsterna.objects.filter(utente=utente_portale).delete()
    RegistroModifica.objects.filter(utente=utente_portale).update(utente_nome=utente_portale.get_username())
    if apps.is_installed("ai") and apps.is_installed("discuss"):
        from discuss.portale_assistente import chat_di
        chat = chat_di(utente_portale)
        if chat.exists():
            chat.delete()
            tolti.append("risposte dell'assistente del portale nelle chat di Ada")


def _anonimizza_portale(contatto, tolti, senza_accesso=()):
    """Gli utenti del portale del contatto (_anonimizza_utente_portale): quelli dei suoi accessi, che poi si
    eliminano, e quelli rimasti senza accesso (_utenti_senza_accesso, trovati prima di togliere l'email al contatto).
    Il registro delle modifiche degli accessi non nomina più l'utente: le righe dicono «<nome utente> · <contatto>»,
    e per un accesso già eliminato si riconoscono dal nome utente di prima."""
    from core.generici import ct_di
    from core.models import RegistroModifica
    from portale.models import AccessoPortale
    for a in AccessoPortale.objects.filter(contatto=contatto).select_related("utente"):
        _anonimizza_utente_portale(a.utente, tolti)
        RegistroModifica.objects.filter(content_type=ct_di(a), object_id=a.pk).update(modifiche=[], oggetto=str(a)[:200])
        a.delete()
        tolti.append("accesso al portale")
    for utente_portale in senza_accesso:
        prima = utente_portale.get_username()
        _anonimizza_utente_portale(utente_portale, tolti)
        RegistroModifica.objects.filter(content_type=ct_di(AccessoPortale), oggetto__startswith=f"{prima} · ").update(
            modifiche=[], oggetto=f"{utente_portale.get_username()} · {contatto}"[:200])
        tolti.append("utente del portale rimasto senza accesso")


@transaction.atomic
def anonimizza(contatto, utente=None):
    """Toglie i dati personali del contatto (vedi il docstring del modulo). Irreversibile; restituisce l'Anonimizzazione."""
    if hasattr(contatto, "anonimizzazione"):
        raise ValueError("Questo contatto è già stato anonimizzato.")
    documenti = documenti_da_conservare(contatto)
    parziale = bool(documenti)
    tolti, nome = [], str(contatto)                       # il nome di prima, come lo scrivono le note degli ordini
    senza_accesso = _utenti_senza_accesso(contatto)       # con l'email di prima
    for f in contatto._meta.concrete_fields:
        if f.primary_key or f.name in RESTANO_SEMPRE or (parziale and f.name in DATI_FISCALI):
            continue
        if isinstance(f, (models.CharField, models.TextField, models.EmailField, models.URLField)) and getattr(contatto, f.name):
            if f.name == "nome":
                setattr(contatto, f.name, f"{SEGNAPOSTO} {contatto.pk}")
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
    _pulisci_collegati(contatto, tolti, parziale, nome, senza_accesso)
    if apps.is_installed("portale"):
        _anonimizza_portale(contatto, tolti, senza_accesso)
    from core import allegati
    from core.models import Messaggio
    for allegato in allegati.di(contatto):
        allegato.file.delete(save=False)
        allegato.delete()
    messaggi = chatter.messaggi_di(contatto).exclude(tipo=Messaggio.SISTEMA)
    if messaggi.update(corpo="[anonimizzato]", autore_email=""):
        tolti.append("testo dei messaggi")
    Messaggio.objects.filter(pk__in=chatter.messaggi_di(contatto).filter(tipo=Messaggio.TRACCIAMENTO).values("pk")).update(modifiche=[])
    if Consenso.objects.filter(contatto=contatto).exclude(note="").update(note=""):    # prima delle revoche, con la loro nota
        tolti.append("note dei consensi")
    for finalita, ultimo in stato_consensi(contatto):
        if ultimo is not None and ultimo.dato:
            Consenso.objects.create(azienda=contatto.azienda, contatto=contatto, finalita=finalita, dato=False,
                                    fonte="persona", note="revocato con l'anonimizzazione", registrato_da=utente)
    _pulisci_registro(Consenso, Consenso.objects.filter(contatto=contatto).values_list("pk", flat=True),
                      ("note", "contatto"))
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
