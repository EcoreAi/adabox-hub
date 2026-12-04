import re

from django import forms

from core import cifratura

from .models import Assistente, ChiaveAzienda, Pianificata, ProgettoChat, Provider, ServerMCP, ServizioVoce, SuggerimentoArea


INTERNA, PUBBLICA, SCONOSCIUTA = "interna", "pubblica", "sconosciuta"


def _rete_di(url):
    """Dove porta l'host dell'URL. INTERNA: solo indirizzi non pubblici (la macchina stessa, la rete dei container, la
    rete locale). PUBBLICA: almeno un indirizzo pubblico, o nessun URL (vale quello del fornitore). SCONOSCIUTA: il
    nome adesso non si risolve (un container fermo)."""
    import ipaddress
    from urllib.parse import urlparse

    from core import rete
    host = urlparse(url or "").hostname
    if not host:
        return PUBBLICA
    try:
        risposte = rete.socket.getaddrinfo(host, None, type=rete.socket.SOCK_STREAM)
        indirizzi = [ipaddress.ip_address(r[4][0].split("%")[0]) for r in risposte]
    except (OSError, ValueError):
        return SCONOSCIUTA
    if not indirizzi:
        return SCONOSCIUTA
    return PUBBLICA if any(i.is_global for i in indirizzi) else INTERNA


