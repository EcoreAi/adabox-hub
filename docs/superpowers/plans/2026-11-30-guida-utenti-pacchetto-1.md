# Guida per gli utenti, pacchetto 1 (infrastruttura e prime due guide) — piano

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** la pagina «Guida» del kernel con le guide dei moduli visibili alla persona, il «?» nella barra in alto, lo
strumento `guida` di Ada e le prime due guide («AdaBox: le basi», «Chat AI»).

**Architecture:** le guide sono file `guida.md` nei moduli (`core/guida.md` per il kernel). Un pacchetto del kernel
`core/guida/` li scopre, li filtra per la persona (stessa regola del menu, più condizioni per sezione), li rende in HTML
e in testo per Ada, e ci cerca dentro. Il modulo `ai` aggiunge lo strumento `guida`, la regola nel prompt e due
condizioni con nome che dipendono dalle impostazioni dell'azienda.

**Tech Stack:** Django (Python 3.12), template del tema, HTMX dove c'è già; nessuna dipendenza nuova (il markdown della
guida è scritto nel kernel).

**Spec:** `docs/superpowers/specs/2026-11-30-guida-e-primo-accesso-design.md` (sezioni 1, 2 e 3·C; il resto è nei
pacchetti 2 e 3).

## Global Constraints

- Il kernel (`core`, `theme`) non importa mai `ai` né altri moduli: i moduli si agganciano con `core.registry.hooks`.
- Nessuno script né gestore `on…=` in linea nei template nuovi o toccati; i filtri usano `input[data-filtra-righe]` di
  `theme/static/theme/ui.js` (già esistente).
- Tutto il testo delle guide si escapa: nessun HTML passa così com'è (anche le guide dei moduli fuori dal repository).
- Visibilità di una guida = `core.registry.modules.app_visibili(user)`; la guida del kernel (slug `adabox`) per ogni
  utente collegato non esterno. Una guida non visibile: assente dall'elenco, 404 all'indirizzo, invisibile ad Ada.
- Condizioni sui titoli: `{permesso: app.codename}`, `{app: slug}`, `{funzione: slug.chiave}`, `{se: nome}`; una
  condizione sconosciuta o scritta male nasconde la sezione (si sbaglia per difetto) e fa fallire il test di validità.
- Testi in italiano semplice, con le parole dell'interfaccia; mai «Ada ERP».
- Versioni: kernel `core/__init__.py` da `1.17.7` a `1.18.0`; AI `addons/ai/__manifest__.py` da `1.71.0` a `1.72.0`.
  Nessuna migrazione in questo pacchetto.
- Test: `/opt/adabox-hub/.venv/bin/pytest -q -p no:cacheprovider <percorsi>` lanciato dalla radice del worktree; solo
  i test di ciò che si tocca (CLAUDE.md). Ogni correzione con un test che fallisce senza.
- Ramo `feat/guida-primo-accesso` (worktree in scratchpad `wt-guida`); niente push su `main`, niente merge.

## Review Focus

1. **HTML nel testo di una guida** (un modulo esterno con `<script>` o `<img onerror>` nel suo `guida.md`): esce come
   testo. Test in Task 2.
2. **Pagina di un'app senza `guida.md`** (modulo esterno): il «?» porta a `/guida/`, mai a un 404. Test in Task 4.
3. **Persona senza azienda corrente** (utente senza aziende, chiamata di Ada da un processo di servizio): le guide si
   calcolano senza errori con `azienda=None`. Test in Task 3.
4. **Ricerca vuota, di una lettera o con caratteri speciali** (`?q=`, `?q=a`, `?q=(*[`): nessun errore, un invito a
   scrivere almeno una parola. Test in Task 3 (funzione) e Task 4 (pagina).
5. **Voce di menu rinominata o nascosta da chi amministra** («Le pagine»): la guida usa il nome nuovo, la voce nascosta
   sparisce. Test in Task 2.

---

### Task 1: Condizioni delle sezioni

**Files:**
- Create: `core/guida/__init__.py` (vuoto, solo docstring del pacchetto)
- Create: `core/guida/condizioni.py`
- Create: `core/guida/formato.py` (in questo task solo `CONDIZIONE`, `condizioni`, `filtra`)
- Modify: `core/registry/hooks.py` (registro `_condizioni_guida`, funzioni sotto; `svuota()` lo svuota)
- Test: `core/tests/test_guida.py`

