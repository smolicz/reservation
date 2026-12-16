"""The home page's month overview (round 53, Rulings 901, 902, 912, 914, 918, 919, 922, 1464).

Built in Python from the rows the list is made from, after the category filter and before
the spotlight is picked: it costs no query, and a day always leads to a session the page
shows, in the list or in the spotlight."""
import calendar
from dataclasses import dataclass
from datetime import date, timedelta

from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _

from signups.categories import in_shown_order

MAX_MONTHS = 3
MAX_DOTS = 3
MONDAY = date(2024, 1, 1)  # any Monday: the header's names come from Django's dates


@dataclass(frozen=True)
class Day:
    date: date
    in_month: bool  # outside the month the cell is empty
    past: bool  # before today
    today: bool
    sessions: tuple = ()  # the list's sessions that count on this day (Ruling 1464), in time order
    anchor: str = ""  # "s-<public_id>" of the first of them: a row of the list or the spotlight
    label: str = ""  # the link's hidden words: the date and every title
    dots: tuple = ()  # up to three: a category's "#RRGGBB", or None for the club colour

    @property
    def quiet(self) -> bool:
        """Drawn quieter and never linked: a day before today, which never has a session
        (Rulings 919, 1464)."""
        return self.past and not self.sessions


@dataclass(frozen=True)
class Month:
    first: date
    weeks: tuple  # rows of seven days, Monday first


@dataclass(frozen=True)
class Overview:
    months: tuple  # at most three, in order
    cut: bool  # later months with sessions were left out (Ruling 922)
    weekdays: tuple  # (short, long) names, Monday first, in the page's language


def _dot(session) -> str | None:
    """A session's dot (Ruling 914): its first coloured category in the order pages show
    them, else None for the club colour. From COLOUR_HEX, never a stored value."""
    return next((category.colour_hex for category in in_shown_order(session.categories.all())
                 if category.colour_hex), None)


def _label(day: date, sessions) -> str:
    """What a screen reader hears after the day's number (Ruling 918): «Donnerstag, 17. Dezember:
    Waldnachmittag; Laternen basteln». Titles are joined by «; », since a title can hold a comma."""
    when = f"{date_format(day, 'l')}, {date_format(day, 'MONTH_DAY_FORMAT')}"
    # Translators: a day with sessions in the home page's month overview, read by screen readers after
    # the day's number: the weekday and date, then the titles, e.g. "Thursday, December 17: Crafts; Singing".
    label = _("%(date)s: %(titles)s")
    return label % {"date": when, "titles": "; ".join(session.title for session in sessions)}


def _day(when: date, first: date, today: date, found: dict) -> Day:
    in_month = when.month == first.month
    sessions = tuple(found.get(when, ())) if in_month else ()
    if not sessions:
        return Day(when, in_month, when < today, when == today)
    return Day(when, in_month, when < today, when == today, sessions, f"s-{sessions[0].public_id}",
               _label(when, sessions), tuple(_dot(session) for session in sessions[:MAX_DOTS]))


def weekdays() -> tuple:
    return tuple((date_format(day, "D"), date_format(day, "l"))
                 for day in (MONDAY + timedelta(days=n) for n in range(7)))


def month_overview(rows, today: date) -> Overview | None:
    """The overview of ``rows`` (the shown ``(session, places_left)`` rows, before the spotlight)
    as of ``today`` (the club's local date), or None when there are none. A session counts on
    the local day it starts (Ruling 919); one under way since before today counts on today, so
    no month before today's takes a calendar, and today leads to it (Ruling 1464). The list
    keeps its row where it was."""
    found = {}
    for session, _places_left in rows:
        found.setdefault(max(timezone.localtime(session.starts_at).date(), today), []).append(session)
    if not found:
        return None
    for sessions in found.values():
        # Time order, the list's: on today, one under way comes before today's own. Stable on a tie.
        sessions.sort(key=lambda session: session.starts_at)
    firsts = sorted({day.replace(day=1) for day in found})
    weeks_of = calendar.Calendar(firstweekday=0).monthdatescalendar
    months = tuple(
        Month(first, tuple(tuple(_day(when, first, today, found) for when in week)
                           for week in weeks_of(first.year, first.month)))
        for first in firsts[:MAX_MONTHS]
    )
    return Overview(months, len(firsts) > MAX_MONTHS, weekdays())
