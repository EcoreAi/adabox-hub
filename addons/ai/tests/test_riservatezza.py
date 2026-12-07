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
    assert riservatezza.motivo_pagina("/grafici/pagine/1/", azienda) == ""
    _riserva_app(azienda, "personale")
    assert riservatezza.motivo_pagina("/personale/dipendenti/3/", azienda) == "app «personale»"
    assert riservatezza.motivo_pagina(f"/documenti/documenti/{c['doc_buste'].pk}/", azienda) == "cartella «Personale»"
    assert riservatezza.motivo_pagina(f"/documenti/cartelle/{c['personale'].pk}/", azienda) == "cartella «Personale»"
    assert riservatezza.motivo_pagina(f"/documenti/documenti/{c['doc_altro'].pk}/", azienda) == ""
    assert riservatezza.motivo_pagina("/grafici/pagine/1/", azienda) != ""      # Analisi: dati di ogni app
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
