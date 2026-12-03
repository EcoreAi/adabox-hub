"""Voci di menu e di «In tasca» solo a chi può davvero usare la pagina (condizioni, permessi delle ModelView, app
accesa), e il link al dettaglio di un record che chi lo apre non vede portato dove la vista indica (url_altrove)."""
import pytest
from django.contrib.auth.models import Permission, User

from core.models import Azienda, Lavoro, Modulo
from core.registry import hooks, modules
from core.registry.manifest import Manifest
from core.viste import registry

pytestmark = pytest.mark.django_db


def mai(user, azienda):
    return False


def sempre(user, azienda):
    return azienda is not None


def rotta(user, azienda):
    raise RuntimeError("condizione rotta")


@pytest.fixture
def finto(monkeypatch):
    menu = [{"label": "Aziende", "url_name": "core:aziende_lista"},
            {"label": "Mai", "url_name": "core:aziende_nuovo", "condizione": "core.tests.test_voci_usabili.mai"},
            {"label": "Con l'azienda", "url_name": "core:lavoro_lista", "condizione": "core.tests.test_voci_usabili.sempre"},
            {"label": "Rotta", "url_name": "core:attivita", "condizione": "core.tests.test_voci_usabili.rotta"}]
    m = Manifest(slug="alfa", percorso=None, name="Alfa", version="1.0.0", min_core="1.26", application=True, menu=menu)
    monkeypatch.setattr(modules, "manifests_attivi", lambda: {"alfa": m})


def test_la_condizione_della_voce_di_menu_vale_anche_per_il_superutente(finto):
    root = User.objects.create_superuser("root", "root@example.com", "x")
    app = modules.app_visibili(root, Azienda.objects.get(pk=1))[0]
    assert [v["label"] for v in app["menu"]] == ["Aziende", "Con l'azienda"]
    app = modules.app_visibili(root, None)[0]                     # senza azienda la condizione dice di no
    assert [v["label"] for v in app["menu"]] == ["Aziende"]


@pytest.fixture
def voce_nuova(monkeypatch):
    """Una voce di «In tasca» che apre il «Nuovo» di una ModelView (qui le aziende, aperta a chi ha add_azienda)."""
    monkeypatch.setattr(hooks, "_tasca", [])
    hooks.voce_tasca("Nuova azienda di prova", "core:aziende_nuovo", permission="core.add_azienda")


def _con_permesso(client, *codenames):
    u = User.objects.create_user("olga", "olga@example.com", "x")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="core", codename__in=codenames))
    client.force_login(User.objects.get(pk=u.pk))
    return u


def test_in_tasca_la_voce_di_una_vista_segue_i_permessi_della_vista(client, voce_nuova, monkeypatch):
    """Il permesso della voce non basta: se la vista non apre il «Nuovo» a questa persona (le sue regole), la voce
    non compare (prima portava a una pagina 403)."""
    _con_permesso(client, "add_azienda", "view_azienda")
    assert "Nuova azienda di prova" in client.get("/tasca/").content.decode()
    vista = registry.per_modello(Azienda)
    monkeypatch.setattr(vista, "has_add_permission", lambda request: False)
    assert client.get(vista.url("nuovo")).status_code == 403
    assert "Nuova azienda di prova" not in client.get("/tasca/").content.decode()


def test_in_tasca_condizione_e_app_spenta(client, monkeypatch):
    monkeypatch.setattr(hooks, "_tasca", [])
    hooks.voce_tasca("Mai in tasca", "core:aziende_lista", condizione=lambda request: False)
    hooks.voce_tasca("Rotta in tasca", "core:attivita", condizione=lambda request: 1 / 0)
    hooks.voce_tasca("Del CRM", "core:dashboard", modulo="crm")
    root = User.objects.create_superuser("root", "root@example.com", "x")
    client.force_login(root)
    html = client.get("/tasca/").content.decode()
    assert "Mai in tasca" not in html and "Rotta in tasca" not in html and "Del CRM" in html
    Modulo.objects.update_or_create(slug="crm", defaults={"disattivato": True})
    assert "Del CRM" not in client.get("/tasca/").content.decode()


def test_le_voci_del_kernel_seguono_l_app_accesa(client):
    """Le voci che il kernel mette in «In tasca» per i moduli (qui «Reception») spariscono con l'app spenta."""
    if "reception" not in modules.manifests_attivi():
        pytest.skip("serve la Reception")
    root = User.objects.create_superuser("root", "root@example.com", "x")
    client.force_login(root)
    assert "<strong>Reception</strong>" in client.get("/tasca/").content.decode()
    Modulo.objects.update_or_create(slug="reception", defaults={"disattivato": True})
    assert "<strong>Reception</strong>" not in client.get("/tasca/").content.decode()


def test_il_dettaglio_porta_altrove_chi_non_vede_il_record(client, monkeypatch):
    """Chi apre il dettaglio di un record che non vede (dal link di una notifica) va dove la vista indica; senza
    indicazione, 403 come prima."""
    lavoro = Lavoro.objects.create(funzione="x")
    vista = registry.per_modello(Lavoro)
    _con_permesso(client)
    url = vista.url("dettaglio", pk=lavoro.pk)
    assert client.get(url).status_code == 403
    monkeypatch.setattr(type(vista), "url_altrove", lambda self, request, pk: "/tasca/" if pk == lavoro.pk else None)
    r = client.get(url)
    assert r.status_code == 302 and r["Location"] == "/tasca/"
