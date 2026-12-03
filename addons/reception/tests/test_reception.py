"""Le garanzie di base del modulo: restano valide anche quando aggiungi la tua logica."""
import pytest
from django.contrib.auth.models import Permission, User

from core.models import Azienda
from reception.models import Visita

pytestmark = pytest.mark.django_db
URL = "/reception/visite/"


def _utente(azienda, *permessi):
    u = User.objects.create_user("prova", "prova@example.com", "x")
    u.user_permissions.add(*Permission.objects.filter(content_type__app_label="reception", codename__in=permessi))
    u.profilo.aziende.set([azienda])
    u.profilo.azienda_predefinita = azienda
    u.profilo.save()
    return User.objects.get(pk=u.pk)


@pytest.fixture
def aziende():
    return Azienda.objects.first(), Azienda.objects.create(nome="Altra azienda")


def test_si_crea_e_si_apre(client, aziende):
    client.force_login(_utente(aziende[0], "view_visita", "add_visita"))
    assert client.post(URL + "nuovo/", {"nome": "Primo"}).status_code == 302
    voce = Visita.objects.get()
    assert voce.azienda == aziende[0]
    assert client.get(f"{URL}{voce.pk}/").status_code == 200


def test_un_altra_azienda_non_vede_i_dati(client, aziende):
    mia, altra = aziende
    Visita.objects.create(azienda=mia, nome="MIO")
    estraneo = Visita.objects.create(azienda=altra, nome="ESTRANEO")
    client.force_login(_utente(mia, "view_visita"))
    pagina = client.get(URL).content.decode()
    assert "MIO" in pagina and "ESTRANEO" not in pagina
    assert client.get(f"{URL}{estraneo.pk}/").status_code == 404


def test_senza_permesso_non_si_entra(client, aziende):
    client.force_login(_utente(aziende[0]))
    assert client.get(URL).status_code == 403


def _collega(azienda, nome):
    u = User.objects.create_user(nome, f"{nome}@example.com", "x", first_name=nome.capitalize())
    u.profilo.aziende.set([azienda])
    return u


def test_chiosco_entrata_avviso_e_uscita(client, aziende):
    from django.core import mail

    from core import chatter
    az = aziende[0]
    tablet = _utente(az, "add_visita", "view_visita")
    laura = _collega(az, "laura")
    client.force_login(tablet)
    pagina = client.get("/reception/chiosco/").content.decode()
    assert "Laura" in pagina and "informativa" in pagina.lower()
    assert client.post("/reception/chiosco/", {"nome": "Mario Rossi", "ospite": laura.pk}).status_code == 200   # senza privacy no
    assert not Visita.objects.exists()
    r = client.post("/reception/chiosco/", {"nome": "Mario  Rossi", "societa": "Acme", "ospite": laura.pk, "motivo": "Riunione", "privacy": "on"})
    assert r.status_code == 302
    v = Visita.objects.get()
    assert v.nome == "Mario Rossi" and v.stato == "presente" and v.privacy and chatter.segue(v, laura)
    assert any(e.to == ["laura@example.com"] and "arrivato in reception" in e.body for e in mail.outbox)
    pagina = client.get("/reception/chiosco/").content.decode()
    assert "Mario R." in pagina and "Acme" not in pagina                   # sul tablet niente dati degli altri
    client.post(f"/reception/chiosco/uscita/{v.pk}/")
    assert Visita.objects.get().stato == "uscito"


def test_visita_attesa_e_presenti(client, aziende):
    from django.utils import timezone

    from reception import servizi
    az = aziende[0]
    laura = _collega(az, "laura")
    attesa = Visita.objects.create(azienda=az, nome="Giulia Verdi", ospite=laura, prevista_il=timezone.now())
    client.force_login(_utente(az, "view_visita", "add_visita"))
    assert "Giulia Verdi" in client.get("/reception/presenti/").content.decode()       # tra gli attesi
    client.post("/reception/chiosco/", {"nome": "giulia verdi", "privacy": "on"})
    assert Visita.objects.count() == 1 and Visita.objects.get(pk=attesa.pk).ospite == laura   # usa quella attesa
    html = client.get("/reception/presenti/").content.decode()
    assert "Giulia Verdi" in html and "Stampa per l&#x27;evacuazione" in html or "Stampa per l'evacuazione" in html
    altra = Visita.objects.create(azienda=aziende[1], nome="Di un'altra", entrata=timezone.now())
    assert list(servizi.presenti(az)) == [Visita.objects.get(pk=attesa.pk)] and altra not in servizi.presenti(az)


