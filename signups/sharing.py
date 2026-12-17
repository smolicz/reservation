"""Text an organiser can paste into a chat, and the WhatsApp link for it."""
import urllib.parse

from django.conf import settings
from django.utils import translation
from django.utils.formats import date_format
from django.utils.timezone import localtime
from django.utils.translation import gettext as _

from signups.links import session_url
from signups.templatetags.daywords import time_range_plain


def _one_line(value: str) -> str:
    return " ".join(value.split())


def share_text(session) -> str:
    with translation.override(settings.LANGUAGE_CODE):
        start, end = localtime(session.starts_at), localtime(session.ends_at)
        title = _one_line(session.title.replace("*", ""))
        # Outside the f-string, so makemessages finds it.
        sign_up = _("Sign up:")
        when = "{weekday}, {date}, {times}".format(
            weekday=date_format(start, "l"),
            date=date_format(start, "DATE_FORMAT"),
            times=time_range_plain(start, end),
        )
        lines = [
            # Asterisks make the title bold in WhatsApp; a title made only of
            # asterisks keeps its own text instead of an empty bold marker.
            f"*{title}*" if title else _one_line(session.title),
            when,
            _one_line(session.place),
            f"{sign_up} {session_url(session)}",
        ]
        return "\n".join(lines)


def whatsapp_url(text: str) -> str:
    return "https://wa.me/?text=" + urllib.parse.quote(text, safe="")
