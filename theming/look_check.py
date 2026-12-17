"""Tips for the club's page (Rulings 3301-3309, 3321-3333): what the saved look and the coming
sessions could do better, each one sentence with links to the place to change it. Nothing
blocks saving and nothing judges taste (Ruling 321): a tip goes when its cause does. The
Appearance editor shows them, about the saved look."""
from dataclasses import dataclass

from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.text import capfirst
from django.utils.translation import gettext, ngettext

from signups.models import Session
from signups.views import home_cards, upcoming_sessions
from theming.forms import AppearanceForm
from theming.models import Appearance
from theming.palette import colour_distance, contrast, normalize_hex
from theming.theme import cover_style_of, header_of, notice_band, notice_of, second_colour_of, theme_from

# A cover is kept at up to 1600 pixels wide (signups.pictures.LARGE); below this it is soft on a
# laptop (Ruling 3303).
SOFT_COVER = 1200
# Sharp screens use twice as many pixels as the logo is shown high, where it shows largest
# (Rulings 3304, 3327, 3352c): the welcome card 72 px, else alone in the header 56 px, else the
# emails 48 px (beside the name in the header 40 px).
LOGO_WELCOME_NEED, LOGO_ALONE_NEED, LOGO_NEED = 144, 112, 96
LOGO_TYPES = ("image/png", "image/jpeg", "image/webp")  # what the upload takes
# Closer than this in OKLab, the second colour hardly shows beside the club colour; the
# ready-made two-colour styles measure 0.300-0.329 (Ruling 3329).
CLOSE_COLOURS = 0.03
LONG_WELCOME = 400  # characters (Ruling 3330)
# Below this from the light page, the cards, the notice band or the glow, the band in the second
# colour hardly stands out (Rulings 4031, 4051b): gold and a light green measure 1.67 and 1.69 from
# the page; white, pale yellows 1.00-1.12.
PALE_BAND = 1.3


@dataclass(frozen=True)
class Tip:
    """One tip: ``key`` names its cause, ``text`` is the sentence in the active language, and
    ``links`` are (label, href) pairs to the places to change it."""

    key: str
    text: str
    links: tuple[tuple[str, str], ...]


def _field(name: str) -> tuple[str, str]:
    """A link to an editor field: its own label, in the active language, and its id (Ruling
    3324). The admin gives every field the id ``id_<name>``."""
    return str(AppearanceForm.base_fields[name].label), f"#id_{name}"


def _logo_need(appearance: Appearance) -> int:
    """The pixels high the logo needs to stay sharp where it shows largest (Ruling 3352c). The
    welcome card is the home page's own: the theme built from the saved look, as the page
    builds it, decides whether it is shown and shows the logo (Rulings 438, 2905, 2925)."""
    theme = theme_from(appearance)
    if theme.show_welcome_card and theme.welcome_logo:
        return LOGO_WELCOME_NEED
    return LOGO_ALONE_NEED if theme.logo_alone else LOGO_NEED