def test_conservazione(aziende):
    from datetime import timedelta

    from django.utils import timezone

    from reception import servizi
    vecchia = Visita.objects.create(azienda=aziende[0], nome="Vecchia", entrata=timezone.now(), uscita=timezone.now())
    Visita.objects.filter(pk=vecchia.pk).update(creato=timezone.now() - timedelta(days=400))
    presente = Visita.objects.create(azienda=aziende[0], nome="Ancora dentro", entrata=timezone.now())
    Visita.objects.filter(pk=presente.pk).update(creato=timezone.now() - timedelta(days=400))
    assert servizi.cancella_vecchie() == 1 and list(Visita.objects.all()) == [Visita.objects.get(pk=presente.pk)]


def test_presenti_con_un_visitatore_senza_chi_lo_riceve(client, aziende):
    """Chi sul tablet lascia «Non lo so / la reception» non ha «Chi lo riceve»: la lista per l'evacuazione si apre lo
    stesso, con «—» al posto del nome."""
    from django.utils import timezone
    az = aziende[0]
    Visita.objects.create(azienda=az, nome="Senza Ospite", entrata=timezone.now())
    client.force_login(_utente(az, "view_visita"))
    r = client.get("/reception/presenti/")
    assert r.status_code == 200 and "Senza Ospite" in r.content.decode()


def test_segna_entrata_entra_proprio_quella_visita(client, aziende):
    """«Segna entrata» lavora sulla visita aperta, anche senza «Prevista il» o prevista un altro giorno: non ne crea
    un'altra e non prende quella di un omonimo atteso oggi. Chi lo riceve è avvisato come dal tablet."""
    from datetime import timedelta

    from django.core import mail
    from django.utils import timezone

    from core import chatter
    az = aziende[0]
    laura = _collega(az, "laura")
    omonimo = Visita.objects.create(azienda=az, nome="Pino Neri", prevista_il=timezone.now())
    aperta = Visita.objects.create(azienda=az, nome="Pino  Neri", ospite=laura)
    domani = Visita.objects.create(azienda=az, nome="Ada Blu", prevista_il=timezone.now() + timedelta(days=1))
    client.force_login(_utente(az, "view_visita", "change_visita"))
    for v in (aperta, domani):
        assert client.post(f"{URL}{v.pk}/bottone/segna_entrata/").status_code == 302
    assert Visita.objects.count() == 3
    assert [Visita.objects.get(pk=v.pk).stato for v in (aperta, domani, omonimo)] == ["presente", "presente", "attesa"]
    assert chatter.segue(aperta, laura) and any(e.to == ["laura@example.com"] and "arrivato in reception" in e.body
                                                for e in mail.outbox)


def test_informativa_accettata_solo_dal_tablet(client, aziende):
    """L'entrata segnata dalla scheda (o da Ada, con lo stesso pulsante) non dice che il visitatore ha accettato
    l'informativa: lo dice solo il tablet, dove la spunta."""
    from django.utils import timezone
    az = aziende[0]
    attesa = Visita.objects.create(azienda=az, nome="Giulia Verdi", prevista_il=timezone.now())
    client.force_login(_utente(az, "view_visita", "change_visita"))
    client.post(f"{URL}{attesa.pk}/bottone/segna_entrata/")
    attesa.refresh_from_db()
    assert attesa.stato == "presente" and attesa.privacy is False


def _responsabile(azienda, nome):
    u = _collega(azienda, nome)
    u.user_permissions.add(Permission.objects.get(content_type__app_label="reception", codename="change_visita"))
    return u


