"""The three day words for a session: "now", "today", "tomorrow" (Ruling 103)."""
from datetime import timedelta

from django.utils import timezone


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