**Interfaces:**
- Produces:
  - `core.registry.hooks.condizione_guida(nome: str, funzione: str) -> None` — `funzione` è un percorso puntato a
    `f(utente, azienda) -> bool`; da chiamare nel `ready()` di un modulo.
  - `core.registry.hooks.condizioni_guida() -> dict[str, str]` — nome → percorso puntato, solo dei moduli non spenti.
  - `core.guida.condizioni.soddisfa(tipo: str, valore: str, utente, azienda) -> bool` — `tipo` in
    `{"permesso", "app", "funzione", "se"}`; `app` = slug tra `app_visibili(utente, azienda)`; `funzione` =
    `"slug.chiave"` con `core.funzioni.attiva(slug, chiave)` e il modulo visibile; `se` = la funzione registrata con
    quel nome (eccezione nella funzione → `False`, con log); tipo o nome sconosciuto → `False`.
  - `core.guida.formato.CONDIZIONE` — regex sul titolo: `\s*\{(permesso|app|funzione|se):\s*([\w.]+)\}\s*$`.
  - `core.guida.formato.condizioni(testo: str) -> list[tuple[str, str]]` — tutte le condizioni dei titoli, in ordine.
  - `core.guida.formato.filtra(testo: str, verifica: Callable[[str, str], bool]) -> str` — toglie ogni sezione il cui
    titolo ha una condizione per cui `verifica(tipo, valore)` è falso, fino al titolo successivo dello stesso livello o
    superiore; dai titoli rimasti toglie la condizione. I blocchi di codice (```` ``` ````) non contano come titoli.

- [ ] **Step 1: Scrivi i test che falliscono**

```python
def test_una_sezione_con_permesso_sparisce_a_chi_non_lo_ha():
    testo = "# Guida\n\nPer tutti.\n\n## Crea un'area {permesso: ai.add_progettochat}\n\nSolo chi crea.\n\n## Altro\n\nAncora per tutti."
    assert filtra(testo, lambda t, v: False) == "# Guida\n\nPer tutti.\n\n## Altro\n\nAncora per tutti."
    assert "## Crea un'area\n\nSolo chi crea." in filtra(testo, lambda t, v: True)

def test_la_sezione_tolta_porta_via_le_sue_sottosezioni():
    testo = "## A {app: grafici}\n\nx\n\n### A1\n\ny\n\n## B\n\nz"
    assert filtra(testo, lambda t, v: False) == "## B\n\nz"

def test_condizioni_elenca_quelle_dei_titoli():
    assert condizioni("# T\n## A {funzione: ai.memoria}\n```\n## {se: finto}\n```\n## B {se: ai.ricerca_web}") == [
        ("funzione", "ai.memoria"), ("se", "ai.ricerca_web")]

def test_soddisfa(db, django_user_model):
    # utente semplice: permesso mancante → False; superuser → True; tipo sconosciuto → False;
    # app non installata → False; funzione non compresa (monkeypatch core.funzioni.comprese → frozenset()) → False;
    # condizione registrata con hooks.condizione_guida("prova.vero", "core.tests.test_guida._vero") → True;
    # nome non registrato → False; funzione registrata che solleva → False
    ...
```

Il corpo di `test_soddisfa` va scritto con quegli otto casi, un `assert` ciascuno.

- [ ] **Step 2: Lancia i test e verifica che falliscano**

Run: `/opt/adabox-hub/.venv/bin/pytest -q -p no:cacheprovider core/tests/test_guida.py`
Expected: FAIL (`ModuleNotFoundError: core.guida`)

- [ ] **Step 3: Implementa `filtra`, `condizioni`, `soddisfa` e i due hook** con le firme sopra.

- [ ] **Step 4: Lancia i test e verifica che passino**

Run: `/opt/adabox-hub/.venv/bin/pytest -q -p no:cacheprovider core/tests/test_guida.py`
Expected: PASS

- [ ] **Step 5: Commit** — `feat(kernel): condizioni delle sezioni della guida`

---

### Task 2: Rendere una guida (HTML e testo per Ada)

**Files:**
- Create: `core/guida/icone.py`
- Modify: `core/guida/formato.py`
- Modify: `theme/templates/theme/partials/_icons.html` (aggiunge `<symbol id="icon-help">`: cerchio con punto di
  domanda, stesso stile delle altre icone)
- Test: `core/tests/test_guida.py`

**Interfaces:**
- Consumes: `filtra` (Task 1).
- Produces:
  - `core.guida.formato.ContestoGuida` — dataclass `utente`, `azienda`, `voci: dict[str, tuple[str, str]]`
    (url_name → (etichetta del menu della persona, url)), `guide: dict[str, str]` (slug → url delle guide visibili),
    `verifica: Callable[[str, str], bool]`.
  - `core.guida.formato.PAGINE_COMUNI = {"core:dashboard", "core:cerca", "core:profilo", "core:due_fattori",
    "core:attivita", "core:guida"}` — pagine del kernel che una guida può linkare oltre alle voci di menu.
  - `core.guida.formato.rendi(testo: str, contesto: ContestoGuida) -> SafeString`
  - `core.guida.formato.in_testo(testo: str, contesto: ContestoGuida) -> str`
  - `core.guida.formato.riferimenti(testo: str) -> dict[str, list[str]]` — chiavi `"url"`, `"icone"`, `"immagini"`,
    `"guide"`: i nomi usati nel testo, per il test di validità (Task 5).
  - `core.guida.icone.simboli() -> dict[str, str]` — id → contenuto interno del `<symbol>` più `viewBox` e attributi
    di tratto, letti da `theme/templates/theme/partials/_icons.html` e da `addons/<slug>/templates/<slug>/_icone.html`
    dei moduli installati (per convenzione, senza import); in cache per processo.
  - `core.guida.icone.icona(id_: str, etichetta: str) -> str` — `<svg class="gd-icona" role="img" aria-label="…"
    viewBox="…">…</svg>`; id sconosciuto → solo l'etichetta escapata.

Il markdown della guida (tutto escapato prima, poi):
- titoli `#`–`####` con `id` (ancora dal titolo, come `ai.markdown._ancora`); paragrafi; `**grassetto**`,
  `*corsivo*`, `` `codice` ``; elenchi `-` e numerati `1.` (i numerati con classe `gd-passi`); tabelle `|…|`;
- `> **Esempio.** …` (citazione che comincia con «Esempio.») → `<aside class="gd-esempio">`; altre citazioni →
  `<blockquote>`;
- `[[icona ai-stella|la stella]]` → `icona("ai-stella", "la stella")`; in `in_testo` → `la stella`;
- `![Schema](static:ai/guida/pagina.svg)` → `<img src="{% static %}" alt="Schema">` (via `staticfiles_storage.url`);
  in `in_testo` → `[immagine: Schema]`;
- `[testo](url:app:nome)` → link se `app:nome` è in `contesto.voci` o in `PAGINE_COMUNI` (e si risolve), altrimenti
  testo semplice; un elemento d'elenco che **comincia** con un link `url:` sparisce se il nome non è in
  `contesto.voci`, e il testo del link diventa l'etichetta di `contesto.voci`;
- `[testo](guida:slug#ancora)` → link alla guida se `slug` è in `contesto.guide`, altrimenti testo;
- `[testo](https://…)` → `target="_blank" rel="noopener"`; `[testo](#ancora)` → link nella pagina; qualsiasi altro
  schema → testo semplice;
- `in_testo` restituisce il markdown filtrato con i link `url:`/`guida:` sostituiti dagli indirizzi veri (o dal solo
  testo), per Ada.

- [ ] **Step 1: Scrivi i test che falliscono**

```python
def test_html_nel_testo_esce_come_testo(contesto_vuoto):
    html = str(rendi("# T\n\n<script>alert(1)</script> <img src=x onerror=alert(1)>", contesto_vuoto))
    assert "<script>" not in html and "<img src=x" not in html and "&lt;script&gt;" in html

def test_le_pagine_seguono_il_menu_della_persona(contesto_con_voci):
    # contesto_con_voci.voci = {"vendite:ordini_lista": ("Ordini clienti", "/vendite/ordini/")}
    testo = "## Le pagine\n\n- [Ordini](url:vendite:ordini_lista): gli ordini.\n- [Listini](url:vendite:listini_lista): i prezzi."
    html = str(rendi(testo, contesto_con_voci))
    assert '<a href="/vendite/ordini/">Ordini clienti</a>: gli ordini.' in html
    assert "Listini" not in html

def test_icone_esempi_passi_e_immagini(contesto_vuoto):
    html = str(rendi("1. Premi [[icona ai-stella|la stella]].\n\n> **Esempio.** «Quanto ho fatturato?»\n\n![Schema](static:ai/guida/pagina.svg)", contesto_vuoto))
    assert 'class="gd-passi"' in html and 'aria-label="la stella"' in html
    assert 'class="gd-esempio"' in html and 'alt="Schema"' in html

def test_link_sconosciuti_restano_testo(contesto_vuoto):
    html = str(rendi("[a](url:nessuna:vista) [b](javascript:alert(1)) [c](guida:vendite) [d](https://esempio.it)", contesto_vuoto))
    assert html.count("<a ") == 1 and 'target="_blank"' in html

def test_in_testo_per_ada(contesto_con_voci):
    testo = "Vai in [Ordini](url:vendite:ordini_lista) e premi [[icona ai-stella|la stella]]."
    assert in_testo(testo, contesto_con_voci) == "Vai in [Ordini clienti](/vendite/ordini/) e premi la stella."

def test_riferimenti():
    r = riferimenti("[a](url:x:y) [[icona icon-lock|lucchetto]] ![s](static:a/b.svg) [g](guida:crm)")
    assert r == {"url": ["x:y"], "icone": ["icon-lock"], "immagini": ["a/b.svg"], "guide": ["crm"]}

def test_simboli_del_tema_e_dei_moduli():
    s = simboli()
    assert "icon-lock" in s and "icon-help" in s and "ai-stella" in s
```

Le fixture `contesto_vuoto` e `contesto_con_voci` costruiscono `ContestoGuida` a mano (verifica sempre vera).

- [ ] **Step 2: Lancia i test e verifica che falliscano** — stesso comando del Task 1. Expected: FAIL (`ImportError`).

- [ ] **Step 3: Implementa** `icone.simboli`, `icone.icona`, `formato.rendi`, `formato.in_testo`,
  `formato.riferimenti`, `ContestoGuida`, `PAGINE_COMUNI` e l'icona `icon-help`.

- [ ] **Step 4: Lancia i test e verifica che passino.** Expected: PASS.

- [ ] **Step 5: Commit** — `feat(kernel): il markdown della guida`

---

### Task 3: Quali guide vede una persona, testo per Ada, ricerca

**Files:**
- Create: `core/guida/fonti.py`
- Create: `core/guida/cerca.py`
- Test: `core/tests/test_guida.py`

**Interfaces:**
- Consumes: `ContestoGuida`, `filtra`, `soddisfa` (Task 1–2).
- Produces:
  - `core.guida.fonti.KERNEL = "adabox"`; titolo della guida del kernel `"AdaBox: le basi"`.
  - `core.guida.fonti.Guida` — dataclass `slug: str`, `titolo: str`, `categoria: str`, `percorso: Path`; proprietà
    `testo -> str` (letto dal file).
  - `core.guida.fonti.tutte() -> dict[str, Guida]` — il kernel più ogni modulo installato con app (`application`) e
    `guida.md` nella sua cartella (`modules.scopri()[slug].cartella`); titolo = etichetta del modulo
    (`modules.etichette()` o `manifest.name`); in cache per processo, con `tutte.cache_clear()` per i test.
  - `core.guida.fonti.visibili(utente, azienda=_DALL_UTENTE) -> list[Guida]` — il kernel per primo, poi le guide di
    `app_visibili(utente, azienda)` ordinate per categoria e titolo. Utente esterno (`core.middleware.esterno`) → `[]`.
  - `core.guida.fonti.per(slug: str, utente, azienda=_DALL_UTENTE) -> Guida | None`
  - `core.guida.fonti.contesto(utente, azienda=_DALL_UTENTE) -> ContestoGuida` — `voci` da tutte le voci di menu di
    `app_visibili`, `guide` dalle guide visibili, `verifica` = `soddisfa` con utente e azienda.
  - `core.guida.fonti.url_per(slug: str | None) -> str` — `reverse("core:guida_app", args=[slug])`, o
    `reverse("core:guida")` per `None` e per `KERNEL`.
  - `core.guida.cerca.Trovato` — dataclass `guida: Guida`, `titolo: str`, `ancora: str`, `estratto: str`
    (al massimo 300 caratteri, testo semplice).
  - `core.guida.cerca.cerca(guide: list[Guida], testo: str, contesto: ContestoGuida, quanti: int = 5) -> list[Trovato]`
    — cerca nelle sezioni (titolo di livello 2 o 3 e il suo contenuto) del testo **già filtrato**; parole di almeno 3
    lettere, senza le parole vuote (riusa l'elenco di `addons/helpdesk/guida.py` copiandolo, il kernel non importa
    helpdesk); punteggio 3 per parola nel titolo, 1 nel contenuto; meno di una parola valida → `[]`.

- [ ] **Step 1: Scrivi i test che falliscono**

```python
def test_la_guida_di_un_modulo_spento_o_non_ammesso_non_si_vede(db, utente_con_vendite, monkeypatch):
    # guida finta: tmp_path con guida.md, monkeypatch modules.scopri()["vendite"].cartella; tutte.cache_clear()
    assert "vendite" in {g.slug for g in visibili(utente_con_vendite)}
    monkeypatch.setattr("core.registry.modules.disattivati", lambda: {"vendite"})
    assert "vendite" not in {g.slug for g in visibili(utente_con_vendite)}
    assert per("vendite", utente_con_vendite) is None

def test_il_kernel_per_tutti_e_niente_per_gli_esterni(db, utente_semplice, utente_esterno):
    assert visibili(utente_semplice)[0].slug == KERNEL
    assert visibili(utente_esterno) == []

def test_senza_azienda_corrente_funziona(db, utente_semplice):
    assert visibili(utente_semplice, azienda=None)[0].slug == KERNEL
    assert contesto(utente_semplice, azienda=None).voci is not None

def test_cerca_nelle_sezioni_visibili(contesto_vuoto):
    # due Guida in tmp_path; una sezione «## Salvare un grafico» e una «## Riservata {permesso: x.y}» con la stessa parola
    trovati = cerca(guide, "salvare grafico", contesto_che_nega_tutto)
    assert [t.titolo for t in trovati] == ["Salvare un grafico"]

def test_ricerche_strane_non_rompono(contesto_vuoto):
    for q in ("", "a", "(*[", "   "):
        assert cerca(guide, q, contesto_vuoto) == []
```

Le fixture creano gli utenti con `django_user_model` e i gruppi dei manifest già usati da `core/tests` (vedi
`core/tests/conftest_aiuti.py`).

- [ ] **Step 2: Lancia i test e verifica che falliscano.** Expected: FAIL (`ImportError`).
- [ ] **Step 3: Implementa** `fonti.py` e `cerca.py` con le firme sopra.
- [ ] **Step 4: Lancia i test e verifica che passino.** Expected: PASS.
- [ ] **Step 5: Commit** — `feat(kernel): quali guide vede una persona, e la ricerca`

---

### Task 4: La pagina «Guida» e il «?» nella barra

**Files:**
- Create: `core/guida/viste.py`
- Create: `core/templates/core/guida.html` (estende il layout delle pagine del kernel, come `core/templates/core/cerca.html`)
- Create: `core/static/core/guida.css`
- Modify: `core/urls.py` (due rotte)
- Modify: `core/context_processors.py` (`guida_url` in `piattaforma`, pigro come `nav_altre_aziende`)
- Modify: `theme/templates/theme/partials/_header.html` (link «?» prima di `.ui-profile`)
- Test: `core/tests/test_guida_pagina.py`

**Interfaces:**
- Consumes: `visibili`, `per`, `contesto`, `url_per`, `KERNEL` (Task 3); `rendi` (Task 2); `cerca` (Task 3).
- Produces:
  - rotte `core:guida` → `guida/` e `core:guida_app` → `guida/<slug:slug>/`, entrambe su
    `core.guida.viste.pagina(request, slug=None)` con `@login_required`; `slug` non visibile → `Http404`.
  - con `?q=` la pagina mostra i risultati di `cerca` al posto della guida (titolo della sezione, guida, estratto, link
    a `url_per(slug)#ancora`); con meno di una parola valida: «Scrivi almeno una parola di tre lettere.»
  - `guida_url` nel contesto: `url_per(app_corrente["slug"])` se l'app corrente ha una guida visibile, altrimenti
    `url_per(None)`.
  - nella barra: `<a class="ui-btn ui-btn-ghost ui-aiuto" href="{{ guida_url }}" aria-label="Guida" data-tip="Guida">`
    con `icon-help`, per ogni utente collegato.

La pagina segue la bozza C: a sinistra «Guida», il campo di ricerca (un `<form method="get">` con `name="q"`) e
l'elenco delle guide visibili raggruppate per categoria con `input[data-filtra-righe]` per filtrarle per nome; al centro
titolo, guida resa con `rendi`, e in fondo — solo se la persona vede l'app `ai` — il riquadro «Non trovi quello che
cerchi? Chiedilo ad Ada» con link a `/ai/chat/` (la domanda già scritta nella chat nuova arriva nel pacchetto 2,
insieme al resto della chat). Bersagli da 44 px; a
larghezza di telefono l'elenco va sopra la guida.

- [ ] **Step 1: Scrivi i test che falliscono**

```python
def test_la_guida_del_kernel_e_quella_di_un_modulo(client_utente_vendite):
    assert client_utente_vendite.get("/guida/").status_code == 200
    assert client_utente_vendite.get("/guida/vendite/").status_code == 200

def test_guida_non_visibile_404(client_utente_semplice):
    assert client_utente_semplice.get("/guida/vendite/").status_code == 404
    assert client_utente_semplice.get("/guida/non-esiste/").status_code == 404

def test_il_punto_di_domanda_porta_alla_guida_dell_app(client_utente_vendite):
    html = client_utente_vendite.get("/vendite/ordini/").content.decode()
    assert 'href="/guida/vendite/"' in html and 'aria-label="Guida"' in html

def test_senza_guida_il_punto_di_domanda_porta_alla_guida_generale(client_utente_vendite, monkeypatch):
    # guida di vendite assente (tutte() senza "vendite")
    html = client_utente_vendite.get("/vendite/ordini/").content.decode()
    assert 'href="/guida/" ' in html or 'href="/guida/"' in html

def test_ricerca_nella_pagina(client_utente_vendite):
    assert "Scrivi almeno una parola" in client_utente_vendite.get("/guida/?q=a").content.decode()
    assert client_utente_vendite.get("/guida/?q=(*[").status_code == 200

def test_nessuno_script_in_linea_nella_guida():
    # stessa regex di addons/ai/tests/test_interfaccia_chat.py::test_nessun_gestore_o_script_in_linea
    # su core/templates/core/guida.html e theme/templates/theme/partials/_header.html
    ...
```

`test_nessuno_script_in_linea_nella_guida` riusa le due regex di quel test (gestori `on…=` e `<script>` senza `src`).

- [ ] **Step 2: Lancia i test e verifica che falliscano.**
  Run: `/opt/adabox-hub/.venv/bin/pytest -q -p no:cacheprovider core/tests/test_guida_pagina.py` — Expected: FAIL (404 su `/guida/`).
- [ ] **Step 3: Implementa** vista, rotte, template, CSS, `guida_url` e il link nella barra.
- [ ] **Step 4: Lancia i test e verifica che passino**, più `core/tests/test_home.py` e `theme/tests` (la barra è
  cambiata). Expected: PASS.
- [ ] **Step 5: Commit** — `feat(kernel): la pagina Guida e il punto di domanda nella barra`

---

### Task 5: Regole per i moduli e test di validità delle guide

**Files:**
- Modify: `core/registry/controlli.py` (nuovo controllo `_guida`, chiamato da `controlla`)
- Modify: `core/registry/nuovo.py` (`crea` scrive anche `guida.md`)
- Modify: `docs/guida-moduli.md` (sezione «La guida per chi usa il modulo»: dove sta, il formato del Task 2, le
  condizioni, le regole su «Le pagine», le icone, che cosa controlla il test)
- Modify: `core/__init__.py` (`__version__ = "1.18.0"`)
- Test: `core/tests/test_guida_valide.py`, e `core/tests/test_kit_moduli.py` (i test esistenti di `controlla` e `nuovo`)

**Interfaces:**
- Consumes: `tutte`, `KERNEL` (Task 3); `riferimenti`, `condizioni` (Task 1–2); `simboli` (Task 2);
  `hooks.condizioni_guida` (Task 1).
- Produces:
  - `controlla(cartella)` aggiunge `Rilievo(AVVISO, "guida", "guida.md", 0, "Il modulo ha un'app ma non ha guida.md: chi la usa non trova la guida (docs/guida-moduli.md).")` quando `manifest.application` è vero e `guida.md` manca.
  - `nuovo.crea(...)` scrive `guida.md` con: titolo, «A cosa serve», «Le pagine» con la prima voce di menu del modulo
    generato come link `url:`, «Come si fa» con un passo d'esempio, «Chiedilo ad Ada».

- [ ] **Step 1: Scrivi i test che falliscono**

```python
@pytest.mark.parametrize("slug", sorted(tutte()))
def test_ogni_guida_e_valida(slug):
    guida = tutte()[slug]
    r = riferimenti(guida.testo)
    for nome in r["url"]:
        reverse(nome)                                             # NoReverseMatch = guida sbagliata
        assert nome in VOCI_DI_MENU or nome in PAGINE_COMUNI, nome  # VOCI_DI_MENU: url_name di tutti i manifest installati
    assert not [i for i in r["icone"] if i not in simboli()]
    assert not [p for p in r["immagini"] if finders.find(p) is None]
    assert not [g for g in r["guide"] if g not in tutte()]
    for tipo, valore in condizioni(guida.testo):
        assert condizione_esiste(tipo, valore), (tipo, valore)   # permesso: Permission esiste; app: in scopri();
                                                                  # funzione: chiave in funzioni.catalogo(slug); se: in condizioni_guida()

def test_controlla_avvisa_senza_guida(tmp_path): ...   # modulo minimo con application=True e senza guida.md → un AVVISO "guida"
def test_nuovo_crea_la_guida(tmp_path): ...            # nuovo.crea in tmp_path → guida.md esiste e test_ogni_guida_e_valida passerebbe sul suo testo
```

`condizione_esiste` e `VOCI_DI_MENU` si scrivono nel file di test.

- [ ] **Step 2: Lancia i test e verifica che falliscano** (`controlla` e `nuovo`; `test_ogni_guida_e_valida` per ora
  ha solo le guide che esistono).
  Run: `/opt/adabox-hub/.venv/bin/pytest -q -p no:cacheprovider core/tests/test_guida_valide.py` — Expected: FAIL sui due nuovi.
- [ ] **Step 3: Implementa** `_guida` in `controlli.py`, la `guida.md` di partenza in `nuovo.py`, la sezione di
  `docs/guida-moduli.md`, la versione del kernel.
- [ ] **Step 4: Lancia i test e verifica che passino**, più `core/tests/test_kit_moduli.py`.
  Expected: PASS. Poi `python manage.py modulo controlla --tutti` nel worktree: gli avvisi «guida» compaiono per i
  moduli senza guida, nessun errore nuovo.
- [ ] **Step 5: Commit** — `feat(kernel): ogni modulo con app ha la sua guida`

---

### Task 6: Ada legge le guide

**Files:**
- Create: `addons/ai/strumenti/guida.py`
- Create: `addons/ai/condizioni_guida.py`
- Modify: `addons/ai/strumenti/__init__.py` (importa `guida` tra gli strumenti di base)
- Modify: `addons/ai/apps.py` (`ready()`: `hooks.condizione_guida("ai.ricerca_web", "ai.condizioni_guida.ricerca_web")`
  e `hooks.condizione_guida("ai.voce", "ai.condizioni_guida.voce")`)
- Modify: `addons/ai/motore/prompt.py` (una regola, accanto a quella di `cerca_pagine`)
- Test: `addons/ai/tests/test_guida_strumento.py`

**Interfaces:**
- Consumes: `visibili`, `per`, `contesto`, `url_per` (Task 3); `in_testo` (Task 2); `cerca` (Task 3).
- Produces:
  - `ai.strumenti.guida.guida(contesto, app: str = "", cerca: str = "") -> dict` registrato come
    `Strumento("guida", …, rischio="lettura", concorrente=True, ovunque=True)`:
    - `app` → `{"app", "titolo", "indirizzo", "testo"}` (`testo` = `in_testo` della guida per quella persona);
      `app` non tra le visibili → `ErroreStrumento("Nessuna guida per «<app>» tra le app che l'utente vede.")`;
    - `cerca` → `{"trovati": [{"app", "titolo", "indirizzo", "estratto"}]}` (indirizzo con `#ancora`);
    - nessuno dei due → `{"guide": [{"app", "titolo", "indirizzo"}]}`.
    Descrizione dello strumento: «La guida d'uso di AdaBox e delle sue app, come la vede l'utente: per le domande su come
    si fa una cosa, dove si trova una pagina, a cosa serve un pulsante o un'icona. Con `app` (es. "ai", "vendite",
    "adabox" per le basi) dà la guida intera; con `cerca` le sezioni più vicine.»
  - `ai.condizioni_guida.ricerca_web(utente, azienda) -> bool` = `ai.ricerca.disponibile(azienda)`;
    `ai.condizioni_guida.voce(utente, azienda) -> bool` = `voce.dettatura_disponibile(azienda) or voce.servizio_per(azienda) is not None`.
  - regola del prompt (testo esatto): «- Per le domande su come si usa AdaBox o una sua app (come si fa, dove si trova,
    a cosa serve un pulsante) leggi la guida con lo strumento guida e rispondi da lì, con il link alla sezione; se la
    guida non lo dice, dillo. Se l'app non ha una guida, rispondi come sempre dalle viste.»