def test_chiosco_senza_chi_incontri_avvisa_la_reception(client, aziende):
    """Senza «Chi incontri» l'avviso va a chi ha il livello «Responsabile» della Reception nell'azienda: il tablet dice
    «La reception sa che sei arrivato.» solo perché qualcuno lo sa davvero."""
    from django.core import mail

    from core import chatter
    az, altra = aziende
    anna = _responsabile(az, "anna")
    bruno = _collega(az, "bruno")                                      # senza livello Responsabile
    _responsabile(altra, "carla")                                      # di un'altra azienda
    client.force_login(_utente(az, "add_visita", "view_visita"))
    r = client.post("/reception/chiosco/", {"nome": "Mario Rossi", "motivo": "Consegna", "privacy": "on"}, follow=True)
    assert "Benvenuto, Mario! La reception sa che sei arrivato." in r.content.decode()
    v = Visita.objects.get()
    assert v.ospite is None and chatter.segue(v, anna) and not chatter.segue(v, bruno)
    avvisi = [e for e in mail.outbox if "arrivato in reception" in e.body]
    assert [e.to for e in avvisi] == [["anna@example.com"]] and "Consegna" in avvisi[0].body


def test_chiosco_senza_chi_incontri_e_senza_reception_non_promette_avvisi(client, aziende):
    from django.core import mail
    az = aziende[0]
    _collega(az, "bruno")
    client.force_login(_utente(az, "add_visita", "view_visita"))
    html = client.post("/reception/chiosco/", {"nome": "Mario Rossi", "privacy": "on"}, follow=True).content.decode()
    assert "sa che sei arrivato" not in html and "Benvenuto, Mario! La tua visita è registrata." in html
    assert not [e for e in mail.outbox if "arrivato in reception" in e.body]


def test_il_tablet_vede_solo_il_chiosco_e_il_banco_lavora(client, aziende):
    """Il gruppo del chiosco (livello «Solo chiosco») registra visite dal tablet e basta: niente registro né presenti,
    con nomi, email e telefoni. Chi sta al banco (livello «Lavoro») vede il registro, segna entrate e uscite e riceve
    l'arrivo di chi non sa chi incontra."""
    from pathlib import Path

    from django.contrib.auth.models import Group

    import reception
    from core import chatter
    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    crea_gruppi(manifest.leggi(Path(reception.__file__).parent))
    az = aziende[0]

    def con_gruppo(nome, gruppo):
        u = _collega(az, nome)
        u.groups.add(Group.objects.get(name=gruppo))
        u.profilo.azienda_predefinita = az
        u.profilo.save()
        return User.objects.get(pk=u.pk)
    tablet, banco = con_gruppo("tablet", "Reception / Chiosco"), con_gruppo("banco", "Reception / Addetto")
    v = Visita.objects.create(azienda=az, nome="Pino Neri", email="pino@example.com")
    client.force_login(tablet)
    html = client.get("/reception/chiosco/").content.decode()
    assert 'href="/reception/visite/"' not in html and 'href="/reception/presenti/"' not in html
    for url in ("/reception/presenti/", URL, f"{URL}{v.pk}/"):
        assert client.get(url).status_code == 403, url
    client.post("/reception/chiosco/", {"nome": "Mario Rossi", "privacy": "on"})
    assert chatter.segue(Visita.objects.get(nome="Mario Rossi"), banco)
    client.force_login(banco)
    assert "Pino Neri" in client.get(URL).content.decode()
    assert client.get("/reception/presenti/").status_code == 200
    assert client.post(f"{URL}{v.pk}/bottone/segna_entrata/").status_code == 302
    v.refresh_from_db()
    assert v.entrata is not None


def _alle(giorno, ore, minuti):
    from datetime import datetime, time

    from django.utils import timezone
    return timezone.make_aware(datetime.combine(giorno, time(ore, minuti)))


