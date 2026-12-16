"""iCalendar (RFC 5545) files: one session, or the whole club."""
from datetime import timezone as dt_timezone
from urllib.parse import urlsplit

from django.conf import settings
from django.utils import timezone, translation
from django.utils.translation import gettext

from signups.links import session_url

_HEAD = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//reservation//sign-ups//EN", "METHOD:PUBLISH"]


def _escape(text: str) -> str:
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")


def _fold(line: str) -> list[str]:
    """Split a content line into physical lines of at most 75 octets."""
    out, current, size, limit = [], "", 0, 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > limit:
            out.append(current)
            current, size, limit = "", 1, 75  # the leading space counts
        current += ch
        size += n
    out.append(current)
    return [out[0]] + [" " + part for part in out[1:]]


def _utc(value) -> str:
    return value.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _fold_all(lines) -> str:
    return "".join(physical + "\r\n" for line in lines for physical in _fold(line))


def _example_line() -> str:
    # Always the club's own language, so the file does not depend on who asks.
    with translation.override(settings.LANGUAGE_CODE):
        return gettext("This is an example. It shows how the page looks; nothing takes place.")


def _summary(session) -> str:
    if not session.is_cancelled:
        return _escape(session.title)
    # Calendar apps show a cancelled event unevenly, so the title says it too.
    with translation.override(settings.LANGUAGE_CODE):
        return _escape(gettext("Cancelled: %(title)s") % {"title": session.title})


def _vevent_lines(session, now, host) -> list[str]:
    link = session_url(session)
    parts = []
    if session.is_example:
        parts.append(_example_line())
    if session.fee_text:
        parts.append(session.fee_text)
    if session.description:
        parts.append(session.description)
    parts.append(link)
    description = "\\n".join(_escape(p) for p in parts)
    return [
        "BEGIN:VEVENT",
        f"UID:{session.public_id}@{host}",
        f"DTSTAMP:{_utc(now)}",
        f"DTSTART:{_utc(session.starts_at)}",
        f"DTEND:{_utc(session.ends_at)}",
        f"SUMMARY:{_summary(session)}",
        f"LOCATION:{_escape(session.place)}",
        f"DESCRIPTION:{description}",
        f"URL:{link}",
        "STATUS:CANCELLED" if session.is_cancelled else "STATUS:CONFIRMED",
        "END:VEVENT",
    ]


def session_ics(session, now=None) -> str:
    host = urlsplit(settings.SITE_URL).hostname
    return _fold_all([*_HEAD, *_vevent_lines(session, now or timezone.now(), host), "END:VCALENDAR"])


def club_ics(sessions, club_name, now=None) -> str:
    """One calendar with an event for every session given (a subscribable feed)."""
    host = urlsplit(settings.SITE_URL).hostname
    now = now or timezone.now()
    lines = [
        *_HEAD,
        f"X-WR-CALNAME:{_escape(club_name)}",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
    ]
    for session in sessions:
        lines += _vevent_lines(session, now, host)
    lines.append("END:VCALENDAR")
    return _fold_all(lines)
