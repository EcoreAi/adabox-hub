"""Il modulo del servizio, solo del Global Admin: l'indirizzo e la chiave, che si salva cifrata e non si rilegge più."""
from urllib.parse import urlsplit

from django import forms

from core import cifratura


class ServizioForm(forms.Form):
    url = forms.CharField(label="Indirizzo del servizio", required=False, max_length=300, strip=True,
                          help_text="es. http://adabox-forecast-1:8080 (il servizio accanto ad AdaBox) o https://… per un "
                                    "servizio remoto; vuoto = previsioni spente. Vale per tutte le aziende.")
    nuova_chiave = forms.CharField(label="Nuova chiave", required=False, strip=True,
                                   widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}),
                                   help_text="La chiave d'accesso al servizio, se ne richiede una. Lascia vuoto per non cambiarla.")
    togli_chiave = forms.BooleanField(label="Togli la chiave", required=False)

    def clean_url(self):
        valore = self.cleaned_data["url"]
        if not valore:
            return ""
        try:
            parti = urlsplit(valore)
            parti.port                                  # una porta non numerica solleva ValueError
        except ValueError:
            parti = None
        if parti is None or parti.scheme not in ("http", "https") or not parti.hostname:
            raise forms.ValidationError("Scrivi un indirizzo che comincia con http:// o https://, per esempio "
                                        "http://adabox-forecast-1:8080.")
        if parti.username or parti.password:
            raise forms.ValidationError("Niente nome utente o password nell'indirizzo: la chiave va in «Nuova chiave».")
        return valore

    def salva(self, servizio):
        servizio.url = self.cleaned_data["url"]
        if self.cleaned_data.get("togli_chiave"):
            servizio.chiave_cifrata = ""
        elif self.cleaned_data.get("nuova_chiave"):
            servizio.chiave_cifrata = cifratura.cifra(self.cleaned_data["nuova_chiave"])
        servizio.save()