def test_la_notte_chiude_d_ufficio_le_visite_rimaste_aperte(aziende):
    """Il lavoro di notte chiude le visite entrate in un giorno passato e mai uscite: «Uscito alle» alla fine di quel
    giorno (ora locale) e un messaggio nella visita. Quelle entrate oggi restano aperte; poi vale la conservazione."""
    from datetime import timedelta

    from django.utils import timezone

    from core import chatter
    from reception import servizi
    az = aziende[0]
    ieri = timezone.localdate() - timedelta(days=1)
    dimenticata = Visita.objects.create(azienda=az, nome="Dimenticata Ieri", entrata=_alle(ieri, 18, 0))
    di_oggi = Visita.objects.create(azienda=az, nome="Di Oggi", entrata=timezone.now())
    vecchia = Visita.objects.create(azienda=az, nome="Vecchia Aperta", entrata=timezone.now() - timedelta(days=400))
    Visita.objects.filter(pk=vecchia.pk).update(creato=timezone.now() - timedelta(days=400))
    servizi.cancella_vecchie()
    dimenticata.refresh_from_db()
    di_oggi.refresh_from_db()
    uscita = timezone.localtime(dimenticata.uscita)
    assert (uscita.date(), uscita.hour, uscita.minute) == (ieri, 23, 59)
    assert any("chiusa d'ufficio" in m.corpo for m in chatter.messaggi_di(dimenticata))
    assert di_oggi.uscita is None and list(servizi.presenti(az)) == [di_oggi]
    assert not Visita.objects.filter(pk=vecchia.pk).exists()          # chiusa, e oltre la conservazione: cancellata
    servizi.cancella_vecchie()                                         # la notte dopo non la chiude di nuovo
    assert sum("chiusa d'ufficio" in m.corpo for m in chatter.messaggi_di(dimenticata)) == 1


def test_presenti_entrato_alle_con_la_data_se_non_e_oggi(client, aziende):
    from datetime import timedelta

    from django.utils import timezone
    az = aziende[0]
    ieri = timezone.localdate() - timedelta(days=1)
    Visita.objects.create(azienda=az, nome="Entrato Ieri", entrata=_alle(ieri, 18, 5))
    adesso = timezone.now()
    Visita.objects.create(azienda=az, nome="Entrato Oggi", entrata=adesso)
    client.force_login(_utente(az, "view_visita"))
    html = client.get("/reception/presenti/").content.decode()
    assert f"<td>{ieri:%d/%m/%Y} 18:05</td>" in html
    assert f"<td>{timezone.localtime(adesso):%H:%M}</td>" in html


def test_giorni_di_conservazione_non_validi_valgono_365(aziende):
    """0 o un numero negativo non svuotano il registro: valgono 365. Un numero enorme non ferma il lavoro di notte."""
    from datetime import timedelta

    from django.utils import timezone

    from core import parametri
    from reception import servizi
    az = aziende[0]
    for giorni in (0, -5, 10**9):
        parametri.scrivi("reception.giorni_conservazione", giorni, az)
        futura = Visita.objects.create(azienda=az, nome="Attesa", prevista_il=timezone.now() + timedelta(days=10))
        chiusa = Visita.objects.create(azienda=az, nome="Chiusa", entrata=timezone.now(), uscita=timezone.now())
        vecchia = Visita.objects.create(azienda=az, nome="Vecchia", entrata=timezone.now(), uscita=timezone.now())
        Visita.objects.filter(pk=vecchia.pk).update(creato=timezone.now() - timedelta(days=400))
        servizi.cancella_vecchie()
        rimaste = set(Visita.objects.values_list("pk", flat=True))
        assert {futura.pk, chiusa.pk} <= rimaste, giorni
        assert (vecchia.pk in rimaste) == (giorni == 10**9), giorni
        Visita.objects.all().delete()
    parametri.scrivi("reception.giorni_conservazione", -5, az)
    assert servizi.giorni_conservazione(az) == 365


def test_l_informativa_dice_per_quanti_giorni(client, aziende):
    from core import parametri
    az = aziende[0]
    client.force_login(_utente(az, "add_visita"))
    html = client.get("/reception/chiosco/").content.decode()
    assert "li conserviamo per 365 giorni" in html and "tempo indicato" not in html and "{giorni}" not in html
    parametri.scrivi("reception.giorni_conservazione", 30, az)
    assert "li conserviamo per 30 giorni" in client.get("/reception/chiosco/").content.decode()


