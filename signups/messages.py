"""Text of the messages sent to members."""
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.translation import gettext_lazy as _

from modules.notifications import Message
from signups.links import signup_urls
from theming.theme import current_theme

CONFIRM = "confirm"
MANAGE_LINK = "manage_link"
SESSION_CHANGED = "session_changed"
SESSION_CANCELLED = "session_cancelled"

# The hidden first line that mail apps show next to the subject.
PREHEADERS = {
    CONFIRM: _("Please confirm your sign-up for %(title)s."),
    MANAGE_LINK: _("Your link to view, change or cancel your sign-up for %(title)s."),
    SESSION_CHANGED: _("The time or place of %(title)s has changed."),
    SESSION_CANCELLED: _("%(title)s will not take place."),
}


def build_message(kind: str, signup) -> Message:
    theme = current_theme()
    context = {
        "signup": signup,
        "session": signup.session,
        "urls": signup_urls(signup),
        "club_name": theme.club_name,
    }
    with translation.override(settings.LANGUAGE_CODE):
        subject = " ".join(render_to_string(f"signups/email/{kind}_subject.txt", context).split())
        body = render_to_string(f"signups/email/{kind}_body.txt", context)
        html = render_to_string(f"signups/email/{kind}_body.html", {
            **context,
            "subject": subject,
            "preheader": PREHEADERS[kind] % {"title": signup.session.title},
            "palette": theme.light,
            "font_stack": theme.font_stack,
            "button_radius": theme.button_radius,
            "logo_url": settings.SITE_URL + theme.logo_url if theme.logo_url else None,
            "lang": settings.LANGUAGE_CODE,
        })
    return Message(kind=kind, subject=subject, body=body.strip() + "\n", html=html.strip())
