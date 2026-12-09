"""Fonti riservate: quali sono e cosa ha letto uno strumento (piano 2026-11-18-chat-riservate)."""
import pytest
from django.contrib.auth.models import User

from ai.models import Conversazione
from core import parametri
from core.models import Azienda


@pytest.fixture
def azienda(db):
    return Azienda.objects.get(pk=1)


def test_campi_e_impostazione_di_partenza(azienda):
    from documenti.models import Cartella
    c = Conversazione.objects.create(utente=User.objects.create_user("u"))
    assert c.riservata is False and c.riservata_motivo == ""
    assert parametri.leggi("ai.app_riservate", azienda) == ""
    assert Cartella.objects.create(azienda=azienda, nome="Archivio").riservata is False


# --- Task 2: quali fonti sono riservate e cosa ha letto uno strumento ---

import json

from ai import riservatezza


def _riserva_app(azienda, testo):
    parametri.scrivi("ai.app_riservate", testo, azienda)


def _cartelle(azienda):
    from documenti.models import Cartella, Documento
    personale = Cartella.objects.create(azienda=azienda, nome="Personale", riservata=True)
    buste = Cartella.objects.create(azienda=azienda, nome="Buste paga", padre=personale)
    altro = Cartella.objects.create(azienda=azienda, nome="Altro")
    doc_buste = Documento.objects.create(azienda=azienda, cartella=buste, nome="busta.pdf")
    doc_altro = Documento.objects.create(azienda=azienda, cartella=altro, nome="listino.pdf")
    return {"personale": personale, "altro": altro, "doc_buste": doc_buste, "doc_altro": doc_altro}


def test_app_riservate_normalizza(azienda):
    _riserva_app(azienda, " Personale, BANCA ,")
    assert riservatezza.app_riservate(azienda) == {"personale", "banca"}


def test_vista_di_app_riservata(azienda):
    _riserva_app(azienda, "personale")
    assert riservatezza.fonte_riservata("cerca_record", {"vista": "personale.dipendenti"}, "[]", azienda) == "app «personale»"
    assert riservatezza.fonte_riservata("cerca_record", {"vista": "vendite.ordini"}, "[]", azienda) == ""


def test_misura_con_componente_riservato(azienda, monkeypatch):
    from core import misure
    finta = misure.Misura(nome="fatturazione.saldo", etichetta="Saldo", definizione="", app="fatturazione",
                          componenti=(misure.Componente(vista="banca.movimenti", misura="count"),))
    monkeypatch.setattr(misure, "per_nome", lambda nome: finta)
    _riserva_app(azienda, "banca")
    assert riservatezza.fonte_riservata("misura", {"nome": "fatturazione.saldo"}, "{}", azienda) == "app «banca»"
    assert riservatezza.fonte_riservata("grafico", {"misura_aziendale": "fatturazione.saldo"}, "{}", azienda) == "app «banca»"


def test_strumento_di_app_riservata(azienda):
    _riserva_app(azienda, "calendario")
    assert riservatezza.fonte_riservata("calendario_agenda", {}, "{}", azienda, app_strumento="calendario") == "app «calendario»"
    assert riservatezza.fonte_riservata("data_e_ora", {}, "{}", azienda) == ""


def test_analisi_riservata_se_c_e_un_app_riservata(azienda):
    assert riservatezza.fonte_riservata("analisi_leggi_pagina", {"id": 1}, "{}", azienda) == ""
    _riserva_app(azienda, "personale")
    assert riservatezza.fonte_riservata("analisi_leggi_pagina", {"id": 1}, "{}", azienda) != ""


def test_documento_in_sottocartella_riservata(azienda):
    c = _cartelle(azienda)
    assert riservatezza.fonte_riservata("leggi_documento", {"id": c["doc_buste"].pk}, "", azienda) == "cartella «Personale»"
    assert riservatezza.fonte_riservata("leggi_foglio", {"id": c["doc_altro"].pk}, "", azienda) == ""
    c["altro"].padre = c["personale"]                 # spostata sotto la riservata: vale subito
    c["altro"].save()
    assert riservatezza.fonte_riservata("leggi_documento", {"id": c["doc_altro"].pk}, "", azienda) == "cartella «Personale»"


def test_cerca_conoscenza_risultati_misti(azienda):
    c = _cartelle(azienda)
    risultati = [{"n": 1, "vista": "documenti.documenti", "id": c["doc_buste"].pk},
                 {"n": 2, "vista": "documenti.documenti", "id": c["doc_altro"].pk}]
    contenuto = json.dumps({"risultati": risultati}, ensure_ascii=False)
    assert riservatezza.fonte_riservata("cerca_conoscenza", {"domanda": "x"}, contenuto, azienda) == "cartella «Personale»"
    assert [r["n"] for r in riservatezza.risultati_ammessi(risultati, azienda)] == [2]
    troncato = contenuto[:75] +"\n[…risultato troncato: 999 caratteri in tutto]"      # JSON rotto: si legge lo stesso
    assert riservatezza.fonte_riservata("cerca_conoscenza", {}, troncato, azienda) == "cartella «Personale»"


