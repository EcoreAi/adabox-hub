import copy

from django.db.models import Q

from core.viste import ModelView, register

from .models import ContrattoVeicolo, CostoVeicolo, Veicolo


def vede_tutti(user):
    """Chi ha il livello «Responsabile» (il permesso flotta.vedi_tutti_veicoli) vede tutti i veicoli dell'azienda."""
    return user.is_superuser or user.has_perm("flotta.vedi_tutti_veicoli")


def visibili(user, prefisso=""):
    """Il filtro dei veicoli che `user` vede, per un queryset di veicoli (o, con prefisso "veicolo__", dei loro costi e
    contratti): tutti con vedi_tutti_veicoli; altrimenti quelli assegnati alla sua scheda di Personale e quelli senza
    «Assegnato a». Senza una scheda collegata all'utente, solo quelli senza «Assegnato a»."""
    if vede_tutti(user):
        return Q()
    liberi = Q(**{f"{prefisso}assegnato_a__isnull": True})
    if not getattr(user, "pk", None):
        return liberi
    return liberi | Q(**{f"{prefisso}assegnato_a__utente_id": user.pk})


def solo_attivi(form, campo):
    """In `campo`, una scelta verso Dipendente, solo le schede attive più quella che il record ha già: Dipendente non
    ha SCELTA_SOLO_ATTIVI, e così un record vecchio si salva ancora."""
    if campo in form.fields:
        form.fields[campo].queryset = form.fields[campo].queryset.filter(
            Q(attivo=True) | Q(pk=getattr(form.instance, f"{campo}_id", None)))


class ConFormLimitato:
    """Il form passa da limita_form(form, user): le scelte si restringono anche da Ada, dalla API e dall'importazione,
    che usano lo stesso form."""

    def limita_form(self, form, user):
        pass

    def get_form_class(self, request=None):
        base = super().get_form_class(request)
        if request is None:
            return base
        vista, user = self, request.user

        def __init__(form, *args, **kwargs):
            base.__init__(form, *args, **kwargs)
            vista.limita_form(form, user)

        return type(base)(base.__name__, (base,), {"__init__": __init__, "__module__": base.__module__})


class DeiVeicoliVisibili(ConFormLimitato):
    """Per i record di un veicolo (contratti, costi): si vedono quelli dei veicoli visibili e, per chi non li vede
    tutti, il form propone in «Veicolo» solo quelli e rifiuta gli altri. I veicoli non più «In uso» non si scelgono
    (Veicolo.SCELTA_SOLO_ATTIVI), tranne quello che il record ha già."""

    def get_queryset(self, request):
        return super().get_queryset(request).filter(visibili(request.user, "veicolo__"))

    def limita_form(self, form, user):
        if "veicolo" in form.fields and not vede_tutti(user):
            form.fields["veicolo"].queryset = form.fields["veicolo"].queryset.filter(visibili(user))


@register
class VeicoloView(ConFormLimitato, ModelView):
    model = Veicolo
    slug = "veicoli"
    company_field = "azienda"
    list_display = ["targa", "modello", "assegnato_a", "tipo_possesso", "km", "assicurazione_al", "revisione_al", "attivo"]
    list_filter = ["tipo_possesso", "attivo", "alimentazione"]
    search_fields = ["targa", "modello", "assegnato_a__cognome"]
    import_key = "targa"
    form_layout = [("Veicolo", [("targa", "modello"), ("tipo_possesso", "alimentazione"), ("assegnato_a", "uso_promiscuo"), ("km", "immatricolato_il"), "attivo"]),
                   ("Scadenze", [("assicurazione_al", "bollo_al"), ("revisione_al", "tagliando_al"), "tagliando_km"]), ("Note", ["note"])]
    chatter = True
    tracked_fields = ["assegnato_a", "km"]
    ai_descrizione = "I veicoli aziendali con assegnatario, chilometri e scadenze."

    def get_queryset(self, request):
        return super().get_queryset(request).filter(visibili(request.user))

    def limita_form(self, form, user):
        solo_attivi(form, "assegnato_a")                   # in «Assegnato a» non chi non lavora più qui

    def has_delete_permission(self, request, obj=None):
        # con costi o contratti si porterebbero via anche loro: quando esce dal parco si toglie «In uso»
        return super().has_delete_permission(request, obj) and (
            obj is None or not (obj.costi.exists() or obj.contratti.exists()))


@register
class ContrattoVeicoloView(DeiVeicoliVisibili, ModelView):
    model = ContrattoVeicolo
    slug = "contratti"
    company_field = "azienda"
    list_display = ["veicolo", "fornitore", "dal", "al", "canone", "km_compresi"]
    form_layout = [("Contratto", [("veicolo", "fornitore"), ("dal", "al"), ("canone", "km_compresi"), "riscatto"])]
    gantt_inizio, gantt_fine = "dal", "al"
    ai_descrizione = "I contratti di noleggio e leasing dei veicoli."


@register
class CostoVeicoloView(DeiVeicoliVisibili, ModelView):
    model = CostoVeicolo
    slug = "costi"
    company_field = "azienda"
    list_display = ["data", "veicolo", "tipo", "importo", "km", "dipendente"]
    list_filter = ["tipo", "veicolo"]
    list_sum = ["importo"]
    list_group_by = ["tipo", "veicolo", "data:mese"]
    form_layout = [("Costo", [("veicolo", "data"), ("tipo", "importo"), ("km", "litri"), ("dipendente", "descrizione")])]
    ai_descrizione = "I costi dei veicoli: carburante, manutenzioni, multe, pedaggi."

    def limita_form(self, form, user):
        """In più, in «Chi» solo le schede attive e, per chi non vede tutti i veicoli, solo sé stesso (o chi il costo
        ha già)."""
        super().limita_form(form, user)
        solo_attivi(form, "dipendente")
        if "dipendente" in form.fields and not vede_tutti(user):
            form.fields["dipendente"].queryset = form.fields["dipendente"].queryset.filter(
                Q(utente_id=user.pk) | Q(pk=form.instance.dipendente_id))

    def save_model(self, request, obj, form, change):
        obj._autore = request.user          # il cambio dei km del veicolo, nei suoi messaggi, porta il suo nome
        super().save_model(request, obj, form, change)

    def personalizzata(self, request):
        """Chi non vede tutti i veicoli filtra per «Targa», con le targhe dei costi che vede: il filtro «Veicolo»
        proporrebbe tutti i veicoli dell'azienda."""
        vista = super().personalizzata(request)
        if vede_tutti(request.user) or "veicolo" not in vista.list_filter:
            return vista
        copia = copy.copy(vista)
        copia.list_filter = ["veicolo__targa" if c == "veicolo" else c for c in vista.list_filter]
        copia.originale = getattr(vista, "originale", vista)
        return copia
