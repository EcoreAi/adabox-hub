# Sviluppare un modulo per adabox-hub

Un modulo è un'app Django in `addons/<slug>/` con un `__manifest__.py`. Il kernel gli dà pagine, permessi, API, webhook, chatter e accesso da Ada, e il modulo si vende e si installa da solo o accanto agli altri.

## Da zero alla consegna

```bash
python manage.py modulo nuovo bolle --nome "Bolle" --modello Bolla   # crea il modulo, già funzionante
python manage.py modulo installa bolle                               # lo attiva nella tua istanza
# scrivi modelli e logica; dopo ogni modifica ai modelli: makemigrations bolle
python manage.py modulo controlla bolle                              # le regole, lette dal codice
python manage.py modulo collauda bolle                               # installazione, migrazioni, test, disinstallazione
python manage.py modulo compatibilita bolle                          # accanto a ogni altro modulo e a tutti insieme
python manage.py modulo impacchetta bolle --firma ~/chiavi/moduli.pem   # il pacchetto da consegnare
```

Se il modulo dipende da altri: `modulo nuovo bolle --dipende contatti`.

## Le regole

1. **Ogni dato ha un'azienda.** Il modello eredita `AziendaMixin` e la vista dichiara `company_field = "azienda"`. Un modello figlio, come una riga di documento, senza azienda propria si filtra in `get_queryset` sull'azienda del padre.
2. **Senza azienda corrente non si vede nulla.** `request.azienda` può essere `None`: si restituisce `qs.none()`, mai tutto.
3. **Si legge da `queryset(request, Modello)`** di `core.dashboard`, non da `Modello.objects`, nelle pagine scritte a mano. Applica azienda e permessi come la lista. Vale per ogni `pk` che arriva dall'URL.
4. **Ogni dato passa da una `ModelView`.** Da lì nascono pagine, permessi, API e accesso di Ada. Ciò che ne resta fuori, Ada non lo vede.
5. **Gli altri moduli si dichiarano.** In `depends` se servono sempre; altrimenti con `apps.is_installed("crm")` e l'import dentro la funzione, così il modulo funziona anche senza.
6. **I segreti sono cifrati** con `core.cifratura`, si scrivono in un modulo e non si rileggono nelle pagine.
7. **Le chiamate verso indirizzi decisi da un utente passano da `core.rete`**, che blocca la rete interna. La rete sta fuori dalle transazioni: lavoro in background con `core.lavori` e `senza_transazione = True`.
8. **Una pagina senza login è una scelta**, e un endpoint senza CSRF deve verificare una firma. Negli script il token
   CSRF si legge dalla pagina, `document.querySelector('meta[name="csrf-token"]').content` (è nel `<head>` di ogni pagina
   per chi è dentro), mai dal cookie con il nome scritto: ogni istanza dà al cookie il suo nome (`CSRF_COOKIE_NAME`).
9. **Gli indirizzi alla radice sono un'eccezione.** `urlpatterns_radice` in `urls.py` serve solo quando il percorso lo fissa uno standard (`/.well-known/…`): lì i middleware dei moduli non arrivano, e la vista risponde 404 da sé quando il modulo è spento.

Un'azione che risponde solo a un POST usa `@post_con_accesso` di `core.decoratori`, non `@require_POST` + `@login_required`: a sessione scaduta torna alla pagina di partenza dopo il login invece di dare 405 su un GET all'azione.

Una pagina di amministrazione dell'istanza che mostra tutte le aziende di proposito lo dichiara con `tra_aziende = True`.

## Ada

Con una `ModelView` non serve altro: Ada elenca, cerca, legge e aggrega i dati, e propone creazioni e modifiche che l'utente deve confermare. Vede solo ciò che l'utente vede.