def test_cerca_conoscenza_record_di_app_riservata(azienda):
    _riserva_app(azienda, "personale")
    contenuto = json.dumps({"risultati": [{"n": 1, "vista": "personale.dipendenti", "id": 4}]})
    assert riservatezza.fonte_riservata("cerca_conoscenza", {}, contenuto, azienda) == "app «personale»"


def test_segna_tiene_il_primo_motivo(azienda):
    c = Conversazione.objects.create(utente=User.objects.create_user("v"))
    riservatezza.segna(c, "app «personale»")
    riservatezza.segna(c, "cartella «X»")
    c.refresh_from_db()
    assert c.riservata and c.riservata_motivo == "app «personale»"


# --- Revisione finale: dati che entrano prima di qualunque strumento, viste generiche dei Documenti, voce ---

from types import SimpleNamespace


def test_motivo_record(azienda):
    c = _cartelle(azienda)
    _riserva_app(azienda, "personale")
    assert riservatezza.motivo_record(SimpleNamespace(modulo="personale"), object(), azienda) == "app «personale»"
    assert riservatezza.motivo_record(SimpleNamespace(modulo="documenti"), c["doc_buste"], azienda) == "cartella «Personale»"
    assert riservatezza.motivo_record(SimpleNamespace(modulo="documenti"), c["personale"], azienda) == "cartella «Personale»"
    assert riservatezza.motivo_record(SimpleNamespace(modulo="documenti"), c["doc_altro"], azienda) == ""
    assert riservatezza.motivo_record(SimpleNamespace(modulo="vendite"), object(), azienda) == ""


def test_motivo_pagina(azienda):
    c = _cartelle(azienda)
    assert riservatezza.motivo_pagina("/grafici/pagina/1/", azienda) == ""
    _riserva_app(azienda, "personale")
    assert riservatezza.motivo_pagina("/personale/dipendenti/3/", azienda) == "app «personale»"
    assert riservatezza.motivo_pagina(f"/documenti/documenti/{c['doc_buste'].pk}/", azienda) == "cartella «Personale»"
    assert riservatezza.motivo_pagina(f"/documenti/cartelle/{c['personale'].pk}/", azienda) == "cartella «Personale»"
    assert riservatezza.motivo_pagina(f"/documenti/documenti/{c['doc_altro'].pk}/", azienda) == ""
    assert riservatezza.motivo_pagina("/grafici/pagina/1/", azienda) != ""      # Analisi: dati di ogni app
    assert riservatezza.motivo_pagina("/vendite/ordini/", azienda) == ""


def test_documenti_con_le_viste_generiche(azienda):
    """cerca_record/leggi_record su documenti.* mostrano nomi e percorsi dei documenti riservati."""
    assert riservatezza.fonte_riservata("cerca_record", {"vista": "documenti.documenti"}, "[]", azienda) == ""
    c = _cartelle(azienda)
    assert riservatezza.fonte_riservata("leggi_record", {"vista": "documenti.documenti", "id": c["doc_buste"].pk}, "{}",
                                        azienda) == "cartella «Personale»"
    assert riservatezza.fonte_riservata("leggi_record", {"vista": "documenti.documenti", "id": c["doc_altro"].pk}, "{}",
                                        azienda) == ""
    assert riservatezza.fonte_riservata("cerca_record", {"vista": "documenti.documenti"}, "[]", azienda) != ""
    assert riservatezza.fonte_riservata("aggrega_record", {"vista": "documenti.cartelle"}, "[]", azienda) != ""


def test_lettura_ad_alta_voce_solo_locale_nelle_chat_riservate(azienda, monkeypatch):
    from ai import voce
    from ai.models import ServizioVoce
    monkeypatch.setattr(voce, "accesa", lambda az: True)
    monkeypatch.setattr(voce, "url_locale", lambda: "http://speaches:8000")
    parametri.scrivi("ai.voce_cloud", True, azienda)
    cloud = ServizioVoce.objects.create(nome="Cartesia", tipo=ServizioVoce.CARTESIA)
    assert voce.servizio_per(azienda) == cloud
    assert voce.servizio_per(azienda, solo_locale=True) is None
    locale = ServizioVoce.objects.create(nome="Kokoro", tipo=ServizioVoce.KOKORO)
    assert voce.servizio_per(azienda, solo_locale=True) == locale


def test_dashboard_con_un_pezzo_riservato(azienda):
    _riserva_app(azienda, "personale")
    pezzi = [{"tipo": "kpi", "misura_aziendale": "fatturazione.fatturato"}, {"tipo": "barre", "vista": "personale.dipendenti", "per": "reparto"}]
    assert riservatezza.fonte_riservata("analisi_crea_dashboard", {"titolo": "X", "pezzi": pezzi}, "{}", azienda) == "app «personale»"
    assert riservatezza.fonte_riservata("analisi_crea_dashboard", {"titolo": "X", "pezzi": pezzi[:1]}, "{}", azienda) == ""


