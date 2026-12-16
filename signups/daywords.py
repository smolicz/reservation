"""The three day words for a session: "now", "today", "tomorrow" (Ruling 103)."""
from datetime import timedelta

from django.utils import timezone
from django.utils.translation import pgettext


def day_word(session, now) -> str:
    """Return "now", "today", "tomorrow" or "", by the club's local calendar date."""
    if session.cancelled_at is not None or now >= session.ends_at:
        return ""
    if session.starts_at <= now:
        return "now"
    today = timezone.localtime(now).date()
    start = timezone.localtime(session.starts_at).date()
    if start == today:
        return "today"
    if start == today + timedelta(days=1):
        return "tomorrow"
    return ""


def at_the_door(session, now) -> bool:
    """Whether its attendance list is for ticking at the door: today, or under way (Ruling 693).

    «Demnächst» and the session page's jobs bar then both say «Anwesenheit erfassen», and
    «Anwesenheitsliste» on any other day (Ruling 933)."""
    return day_word(session, now) in ("today", "now")


def day_label(session, now) -> str:
    """The day word in the current language: «Läuft gerade», «Heute», «Morgen» or "".

    The template tag and the organiser's lists both say it (Ruling 773)."""
    word = day_word(session, now)
    if word == "now":
        return pgettext("day word", "Happening now")
    if word == "today":
        return pgettext("day word", "Today")
    if word == "tomorrow":
        return pgettext("day word", "Tomorrow")
    return ""
