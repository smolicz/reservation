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
# A title longer than this takes two lines in roomy and compact rows (Ruling 232).
LONG_TITLE = 70


def period(today: date, months: int) -> tuple[date, date, datetime]:
    """(first day of the first month, first day of the last month, exclusive end).

    The end is local midnight on the first day of the month after the last one;
    counting in whole months needs no day arithmetic at year ends or in February."""
    n = today.year * 12 + today.month - 1 + months
    y, m = divmod(n, 12)
    last_y, last_m = divmod(n - 1, 12)
    end = timezone.make_aware(datetime.combine(date(y, m + 1, 1), time.min))
    return date(today.year, today.month, 1), date(last_y, last_m + 1, 1), end


def rows_weight(groups) -> float:
    """How much of the page the list takes, in one-line rows (Ruling 232).

    A title over LONG_TITLE characters takes a second line, and each month heading
    after the first takes about half a row, so both count half a row more."""
    sessions = [session for _month, rows in groups for session in rows]
    long_titles = sum(len(session.title) > LONG_TITLE for session in sessions)
    return len(sessions) + long_titles / 2 + max(len(groups) - 1, 0) / 2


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
    home = settings.SITE_URL + "/"
    modules = qr_modules(home)
    theme = current_theme()
    context = {
        "theme": theme,
        # Overrides the context processor's light-and-dark CSS: paper is light.
        "theme_css": theme.css_for_mode("light"),
        "groups": groups,
        "density": density(rows_weight(groups)),
        "months": months,
        "month_options": MONTH_OPTIONS,
        "period_start": first,
        "period_end": last,
        "qr": qr_svg(home),
        # Whole symbol / visible code, so CSS can size the code without the quiet zone.
        "qr_ratio": f"{(modules + 2 * QUIET_ZONE) / modules:.4f}",
        "home_address": settings.SITE_URL.split("://", 1)[-1],
    }
    # Families read the programme, so it is in the installation's language.
    with translation.override(settings.LANGUAGE_CODE):
        response = render(request, "admin/signups/programme.html", context)
    response["Content-Language"] = settings.LANGUAGE_CODE
    return response
