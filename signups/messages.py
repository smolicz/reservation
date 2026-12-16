"""Text of the messages sent to members."""
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.text import Truncator
from django.utils.translation import gettext_lazy as _

from modules.notifications import Message
from signups.links import signup_urls
from theming.theme import FONT_STACKS, current_theme

CONFIRM = "confirm"
MANAGE_LINK = "manage_link"
SESSION_CHANGED = "session_changed"
SESSION_CANCELLED = "session_cancelled"
MOVED_UP = "moved_up"
REMINDER = "reminder"
NOTE = "note"  # an organiser's own words to the families of a session (Ruling 200)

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
    FONT_STACKS["modern"]: '"Segoe UI", system-ui, -apple-system, Roboto, sans-serif',
    # Verdana is on every Windows and Apple system and, like Atkinson, is open and wide.
    FONT_STACKS["legible"]: 'Verdana, "Segoe UI", system-ui, -apple-system, Roboto, sans-serif',
}


def preheader(kind: str, context: dict) -> str:
    if kind == NOTE:
        # The note is why the family gets this email; the facts follow inside.
        return Truncator(" ".join(context["note"].split())).chars(90)
    when = render_to_string("signups/email/_when.txt", context)
    when_and_where = f"{when} · {context['session'].place}"
    if kind == SESSION_CHANGED:
        return CHANGED_PREHEADER % {"when_and_where": when_and_where}
    return when_and_where


def render_html_email(kind: str, context: dict, theme, logo_url: str | None) -> tuple[str, str]:
    """The subject and HTML part of an email. Call inside the language override.

    ``context`` needs ``session``, ``signup``, ``urls`` and ``club_name`` (and
    ``note`` for NOTE); the templates read ``moves_up`` and ``full_now`` as
    false when they are missing.
    """
    # Joining makes a plain str again, so the HTML template escapes the
    # subject in <title>; the subject template itself does not escape.
    subject = " ".join(render_to_string(f"signups/email/{kind}_subject.txt", context).split())
    html = render_to_string(f"signups/email/{kind}_body.html", {
        **context,
        "subject": subject,
        "preheader": preheader(kind, context),
        "palette": theme.light,
        "font_stack": EMAIL_FONTS[theme.font_stack],
        # The club name and the session's name (Ruling 318, §8.7); named only where it differs.
        "heading_font_stack": EMAIL_FONTS[theme.heading_stack],
        "button_radius": theme.button_radius,
        "logo_url": logo_url,
        "lang": settings.LANGUAGE_CODE,
        # The foot's line asking for a reply (Ruling 366); the previews call this directly.
        "contact_email": theme.contact_email,
    })
    return subject, html


def build_message(kind: str, signup, *, note: str = "") -> Message:
    """The email of this kind for one sign-up. ``note`` is the organiser's text (only NOTE reads it)."""
    # services imports this module, so these come in here.
    from signups.services import moves_up_automatically, would_wait

    theme = current_theme()
    context = {
        "signup": signup,
        "session": signup.session,
        "urls": signup_urls(signup),
        "club_name": theme.club_name,
        "moves_up": moves_up_automatically(),
        "note": note,
        "contact_email": theme.contact_email,  # the text's foot line (Ruling 366)
    }
    if kind == CONFIRM:
        context["full_now"] = would_wait(signup)
    with translation.override(settings.LANGUAGE_CODE):
        subject, html = render_html_email(
            kind, context, theme,
            settings.SITE_URL + theme.logo_url if theme.logo_url else None,
        )
        body = render_to_string(f"signups/email/{kind}_body.txt", context)
    return Message(
        kind=kind, subject=subject, body=body.strip() + "\n", html=html.strip(),
        reply_to=theme.contact_email,  # a reply reaches the club (Ruling 365)
    )
