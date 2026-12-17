"""Text of the messages sent to members."""
from dataclasses import dataclass

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone, translation
from django.utils.text import Truncator
from django.utils.translation import gettext, ngettext
from django.utils.translation import gettext_lazy as _

from modules.notifications import Message
from signups.links import signup_urls
from signups.models import Session, Signup
from theming.theme import FONT_STACKS, current_theme

CONFIRM = "confirm"
MANAGE_LINK = "manage_link"
SESSION_CHANGED = "session_changed"
SESSION_CANCELLED = "session_cancelled"
MOVED_UP = "moved_up"
REMINDER = "reminder"
NOTE = "note"  # an organiser's own words to the families of a session (Ruling 200)
# Every sign-up of one address for sessions to come, asked for on «My sign-ups» (round 56).
MY_SIGNUPS = "my_signups"

# The hidden first line that mail apps show next to the subject. The subject
# already names the session and what happened, so this line adds when and where.
CHANGED_PREHEADER = _("New details: %(when_and_where)s")
# «My sign-ups» names no session: its own line (Ruling 1215).
MY_SIGNUPS_PREHEADER = _("Your sign-ups at %(club)s")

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
    if kind == MY_SIGNUPS:
        return MY_SIGNUPS_PREHEADER % {"club": context["club_name"]}
    when = render_to_string("signups/email/_when.txt", context)
    when_and_where = f"{when} · {context['session'].place}"
    if kind == SESSION_CHANGED:
        return CHANGED_PREHEADER % {"when_and_where": when_and_where}
    return when_and_where