# --- Viste di altre app che mostrano nomi, percorsi o contenuti dei file dei Documenti (es. SharePoint) ---

from django.apps import apps

serve_sharepoint = pytest.mark.skipif(not apps.is_installed("sharepoint"), reason="serve sharepoint")


def _vista(nome):
    from core.viste import registry
    modulo, _, slug = nome.partition(".")
    return next(v for v in registry.viste_di(modulo) if v.slug == slug)


def _sharepoint(azienda):
    """Azienda / Personale (riservata) / Buste paga e Listini: un collegamento su Azienda, che contiene la riservata,
    e uno su Listini; un file allineato per parte."""
    from documenti.models import Cartella, Documento
    from sharepoint.models import CollegamentoSharePoint, FileSharePoint
    radice = Cartella.objects.create(azienda=azienda, nome="Azienda")
    personale = Cartella.objects.create(azienda=azienda, nome="Personale", padre=radice, riservata=True)
    buste = Cartella.objects.create(azienda=azienda, nome="Buste paga", padre=personale)
    listini = Cartella.objects.create(azienda=azienda, nome="Listini")
    busta = Documento.objects.create(azienda=azienda, cartella=buste, nome="Rossi 2026-11.pdf")
    listino = Documento.objects.create(azienda=azienda, cartella=listini, nome="listino.pdf")
    tutto = CollegamentoSharePoint.objects.create(azienda=azienda, nome="Tutto", cartella=radice)
    solo_listini = CollegamentoSharePoint.objects.create(azienda=azienda, nome="Listini", cartella=listini)
    return {"tutto": tutto, "listini": solo_listini, "personale": personale,
            "file_busta": FileSharePoint.objects.create(azienda=azienda, collegamento=tutto, documento=busta, id_esterno="1",
                                                        percorso="Personale/Buste paga/Rossi 2026-11.pdf"),
            "file_listino": FileSharePoint.objects.create(azienda=azienda, collegamento=solo_listini, documento=listino,
                                                          id_esterno="2", percorso="listino.pdf")}


@serve_sharepoint
def test_le_viste_di_sharepoint_dichiarano_da_sole_i_file_dei_documenti():
    assert riservatezza.legami_documenti(_vista("sharepoint.file")) == [("documento", "documento")]
    assert riservatezza.legami_documenti(_vista("sharepoint.collegamenti")) == [("cartella", "cartella")]
    assert riservatezza.legami_documenti(_vista("contatti.contatti")) == []
    assert riservatezza.legami_documenti(_vista("documenti.documenti")) == []        # i Documenti hanno le regole loro


@serve_sharepoint
def test_file_allineati_e_collegamenti_con_cartelle_riservate(azienda):
    f = riservatezza.fonte_riservata
    s = _sharepoint(azienda)
    motivo = "cartella «Azienda / Personale»"
    assert f("leggi_record", {"vista": "sharepoint.file", "id": s["file_busta"].pk}, "{}", azienda) == motivo
    assert f("leggi_record", {"vista": "sharepoint.file", "id": s["file_listino"].pk}, "{}", azienda) == ""
    assert f("cerca_record", {"vista": "sharepoint.file"}, "[]", azienda) == motivo
    # il collegamento porta con sé le sottocartelle: conta anche una riservata dentro (i nomi dei file nell'esito)
    assert f("leggi_record", {"vista": "sharepoint.collegamenti", "id": s["tutto"].pk}, "{}", azienda) == motivo
    assert f("leggi_record", {"vista": "sharepoint.collegamenti", "id": s["listini"].pk}, "{}", azienda) == ""
    assert f("aggrega_record", {"vista": "sharepoint.collegamenti", "per": "verso"}, "{}", azienda) == motivo
    assert f("anteprima_modifica", {"vista": "sharepoint.collegamenti", "id": s["tutto"].pk}, "{}", azienda) == motivo
    assert f("analisi_crea_dashboard", {"pezzi": [{"tipo": "barre", "vista": "sharepoint.file", "per": "collegamento"}]},
             "{}", azienda) == motivo
    assert f("descrivi_vista", {"vista": "sharepoint.file"}, "{}", azienda) == ""       # solo i campi, nessun dato
    # nessun record tocca le cartelle riservate: la lettura è libera
    s["file_busta"].delete()
    s["tutto"].delete()
    assert f("cerca_record", {"vista": "sharepoint.file"}, "[]", azienda) == ""
    assert f("cerca_record", {"vista": "sharepoint.collegamenti"}, "[]", azienda) == ""
    s["personale"].riservata = False
    s["personale"].save()
    assert f("cerca_record", {"vista": "sharepoint.file"}, "[]", azienda) == ""


