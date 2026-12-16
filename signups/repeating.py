"""Repeating a session: one page asks how often and until when, lists the dates with a tick
box each, and makes the ticked ones in one go (round 55, Rulings 1101-1125)."""
from urllib.parse import urlencode

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.models import ADDITION, LogEntry
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext

from signups.copying import series_dates, until_bounds
from signups.models import Session, SessionPicture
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
        self.latest, proposed = until_bounds(session.starts_at, timezone.localdate(now), now)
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


def _page(request, session: Session, form: RuleForm, *, warning: str = "", ticked=None):
    """Step 1, the rule; with a rule that holds, step 2: the dates under it (Ruling 1104).

    Shown first, every free date is ticked. Shown again after Make, only the steps that
    were posted and are still free: the ones left unticked stay so (Ruling 1142)."""
    dates = []
    if form.is_bound and form.is_valid():
        taken = taken_starts(session, (start for _k, start, _end in form.dates))
        dates = [
            {
                "k": k, "label": date_label(start, end), "taken": start in taken,
                "ticked": start not in taken and (ticked is None or k in ticked),
            }
            for k, start, end in form.dates
        ]
    free = sum(not date["taken"] for date in dates)
    if dates and not free and not warning:
        # Nothing left to make: no Make button, and the reason where it was (Ruling 1143).
        warning = _("These dates are already there.")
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
        # The source's start as the dates were worked out from it (Ruling 1145).
        "starts": session.starts_at.isoformat(),
        "free": free,
        # The button's words for each number of ticked dates, for its script (Ruling 1140d).
        "make_labels": [make_label(count) for count in range(free + 1)],
        "warning": warning,
    }
    return TemplateResponse(request, "admin/signups/session/repeat.html", context)


def repeat(request, session: Session):
    """The page (Rulings 1101, 1104): a GET with the rule's fields shows its dates; Make
    posts them back with the ticked steps."""
    if request.method == "POST":
        return _make(request, session.pk)
    bound = "every" in request.GET or "until" in request.GET
    form = RuleForm(request.GET if bound else None, session=session, now=timezone.now())
    return _page(request, session, form)


def _make(request, pk: int):
    """Make the ticked dates in one transaction (Rulings 1107, 1112, 1116-1119).

    The rule is worked out again from the posted `every` and `until`, and each tick names
    its step: a rule that does not hold, or a step it does not give, answers 400 and no
    date is read from the post. Under the source's lock, the dates the session already
    has are left out (a second click, a reload, a colleague). Then the message and a 303
    to the sessions list, searched for the title."""
    # admin.py imports this module for its views, so these come in here.
    from signups.admin import COPIED_FIELDS, _copy_picture, _day_and_date

    with transaction.atomic():
        title = Session.objects.filter(pk=pk).values_list("title", flat=True).first()
        # Every session of the title is locked, in one order, as services._lock locks one:
        # two people repeating the original and a copy of it wait for each other (Ruling 1147).
        locked = Session.objects.select_for_update().filter(Q(pk=pk) | Q(title=title)).order_by("pk")
        if title is None or pk not in set(locked.values_list("pk", flat=True)):
            raise Http404
        source = Session.objects.get(pk=pk)
        form = RuleForm(request.POST, session=source, now=timezone.now())
        if _moved_meanwhile(request.POST.get("starts"), source):
            # The steps the page ticked were counted from another start (Ruling 1145).
            return _page(request, source, form, ticked=set(), warning=_(
                "This session was changed in the meantime. Check the dates again.",
            ))
        if not form.is_valid():
            return HttpResponseBadRequest()
        steps = {str(k): (k, start, end) for k, start, end in form.dates}
        ticked = request.POST.getlist("step")
        if any(step not in steps for step in ticked):
            return HttpResponseBadRequest()
        chosen = sorted(steps[step] for step in set(ticked))
        taken = taken_starts(source, (start for _k, start, _end in chosen))
        dates = [(start, end) for _k, start, end in chosen if start not in taken]
        sessions = []
        if dates:
            # Read once for the series: its bytes go into each new session (Ruling 1113).
            picture = SessionPicture.objects.filter(session_id=source.pk).first()
            categories = list(source.categories.values_list("pk", flat=True))
            for start, end in dates:
                values = {name: getattr(source, name) for name in COPIED_FIELDS}
                session = Session(**values, starts_at=start, ends_at=end)
                session.save()  # tidies the place; the model gives the rest its defaults (Ruling 1112)
                if categories:
                    session.categories.set(categories)
                if picture is not None:
                    _copy_picture(source, session, description=None, focus=None, picture=picture)
                sessions.append(session)
            # The history is the club's, in the installation's language (Ruling 1118).
            with translation.override(settings.LANGUAGE_CODE):
                history = _("Repeated from “%(title)s”") % {"title": source.title}
            LogEntry.objects.log_actions(request.user.pk, sessions, ADDITION, change_message=history)
    posted = {k for k, _start, _end in chosen}
    if not ticked:
        return _page(request, source, form, ticked=posted, warning=_("Tick at least one date."))
    if not sessions:
        return _page(request, source, form, ticked=posted, warning=_("These dates are already there."))
    count = len(sessions)
    messages.success(request, ngettext(
        "%(n)d session made, on %(first)s.", "%(n)d sessions made, from %(first)s to %(last)s.", count,
    ) % {"n": count, "first": _day_and_date(sessions[0].starts_at), "last": _day_and_date(sessions[-1].starts_at)})
    response = redirect(f'{reverse("admin:signups_session_changelist")}?{urlencode({"q": source.title})}')
    response.status_code = 303  # after a POST: the list is fetched with GET (Ruling 1119)
    return response


def _moved_meanwhile(posted: str | None, source: Session) -> bool:
    """Whether the start the page was shown with differs from the source's now. A post
    without one (not from the page) is not checked."""
    if posted is None:
        return False
    try:
        shown = parse_datetime(posted)
    except ValueError:
        shown = None
    return shown is None or shown != source.starts_at