class ProviderForm(forms.ModelForm):
    """La chiave si scrive qui e si salva cifrata; vuota = resta quella di prima."""
    nuova_chiave = forms.CharField(label="chiave API", required=False, strip=True,
                                   widget=forms.PasswordInput(render_value=False, attrs={
                                       "autocomplete": "new-password", "data-lpignore": "true", "data-1p-ignore": "true",
                                       "spellcheck": "false"}),
                                   help_text="lascia vuoto per non cambiarla")
    togli_chiave = forms.BooleanField(label="togli la chiave", required=False)
    # non forms.URLField: rifiuta i nomi dei container (http://ollama:11434/v1); il controllo è nel modello
    base_url = forms.CharField(label="URL dell'API", required=False, max_length=200,
                               widget=forms.URLInput(attrs={"autocomplete": "off"}),
                               help_text="per Anthropic, OpenAI, Gemini e Mistral lascia vuoto; per Ollama/OpenRouter l'indirizzo dell'API")

    # La vista lo mette a True per il Global Admin. Solo lui decide «fornito con il piano» e «locale»: a un provider
    # locale i dati personali vanno senza mascheramento e le chat riservate lo accettano, quindi una spunta sbagliata
    # su un servizio esterno annulla tutte e due le protezioni senza che si veda.
    global_admin = False

    class Meta:
        model = Provider
        fields = ["nome", "tipo", "base_url", "locale", "attivo", "gestito"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.global_admin:
            del self.fields["gestito"]
            del self.fields["locale"]
        else:
            self.fields["locale"].help_text = ("gira sui nostri server: riceve i dati personali senza mascheramento ed è "
                                               "ammesso nelle chat riservate. Solo per indirizzi della rete interna")
        if self.instance.pk and self.instance.chiave_cifrata:
            try:
                attuale = cifratura.mascherato(cifratura.decifra(self.instance.chiave_cifrata))
            except cifratura.SegretoIlleggibile:
                attuale = "illeggibile: inseriscila di nuovo"
            self.fields["nuova_chiave"].help_text = f"attuale: {attuale}; lascia vuoto per non cambiarla"

    def clean_base_url(self):
        valore = (self.cleaned_data.get("base_url") or "").strip()
        return f"https://{valore}" if valore and "://" not in valore else valore       # senza schema: https

    def clean(self):
        """Per Anthropic: niente URL locali e chiavi che non sono chiavi (tipico del compilatore automatico del
        browser, che mette la password del login nel campo della chiave)."""
        from urllib.parse import urlparse
        dati = super().clean()
        if dati.get("tipo") == Provider.ANTHROPIC:
            host = urlparse(dati.get("base_url") or "").hostname or ""
            if host in ("localhost", "127.0.0.1", "0.0.0.0") or host.startswith("192.168."):
                self.add_error("base_url", "Per Anthropic lascia vuoto l'URL: si usa api.anthropic.com.")
            chiave = dati.get("nuova_chiave") or ""
            if chiave and not chiave.startswith("sk-ant-"):
                self.add_error("nuova_chiave", "Non sembra una chiave API Anthropic (inizia con «sk-ant-»). "
                                               "Forse il browser ha inserito da solo la password del login.")
        self._controlla_cambio_indirizzo(dati)
        self._controlla_locale(dati)
        return dati

    def _controlla_locale(self, dati):
        """«Locale» solo per ciò che gira davvero sui nostri server: non per i servizi dei fornitori, e solo con un
        indirizzo della rete interna (OpenRouter con la spunta mandava i dati in chiaro fuori)."""
        if not dati.get("locale") or dati.get("tipo") == Provider.FINTO:
            return
        if dati.get("tipo") in Provider.CON_CHIAVE:
            self.add_error("locale", "Questo provider è un servizio esterno: non può essere «locale».")
            return
        dove = _rete_di(dati.get("base_url"))
        if dove == PUBBLICA:
            self.add_error("locale", "«Locale» vale solo per un modello sui nostri server: l'URL dell'API deve essere un "
                                     "indirizzo della rete interna (es. http://ollama:11434/v1).")
        elif dove == SCONOSCIUTA and not self._gia_locale_li(dati):
            self.add_error("locale", "L'indirizzo dell'API adesso non risponde: non si può controllare che sia nella rete "
                                     "interna. Accendi il server e riprova, oppure salva senza «locale».")

    def _gia_locale_li(self, dati):
        """Il provider era già locale con lo stesso indirizzo: con il server spento si deve poterlo salvare lo stesso."""
        if not self.instance.pk:
            return False
        prima = Provider.objects.filter(pk=self.instance.pk).values("locale", "base_url").first()
        return bool(prima and prima["locale"] and prima["base_url"] == dati.get("base_url"))

    def _controlla_cambio_indirizzo(self, dati):
        """Chi cambia il server dell'API se ne farebbe mandare la chiave salvata (che dal form non si legge) insieme
        alle chat di tutti: se il server cambia, la chiave va riscritta da chi la conosce. Le chiavi delle aziende
        chi modifica il provider non le può riscrivere: con quelle il server lo cambia solo il Global Admin."""
        from urllib.parse import urlparse
        if not self.instance.pk or "base_url" not in dati:
            return
        prima = Provider.objects.filter(pk=self.instance.pk).values_list("base_url", flat=True).first() or ""
        if (urlparse(prima).hostname or "").lower() == (urlparse(dati.get("base_url") or "").hostname or "").lower():
            return
        if not self.global_admin and self.instance.chiavi_azienda.exclude(chiave_cifrata="").exists():
            self.add_error("base_url", "Su questo provider ci sono chiavi API delle aziende: cambiando il server arriverebbero "
                                       "al nuovo indirizzo. Lo cambia il Global Admin.")
        elif self.instance.chiave_cifrata and not (dati.get("nuova_chiave") or dati.get("togli_chiave")):
            self.add_error("nuova_chiave", "Hai cambiato il server dell'API: la chiave salvata arriverebbe al nuovo indirizzo. "
                                           "Scrivila di nuovo per confermare, oppure toglila.")

    def save(self, commit=True):
        provider = super().save(commit=False)
        if self.cleaned_data.get("togli_chiave"):
            provider.chiave_cifrata = ""
        elif self.cleaned_data.get("nuova_chiave"):
            provider.chiave_cifrata = cifratura.cifra(self.cleaned_data["nuova_chiave"])
        if commit:
            provider.save()
        return provider


class ChiaveAziendaForm(forms.ModelForm):
    chiave = forms.CharField(label="chiave API", strip=True,
                             widget=forms.PasswordInput(render_value=False, attrs={
                                 "autocomplete": "new-password", "data-lpignore": "true", "data-1p-ignore": "true"}))

    def clean(self):
        dati = super().clean()
        provider, chiave = dati.get("provider"), dati.get("chiave") or ""
        if provider and provider.tipo == Provider.ANTHROPIC and chiave and not chiave.startswith("sk-ant-"):
            self.add_error("chiave", "Non sembra una chiave API Anthropic (inizia con «sk-ant-»).")
        return dati

    class Meta:
        model = ChiaveAzienda
        fields = ["provider", "azienda"]

    def save(self, commit=True):
        riga = super().save(commit=False)
        riga.chiave_cifrata = cifratura.cifra(self.cleaned_data["chiave"])
        if commit:
            riga.save()
        return riga


class PianificataForm(forms.ModelForm):
    progetti_utente = ProgettoChat.objects.none()          # i progetti dell'utente: li mette la vista
    """Giorni della settimana a caselle; i campi che servono dipendono da «quando»."""
    giorni = forms.TypedMultipleChoiceField(label="giorni della settimana", coerce=int, required=False,
                                            choices=Pianificata.GIORNI_SETTIMANA, widget=forms.CheckboxSelectMultiple)
    ambito = forms.ChoiceField(label="solo per l'app", required=False)

    class Meta:
        model = Pianificata
        fields = ["nome", "istruzioni", "ambito", "progetto", "ricorrenza", "alle", "giorni", "giorno_mese", "ogni_ore",
                  "minuti_prima", "in_discuss", "per_email", "web", "attiva"]
        widgets = {"alle": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
                   "istruzioni": forms.Textarea(attrs={"rows": 4, "data-scrivi-con-ada": "pianificata"})}

    def __init__(self, *args, **kwargs):
        from core.registry import modules
        super().__init__(*args, **kwargs)
        self.fields["ambito"].choices = [("", "Tutte le app")] + [
            (slug, m.name) for slug, m in modules.manifests_attivi().items() if m.application and slug != "ai"]
        self.fields["progetto"].queryset = self.progetti_utente
        if "giorni" not in self.initial or not self.instance.pk:   # anche nuova: i giorni predefiniti spuntati (lun-ven)
            self.initial["giorni"] = self.instance.elenco_giorni()

    def clean_giorni(self):
        return ",".join(str(g) for g in sorted(set(self.cleaned_data["giorni"])))

    def clean(self):
        dati = super().clean()
        quando = dati.get("ricorrenza")
        errori = {}
        if quando == Pianificata.GIORNI and not dati.get("giorni"):
            errori["giorni"] = "Scegli almeno un giorno."
        if quando == Pianificata.MESE and not 1 <= (dati.get("giorno_mese") or 0) <= 28:
            errori["giorno_mese"] = "Indica un giorno da 1 a 28."
        if quando == Pianificata.ORE and not 1 <= (dati.get("ogni_ore") or 0) <= 168:
            errori["ogni_ore"] = "Indica un numero di ore da 1 a 168."
        if quando == Pianificata.EVENTI and not 5 <= (dati.get("minuti_prima") or 0) <= 1440:
            errori["minuti_prima"] = "Indica da 5 a 1440 minuti."
        for campo, messaggio in errori.items():
            self.add_error(campo, messaggio)
        return dati


class AssistenteForm(forms.ModelForm):
    """Strumenti a caselle (tutti quelli registrati); app tra quelle installate."""
    strumenti = forms.MultipleChoiceField(label="strumenti ammessi", required=False, widget=forms.CheckboxSelectMultiple,
                                          help_text="nessuno spuntato = tutti quelli permessi all'utente")
    app = forms.ChoiceField(label="app", required=False)

    class Meta:
        model = Assistente
        fields = ["nome", "descrizione", "app", "predefinito", "istruzioni", "strumenti", "profilo", "gruppi",
                  "domande_oro", "attivo"]
        widgets = {"istruzioni": forms.Textarea(attrs={"rows": 6, "data-scrivi-con-ada": "assistente"}), "domande_oro": forms.Textarea(attrs={"rows": 5})}

    def __init__(self, *args, **kwargs):
        from core.registry import modules

        from .strumenti import registro
        super().__init__(*args, **kwargs)
        self.fields["strumenti"].choices = [(n, n) for n in sorted(registro._registro)]
        self.fields["app"].choices = [("", "Generale (tutte le app)")] + [
            (slug, m.name) for slug, m in modules.manifests_attivi().items() if m.application and slug != "ai"]

    def clean(self):
        dati = super().clean()
        if dati.get("predefinito") and dati.get("app"):
            self.add_error("predefinito", "Solo un assistente generale (senza app) può essere il predefinito.")
        domande = dati.get("domande_oro") or []
        if not isinstance(domande, list) or not all(isinstance(d, dict) and d.get("domanda") for d in domande):
            self.add_error("domande_oro", 'Una lista di oggetti con almeno "domanda".')
        return dati


class ServerMCPForm(forms.ModelForm):
    """Il token si scrive qui, si salva cifrato e non si rilegge."""
    nuovo_token = forms.CharField(label="token", required=False, strip=True,
                                  widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}),
                                  help_text="lascia vuoto per non cambiarlo")

    class Meta:
        model = ServerMCP
        fields = ["nome", "url", "rete_interna", "attivo"]

    def clean_url(self):
        from core import rete
        url = self.cleaned_data["url"].strip()
        try:
            if not self.data.get("rete_interna"):
                rete.controlla(url, solo_https=True)
            elif not url.startswith(("http://", "https://")):
                raise rete.Rifiutato("serve un indirizzo http o https")
        except rete.Rifiutato as e:
            raise forms.ValidationError(f"Indirizzo non valido: {e}.") from e
        return url

    def clean(self):
        dati = super().clean()
        from urllib.parse import urlsplit
        vecchio = ServerMCP.objects.filter(pk=self.instance.pk).values_list("url", flat=True).first() if self.instance.pk else None
        def origine(url):                              # schema, host e porta: http o un'altra porta è un altro servizio
            parti = urlsplit(url)
            return parti.scheme, parti.hostname, parti.port
        if (vecchio and self.instance.token_cifrato and dati.get("url") and not dati.get("nuovo_token")
                and origine(vecchio) != origine(dati["url"])):
            # il token salvato partirebbe verso il server nuovo: come per le chiavi dei provider, si riscrive
            self.add_error("nuovo_token", "Hai cambiato il server: riscrivi il token (quello salvato non parte verso un altro indirizzo).")
        return dati

    def save(self, commit=True):
        if self.cleaned_data.get("nuovo_token"):
            self.instance.token_cifrato = cifratura.cifra(self.cleaned_data["nuovo_token"])
        return super().save(commit)


