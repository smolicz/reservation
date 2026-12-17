import datetime as dt
import re
from collections import Counter
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.views.main import ORDER_VAR, ChangeList
from django.contrib.admin.widgets import AdminRadioSelect, AdminSplitDateTime, AdminTextareaWidget
from django.core.exceptions import PermissionDenied
from django.core.validators import MaxLengthValidator
from django.db import transaction
from django.db.models import Case, Count, DateTimeField, F, IntegerField, Q, Value, When
from django.db.models.constants import LOOKUP_SEP
from django.forms.models import BaseInlineFormSet, InlineForeignKeyField
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.functional import cached_property
from django.utils.html import format_html, format_html_join
from django.utils.text import capfirst, format_lazy
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext, pgettext_lazy
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from signups import pictures, services
from signups.copying import CopyDates, copy_dates
from signups.daywords import at_the_door, day_label
from signups.forms import AnswerField
from signups.groups import LabelWithId
from signups.links import session_url
from signups.models import COLOUR_HEX, Category, Session, SessionPicture, Signup, category_key, queue_order
from signups.organiser import fill_percent, people_words, places_left, room, with_numbers
from signups.reminders import reminder_opens_at
from signups.sharing import share_text, whatsapp_url
from signups.templatetags.categories import category_dot, colour_dot, sign_svg
from signups.templatetags.daywords import time_range


def _fields_but_reminded(*, answer: bool = True) -> list[str]:
    """Every column an admin save may write: all but the key, `reminded_at` and `arrived_at`.

    Neither is on the page, and each is set elsewhere at any moment: a cron claim, or a
    tick at the door on the attendance list (Ruling 686). One that lands between this
    page's load and save must not be undone by writing the old value back (SQLite's
    IMMEDIATE lock serialises that; PostgreSQL does not).

    Without the answer's box on the page (``answer=False``), `answer` is not written either:
    the purge may clear it between the load and the save (Ruling 1650b)."""
    left_out = ("reminded_at", "arrived_at") if answer else ("reminded_at", "arrived_at", "answer")
    return [f.name for f in Signup._meta.concrete_fields if not f.primary_key and f.name not in left_out]


def _fields_but_called_off() -> list[str]:
    """Every column a Save on the session page writes: all but the key, `cancelled_at`
    and `cancel_reason` (Ruling 880).

    Neither is on the form. The page reads the session without a lock, so a Save that
    began before another organiser called it off must not make it live again."""
    return [
        f.name for f in Session._meta.concrete_fields
        if not f.primary_key and f.name not in ("cancelled_at", "cancel_reason")
    ]


def _prepare_for_save(signup: Signup, is_new: bool) -> None:
    """Keep the timestamps in step with a status an organiser set by hand."""
    now = timezone.now()
    if is_new:
        signup.manual = True
    if signup.status == Signup.Status.CONFIRMED and signup.confirmed_at is None:
        signup.confirmed_at = now
    if signup.status == Signup.Status.CANCELLED and signup.cancelled_at is None:
        signup.cancelled_at = now
    if signup.status != Signup.Status.CANCELLED:
        signup.cancelled_at = None
    if signup.status == Signup.Status.WAITING:
        signup.waiting_since = signup.waiting_since or now
    else:
        signup.waiting_since = None


def _move_up_sessions(session_ids) -> list[Signup]:
    """Give free places in each of these sessions to the waiting list. Returns who moved up."""
    moved = []
    for session in Session.objects.filter(pk__in=set(session_ids)):
        moved += services.move_up(session)
    return moved


def _warn_failed(request, failed: int) -> None:
    if failed:
        messages.warning(
            request,
            ngettext(
                "%(count)d email could not be sent. Please tell that person yourself.",
                "%(count)d emails could not be sent. Please tell those people yourself.",
                failed,
            )
            % {"count": failed},
        )


def _warn_without_email(request, signups) -> None:
    """Name the families told who have no email address: the organiser tells them (Rulings
    663, 714). At most twenty names, as on the note's page."""
    from signups.notes import names_of

    without = [signup for signup in signups if not signup.email]
    if without:
        # The note page's own words; the sentence's full stop is added here.
        messages.warning(
            request,
            _("No email address, please tell them yourself: %(names)s") % {"names": names_of(without)} + ".",
        )


def _drop_answer_on_move(request, signup, old_session_id) -> bool:
    """A sign-up moved to another session takes its answer only to the same question,
    compared without the spaces at either end (an empty one is another question), and never
    an answer that has expired. Returns True when the answer must be written: the save then
    writes it, box or not (Ruling 1664).

    The organiser is told when an answer the pages still showed goes; an expired one goes
    without a word, as no page showed it any more."""
    old = Session.objects.only("question", "ends_at").get(pk=old_session_id)
    expired = old.answers_expired()
    if not expired and old.question.strip() == signup.session.question.strip():
        return False
    if signup.answer and not expired:
        messages.warning(
            request, _("The new session does not ask the same question, so the family's answer was removed.")
        )
    signup.answer = ""
    return True


def _report_moved_up(request, moved) -> None:
    """Name the families moved up, in queue order.

    Those without an email address learn it only from the organiser."""
    if moved:
        messages.info(
            request,
            _("Moved up from the waiting list: %(names)s.")
            % {"names": ", ".join(signup.name for signup in moved)},
        )


def _warn_too_big_to_move_up(request, session) -> None:
    """A maximum below a waiting party's size leaves that family waiting for good."""
    if session.max_people is None:
        return
    waiting = session.signups.filter(status=Signup.Status.WAITING).order_by(*queue_order())
    too_big = [signup.name for signup in waiting if signup.party_size > session.max_people]
    if too_big:
        messages.warning(
            request,
            _(
                "These families on the waiting list are larger than the new maximum "
                "and cannot move up: %(names)s. Please tell them."
            )
            % {"names": ", ".join(too_big)},
        )


class ConfirmedByDefaultMixin:
    """Sign-ups an organiser types in are confirmed unless they say otherwise."""

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "status":
            kwargs.setdefault("initial", Signup.Status.CONFIRMED)
        return super().formfield_for_choice_field(db_field, request, **kwargs)


class NamedFieldsMixin:
    """Names the boxes Django shows without a <label>, so screen readers can say them.

    The date/time widget writes "Date:" and "Time:" as plain text, and a tabular
    inline has only column headings; each box gets its field's label instead.
    """

    name_every_field = False

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field is None:
            return None
        label = capfirst(db_field.verbose_name)
        if isinstance(field.widget, AdminSplitDateTime):
            date, time = field.widget.widgets
            date.attrs["aria-label"] = format_lazy(_("{field}, date"), field=label)
            time.attrs["aria-label"] = format_lazy(_("{field}, time"), field=label)
        elif self.name_every_field:
            field.widget.attrs.setdefault("aria-label", label)
        return field


class StaleCheckMixin:
    """Refuses to save a sign-up that changed after the organiser's page was loaded.

    For a sign-up that exists, each box also carries, hidden, the value the page
    was loaded with, so `has_changed()` measures the organiser's own edits: a row
    of the sign-up table they did not touch is not written. A sign-up they do save
    is compared with the stored row first; if a family deregistered or moved up
    meanwhile, the save is refused instead of putting the old values back.
    """

    # The sign-up's own page is saved even when nothing was edited, so it is always
    # checked; Django skips an untouched table row, so a row is checked when edited.
    check_unchanged = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk is not None:
            for field in self._watched_fields().values():
                field.show_hidden_initial = True

    def _watched_fields(self) -> dict:
        """The form's fields that hold a column of the sign-up (not its id or its session row)."""
        columns = {f.name for f in self._meta.model._meta.concrete_fields if not f.primary_key}
        return {
            name: field for name, field in self.fields.items()
            if name in columns and not isinstance(field, InlineForeignKeyField)
        }

    def _changed_meanwhile(self) -> bool:
        fields = self._watched_fields()
        rows = self._meta.model._default_manager.filter(pk=self.instance.pk)
        stored = rows.values(*fields).first()
        if stored is None:  # deleted meanwhile
            return True
        for name, field in fields.items():
            seen = field.hidden_widget().value_from_datadict(
                self.data, self.files, self.add_initial_prefix(name)
            )
            if field.has_changed(stored[name], seen):
                return True
        return False

    def clean(self):
        cleaned_data = super().clean()
        if (
            self.instance.pk is not None
            and (self.check_unchanged or self.has_changed())
            and self._changed_meanwhile()
        ):
            # Django ignores the errors of a row marked for deletion: not deleted either.
            self.cleaned_data.pop("DELETE", None)
            raise forms.ValidationError(
                _(
                    "This sign-up was changed meanwhile, by the family or by the waiting list. "
                    "Reload the page to see the change."
                ),
                code="changed_meanwhile",
            )
        return cleaned_data


