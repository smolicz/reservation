from decimal import Decimal

from django import forms
from django.utils.translation import gettext_lazy as _

from salon.models import Voucher
from tenants.models import VOUCHER_MAX, VOUCHER_MIN


class HoneypotMixin(forms.Form):
    # Hidden from people; automated form fillers tend to complete it.
    website = forms.CharField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["website"].widget.attrs.update({"tabindex": "-1", "autocomplete": "off"})

    @property
    def is_bot(self) -> bool:
        return bool(self.cleaned_data.get("website"))


class DetailsForm(HoneypotMixin):
    name = forms.CharField(label=_("Name"), max_length=200)
    email = forms.EmailField(label=_("Email"), max_length=254)
    phone = forms.CharField(label=_("Mobile phone"), max_length=40, required=False)
    note = forms.CharField(label=_("Message to the salon"), max_length=1000, required=False, widget=forms.Textarea(attrs={"rows": 3}))
    promo_code = forms.CharField(label=_("Promo code"), max_length=40, required=False)
    voucher_code = forms.CharField(label=_("Gift voucher code"), max_length=24, required=False)
    package_code = forms.CharField(label=_("Package code"), max_length=24, required=False)
    use_points = forms.BooleanField(required=False)
    marketing_ok = forms.BooleanField(label=_("Send me news and offers by email."), required=False)
    accept = forms.BooleanField(label=_("I accept the cancellation policy."), required=True)

    def __init__(self, *args, points_reward=None, **kwargs):
        """``points_reward``: the money off a signed-in customer may take with their loyalty points (else no choice)."""
        super().__init__(*args, **kwargs)
        if points_reward is None:
            del self.fields["use_points"]
        else:
            self.fields["use_points"].label = _("Use my loyalty points: %(amount)s off") % {"amount": points_reward}
        self.fields["name"].widget.attrs["autocomplete"] = "name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["phone"].widget.attrs.update({"autocomplete": "tel", "inputmode": "tel"})

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        allowed = set("+0123456789 ()-/")
        if phone and (not set(phone) <= allowed or sum(c.isdigit() for c in phone) < 6):
            raise forms.ValidationError(_("Enter a phone number."))
        return phone


class WaitlistForm(HoneypotMixin):
    name = forms.CharField(label=_("Name"), max_length=200)
    email = forms.EmailField(label=_("Email"), max_length=254, help_text=_("We write to this address when a time frees up."))
    phone = forms.CharField(label=_("Mobile phone"), max_length=40, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].widget.attrs["autocomplete"] = "name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["phone"].widget.attrs.update({"autocomplete": "tel", "inputmode": "tel"})

    clean_phone = DetailsForm.clean_phone


class LoginForm(HoneypotMixin):
    email = forms.EmailField(label=_("Email"), max_length=254)


STARS = [(i, "★" * i) for i in range(5, 0, -1)]


class ReviewForm(forms.Form):
    rating = forms.TypedChoiceField(label=_("Overall"), coerce=int, choices=STARS, widget=forms.RadioSelect)
    rating_staff = forms.TypedChoiceField(
        label=_("Team"), coerce=int, choices=STARS, widget=forms.RadioSelect, required=False, empty_value=None,
    )
    rating_ambience = forms.TypedChoiceField(
        label=_("Ambience"), coerce=int, choices=STARS, widget=forms.RadioSelect, required=False, empty_value=None,
    )
    would_return = forms.TypedChoiceField(
        label=_("Would you come again?"), choices=[("yes", _("Yes")), ("no", _("No"))],
        coerce=lambda value: value == "yes", widget=forms.RadioSelect, required=False, empty_value=None,
    )
    comment = forms.CharField(label=_("Your comment (optional)"), max_length=2000, required=False, widget=forms.Textarea(attrs={"rows": 4}))


class VoucherForm(HoneypotMixin):
    amount = forms.DecimalField(
        label=_("Value"), min_value=VOUCHER_MIN, max_value=VOUCHER_MAX, decimal_places=0, initial=Decimal("100"),
    )
    buyer_name = forms.CharField(label=_("Your name"), max_length=200)
    buyer_email = forms.EmailField(label=_("Your email"), max_length=254, help_text=_("We send the voucher to this address."))
    recipient_name = forms.CharField(label=_("For (name on the voucher)"), max_length=200, required=False)
    message = forms.CharField(label=_("Personal message"), max_length=500, required=False, widget=forms.Textarea(attrs={"rows": 3}))
    design = forms.ChoiceField(
        label=_("Design"), choices=Voucher.Design.choices, initial=Voucher.Design.GIFT, widget=forms.RadioSelect,
        required=False,
    )

    def clean_design(self):
        return self.cleaned_data.get("design") or Voucher.Design.GIFT


class PackageBuyForm(HoneypotMixin):
    buyer_name = forms.CharField(label=_("Your name"), max_length=200)
    buyer_email = forms.EmailField(label=_("Your email"), max_length=254, help_text=_("We send the code to this address."))


class VoucherCheckForm(forms.Form):
    code = forms.CharField(label=_("Voucher code"), max_length=24)