class ServizioVoceForm(forms.ModelForm):
    """La chiave si scrive qui, si salva cifrata e non si rilegge."""
    nuova_chiave = forms.CharField(label="chiave API", required=False, strip=True,
                                   widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}),
                                   help_text="non serve per Kokoro; lascia vuoto per non cambiarla")

    class Meta:
        model = ServizioVoce
        fields = ["nome", "tipo", "uso", "azienda", "regione", "modello", "voce_it", "voce_en", "attivo", "prezzo",
                  "compresi_nel_piano"]

    global_admin = False              # la vista lo mette a True per il Global Admin: prezzo e piano sono di chi fattura

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.global_admin:
            for campo in ("prezzo", "compresi_nel_piano"):
                self.fields.pop(campo, None)
        if "uso" in self.fields:
            self.fields["uso"].required = False             # chi non lo indica crea un servizio di lettura, come prima

    def clean_uso(self):
        return self.cleaned_data.get("uso") or ServizioVoce.LETTURA

    def clean(self):
        dati = super().clean()
        tipo, uso = dati.get("tipo"), dati.get("uso") or ServizioVoce.LETTURA
        if tipo and tipo not in ServizioVoce.PER_USO[uso]:
            ammessi = ", ".join(str(n) for t, n in ServizioVoce.TIPI if t in ServizioVoce.PER_USO[uso])
            self.add_error("tipo", f"Per «{dict(ServizioVoce.USI)[uso]}» si può usare: {ammessi}.")
            return dati
        if uso == ServizioVoce.TRASCRIZIONE:
            if not (dati.get("nuova_chiave") or self.instance.chiave_cifrata):
                self.add_error("nuova_chiave", "Per la trascrizione in cloud serve la chiave API.")
            return dati
        if tipo == ServizioVoce.AZURE and not re.fullmatch(r"[a-z0-9]{2,30}", dati.get("regione") or ""):
            self.add_error("regione", "Per Azure serve la regione, es. westeurope.")
        if tipo == ServizioVoce.CARTESIA and not (dati.get("voce_it") and dati.get("voce_en")):
            self.add_error("voce_it", "Per Cartesia scrivi l'ID delle due voci, dalla libreria voci di Cartesia.")
        if tipo and tipo != ServizioVoce.KOKORO and not (dati.get("nuova_chiave") or self.instance.chiave_cifrata):
            self.add_error("nuova_chiave", "Per un fornitore cloud serve la chiave API.")
        return dati

    def save(self, commit=True):
        if self.cleaned_data.get("nuova_chiave"):
            self.instance.chiave_cifrata = cifratura.cifra(self.cleaned_data["nuova_chiave"])
        return super().save(commit)