@serve_sharepoint
def test_pagine_record_e_conoscenza_delle_viste_di_sharepoint(azienda):
    s = _sharepoint(azienda)
    motivo = "cartella «Azienda / Personale»"
    assert riservatezza.motivo_record(_vista("sharepoint.file"), s["file_busta"], azienda) == motivo
    assert riservatezza.motivo_record(_vista("sharepoint.file"), s["file_listino"], azienda) == ""
    assert riservatezza.motivo_record(_vista("sharepoint.collegamenti"), s["tutto"], azienda) == motivo
    assert riservatezza.motivo_pagina("/sharepoint/file/", azienda) == motivo
    assert riservatezza.motivo_pagina(f"/sharepoint/file/{s['file_listino'].pk}/", azienda) == ""
    assert riservatezza.motivo_pagina(f"/sharepoint/collegamenti/{s['tutto'].pk}/modifica/", azienda) == motivo
    assert riservatezza.motivo_pagina(f"/sharepoint/collegamenti/{s['listini'].pk}/", azienda) == ""
    risultati = [{"n": 1, "vista": "sharepoint.file", "id": s["file_busta"].pk},
                 {"n": 2, "vista": "sharepoint.file", "id": s["file_listino"].pk}]
    contenuto = json.dumps({"risultati": risultati})
    assert riservatezza.fonte_riservata("cerca_conoscenza", {}, contenuto, azienda) == motivo
    assert [r["n"] for r in riservatezza.risultati_ammessi(risultati, azienda)] == [2]


def test_consolidato_con_cartelle_riservate_in_un_altra_azienda(azienda):
    """Un conteggio su più aziende legge anche i Documenti delle altre: contano le loro cartelle riservate."""
    altra = Azienda.objects.create(nome="Altra Srl")
    _cartelle(altra)
    utente = User.objects.create_user("consolida")
    utente.profilo.aziende.set([azienda, altra])
    argomenti = {"vista": "documenti.documenti", "per": "cartella", "aziende": "tutte"}
    assert riservatezza.fonte_riservata("aggrega_record", {"vista": "documenti.documenti"}, "{}", azienda, utente=utente) == ""
    assert riservatezza.fonte_riservata("aggrega_record", argomenti, "{}", azienda, utente=utente) != ""


# --- Chiedi ad Ada sulle pagine dei Documenti: con cartelle riservate è libera solo la scheda di un record libero ---

MOTIVO_DOCUMENTI = "Documenti con cartelle riservate"


def _documenti_con_altri_record(azienda):
    from documenti.models import Condivisione, Richiesta
    c = _cartelle(azienda)
    u = User.objects.create_user("chiede")
    scadenza = "2030-01-01"
    c["richiesta_libera"] = Richiesta.objects.create(azienda=azienda, titolo="Listino nuovo", cartella=c["altro"],
                                                     destinatario=u, richiesta_da=u, scadenza=scadenza)
    c["link_documenti"] = Condivisione.objects.create(azienda=azienda, nome="Per il notaio", creata_da=u,
                                                      scadenza=scadenza)
    c["link_documenti"].documenti.set([c["doc_buste"]])
    return c


@pytest.mark.parametrize("pagina", [
    "/documenti/", "/documenti/?cartella={personale}", "/documenti/?cartella={altro}", "/documenti/?q=busta",
    "/documenti/?cartella=cestino", "/documenti/documenti/", "/documenti/documenti/?q=busta", "/documenti/cartelle/",
    "/documenti/documenti/pivot/", "/documenti/richieste/", "/documenti/richieste/kanban/", "/documenti/condivisioni/",
    "/documenti/spazi/", "/documenti/quote/", "/documenti/tag/", "/documenti/carica/", "/documenti/richiesta/1/carica/",
    "/documenti/documenti/{doc_altro}/modifica/", "/documenti/cartelle/{altro}/modifica/", "/documenti/cartelle/nuovo/",
    "/documenti/richieste/{richiesta_libera}/", "/documenti/condivisioni/{link_documenti}/",
])
def test_pagine_dei_documenti_riservate_se_ci_sono_cartelle_riservate(azienda, pagina):
    """Archivio (con qualunque cartella o ricerca), liste e altre pagine mostrano nomi di documenti e cartelle di tutto
    l'archivio (l'albero, le scelte di un form, i record collegati): contano come riservate, come per gli strumenti."""
    c = _documenti_con_altri_record(azienda)
    url = pagina.format(**{k: v.pk for k, v in c.items()})
    assert riservatezza.motivo_pagina(url, azienda) == MOTIVO_DOCUMENTI


def test_schede_dei_documenti_e_delle_cartelle(azienda):
    c = _cartelle(azienda)
    from documenti.models import Cartella
    buste = Cartella.objects.get(nome="Buste paga")
    assert riservatezza.motivo_pagina(f"/documenti/documenti/{c['doc_altro'].pk}/", azienda) == ""
    assert riservatezza.motivo_pagina(f"/documenti/documenti/{c['doc_altro'].pk}", azienda) == ""
    assert riservatezza.motivo_pagina(f"/documenti/documenti/{c['doc_altro'].pk}/?pagina=2", azienda) == ""
    assert riservatezza.motivo_pagina(f"/documenti/cartelle/{c['altro'].pk}/", azienda) == ""
    assert riservatezza.motivo_pagina(f"/documenti/documenti/{c['doc_buste'].pk}/", azienda) == "cartella «Personale»"
    assert riservatezza.motivo_pagina(f"/documenti/cartelle/{buste.pk}/", azienda) == "cartella «Personale»"


