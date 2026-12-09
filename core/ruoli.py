"""Ruoli: che cosa può fare una persona in ogni modulo, tradotto nei gruppi Django dei moduli.

Un ruolo ha un livello di partenza (nessuno, lettura, lavoro, responsabile) e può cambiarlo modulo per modulo; una
persona ha un ruolo e, se serve, le sue eccezioni. Un ruolo «tecnico» rende superutente (Global Admin), uno che
«amministra» dà dal front utenti, ruoli, applicazioni e impostazioni (Admin). Da questi si ricavano i gruppi: «lavoro» sono i gruppi di base del
modulo (Utente, Operatore, Venditore…), «responsabile» tutti i suoi gruppi, «lettura» un gruppo con i soli permessi di
vista dei gruppi di base, che il kernel crea per lui se il modulo non lo dichiara (viste_di_lettura): non vede più di
«lavoro». I gruppi «… / Chiosco» sono per un tablet (il chiosco delle timbrature, quello della reception): «lavoro» non
li riceve, li dà il livello «Solo chiosco», che si sceglie solo nei moduli che ne hanno uno (livelli_del_modulo).
Chi non ha un ruolo resta com'era: i suoi gruppi non si toccano.
I dipartimenti restringono: in un'app fuori dai dipartimenti della persona il livello diventa «nessuno», salvo
un'eccezione per lei (vedi core.dipartimenti)."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db.models import Q

from . import dipartimenti
from .models import Ruolo
from .registry import groups, modules

NESSUNO, LETTURA, LAVORO, RESPONSABILE, CHIOSCO = "nessuno", "lettura", "lavoro", "responsabile", "chiosco"
LIVELLI = Ruolo.LIVELLI
ETICHETTE = {**dict(LIVELLI), CHIOSCO: "Solo chiosco"}
ALTI = ("/ Responsabile", "/ Amministratore", "/ Gestore")       # i gruppi che il livello «Lavoro» non riceve
FINE_CHIOSCO = "/ Chiosco"                                       # i gruppi per un tablet: solo «Solo chiosco» e Responsabile
PIATTAFORMA = "Piattaforma / Amministratore"
PERMESSI_PIATTAFORMA = ["core.*", "auth.view_user", "auth.add_user", "auth.change_user", "auth.view_group"]


def _permessi(codici):
    if not codici:
        return Permission.objects.none()
    filtro = Q(*[Q(content_type__app_label=a, codename=c) for a, c in (p.split(".", 1) for p in codici)], _connector=Q.OR)
    return Permission.objects.filter(filtro)


def gruppi_chiosco(manifest):
    """I gruppi «… / Chiosco» del modulo: quelli da dare a un tablet, non alle persone che lavorano nell'app."""
    return {n for n in manifest.groups if n.endswith(FINE_CHIOSCO)}


def livelli_del_modulo(manifest):
    """[(codice, etichetta)] dei livelli che si scelgono in un modulo: quelli di sempre, più «Solo chiosco» se il modulo
    ha un chiosco. Il livello di partenza di un ruolo (per tutti i moduli) non può essere «Solo chiosco»."""
    if not gruppi_chiosco(manifest):
        return list(LIVELLI)
    return [LIVELLI[0], (CHIOSCO, ETICHETTE[CHIOSCO]), *LIVELLI[1:]]


def ammesso(livello, manifest):
    return livello in dict(livelli_del_modulo(manifest))


def nome_lettura(manifest):
    proprio = [n for n in manifest.groups if n.endswith("/ Lettura")]
    return proprio[0] if proprio else f"{manifest.name} / Lettura"