class SignupRowForm(StaleCheckMixin, forms.ModelForm):
    """A row of the sign-up table on the session page."""


class SignupAdminForm(StaleCheckMixin, forms.ModelForm):
    """The sign-up's own page."""

    check_unchanged = True


def _answers_shown(session) -> bool:
    """Whether the session page's sign-up table has the answers' box (Rulings 1604, 1627,
    1634, 1650a): while the session asks a question or one of its sign-ups holds an answer,
    and never once its answers have expired, the day after its end (Ruling 1663). Asked
    several times per page, so kept on the session for the request."""
    if session is None or session.pk is None:
        return False
    if not hasattr(session, "_answers_shown"):
        session._answers_shown = not session.answers_expired() and (
            bool(session.question) or session.signups.exclude(answer="").exists()
        )
    return session._answers_shown


class AnswerBoxMixin:
    """The answer as a box of two rows, kept as the families' form keeps it (Ruling 1625)."""

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "answer":
            kwargs.update(form_class=AnswerField, widget=AdminTextareaWidget(attrs={"rows": 2}))
        return super().formfield_for_dbfield(db_field, request, **kwargs)


class SignupFormSet(BaseInlineFormSet):
    def add_fields(self, form, index):
        super().add_fields(form, index)
        if "DELETE" in form.fields:  # the "Delete?" column: a heading, no label
            form.fields["DELETE"].widget.attrs["aria-label"] = _("Delete")


class SignupInline(NamedFieldsMixin, ConfirmedByDefaultMixin, AnswerBoxMixin, admin.TabularInline):
    name_every_field = True  # a table row: column headings only, no labels
    model = Signup
    form = SignupRowForm
    formset = SignupFormSet
    # The answer last, so the columns before it keep their places (Ruling 1650a).
    fields = ["name", "email", "adults", "children", "status", "late_cancel", "no_show", "answer"]
    extra = 0

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        if not _answers_shown(obj):
            fields = [name for name in fields if name != "answer"]
        return fields


def _picture_of(session, *, fresh=False) -> SessionPicture | None:
    """The session's picture without its bytes (never `session.picture`, which loads them).

    The form, the fieldsets, the previews and the page all ask, so the answer is
    kept on the session object for the rest of the request."""
    if session is None or session.pk is None:
        return None
    if fresh or not hasattr(session, "_picture_facts"):
        session._picture_facts = (
            SessionPicture.objects.defer("large", "small").filter(session_id=session.pk).first()
        )
    return session._picture_facts


# What a copy takes from its source as it is (Ruling 173); the dates: §8.4, Rulings 235, 238.
COPIED_FIELDS = [
    "title", "description", "place", "map_link", "fee_text", "max_people", "cutoff_hours",
    "question",  # Ruling 1602
]
_NOT_LOOKED_UP = object()  # SessionAdmin._copy_source keeps a miss too


def _copy_dates(source: Session) -> CopyDates:
    """When the copy of `source` starts and ends, skipping weeks the same session already has.

    One query for the starts taken: sessions with the same title, not cancelled, still to
    come (Ruling 235). Kept on the source, which `SessionAdmin._copy_source` keeps for the
    request, so the form and the note ask once."""
    if not hasattr(source, "_proposed_dates"):
        now = timezone.now()
        taken = set(
            Session.objects.filter(title=source.title, cancelled_at__isnull=True, starts_at__gt=now)
            .values_list("starts_at", flat=True)
        )
        source._proposed_dates = copy_dates(source.starts_at, source.ends_at, now, taken)
    return source._proposed_dates


def _copied_values(source: Session) -> dict:
    """The add form's values for a copy of `source`: its fields, the next date, its picture's words.

    Never the cancelled state, the example flag or the public link: the copy is
    neither cancelled nor an example, and the model makes it a link of its own."""
    dates = _copy_dates(source)
    values = {name: getattr(source, name) for name in COPIED_FIELDS}
    values |= {"starts_at": dates.starts_at, "ends_at": dates.ends_at}
    picture = _picture_of(source)
    if picture is not None:
        values |= {"picture_description": picture.description, "picture_focus": picture.focus}
    values["categories"] = list(source.categories.values_list("pk", flat=True))
    return values


class HttpsURLField(forms.URLField):
    """A URL box that takes a pasted "maps.app.goo.gl/x" as https.

    Django builds the form class's own fields (once at import, again in `get_form`)
    without asking the admin, and a bare `forms.URLField()` warns and assumes http."""

    def __init__(self, **kwargs):
        kwargs.setdefault("assume_scheme", "https")
        super().__init__(**kwargs)


class SpotlightFilter(admin.BooleanFieldListFilter):
    """The yes/no filter titled «spotlight»: «By show in the spotlight» read oddly (Ruling 546)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.title = _("spotlight")


class CategoryFilter(admin.RelatedFieldListFilter):
    """The categories filter: its last choice reads «No category», not Django's «-» (Ruling 3125).
    Its query strings are Django's own."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.empty_value_display = _("No category")


class SessionChangeList(ChangeList):
    """The sessions list in the order an organiser needs (Ruling 3124), which is no column's."""

    def get_ordering_field_columns(self):
        """No heading shows as sorted until one is clicked: Django would mark «When» as sorted
        latest first, from the model's own order (Ruling 3150g)."""
        if not self.params.get(ORDER_VAR):
            return {}
        return super().get_ordering_field_columns()

    def get_ordering(self, request, queryset):
        """A clicked heading's ties keep the latest start first, as when the model's order
        was the list's (Ruling 3150g). A `?o=` that names no sortable column (the tick-box
        column, a stale number) sorts nothing, so the list keeps its own order (Ruling 3152e)."""
        if self._sorts_by_a_column():
            queryset = queryset.order_by("-starts_at")
        return super().get_ordering(request, queryset)

    def _sorts_by_a_column(self) -> bool:
        """Whether a part of `?o=` names a column Django will sort by; it skips the others."""
        for part in self.params.get(ORDER_VAR, "").split("."):
            try:
                name = self.list_display[int(part.rpartition("-")[2])]
            except (IndexError, ValueError):
                continue
            if self.get_ordering_field(name):
                return True
        return False


class CategoryBoxes(forms.CheckboxSelectMultiple):
    """The session's categories: one group of boxes, named by the field's label (Ruling 300),
    each with the category's dot or sign before its name, as the members see it (Rulings 433,
    2023)."""

    template_name = "signups/widgets/category_boxes.html"
    option_template_name = "signups/widgets/dot_option.html"

    class Media:
        css = {"all": ["signups/signs.css"]}  # Ruling 2026

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        category = getattr(value, "instance", None)
        option["dot"] = category_dot(category) if isinstance(category, Category) else ""
        return option


class ColourRadios(AdminRadioSelect):
    """A category's colour: one group named by the field's label, like the session's boxes
    (Ruling 300); each choice the radio, then the colour's dot, then its name (Ruling 433)."""

    template_name = "signups/widgets/category_boxes.html"
    option_template_name = "signups/widgets/dot_option.html"

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        option["dot"] = colour_dot(COLOUR_HEX.get(value, ""))
        return option