class ProgettoChatForm(forms.ModelForm):
    """La cartella dei Documenti si sceglie tra quelle che l'utente vede (vedi ProgettoChatView.get_form_class)."""
    cartella_documenti = forms.TypedChoiceField(label="cartella dei Documenti", required=False, coerce=int, empty_value=None,
                                                help_text="Ada legge i file di questa cartella (e delle sottocartelle) in tutte le chat dell'area "
                                                          "di lavoro, con i permessi di chi scrive; lì si salvano documenti, grafici e tabelle")
    ambito = forms.ChoiceField(label="app predefinita", required=False,
                               help_text="le chat nuove dell'area partono limitate a questa app; dalla casella si toglie o si cambia")
    app_collegate = forms.MultipleChoiceField(label="app collegate", required=False, widget=forms.CheckboxSelectMultiple,
                                              help_text="in queste app compare «Aree di lavoro» con quest'area e quello che ci nasce, "
                                                        "per i membri; Ada lavora di preferenza con loro")
    membri = forms.ModelMultipleChoiceField(label="condivisa con", required=False, queryset=None, widget=forms.CheckboxSelectMultiple,
                                            help_text="colleghi della stessa azienda: usano istruzioni, file, cartella e record collegati e "
                                                      "aprono chat nell'area; le loro chat restano loro, salvo quelle che condividono")
    cartelle = []
    app = []                                             # [(slug, nome)] delle app che l'utente vede: le mette la vista
    candidati = None                                     # gli utenti con cui si può condividere: li mette la vista

    class Meta:
        model = ProgettoChat
        fields = ["nome", "istruzioni", "ambito", "cartella_documenti", "app_collegate", "membri"]
        widgets = {"istruzioni": forms.Textarea(attrs={"rows": 10, "data-scrivi-con-ada": "progetto"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.contrib.auth import get_user_model
        self.fields["membri"].queryset = self.candidati if self.candidati is not None else get_user_model().objects.none()
        self.fields["membri"].label_from_instance = lambda u: u.get_full_name() or u.username
        if self.instance.pk:
            self.initial["membri"] = list(self.instance.membri.values_list("utente_id", flat=True))
        app = [("", "Tutte le app")] + list(self.app)
        if self.instance.ambito and self.instance.ambito not in {s for s, _ in self.app}:
            app.append((self.instance.ambito, f"{self.instance.ambito} (non più disponibile)"))
        self.fields["ambito"].choices = app
        self.fields["app_collegate"].choices = [(s, n) for s, n in self.app if s != "ai"] + [
            (s, f"{s} (non più disponibile)") for s in (self.instance.app_collegate or []) if s not in {x for x, _ in self.app}]
        scelte = [("", "Nessuna")] + [(c.pk, percorso) for c, percorso in self.cartelle]
        if self.instance.cartella_documenti and self.instance.cartella_documenti not in {c.pk for c, _ in self.cartelle}:
            scelte.append((self.instance.cartella_documenti, "(cartella che non vedi più)"))
        self.fields["cartella_documenti"].choices = scelte
        if not self.cartelle and not self.instance.cartella_documenti:
            del self.fields["cartella_documenti"]
        if self.instance.personale:                          # l'area personale resta privata: per condividere se ne crea un'altra
            del self.fields["membri"]


class SuggerimentoForm(forms.ModelForm):
    """Un suggerimento dell'area: il titolo si vede sotto la casella, il testo lo riceve Ada."""
    testo = forms.CharField(label="Testo", widget=forms.Textarea(attrs={"rows": 6, "class": "ui-input"}), max_length=4000,
                            help_text="Quello che va nella casella e che riceve Ada: anche lungo, fino a 4000 caratteri.")

    class Meta:
        model = SuggerimentoArea
        fields = ["titolo", "testo", "invia_subito"]
        widgets = {"titolo": forms.TextInput(attrs={"class": "ui-input", "maxlength": 60})}
        help_texts = {"titolo": "Quello che si vede sotto la casella: breve, fino a 60 caratteri.",
                      "invia_subito": "Un clic lo manda ad Ada, senza passare dalla casella."}

    def clean_titolo(self):
        return " ".join(self.cleaned_data["titolo"].split())
