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


@register.filter(expects_localtime=True)
def time_range(start, end):
    """``start|time_range:end``: 14:00, the joined dash, 16:30. Both times as date:"H:i"
    shows them, in the current time zone; plain text, with no HTML characters."""
    if not start or not end:
        return ""
    end = timezone.template_localtime(end)
    return f"{dateformat.format(start, 'H:i')}{JOINED_DASH}{dateformat.format(end, 'H:i')}"


@register.filter(expects_localtime=True)
def chip_date(when):
    """A date chip's short date (Ruling 1903): "Thu 24 Dec", «Do 24.12.» in German. The
    full date goes with it for screen readers, as the date tile writes it."""
    if not when:
        return ""
    # Translators: the short date on a date chip under a session's card, e.g. "Thu 24 Dec". The letters
    # are those of Django's date filter: D the short weekday, j the day, M the short month, n the month's number.
    return dateformat.format(when, pgettext("date chip", "D j M"))