- [ ] **Step 1: Scrivi i test che falliscono**

```python
def test_ada_legge_solo_le_guide_che_la_persona_vede(db, utente_senza_vendite, contesto_ai):
    with pytest.raises(ErroreStrumento):
        guida(contesto_ai(utente_senza_vendite), app="vendite")
    assert {g["app"] for g in guida(contesto_ai(utente_senza_vendite))["guide"]} >= {"adabox"}

def test_la_guida_per_ada_non_ha_le_sezioni_nascoste(db, lettore_ai, contesto_ai):
    testo = guida(contesto_ai(lettore_ai), app="ai")["testo"]
    assert "Creare un'area di lavoro" not in testo          # sezione {permesso: ai.add_progettochat} della guida Chat AI

def test_cerca_restituisce_sezioni_con_indirizzo(db, superutente, contesto_ai):
    trovati = guida(contesto_ai(superutente), cerca="salvare grafico")["trovati"]
    assert trovati and trovati[0]["indirizzo"].startswith("/guida/ai/#")

def test_la_regola_della_guida_nel_prompt():
    from ai.motore import prompt
    assert "lo strumento guida" in prompt.SISTEMA

def test_condizioni_web_e_voce_registrate():
    from core.registry import hooks
    assert {"ai.ricerca_web", "ai.voce"} <= set(hooks.condizioni_guida())
```

