from django import template
from django.utils import dateformat, timezone
from django.utils.translation import pgettext

from signups.daywords import day_word as word_for

register = template.Library()


def _labels():
    return {
        "now": pgettext("day word", "Happening now"),
        "today": pgettext("day word", "Today"),
        "tomorrow": pgettext("day word", "Tomorrow"),
    }


@register.simple_tag
def day_word(session):
    """The translated day word for the session as of now, or ""."""
    word = word_for(session, timezone.now())
    return _labels()[word] if word else ""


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