def viste_di_lettura(manifest):
    """I permessi di vista del gruppo «Lettura» che costruisce il kernel: quelli che danno i gruppi di base del modulo
    (il livello «Lavoro»), così «Sola lettura» non vede più di «Lavoro»; ciò che il modulo dà solo ai gruppi alti
    (Responsabile, Amministratore, Gestore) resta loro, e i gruppi del chiosco non contano. Un modulo con i soli gruppi alti dà tutte le viste dei suoi
    modelli e dei suoi gruppi, come prima del 2026-12-02."""
    base = [n for n in manifest.groups if not n.endswith((*ALTI, FINE_CHIOSCO))]
    codici = set()
    for nome in base or list(manifest.groups):
        for perm in manifest.groups[nome]:
            codici |= {c for c in groups.espandi(perm) if c.split(".", 1)[1].startswith("view_")}
    if not base:
        codici |= {f"{p.content_type.app_label}.{p.codename}" for p in Permission.objects.filter(
            content_type__app_label=manifest.slug, codename__startswith="view_").select_related("content_type")}
    return codici


def gruppi_del_kernel(manifest):
    """Il gruppo «Lettura» del modulo, se non lo dichiara lui (vedi viste_di_lettura). [nome del gruppo] o [] se non c'è
    niente da vedere."""
    if any(n.endswith("/ Lettura") for n in manifest.groups):
        return []
    codici = viste_di_lettura(manifest)
    if not codici:
        return []
    gruppo, _ = Group.objects.get_or_create(name=nome_lettura(manifest))
    gruppo.permissions.set(_permessi(codici))
    return [gruppo.name]


def ricostruisci_letture():
    """Ricostruisce i gruppi «… / Lettura» di tutti i moduli attivi con la regola di oggi e riallinea chi ha un ruolo:
    dopo un aggiornamento del kernel, che può cambiare la regola senza che cambi la versione dei moduli. I nomi dei
    gruppi cambiati."""
    cambiati = []
    for _, manifest in sorted(modules.manifests_attivi().items()):
        if not manifest.groups or any(n.endswith("/ Lettura") for n in manifest.groups):
            continue
        nome = nome_lettura(manifest)
        prima = set(Permission.objects.filter(group__name=nome).values_list("pk", flat=True))
        gruppi_del_kernel(manifest)
        if set(Permission.objects.filter(group__name=nome).values_list("pk", flat=True)) != prima:
            cambiati.append(nome)
    applica_a_tutti()
    return cambiati


def gruppo_piattaforma():
    gruppo, _ = Group.objects.get_or_create(name=PIATTAFORMA)
    gruppo.permissions.set(_permessi({c for perm in PERMESSI_PIATTAFORMA for c in groups.espandi(perm)}))
    return gruppo


def aggiorna_piattaforma(**kwargs):
    """Dopo un migrate: i permessi nuovi del kernel (es. quelli dei dipartimenti) arrivano subito agli Admin."""
    from django.db import DatabaseError
    try:
        if Group.objects.filter(name=PIATTAFORMA).exists():
            gruppo_piattaforma()
    except DatabaseError:
        pass


def gruppi_per_livello(manifest, livello):
    nomi = list(manifest.groups)
    if livello == RESPONSABILE:
        return set(nomi)
    if livello == CHIOSCO:
        return gruppi_chiosco(manifest)
    if livello == LAVORO:
        persone = [n for n in nomi if not n.endswith(FINE_CHIOSCO)]
        return {n for n in persone if not n.endswith(ALTI)} or set(persone)
    if livello == LETTURA:
        nome = nome_lettura(manifest)
        if not Group.objects.filter(name=nome).exists() and not gruppi_del_kernel(manifest):
            return set()
        return {nome}
    return set()


def livello_di(profilo, slug):
    """Il livello effettivo in un modulo: l'eccezione della persona, poi quella del ruolo, poi la base del ruolo. None senza ruolo."""
    if slug in profilo.eccezioni:
        return profilo.eccezioni[slug]
    if profilo.ruolo_id is None:
        return None
    return profilo.ruolo.livelli.get(slug, profilo.ruolo.livello_base)


