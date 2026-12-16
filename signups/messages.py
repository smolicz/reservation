"""Text of the messages sent to members."""
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.translation import gettext_lazy as _

from modules.notifications import Message
from signups.links import signup_urls
from theming.theme import FONT_STACKS, current_theme

CONFIRM = "confirm"
MANAGE_LINK = "manage_link"
SESSION_CHANGED = "session_changed"
SESSION_CANCELLED = "session_cancelled"
MOVED_UP = "moved_up"

# The hidden first line that mail apps show next to the subject. The subject
# already names the session and what happened, so this line adds when and where.
CHANGED_PREHEADER = _("New details: %(when_and_where)s")

# Classic Outlook for Windows uses only the first font in the list and falls
# back to Times New Roman when it does not know that one, so emails name a
# Windows font first. Other mail apps lack Segoe UI and use the rest of the
# list; Georgia is on every system.
EMAIL_FONTS = {
    FONT_STACKS["standard"]: '"Segoe UI", system-ui, -apple-system, Roboto, sans-serif',
    FONT_STACKS["rounded"]: (
        '"Segoe UI", ui-rounded, "SF Pro Rounded", system-ui, -apple-system, Roboto, sans-serif'
    ),
    FONT_STACKS["classic"]: 'Georgia, ui-serif, Cambria, "Times New Roman", serif',
}


def preheader(kind: str, context: dict) -> str:
    when = render_to_string("signups/email/_when.txt", context)
    when_and_where = f"{when} · {context['session'].place}"
    if kind == SESSION_CHANGED:
        return CHANGED_PREHEADER % {"when_and_where": when_and_where}
    return when_and_where


def render_html_email(kind: str, context: dict, theme, logo_url: str | None) -> tuple[str, str]:
    """The subject and HTML part of an email. Call inside the language override.

    ``context`` needs ``session``, ``signup``, ``urls`` and ``club_name``; the
    templates read ``moves_up`` and ``full_now`` as false when they are missing.
    """
    # Joining makes a plain str again, so the HTML template escapes the
    # subject in <title>; the subject template itself does not escape.
    subject = " ".join(render_to_string(f"signups/email/{kind}_subject.txt", context).split())
    html = render_to_string(f"signups/email/{kind}_body.html", {
        **context,
        "subject": subject,
        "preheader": preheader(kind, context),
        "palette": theme.light,
        "font_stack": EMAIL_FONTS.get(theme.font_stack, theme.font_stack),
        "button_radius": theme.button_radius,
        "logo_url": logo_url,
        "lang": settings.LANGUAGE_CODE,
    })
    return subject, html


def _full_now(signup) -> bool:
    """Confirming now would put the party on the waiting list: it does not fit
    into the places left, but it does fit into the session."""
    session = signup.session
    left = session.places_left(exclude=signup)
    return left is not None and left < signup.party_size <= session.max_people


def build_message(kind: str, signup) -> Message:
    from signups.services import moves_up_automatically  # services imports this module

    theme = current_theme()
    context = {
        "signup": signup,
        "session": signup.session,
        "urls": signup_urls(signup),
        "club_name": theme.club_name,
        "moves_up": moves_up_automatically(),
    }
    if kind == CONFIRM:
        context["full_now"] = _full_now(signup)
    with translation.override(settings.LANGUAGE_CODE):
        subject, html = render_html_email(
            kind, context, theme,
            settings.SITE_URL + theme.logo_url if theme.logo_url else None,
        )
        body = render_to_string(f"signups/email/{kind}_body.txt", context)
    return Message(kind=kind, subject=subject, body=body.strip() + "\n", html=html.strip())