`test_la_guida_per_ada_non_ha_le_sezioni_nascoste` e `test_cerca_…` dipendono dalla guida «Chat AI» del Task 7: si
scrivono qui e passano alla fine del Task 7 (annotarlo nel commit del Task 6 se si esegue un task alla volta).

- [ ] **Step 2: Lancia i test e verifica che falliscano.**
  Run: `/opt/adabox-hub/.venv/bin/pytest -q -p no:cacheprovider addons/ai/tests/test_guida_strumento.py` — Expected: FAIL.
- [ ] **Step 3: Implementa** strumento, condizioni, registrazioni e regola del prompt.
- [ ] **Step 4: Lancia i test** (tranne i due che aspettano il Task 7) **e i test del prompt e degli strumenti di base**
  (`addons/ai/tests/test_nomi_strumenti.py`, `test_prompt_misure.py`, `test_strumenti_app.py`, `test_strumenti_pagine.py`). Expected: PASS.
- [ ] **Step 5: Commit** — `feat(ai): Ada legge le guide`

---

### Task 7: Le guide «AdaBox: le basi» e «Chat AI»

**Files:**
- Create: `core/guida.md`
- Create: `addons/ai/guida.md`
- Create: `addons/ai/static/ai/guida/pagina.svg` (lo schema numerato della bozza C: colonna con Preferiti (1) e Aree
  (2), risposta con grafico (3), campo (4), «?» (5); colori del tema, testo dentro l'SVG assente: i numeri e basta)
- Modify: `addons/ai/__manifest__.py` (`"version": "1.72.0"`)
- Test: `core/tests/test_guida_valide.py` (già scritto), `addons/ai/tests/test_guida_strumento.py` (Task 6)

**Interfaces:**
- Consumes: il formato (Task 2), le condizioni (Task 1), le condizioni `ai.ricerca_web` e `ai.voce` (Task 6).

**Contenuto di `core/guida.md`** — «AdaBox: le basi»: entrare (password, accesso in due passaggi); la barra in alto (le
app, «Cerca ovunque», il «?», il profilo); la Dashboard; le liste (filtri, ricerche salvate, esportare); il dettaglio di
un record (chatter, allegati, attività); le approvazioni; il tuo profilo (azienda predefinita, pagina con cui si apre
l'app sul telefono, due passaggi); `## Per chi amministra {permesso: core.change_parametro}` (utenti e ruoli,
impostazioni, applicazioni). **Ogni frase va verificata sul codice e sulla pagina vera prima di scriverla**: nomi di
pulsanti e voci esattamente come nell'interfaccia; ciò che non si trova nel codice non si scrive.

**Contenuto di `addons/ai/guida.md`** — «Chat AI», come la bozza C con le correzioni della spec:
- la pagina in breve (`![…](static:ai/guida/pagina.svg)` e i cinque punti);
- le icone in tre gruppi («nel campo», «su grafici, tabelle e chat», «nella barra della chat»), ognuna con
  `[[icona …|…]]` e una riga; la ricerca sul web sotto `{se: ai.ricerca_web}`, la voce sotto `{se: ai.voce}`, la
  memoria sotto `{funzione: ai.memoria}`, le pianificate sotto `{funzione: ai.pianificate}`; «Salva in Analisi» (icona
  `icon-bar-chart`) sotto `{app: grafici}`;
- come si fa: «Salvare un grafico e metterlo in dashboard» (la stella; poi «Salva in Analisi» sotto
  `{app: grafici}`), «Creare un'area di lavoro» `{permesso: ai.add_progettochat}` (con «Scrivi con Ada»), «Farti
  ricordare una cosa» `{funzione: ai.memoria}`;
- «Chiedilo ad Ada»: quattro domande d'esempio;
- nessun riferimento a giro guidato e «Primi passi» (arrivano nel pacchetto 2).

- [ ] **Step 1: Scrivi le due guide e lo schema**, verificando sul codice (`addons/ai/templates/ai/chat.html`,
  `_artifact.html`, `addons/grafici/templates/grafici/_salva_artifact.html`, `core/templates/core/…`) ogni nome.
- [ ] **Step 2: Lancia i test di validità e quelli dello strumento**
  Run: `/opt/adabox-hub/.venv/bin/pytest -q -p no:cacheprovider core/tests/test_guida_valide.py addons/ai/tests/test_guida_strumento.py`
  Expected: PASS (compresi i due test del Task 6 che aspettavano questa guida).
- [ ] **Step 3: Guarda le due pagine rese** con il client di test (`/guida/` e `/guida/ai/` da superutente e da
  lettore) e controlla che il lettore non veda le sezioni per chi crea aree né «Per chi amministra».
- [ ] **Step 4: Alza la versione di AI** e commit — `docs(kernel, ai): le guide «AdaBox: le basi» e «Chat AI»`

---

### Task 8: Verifica finale e PR

- [ ] **Step 1: Test dei moduli toccati su database nuovo**
  Run: `/opt/adabox-hub/.venv/bin/pytest -q -p no:cacheprovider core/tests/test_guida.py core/tests/test_guida_pagina.py core/tests/test_guida_valide.py core/tests/test_home.py theme/tests addons/ai/tests`
  Expected: tutti passati (controllare le righe `N passed`; i log di axes contengono «failed»).
- [ ] **Step 2: Revisione del diff** con la skill `code-review` (livello medium) e correzione dei rilievi veri, ognuno
  con il suo test.
- [ ] **Step 3: Push del ramo e PR** con `gh` (titolo «feat(kernel, ai): la guida per chi usa l'applicazione»), corpo
  nello stile delle PR della revisione di Ada: cosa cambia, prove, «Dopo l'unione: `git merge --ff-only origin/main`,
  `modulo aggiorna --tutti`, `collectstatic --noinput`; kernel cambiato (`_header.html`, `context_processors.py`):
  ricarica di gunicorn se non parte da sola». Fine del corpo: `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