def livello_effettivo(profilo, slug, consentite=dipartimenti.NESSUN_LIMITE):
    """(livello, fuori): il livello con i dipartimenti, e vero se è «nessuno» solo perché l'app è fuori dai suoi
    dipartimenti. `consentite` le app dei suoi dipartimenti (dipartimenti.del_profilo). None senza ruolo."""
    livello = livello_di(profilo, slug)
    if livello is None or livello == NESSUNO or dipartimenti.dentro(slug, consentite, profilo.eccezioni):
        return livello, False
    return NESSUNO, True


def livello_dai_gruppi(nomi, manifest):
    """Per chi non ha un ruolo: il livello che i suoi gruppi fanno pensare (serve alla matrice). Il gruppo «… / Lettura»
    che un modulo dichiara accanto ai suoi gruppi di base (Commesse) vale «Sola lettura», non «Lavoro»."""
    tutti, chiosco = set(manifest.groups), gruppi_chiosco(manifest)
    alti = {n for n in tutti if n.endswith(ALTI)}
    if nomi & alti or (tutti and tutti <= nomi):
        return RESPONSABILE
    persone = tutti - chiosco - {nome_lettura(manifest)}
    if nomi & ((persone - alti) or persone):
        return LAVORO
    if nome_lettura(manifest) in nomi:
        return LETTURA
    if nomi & chiosco:
        return CHIOSCO
    return NESSUNO


def moduli_gestibili(anche_spenti=False):
    """[(slug, manifest)] dei moduli installati che hanno dei gruppi: quelli su cui un ruolo decide."""
    spenti = set() if anche_spenti else modules.disattivati()
    return [(slug, m) for slug, m in modules.manifests_attivi().items() if m.groups and slug not in spenti]


def applica(utente):
    """Riallinea i gruppi dell'utente al suo ruolo e alle sue eccezioni; i gruppi che non c'entrano restano. Vero se ha cambiato qualcosa."""
    from .signals import crea_profilo
    profilo = crea_profilo(utente)
    if profilo.ruolo_id is None and not profilo.eccezioni:
        return False
    gestiti, voluti = set(), set()
    consentite = dipartimenti.del_profilo(profilo)
    for slug, m in moduli_gestibili(anche_spenti=True):
        livello, _ = livello_effettivo(profilo, slug, consentite)
        if livello is None:
            continue                                 # senza ruolo si toccano solo i moduli con un'eccezione
        gestiti |= set(m.groups) | {nome_lettura(m)}
        voluti |= gruppi_per_livello(m, livello)
    tecnico = bool(profilo.ruolo_id and profilo.ruolo.tecnico)
    amministra = tecnico or bool(profilo.ruolo_id and profilo.ruolo.amministra)
    if profilo.ruolo_id:
        gestiti.add(PIATTAFORMA)
    if amministra:
        gruppo_piattaforma()
        voluti.add(PIATTAFORMA)
    attuali = set(utente.groups.values_list("name", flat=True))
    nuovi = (attuali - gestiti) | voluti
    cambiato = nuovi != attuali
    if cambiato:
        utente.groups.set(Group.objects.filter(name__in=nuovi))
    if profilo.ruolo_id:                                 # con un ruolo, superutente e staff li decide il ruolo
        campi = []
        if utente.is_superuser != tecnico:
            utente.is_superuser, campi = tecnico, [*campi, "is_superuser"]
        if utente.is_staff != tecnico:                   # l'admin di Django è solo del ruolo tecnico: Admin lavora dal front
            utente.is_staff, campi = tecnico, [*campi, "is_staff"]
        if campi:
            utente.save(update_fields=campi)
            cambiato = True
    return cambiato


def applica_a_tutti():
    """Dopo l'installazione o l'aggiornamento di un modulo: i gruppi nuovi vanno a chi ha un ruolo. Quanti utenti sono cambiati."""
    return sum(applica(u) for u in get_user_model().objects.filter(is_active=True).select_related("profilo", "profilo__ruolo"))


def applica_al_ruolo(ruolo):
    return sum(applica(u) for u in get_user_model().objects.filter(profilo__ruolo=ruolo).select_related("profilo", "profilo__ruolo"))


def predefinito():
    return Ruolo.objects.filter(predefinito=True).first()
