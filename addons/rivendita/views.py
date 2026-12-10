from django.db import transaction
from django.utils import timezone

from core import chatter
from core.models import Messaggio
from core.viste import ModelView, register
from core.viste.azioni import NonRiuscito, testo

from .models import ConsumoAI, Istanza, ModuloVendibile, Pacchetto, Piano, Richiesta, Suite

ELENCO_MASSIMO = 5                # quanti nomi elencare nei motivi per cui non si elimina, poi «e altri N»


def _elenco(nomi, altri="altri"):
    """«Rossi Srl, Bianchi Spa e Verdi Snc»; oltre ELENCO_MASSIMO nomi, «… e altri 4» (o «altre», per le istanze)."""
    nomi = [str(n) for n in nomi]
    if len(nomi) > ELENCO_MASSIMO:
        return f"{', '.join(nomi[:ELENCO_MASSIMO])} e {altri} {len(nomi) - ELENCO_MASSIMO}"
    return " e ".join([", ".join(nomi[:-1]), nomi[-1]]) if len(nomi) > 1 else "".join(nomi)


def _uno_o_piu(n, uno, piu):
    return f"{n} {uno if n == 1 else piu}"


@register
class IstanzeView(ModelView):
    model = Istanza
    api = False                   # contiene segreti o credenziali: niente API
    slug = "istanze"
    list_display = ["cliente", "piano", "canone", "scadenza", "ultimo_contatto", "utenti_attivi", "ospitata", "attiva"]
    list_filter = ["piano", "ospitata", "attiva", "scadenza"]
    search_fields = ["cliente", "email", "url"]
    form_layout = [("Cliente", [("cliente", "email"), ("url", "ospitata")]),
                   ("Licenza", [("piano", "scadenza"), ("utenti", "grazia_giorni"), "suite", "moduli_extra", "funzioni_extra", "attiva"]),
                   ("Assistente AI (vuoto = come il piano)", [("ai_formula", "ai_ricarico"), ("ai_quota_utente", "ai_quota_istanza"),
                                                              "ai_quota_voce"]),
                   ("Stato", [("ultimo_contatto", "utenti_attivi"), "moduli_presenti", "codice"]), ("Note", ["note"])]
    readonly_fields = ["ultimo_contatto", "utenti_attivi", "moduli_presenti", "codice"]
    list_group_by = ["piano", "ospitata", "scadenza:mese"]
    chatter = True
    tracked_fields = ["piano", "scadenza", "utenti", "attiva", "ai_formula"]
    buttons = ["genera_token"]

    def col_canone(self, obj):
        return f"{obj.canone_mese():.2f} €"
    col_canone.short_description = "Canone al mese"

    def col_moduli_presenti(self, obj):
        """I moduli installati sull'istanza con la loro versione, come li ha riferiti all'ultimo contatto."""
        moduli = obj.moduli_presenti if isinstance(obj.moduli_presenti, dict) else {}
        return ", ".join(f"{slug} {versione}" for slug, versione in sorted(moduli.items())) or "—"
    col_moduli_presenti.short_description = "Moduli presenti"

    def genera_token(self, request, obj):
        """Prima di partire la pagina chiede conferma (con `chiede_testo` il kernel apre la sua finestra): il token di
        prima smette subito di valere. Nei messaggi della scheda resta chi l'ha generato e perché, mai il token."""
        perche = testo(request)
        with transaction.atomic():               # senza la nota il token non cambia: chi lo genera lo vede sempre
            token = obj.nuovo_token()
            chatter.scrivi(obj, request.user, "Generato un token nuovo: quello di prima non vale più."
                           + (f" Perché: {perche}" if perche else ""), tipo=Messaggio.NOTA)
        return (f"Token di {obj.cliente}: {token} (si vede solo adesso: consegnalo a chi configura l'istanza del "
                "cliente; quello di prima non vale più).")
    genera_token.short_description = "Genera il token"
    genera_token.chiede_testo = ("Se l'istanza ha già un token, quello smette subito di funzionare e l'istanza del "
                                 "cliente va riconfigurata con il token nuovo: fino ad allora resta scollegata dal "
                                 "portale (non riceve rinnovi né moduli, non manda richieste né consumi). Perché lo "
                                 "generi? (facoltativo)")
    genera_token.rischio = "irreversibile"
    genera_token.ai = False

    def motivo_non_eliminabile(self, request, obj):
        """Un'istanza con consumi AI o richieste non si elimina: se ne andrebbero con lei, anche i mesi ancora da
        fatturare. Per chiuderla si spegne «Attiva». La leggono la pagina «Elimina» e Ada (le istanze non hanno API)."""
        consumi, richieste = obj.consumi_ai.count(), obj.richieste.count()
        if not consumi and not richieste:
            return None
        cosa = " e ".join(c for c in (consumi and _uno_o_piu(consumi, "mese di consumi AI", "mesi di consumi AI"),
                                      richieste and _uno_o_piu(richieste, "richiesta", "richieste")) if c)
        return (f"Questa istanza non si elimina: ha {cosa}, che se ne andrebbe{'' if consumi + richieste == 1 else 'ro'} "
                "con lei. Per chiuderla, con «Modifica» togli la spunta ad «Attiva»: il portale smette di risponderle e i "
                "suoi dati restano.")