def look_check(appearance: Appearance, now, *, sessions_link: bool = True) -> list[Tip]:
    """The tips for ``appearance`` as saved, at ``now``, in the order of Rulings 3302-3308, the
    second colour's band's (Ruling 4031) right after the second colour's. No query unless the
    layout is picture cards, then the home page's list: one for its sessions and one for their
    categories. ``sessions_link`` adds the sessions list to the cards' tip, for a user who may
    see it."""
    found = []
    # 3302, 3325: families cannot write to the club.
    if not (appearance.contact_email or "").strip():
        found.append(Tip("contact", gettext(
            # Translators: a tip at the top of the Appearance editor. %(line)s is the line every
            # email from the club ends with once there is a contact address, already translated:
            # «Questions? Just reply to this email.»
            "Families cannot write to the club: there is no contact address. With one, every email "
            "says “%(line)s”"
        ) % {"line": gettext("Questions? Just reply to this email.")}, (_field("contact_email"),)))
    # 3303, 3326: a soft cover. A portrait cover can never be 1600 wide, and beside the welcome
    # text it is small.
    width, height = appearance.cover_width, appearance.cover_height
    if width and width < SOFT_COVER and width >= height and cover_style_of(appearance) != "beside":
        found.append(Tip("cover", gettext(
            # Translators: a tip at the top of the Appearance editor; %(width)s is a number.
            "The cover picture is %(width)s pixels wide, so it looks soft on a laptop. A landscape "
            "picture at least 1600 pixels wide stays sharp."
        ) % {"width": width}, (_field("cover_upload"),)))
    # 3304, 3327, 3352c: a soft logo, where it shows largest. A height of 0 is not known.
    need = _logo_need(appearance) if appearance.logo_type in LOGO_TYPES else 0
    if 0 < appearance.logo_height < need:
        found.append(Tip("logo", gettext(
            # Translators: a tip at the top of the Appearance editor; both are numbers of pixels.
            # Sharp screens are those of most phones and laptops, which draw each pixel of a
            # picture with two or more of their own.
            "The logo is %(height)s pixels high, so it looks soft on sharp screens. Use one at "
            "least %(need)s pixels high."
        ) % {"height": appearance.logo_height, "need": need}, (_field("logo_upload"),)))
    # 3305, 3328, 3352b: picture cards, at least half of the home page's cards without a
    # picture. Its own list, gathered as it gathers it (not over, not called off, examples
    # included; dates of a kind on their first date's card, which shows that date's picture).
    # The spotlight leaves the list as there; its panel shows with the list too (3352i).
    if appearance.layout == Appearance.Layout.CARDS:
        _spotlight, cards = home_cards(upcoming_sessions(now), now)
        total = len(cards)
        bare = sum(1 for session, _places_left in cards if not session.pic_at)
        if bare >= 1 and bare * 2 >= total:
            links = (_field("layout"),)
            if sessions_link:
                links = ((str(capfirst(Session._meta.verbose_name_plural)),
                          reverse("admin:signups_session_changelist")), *links)
            found.append(Tip("cards", ngettext(
                # Translators: a tip at the top of the Appearance editor when the home page shows
                # picture cards. Dates of a kind share one card there. The list is the other
                # layout of the home page.
                "%(count)s card on the home page has no picture, so it shows a coloured panel. Add "
                "a picture, or choose the list.",
                "%(count)s of the %(total)s cards on the home page have no picture, so they show a "
                "coloured panel. Add pictures, or choose the list.",
                bare,
            ) % {"count": bare, "total": total}, links))
    # 3306, 3329: a second colour that hides, on the colours as saved.
    second = second_colour_of(appearance.second_colour)
    try:
        accent = normalize_hex(appearance.accent)
    except ValueError:
        accent = ""  # written some other way: nothing to compare
    if second and accent and colour_distance(accent, second) < CLOSE_COLOURS:
        found.append(Tip("second_colour", gettext(
            # Translators: a tip at the top of the Appearance editor.
            "The second colour is close to the club colour, so it hardly shows. Pick one that "
            "stands apart, or leave it empty."
        ), (_field("second_colour"),)))
    # 4031: the band in a second colour that hides, on the light page as the pages draw it, from
    # what it touches there: the page, the cards, the notice band while a notice is shown and the
    # glow's two colours (4051b). Never on an always-dark site, which never shows that page
    # (4051a). A pale club colour's band has no tip, as before.
    if header_of(appearance) == "second":
        theme = theme_from(appearance)
        light = theme.light
        touched = [light.bg, light.card]
        if notice_of(appearance, now):
            touched.append(notice_band(light))
        if light.glow_a:
            touched += [light.glow_a, light.glow_b]
        if theme.mode != "dark" and min(contrast(light.header, colour) for colour in touched) < PALE_BAND:
            found.append(Tip("header_second_pale", gettext(
                # Translators: a tip at the top of the Appearance editor, when the header band is
                # in a very pale second colour.
                "The header in the second colour hardly stands out from the page. Pick a deeper "
                "second colour or another header."
            ), (_field("second_colour"), _field("header"))))
    # 3307, 3330: a long welcome, counted as the browser counts it.
    length = len((appearance.welcome_text or "").replace("\r\n", "\n").strip())
    if length > LONG_WELCOME:
        found.append(Tip("welcome", gettext(
            # Translators: a tip at the top of the Appearance editor; %(count)s is a number.
            "The welcome text is %(count)s characters long; on a phone the sessions start further "
            "down. Two or three sentences read best."
        ) % {"count": length}, (_field("welcome_text"),)))
    # 3308, 3331: a notice that ended; its last day is inclusive, in the club's time zone, as
    # theming.theme.notice_of decides. The sentence is the note under «Show until».
    until = appearance.notice_until
    if " ".join((appearance.notice_text or "").split()) and until and until < timezone.localdate(now):
        found.append(Tip("notice", gettext("This notice ended on %(day)s and is no longer shown.")
                         % {"day": date_format(until)}, (_field("notice_until"),)))
    return found
