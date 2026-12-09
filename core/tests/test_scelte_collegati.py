"""Scelte dei campi collegati e opzioni dei filtri (core.viste.scelte, core.viste.filtri): solo ciò che chi guarda vede
nella lista del modello collegato, solo l'azienda corrente, per gli utenti solo quelli attivi e interni dell'azienda; il
valore che un record ha già resta tra le scelte."""
from pathlib import Path

import pytest
from django.contrib.auth.models import Group, User

import progetti
import qualita
from contatti.models import Contatto
from core.models import Azienda
from core.registry import manifest
from core.registry.groups import crea_gruppi
from core.viste import registry
from progetti.models import Progetto, Rilascio
from qualita.models import Ambiente, Collaudo

pytestmark = pytest.mark.django_db


@pytest.fixture
def scena():
    """Due progetti nella stessa azienda: Tina (Qualità «Responsabile», Progetti «Utente») è membro solo del primo."""
    for app in (progetti, qualita):
        crea_gruppi(manifest.leggi(Path(app.__file__).parent))
    azienda = Azienda.objects.get(pk=1)
    altra = Azienda.objects.create(nome="Altra")
    tina = User.objects.create_user("tina", "tina@example.com", "x", first_name="Tina")
    tina.groups.add(Group.objects.get(name="Qualità / Responsabile"), Group.objects.get(name="Progetti / Utente"))
    tina.profilo.aziende.set([azienda])
    mio = Progetto.objects.create(azienda=azienda, nome="Gestionale")
    mio.membri.add(tina)
    segreto = Progetto.objects.create(azienda=azienda, nome="Progetto riservato")
    r = {"mio": Rilascio.objects.create(azienda=azienda, progetto=mio, versione="2.4.0"),
         "segreto": Rilascio.objects.create(azienda=azienda, progetto=segreto, versione="9.9.9-riservato")}
    a = {"mio": Ambiente.objects.create(azienda=azienda, progetto=mio, nome="Staging"),
         "segreto": Ambiente.objects.create(azienda=azienda, progetto=segreto, nome="Ambiente riservato")}

    def utente(nome, **kw):
        u = User.objects.create_user(nome, f"{nome}@example.com", "x", first_name=nome.capitalize(), **kw)
        return u
    collega = utente("carla")
    collega.profilo.aziende.set([azienda])
    spento = utente("spento", is_active=False)
    spento.profilo.aziende.set([azienda])
    fuori = utente("fuori")
    fuori.profilo.aziende.set([altra])
    cliente = utente("cliente")
    cliente.profilo.aziende.set([azienda])
    cliente.profilo.esterno = True
    cliente.profilo.save()
    return {"azienda": azienda, "tina": User.objects.get(pk=tina.pk), "mio": mio, "segreto": segreto, "r": r, "a": a,
            "collega": collega, "spento": spento, "fuori": fuori, "cliente": cliente}


def test_nel_form_solo_rilasci_e_ambienti_dei_progetti_che_si_vedono(client, scena):
    """Qualità 3: «Rilascio» e «Ambiente» del collaudo propongono solo quelli dei progetti visibili (le viste di
    Rilasci e Ambienti li limitano), e il nome di un progetto riservato non si legge nel menu a tendina."""
    client.force_login(scena["tina"])
    r = client.get("/qualita/collaudi/nuovo/")
    form = r.context["form"]
    assert set(form.fields["rilascio"].queryset) == {scena["r"]["mio"]}
    assert set(form.fields["ambiente"].queryset) == {scena["a"]["mio"]}
    html = r.content.decode()
    assert "Progetto riservato" not in html and "9.9.9-riservato" not in html and "Ambiente riservato" not in html
    # proposto dall'indirizzo: per un record nuovo non compare lo stesso
    r = client.get(f"/qualita/collaudi/nuovo/?rilascio={scena['r']['segreto'].pk}")
    assert "9.9.9-riservato" not in r.content.decode()


def test_utenti_solo_attivi_interni_e_dell_azienda(client, scena):
    """Per le scelte verso gli utenti: chi lavora nell'azienda, attivo, non un cliente del portale."""
    client.force_login(scena["tina"])
    form = client.get("/qualita/collaudi/nuovo/").context["form"]
    scelti = set(form.fields["responsabile"].queryset)
    assert scena["tina"] in scelti and scena["collega"] in scelti
    assert not scelti & {scena["spento"], scena["fuori"], scena["cliente"]}


def test_il_valore_gia_salvato_resta_e_si_salva(client, scena):
    """Un collaudo con un responsabile ora disattivato si modifica ancora; un altro utente disattivato no."""
    c = Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["mio"], nome="Collaudo 2.4.0",
                                responsabile=scena["spento"])
    client.force_login(scena["tina"])
    form = client.get(f"/qualita/collaudi/{c.pk}/modifica/").context["form"]
    assert scena["spento"] in set(form.fields["responsabile"].queryset)
    dati = {"nome": "Collaudo 2.4.1", "progetto": scena["mio"].pk, "responsabile": scena["spento"].pk}
    assert client.post(f"/qualita/collaudi/{c.pk}/modifica/", dati).status_code == 302
    c.refresh_from_db()
    assert c.nome == "Collaudo 2.4.1" and c.responsabile == scena["spento"]
    altro_spento = User.objects.create_user("spenta2", "s2@example.com", "x", is_active=False)
    r = client.post(f"/qualita/collaudi/{c.pk}/modifica/", {**dati, "responsabile": altro_spento.pk})
    assert r.status_code == 200 and "responsabile" in r.context["form"].errors


