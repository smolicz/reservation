from django import template
from django.utils import timezone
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