- **`ai_descrizione` è da scrivere davvero.** Di ogni vista Ada riceve solo il nome e questa frase, e con molti moduli installati sceglie da lì. Nella prova su un'istanza con 93 viste, «quante bolle abbiamo?» finiva sui ricevimenti di Magazzino finché la vista non ha detto di contenere le bolle. Esempio: `ai_descrizione = "Le bolle di accompagnamento lette con l'OCR: numero, fornitore, data, totale. Gli utenti dicono bolla o DDT."`
- `list_display` e `search_fields` decidono cosa trova.
- I bottoni sono azioni per Ada: `ai = False` li nasconde (download, stampe), `rischio = "irreversibile"` li segnala.
  Un bottone che non può fare l'operazione solleva `core.viste.azioni.NonRiuscito("motivo")` o lascia passare il
  `ValidationError`: la proposta di Ada risulta «Non riuscita» (e la API dà 400), mentre un motivo restituito come
  testo passerebbe per «Fatto». Con `chiede_testo = "Motivo del rifiuto (facoltativo)"` Ada passa il testo nel
  parametro `testo`, e la vista lo legge con `core.viste.azioni.testo(request)`. Per un record che non si elimina
  adesso, `motivo_non_eliminabile(request, obj)` dà ad Ada il motivo da riferire.
- **Una vista che ne estende un'altra** (un'offerta che è un ordine di Vendite con dati in più) lo dichiara con
  `ai_al_posto_di = ["vendite.ordini"]`: quando la tua vista è attiva e l'utente la vede, Ada non vede più gli ordini e
  i link dei record aprono le tue pagine. Pagine, ricerca e API degli ordini non cambiano; per chi non vede la tua
  vista, o in una chat limitata a Vendite, gli ordini restano.

Per un'operazione specifica si aggiunge uno strumento, caricato solo se il modulo `ai` è installato. Nel manifest `"ai": "bolle.ai"` e in `bolle/ai.py`:

```python
from ai.strumenti import Strumento, registra


def rileggi(contesto, id):
    ...  # contesto.utente e contesto.azienda: i permessi si controllano sempre
    return {"esito": "ok"}


registra(Strumento("bolle_rileggi", "Rilegge una bolla con l'OCR.",
                   {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]},
                   rileggi, permesso="bolle.change_bolla"))
```

Per **estrarre dati strutturati** da un documento chiedi al modello un JSON con lo schema che ti serve, con
`formato` di `ai.gateway.esegui`: il testo della risposta è JSON valido per lo schema (output strutturato di Anthropic,
`response_format` per gli endpoint compatibili OpenAI e Mistral). Non usare un `tool_choice` obbligato: Opus e Sonnet
5.5 lo rifiutano.

```python
import json

from ai import catalogo
from ai.gateway import Testo, esegui
from ai.models import Profilo

catena = catalogo.catena(Profilo.objects.filter(compito="classificazione").first(), azienda)   # i modelli del compito
schema = {"type": "object", "properties": {"voci": {"type": "array", "items": {"type": "string"}}},
          "required": ["voci"], "additionalProperties": False}          # ogni oggetto: additionalProperties False
pezzi = esegui(catena, sistema="Estrai le voci del capitolato.", messaggi=[{"ruolo": "utente", "testo": testo}],
               formato={"nome": "voci_capitolato", "schema": schema})
dati = json.loads("".join(p.testo for p in pezzi if isinstance(p, Testo)))
```

## La guida per chi usa il modulo

Ogni modulo con un'app ha un file `guida.md` nella sua cartella: la guida d'uso per chi lavora con l'app (non per chi la
sviluppa). La pagina «Guida» del kernel (`/guida/`, il «?» nella barra in alto) la mostra a chi vede l'app nel menu;
Ada la legge per rispondere a «come si fa…». `modulo nuovo` ne scrive una di partenza; `modulo controlla` avvisa se
manca. Le basi comuni a tutte le app stanno in `core/guida.md`.

Il file comincia con due o tre righe su «a cosa serve» (il titolo è il nome dell'app come la vede la persona: un
`# Titolo` in testa si toglie) e usa `##` per le sezioni. Lo schema delle guide: **A cosa serve**, **Le pagine** (una
voce per pagina del menu), **Come si fa** (da tre a sei operazioni frequenti, a passi numerati), **Chiedilo ad Ada**,
**Per chi amministra**.

Il markdown è quello di sempre, tutto escapato (niente HTML), più:

- passi numerati (`1.`), resi con il numero in un cerchio;
- `> **Esempio.** …`: un riquadro d'esempio;
- `[[icona ai-stella|la stella]]`: l'icona vera dell'interfaccia, dagli sprite del tema (`icon-*`) e dei moduli
  (`templates/<slug>/_icone.html`); il testo dopo `|` è ciò che legge chi usa lo schermo e ciò che legge Ada;