class SignRadios(AdminRadioSelect):
    """A category's sign: one group named by the field's label, after the colours; each choice
    the radio, then the sign, then its name; «No sign» first, as Django writes it (Ruling 2026)."""

    template_name = "signups/widgets/category_boxes.html"
    option_template_name = "signups/widgets/dot_option.html"

    class Media:
        css = {"all": ["signups/signs.css"]}

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        option["dot"] = sign_svg(value)
        return option


class NativeTimeInput(forms.TimeInput):
    """The phone's own time picker, in whole minutes: «09:30» (Ruling 784).

    A time stored with seconds (from code or an import) shows them, «09:30:15», with
    `step="1"`: shown without them and posted back, it would be a new start and email every
    family; with `step="60"` the browser would refuse to save it. Microseconds are never
    shown: Django drops them from a form's initial values."""

    input_type = "time"

    def format_value(self, value):
        if isinstance(value, dt.time):
            return value.strftime("%H:%M:%S" if value.second else "%H:%M")
        return super().format_value(value)  # typed text, as it was typed

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        seconds = (context["widget"]["value"] or "").count(":") > 1
        context["widget"]["attrs"]["step"] = "1" if seconds else "60"
        return context


class NativeSplitDateTime(AdminSplitDateTime):
    """A session's start: the phone's own date and time pickers (Rulings 755, 782).

    Still Django's admin widget, for its template, its «Date:» and «Time:» and the boxes'
    names (`NamedFieldsMixin`). The boxes lose `vDateField` and `vTimeField`, so Django's
    calendar, clock and server-time warning no longer attach, and their scripts leave the
    page. The date is ISO in every language, which is what a date box takes."""

    def __init__(self, attrs=None):
        boxes = [forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), NativeTimeInput()]
        forms.MultiWidget.__init__(self, boxes, attrs)


# What admin-dates.js says in the live region (Rulings 786, 958); it fills in {date} and {time}.
DURATION_WORDS = {
    "moved": _("The end is now on {date}."),
    "set": _("End: {date}, {time}"),
    "first": _("Enter the start first."),
}
DURATIONS = [(60, _("1 h")), (90, _("1½ h")), (120, _("2 h")), (180, _("3 h"))]


class NativeSplitDateTimeEnd(NativeSplitDateTime):
    """A session's end: the start's boxes, then «Duration:» and its four buttons, then the live
    region the script speaks in, all in one box so they stack under the boxes (Rulings 786, 950).

    The buttons are `hidden` until the script shows them: without it there are no dead buttons."""

    template_name = "signups/widgets/split_datetime_end.html"

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context["duration_label"] = _("Duration:")
        context["durations"] = DURATIONS
        context["words"] = DURATION_WORDS
        return context


class SessionEndField(forms.SplitDateTimeField):
    """A session's end, read on the club's real clock on the nights it changes (Ruling 1462).

    A duration counts on the clock's own numbers (Ruling 790), so «3 h» from 23:30 can end at
    02:30 on the spring night that has no 02:30, and «2 h» from 00:30 at the autumn night's
    02:30, which comes twice. Django refuses both with a message about the time zone. The end
    instead takes the offset from before the change (`fold=0`): a skipped time is on by the hour
    skipped (02:30 is 03:30 summer time) and a repeated one is its first, summer-time instant.
    The start keeps Django's check; the model's «end after the start» still applies."""

    def compress(self, data_list):
        try:
            return super().compress(data_list)
        except forms.ValidationError as error:
            if error.code != "ambiguous_timezone":
                raise
        zone = timezone.get_current_timezone()
        wall = dt.datetime.combine(*data_list).replace(tzinfo=zone)
        # Through UTC, so a skipped 02:30 reads 03:30, as it is saved and shown. Python compares two
        # times in one zone by their clock, as the model's «end after the start» does.
        return wall.astimezone(dt.UTC).astimezone(zone)


# The club's own zone has a name in the page's language; any other is its last part (Ruling 955).
ZONE_PLACES = {"Europe/Zurich": pgettext_lazy("time zone", "Zurich")}


def zone_place(zone: str) -> str:
    """«Zurich» for Europe/Zurich, «New York» for America/New_York."""
    return ZONE_PLACES.get(zone) or zone.rsplit("/", 1)[-1].replace("_", " ")


def _when_description() -> str:
    """The line under «When» (Ruling 955), which replaces Django's per-box server-time warning.
    Django prints a fieldset's description unescaped."""
    sentence = _("All times are local time in %(place)s.")
    return format_html("{}", sentence % {"place": zone_place(settings.TIME_ZONE)})


class SessionAdminForm(forms.ModelForm):
    picture_upload = forms.FileField(
        label=_("Picture"),
        required=False,
        help_text=_(
            "JPEG, PNG or WebP, up to 20 MB. It is made smaller and its location data is removed. "
            "Everyone with the link sees it: choose a picture without recognisable children, "
            "or ask their parents first."
        ),
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
    )
    picture_description = forms.CharField(
        label=_("Description of the picture"),
        max_length=200,
        required=False,
        help_text=_("For people who cannot see the picture. Leave empty if it only decorates."),
    )
    picture_focus = forms.ChoiceField(
        label=_("Focus"),
        choices=SessionPicture.Focus.choices,
        required=False,  # empty means unchanged (middle for a new picture)
        initial=SessionPicture.Focus.MIDDLE,
        help_text=_("Which part stays visible when the picture is cropped."),
    )
    remove_picture = forms.BooleanField(label=_("Remove picture"), required=False)
    # In the note above Save, drawn by hand (Rulings 665, 666, 711).
    just_a_correction = forms.BooleanField(
        label=_("Only a correction – send no email"), required=False, initial=False
    )
    new_category = forms.CharField(
        label=_("New category"),
        required=False,
        strip=False,  # spaces alone are a mistake to point out, not an empty box
        help_text=_("Added and ticked when you save. If a category of that name exists, that one is ticked."),
        widget=forms.TextInput(attrs={"class": "vTextField"}),
    )

    # The session a new one is copied from; set by SessionAdmin.get_form (Ruling 172).
    copy_source = None
    # Whether the user may add categories, which the New category box does (Ruling 292).
    can_add_category = False
    # Whether the user may change this session, which the correction box needs (Ruling 711).
    can_correct = False

    class Meta:
        model = Session
        fields = "__all__"
        field_classes = {"map_link": HttpsURLField, "ends_at": SessionEndField}  # Ruling 1462
        # Here, not in formfield_overrides: no other page's dates change (Rulings 783, 953).
        widgets = {"starts_at": NativeSplitDateTime, "ends_at": NativeSplitDateTimeEnd}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.can_add_category:
            del self.fields["new_category"]
        if self.instance.pk is None or not self.can_correct:
            del self.fields["just_a_correction"]
        picture = _picture_of(self.instance)
        if picture is not None:
            self.fields["picture_description"].initial = picture.description
            self.fields["picture_focus"].initial = picture.focus
        source = self.copy_source
        if source is not None and self.instance.pk is None:
            # The preview shows the source's picture; the new session has none yet.
            self.instance._copy_picture = (source.public_id, _picture_of(source))
            if self.is_bound:
                # Django's add view sends no initial values with a POST. The copy's
                # are what the organiser saw, so `changed_data` compares with them.
                self.initial = {**_copied_values(source), **self.initial}
        # The box strips what is typed. A place stored with spaces (a shell, an import)
        # would be "changed" by every Save, and email everyone (Ruling 883).
        if isinstance(self.initial.get("place"), str):
            self.initial["place"] = self.initial["place"].strip()

    def clean(self):
        cleaned = super().clean()
        # Ruling 135: a pin for the old meeting point would send families to the wrong
        # place (and the "session changed" email would carry it). A new place without a
        # new link drops the old one; "Open map" then searches for the new place. On a
        # copy's add form the old link is the source's, the form's initial value (§8.6).
        # Only a correction is a typo fixed, not a new meeting point: the pin stays (Ruling 881).
        old_link = self.instance.map_link if self.instance.pk else self.initial.get("map_link")
        self.map_link_dropped = bool(
            "map_link" in self.fields and old_link
            and "place" in self.changed_data and "map_link" not in self.changed_data
            and not cleaned.get("just_a_correction")
        )
        if self.map_link_dropped:
            cleaned["map_link"] = ""
        return cleaned

    @cached_property
    def changed_data(self):
        # The correction box changes nothing in the session: it never reaches the history,
        # and ticked alone it is no change (Ruling 711).
        return [name for name in super().changed_data if name != "just_a_correction"]

    def clean_new_category(self) -> str:
        """The new category's name, its spaces tidied; "" for none (Ruling 292)."""
        typed = self.cleaned_data["new_category"]
        name = " ".join(typed.split())
        if typed and not name:
            raise forms.ValidationError(_("Enter a name, or leave this box empty."), code="blank")
        MaxLengthValidator(Category._meta.get_field("name").max_length)(name)
        return name

    def _save_m2m(self):
        super()._save_m2m()  # the ticked boxes
        name = self.cleaned_data.get("new_category")
        if name:
            # Made only now, when the whole form is valid; one of the same name is taken.
            category = Category.objects.get_or_create(name_key=category_key(name), defaults={"name": name})[0]
            self.instance.categories.add(category)

    def clean_picture_upload(self) -> pictures.ProcessedPicture | None:
        upload = self.cleaned_data.get("picture_upload")
        if not upload:
            return None
        result = getattr(upload, "processed", None) or pictures.process_upload(upload)
        if isinstance(result, pictures.PictureError):
            raise forms.ValidationError(str(result), code=result.code)
        return result