def test_pagine_dei_documenti_senza_cartelle_riservate(azienda):
    c = _cartelle(azienda)
    c["personale"].riservata = False
    c["personale"].save()
    for url in ("/documenti/", f"/documenti/?cartella={c['personale'].pk}", "/documenti/documenti/",
                "/documenti/richieste/", f"/documenti/documenti/{c['doc_buste'].pk}/modifica/"):
        assert riservatezza.motivo_pagina(url, azienda) == "", url


def test_pagine_strumenti_e_record_dei_documenti_con_la_stessa_regola(azienda):
    """La pagina di un record, leggi_record di Ada e il record mandato a «Riassumi» o «Scrivi con Ada» dicono lo
    stesso: una condivisione che porta un documento riservato non è più libera perché non ha una cartella."""
    from core.viste import registry
    c = _documenti_con_altri_record(azienda)
    viste = {v.slug: v for v in registry.viste_di("documenti")}
    for slug, chiave in [("documenti", "doc_buste"), ("documenti", "doc_altro"), ("cartelle", "altro"),
                         ("cartelle", "personale"), ("richieste", "richiesta_libera"),
                         ("condivisioni", "link_documenti")]:
        pk = c[chiave].pk
        pagina = riservatezza.motivo_pagina(f"/documenti/{slug}/{pk}/", azienda)
        strumento = riservatezza.fonte_riservata("leggi_record", {"vista": f"documenti.{slug}", "id": pk}, "{}", azienda)
        record = riservatezza.motivo_record(viste[slug], c[chiave], azienda)
        assert pagina == strumento == record, (slug, chiave)
    assert riservatezza.motivo_record(viste["condivisioni"], c["link_documenti"], azienda) == MOTIVO_DOCUMENTI
    from documenti.models import Cartella
    assert riservatezza.motivo_record(viste["cartelle"], Cartella(), azienda) == ""     # nuovo: ad Ada va solo il tipo


# --- Pagine comuni e schede delle altre app con le sole cartelle riservate (nessuna app riservata) ---

def _aperta(azienda, cartella, titolo="Certificato", destinatario=None):
    from documenti.models import Richiesta
    destinatario = destinatario or User.objects.get_or_create(username="destinatario")[0]
    return Richiesta.objects.create(azienda=azienda, titolo=titolo, cartella=cartella, destinatario=destinatario,
                                    scadenza="2030-01-01")


def test_cerca_ovunque_con_cartelle_riservate(azienda):
    """«Cerca ovunque» elenca i primi record di ogni vista che si cerca, anche nomi di documenti e percorsi di
    cartelle: con cartelle riservate nell'azienda conta come riservata, qualunque cosa si cerchi."""
    c = _cartelle(azienda)
    assert riservatezza.motivo_pagina("/cerca/?q=busta", azienda) == MOTIVO_DOCUMENTI
    assert riservatezza.motivo_pagina("/cerca/", azienda) == MOTIVO_DOCUMENTI
    c["personale"].riservata = False
    c["personale"].save()
    assert riservatezza.motivo_pagina("/cerca/?q=busta", azienda) == ""


@pytest.mark.parametrize("pagina", ["/", "/dashboard/", "/grafici/", "pagina di Analisi", "/vendite/ordini/"])
def test_dashboard_e_analisi_restano_libere_con_le_sole_cartelle(azienda, pagina):
    """Dei Documenti la Dashboard mostra solo numeri: le sole cartelle riservate, anche con richieste aperte verso una
    riservata, non rendono riservate Dashboard e Analisi. Anche una pagina di Analisi vera, con un KPI sui Documenti e
    un grafico sulle vendite."""
    from documenti.models import Cartella
    _cartelle(azienda)
    _aperta(azienda, Cartella.objects.get(nome="Buste paga"))
    if pagina == "pagina di Analisi":
        if not apps.is_installed("grafici"):
            pytest.skip("serve grafici")
        u = User.objects.create_user("analista")
        pagina = f"/grafici/pagina/{_pagina(u, _grafico(u, tipo='kpi'), _grafico(u, 'vendite.ordini', per='cliente')).pk}/"
    assert riservatezza.motivo_pagina(pagina, azienda) == ""