def test_chi_incontri_solo_chi_riceve_visite(aziende):
    """In «Chi incontri» non ci sono l'utente del tablet (solo gruppi del chiosco), i superutenti senza nome né gli
    esterni; ci sono i colleghi, anche senza accesso alla Reception, chi sta al banco e i superutenti con un nome."""
    from pathlib import Path

    from django.contrib.auth.models import Group

    import reception
    from core.registry import manifest
    from core.registry.groups import crea_gruppi
    from reception.pagine import EntrataForm
    crea_gruppi(manifest.leggi(Path(reception.__file__).parent))
    az = aziende[0]
    laura = _collega(az, "laura")
    tablet = _collega(az, "tablet")
    tablet.groups.add(Group.objects.get(name="Reception / Chiosco"))
    timbra = _collega(az, "timbra")
    timbra.groups.add(Group.objects.get_or_create(name="Personale / Chiosco")[0])
    capo = _collega(az, "capo")
    capo.groups.add(*Group.objects.filter(name__startswith="Reception / "))   # «Responsabile»: ha anche il chiosco
    admin = User.objects.create_superuser("admin", "admin@example.com", "x")
    admin.profilo.aziende.set([az])
    titolare = User.objects.create_superuser("titolare", "t@example.com", "x", first_name="Ugo", last_name="Neri")
    titolare.profilo.aziende.set([az])
    esterno = _collega(az, "esterno")
    esterno.profilo.esterno = True
    esterno.profilo.save()
    scelte = set(EntrataForm(azienda=az).fields["ospite"].queryset)
    assert {laura, capo, titolare} <= scelte
    assert not scelte & {tablet, timbra, admin, esterno}


def test_il_form_rifiuta_uscita_senza_entrata_o_prima_dell_entrata(client, aziende):
    client.force_login(_utente(aziende[0], "view_visita", "add_visita"))
    for dati in ({"uscita": "2026-12-01 10:00"}, {"entrata": "2026-12-01 10:00", "uscita": "2026-12-01 09:59"}):
        r = client.post(URL + "nuovo/", {"nome": "Pino Neri", **dati})
        assert r.status_code == 200 and not Visita.objects.exists(), dati
    assert client.post(URL + "nuovo/", {"nome": "Pino Neri", "entrata": "2026-12-01 10:00",
                                         "uscita": "2026-12-01 11:00"}).status_code == 302
    assert Visita.objects.get().stato == "uscito"


def test_omonimi_sul_tablet_hanno_pulsanti_diversi(client, aziende):
    """Due presenti con lo stesso nome e la stessa iniziale: sul pulsante anche l'ora di entrata, mai l'azienda."""
    from datetime import timedelta

    from django.utils import timezone
    az = aziende[0]
    prima, dopo = timezone.now() - timedelta(hours=2), timezone.now() - timedelta(hours=1)
    Visita.objects.create(azienda=az, nome="Mario Rossi", societa="Acme", entrata=prima)
    Visita.objects.create(azienda=az, nome="mario  russo", societa="Beta", entrata=dopo)
    Visita.objects.create(azienda=az, nome="Anna Bianchi", entrata=dopo)
    client.force_login(_utente(az, "add_visita"))
    html = client.get("/reception/chiosco/").content.decode()
    for nome, entrata in (("Mario R.", prima), ("mario r.", dopo)):
        assert f">{nome} ({timezone.localtime(entrata):%H:%M})</button>" in html
    assert ">Anna B.</button>" in html and "Acme" not in html and "Beta" not in html