def _day_and_date(moment, day="") -> str:
    """Read like the start page's list: "Wed, Dec. 9, 2026" / "Mi, 9. Dezember 2026".

    A day label («Heute», Ruling 773) takes the weekday's place, as «Demnächst» does."""
    local = timezone.localtime(moment)
    return f'{day or date_format(local, "D")}, {date_format(local, "DATE_FORMAT")}'


def _badges(words) -> str:
    """Small text badges, each after a space: a word, never only a colour (Rulings 747, 750). A
    (word, kind) pair takes a family's colours: "full", "few" or "bad" (Ruling 4505)."""
    pairs = (word if isinstance(word, tuple) else (word, "") for word in words)
    return format_html_join("", ' <span class="gl-badge{}">{}</span>',
                            ((f" gl-{kind}" if kind else "", word) for word, kind in pairs))


def _state_badge(session, now):
    """A session's state in the families' words (Rulings 4505, 4525): full with a waiting list,
    the few places left, or that it has taken place; None otherwise. Called off is said apart."""
    state = room(session, now)
    if state == "full":
        return _("Full, waiting list open"), "full"
    if state == "few":
        left = places_left(session)
        return ngettext("%(n)s place left", "%(n)s places left", left) % {"n": left}, "few"
    if session.has_taken_place(now):
        return _("Has taken place"), ""
    return None


def _sub_lines(lines) -> str:
    """The muted lines under a cell's first line, each a block of its own (Ruling 750)."""
    return format_html_join("", ' <span class="gl-sub">{}</span>', ((line,) for line in lines))


def _copy_picture(source, session, *, description, focus, picture=None) -> None:
    """Give a new session the source's picture: both sizes, the form's words (Ruling 175).

    Its bytes are read here only, or once by a series, which passes the source's
    `picture` for each of its sessions (Ruling 1113). A picture deleted since the form
    opened means none."""
    if picture is None:
        picture = SessionPicture.objects.filter(session_id=source.pk).first()
    if picture is None:
        return
    picture.session = session  # also the key: the save below inserts a new row
    picture._state.adding = True
    if description is not None:
        picture.description = description
    picture.focus = focus or picture.focus
    picture.save(force_insert=True)  # a new updated_at, so a fresh version in its address


def _save_picture_changes(session, form, source=None) -> None:
    """Apply the Picture fieldset: upload, remove, or a new description or focus.

    A description or focus left out of the form means unchanged, like an empty focus.
    A copy of `source` takes its picture, unless the form uploads or removes one."""
    data = form.cleaned_data
    existing = _picture_of(session, fresh=True)
    upload, focus = data.get("picture_upload"), data.get("picture_focus") or None
    description = data.get("picture_description", "") if "picture_description" in form.data else None
    if upload is not None:
        if description is None:
            description = existing.description if existing else ""
        focus = focus or (existing.focus if existing else SessionPicture.Focus.MIDDLE)
        pictures.save_picture(session, upload, description=description, focus=focus)
    elif data.get("remove_picture"):
        SessionPicture.objects.filter(session=session).delete()
    elif source is not None and existing is None:
        _copy_picture(source, session, description=description, focus=focus)
    elif existing is not None:
        changes = {}
        if description is not None and description != existing.description:
            changes["description"] = description
        if focus and focus != existing.focus:
            changes["focus"] = focus
        if changes:
            # update(), not save(): the bytes are unchanged, so cached copies stay valid.
            SessionPicture.objects.filter(pk=existing.pk).update(**changes)
    del session._picture_facts  # changed above: whoever asks next reads it again


@dataclass
class SessionChange:
    """What a save that moved the start or the place did, reported after Django's own
    message (Rulings 666, 667, 712)."""

    families: list  # services.attending(), read once
    failed: int  # of the emails about the change
    correction: bool
    failed_moving_up: int = 0  # counted in the same one warning, as before

    def report(self, request) -> None:
        if self.families and self.correction:
            messages.info(request, _("The families were not told (only a correction)."))
        elif self.families:
            told = max(sum(1 for signup in self.families if signup.email) - self.failed, 0)
            if told:
                messages.success(request, ngettext(
                    "The new time or place was sent to %(n)d family by email.",
                    "The new time or place was sent to %(n)d families by email.",
                    told,
                ) % {"n": told})
            _warn_without_email(request, self.families)
        _warn_failed(request, self.failed + self.failed_moving_up)


def _change_note(form, saved: Session, families: list) -> dict:
    """The note above Save: how many families a new time or place emails, and whom to tell
    (Ruling 665). The script compares the boxes with the saved session, written as the
    boxes show it: after a failed save the boxes hold the typed values (Ruling 708)."""
    widget = form.fields["starts_at"].widget
    date, time = widget.decompress(saved.starts_at)
    count = sum(1 for signup in families if signup.email)
    return {
        "gets_email": ngettext(
            "When you save, %(n)d family gets an email about the new time or place.",
            "When you save, %(n)d families get an email about the new time or place.",
            count,
        ) % {"n": count},
        "without_email": [signup.name for signup in families if not signup.email],
        "saved_date": widget.widgets[0].format_value(date),
        "saved_time": widget.widgets[1].format_value(time),
        "saved_place": saved.place.strip(),  # as the box shows it (Ruling 883)
        # Back from a failed save that moved the start or the place: shown at once.
        "shown": form.is_bound and bool({"starts_at", "place"} & set(form.changed_data)),
        "box": form["just_a_correction"],
    }


# The crop previews: a list row on a phone shows no picture since round 91 (Rulings 4602, 4632).
FRAMES = [
    ("wide", _("On the session page")),
    ("square", _("In the list on larger screens")),
]


# Addresses at the domains reserved for examples (RFC 2606) cannot belong to real
# families: the demo's own sign-ups use example.org (Ruling 171).
_RESERVED_EXAMPLE_ADDRESS = Q()
for _ending in ("@example.org", "@example.com", "@example.net", ".example", ".test", ".invalid"):
    _RESERVED_EXAMPLE_ADDRESS |= Q(email__iendswith=_ending)


