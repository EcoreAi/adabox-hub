"""Il giro di allineamento di un collegamento: si legge l'albero della cartella su SharePoint, si copia in adabox ciò che
è cambiato di là (se il verso lo prevede), poi si scrive su SharePoint ciò che è cambiato in adabox (idem).

Chi è cambiato si capisce da FileSharePoint: il cTag di SharePoint e la versione del documento all'ultimo
allineamento. Se cambiano entrambi, vince SharePoint e il file di adabox resta tra le versioni precedenti del
documento, o in una copia accanto se l'azienda non tiene versioni: non si perde nulla. Un file tolto da SharePoint
finisce nel cestino dei Documenti; su SharePoint non si cancella mai nulla, nemmeno sostituendolo: un documento che
là trova un altro file con il suo nome prende un nome nuovo («Nome (2).pdf»).

L'esito che si salva sul collegamento è in breve, senza nomi di file; ciò che c'è da guardare file per file va negli
avvisi (AvvisoSharePoint), con la cartella dei Documenti, e la scheda li mostra solo a chi vede quella cartella."""
import datetime
import logging

from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from core import allegati, cifratura, lavori
from documenti import quote, servizi
from documenti.models import Cartella, Documento

from . import graph, prova
from .models import AvvisoSharePoint, CollegamentoSharePoint, FileProva, FileSharePoint

log = logging.getLogger("sharepoint")
MAX_FILE_PER_GIRO = 200                 # copie per verso in un giro; il resto al giro dopo
BLOCCO_SCADE = datetime.timedelta(minutes=30)
PROFONDITA = 20
MAX_AVVISI = 100                        # avvisi tenuti per giro (l'esito li conta tutti)
MAX_NOMI = 50                           # nomi nuovi provati: «Nome (2).pdf» … «Nome (50).pdf», o le copie di adabox
MAX_NOME_CARTELLA = 120                 # i nomi delle cartelle dei Documenti (Cartella.nome)
# in prova sulla SharePoint finta vanno solo i file della prova (FileProva.nato_su_sharepoint), non i documenti veri:
# finirebbero nel database a ogni giro. I test del verso verso SharePoint la spengono, per usare la prova come trasporto
PROVA_SOLO_I_SUOI_FILE = True


def come_in_adabox(percorso):
    """Il percorso di un file di SharePoint come lo ricalcola adabox dalle sue cartelle e dal nome del documento: le
    cartelle accorciate come in Giro.cartella_per, i nomi con i caratteri ammessi da SharePoint. Due percorsi uguali
    così sono lo stesso posto: il file non si sposta."""
    *cartelle, nome = percorso.split("/")
    pezzi = [graph.nome_per_sharepoint(servizi.nome_visibile(c)[:MAX_NOME_CARTELLA] or "senza nome") for c in cartelle if c]
    return "/".join([*pezzi, graph.nome_per_sharepoint(servizi.nome_visibile(nome) or "senza nome")])


def stesso_posto(su_sharepoint, in_adabox):
    return su_sharepoint == in_adabox or come_in_adabox(su_sharepoint) == in_adabox


def con_aggiunta(nome, aggiunta, massimo):
    """«Offerta.pdf» → «Offerta (aggiunta).pdf», entro `massimo` caratteri (si accorcia il nome, non l'estensione)."""
    radice, punto, estensione = nome.rpartition(".")
    if not radice or len(estensione) > 10:
        radice, punto, estensione = nome, "", ""
    coda = f" ({aggiunta}){punto}{estensione}"
    return radice[:max(1, massimo - len(coda))] + coda


class DepositoCollegamento(graph.Deposito):
    """Il token di accesso cifrato sul collegamento, finché non scade: lo condividono tutti i giri."""

    def __init__(self, collegamento):
        self.collegamento = collegamento

    def leggi(self):
        c = self.collegamento
        if c.accesso_cifrato and c.accesso_scade and c.accesso_scade > timezone.now():
            try:
                return cifratura.decifra(c.accesso_cifrato)
            except Exception:                   # chiave cambiata: se ne chiede uno nuovo
                return None
        return None

    def salva(self, token, scade):
        c = self.collegamento
        c.accesso_cifrato, c.accesso_scade = cifratura.cifra(token), scade
        CollegamentoSharePoint.objects.filter(pk=c.pk).update(accesso_cifrato=c.accesso_cifrato, accesso_scade=scade)