@register
class RichiesteView(ModelView):
    model = Richiesta
    slug = "richieste"
    list_display = ["creata", "istanza", "nome", "tipo", "utente", "stato"]
    list_filter = ["stato", "tipo", "istanza"]
    search_fields = ["nome", "slug", "nota"]
    form_layout = [("Richiesta", [("istanza", "nome"), ("tipo", "utente"), "creata", "nota", ("stato", "decisa_il"), "decisa_da"])]
    readonly_fields = ["istanza", "nome", "tipo", "utente", "creata", "nota", "stato", "decisa_il", "decisa_da"]
    list_group_by = ["stato", "istanza", "nome"]
    buttons = ["approva", "gestita", "rifiuta"]
    chatter = True
    tracked_fields = ["stato"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        """Niente «Modifica»: i campi arrivano dal cliente e la richiesta si decide con i pulsanti (che chiedono il
        permesso di modifica, come sempre)."""
        return False if obj is not None else super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        """Le richieste non si eliminano, si rifiutano: l'istanza del cliente chiude la sua solo con l'esito."""
        return False

    def get_buttons(self, request, obj):
        if obj.stato != Richiesta.NUOVA:
            return []
        fuori = "approva" if obj.tipo == Richiesta.DEMO else "gestita"     # una demo non entra in licenza
        return [(n, e) for n, e in super().get_buttons(request, obj) if n != fuori]

    def _decidi(self, request, obj, stato, esito):
        """Segna la decisione; la nota scritta nella finestra del pulsante resta tra i messaggi della richiesta."""
        obj.stato, obj.decisa_il, obj.decisa_da = stato, timezone.now(), request.user
        obj.save(update_fields=["stato", "decisa_il", "decisa_da"])
        if nota := testo(request):
            chatter.scrivi(obj, request.user, f"{esito}. Nota: {nota}", tipo=Messaggio.NOTA)

    def gestita(self, request, obj):
        with transaction.atomic():
            self._decidi(request, obj, Richiesta.APPROVATA, "Demo gestita")
        return (f"Demo di {obj.nome} per {obj.istanza} segnata come gestita: alla prossima sincronizzazione il cliente "
                "può chiederne un'altra.")
    gestita.short_description = "Demo gestita"
    gestita.chiede_testo = ("La richiesta di demo si chiude e, alla prossima sincronizzazione, il cliente può chiederne "
                            "un'altra. La licenza non cambia. Una nota per i messaggi della richiesta? (facoltativa)")

    def approva(self, request, obj):
        if obj.tipo == Richiesta.SUITE:
            suite = Suite.objects.filter(slug=obj.slug).first()
            if suite is None:
                raise NonRiuscito(f"La suite {obj.slug} non è più in vendita.")
            with transaction.atomic():
                obj.istanza.suite.add(suite)
                self._decidi(request, obj, Richiesta.APPROVATA, "Approvata")
            return f"Suite {suite} aggiunta a {obj.istanza}: alla prossima sincronizzazione arrivano le sue app e il dipartimento."
        modulo = ModuloVendibile.objects.filter(slug=obj.slug).first()
        if modulo is None:
            raise NonRiuscito(f"Il modulo {obj.slug} non è più in vendita.")
        if modulo.ultimo() is None:
            raise NonRiuscito(f"{modulo} non ha un pacchetto pubblicato: l'istanza non avrebbe niente da installare. "
                              "Carica il suo pacchetto, o accendi «Pubblicato» su uno dei suoi Pacchetti, poi approva.")
        with transaction.atomic():
            obj.istanza.moduli_extra.add(modulo)
            self._decidi(request, obj, Richiesta.APPROVATA, "Approvata")
        return f"{modulo} aggiunto a {obj.istanza}: l'istanza lo installa alla prossima sincronizzazione."
    approva.short_description = "Approva e attiva"
    approva.chiede_testo = ("Il modulo (o la suite) entra subito nella licenza dell'istanza e il canone sale del suo "
                            "prezzo al mese; l'istanza lo riceve alla prossima sincronizzazione. Per tornare indietro "
                            "va tolto dalla scheda dell'istanza. Una nota per i messaggi della richiesta? (facoltativa)")

    def rifiuta(self, request, obj):
        with transaction.atomic():
            self._decidi(request, obj, Richiesta.RIFIUTATA, "Rifiutata")
        return f"Richiesta di {obj.nome} rifiutata."
    rifiuta.short_description = "Rifiuta"
    rifiuta.chiede_testo = ("La richiesta si chiude come rifiutata: il cliente lo vede alla prossima sincronizzazione e "
                            "può chiedere di nuovo. Il motivo, per i messaggi della richiesta? (facoltativo)")


@register
class PianiView(ModelView):
    model = Piano
    slug = "piani"
    list_display = ["nome", "prezzo_mese", "prezzo_utente_mese", "utenti", "ai_formula", "attivo"]
    list_filter = ["attivo", "ai_formula"]
    search_fields = ["nome"]
    form_layout = [("Piano", [("nome", "attivo"), ("prezzo_mese", "prezzo_utente_mese"), "utenti", "moduli", "descrizione"]),
                   ("Assistente AI", [("ai_formula", "ai_ricarico"), ("ai_quota_utente", "ai_quota_istanza"), "ai_quota_voce"]),
                   ("Funzioni dei moduli", ["moduli_a_funzioni", "funzioni"])]


@register
class SuiteView(ModelView):
    model = Suite
    slug = "suite"
    list_display = ["nome", "slug", "prezzo_mese", "utenti", "in_catalogo", "ordine"]
    list_filter = ["in_catalogo"]
    search_fields = ["nome", "slug", "descrizione"]
    form_layout = [("Suite", [("nome", "slug"), ("prezzo_mese", "utenti"), ("in_catalogo", "ordine"), "moduli", "descrizione"])]

    def motivo_non_eliminabile(self, request, obj):
        """Una suite comprata non si elimina: uscirebbe dalle licenze, e le istanze perderebbero le sue app. La leggono
        la pagina «Elimina», la API e Ada."""
        istanze = list(obj.istanze.order_by("cliente").values_list("cliente", flat=True))
        if not istanze:
            return None
        una = len(istanze) == 1
        chi = "l'ha comprata l'istanza" if una else "l'hanno comprata le istanze"
        return (f"Questa suite non si elimina: {chi} {_elenco(istanze, 'altre')}, che alla sincronizzazione successiva "
                f"perderebbe{'' if una else 'ro'} le sue app. Toglila prima dalle {'sue' if una else 'loro'} «Suite "
                "comprate»; per non venderla più, spegni «Visibile nel catalogo dei clienti».")


@register
class ModuliView(ModelView):
    model = ModuloVendibile
    slug = "moduli"
    list_display = ["nome", "slug", "categoria", "prezzo_mese", "application", "in_catalogo", "su_misura"]
    list_filter = ["categoria", "application", "in_catalogo", "su_misura"]
    search_fields = ["nome", "slug"]
    form_layout = [("Modulo", [("nome", "slug"), ("categoria", "prezzo_mese"), "riassunto", ("application", "in_catalogo", "su_misura")]),
                   ("Scheda nel catalogo", ["descrizione", "funzioni", "url_demo"])]
    readonly_fields = ["slug"]

    def has_add_permission(self, request):
        return False

    def motivo_non_eliminabile(self, request, obj):
        """Un modulo che arriva ai clienti non si elimina: in un piano, in una suite, nei «Moduli in più» di
        un'istanza (anche spenta: riaccesa lo riavrebbe) o tra le dipendenze dell'ultima versione pubblicata di un
        altro modulo. Le istanze lo disinstallerebbero, o non potrebbero installare chi ne ha bisogno. La leggono la
        pagina «Elimina», la API e Ada."""
        dove = []
        for nomi, uno, piu, altri in (
                (obj.piani.order_by("nome").values_list("nome", flat=True), "nel piano", "nei piani", "altri"),
                (obj.suite.order_by("nome").values_list("nome", flat=True), "nella suite", "nelle suite", "altre"),
                (obj.istanze_extra.order_by("cliente").values_list("cliente", flat=True),
                 "nei «Moduli in più» dell'istanza", "nei «Moduli in più» delle istanze", "altre")):
            if nomi := list(nomi):
                dove.append(f"{uno if len(nomi) == 1 else piu} {_elenco(nomi, altri)}")
        servono = [m.nome for m in ModuloVendibile.objects.exclude(pk=obj.pk).filter(pacchetti__pubblicato=True).distinct()
                   if (ultimo := m.ultimo()) and obj.slug in ultimo.dipendenze]
        if not dove and not servono:
            return None
        frasi, uno = [], len(servono) == 1
        if dove:
            frasi.append(f"Questo modulo non si elimina: è {_elenco(dove)}, e alla sincronizzazione successiva le istanze "
                         "che lo hanno lo disinstallerebbero. Toglilo prima da lì.")
        if servono:
            frasi.append(f"{'Inoltre' if dove else 'Questo modulo non si elimina:'} {_elenco(servono)} ne "
                         f"{'ha' if uno else 'hanno'} bisogno per funzionare, e senza di lui le istanze non potrebbero "
                         f"installarl{'o' if uno else 'i'}.")
        return " ".join([*frasi, "Per non venderlo più ai clienti nuovi, spegni «Visibile nel catalogo dei clienti»."])


@register
class PacchettiView(ModelView):
    model = Pacchetto
    slug = "pacchetti"
    list_display = ["modulo", "versione", "min_core", "dimensione", "pubblicato", "creato"]
    list_filter = ["modulo", "pubblicato"]
    search_fields = ["nome_file", "sha256"]
    form_layout = [("Pacchetto", [("modulo", "versione"), ("nome_file", "dimensione"), ("min_core", "creato"), "sha256", "pubblicato"])]
    readonly_fields = ["modulo", "versione", "nome_file", "dimensione", "min_core", "creato", "sha256"]

    def has_add_permission(self, request):
        return False


@register
class ConsumiAIView(ModelView):
    """Il consumo dell'assistente riferito dalle istanze, mese per mese: l'importo da fatturare con la formula a consumo
    e, con quella inclusa, quanta parte della quota è stata usata. Nella scheda, le condizioni con cui il mese è
    contato e da quando sono fissate."""
    model = ConsumoAI
    storico = False
    slug = "consumi_ai"
    list_display = ["mese", "istanza", "formula", "costo", "costo_fornito", "sulla_quota", "importo", "costo_voce", "extra_voce",
                    "utenti", "turni", "aggiornato"]
    list_filter = ["formula", "istanza", "mese"]
    search_fields = ["istanza__cliente"]
    form_layout = [("Consumo", [("istanza", "mese"), ("formula", "quota"), ("costo", "costo_fornito"), ("utenti", "turni"),
                                ("importo", "aggiornato")]),
                   ("Voce cloud", [("costo_voce", "quota_voce"), "extra_voce"]),
                   ("Condizioni", [("ricarico", "cambio"), "fissate_il"])]
    readonly_fields = ["istanza", "mese", "formula", "quota", "costo", "costo_fornito", "utenti", "turni", "importo", "aggiornato",
                       "costo_voce", "quota_voce", "extra_voce", "ricarico", "cambio", "fissate_il"]
    list_group_by = ["mese:mese", "istanza", "formula"]
    list_sum = ["costo_fornito", "importo", "extra_voce"]

    def col_mese(self, obj):
        return f"{obj.mese:%m/%Y}"
    col_mese.short_description = "Mese"

    def col_sulla_quota(self, obj):
        return f"{obj.costo_fornito / obj.quota * 100:.0f}%" if obj.quota else "—"
    col_sulla_quota.short_description = "Sulla quota"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