@pytest.mark.parametrize("pagina", ["/attivita/", "/attivita", "/riepilogo/", "/riepilogo/impostazioni/"])
def test_pagine_con_le_attivita_e_le_richieste_di_documenti(azienda, pagina):
    """«Le mie attività» e «Il mio riepilogo» mostrano «Carica il documento: <titolo>» delle richieste aperte: senza
    sapere chi chiede, riservate se nell'azienda ce n'è una aperta verso una cartella riservata o sotto una riservata,
    libere altrimenti."""
    from documenti.models import Cartella, Richiesta
    c = _cartelle(azienda)
    assert riservatezza.motivo_pagina(pagina, azienda) == ""                         # nessuna richiesta
    _aperta(azienda, c["altro"], "Listino nuovo")
    assert riservatezza.motivo_pagina(pagina, azienda) == ""                         # verso una cartella libera
    altra = Azienda.objects.create(nome="Altra Srl")
    _aperta(altra, _cartelle(altra)["personale"])
    assert riservatezza.motivo_pagina(pagina, azienda) == ""                         # in un'altra azienda
    richiesta = _aperta(azienda, Cartella.objects.get(azienda=azienda, nome="Buste paga"))
    assert riservatezza.motivo_pagina(pagina, azienda) == "cartella «Personale»"     # sotto la riservata
    richiesta.stato = Richiesta.COMPLETATA                                           # chiusa: l'attività non c'è più
    richiesta.save()
    assert riservatezza.motivo_pagina(pagina, azienda) == ""


def _contatti_con_allegati(azienda):
    """Rossi con un allegato raccolto da «Personale / Contratti» (cartella degli allegati dei contatti, sotto la
    riservata), Bianchi con un documento collegato in una cartella libera, Verdi senza documenti."""
    from contatti.models import Contatto
    from core.generici import ct_di
    from core.models import Allegato
    from documenti.models import Cartella, Documento
    c = _cartelle(azienda)
    ct = ct_di(Contatto)
    Cartella.objects.create(azienda=azienda, nome="Contratti", padre=c["personale"], modello=ct)
    rossi, bianchi, verdi = (Contatto.objects.create(azienda=azienda, nome=n) for n in ("Rossi", "Bianchi", "Verdi"))
    allegato = Allegato.objects.create(content_type=ct, object_id=rossi.pk, file="allegati/contratto-rossi.pdf",
                                       nome="contratto-rossi.pdf", azienda=azienda)
    Documento.objects.create(azienda=azienda, cartella=c["altro"], nome="offerta.pdf", content_type=ct,
                             object_id=bianchi.pk)
    return {**c, "rossi": rossi, "bianchi": bianchi, "verdi": verdi, "allegato": allegato}


def test_scheda_di_un_record_con_documenti_in_cartelle_riservate(azienda, client):
    """La scheda di un record di qualunque app ha la sezione «Documenti» con nome e cartella dei documenti collegati
    al record (gli allegati raccolti dalla cartella del suo tipo di record): riservata se uno sta in una cartella
    riservata o sotto una riservata. La lista non li mostra."""
    from documenti.models import Documento
    c = _contatti_con_allegati(azienda)
    assert Documento.objects.get(nome="contratto-rossi.pdf").cartella.nome == "Contratti"
    client.force_login(User.objects.create_superuser("vede", "vede@example.com", "x"))
    assert "contratto-rossi.pdf" in client.get(f"/contatti/contatti/{c['rossi'].pk}/").content.decode()
    assert riservatezza.motivo_pagina(f"/contatti/contatti/{c['rossi'].pk}/", azienda) == "cartella «Personale»"
    assert riservatezza.motivo_pagina(f"/contatti/contatti/{c['bianchi'].pk}/", azienda) == ""
    assert riservatezza.motivo_pagina(f"/contatti/contatti/{c['verdi'].pk}/", azienda) == ""
    assert riservatezza.motivo_pagina("/contatti/contatti/", azienda) == ""
    c["personale"].riservata = False
    c["personale"].save()
    assert riservatezza.motivo_pagina(f"/contatti/contatti/{c['rossi'].pk}/", azienda) == ""