- `![Schema della pagina](static:<slug>/guida/schema.svg)`: un'immagine dalla cartella statica del modulo (schemi
  disegnati, non schermate: invecchiano a ogni modifica);
- `[Ordini](url:vendite:ordini_lista)`: un link a una voce di menu per nome (o alle pagine comuni del kernel: Dashboard,
  Cerca, Profilo, Due fattori, Attività, Guida). Se la persona non vede quella voce resta testo. Una voce d'elenco che
  **comincia** con un link `url:` sparisce a chi non vede la voce e prende il nome che il menu mostra nell'istanza
  (chi amministra può rinominarla): è così che si scrivono «Le pagine»;
- `[la guida delle Vendite](guida:vendite#ordini)`: un link a un'altra guida, se la persona la vede;
- un link `url:` può portare una query: `[Rifai il giro guidato](url:ai:chat?giro=1)`.

Le sezioni che non valgono per tutti hanno una condizione in fondo al titolo, e spariscono (con le sottosezioni) a chi
non la soddisfa, nella pagina e per Ada:

- `## Creare un'area {permesso: ai.add_progettochat}`: chi ha il permesso;
- `## Salvare in Analisi {app: grafici}`: chi vede l'app;
- `## Farsi ricordare una cosa {funzione: ai.memoria}`: chi vede l'app e ha la funzione nella licenza;
- `## Cercare sul web {se: ai.ricerca_web}`: una condizione con nome registrata dal modulo nel suo `ready()` con
  `hooks.condizione_guida("ai.ricerca_web", "ai.condizioni_guida.ricerca_web")` (per ciò che dipende dalle impostazioni
  dell'azienda).
- più condizioni sullo stesso titolo valgono tutte: `## Memoria {funzione: ai.memoria} {permesso: ai.view_memoriautente}`.

`core/tests/test_guida_valide.py` controlla la guida di ogni modulo installato: link `url:` che si risolvono e sono voci di
menu, icone e immagini che esistono, guide citate che esistono, condizioni scritte bene. Una condizione scritta male
nasconde la sezione e fa fallire quel test.

## Mandare i dati a un altro software

Con `api = True` sulla vista e il modulo Connettori installato, un webhook sull'evento `bolle.bolla.creato` avvisa il software del cliente con un messaggio firmato. Dall'altra parte c'è anche l'API: `/api/v1/bolle/bolle/`, con token.

## Portare in adabox un progetto Django esistente

1. Crea il modulo con `modulo nuovo` e copia dentro modelli e logica, separando la logica dalle viste.
2. Aggiungi `AziendaMixin` a tutti i modelli. Sui dati esistenti serve una migrazione con un valore di azienda, in due passi: campo facoltativo, riempimento, campo obbligatorio.
3. Sostituisci `User` con il modello utente del progetto e i permessi su misura con i gruppi del manifest.
4. Sostituisci liste e form CRUD con una `ModelView`. Le pagine davvero speciali restano in `urls.py` e usano `core/base_app.html` come template.
5. Sostituisci Celery o simili con `core.lavori` e le voci `cron` del manifest; i segreti in chiaro con `core.cifratura`.
6. Sposta l'importazione dei dati in un comando separato, da provare su una copia. `modulo impacchetta` non porta i dati.
7. Chiudi con `controlla`, `collauda` e `compatibilita`.

## Librerie che non sono nell'immagine

Un modulo non installa librerie: arriva dal portale in un'immagine già costruita. Quelle che usa e che non sono in
`requirements.txt` le dichiara nel manifest (serve il kernel 1.10, quindi `"min_core": "1.10"`):

```python
"dipendenze": {"python": ["opencv-python-headless>=4.10", "pypdfium2"], "sistema": ["tesseract-ocr", "tesseract-ocr-ita"]},
```

`python` sono nomi di pacchetti PyPI, con una versione minima facoltativa (`nome>=X.Y`); `sistema` sono pacchetti
Debian (`libglib2.0-0` vale anche come `libglib2.0-0t64`). Se l'immagine non li ha, `modulo installa` e `modulo
aggiorna` si fermano prima del backup e dicono che cosa manca: si aggiungono all'immagine e la si ricostruisce.

L'immagine standard ha già il gruppo «documenti» (`requirements-documenti.txt` più Tesseract con l'italiano e GLib):
OpenCV, numpy, PDFium, codici a barre, `.xls` e file Apple Numbers. Con `--build-arg DOCUMENTI=no` si costruisce
senza. Niente librerie con licenza AGPL (es. PyMuPDF): finirebbero nell'immagine che diamo ai clienti.

## La grafica del modulo

Un modulo che porta la sua grafica (header, logo, login, pagine pubbliche) la mette in un pacchetto con i template,
es. `bolle/tema/templates/theme/partials/_header.html` (con `bolle/tema/__init__.py`), e gli statici in
`bolle/static/bolle/`. Il pacchetto del tema non è un'app Django: **le librerie di tag stanno in `bolle/templatetags/`**,
quelle del modulo, non in `bolle/tema/templatetags/`.

Il tema lo crea l'hook di installazione, con il foglio CSS servito come file (i suoi `url()` verso font e immagini
funzionano) e il logo copiato dagli statici:

```python
# bolle/hooks.py — nel manifest "hooks": "bolle.hooks"
import theme


def post_install(modulo):
    theme.tema_del_modulo("Bolle", template="bolle.tema", foglio="bolle/tema/bolle.css", logo="bolle/tema/logo.svg",
                          marchio="Bolle Hub", colore_barra="#22394a")
```

L'hook non assegna il tema: chi amministra lo sceglie nella scheda dell'azienda (sezione **Aspetto**), e quei template
valgono solo per le aziende con quel tema, anche con altre aziende sulla stessa istanza. Nei template leggi nome e logo
da `theme.brand` e `theme.tema`, non scriverli a mano.

- Una pagina senza login che mostra un documento chiama `theme.per_azienda(request, documento.azienda)` prima del
  render, così prende il tema dell'azienda del documento.
- Per personalizzare i moduli standard solo per le aziende con la tua grafica: `theme.modulo_del_tema(azienda) ==
  "bolle"`.
- Un tema con un suo `_header.html` include `{% include "theme/partials/_altre_aziende.html" %}` in fondo alle voci
  della barra (le app delle altre aziende di chi ne ha più di una) e `{% include "theme/partials/_cambia_azienda.html" %}`
  una volta (il form nascosto e lo script del cambio di azienda). Per chi ha una sola azienda non scrivono nulla.
- Cambio di azienda in un clic da una pagina di un modulo: un link vero all'indirizzo da aprire, con l'azienda di
  arrivo, `<a href="{{ url }}" data-cambia-azienda="{{ azienda.pk }}">`. Al clic `theme/cambia_azienda.js` fa il POST a
  `core:cambia_azienda` con `next` = l'`href` (messaggio «Azienda corrente: …» e poi la pagina); con Ctrl/Cmd, il tasto
  centrale o senza script si segue il link e la pagina risponde «Passa a …». Vale anche per i link arrivati con HTMX.
  Le voci per la barra le dà `core.altre_aziende.voci(request)`.

## Moduli di un solo cliente

`modulo nuovo` crea moduli su misura: nel manifest c'è `"su_misura": True`. Per un modulo da catalogo, valido per tutti i clienti: `modulo nuovo crm2 --standard`.

Un modulo su misura non va nel repository di adabox. Tienilo in un repository suo e collegalo per sviluppare:

```bash
ln -s ~/progetti/cliente-x/bolle addons/bolle
```

`addons/installed.json` non è versionato, quindi l'installazione resta locale.

Si consegna dal portale, che deve vedere il modulo in `addons/`:

```bash
python manage.py rivendita_pubblica bolle --per "Rossi Srl"    # oppure il codice dell'istanza, se il nome non è unico
```

Il modulo compare solo nella licenza di quell'istanza, e arriva entro un'ora o con «Sincronizza ora». Agli altri clienti non appare nel catalogo, non si può mettere in un piano e il pacchetto non si scarica. Per darlo a un secondo cliente si aggiunge ai suoi moduli in più, dalla sua istanza sul portale.

## Limiti del kit

- `controlla` legge il codice senza eseguirlo: non vede ciò che passa da funzioni di altri file e dà qualche falso avviso. Non sostituisce i test né la revisione.
- `compatibilita` apre le pagine dei menu su un'istanza con pochi dati e accesso da superuser: trova conflitti di installazione ed errori di pagina, non errori di logica.
