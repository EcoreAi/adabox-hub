import datetime
import secrets
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.mixins import AziendaMixin


class PoliticaSLA(models.Model):
    """Tempi di un contratto: prima risposta e risoluzione per priorità, in ore lavorative o sulle 24 ore."""
    nome = models.CharField("nome", max_length=80, unique=True)
    risposta_urgente = models.PositiveIntegerField("prima risposta, urgente (ore)", default=1)
    risposta_alta = models.PositiveIntegerField("prima risposta, alta (ore)", default=4)
    risposta_media = models.PositiveIntegerField("prima risposta, media (ore)", default=8)
    risposta_bassa = models.PositiveIntegerField("prima risposta, bassa (ore)", default=16)
    risoluzione_urgente = models.PositiveIntegerField("risoluzione, urgente (ore)", default=8)
    risoluzione_alta = models.PositiveIntegerField("risoluzione, alta (ore)", default=24)
    risoluzione_media = models.PositiveIntegerField("risoluzione, media (ore)", default=40)
    risoluzione_bassa = models.PositiveIntegerField("risoluzione, bassa (ore)", default=80)
    ore_lavorative = models.BooleanField("conta solo le ore lavorative", default=True)
    inizio_giornata = models.TimeField("inizio della giornata", default=datetime.time(9, 0))
    fine_giornata = models.TimeField("fine della giornata", default=datetime.time(18, 0))
    giorni = models.CharField("giorni lavorativi", max_length=20, default="0,1,2,3,4",
                              help_text="0 = lunedì … 6 = domenica, separati da virgole")

    class Meta:
        verbose_name = "politica SLA"
        verbose_name_plural = "politiche SLA"
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def ore(self, tipo, priorita):
        return getattr(self, f"{tipo}_{priorita}")

    def elenco_giorni(self):
        return {int(g) for g in self.giorni.split(",") if g.strip().isdigit() and 0 <= int(g) <= 6}

    def clean(self):
        """«Giorni lavorativi»: numeri da 0 a 6 separati da virgole, almeno uno; la «Fine della giornata» dopo
        l'«Inizio». Senza questi controlli la politica contava da lunedì a venerdì o tutte le ore, senza dirlo."""
        errori = {}
        voci = [g.strip() for g in (self.giorni or "").split(",") if g.strip()]
        sbagliati = [g for g in voci if not (g.isdigit() and 0 <= int(g) <= 6)]
        if sbagliati:
            errori["giorni"] = (f"Non sono giorni: {', '.join(sbagliati)}. Scrivi numeri da 0 (lunedì) a 6 "
                                "(domenica), separati da virgole.")
        elif not voci:
            errori["giorni"] = "Scrivi almeno un giorno: da 0 (lunedì) a 6 (domenica), separati da virgole."
        if self.ore_lavorative and self.inizio_giornata and self.fine_giornata \
                and self.fine_giornata <= self.inizio_giornata:
            errori["fine_giornata"] = "La fine della giornata deve venire dopo l'inizio."
        if errori:
            raise ValidationError(errori)


class Contratto(AziendaMixin):
    """Il contratto di assistenza di un cliente: la sua politica SLA, per un periodo."""
    nome = models.CharField("nome", max_length=120, help_text="es. Premium 2026")
    cliente = models.ForeignKey("contatti.Contatto", on_delete=models.PROTECT, related_name="contratti_assistenza",
                                verbose_name="cliente")
    politica = models.ForeignKey(PoliticaSLA, on_delete=models.PROTECT, verbose_name="politica SLA")
    inizio = models.DateField("dal", default=datetime.date.today)
    fine = models.DateField("al", null=True, blank=True, help_text="vuoto = senza scadenza")
    attivo = models.BooleanField("attivo", default=True)
    note = models.TextField("note", blank=True)
    ore_incluse = models.DecimalField("monte ore incluso", max_digits=8, decimal_places=2, default=0,
                                      help_text="ore comprese nel contratto; 0 = nessun monte ore, si fattura tutto")
    monte_avvisato = models.PositiveSmallIntegerField("avviso sul monte ore mandato al", default=0, editable=False)

    class Meta(AziendaMixin.Meta):
        verbose_name = "contratto"
        verbose_name_plural = "contratti"
        ordering = ["cliente__nome", "-inizio"]

    def __str__(self):
        return f"{self.nome} · {self.cliente}"

    def valido(self, giorno=None):
        """Attivo e con il giorno (di partenza oggi) tra «Dal» e «Al»."""
        giorno = giorno or timezone.localdate()
        return self.attivo and self.inizio <= giorno and (self.fine is None or self.fine >= giorno)

    @classmethod
    def valido_per(cls, contatto, giorno=None):
        """Il contratto valido oggi del cliente (o dell'azienda della persona)."""
        if contatto is None:
            return None
        giorno = giorno or timezone.localdate()
        clienti = [contatto.pk] + ([contatto.societa_id] if contatto.societa_id else [])
        return (cls.objects.filter(cliente__in=clienti, attivo=True, inizio__lte=giorno)
                .filter(models.Q(fine__isnull=True) | models.Q(fine__gte=giorno))
                .select_related("politica").order_by("-inizio").first())