def test_scheda_di_un_record_con_tanti_documenti_stesse_query(azienda):
    """Una query per i documenti collegati, non una per documento."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    from contatti.models import Contatto
    from core.generici import ct_di
    from documenti.models import Documento
    c = _cartelle(azienda)
    uno, tanti = (Contatto.objects.create(azienda=azienda, nome=n) for n in ("Uno", "Tanti"))
    for contatto, quanti in ((uno, 1), (tanti, 6)):
        for i in range(quanti):
            Documento.objects.create(azienda=azienda, cartella=c["altro"], nome=f"{contatto.nome}-{i}.pdf",
                                     content_type=ct_di(Contatto), object_id=contatto.pk)

    def query(contatto):
        with CaptureQueriesContext(connection) as fatte:
            assert riservatezza.motivo_pagina(f"/contatti/contatti/{contatto.pk}/", azienda) == ""
        return len(fatte)
    query(uno)
    assert query(uno) == query(tanti)


def test_riassumi_e_scrivi_con_ada_non_mandano_i_documenti_collegati(azienda):
    """«Riassumi con Ada» e «Scrivi con Ada» sul record mandano campi e chatter (aiuto_testi.descrivi_record), non i
    documenti collegati né i nomi degli allegati: il record resta libero. Se un giorno li mandassero, motivo_record
    dovrà guardare i documenti collegati come la scheda (_motivo_documenti_collegati)."""
    from ai import aiuto_testi
    from core import chatter
    from core.viste import registry
    c = _contatti_con_allegati(azienda)
    chatter.scrivi(c["rossi"], None, "", tipo="nota", allegati=[c["allegato"]])
    vista = registry.per_modello(type(c["rossi"]))
    assert "contratto-rossi" not in aiuto_testi.descrivi_record(vista, c["rossi"])
    assert riservatezza.motivo_record(vista, c["rossi"], azienda) == ""


# --- Dashboard e Analisi con grafici salvati sui Documenti, posta in arrivo, attività di chi chiede ---

def _grafico(utente, vista="documenti.documenti", tipo="barre", per="cartella"):
    from grafici.models import Grafico
    spec = {"vista": vista, "misura": "count", **({"per": per} if tipo != "kpi" else {})}
    return Grafico.objects.create(utente=utente, titolo=f"{vista} {tipo}", tipo=tipo, spec=spec)


def _pagina(utente, *grafici, **campi):
    from grafici.models import Pagina
    return Pagina.objects.create(utente=utente, titolo=campi.pop("titolo", "Pagina"),
                                 layout={"widget": [{"id": g.id_widget} for g in grafici]}, **campi)


@pytest.fixture
def con_grafici():
    if not apps.is_installed("grafici"):
        pytest.skip("serve grafici")


def test_pagine_di_analisi_con_un_grafico_o_una_tabella_sui_documenti(azienda, con_grafici):
    """Un grafico o una tabella su una vista dei Documenti mostra nomi di documenti e cartelle (raggruppa per cartella,
    elenca le richieste): con cartelle riservate nell'azienda la pagina di Analisi che li contiene è riservata. Un KPI
    è un numero e resta libero, come i grafici sulle altre viste."""
    c = _cartelle(azienda)
    u = User.objects.create_user("analista")
    documenti, tabella = _grafico(u), _grafico(u, "documenti.richieste", "tabella", "titolo")
    kpi, vendite = _grafico(u, tipo="kpi"), _grafico(u, "vendite.ordini", per="cliente")
    for grafico in (documenti, tabella):
        assert riservatezza.motivo_pagina(f"/grafici/pagina/{_pagina(u, vendite, grafico).pk}/", azienda) == MOTIVO_DOCUMENTI
        assert riservatezza.motivo_pagina(f"/grafici/grafico/{grafico.pk}/", azienda) == MOTIVO_DOCUMENTI
    assert riservatezza.motivo_pagina(f"/grafici/pagina/{_pagina(u, kpi, vendite).pk}/", azienda) == ""
    assert riservatezza.motivo_pagina(f"/grafici/grafico/{kpi.pk}/", azienda) == ""
    _pagina(u, documenti, area=7)                                   # la dashboard di un'area di lavoro
    assert riservatezza.motivo_pagina("/grafici/area/7/", azienda) == MOTIVO_DOCUMENTI
    _pagina(u, documenti, app="vendite")                            # la scheda di un'app: è di chi la guarda
    assert riservatezza.motivo_pagina("/grafici/app/vendite/", azienda, utente=u) == MOTIVO_DOCUMENTI
    assert riservatezza.motivo_pagina("/grafici/app/vendite/", azienda, utente=User.objects.create_user("altro")) == ""
    from core.generici import ct_di
    from documenti.models import Documento                          # le altre pagine di Analisi: le regole di sempre
    Documento.objects.create(azienda=azienda, cartella=c["personale"], nome="nota.pdf", content_type=ct_di(type(kpi)),
                             object_id=kpi.pk)
    assert riservatezza.motivo_pagina(f"/grafici/salvati/{kpi.pk}/", azienda) == "cartella «Personale»"
    c["personale"].riservata = False                                # senza cartelle riservate: libera
    c["personale"].save()
    assert riservatezza.motivo_pagina("/grafici/area/7/", azienda) == ""


def test_analisi_leggi_pagina_con_un_grafico_sui_documenti(azienda, con_grafici):
    """Lo strumento che legge una pagina di Analisi segue la stessa regola della pagina: per id, titolo o area."""
    _cartelle(azienda)
    u = User.objects.create_user("analista")
    archivio = _pagina(u, _grafico(u), titolo="Archivio")
    libera = _pagina(u, _grafico(u, "vendite.ordini", per="cliente"), titolo="Vendite")
    _pagina(u, _grafico(u, "documenti.richieste", "tabella", "titolo"), titolo="Richieste", area=3)
    for valore in (str(archivio.pk), "archivio", "area:3"):
        assert riservatezza.fonte_riservata("analisi_leggi_pagina", {"pagina": valore}, "{}", azienda,
                                            utente=u) == MOTIVO_DOCUMENTI, valore
    for valore in (str(libera.pk), "Vendite", "area:9"):
        assert riservatezza.fonte_riservata("analisi_leggi_pagina", {"pagina": valore}, "{}", azienda, utente=u) == ""


def test_dashboard_di_chi_chiede_con_un_grafico_sui_documenti(azienda, con_grafici):
    """La Dashboard è di chi la guarda: riservata se la sua ha un grafico su una vista dei Documenti (anche dal
    ruolo, se non l'ha ancora disposta). Senza sapere chi chiede resta libera, come prima; i KPI restano liberi."""
    from core.models import DashboardUtente, Ruolo
    _cartelle(azienda)
    u, collega, nuovo = (User.objects.create_user(n) for n in ("analista", "collega", "nuovo"))
    DashboardUtente.objects.create(utente=u, layout={"widget": [{"id": _grafico(u).id_widget}]})
    DashboardUtente.objects.create(utente=collega, layout={"widget": [{"id": _grafico(collega, tipo="kpi").id_widget}]})
    ruolo = Ruolo.objects.create(nome="Archivisti", dashboard={"widget": [{"id": _grafico(u).id_widget}]})
    nuovo.profilo.ruolo = ruolo
    nuovo.profilo.save()
    for pagina in ("/dashboard/", "/"):
        assert riservatezza.motivo_pagina(pagina, azienda, utente=u) == MOTIVO_DOCUMENTI
        assert riservatezza.motivo_pagina(pagina, azienda, utente=nuovo) == MOTIVO_DOCUMENTI
        assert riservatezza.motivo_pagina(pagina, azienda, utente=collega) == ""
        assert riservatezza.motivo_pagina(pagina, azienda) == ""


@pytest.mark.parametrize("pagina", ["/discuss/posta/", "/discuss/posta/?filtro=attivita"])
def test_posta_in_arrivo_riservata_con_cartelle_riservate(azienda, pagina):
    """Nella «Posta in arrivo» le notifiche delle richieste di documenti restano anche dopo la chiusura e chi segue un
    documento ne riceve le modifiche: con cartelle riservate è riservata sempre, come «Cerca ovunque». Le notifiche
    sono di tutte le aziende di chi chiede: contano anche le cartelle riservate delle sue altre aziende."""
    c = _cartelle(azienda)
    assert riservatezza.motivo_pagina(pagina, azienda) == MOTIVO_DOCUMENTI       # nessuna richiesta
    c["personale"].riservata = False
    c["personale"].save()
    assert riservatezza.motivo_pagina(pagina, azienda) == ""
    altra = Azienda.objects.create(nome="Altra Srl")
    _cartelle(altra)
    u = User.objects.create_user("lavora-in-due")
    u.profilo.aziende.set([azienda])
    assert riservatezza.motivo_pagina(pagina, azienda, utente=u) == ""
    u.profilo.aziende.set([azienda, altra])
    assert riservatezza.motivo_pagina(pagina, azienda, utente=u) == MOTIVO_DOCUMENTI
    assert riservatezza.motivo_pagina(pagina, azienda) == ""


@pytest.mark.parametrize("pagina", ["/attivita/", "/riepilogo/"])
def test_le_mie_attivita_guardano_le_richieste_fatte_a_chi_chiede(azienda, pagina):
    """«Le mie attività» e «Il mio riepilogo» elencano le attività di chi le guarda in tutte le sue aziende: contano le
    richieste aperte fatte a lui, in ogni sua azienda, verso una cartella riservata di quell'azienda; non quelle fatte
    ai colleghi."""
    from documenti.models import Cartella, Richiesta
    _cartelle(azienda)
    altra = Azienda.objects.create(nome="Altra Srl")
    contratti = Cartella.objects.create(azienda=altra, nome="Contratti riservati", riservata=True)
    u, collega = User.objects.create_user("lavora-in-due"), User.objects.create_user("collega")
    u.profilo.aziende.set([azienda, altra])
    buste = Cartella.objects.get(azienda=azienda, nome="Buste paga")
    _aperta(azienda, buste, destinatario=collega)                   # al collega: per lui, non per chi chiede
    assert riservatezza.motivo_pagina(pagina, azienda, utente=u) == ""
    assert riservatezza.motivo_pagina(pagina, azienda, utente=collega) == "cartella «Personale»"
    assert riservatezza.motivo_pagina(pagina, azienda) == "cartella «Personale»"   # senza utente: come prima
    _aperta(altra, Cartella.objects.create(azienda=altra, nome="Libera"), destinatario=u)
    assert riservatezza.motivo_pagina(pagina, azienda, utente=u) == ""             # verso una cartella libera
    richiesta = _aperta(altra, contratti, destinatario=u)           # nell'altra sua azienda: compare anche qui
    assert riservatezza.motivo_pagina(pagina, azienda, utente=u) == "cartella «Contratti riservati»"
    richiesta.stato = Richiesta.ANNULLATA
    richiesta.save()
    assert riservatezza.motivo_pagina(pagina, azienda, utente=u) == ""
