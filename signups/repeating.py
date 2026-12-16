"""Repeating a session: one page asks how often and until when, lists the dates with a tick
box each, and makes the ticked ones in one go (round 55, Rulings 1101-1125)."""
from django import forms
from django.contrib import admin
from django.template.response import TemplateResponse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext

from signups.copying import series_dates, until_bounds
from signups.models import Session
from signups.templatetags.daywords import time_range

EVERY = [
    (1, gettext_lazy("Every week")),
    (2, gettext_lazy("Every two weeks")),
    (4, gettext_lazy("Every four weeks")),
]


class RuleForm(forms.Form):
    """How often and until when (Ruling 1102). Valid, it holds the rule's dates."""

    every = forms.TypedChoiceField(
        label=gettext_lazy("How often"), choices=EVERY, coerce=int, initial=1, widget=forms.RadioSelect,
    )
    # The browser's own date box, as the session's own since round 49.
    until = forms.DateField(
        label=gettext_lazy("Until"), input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )

    def __init__(self, data, *, session: Session, now):
        super().__init__(data)
        self.session, self.now = session, now
        self.latest, proposed = until_bounds(session.starts_at, timezone.localdate(now))
        self.fields["until"].initial = proposed
        # The picker greys out the days after it (Ruling 1140c).
        self.fields["until"].widget.attrs["max"] = self.latest.isoformat()
        self.dates = []

    def clean_until(self):
        until = self.cleaned_data["until"]
        if until > self.latest:
            raise forms.ValidationError(_("Up to one year after the session."), code="too_late")
        return until

    def clean(self):
        data = super().clean()
        if not self.errors:
            self.dates = series_dates(
                self.session.starts_at, self.session.ends_at, data["every"], data["until"], self.now,
            )
            if not self.dates:
                self.add_error("until", forms.ValidationError(_("No date fits. Choose a later day."), code="none"))
        return data


def date_label(start, end) -> str:
    """«Mo, 11. Januar 2027, 09:00–11:00»: the admin's day and date (Ruling 1120), then the
    times as the session list joins them, so the range never breaks (Ruling 1140b)."""
    # admin.py imports this module for its views, so this comes in here.
    from signups.admin import _day_and_date

    return f"{_day_and_date(start)}, {time_range(timezone.localtime(start), end)}"


def taken_starts(session: Session, starts) -> set:
    """The starts among `starts` where the same session already is: the same title, not
    cancelled, the same moment (Rulings 235, 1105, 1116). One query."""
    return set(
        Session.objects.filter(title=session.title, cancelled_at__isnull=True, starts_at__in=list(starts))
        .values_list("starts_at", flat=True)
    )


def make_label(count: int) -> str:
    return ngettext("Make %(n)d session", "Make %(n)d sessions", count) % {"n": count}


def _page(request, session: Session, form: RuleForm, *, warning: str = ""):
    """Step 1, the rule; with a rule that holds, step 2: the dates under it (Ruling 1104)."""
    dates = []
    if form.is_bound and form.is_valid():
        taken = taken_starts(session, (start for _k, start, _end in form.dates))
        dates = [
            {"k": k, "label": date_label(start, end), "taken": start in taken}
            for k, start, end in form.dates
        ]
    free = sum(not date["taken"] for date in dates)
    context = {
        **admin.site.each_context(request),
        "opts": Session._meta,
        "title": _("Repeat “%(title)s”") % {"title": session.title},
        "subtitle": date_label(session.starts_at, session.ends_at),
        "session": session,
        "form": form,
        "dates": dates,
        "every": form.cleaned_data.get("every") if dates else None,
        "until": form.cleaned_data.get("until") if dates else None,
        # The button's words for each number of ticked dates, for its script (Ruling 1140d).
        "make_labels": [make_label(count) for count in range(free + 1)],
        "warning": warning,
    }
    return TemplateResponse(request, "admin/signups/session/repeat.html", context)


def repeat(request, session: Session):
    """The page (Rulings 1101, 1104): a GET with the rule's fields shows its dates."""
    bound = "every" in request.GET or "until" in request.GET
    form = RuleForm(request.GET if bound else None, session=session, now=timezone.now())
    return _page(request, session, form)
