from django import forms
from django.utils.functional import lazy
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from signups.notes import normalise_note
from signups.services import MAX_PARTY

# The code of the "at least one person" error, which the session page shows under the
# numbers rather than at the top of the form (Rulings 600, 615).
NO_PEOPLE = "no_people"

# Labels for the − and + buttons that steppers.js puts around each number field.
STEPPER_LABELS = {
    "adults": (_("Fewer adults"), _("More adults")),
    "children": (_("Fewer children"), _("More children")),
}


# One sentence for a number below 0, above the limit or no number at all (Rulings 801,
# 820). Built when shown, in that request's language: Django's validators pass only
# limit_value, so a message with %(max)s of its own would fail there.
NUMBER_RANGE = lazy(
    lambda: gettext("Please enter a number from 0 to %(max)s.") % {"max": MAX_PARTY}, str
)()
NUMBER_ERRORS = {"min_value": NUMBER_RANGE, "max_value": NUMBER_RANGE, "invalid": NUMBER_RANGE}


# The longest answer kept (Ruling 1603); Signup.answer's max_length.
MAX_ANSWER = 500


class AnswerField(forms.CharField):
    """The answer to a session's question, as it is kept: "\n" line breaks and no space at
    either end, before its length is checked, so a line break counts once, as in the
    browser's maxlength (Ruling 1625). Only spaces is no answer."""

    def __init__(self, **kwargs):
        kwargs.setdefault("max_length", MAX_ANSWER)
        kwargs.setdefault("required", False)
        super().__init__(**kwargs)

    def to_python(self, value):
        return normalise_note(super().to_python(value))


class NumbersForm(forms.Form):
    adults = forms.IntegerField(
        label=_("Adults"), min_value=0, max_value=MAX_PARTY, initial=1, error_messages=NUMBER_ERRORS
    )
    children = forms.IntegerField(
        label=_("Children"), min_value=0, max_value=MAX_PARTY, initial=1, error_messages=NUMBER_ERRORS
    )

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
            raise forms.ValidationError(_("Please enter at least one person."), code=NO_PEOPLE)
        return cleaned


# The email field's help line and its mail hint, in the session page and on «My sign-ups».
DESCRIBED_BY = "email-help mail-hint"


def _address_attributes(form) -> None:
    """The email field's and the honeypot's attributes, the same on both forms (Ruling 1219)."""
    form.fields["email"].widget.attrs.update(
        {
            "autocomplete": "email",
            # The help line, then the line address.js fills with a hint (Ruling 269).
            "aria-describedby": DESCRIBED_BY,
            # Translators: under the email field when its domain looks mistyped. Keep {address}: the suggested address goes there, as a button.
            "data-hint": _("Did you mean {address}?"),
        }
    )
    form.fields["website"].widget.attrs.update({"tabindex": "-1", "autocomplete": "off"})


def _describe_email_error(form) -> bool:
    """Name the email field's error first in its description, as Django would; True if it has one."""
    # Set on the widget, the description replaces the one Django gives a field with
    # an error, so the error list is named first here.
    if not form.has_error("email"):
        return False
    form.fields["email"].widget.attrs["aria-describedby"] = f"{form['email'].auto_id}_error {DESCRIBED_BY}"
    return True


class SignupForm(NumbersForm):
    # Clear messages for a field left empty (Ruling 601); an invalid address keeps Django's.
    name = forms.CharField(
        label=_("Name"), max_length=200, error_messages={"required": _("Please enter your name.")}
    )
    email = forms.EmailField(
        label=_("Email"), max_length=254,
        error_messages={"required": _("Please enter your email address.")},
    )
    # Hidden from people; automated form fillers tend to complete it.
    website = forms.CharField(required=False)

    field_order = ["name", "email", "adults", "children"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].widget.attrs["autocomplete"] = "name"
        _address_attributes(self)

    def full_clean(self):
        super().full_clean()
        _describe_email_error(self)
        # The people error sits under the numbers, in #people-error (Ruling 615).
        if self.people_errors():
            self.fields["adults"].widget.attrs["aria-describedby"] = "people-error"

    def _non_field(self, people: bool):
        errors = [e for e in self.non_field_errors().as_data() if (e.code == NO_PEOPLE) == people]
        return self.error_class(errors, error_class="nonfield", renderer=self.renderer)

    def people_errors(self):
        """The "at least one person" error, shown under the two steppers (Ruling 600)."""
        return self._non_field(people=True)

    def top_errors(self):
        """The other errors that belong to no field (too many attempts): a notice at the top."""
        return self._non_field(people=False)

    def summary(self):
        """The error summary's entries (Rulings 598, 615): (field id, message) for each error,
        in the form's order, the people error pointing at the adults. The honeypot and
        the errors that belong to no field (too many attempts) are not listed."""
        entries = [
            (self[name].auto_id, message)
            for name in ("name", "email", "adults", "children")
            for message in self.errors.get(name, [])
        ]
        return entries + [(self["adults"].auto_id, message) for message in self.people_errors()]


class MySignupsForm(forms.Form):
    """«My sign-ups» (Ruling 1219): the address, as on the sign-up form, and its honeypot."""

    email = forms.EmailField(
        label=_("Email"), max_length=254,
        error_messages={"required": _("Please enter your email address.")},
    )
    website = forms.CharField(required=False)

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
        _address_attributes(self)

    def full_clean(self):
        super().full_clean()
        # Back with an error, the page opens at the field (Ruling 1240j).
        if _describe_email_error(self):
            self.fields["email"].widget.attrs["autofocus"] = True