def test_il_valore_gia_salvato_che_non_si_vede_resta(client, scena, monkeypatch):
    """Un record che punta a qualcosa che chi lo modifica non vede più si salva ancora: qui la vista dei rilasci
    nasconde a Tina anche il rilascio che il collaudo ha già."""
    c = Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["mio"], nome="Collaudo",
                                rilascio=scena["r"]["mio"])
    altro = Rilascio.objects.create(azienda=scena["azienda"], progetto=scena["mio"], versione="2.5.0")
    vista = registry.per_modello(Rilascio)
    originale = vista.get_queryset
    monkeypatch.setattr(vista, "get_queryset", lambda request: originale(request).filter(pk=altro.pk))
    client.force_login(scena["tina"])
    form = client.get(f"/qualita/collaudi/{c.pk}/modifica/").context["form"]
    assert set(form.fields["rilascio"].queryset) == {scena["r"]["mio"], altro}
    assert client.post(f"/qualita/collaudi/{c.pk}/modifica/", {"nome": "Collaudo bis", "progetto": scena["mio"].pk,
                                                                "rilascio": scena["r"]["mio"].pk}).status_code == 302
    nuovo = client.get("/qualita/collaudi/nuovo/").context["form"]
    assert set(nuovo.fields["rilascio"].queryset) == {altro}


def test_un_rilascio_che_non_si_vede_mandato_nel_post_e_rifiutato(client, scena):
    client.force_login(scena["tina"])
    r = client.post("/qualita/collaudi/nuovo/", {"nome": "Furbo", "progetto": scena["mio"].pk,
                                                 "rilascio": scena["r"]["segreto"].pk})
    assert r.status_code == 200 and "rilascio" in r.context["form"].errors
    assert not Collaudo.objects.filter(nome="Furbo").exists()


def test_filtri_solo_con_i_valori_delle_righe_che_si_vedono(client, scena):
    """Le opzioni dei filtri su una relazione vengono dalle righe della lista che chi guarda vede: non i rilasci, i
    progetti e le persone dei collaudi che non vede (prima: tutti quelli dell'azienda, tutti gli utenti)."""
    Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["mio"], nome="Mio", rilascio=scena["r"]["mio"],
                            responsabile=scena["collega"])
    Collaudo.objects.create(azienda=scena["azienda"], progetto=scena["segreto"], nome="Riservato",
                            rilascio=scena["r"]["segreto"], responsabile=scena["fuori"])
    client.force_login(scena["tina"])
    filtri = {f["campo"]: dict(f["opzioni"]) for f in client.get("/qualita/collaudi/").context["filtri"]}
    assert set(filtri["progetto"]) == {str(scena["mio"].pk)}
    assert set(filtri["rilascio"]) == {str(scena["r"]["mio"].pk)}
    assert set(filtri["responsabile"]) == {str(scena["collega"].pk)}


def test_le_righe_di_un_documento_scelgono_come_il_form(client, scena, monkeypatch):
    """Anche le scelte delle righe (inlines) seguono la vista del modello collegato: qui i clienti delle spese."""
    from spese.models import NotaSpese
    vista_contatti = registry.per_modello(Contatto)
    visibile = Contatto.objects.create(azienda=scena["azienda"], nome="Cliente visibile", cliente=True)
    nascosto = Contatto.objects.create(azienda=scena["azienda"], nome="Cliente nascosto", cliente=True)
    originale = vista_contatti.get_queryset
    monkeypatch.setattr(vista_contatti, "get_queryset", lambda request: originale(request).exclude(pk=nascosto.pk))
    root = User.objects.create_superuser("root", "root@example.com", "x")
    root.profilo.aziende.set([scena["azienda"]])
    client.force_login(User.objects.get(pk=root.pk))
    vista = registry.per_modello(NotaSpese)
    richiesta = client.get("/spese/note/nuovo/").wsgi_request
    _, formset = vista.formsets(richiesta, None)[0]
    scelti = set(formset.forms[0].fields["cliente"].queryset)
    assert visibile in scelti and nascosto not in scelti


def test_record_comuni_senza_azienda_e_valore_attuale_tra_le_scelte():
    """Verso un modello con l'azienda facoltativa (lo sportello di Discuss) si scelgono anche i record comuni, senza
    azienda; quelli di un'altra azienda no, tranne quello che il record ha già, che così si salva ancora."""
    from discuss.models import Connessione, Sportello, VoceConoscenza

    from core.viste.interroga import richiesta_di
    azienda, altra = Azienda.objects.get(pk=1), Azienda.objects.create(nome="Altra")
    capo = User.objects.create_superuser("capo", "capo@example.com", "x")
    comune = Sportello.objects.create(nome="Comune")
    mio = Sportello.objects.create(nome="Mio", azienda=azienda)
    altrui = Sportello.objects.create(nome="Altrui", azienda=altra)
    request = richiesta_di(capo, azienda)
    for modello in (VoceConoscenza, Connessione):
        Form = registry.per_modello(modello).get_form_class(request)
        assert set(Form().fields["sportello"].queryset) == {comune, mio}
    Form = registry.per_modello(VoceConoscenza).get_form_class(request)
    voce = VoceConoscenza.objects.create(sportello=altrui, titolo="Orari", testo="Dalle 9 alle 18.")
    form = Form(data={"sportello": altrui.pk, "tipo": "faq", "titolo": "Orari", "testo": "Dalle 9 alle 17.", "attiva": "on"},
                instance=voce)
    assert set(form.fields["sportello"].queryset) == {comune, mio, altrui} and form.is_valid(), form.errors