def client(collegamento):
    """Il client Graph del collegamento: in prova parla con la SharePoint finta, se no con quella vera."""
    deposito = DepositoCollegamento(collegamento)
    if collegamento.modalita == CollegamentoSharePoint.PROVA:
        return graph.Graph(prova.TENANT, "prova", "prova", deposito=deposito, transport=prova.trasporto(collegamento))
    if not (collegamento.tenant and collegamento.client_id and collegamento.segreto_cifrato):
        raise graph.ErroreSharePoint("Mancano tenant, client id o client secret: inseriscili nel collegamento.")
    return graph.Graph(collegamento.tenant, collegamento.client_id, collegamento.segreto(), deposito=deposito)


def sito_di(collegamento):
    return prova.SITO if collegamento.modalita == CollegamentoSharePoint.PROVA else collegamento.sito


def libreria_di(collegamento):
    return "" if collegamento.modalita == CollegamentoSharePoint.PROVA else collegamento.libreria


def verifica(collegamento, g=None):
    """Prova l'accesso e trova sito, raccolta e cartella. Restituisce il nome del sito."""
    g = g or client(collegamento)
    sito = g.sito(sito_di(collegamento))
    drive_id = g.libreria(sito["id"], libreria_di(collegamento))
    if collegamento.modalita == CollegamentoSharePoint.PROVA:
        prova.prepara(collegamento)
    cartella_id = g.cartella(drive_id, collegamento.percorso, crea=collegamento.scrive)
    collegamento.drive_id, collegamento.cartella_id_esterna = drive_id, cartella_id
    CollegamentoSharePoint.objects.filter(pk=collegamento.pk).update(drive_id=drive_id, cartella_id_esterna=cartella_id)
    return sito["nome"]


def togli_la_prova(collegamento):
    """Passando dalla prova al collegamento vero: nel cestino dei Documenti i documenti arrivati dai file nati sulla
    SharePoint finta (Benvenuto.txt, le simulazioni), tranne quelli bloccati o che qualcuno ha caricato. Da chiamare
    prima di togliere gli abbinamenti. Il testo per chi ha salvato, vuoto se non c'era niente."""
    nati = FileProva.objects.filter(collegamento=collegamento, cartella=False, nato_su_sharepoint=True).values("id_esterno")
    documenti = list(Documento.objects.filter(file_sharepoint__collegamento=collegamento, file_sharepoint__id_esterno__in=nati,
                                              cestinato_il__isnull=True, proprietario__isnull=True).order_by("nome", "pk"))
    bloccati = [d for d in documenti if d.bloccato_da_id]
    tolti = [d for d in documenti if not d.bloccato_da_id]
    servizi.cestina(tolti)

    def elenco(voci):
        return ", ".join(f"«{d.nome}»" for d in voci[:20]) + (f" e altri {len(voci) - 20}" if len(voci) > 20 else "")
    testo = f"Nel cestino dei Documenti i file della prova: {elenco(tolti)}." if tolti else ""
    if bloccati:
        testo += f" Restano, perché bloccati: {elenco(bloccati)}: se non servono, toglili dopo lo sblocco."
    return testo.strip()


# --- il giro ----------------------------------------------------------------------------------------------------------

def _prendi(collegamento_id):
    """Un giro alla volta per collegamento: il blocco scade da solo se un giro muore a metà."""
    adesso = timezone.now()
    return bool(CollegamentoSharePoint.objects.filter(pk=collegamento_id).filter(
        Q(in_corso_dal__isnull=True) | Q(in_corso_dal__lt=adesso - BLOCCO_SCADE)).update(in_corso_dal=adesso))


def giro(collegamento_id):
    """Lavoro: allinea un collegamento. Gli errori temporanei risalgono, così il lavoro riprova."""
    c = CollegamentoSharePoint.objects.select_related("azienda", "cartella").filter(pk=collegamento_id, attivo=True).first()
    if c is None:
        return "collegamento spento o tolto"
    if not _prendi(c.pk):
        return "c'è già un giro in corso"
    esito, in_errore, lavoro = "", False, None
    try:
        lavoro = Giro(c)
        esito = lavoro.esegui()
        return esito
    except graph.ErroreTemporaneo as e:
        esito, in_errore = f"{e} Si riprova.", True
        raise
    except graph.ErroreSharePoint as e:
        esito, in_errore = str(e), True
        return esito
    finally:
        CollegamentoSharePoint.objects.filter(pk=c.pk).update(in_corso_dal=None, ultimo_giro=timezone.now(),
                                                              ultimo_esito=esito[:1000], in_errore=in_errore)
        salva_avvisi(c, lavoro.problemi if lavoro is not None else [])


