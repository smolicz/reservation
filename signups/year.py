"""Organiser view: the club's year in numbers, for the annual report at the general meeting."""
import csv
from dataclasses import dataclass
from datetime import date, datetime

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db.models import Case, CharField, Count, Q, Sum, Value, When
from django.db.models.functions import Coalesce, Concat, ExtractYear, Lower, Trim
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext as _

from signups.models import Session, Signup
from signups.penalties import _safe_cell
from signups.poster import may_see_sessions
from theming.palette import BLACK, UI_MIN, WHITE, contrast, lift_until, mix, step_until
from theming.theme import ADMIN_DARK_BACKGROUNDS, ADMIN_LIGHT_BACKGROUNDS, own_theme

BEST = 5
CSV_HEADER = ["date", "title", "place", "families", "adults", "children", "no_shows", "maximum"]
# The chart's card (--body-bg) and track (--darkened-bg) in Django's light and dark admin.
LIGHT_CHART_BACKGROUNDS = ADMIN_LIGHT_BACKGROUNDS[:2]
DARK_CHART_BACKGROUNDS = ADMIN_DARK_BACKGROUNDS[:2]
_STEPS = 50  # 2 % steps


def party(prefix: str = ""):
    """One key per family: the address, or for a sign-up without one (entered by an
    organiser) the name. Lower() on the address too: .update() skips save(). The
    prefixes keep a name from matching an address."""
    email, name = f"{prefix}email", f"{prefix}name"
    return Case(
        When(**{email: ""}, then=Concat(Value("n:"), Lower(Trim(name)))),
        default=Concat(Value("e:"), Lower(email), output_field=CharField()),
        output_field=CharField(),
    )


def available_years() -> list[int]:
    """The years with at least one real session, newest first (in the club's time zone)."""
    tz = timezone.get_current_timezone()
    return list(
        Session.objects.filter(is_example=False)
        .annotate(y=ExtractYear("starts_at", tzinfo=tz))
        .values_list("y", flat=True)
        .distinct()
        .order_by("-y")  # replaces Meta.ordering, which would break DISTINCT
    )


def chosen_year(value: str | None, years: list[int], today: date) -> int:
    """A year that has sessions, else the default: this year, or in January the year
    just ended if it had sessions (the general meeting reports on that one)."""
    by_text = {str(y): y for y in years}
    if value in by_text:
        return by_text[value]
    if today.month == 1 and today.year - 1 in years:
        return today.year - 1
    return today.year


def bar_widths(adults: int, children: int, largest: int) -> tuple[int, int]:
    """Whole-percent widths (adults, children) of a month's bar; the largest month is 100.

    Integers: a localised 12.5 would print as 12,5, which is not CSS. A part that is
    there is at least 1 wide."""
    if not largest or not adults + children:
        return 0, 0
    total = round((adults + children) / largest * 100)
    if adults and children:
        total = max(total, 2)
        a = min(max(round(adults / largest * 100), 1), total - 1)
        return a, total - a
    total = max(total, 1)
    return (total, 0) if adults else (0, total)


@dataclass
class Month:
    first: date
    held: int = 0
    adults: int = 0
    children: int = 0
    width_adults: int = 0
    width_children: int = 0

    @property
    def people(self) -> int:
        return self.adults + self.children


@dataclass
class YearData:
    year: int
    sessions: list  # the held sessions, by start, with their annotated numbers
    families: int
    months: list
    best: list
    cancelled: int
    planned: int
    share: int | None  # whole percent of places taken, over sessions with a maximum (at most 100)

    @property
    def held(self) -> int:
        return len(self.sessions)

    @property
    def adults(self) -> int:
        return sum(s.adults for s in self.sessions)

    @property
    def children(self) -> int:
        return sum(s.children for s in self.sessions)

    @property
    def people(self) -> int:
        return self.adults + self.children

    @property
    def no_shows(self) -> int:
        return sum(s.no_shows for s in self.sessions)

    @property
    def late(self) -> int:
        return sum(s.late for s in self.sessions)


