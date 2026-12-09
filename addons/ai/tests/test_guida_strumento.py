"""Ada legge le guide: lo strumento guida, con le sole guide e sezioni che la persona vede."""
import pytest
from django.contrib.auth.models import Permission, User

from ai import strumenti
from ai.strumenti.guida import guida
from core.guida import fonti
from core.models import Azienda

GUIDA_AI = ("Ada risponde con i dati dell'azienda.\n\n## Salvare un grafico\n\nPremi la stella.\n\n"
            "## Creare un'area di lavoro {permesso: ai.add_progettochat}\n\nPremi «Nuova area».")


@pytest.fixture
def guide_finte(tmp_path, monkeypatch):
    kernel, ai = tmp_path / "core", tmp_path / "ai"
    kernel.mkdir()
    ai.mkdir()
    (kernel / "guida.md").write_text("Le basi.\n\n## Entrare\n\nCon la password.")
    (ai / "guida.md").write_text(GUIDA_AI)
    monkeypatch.setattr(fonti, "_cartelle", lambda: {fonti.KERNEL: kernel, "ai": ai})
    fonti.tutte.cache_clear()
    yield
    fonti.tutte.cache_clear()


def _contesto(utente):
    return strumenti.Contesto(utente=utente, azienda=Azienda.objects.get(pk=1))


@pytest.fixture
def lettore(db):
    u = User.objects.create_user("lettore", "lettore@example.com", "pass12345!")
    u.user_permissions.add(Permission.objects.get(content_type__app_label="ai", codename="view_conversazione"))
    return User.objects.get(pk=u.pk)


@pytest.fixture
def capo(db):
    return User.objects.create_superuser("capo", "capo@example.com", "pass12345!")


def test_ada_legge_solo_le_guide_che_la_persona_vede(guide_finte, db):
    semplice = User.objects.create_user("semplice", "semplice@example.com", "pass12345!")
    with pytest.raises(strumenti.ErroreStrumento):
        guida(_contesto(semplice), app="ai")
    assert [g["app"] for g in guida(_contesto(semplice))["guide"]] == ["adabox"]


def test_la_guida_per_ada_non_ha_le_sezioni_nascoste(guide_finte, lettore, capo):
    letta = guida(_contesto(lettore), app="ai")
    assert letta["indirizzo"] == "/guida/ai/" and "Salvare un grafico" in letta["testo"]
    assert "Creare un'area di lavoro" not in letta["testo"]
    assert "Creare un'area di lavoro" in guida(_contesto(capo), app="ai")["testo"]


def test_la_guida_intera_da_ad_ada_gli_indirizzi_veri_delle_sezioni(guide_finte, lettore, capo):
    sezioni = guida(_contesto(lettore), app="ai")["sezioni"]
    assert {"titolo": "Salvare un grafico", "indirizzo": "/guida/ai/#salvare-un-grafico"} in sezioni
    assert all("area" not in s["titolo"] for s in sezioni)
    assert len(guida(_contesto(capo), app="ai")["sezioni"]) == len(sezioni) + 1


def test_cerca_restituisce_sezioni_con_indirizzo(guide_finte, capo):
    trovati = guida(_contesto(capo), cerca="salvare grafico")["trovati"]
    assert trovati[0]["indirizzo"] == "/guida/ai/#salvare-un-grafico" and trovati[0]["app"] == "ai"


def test_lo_strumento_e_tra_quelli_di_ada_anche_nelle_chat_limitate(capo):
    assert "guida" in {s.nome for s in strumenti.disponibili(capo, ambito="vendite")}


def test_la_regola_della_guida_nel_prompt():
    from ai.motore import prompt
    assert "lo strumento guida" in prompt.SISTEMA


def test_condizioni_web_e_voce_registrate(db):
    from core.registry import hooks
    assert {"ai.ricerca_web", "ai.voce"} <= set(hooks.condizioni_guida())


def test_ada_legge_la_guida_di_chi_usa_il_modulo_senza_vederne_il_menu(tmp_path, monkeypatch, db):
    """Chi fa domande con «Chiedi ad Ada» (un permesso senza voci di menu) legge con Ada la guida del modulo."""
    cartelle = {}
    for slug, testo in ((fonti.KERNEL, "Le basi."), ("askada", "Le domande ad Ada.")):
        cartelle[slug] = tmp_path / slug
        cartelle[slug].mkdir()
        (cartelle[slug] / "guida.md").write_text(testo)
    monkeypatch.setattr(fonti, "_cartelle", lambda: cartelle)
    fonti.tutte.cache_clear()
    try:
        u = User.objects.create_user("domande", "domande@example.com", "pass12345!")
        with pytest.raises(strumenti.ErroreStrumento):
            guida(_contesto(u), app="askada")
        u.user_permissions.add(Permission.objects.get(content_type__app_label="askada", codename="add_domanda"))
        u = User.objects.get(pk=u.pk)
        assert guida(_contesto(u), app="askada")["testo"].startswith("Le domande ad Ada.")
    finally:
        fonti.tutte.cache_clear()