def render_html_email(
    kind: str, context: dict, theme, logo_url: str | None, lang: str | None = None
) -> tuple[str, str]:
    """The subject and HTML part of an email. Call inside the language override.

    ``context`` needs ``session``, ``signup``, ``urls`` and ``club_name`` (and
    ``note`` for NOTE); the templates read ``moves_up``, ``would_wait`` and
    ``full_now`` as false when they are missing, and the confirmation's subject the plain title
    without ``subject_title``. MY_SIGNUPS needs ``entries`` and ``club_name``.
    ``lang`` is the HTML's language, the installation's unless given (Ruling 1215).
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
        # The club name and the session's name (Ruling 318, §8.7); named only where it differs. The
        # club's own file is no mail font: its headings keep the text's (Ruling 5031).
        "heading_font_stack": EMAIL_FONTS.get(theme.heading_stack, EMAIL_FONTS[theme.font_stack]),
        "button_radius": theme.button_radius,
        "logo_url": logo_url,
        "lang": lang or settings.LANGUAGE_CODE,
        # The foot's line asking for a reply (Ruling 366); the previews call this directly.
        "contact_email": theme.contact_email,
    })
    return subject, html


def subject_title(session) -> str:
    """The title the confirmation's subject names: with its short date when another session
    with exactly this title has not ended, is not called off and is not an example (as every
    «coming» query leaves examples out, Ruling 4461e), so each date of a series gets its own
    thread in the inbox (Rulings 4404, 4425). One EXISTS query. Call inside the language
    override: the date is the date chip's, in the email's language."""
    from signups.templatetags.daywords import chip_date

    twin = (
        Session.objects.filter(
            title=session.title, cancelled_at__isnull=True, ends_at__gt=timezone.now(), is_example=False
        )
        .exclude(pk=session.pk)
        .exists()
    )
    if not twin:
        return session.title
    return f"{session.title}, {chip_date(timezone.localtime(session.starts_at))}"


def build_message(kind: str, signup, *, note: str = "", rejoin: tuple[int, int] | None = None) -> Message:
    """The email of this kind for one sign-up. ``note`` is the organiser's text (only NOTE reads it).

    ``rejoin`` is (adults, children) from the form a deregistered family sent again: the
    manage link then carries them to the form to sign up again (Rulings 2901b, 2922). Numbers
    only: private text never goes into an address."""
    # services imports this module, so these come in here.
    from signups.services import moves_up_automatically, places_left_if_waiting

    theme = current_theme()
    urls = signup_urls(signup)
    context = {
        "signup": signup,
        "session": signup.session,
        "urls": urls,
        "club_name": theme.club_name,
        "moves_up": moves_up_automatically(),
        "note": note,
        "contact_email": theme.contact_email,  # the text's foot line (Ruling 366)
    }
    if kind == CONFIRM:
        # Confirming would put the party on the waiting list; «full» only at 0 places left, as the
        # manage page says it (Rulings 4561a, 4561g). One SUM query.
        left = places_left_if_waiting(signup.session, signup.party_size, exclude=signup)
        context["would_wait"] = left is not None
        context["full_now"] = left == 0
    if rejoin is not None:
        adults, children = rejoin
        context["rejoin_url"] = f"{urls.manage}?adults={int(adults)}&children={int(children)}#rejoin"
    with translation.override(settings.LANGUAGE_CODE):
        if kind == CONFIRM:
            context["subject_title"] = subject_title(signup.session)
        subject, html = render_html_email(
            kind, context, theme,
            settings.SITE_URL + theme.logo_url if theme.logo_url else None,
        )
        body = render_to_string(f"signups/email/{kind}_body.txt", context)
    return Message(
        kind=kind, subject=subject, body=body.strip() + "\n", html=html.strip(),
        reply_to=theme.contact_email,  # a reply reaches the club (Ruling 365)
    )


@dataclass(frozen=True)
class Entry:
    """One sign-up in the email of «My sign-ups»: its link, the link's words and its state,
    when not a plain place (Rulings 1205, 1214, 1217, 1240b)."""

    signup: Signup
    link: str
    label: str
    state: str = ""

    @property
    def session(self):
        return self.signup.session


def _entry(signup) -> Entry:
    """Call inside the language override. A waiting sign-up costs one COUNT (Ruling 1214), a
    pending one on a session with a maximum one SUM (Ruling 4431); a party bigger than the whole
    session neither."""
    # services imports this module, and forms imports services.
    from signups.forms import too_many
    from signups.services import too_big, would_wait

    urls = signup_urls(signup)
    session = signup.session
    if signup.status in (Signup.Status.PENDING, Signup.Status.WAITING) and too_big(session, signup.party_size):
        # It never gets a place: its own page, which says how many places the session has, as the
        # entry does, and takes fewer people (Rulings 5128, 5161a).
        return Entry(
            signup, urls.manage,
            # Translators: the heading above the numbers on the page to change a sign-up; in the «My sign-ups» email,
            # the button of a sign-up whose party is bigger than the whole session, to that page.
            gettext("Change the numbers"),
            too_many(session.max_people),
        )
    if signup.status == Signup.Status.PENDING:
        if would_wait(signup):
            # Confirming puts the party on the waiting list: the email says so, and its button is
            # named as the confirmation email's (Ruling 4407).
            return Entry(
                signup, urls.confirm, gettext("Join the waiting list"),
                # Translators: in the «My sign-ups» email and on the page to change a sign-up, a sign-up not
                # confirmed yet whose party does not fit the places left: confirming puts it on the waiting list.
                gettext("Waiting list · not confirmed yet"),
            )
        return Entry(signup, urls.confirm, gettext("Confirm sign-up"), gettext("Not confirmed yet"))
    if signup.status == Signup.Status.WAITING:
        return Entry(
            signup, urls.manage, gettext("Change or leave the waiting list"),
            gettext("On the waiting list: %(n)s") % {"n": signup.position()},
        )
    return Entry(signup, urls.manage, gettext("Change or deregister"))


def build_my_signups(signups, more: int, lang: str) -> Message:
    """The email of «My sign-ups» (Rulings 1206, 1214-1217): ``signups`` and ``more`` as
    mine.coming_signups gives them, in ``lang``, the language of the page it was asked on."""
    theme = current_theme()
    with translation.override(lang):
        context = {
            "entries": [_entry(signup) for signup in signups],
            # Ruling 1240e: the line counts what the 30 leave out.
            "more_line": ngettext(
                "%(n)d more sign-up is not listed here.",
                "%(n)d more sign-ups are not listed here.",
                more,
            ) % {"n": more} if more else "",
            "club_name": theme.club_name,
            "contact_email": theme.contact_email,
        }
        subject, html = render_html_email(
            MY_SIGNUPS, context, theme,
            settings.SITE_URL + theme.logo_url if theme.logo_url else None, lang=lang,
        )
        body = render_to_string(f"signups/email/{MY_SIGNUPS}_body.txt", context)
    return Message(
        kind=MY_SIGNUPS, subject=subject, body=body.strip() + "\n", html=html.strip(),
        reply_to=theme.contact_email,
    )