def year_data(year: int) -> YearData:
    """The figures for one year in three queries, however many sign-ups there are.

    Held: not cancelled, not an example, starting in the year and ended by now.
    People: adults and children of confirmed sign-ups that did turn up."""
    tz = timezone.get_current_timezone()
    now = timezone.now()
    start = timezone.make_aware(datetime(year, 1, 1), tz)
    end = timezone.make_aware(datetime(year + 1, 1, 1), tz)
    held = Q(
        cancelled_at__isnull=True, is_example=False,
        starts_at__gte=start, starts_at__lt=end, ends_at__lte=now,
    )
    confirmed, cancelled = Signup.Status.CONFIRMED, Signup.Status.CANCELLED
    came = Q(signups__status=confirmed, signups__no_show=False)
    # One join, so the sums are not multiplied by another relation's rows.
    sessions = list(
        Session.objects.filter(held)
        .annotate(
            adults=Coalesce(Sum("signups__adults", filter=came), 0),
            children=Coalesce(Sum("signups__children", filter=came), 0),
            families=Count(party("signups__"), distinct=True, filter=came),
            no_shows=Count("signups", filter=Q(signups__status=confirmed, signups__no_show=True)),
            late=Count("signups", filter=Q(signups__status=cancelled, signups__late_cancel=True)),
        )
        .only("title", "place", "starts_at", "max_people")
        .order_by("starts_at", "pk")
    )
    # A family that came several times counts once: not the sum of the sessions' families.
    families = (
        Signup.objects.filter(
            session__in=Session.objects.filter(held).values("pk"),
            status=confirmed, no_show=False,
        )
        .annotate(party=party())
        .aggregate(n=Count("party", distinct=True))["n"]
    )
    totals = Session.objects.filter(is_example=False, starts_at__gte=start, starts_at__lt=end).aggregate(
        cancelled=Count("pk", filter=Q(cancelled_at__isnull=False)),
        planned=Count("pk", filter=Q(cancelled_at__isnull=True, ends_at__gt=now)),
    )

    months = [Month(date(year, m, 1)) for m in range(1, 13)]
    for session in sessions:
        session.people = session.adults + session.children
        month = months[timezone.localtime(session.starts_at).month - 1]
        month.held += 1
        month.adults += session.adults
        month.children += session.children
    largest = max(m.people for m in months)
    for month in months:
        month.width_adults, month.width_children = bar_widths(month.adults, month.children, largest)

    best = sorted((s for s in sessions if s.people), key=lambda s: (-s.people, s.starts_at))[:BEST]
    limited = [s for s in sessions if s.max_people]
    share = None
    if limited:
        # A session with more people than places (a lowered maximum, a sign-up confirmed
        # by hand) counts as full, so the share never passes 100 %.
        taken = sum(min(s.people, s.max_people) for s in limited)
        share = round(taken / sum(s.max_people for s in limited) * 100)
    return YearData(
        year=year, sessions=sessions, families=families, months=months, best=best,
        cancelled=totals["cancelled"], planned=totals["planned"], share=share,
    )


@dataclass(frozen=True)
class ChartColours:
    light_children: str
    light_adults: str
    dark_children: str
    dark_adults: str


def _furthest(colour: str, towards: str, backgrounds) -> str:
    """The last of ``colour`` nudged towards ``towards`` in 2 % steps that still has
    3:1 on every background (``colour`` itself if the first step fails)."""
    found = colour
    for k in range(1, _STEPS + 1):
        candidate = mix(towards, colour, 0.02 * k)
        if not all(contrast(candidate, bg) >= UI_MIN for bg in backgrounds):
            break
        found = candidate
    return found


def chart_colours(theme) -> ChartColours:
    """Two tones of the club colour for the bars, children darker, in each admin mode.

    Not the admin's --primary: in dark mode Django's own dark blue stays, at 2:1 on
    the page. Each tone has at least 3:1 on the card and on the track. The dark adults' tone is
    lifted in the club's hue and chroma, as the dark link is (Rulings 4701, 4761f)."""
    light_children = step_until(theme.light.accent, BLACK, LIGHT_CHART_BACKGROUNDS, 7.0)
    dark_adults = lift_until(theme.dark.accent, DARK_CHART_BACKGROUNDS, 7.0)
    return ChartColours(
        light_children=light_children,
        light_adults=_furthest(light_children, WHITE, LIGHT_CHART_BACKGROUNDS),
        dark_children=_furthest(dark_adults, BLACK, DARK_CHART_BACKGROUNDS),
        dark_adults=dark_adults,
    )


def _csv(data: YearData) -> HttpResponse:
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="year-in-numbers-{data.year}.csv"'
    response.write("﻿")  # lets Excel recognise UTF-8
    writer = csv.writer(response, delimiter=";")  # what Excel expects in Switzerland
    writer.writerow(CSV_HEADER)
    for s in data.sessions:
        writer.writerow([
            timezone.localtime(s.starts_at).strftime("%Y-%m-%d %H:%M"),
            _safe_cell(s.title),
            _safe_cell(s.place),
            s.families,
            s.adults,
            s.children,
            s.no_shows,
            "" if s.max_people is None else s.max_people,
        ])
    return response


def year_view(request):
    if not may_see_sessions(request.user):
        raise PermissionDenied
    years = available_years()
    year = chosen_year(request.GET.get("year"), years, timezone.localdate())
    data = year_data(year)
    if request.GET.get("format") == "csv":
        return _csv(data)
    context = {
        **admin.site.each_context(request),
        "title": f"{_('Year in numbers')} {year}",
        "opts": Session._meta,
        "year": year,
        "years": years,
        # The shown year is always in the list, even before its first session.
        "year_options": sorted({*years, year}, reverse=True),
        "data": data,
        "colours": chart_colours(own_theme()),  # the organiser's page: the club's own (Ruling 833)
    }
    return render(request, "admin/signups/year.html", context)
