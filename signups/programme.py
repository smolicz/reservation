"""Organiser view: a printable A4 programme of the coming sessions, for the notice board."""
from datetime import date, datetime, time
from itertools import groupby

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.utils import timezone, translation

from signups.models import Session
from signups.poster import may_see_sessions
from signups.qr import QUIET_ZONE, qr_modules, qr_svg
from theming.theme import current_theme

MONTH_OPTIONS = (1, 3, 6)
DEFAULT_MONTHS = 3
# Rows per density, counted by `rows_weight`. Measured in Chrome (A4, a logo in the header,
# the foot with the QR code), every list up to these weights fits one page; a longer list
# steps down to tight rows, which take one line each, and flows onto further pages.
ROOMY_MAX = 8
COMPACT_MAX = 14
# A title wider than this many average lower-case letters takes two lines in compact rows
# (Rulings 232, 247): measured in Chrome, a compact line holds 68 to 77 "x" in bold,
# depending on the club's heading font (the titles are h3).
LONG_TITLE = 70
# Tight rows, counted by `tight_rows`, that fit one page with the foot at the bottom.
# Measured in Chrome (A4, a logo in the header): 24 rows under three month headings leave
# 5 mm, 25 put the foot alone on page 2. A longer sheet puts the QR code first (Ruling 246).
TIGHT_MAX = 28.5

# How wide a letter prints in bold, relative to an average lower-case one, rounded from
# Chrome's measurements in the club's five fonts (Ruling 247). Other letters count one.
_NARROW = frozenset(" ijlI.,:;!'|")  # about half
_SLIM = frozenset("frt1-()/")  # about two thirds
_WIDE = frozenset("mwMW")  # about one and a half


def period(today: date, months: int) -> tuple[date, date, datetime]:
    """(first day of the first month, first day of the last month, exclusive end).

    The end is local midnight on the first day of the month after the last one;
    counting in whole months needs no day arithmetic at year ends or in February."""
    n = today.year * 12 + today.month - 1 + months
    y, m = divmod(n, 12)
    last_y, last_m = divmod(n - 1, 12)
    end = timezone.make_aware(datetime.combine(date(y, m + 1, 1), time.min))
    return date(today.year, today.month, 1), date(last_y, last_m + 1, 1), end


def title_width(title: str) -> float:
    """About how wide a title prints, in average lower-case letters: capitals and wide
    letters count more, narrow ones and spaces less (Ruling 247)."""
    return sum(_letter_width(c) for c in title)


def _letter_width(c: str) -> float:
    if c in _NARROW:
        return 0.5
    if c in _SLIM:
        return 0.7
    if c in _WIDE:
        return 1.6
    return 1.3 if c.isupper() else 1


def rows_weight(groups) -> float:
    """How much of the page the list takes, in one-line rows (Ruling 232).

    A title wider than LONG_TITLE takes a second line, and each month heading after
    the first takes about half a row, so both count half a row more."""
    sessions = [session for _month, rows in groups for session in rows]
    long_titles = sum(title_width(session.title) > LONG_TITLE for session in sessions)
    return len(sessions) + long_titles / 2 + max(len(groups) - 1, 0) / 2


def tight_rows(groups) -> float:
    """How much of the page a tight list takes, in tight rows: each row one line whatever
    its title, each month heading about one and a half."""
    return sum(len(rows) for _month, rows in groups) + 1.5 * len(groups)


def density(rows: float) -> str:
    """A class on the sheet: smaller type and padding as the list grows."""
    if rows <= ROOMY_MAX:
        return "roomy"
    if rows <= COMPACT_MAX:
        return "compact"
    return "tight"


def _month(session: Session, first: date) -> tuple[int, int]:
    """The month a session is listed under: its start's, or the period's first one."""
    local = timezone.localtime(session.starts_at)
    return max((local.year, local.month), (first.year, first.month))


def programme_view(request):
    if not may_see_sessions(request.user):
        raise PermissionDenied
    months = {"1": 1, "3": 3, "6": 6}.get(request.GET.get("months"), DEFAULT_MONTHS)
    first, last, end = period(timezone.localdate(), months)
    # As the home page and "Coming up": running now is in, ended earlier today is out.
    sessions = list(
        Session.objects.filter(
            cancelled_at__isnull=True, ends_at__gte=timezone.now(), starts_at__lt=end,
        )
        .only("title", "place", "starts_at", "ends_at", "fee_text", "is_example")
        .order_by("starts_at", "pk")
    )
    for session in sessions:
        session.ends_another_day = (
            timezone.localdate(session.ends_at) != timezone.localdate(session.starts_at)
        )
        # Still running since an earlier month: listed under the first month, its badge
        # with day and month so it does not read as a day of that month (Ruling 231).
        session.since_earlier_month = timezone.localdate(session.starts_at) < first
    groups = [
        (date(y, m, 1), list(rows))
        for (y, m), rows in groupby(sessions, key=lambda session: _month(session, first))
    ]
    sheet_density = density(rows_weight(groups))
    home = settings.SITE_URL + "/"
    modules = qr_modules(home)
    theme = current_theme()
    context = {
        "theme": theme,
        # Overrides the context processor's light-and-dark CSS: paper is light.
        "theme_css": theme.css_for_mode("light"),
        "groups": groups,
        "density": sheet_density,
        # Ruling 246: rows that do not fit one page even in tight rows continue on page 2,
        # so the QR code goes first; at the bottom it would be left alone on the last page.
        "qr_first": sheet_density == "tight" and tight_rows(groups) > TIGHT_MAX,
        "months": months,
        "month_options": MONTH_OPTIONS,
        "period_start": first,
        "period_end": last,
        "qr": qr_svg(home),
        # Whole symbol / visible code, so CSS can size the code without the quiet zone.
        "qr_ratio": f"{(modules + 2 * QUIET_ZONE) / modules:.4f}",
        "home_address": settings.SITE_URL.split("://", 1)[-1],
    }
    # The toolbar is the organiser's and is not printed: the page's language (Ruling 2903).
    context["toolbar_lang"] = translation.get_language()
    # Families read the programme, so it is in the installation's language.
    with translation.override(settings.LANGUAGE_CODE):
        response = render(request, "admin/signups/programme.html", context)
    response["Content-Language"] = settings.LANGUAGE_CODE
    return response
