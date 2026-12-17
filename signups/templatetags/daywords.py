from datetime import datetime, time, timedelta

from django import template
from django.utils import dateformat, timezone
from django.utils.translation import pgettext

from signups.daywords import day_label

register = template.Library()


@register.simple_tag
def day_word(session):
    """The translated day word for the session as of now, or ""."""
    return day_label(session, timezone.now())


# Word joiners hold the en dash to both times, so a line never breaks inside a range
# (Rulings 633, 729). Only the families' pages use this; emails, the calendar file, the
# programme, titles and descriptions keep the plain dash.
JOINED_DASH = "\u2060\u2013\u2060"


def _short_date(when) -> str:
    # Translators: the short date on a date chip under a session's card, e.g. "Thu 24 Dec". The letters
    # are those of Django's date filter: D the short weekday, j the day, M the short month, n the month's number.
    return dateformat.format(when, pgettext("date chip", "D j M"))


def _range(start, end, joined: bool) -> str:
    """The time range in local time (Ruling 2927): 14:00–16:30 on one day; an end on a later
    day names that day, its weekday the next day («23:00–Sun 01:00»), else its date in the
    chip's format («10:00–Sat 8 Aug 16:00»). An end at 00:00 on a later day is the end of the
    day before, «24:00»: «22:00–24:00», «10:00–Sat 24:00» (Ruling 2952c). ``joined``: the
    families' pages' range, which never breaks a line inside (a joined dash, no-break spaces),
    but for an end with its date: that may go to the next line after the dash, and only there
    (Ruling 2950h)."""
    if not start or not end:
        return ""
    start, end = timezone.template_localtime(start), timezone.template_localtime(end)
    days = (end.date() - start.date()).days
    end_day, end_time = end.date(), dateformat.format(end, "H:i")
    if days > 0 and end.time() == time(0):
        days, end_day, end_time = days - 1, end_day - timedelta(days=1), "24:00"
    times = {"start": dateformat.format(start, "H:i"), "end": end_time}
    if days <= 0:
        shown = "%(start)s\u2013%(end)s" % times
    elif days == 1:
        # Translators: a session's times when it ends the next day, e.g. "23:00–Sun 01:00": the start, a dash,
        # the short weekday of the end and the end. Keep it short: it fits a narrow column on a phone.
        shown = pgettext("time range, ends the next day", "%(start)s–%(weekday)s %(end)s") % {
            **times, "weekday": dateformat.format(end_day, "D")}
    else:
        # Translators: a session's times when it ends two days or more later, e.g. "10:00–Sat 8 Aug 16:00":
        # the start, a dash, the end's short date as on a date chip, and the end.
        shown = pgettext("time range, ends another day", "%(start)s–%(date)s %(end)s") % {
            **times, "date": _short_date(end_day)}
    if joined:
        dash = JOINED_DASH if days < 2 else "\u2060\u2013"
        shown = shown.replace("\u2013", dash).replace(" ", "\u00a0")
    return shown


@register.filter(expects_localtime=True)
def time_range(start, end):
    """``start|time_range:end``: 14:00, the joined dash, 16:30, for the families' pages. Both
    times as date:"H:i" shows them, in the current time zone; an end on another day names
    its day (Ruling 2927). Plain text, with no HTML characters."""
    return _range(start, end, joined=True)


@register.filter(expects_localtime=True)
def time_range_plain(start, end):
    """``start|time_range_plain:end``: as ``time_range`` with a plain dash and spaces, for
    emails, the WhatsApp text, the poster, the programme, the attendance list, the pictures
    and the descriptions (Rulings 633, 729, 2927)."""
    return _range(start, end, joined=False)


def _a_year_on(today):
    """The same day next year; 1 March for 29 February."""
    try:
        return today.replace(year=today.year + 1)
    except ValueError:
        return today.replace(year=today.year + 1, month=3, day=1)


@register.filter(expects_localtime=True)
def chip_date(when):
    """A date chip's short date (Ruling 1903): "Thu 24 Dec", «Do 24.12.» in German; with the
    year only when it is a year or more away, on or after the same day next year (Ruling 4603,
    replacing 2926's «not this year's»): within the coming twelve months each day and month
    comes once, so «Do 7.1.» seen in December is next January. Every date before today names
    its year too (Ruling 4661d, widening 4660a's «an earlier year»), so a chip without one means
    exactly today or the coming twelve months: «Mi 2.12.2026» seen on 17 December. The local
    date decides, of ``when`` and of today. The full date goes with it for screen readers, as
    the date tile writes it."""
    if not when:
        return ""
    today = timezone.localdate()
    day = when.date() if isinstance(when, datetime) else when
    if day >= _a_year_on(today) or day < today:
        # Translators: the short date on a date chip for a date a year or more away or gone by, e.g. "Sat 1 Jan
        # 2028". The letters are those of Django's date filter: D the short weekday, j the day, M the short month,
        # n the month's number, Y the year.
        return dateformat.format(when, pgettext("date chip, another year", "D j M Y"))
    return _short_date(when)