@admin.register(Session)
class SessionAdmin(NamedFieldsMixin, admin.ModelAdmin):
    # Three cells that say what an organiser needs; the link is the whole first cell
    # (Rulings 745, 766). Their numbers come from the list's one query (Ruling 774).
    list_display = ["session_column", "when_column", "places_column"]
    list_display_links = ["session_column"]
    search_fields = ["title", "place"]
    date_hierarchy = "starts_at"
    form = SessionAdminForm
    # The form under three headings, then the picture (Ruling 934). The spotlight tick after
    # the categories, and after New category when that box shows (Ruling 467). The headcount
    # and the calling off are in the card above the form, not here (Rulings 931, 932).
    session_fieldsets = [
        (_("What and where"), ["title", "description", "place", "map_link", "categories", "spotlight"]),
        (_("When"), ["starts_at", "ends_at", "cutoff_hours"]),
        (_("Places and fee"), ["max_people", "fee_text", "question"]),  # the question last (Ruling 1621)
    ]
    list_filter = [("categories", CategoryFilter), ("spotlight", SpotlightFilter)]
    readonly_fields = ["headcount_display", "cancelled_at", "cancel_reason", "picture_previews"]
    inlines = [SignupInline]
    actions = ["cancel_sessions"]

    def get_ordering(self, request):
        """The coming sessions first, soonest first, then the past ones, latest first (Ruling
        3124). A session under way counts as coming, as `has_taken_place` has it. The model's
        own order, the latest start first, stays: other code relies on it."""
        coming = Q(ends_at__gte=timezone.now())
        return [
            Case(When(coming, then=0), default=1, output_field=IntegerField()).asc(),
            Case(When(coming, then=F("starts_at")), output_field=DateTimeField()).asc(nulls_last=True),
            F("starts_at").desc(),
        ]

    def get_changelist(self, request, **kwargs):
        return SessionChangeList

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        # Only the list, and the actions that post to its address, count (Ruling 774):
        # the change, delete and history pages keep the plain sessions.
        changelist = f"{self.opts.app_label}_{self.opts.model_name}_changelist"
        if getattr(request.resolver_match, "url_name", None) == changelist:
            queryset = with_numbers(queryset)
        return queryset

    @admin.display(description=capfirst(Session._meta.verbose_name), ordering="title")
    def session_column(self, obj):
        """The title, the place and the badges, all of it the row's one link (Ruling 766).

        A called-off session says only that, in red: it is never in the spotlight (Rulings 745,
        4505). Otherwise Example first, then the state, then the spotlight (Ruling 4525)."""
        if obj.is_cancelled:
            badges = [(_("Cancelled"), "bad")]
        else:
            state = _state_badge(obj, timezone.now())
            badges = [word for ticked, word in ((obj.is_example, _("Example")), (state, state),
                                                (obj.spotlight, _("In the spotlight"))) if ticked]
        return format_html('{} <span class="gl-sub">{}</span>{}', obj.title, obj.place, _badges(badges))

    @admin.display(description=_("When"), ordering="starts_at")
    def when_column(self, obj):
        """«Mi, 16. Dezember 2026» or «Heute, 16. Dezember 2026», then «10:00–12:00» (Rulings 772, 773)."""
        return format_html(
            "{}{}",
            _day_and_date(obj.starts_at, day_label(obj, timezone.now())),
            _sub_lines([time_range(timezone.localtime(obj.starts_at), obj.ends_at)]),
        )

    @admin.display(description=_("Places"), ordering="taken")
    def places_column(self, obj):
        """«Demnächst»'s words and fill bar, the confirmed adults and children, and the sign-ups
        still open; «–» for a called-off session, whose numbers mean nothing (Ruling 745)."""
        if obj.is_cancelled:
            return "–"
        if obj.max_people:
            state = room(obj)  # the bar in the family's colour, grey otherwise (Ruling 4505)
            first = format_html(
                '{} <span class="cu-bar{}" aria-hidden="true"><span style="width:{}%"></span></span>',
                _("%(taken)s of %(max)s places taken") % {"taken": obj.taken, "max": obj.max_people},
                f" gl-{state}" if state else "",
                fill_percent(obj),
            )
        else:
            first = _("%(taken)s signed up") % {"taken": obj.taken}
        lines = [people_words(obj.adults, obj.children)] if obj.taken else []
        still_open = []
        if obj.pending:
            still_open.append(ngettext(
                "%(n)s sign-up not yet confirmed", "%(n)s sign-ups not yet confirmed", obj.pending,
            ) % {"n": obj.pending})
        if obj.waiting:
            still_open.append(ngettext(
                "%(n)s on the waiting list", "%(n)s on the waiting list", obj.waiting,
            ) % {"n": obj.waiting})
        if still_open:
            lines.append(" · ".join(still_open))
        return format_html("{}{}", first, _sub_lines(lines))

    def _glance(self, session: Session) -> dict:
        """The card above the form of a saved session (Rulings 931-933): when and where, the
        sessions list's own places cell, the badges, when and why it was called off, and
        which jobs its bar offers.

        One query: the numbers are the list's (`with_numbers`), read from the database, so
        after a failed save the card shows the saved session, not what was typed."""
        numbered = with_numbers(Session.objects.filter(pk=session.pk)).get()
        now = timezone.now()
        taken_place = numbered.has_taken_place(now)
        # The list's state badge after Example; a called-off session's error note says it (Ruling 4560m).
        state = None if numbered.is_cancelled else _state_badge(numbered, now)
        badges = [word for shown, word in ((numbered.is_example, _("Example")), (state, state)) if shown]
        when = _day_and_date(numbered.starts_at, day_label(numbered, now))
        times = time_range(timezone.localtime(numbered.starts_at), numbered.ends_at)
        glance = {
            "heading": f"{when}, {times}",
            "badges": _badges(badges),
            "place": numbered.place,
            # The jobs bar (Ruling 933). «Write to the families» follows the notes panel's link.
            "share": not numbered.is_cancelled and not taken_place,  # the share kit shows
            "poster": not taken_place,  # a called-off session's notice for the door
            "at_the_door": at_the_door(numbered, now),
        }
        if numbered.is_cancelled:
            # Django's own error note says it; a called-off session's numbers mean nothing.
            called_off = _("Called off on %(date)s")
            glance["called_off"] = called_off % {
                "date": date_format(timezone.localtime(numbered.cancelled_at), "DATE_FORMAT"),
            }
            if numbered.cancel_reason:
                reason = _("Reason: %(reason)s")
                glance["reason"] = reason % {"reason": numbered.cancel_reason}
        else:
            glance["places"] = self.places_column(numbered)
        return glance

    @admin.display(description=_("headcount"))
    def headcount_display(self, obj):
        if obj is None or obj.pk is None:
            return "–"
        adults, children = obj.headcount()
        return _("%(adults)d adults + %(children)d children = %(total)d") % {
            "adults": adults, "children": children, "total": adults + children,
        }

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Categories as a group of checkboxes, with a link to their list for those who may see it."""
        if db_field.name != "categories":
            return super().formfield_for_dbfield(db_field, request, **kwargs)
        from django.urls import reverse

        kwargs["widget"] = CategoryBoxes
        user = request.user
        if user.has_perm("signups.view_category") or user.has_perm("signups.change_category"):
            # A new tab, so what was typed here stays (Ruling 292).
            kwargs["help_text"] = format_html(
                '<a href="{}" target="_blank" rel="noopener">{}</a>',
                reverse("admin:signups_category_changelist"), _("Edit categories (opens in a new tab)"),
            )
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        # Django's "+" opens a window whose new category never becomes a box here.
        field.widget.can_add_related = False
        # A group, named by its label (Ruling 300). As a group the boxes get no
        # aria-describedby each: it would name the help's id, which the admin leaves out.
        field.widget.use_fieldset = True
        field.bound_field_class = LabelWithId
        return field

    def _copy_source(self, request) -> Session | None:
        """The session to copy into the add form (`?copy_from=<pk>`), or None (Ruling 172).

        Only on the add page, and only for those who may see sessions (the add view
        itself refuses those who may not add). A bad, unknown or forbidden value opens
        the empty form, without an error. The form, the fieldsets, the page and the save
        all ask, so the answer, a miss too, is kept for the request."""
        source = getattr(request, "_copy_source", _NOT_LOOKED_UP)
        if source is _NOT_LOOKED_UP:
            source = None
            value = request.GET.get("copy_from", "")
            add_page = f"{self.opts.app_label}_{self.opts.model_name}_add"
            if (
                getattr(request.resolver_match, "url_name", None) == add_page
                and re.fullmatch(r"[0-9]{1,18}", value)
                and self.has_view_permission(request)
            ):
                source = Session.objects.filter(pk=int(value)).first()
            request._copy_source = source
        return source

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial.pop("copy_from", None)
        source = self._copy_source(request)
        if source is None:
            return initial
        return {**_copied_values(source), **initial}  # a value given in the address still wins

    def get_form(self, request, obj=None, change=False, **kwargs):
        form = super().get_form(request, obj, change=change, **kwargs)
        form.copy_source = self._copy_source(request) if obj is None else None
        form.can_add_category = request.user.has_perm("signups.add_category")
        form.can_correct = obj is not None and self.has_change_permission(request, obj)
        return form

    def get_fieldsets(self, request, obj=None):
        # A copy's add form shows the source's picture, so it can be removed there.
        has_picture = _picture_of(obj or self._copy_source(request)) is not None
        editing = obj is None or self.has_change_permission(request, obj)
        if not editing:
            # Viewing only: the picture as members see it, not a form's empty fields.
            picture = ["picture_previews"] if has_picture else []
        else:
            picture = ["picture_upload", "picture_description", "picture_focus"]
            if has_picture:
                picture = ["picture_previews", *picture, "remove_picture"]
        fieldsets = [(name, {"fields": list(fields)}) for name, fields in self.session_fieldsets]
        when = next(options for _name, options in fieldsets if "starts_at" in options["fields"])
        when["description"] = _when_description()  # for editors and viewers
        if editing and request.user.has_perm("signups.add_category"):
            what = fieldsets[0][1]["fields"]
            what.insert(what.index("categories") + 1, "new_category")  # under the boxes
        if picture:
            fieldsets.append((_("Picture"), {"fields": picture}))
        return fieldsets

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        # Django opens the save transaction inside this view, and SQLite takes its
        # write lock as the transaction begins. Pillow needs up to a few seconds for a
        # big picture, so it works here, before that: members signing up meanwhile
        # are not kept waiting. The form picks the result up from the file.
        upload = request.FILES.get("picture_upload") if request.method == "POST" else None
        allowed = (
            self.has_add_permission(request) if object_id is None
            else self.has_change_permission(request)
        )
        if upload is not None and allowed:
            upload.processed = pictures.process_upload(upload)
        return super().changeform_view(request, object_id, form_url, extra_context)

    @admin.display(description=_("Preview"))
    def picture_previews(self, obj):
        """The picture as members see it, from the small file; never reads the bytes.

        On a copy's add form, the source's picture: the new session has none yet."""
        if obj is not None and obj.pk is None:
            public_id, picture = getattr(obj, "_copy_picture", (None, None))
        else:
            public_id, picture = getattr(obj, "public_id", None), _picture_of(obj)
        if picture is None:
            return ""
        url = pictures.picture_url(public_id, "small", picture.updated_at)
        return format_html(
            '<div class="picture-previews">{}</div>',
            format_html_join(
                "",
                '<figure><div class="picture-frame picture-frame-{}">'
                '<img src="{}" alt="" width="{}" height="{}" style="object-position: {}"></div>'
                "<figcaption>{}</figcaption></figure>",
                (
                    (name, url, picture.small_width, picture.small_height, picture.object_position, caption)
                    for name, caption in FRAMES
                ),
            ),
        )

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        if obj is not None and obj.pk is not None:
            # After a failed save, obj holds the typed values; share only what members will see.
            saved = Session.objects.get(pk=obj.pk) if request.method == "POST" else obj
            from signups.notes import notes_context

            context.update(notes_context(request, saved))
            if change:
                context["glance"] = self._glance(saved)  # the card above the form (Ruling 931)
            context["share_cancelled"] = saved.is_cancelled
            # The red «Call off session …» at the top (Rulings 660, 701, 702).
            from signups.calling_off import can_call_off

            context["can_call_off"] = (
                change and self.has_change_permission(request, saved) and can_call_off(saved)
            )
            form = context["adminform"].form
            if change and "just_a_correction" in form.fields and not saved.is_cancelled:
                families = list(services.attending(saved))
                if families:  # someone to tell (Ruling 665)
                    context["change_note"] = _change_note(form, saved, families)
            if not saved.is_cancelled:
                from signups.share_picture import share_picture_name

                text = share_text(saved)
                context["share_link"] = session_url(saved)
                context["share_text"] = text
                context["share_whatsapp"] = whatsapp_url(text)
                context["share_title"] = saved.title
                context["share_picture_name"] = share_picture_name(saved)
        copy_source = self._copy_source(request) if add else None
        # The end follows the start and the durations set it, wherever the end can be edited (Ruling 951).
        context["quick_dates"] = "ends_at" in context["adminform"].form.fields
        context["has_picture"] = _picture_of(obj or copy_source) is not None
        if copy_source is not None:
            context["copy_source"] = copy_source
            context["copy_date"] = _day_and_date(copy_source.starts_at)
            context["copy_has_picture"] = context["has_picture"]
            dates = _copy_dates(copy_source)
            if dates.taken is not None:
                # Why the proposal is not the next week (Ruling 235).
                context["copy_taken"] = _day_and_date(dates.taken)
                context["copy_proposed"] = _day_and_date(dates.starts_at)
        return super().render_change_form(request, context, add, change, form_url, obj)

    def get_urls(self):
        from django.urls import path

        from signups.attendance import attendance_view
        from signups.notes import note_view
        from signups.penalties import penalties_view
        from signups.poster import poster_view, qr_view
        from signups.programme import programme_view
        from signups.share_picture import share_picture_view
        from signups.year import year_view

        return [
            path(
                "first-steps/hide/",
                self.admin_site.admin_view(require_POST(self.hide_first_steps_view)),
                name="signups_first_steps_hide",
            ),
            path(
                "remove-examples/",
                self.admin_site.admin_view(self.remove_examples_view),
                name="signups_session_remove_examples",
            ),
            path("penalties/", self.admin_site.admin_view(penalties_view), name="signups_penalties"),
            path(
                "year/",
                self.admin_site.admin_view(require_safe(year_view)),
                name="signups_session_year",
            ),
            path(
                "programme/",
                self.admin_site.admin_view(require_safe(programme_view)),
                name="signups_session_programme",
            ),
            path(
                "<int:pk>/attendance/",
                self.admin_site.admin_view(require_http_methods(["GET", "HEAD", "POST"])(attendance_view)),
                name="signups_session_attendance",
            ),
            path(
                "<int:pk>/poster/",
                self.admin_site.admin_view(poster_view),
                name="signups_session_poster",
            ),
            path("<int:pk>/qr.png", self.admin_site.admin_view(qr_view), name="signups_session_qr"),
            path(
                "<int:pk>/share.png",
                self.admin_site.admin_view(share_picture_view),
                name="signups_session_share_picture",
            ),
            path("<int:pk>/note/", self.admin_site.admin_view(note_view), name="signups_session_note"),
            path(
                "<int:pk>/cancel/",
                self.admin_site.admin_view(require_http_methods(["GET", "HEAD", "POST"])(self.cancel_view)),
                name="signups_session_cancel",
            ),
            path(
                "<int:pk>/repeat/",
                self.admin_site.admin_view(require_http_methods(["GET", "HEAD", "POST"])(self.repeat_view)),
                name="signups_session_repeat",
            ),
        ] + super().get_urls()

    def cancel_view(self, request, pk):
        """Ask, then call one session off (Rulings 659, 701): only with the change permission."""
        from signups.calling_off import call_off_one

        if not self.has_change_permission(request):
            raise PermissionDenied
        return call_off_one(request, get_object_or_404(Session, pk=pk))

    def repeat_view(self, request, pk):
        """Repeat one session every one, two or four weeks (Rulings 1101, 1115): only for
        those who may add sessions and see this one, as Copy (Ruling 172)."""
        from signups.repeating import repeat

        if not (self.has_add_permission(request) and self.has_view_permission(request)):
            raise PermissionDenied
        return repeat(request, get_object_or_404(Session, pk=pk))

    def hide_first_steps_view(self, request):
        request.session["first_steps_hidden"] = True
        messages.info(request, _("The first steps are hidden until you next sign in."))
        return redirect("admin:index")

    def remove_examples_view(self, request):
        """Confirm, then delete the example sessions with their sign-ups (and the sample cover).

        The per-session guard against deleting sessions with sign-ups protects real data;
        examples are not real, so the model-level permission decides here."""
        from django.template.response import TemplateResponse

        from signups import demo
        from theming.models import Appearance

        if not self.has_delete_permission(request):
            raise PermissionDenied
        examples = Session.objects.filter(is_example=True)
        if not examples.exists():
            messages.info(request, _("There are no example sessions."))
            return redirect("admin:index")
        with_cover = request.user.has_perm("theming.change_appearance")
        with_categories = request.user.has_perm("signups.delete_category")  # Ruling 299
        if request.method == "POST":
            count, _cover = demo.remove_all_examples(cover=with_cover, categories=with_categories)
            messages.success(
                request,
                ngettext(
                    "Removed %(n)d example session.", "Removed %(n)d example sessions.", count
                ) % {"n": count},
            )
            return redirect("admin:index")
        signups = Signup.objects.filter(session__is_example=True)
        context = {
            **self.admin_site.each_context(request),
            "opts": self.opts,
            "title": _("Remove examples"),
            "titles": list(examples.order_by("starts_at", "pk").values_list("title", flat=True)),
            "sessions": examples.count(),
            "signups": signups.count(),
            "with_email": signups.exclude(email="").exclude(_RESERVED_EXAMPLE_ADDRESS).exists(),
            "with_cover": with_cover and Appearance.load().cover_is_sample,
            # Example categories that only example sessions use, if any.
            "with_categories": with_categories and Category.objects.filter(is_example=True)
            .exclude(sessions__is_example=False).exists(),
        }
        return TemplateResponse(
            request, "admin/signups/session/remove_examples.html", context
        )

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)  # sessions with sign-ups are cancelled, not deleted
        return actions

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.signups.exists():
            return False
        return super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        if change:
            obj.save(update_fields=_fields_but_called_off())  # never undoes a call-off (Ruling 880)
        else:
            super().save_model(request, obj, form, change)
        _save_picture_changes(obj, form, source=None if change else self._copy_source(request))
        if getattr(form, "map_link_dropped", False):
            messages.warning(request, _(
                "The place changed, so the map link to the old meeting point was removed. "
                "Add a link to the new one if you like."
            ))

    def response_add(self, request, obj, post_url_continue=None):
        response = super().response_add(request, obj, post_url_continue)
        # Django carries the add page's query on to "Save and add another" and "Save and
        # continue editing": the next form is not another copy (§8.1).
        if "copy_from" in request.GET and response.has_header("Location"):
            parts = urlsplit(response["Location"])
            query = parse_qsl(parts.query, keep_blank_values=True)
            query = urlencode([(key, value) for key, value in query if key != "copy_from"])
            response["Location"] = parts._replace(query=query).geturl()
        return response

    def save_formset(self, request, form, formset, change):
        for signup in formset.save(commit=False):
            is_new = signup.pk is None
            _prepare_for_save(signup, is_new=is_new)
            if is_new:
                signup.save()
            else:
                signup.save(update_fields=_fields_but_reminded(answer="answer" in formset.form.base_fields))
        for removed in formset.deleted_objects:
            removed.delete()
        formset.save_m2m()

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        if change:
            # Called off since the page read it? Then nobody hears of a change (Ruling 880).
            form.instance.refresh_from_db(fields=["cancelled_at", "cancel_reason"])
        changed = {"starts_at", "place"} & set(form.changed_data)
        if change and {"starts_at", "cutoff_hours"} & set(form.changed_data):
            session = form.instance
            if timezone.now() < reminder_opens_at(session):
                # The reminder follows the new time.
                session.signups.filter(status=Signup.Status.CONFIRMED).update(reminded_at=None)
        if change and changed and not form.instance.is_cancelled:
            # Read once: the report counts from the families emailed (Ruling 703). Only a
            # correction tells nobody and keeps the late marks (Ruling 666). Django adds
            # its own message after this, so the report waits for response_change (Ruling 712).
            families = list(services.attending(form.instance))
            correction = bool(form.cleaned_data.get("just_a_correction"))
            failed = 0 if correction else services.session_changed(form.instance)
            request._session_change = SessionChange(families, failed, correction)
        # Every save can free places: a higher maximum, a deregistered or deleted sign-up.
        moved = services.move_up(form.instance)
        _report_moved_up(request, moved)
        failed_moving_up = services.send_moved_up(moved)
        outcome = getattr(request, "_session_change", None)
        if outcome is not None:
            outcome.failed_moving_up = failed_moving_up  # one warning, after Django's message
        else:
            _warn_failed(request, failed_moving_up)
        _warn_too_big_to_move_up(request, form.instance)

    def response_change(self, request, obj):
        response = super().response_change(request, obj)
        outcome = getattr(request, "_session_change", None)
        if outcome is not None:
            outcome.report(request)
        return response

    @admin.action(description=_("Cancel selected sessions"), permissions=["change"])
    def cancel_sessions(self, request, queryset):
        """Ask first, on the cancel page for several sessions; call off on its «Yes» (Ruling 664)."""
        from signups.calling_off import call_off_several

        return call_off_several(request, queryset)


@admin.register(Signup)
class SignupAdmin(ConfirmedByDefaultMixin, AnswerBoxMixin, admin.ModelAdmin):
    form = SignupAdminForm
    # Four cells; the status is always on screen (Rulings 746, 766). The flags are
    # badges in the status cell and keep their filters.
    list_display = ["family_column", "session_column", "people_column", "status_column"]
    list_display_links = ["family_column"]
    list_select_related = ["session"]
    list_filter = ["status", "late_cancel", "no_show", "manual", "session"]
    search_fields = ["name", "email"]
    fields = [
        "session", "name", "email", "adults", "children", "status", "waiting_since",
        "reminded_at", "late_cancel", "no_show", "arrived_at", "answer",
    ]
    readonly_fields = ["waiting_since", "reminded_at", "arrived_at"]
    actions = ["mark_no_show", "clear_no_show"]

    # Sorted by status, what needs the organiser comes first (Ruling 776).
    STATUS_RANK = [Signup.Status.PENDING, Signup.Status.CONFIRMED, Signup.Status.WAITING, Signup.Status.CANCELLED]

    def get_fields(self, request, obj=None):
        """The answer only on a sign-up's own page, while its session asks or it holds one,
        and never once the session's answers have expired (Rulings 1627, 1650a, 1663)."""
        fields = super().get_fields(request, obj)
        session = obj.session if obj is not None else None
        if session is None or session.answers_expired() or not (session.question or obj.answer):
            fields = [name for name in fields if name != "answer"]
        return fields

    def lookup_allowed(self, lookup, value, request=None):
        """Never a filter on the answer, such as ``?answer__icontains=``: the list's search
        looks in the name and the email only, and a health word stays out of addresses and
        logs (Rulings 1650n, 1662). Refused, the list answers 400."""
        if lookup.split(LOOKUP_SEP, 1)[0] == "answer":
            return False
        return super().lookup_allowed(lookup, value, request)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        changelist = f"{self.opts.app_label}_{self.opts.model_name}_changelist"
        if getattr(request.resolver_match, "url_name", None) == changelist:
            queryset = queryset.annotate(status_rank=Case(
                *(When(status=status, then=Value(rank)) for rank, status in enumerate(self.STATUS_RANK)),
                default=Value(len(self.STATUS_RANK)), output_field=IntegerField(),
            ))
        return queryset

    @admin.display(description=_("Family"), ordering="name")
    def family_column(self, obj):
        """The name and the address under it, all of it the row's one link (Ruling 766)."""
        if obj.email:
            # A narrow cell breaks the address after its «@», not inside a word (Ruling 893).
            local, at, domain = obj.email.rpartition("@")
            address = format_html("{}@<wbr>{}", local, domain) if at else obj.email
            return format_html('{} <span class="gl-sub">{}</span>', obj.name, address)
        return format_html('{} <span class="gl-sub"><i>{}</i></span>', obj.name, _("no email address"))

    @admin.display(description=capfirst(Session._meta.verbose_name), ordering="session__starts_at")
    def session_column(self, obj):
        """The session's title, plain text, and its day, date and start (Ruling 772)."""
        session = obj.session
        start = timezone.localtime(session.starts_at)
        return format_html("{}{}", session.title, _sub_lines([f"{_day_and_date(start)}, {start:%H:%M}"]))

    @admin.display(description=_("People"))
    def people_column(self, obj):
        return people_words(obj.adults, obj.children)

    @admin.display(description=Signup._meta.get_field("status").verbose_name, ordering="status_rank")
    def status_column(self, obj):
        """The status's word with its dot, then a badge for each mark set (Rulings 746, 747, 777)."""
        flags = [
            (obj.arrived_at is not None, pgettext_lazy("attendance button", "Here")),
            (obj.late_cancel, Signup._meta.get_field("late_cancel").verbose_name),
            (obj.no_show, Signup._meta.get_field("no_show").verbose_name),
            (obj.manual, _("entered by hand")),  # the field's own name is too long here
        ]
        return format_html(
            '<span class="gl-badge"><span class="gl-dot s-{}" aria-hidden="true"></span>{}</span>{}',
            obj.status, obj.get_status_display(), _badges(word for is_set, word in flags if is_set),
        )

    def save_model(self, request, obj, form, change):
        old_session_id = (
            Signup.objects.filter(pk=obj.pk).values_list("session_id", flat=True).first()
            if change else None
        )
        if old_session_id not in (None, obj.session_id) and obj.status == Signup.Status.WAITING:
            obj.waiting_since = timezone.now()  # another session's list: joins it at the end
        moved_session = old_session_id not in (None, obj.session_id)
        answer_dropped = False
        if moved_session:
            obj.reminded_at = None  # the new session's window decides (shown on the page)
            obj.arrived_at = None  # the tick was for the old session's door (Ruling 700a)
            answer_dropped = _drop_answer_on_move(request, obj, old_session_id)
        _prepare_for_save(obj, is_new=not change)
        if change:
            # Never writes either back, nor an answer the page had no box for (Ruling 1650b),
            # unless the move dropped it (Ruling 1664).
            obj.save(update_fields=_fields_but_reminded(answer="answer" in form.fields or answer_dropped))
            if moved_session:
                Signup.objects.filter(pk=obj.pk).update(reminded_at=None, arrived_at=None)
        else:
            obj.save()
        # A family put on the waiting list by hand while places are free moves
        # straight up again: nobody waits for a place that is free.
        moved = _move_up_sessions([obj.session_id, old_session_id] if old_session_id else [obj.session_id])
        _report_moved_up(request, moved)
        _warn_failed(request, services.send_moved_up(moved))

    def delete_model(self, request, obj):
        session_id = obj.session_id
        with transaction.atomic():
            super().delete_model(request, obj)
            moved = _move_up_sessions([session_id])
        _report_moved_up(request, moved)
        _warn_failed(request, services.send_moved_up(moved))

    def delete_queryset(self, request, queryset):
        with transaction.atomic():
            session_ids = list(queryset.values_list("session_id", flat=True))
            super().delete_queryset(request, queryset)
            moved = _move_up_sessions(session_ids)
        _report_moved_up(request, moved)
        _warn_failed(request, services.send_moved_up(moved))

    # Changing a sign-up: the change permission, not only the view one (Ruling 892).
    @admin.action(description=_("Mark as no-show"), permissions=["change"])
    def mark_no_show(self, request, queryset):
        queryset.update(no_show=True)

    @admin.action(description=_("Clear no-show"), permissions=["change"])
    def clear_no_show(self, request, queryset):
        queryset.update(no_show=False)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """The club's categories: the name, colour and sign on its own page, the order right in the list."""

    list_display = ["name", "sign_column", "colour_column", "order", "coming_sessions"]
    list_editable = ["order"]
    fields = ["name", "order", "colour", "sign"]
    radio_fields = {"colour": admin.HORIZONTAL, "sign": admin.HORIZONTAL}
    radio_widgets = {"colour": ColourRadios, "sign": SignRadios}

    class Media:
        css = {"all": ["signups/signs.css"]}  # for the list's signs (Ruling 2026)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        widget = self.radio_widgets.get(db_field.name)
        if widget is None:
            return super().formfield_for_choice_field(db_field, request, **kwargs)
        kwargs["widget"] = widget(attrs={"class": "radiolist inline"})  # radio_fields' class
        field = super().formfield_for_choice_field(db_field, request, **kwargs)
        field.bound_field_class = LabelWithId
        return field

    def get_object(self, request, object_id, from_field=None):
        category = super().get_object(request, object_id, from_field)
        if category is not None and category.colour not in COLOUR_HEX:
            # A colour this version does not know (a later version's, say) shows no dot; the
            # form shows it as «No colour», so a save never stops on it (Ruling 526).
            category.colour = ""
        if category is not None and not category.sign_key:
            category.sign = ""  # the same for a sign (Rulings 2001, 2026)
        return category

    def get_queryset(self, request):
        # Coming as the home page counts them: not over yet, not cancelled.
        coming = Q(sessions__ends_at__gte=timezone.now(), sessions__cancelled_at__isnull=True)
        return super().get_queryset(request).annotate(
            coming=Count("sessions", filter=coming, distinct=True)
        )

    @admin.display(description=_("Coming sessions"), ordering="coming")
    def coming_sessions(self, obj):
        return obj.coming

    @admin.display(description=Category._meta.get_field("colour").verbose_name)
    def colour_column(self, obj):
        """The dot and the colour's name, as the form shows them; nothing for none."""
        if not obj.colour_hex:
            return self.get_empty_value_display()
        return format_html('<span class="nowrap">{}{}</span>', colour_dot(obj.colour_hex), obj.get_colour_display())

    @admin.display(description=Category._meta.get_field("sign").verbose_name)
    def sign_column(self, obj):
        """The bare sign and its name on one line, as the form shows them; nothing for none."""
        if not obj.sign_key:
            return self.get_empty_value_display()
        return format_html('<span class="nowrap">{}{}</span>', sign_svg(obj.sign_key), obj.get_sign_display())

    def get_deleted_objects(self, objs, request):
        """Django's list without the rows that tie a category to its sessions ("Session-category
        relationship: Session_categories object (7)"); a line says the sessions stay (Ruling 293)."""
        deleted, counts, perms_needed, protected = super().get_deleted_objects(objs, request)
        links = Session.categories.through
        rows = list(links.objects.filter(category__in=objs).values_list("pk", "category_id"))
        hidden = {f"{capfirst(links._meta.verbose_name)}: {links(pk=pk)}" for pk, _category in rows}
        sessions = Counter(category for _pk, category in rows)
        # Django lists each category, then a list of what goes with it if anything does.
        entries = []
        for item in deleted:
            if isinstance(item, list):
                entries[-1][1].extend(x for x in item if isinstance(x, list) or x not in hidden)
            else:
                entries.append((item, []))
        for (_text, below), category in zip(entries, objs):
            if n := sessions[category.pk]:
                below.insert(0, ngettext(
                    "It is removed from %(n)s session; the session stays.",
                    "It is removed from %(n)s sessions; the sessions stay.",
                    n,
                ) % {"n": n})
        deleted = [part for text, below in entries for part in ([text, below] if below else [text])]
        plural = str(links._meta.verbose_name_plural)
        counts = {name: count for name, count in counts.items() if str(name) != plural}
        return deleted, counts, perms_needed, protected