def _chiave():
    return secrets.token_urlsafe(18)


def sito_valido(indirizzo):
    """L'origine di un sito, come «https://app.cliente.it» o «http://localhost:8080»: schema, nome, porta facoltativa."""
    if any(c.isspace() for c in indirizzo):
        return False
    try:
        parti = urlsplit(indirizzo)
        parti.port                                       # una porta non numerica solleva ValueError
    except ValueError:
        return False
    return (parti.scheme in ("http", "https") and bool(parti.hostname) and not parti.username and not parti.password
            and parti.path in ("", "/") and not parti.query and not parti.fragment and "?" not in indirizzo
            and "#" not in indirizzo)


class Supporto(AziendaMixin):
    """L'assistenza di un progetto: chi riceve i ticket, con quale contratto, da quali siti arriva il widget."""
    progetto = models.OneToOneField("progetti.Progetto", on_delete=models.CASCADE, related_name="supporto",
                                    verbose_name="progetto")
    team = models.ForeignKey("helpdesk.Team", on_delete=models.SET_NULL, null=True, blank=True, verbose_name="team")
    responsabile = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="+", verbose_name="responsabile dell'assistenza",
                                     help_text="riceve i ticket; vuoto = il membro del team con meno ticket aperti")
    contratto = models.ForeignKey(Contratto, on_delete=models.SET_NULL, null=True, blank=True,
                                  verbose_name="contratto", help_text="vuoto = il contratto valido del cliente")
    chiave = models.CharField("chiave del widget", max_length=40, unique=True, default=_chiave, editable=False)
    domini = models.TextField("siti ammessi per il widget", blank=True,
                              help_text="uno per riga, es. https://app.cliente.it; vuoto = widget spento")
    attivo = models.BooleanField("attivo", default=True)

    class Meta(AziendaMixin.Meta):
        verbose_name = "supporto di un progetto"
        verbose_name_plural = "supporto dei progetti"
        ordering = ["progetto__nome"]

    def __str__(self):
        return f"Supporto · {self.progetto}"

    def elenco_domini(self):
        return [d.strip().rstrip("/").lower() for d in self.domini.splitlines() if d.strip()]

    def clean(self):
        """Ogni sito ammesso è l'inizio di un indirizzo, come lo manda il browser: https:// (o http://), il nome e, se
        serve, la porta; niente pagine, parametri o spazi. Altrimenti il widget risponde «sito non ammesso»."""
        sbagliati = [d for d in self.elenco_domini() if not sito_valido(d)]
        if sbagliati:
            raise ValidationError({"domini": f"Non sono indirizzi di un sito: {', '.join(sbagliati)}. Scrivi solo "
                                             "l'inizio dell'indirizzo, per esempio https://app.cliente.it, uno per riga."})

    def contratto_valido(self, giorno=None):
        """Il contratto scritto nel supporto, se è valido (attivo e nel suo periodo); altrimenti quello valido del
        cliente del progetto. Lo usano le scadenze SLA e il monte ore delle Commesse."""
        if self.contratto_id and self.contratto.valido(giorno):
            return self.contratto
        return Contratto.valido_per(self.progetto.cliente, giorno)


class DatiTicket(models.Model):
    """Quello che l'assistenza aggiunge a un ticket: progetto, compito, tipo, canale, dati tecnici, prima risposta."""
    BUG, RICHIESTA, DOMANDA = "bug", "richiesta", "domanda"
    TIPI = [(BUG, "Problema (bug)"), (RICHIESTA, "Richiesta di modifica"), (DOMANDA, "Domanda")]
    WIDGET, PORTALE, EMAIL, INTERNO = "widget", "portale", "email", "interno"
    CANALI = [(WIDGET, "Widget nell'applicazione"), (PORTALE, "Portale clienti"), (EMAIL, "Email"),
              (INTERNO, "Inserito internamente")]
    ticket = models.OneToOneField("helpdesk.Ticket", on_delete=models.CASCADE, related_name="assistenza",
                                  verbose_name="ticket")
    progetto = models.ForeignKey("progetti.Progetto", on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="ticket_assistenza", verbose_name="progetto")
    compito = models.ForeignKey("progetti.Compito", on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="ticket_assistenza", verbose_name="compito di sviluppo")
    tipo = models.CharField("tipo", max_length=10, choices=TIPI, default=BUG)
    canale = models.CharField("canale", max_length=8, choices=CANALI, default=INTERNO)
    tecnici = models.JSONField("dati tecnici", default=dict, blank=True,
                               help_text="pagina, browser, schermo, versione dell'applicazione, errori")
    scadenza_risposta = models.DateTimeField("scadenza della prima risposta", null=True, blank=True)
    risposta_il = models.DateTimeField("prima risposta", null=True, blank=True)

    class Meta:
        verbose_name = "dati di assistenza"
        verbose_name_plural = "dati di assistenza"

    def __str__(self):
        return f"Assistenza · {self.ticket}"