def test_chi_lo_riceve_nel_form_e_nel_filtro_solo_le_persone_giuste(client, aziende):
    """Reception 24: nel form di Visite «Chi lo riceve» propone le persone attive e interne dell'azienda (non di altre
    aziende, non disattivate, non i clienti del portale); il filtro solo le persone delle visite che si vedono."""
    mia, altra = aziende
    laura = _collega(mia, "laura")
    carlo = _collega(mia, "carlo")
    spento = _collega(mia, "spento")
    spento.is_active = False
    spento.save()
    fuori = _collega(altra, "fuori")
    esterno = _collega(mia, "esterno")
    esterno.profilo.esterno = True
    esterno.profilo.save()
    Visita.objects.create(azienda=mia, nome="Mario Rossi", ospite=laura)
    Visita.objects.create(azienda=altra, nome="Altrove", ospite=fuori)
    client.force_login(_utente(mia, "view_visita", "add_visita", "change_visita"))
    scelte = set(client.get(URL + "nuovo/").context["form"].fields["ospite"].queryset)
    assert {laura, carlo} <= scelte and not scelte & {spento, fuori, esterno}
    filtri = {f["campo"]: dict(f["opzioni"]) for f in client.get(URL).context["filtri"]}
    assert set(filtri["ospite"]) == {str(laura.pk)}
    vecchia = Visita.objects.create(azienda=mia, nome="Ospite di uno che non c'è più", ospite=spento)
    form = client.get(f"{URL}{vecchia.pk}/modifica/").context["form"]           # il valore che ha già resta
    assert spento in set(form.fields["ospite"].queryset)


def test_raggruppa_le_visite_per_giorno(client, aziende):
    """Reception 18: «Raggruppa per» «Entrato alle (giorno)» fa un gruppo per giorno, con il giorno per esteso."""
    from datetime import datetime

    from django.utils import timezone
    az = aziende[0]
    for ora in (9, 15):
        Visita.objects.create(azienda=az, nome=f"Visita delle {ora}", entrata=timezone.make_aware(datetime(2026, 12, 2, ora)))
    Visita.objects.create(azienda=az, nome="Il giorno dopo", entrata=timezone.make_aware(datetime(2026, 12, 3, 10)))
    client.force_login(_utente(az, "view_visita"))
    r = client.get(URL, {"g": "entrata:giorno"})
    assert [(b["etichetta"], b["n"]) for b in r.context["blocchi"]] == [("mercoledì 2 dicembre 2026", 2),
                                                                        ("giovedì 3 dicembre 2026", 1)]
    assert "Entrato alle (giorno)" in r.content.decode()


def test_impostazioni_giorni_da_1_a_3650_e_informativa_su_piu_righe(client, aziende):
    from django.contrib.auth.models import Permission

    from core.models import Parametro
    az = aziende[0]
    amministratore = _utente(az)
    amministratore.user_permissions.add(Permission.objects.get(content_type__app_label="core", codename="change_parametro"))
    client.force_login(User.objects.get(pk=amministratore.pk))
    html = client.get("/impostazioni/").content.decode()
    assert '<textarea name="informativa"' in html
    from core import parametri
    testo = parametri.leggi("reception.informativa", az).replace("\n", "\r\n")
    for giorni in ("0", "-5", "999999999"):
        r = client.post("/impostazioni/", {"modulo": "reception", "giorni_conservazione": giorni, "informativa": testo})
        assert r.status_code == 200 and "ui-field-error" in r.content.decode()
    r = client.post("/impostazioni/", {"modulo": "reception", "giorni_conservazione": "30", "informativa": testo})
    assert r.status_code == 302
    # l'informativa non toccata non si salva: resta quella di partenza, anche quando una versione nuova la cambia
    assert list(Parametro.objects.values_list("chiave", flat=True)) == ["reception.giorni_conservazione"]


def test_aggiornando_l_informativa_di_partenza_vecchia_salvata_si_toglie(aziende):
    """Chi aveva salvato la scheda con il kernel di prima teneva l'informativa di partenza di allora: aggiornando la
    Reception si toglie (vale quella di adesso); un testo scritto dall'azienda resta."""
    from core import parametri
    from core.models import Parametro
    from reception import hooks
    mia, altra = aziende
    Parametro.objects.create(chiave="reception.informativa", azienda=mia, valore=hooks.INFORMATIVE_DI_PARTENZA_VECCHIE[0])
    Parametro.objects.create(chiave="reception.informativa", azienda=altra, valore="Il nostro testo.")
    hooks.post_upgrade(None, "1.1.1")
    assert "{giorni}" in parametri.leggi("reception.informativa", mia)
    assert parametri.leggi("reception.informativa", altra) == "Il nostro testo."
