from django import forms
from django.utils.translation import gettext_lazy as _

from signups.services import MAX_PARTY

# Labels for the − and + buttons that steppers.js puts around each number field.
STEPPER_LABELS = {
    "adults": (_("Fewer adults"), _("More adults")),
    "children": (_("Fewer children"), _("More children")),
}


class NumbersForm(forms.Form):
    adults = forms.IntegerField(label=_("Adults"), min_value=0, max_value=MAX_PARTY, initial=1)
    children = forms.IntegerField(label=_("Children"), min_value=0, max_value=MAX_PARTY, initial=1)

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
        for name, (less, more) in STEPPER_LABELS.items():
            self.fields[name].widget.attrs.update(
                {"inputmode": "numeric", "data-stepper": True, "data-less": less, "data-more": more}
            )

    def clean(self):
        cleaned = super().clean()
        adults, children = cleaned.get("adults"), cleaned.get("children")
        if adults is not None and children is not None and adults + children < 1:
            raise forms.ValidationError(_("Please enter at least one person."))
        return cleaned


# The email field's help line and its mail hint, in the session page.
DESCRIBED_BY = "email-help mail-hint"


class SignupForm(NumbersForm):
    name = forms.CharField(label=_("Name"), max_length=200)
    email = forms.EmailField(label=_("Email"), max_length=254)
    # Hidden from people; automated form fillers tend to complete it.
    website = forms.CharField(required=False)

    field_order = ["name", "email", "adults", "children"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].widget.attrs["autocomplete"] = "name"
        self.fields["email"].widget.attrs.update(
            {
                "autocomplete": "email",
                # The help line, then the line address.js fills with a hint (Ruling 269).
                "aria-describedby": DESCRIBED_BY,
                # Translators: under the email field when its domain looks mistyped. Keep {address}: the suggested address goes there, as a button.
                "data-hint": _("Did you mean {address}?"),
            }
        )
        self.fields["website"].widget.attrs.update({"tabindex": "-1", "autocomplete": "off"})

    def full_clean(self):
        super().full_clean()
        # Set on the widget, the description replaces the one Django gives a field with
        # an error, so the error list is named first here, as Django would.
        if self.has_error("email"):
            self.fields["email"].widget.attrs["aria-describedby"] = (
                f"{self['email'].auto_id}_error {DESCRIBED_BY}"
            )
