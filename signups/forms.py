from django import forms
from django.utils.functional import lazy
from django.utils.translation import gettext, ngettext
from django.utils.translation import gettext_lazy as _

from signups.notes import normalise_note
from signups.services import MAX_PARTY

# The code of the people errors: at least one, at most the session's places. The session page
# shows them under the numbers rather than at the top of the form (Rulings 600, 615, 5103).
NO_PEOPLE = "no_people"


def too_many(max_people: int) -> str:
    """The sentence for a party bigger than the whole session, in the active language: under the
    numbers on the sign-up form, and on the sign-up's own page (Rulings 5103, 5128)."""
    # Translators: under the numbers on the sign-up form, and on the page of a sign-up, when the party is bigger than the whole session. %(max)s is the session's number of places.
    return ngettext("This session has %(max)s place in all. Please enter at most %(max)s person.",
                    "This session has %(max)s places in all. Please enter at most %(max)s people.",
                    max_people) % {"max": max_people}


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
# The answer's help line, under its box on the sign-up form and on the manage page (Ruling 1603).
ANSWER_HELP = _(
    "Optional. Only the club's organising team sees your answer, and it is deleted the day after the session."
)
# The help line's id, which the box names as its description (Ruling 1614).
ANSWER_HELP_ID = "answer-help"
# Translators: under the answer to a session's question, on the sign-up form and on the page to change a sign-up, when it is too long. %(limit_value)d is the most characters allowed, %(show_value)d how many were typed.
ANSWER_TOO_LONG = _("Please shorten your answer to %(limit_value)d characters (it has %(show_value)d).")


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


def add_answer(form, session) -> None:
    """Give a family's form the box for the session's question, if it asks one (Rulings 1601,
    1622): labelled with the question, three rows, its help line as its description.

    The browser keeps no form history of it, does not fill it back in from the history
    and sends it to no spelling service (Ruling 1650f)."""
    if session is None or not session.question:
        return
    form.fields["answer"] = AnswerField(
        label=session.question, help_text=ANSWER_HELP, error_messages={"max_length": ANSWER_TOO_LONG},
        widget=forms.Textarea(attrs={"rows": 3, "autocomplete": "off", "spellcheck": "false"}),
    )
    form.fields["answer"].widget.attrs["aria-describedby"] = ANSWER_HELP_ID


def describe_answer_error(form) -> None:
    """Name the answer's error first in its description, as for the email field (Ruling 1622)."""
    if "answer" in form.fields and form.has_error("answer"):
        form.fields["answer"].widget.attrs["aria-describedby"] = f"{form['answer'].auto_id}_error {ANSWER_HELP_ID}"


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


class ManageForm(NumbersForm):
    """The manage page's form: the numbers, and the box for the session's question when it
    asks one (Ruling 1626). Without one the answer is never written."""

    def __init__(self, *args, session=None, **kwargs):
        super().__init__(*args, **kwargs)
        add_answer(self, session)

    def full_clean(self):
        super().full_clean()
        describe_answer_error(self)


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


# An address that is not valid: Django's msgid, so its English stays; our catalogue says it
# in a Sie sentence, as every other message (Ruling 3604).
INVALID_EMAIL = _("Enter a valid email address.")


class SignupForm(NumbersForm):
    # Clear messages for a field left empty (Ruling 601).
    name = forms.CharField(
        label=_("Name"), max_length=200, error_messages={"required": _("Please enter your name.")}
    )
    email = forms.EmailField(
        label=_("Email"), max_length=254,
        error_messages={"required": _("Please enter your email address."), "invalid": INVALID_EMAIL},
    )
    # Hidden from people; automated form fillers tend to complete it.
    website = forms.CharField(required=False)

    field_order = ["name", "email", "adults", "children"]

    def __init__(self, *args, session=None, **kwargs):
        """With a ``session`` that asks a question, the form has its box, last; else the form
        is as before and a posted answer is ignored (Ruling 1622). The editor's preview
        passes none."""
        super().__init__(*args, **kwargs)
        self.fields["name"].widget.attrs["autocomplete"] = "name"
        _address_attributes(self)
        add_answer(self, session)
        self.session = session

    def clean(self):
        """A party bigger than the whole session could never get a place: refused here, from
        the public maximum alone, so a known address, a new one and the honeypot get the same
        answer (Rulings 5103, 5129). The editor's preview passes no session."""
        cleaned = super().clean()
        adults, children = cleaned.get("adults"), cleaned.get("children")
        most = self.session.max_people if self.session is not None else None
        if most is not None and adults is not None and children is not None and adults + children > most:
            raise forms.ValidationError(too_many(most), code=NO_PEOPLE)
        return cleaned

    def full_clean(self):
        super().full_clean()
        _describe_email_error(self)
        describe_answer_error(self)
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
        the errors that belong to no field (too many attempts) are not listed. The answer's
        only error, its length, comes last, under the numbers as on the page (Ruling 1650d)."""
        entries = [
            (self[name].auto_id, message)
            for name in ("name", "email", "adults", "children")
            for message in self.errors.get(name, [])
        ]
        entries += [(self["adults"].auto_id, message) for message in self.people_errors()]
        return entries + [(self["answer"].auto_id, message) for message in self.errors.get("answer", [])]


class MySignupsForm(forms.Form):
    """«My sign-ups» (Ruling 1219): the address, as on the sign-up form, and its honeypot."""

    email = forms.EmailField(
        label=_("Email"), max_length=254,
        error_messages={"required": _("Please enter your email address."), "invalid": INVALID_EMAIL},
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
