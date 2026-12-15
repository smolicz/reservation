"""Text of the messages sent to members."""
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import translation

from modules.notifications import Message
from signups.links import signup_urls
from theming.theme import club_name

CONFIRM = "confirm"
MANAGE_LINK = "manage_link"
SESSION_CHANGED = "session_changed"
SESSION_CANCELLED = "session_cancelled"


def build_message(kind: str, signup) -> Message:
    context = {
        "signup": signup,
        "session": signup.session,
        "urls": signup_urls(signup),
        "club_name": club_name(),
    }
    with translation.override(settings.LANGUAGE_CODE):
        subject = render_to_string(f"signups/email/{kind}_subject.txt", context)
        body = render_to_string(f"signups/email/{kind}_body.txt", context)
    return Message(kind=kind, subject=" ".join(subject.split()), body=body.strip() + "\n")
