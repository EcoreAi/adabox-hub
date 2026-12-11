"""Chi può che cosa con le regole. Chi scrive una regola sceglie solo tra i tipi di record che vede, e cambia campi,
assegna o preme pulsanti solo dove potrebbe farlo lui dalla scheda; alla esecuzione il motore ripete gli stessi
controlli con chi ha salvato la regola per ultimo (automazioni.motore). Le regole sono quelle delle pagine: app accesa,
nei dipartimenti della persona e valida per l'azienda (come core.middleware), poi i permessi della vista."""
from core import regole as regole_campi

from . import catalogo


def apre_vista(vista, richiesta, spenti=None):
    """Chi fa la richiesta apre la vista dalle pagine: l'app è accesa, è nei suoi dipartimenti e vale per l'azienda, e
    lui ha il permesso di vederla (licenza delle funzioni compresa). `spenti`: modules.disattivati(), se già letto."""
    from core import dipartimenti
    from core.registry import modules
    utente = richiesta.user
    if vista.modulo in (modules.disattivati() if spenti is None else spenti):
        return False
    if not utente.is_superuser and not dipartimenti.ammessa(utente, vista.modulo):
        return False
    return modules.per_azienda(vista.modulo, richiesta.azienda, utente) and vista.has_view_permission(richiesta)


def vede_tipo(dominio, richiesta, spenti=None):
    vista = catalogo.vista_di(dominio)
    return vista is not None and apre_vista(vista, richiesta, spenti)


def domini_visibili(richiesta):
    """{codice: Dominio} dei tipi di record su cui chi scrive può fare regole: quelli delle viste che apre."""
    from core.registry import modules
    spenti = modules.disattivati()
    return {c: d for c, d in catalogo.domini().items() if vede_tipo(d, richiesta, spenti)}


def vede_record(vista, richiesta, record):
    """Vede il record come se aprisse la sua scheda: la vista, le regole sulle righe del ruolo, il permesso sul record."""
    return (apre_vista(vista, richiesta) and vista.get_queryset(richiesta).filter(pk=record.pk).exists()
            and vista.has_view_permission(richiesta, record))


def chi_vede(richiesta, elenco=()):
    """Per gli elenchi (Storico, «Ultime esecuzioni», record in attesa): una funzione che dice se chi chiede vede un
    record, come vede_record, oppure, per un record che non c'è più, il suo tipo (modello). Ogni vista si apre una
    volta sola; per i record di `elenco` (quelli della pagina) le regole sulle righe si leggono con una query per tipo
    di record, non una per record."""
    from collections import defaultdict

    from core.viste import registry
    aperte, letti = {}, {}

    def apre(modello):
        vista = registry.per_modello(modello) if modello is not None else None
        if vista is not None and modello not in aperte:
            aperte[modello] = apre_vista(vista, richiesta)
        return vista if vista is not None and aperte[modello] else None

    per_tipo = defaultdict(set)
    for record in elenco:
        if record is not None:
            per_tipo[type(record)].add(record.pk)
    for modello, chiavi in per_tipo.items():
        if (vista := apre(modello)) is not None:
            righe = vista.get_queryset(richiesta).filter(pk__in=chiavi)
            letti[modello] = chiavi, set(righe.values_list("pk", flat=True))

    def nelle_righe(vista, record):
        chiavi, viste = letti.get(type(record), ((), ()))
        if record.pk in chiavi:
            return record.pk in viste
        return vista.get_queryset(richiesta).filter(pk=record.pk).exists()

    def vede(record, modello=None):
        if record is None:
            return apre(modello) is not None
        vista = apre(type(record))
        return vista is not None and nelle_righe(vista, record) and vista.has_view_permission(richiesta, record)
    return vede


def campi_fermi(vista, richiesta):
    """I campi che il ruolo di chi chiede ha nascosti o in sola lettura in quella vista (core.regole)."""
    return regole_campi.nascosti(vista, richiesta) | regole_campi.bloccati(vista, richiesta)


def _modifica_tipo(dominio, richiesta):
    vista = catalogo.vista_di(dominio)
    return vista if vista is not None and vista.has_change_permission(richiesta) else None


def modificabili(dominio, richiesta):
    """I campi di «Cambia un campo» per chi scrive: nessuno se non modifica quel tipo di record, e mai quelli che il suo
    ruolo ha nascosti o in sola lettura."""
    vista = _modifica_tipo(dominio, richiesta)
    if vista is None:
        return []
    fermi = campi_fermi(vista, richiesta)
    return [m for m in catalogo.modificabili(dominio) if m[0] not in fermi]


def assegnabile(dominio, richiesta):
    vista = _modifica_tipo(dominio, richiesta) if dominio.assegna else None
    return vista is not None and dominio.assegna not in campi_fermi(vista, richiesta)


def bottoni(dominio, richiesta):
    """I pulsanti di «Premi un bottone» per chi scrive: quelli che lui stesso può usare nella scheda, tranne quelli che
    prima di partire chiedono un testo (un motivo, una conferma): la regola li premerebbe senza."""
    from core.viste.azioni import chiede_testo
    vista = _modifica_tipo(dominio, richiesta)
    if vista is None:
        return []
    return [(n, e) for n, e in catalogo.bottoni(dominio)
            if vista.permesso_metodo(richiesta, getattr(vista, n)) and not chiede_testo(getattr(vista, n))]