def salva_avvisi(collegamento, problemi):
    """Gli avvisi dell'ultimo giro al posto di quelli di prima."""
    AvvisoSharePoint.objects.filter(collegamento=collegamento).delete()
    AvvisoSharePoint.objects.bulk_create([AvvisoSharePoint(collegamento=collegamento, cartella_id=cartella_id, testo=testo[:500])
                                          for testo, cartella_id in problemi[:MAX_AVVISI]])


giro.senza_transazione = True                # la rete non deve tenere aperta una transazione


def giro_di_tutti():
    """Dal cron: un lavoro per collegamento, così uno lento o in errore non ferma gli altri."""
    for pk in CollegamentoSharePoint.objects.filter(attivo=True).values_list("pk", flat=True):
        lavori.accoda("sharepoint.sincronia.giro", collegamento_id=pk, max_tentativi=3)


class Giro:
    def __init__(self, collegamento, g=None):
        self.c = collegamento
        self.g = g or client(collegamento)
        self.copiati_qui = self.copiati_li = self.cestinati = self.veri_in_prova = 0
        self.problemi = []
        self.max_byte = quote.max_file_mb(collegamento.azienda) * 1024 * 1024

    def esegui(self):
        try:
            verifica(self.c, self.g)
            voci, completo = self.g.albero(self.c.drive_id, self.c.cartella_id_esterna)
            if self.c.legge:
                self.leggi(voci, completo)
            if self.c.scrive:
                self.scrivi(voci)
        finally:
            self.g.chiudi()
        return self.esito(completo)

    def esito(self, completo):
        parti = []
        if self.c.legge:
            parti.append(f"{self.copiati_qui} file copiati da SharePoint")
        if self.c.scrive:
            parti.append(f"{self.copiati_li} file copiati su SharePoint")
        if self.cestinati:
            parti.append(f"{self.cestinati} documenti nel cestino perché tolti da SharePoint")
        testo = ", ".join(parti)
        testo = testo[:1].upper() + testo[1:] + "."
        if not completo:
            testo += f" La cartella su SharePoint ha più di {graph.MAX_VOCI} voci: lette solo le prime, nessun documento cestinato."
        if self.veri_in_prova:
            testo += (f" In prova i documenti veri non vanno sulla SharePoint finta: {self.veri_in_prova} partiranno con il "
                      "collegamento vero.")
        if self.problemi:                           # i nomi dei file solo negli avvisi: li vede chi vede le cartelle
            testo += f" Da guardare: {len(self.problemi)} file, nella scheda del collegamento."
        return testo

    def problema(self, testo, cartella_id):
        """Un file da guardare, con la cartella dei Documenti in cui sta (o in cui arriverebbe)."""
        self.problemi.append((testo, cartella_id))

    # --- le cartelle dei Documenti sotto quella collegata --------------------------------------------------------------

    def cartella_per(self, percorso):
        """La cartella dei Documenti per il percorso relativo («A/B»), creata se manca, sotto quella collegata."""
        cartella = self.c.cartella
        for nome in [p for p in percorso.split("/") if p][:PROFONDITA]:
            nome = servizi.nome_visibile(nome)[:MAX_NOME_CARTELLA] or "senza nome"
            figlia = Cartella.objects.filter(padre=cartella, nome=nome).order_by("pk").first()
            cartella = figlia or Cartella.objects.create(azienda=cartella.azienda, padre=cartella, nome=nome)
        return cartella

    def sottocartelle(self):
        """{cartella_id: percorso relativo} della cartella collegata e di tutte le sue sottocartelle."""
        percorsi, livello = {self.c.cartella_id: ""}, [self.c.cartella_id]
        for _ in range(PROFONDITA):
            figlie = list(Cartella.objects.filter(padre_id__in=livello).exclude(pk__in=percorsi).values_list("pk", "padre_id", "nome"))
            if not figlie:
                break
            for pk, padre, nome in figlie:
                percorsi[pk] = f"{percorsi[padre]}/{nome}" if percorsi[padre] else nome
            livello = [pk for pk, _, _ in figlie]
        return percorsi

    # --- da SharePoint ad adabox ---------------------------------------------------------------------------------------

    def leggi(self, voci, completo):
        mappa = {f.id_esterno: f for f in FileSharePoint.objects.filter(collegamento=self.c).select_related("documento__cartella")}
        visti, copiati = set(), 0
        for voce in voci:
            if voce["cartella"]:
                self.cartella_per(voce["percorso"])
                continue
            item, percorso = voce["item"], voce["percorso"]
            visti.add(item["id"])
            legame = mappa.get(item["id"])
            if legame is not None:
                self._segui_spostamento(legame, percorso)
                if legame.ctag == item.get("cTag"):
                    continue
            if copiati >= MAX_FILE_PER_GIRO:
                continue
            try:
                if self._copia_qui(item, percorso, legame):
                    copiati += 1
            except (allegati.AllegatoNonValido, quote.QuotaSuperata) as e:
                self.problema(str(e), self._cartella_di(percorso, legame))
            except graph.ErroreTemporaneo:
                raise
            except graph.ErroreSharePoint as e:
                self.problema(f"«{percorso}»: {e}", self._cartella_di(percorso, legame))
        self.copiati_qui = copiati
        if completo:
            for id_esterno, legame in mappa.items():
                if id_esterno not in visti:
                    self.cestinati += servizi.cestina([legame.documento])
                    legame.delete()

    def _cartella_di(self, percorso, legame):
        """La cartella dei Documenti del file di SharePoint al `percorso`: quella del suo documento, o dove arriva."""
        if legame is not None:
            return legame.documento.cartella_id
        return self.cartella_per(percorso.rpartition("/")[0]).pk

    def _segui_spostamento(self, legame, percorso):
        """Un file rinominato o spostato su SharePoint: il documento lo segue (e prende il nome che ha là)."""
        if legame.percorso == percorso:
            return
        doc, cartella_rel, _, nome = legame.documento, *percorso.rpartition("/")
        cartella = self.cartella_per(cartella_rel)
        Documento.objects.filter(pk=doc.pk).update(nome=servizi.nome_visibile(nome) or doc.nome, cartella=cartella)
        FileSharePoint.objects.filter(pk=legame.pk).update(percorso=percorso, percorso_adabox="")
        legame.percorso, legame.percorso_adabox = percorso, ""
        doc.cartella = cartella

    def _copia_qui(self, item, percorso, legame):
        nome = servizi.nome_visibile(item["name"]) or "senza nome"
        if (item.get("size") or 0) > self.max_byte:
            self.problema(f"«{percorso}» supera {self.max_byte // (1024 * 1024)} MB, il massimo dei Documenti",
                          self._cartella_di(percorso, legame))
            return False
        doc = legame.documento if legame is not None else None
        if doc is not None and doc.bloccato_da_id:
            if self.c.scrive and doc.versione != legame.versione:      # scrivi non lo carica: niente si sovrascrive
                self.problema(f"«{percorso}» cambiato da entrambe le parti, ma è bloccato in adabox da {doc.bloccato_da}: non va su "
                              "SharePoint, e dopo lo sblocco arriva quello di SharePoint mentre quello di adabox resta tra le "
                              "versioni precedenti (o in una copia, se i Documenti non tengono versioni)", doc.cartella_id)
            else:
                self.problema(f"«{percorso}» è bloccato in adabox da {doc.bloccato_da}: si aggiorna dopo lo sblocco", doc.cartella_id)
            return False
        cartella = self.cartella_per(percorso.rpartition("/")[0]) if doc is None else None
        if cartella is not None and (omonimo := self._omonimo_bloccato(cartella, nome)) is not None:
            self.problema(f"«{percorso}»: in adabox c'è un documento con lo stesso nome, bloccato da {omonimo.bloccato_da}: il "
                          "file ne diventa una versione nuova dopo lo sblocco", cartella.pk)
            return False
        contenuto = ContentFile(self.g.scarica(self.c.drive_id, item["id"], self.max_byte), name=nome)
        if doc is None:
            doc = servizi.carica(cartella, contenuto, None)
        else:
            contenuto.name = allegati.valida(contenuto, max_mb=quote.max_file_mb(doc.azienda))
            quote.controlla(doc.cartella, contenuto.size)
            cambiato_qui = doc.versione != legame.versione
            with transaction.atomic():
                # senza versioni precedenti il contenuto di adabox si perderebbe: resta in una copia accanto
                copia = self._tieni_copia(doc) if cambiato_qui and not self._versioni() else None
                doc = servizi.nuova_versione(doc, contenuto, None)
            if copia is not None:
                self.problema(f"«{percorso}» cambiato da entrambe le parti: tenuto quello di SharePoint, quello di "
                              f"adabox è nel documento «{copia.nome}»", doc.cartella_id)
            elif cambiato_qui and self.c.scrive:
                self.problema(f"«{percorso}» cambiato da entrambe le parti: tenuto quello di SharePoint, quello di "
                              "adabox è tra le versioni precedenti", doc.cartella_id)
        FileSharePoint.objects.filter(collegamento=self.c, documento=doc).exclude(id_esterno=item["id"]).delete()
        FileSharePoint.objects.update_or_create(collegamento=self.c, id_esterno=item["id"], defaults={
            "azienda": self.c.azienda, "documento": doc, "percorso": percorso, "ctag": item.get("cTag") or "", "versione": doc.versione})
        return True

    def _omonimo_bloccato(self, cartella, nome):
        """Il documento della cartella di cui un file nuovo di SharePoint diventerebbe una versione (come in
        servizi.carica), se è bloccato: senza utente il blocco non lo fermerebbe."""
        if not self._versioni():                       # senza versioni il file arriva come documento a parte
            return None
        doc = (Documento.objects.filter(cartella=cartella, nome=nome, cestinato_il__isnull=True, allegato__isnull=True)
               .exclude(file="").select_related("bloccato_da").first())
        return doc if doc is not None and doc.bloccato_da_id else None

    def _versioni(self):
        """Quante versioni precedenti tengono i Documenti dell'azienda (0 = nessuna)."""
        try:
            return int(quote.parametro("versioni_max", self.c.azienda, 10))
        except (TypeError, ValueError):
            return 10

    def _tieni_copia(self, doc):
        """Il contenuto attuale del documento in un documento nuovo della stessa cartella, «Nome (copia di adabox).pdf»,
        con chi l'aveva caricato. Se non si può (quote, regole degli allegati) non arriva nemmeno SharePoint."""
        with doc.file.open("rb") as f:
            dati = f.read()
        usati = set(Documento.objects.filter(cartella_id=doc.cartella_id, cestinato_il__isnull=True).values_list("nome", flat=True))
        nome = next((n for n in (con_aggiunta(doc.nome, "copia di adabox" + (f" {i}" if i > 1 else ""), 200)
                                 for i in range(1, MAX_NOMI + 1)) if n not in usati),
                    con_aggiunta(doc.nome, f"copia di adabox {timezone.now():%Y-%m-%d %H.%M.%S}", 200))
        copia = servizi.carica(doc.cartella, ContentFile(dati, name=nome), None)
        Documento.objects.filter(pk=copia.pk).update(proprietario=doc.proprietario, caricato_da=doc.caricato_da)
        return copia

    # --- da adabox a SharePoint ----------------------------------------------------------------------------------------

    def scrivi(self, voci):
        presenti = {v["item"]["id"]: v for v in voci}
        cartelle_sp = {"": self.c.cartella_id_esterna}
        cartelle_sp.update({v["percorso"]: v["item"]["id"] for v in voci if v["cartella"]})
        percorsi = self.sottocartelle()
        legami = {f.documento_id: f for f in FileSharePoint.objects.filter(collegamento=self.c)}
        documenti = (Documento.objects.filter(cartella_id__in=percorsi, cestinato_il__isnull=True, allegato__isnull=True)
                     .exclude(file="").order_by("pk"))
        della_prova = None
        if self.c.modalita == CollegamentoSharePoint.PROVA and PROVA_SOLO_I_SUOI_FILE:
            della_prova = set(FileProva.objects.filter(collegamento=self.c, nato_su_sharepoint=True).values_list("id_esterno", flat=True))
        copiati = 0
        for doc in documenti.iterator():
            base = "/".join(graph.nome_per_sharepoint(p) for p in percorsi[doc.cartella_id].split("/") if p)
            percorso = f"{base}/{graph.nome_per_sharepoint(doc.nome)}" if base else graph.nome_per_sharepoint(doc.nome)
            legame = legami.get(doc.pk)
            if della_prova is not None and (legame is None or legame.id_esterno not in della_prova):
                self.veri_in_prova += 1                     # un documento vero: va sulla SharePoint vera, non su quella finta
                continue
            if (legame is not None and legame.versione == doc.versione and stesso_posto(legame.atteso, percorso)
                    and legame.id_esterno in presenti):
                continue
            if (legame is not None and self.c.legge and legame.id_esterno in presenti
                    and (presenti[legame.id_esterno]["item"].get("cTag") or "") != legame.ctag):
                continue                    # cambiato anche su SharePoint e non copiato qui (bloccato, non passato): non si sovrascrive
            if copiati >= MAX_FILE_PER_GIRO:
                break
            try:
                self._copia_li(doc, base, percorso, legame, presenti, cartelle_sp)
                copiati += 1
            except graph.ErroreTemporaneo:
                raise
            except graph.ErroreSharePoint as e:
                self.problema(f"«{doc.nome}»: {e}", doc.cartella_id)
        self.copiati_li = copiati

    def _cartella_sp(self, base, cartelle_sp):
        if base in cartelle_sp:
            return cartelle_sp[base]
        madre, _, nome = base.rpartition("/")
        cartelle_sp[base] = self.g.sottocartella(self.c.drive_id, self._cartella_sp(madre, cartelle_sp), nome)
        return cartelle_sp[base]

    def _copia_li(self, doc, base, percorso, legame, presenti, cartelle_sp):
        """Il documento su SharePoint: il file già allineato si aggiorna (per id, anche se là l'hanno spostato), uno
        nuovo si carica senza mai sostituire un altro file con lo stesso nome."""
        with doc.file.open("rb") as f:
            contenuto = f.read()
        item = None
        if legame is not None:
            reale = presenti[legame.id_esterno]["percorso"] if legame.id_esterno in presenti else legame.percorso
            try:
                if not stesso_posto(legame.atteso, percorso):  # rinominato o spostato in adabox: niente doppioni
                    padre = self._cartella_sp(base, cartelle_sp)
                    _, reale = self._con_nome_libero(
                        doc, base, percorso, lambda n: self.g.sposta(self.c.drive_id, legame.id_esterno, padre, n))
                item = self.g.aggiorna(self.c.drive_id, legame.id_esterno, contenuto)
            except graph.NonTrovato:                            # tolto da SharePoint: si ricarica come nuovo
                item = None
        if item is None:
            padre = self._cartella_sp(base, cartelle_sp)
            item, reale = self._con_nome_libero(doc, base, percorso, lambda n: self.g.carica(self.c.drive_id, padre, n, contenuto))
        FileSharePoint.objects.filter(collegamento=self.c, id_esterno=item["id"]).exclude(documento=doc).delete()
        FileSharePoint.objects.update_or_create(collegamento=self.c, documento=doc, defaults={
            "azienda": self.c.azienda, "id_esterno": item["id"], "percorso": reale,
            "percorso_adabox": percorso if reale != percorso else "", "ctag": item.get("cTag") or "", "versione": doc.versione})

    def _con_nome_libero(self, doc, base, percorso, scrivi):
        """Chiama `scrivi(nome)` con il nome del documento, poi «Nome (2)», «Nome (3)»… finché il nome non è libero su
        SharePoint; restituisce (ciò che restituisce `scrivi`, percorso usato). Un nome cambiato finisce tra gli avvisi."""
        nome = percorso.rpartition("/")[2]
        for i in range(1, MAX_NOMI + 1):
            candidato = nome if i == 1 else con_aggiunta(nome, str(i), 250)
            try:
                risultato = scrivi(candidato)
            except graph.NomeOccupato:
                continue
            if i > 1:
                self.problema(f"«{percorso}»: su SharePoint c'è già un altro file con questo nome, il documento è lì "
                              f"come «{candidato}»", doc.cartella_id)
            return risultato, f"{base}/{candidato}" if base else candidato
        raise graph.ErroreSharePoint(f"su SharePoint ci sono già file con questo nome fino a «{candidato}»: non caricato")
