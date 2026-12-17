from dataclasses import replace
from datetime import timedelta
from urllib.parse import quote, urlencode

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.utils import flatten_fieldsets
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils import timezone, translation
from django.utils.cache import patch_cache_control
from django.utils.formats import date_format
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from django.utils.text import capfirst
from django.utils.translation import npgettext, pgettext, pgettext_lazy
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_safe

from signups.categories import any_mark, drawn_labels
from signups.forms import SignupForm
from signups.links import SignupUrls
from signups.messages import CONFIRM, render_html_email
from signups.models import Session, Signup
from signups.month import month_overview
from signups.pictures import process_upload
from signups.qr import qr_svg
from signups.spotlight import pick_spotlight
from signups.views import upcoming_sessions
from theming.forms import OPTIONAL_FIELDS, AppearanceForm
from theming.icons import icons_version
from theming.history import LOOK, record_earlier_look
from theming.look_code import look_code as code_of, read_look_code
from theming.look_check import look_check
from theming.look_preview import make_token, preview_link, when_words
from theming.look_sheet import sheet_context
from theming.models import (
    BLOB_FIELDS, Appearance, EarlierLook, PlannedLook, SavedStyle, normalise_heading, version_of,
)
from theming.palette import normalize_hex
from theming.plans import running_plan_notice
from theming.presets import FEEL_FIELDS, FEELS, PRESETS, feel_of
from theming.theme import (
    COVER_POSITIONS, DEFAULT_ACCENT, Cover, cover_style_of, cover_tint_of, header_of, own_font_face_css,
    second_colour_of,
    theme_from,
)
from theming.thumbs import choice_colours, look_thumb, preset_thumbs

# A whole 1x1 transparent GIF (Ruling 3052c): the editor's script fills in the chosen file.
BLANK = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
_CHOICES = {
    "background": Appearance.Background.values,
    "font": Appearance.Font.values,
    "heading_font": Appearance.HeadingFont.values,  # "own" last (Ruling 5030)
    "corners": Appearance.Corners.values,
    "card_style": Appearance.CardStyle.values,
    "buttons": Appearance.ButtonStyle.values,  # Ruling 3938
    "heading_style": Appearance.HeadingStyle.values,  # Ruling 4342
    "motion": Appearance.Motion.values,
    "header": Appearance.Header.values,
    "pattern": Appearance.Pattern.values,
    "edge": Appearance.Edge.values,  # Ruling 1712
    "layout": Appearance.Layout.values,
    "text_size": Appearance.TextSize.values,
    "dark_mode": Appearance.DarkMode.values,
    "cover_tint": Appearance.CoverTint.values,  # not a look: the picture's (Ruling 1807)
    "welcome_style": Appearance.WelcomeStyle.values,  # not a look: the text's (Ruling 2725)
    "session_tint": Appearance.CoverTint.values,  # not a look: the session pictures' (Ruling 4233)
}
# Ruling 152: what an earlier look's button adds for a field whose value differs in the row.
_DIFFERENCES = {
    "background": {
        "plain": pgettext_lazy("earlier look", "Plain background"),
        "tinted": pgettext_lazy("earlier look", "Tinted background"),
        # Translators: an earlier look's page background has two soft glows of its colours at the top corners.
        "glow": pgettext_lazy("earlier look", "Background with a soft glow"),  # Ruling 1530
        # Translators: an earlier look's page background is the plain page colour with a fine grain, like paper.
        "paper": pgettext_lazy("earlier look", "Paper background"),  # Ruling 2307
    },
    "heading_style": {  # Ruling 4342: Letters before Shapes, as in the form
        # Translators: an earlier look's page titles and session names look as usual.
        "standard": pgettext_lazy("earlier look", "Standard headings"),
        # Translators: an earlier look's page titles and session names are larger and heavier.
        "large": pgettext_lazy("earlier look", "Large headings"),
        # Translators: an earlier look's page titles and session names are in capital letters.
        "capitals": pgettext_lazy("earlier look", "Headings in capitals"),
    },
    "corners": {
        "square": pgettext_lazy("earlier look", "Square corners"),
        "soft": pgettext_lazy("earlier look", "Soft corners"),
        "round": pgettext_lazy("earlier look", "Round corners"),
    },
    "card_style": {  # Ruling 573
        "soft": pgettext_lazy("earlier look", "Soft cards"),
        "outline": pgettext_lazy("earlier look", "Outlined cards"),
        "bold": pgettext_lazy("earlier look", "Bold cards"),
    },
    "buttons": {  # Rulings 3923.7, 3932: right after the cards, as in the form
        "filled": pgettext_lazy("earlier look", "Filled buttons"),
        # Translators: an earlier look's main buttons are a light shade of the club colour.
        "tinted": pgettext_lazy("earlier look", "Tinted buttons"),
        "outlined": pgettext_lazy("earlier look", "Outlined buttons"),
        "bold": pgettext_lazy("earlier look", "Bold buttons"),
    },
    "motion": {  # Ruling 644
        "none": pgettext_lazy("earlier look", "No motion"),
        # Translators: an earlier look's sessions fade in as they scroll into view.
        "fade": pgettext_lazy("earlier look", "Fade in"),
        # Translators: an earlier look's sessions fade in and rise a little as they scroll into view.
        "rise": pgettext_lazy("earlier look", "Rise"),
    },
    "pattern": {
        "none": pgettext_lazy("earlier look", "No pattern"),
        "dots": pgettext_lazy("earlier look", "Dots"),
        "waves": pgettext_lazy("earlier look", "Waves"),
        "confetti": pgettext_lazy("earlier look", "Confetti"),
    },
    "edge": {  # Ruling 1725
        # Translators: an earlier look's header band ends in a straight line.
        "straight": pgettext_lazy("earlier look", "Straight edge"),
        # Translators: an earlier look's header band ends in one shallow arc.
        "curve": pgettext_lazy("earlier look", "Curved edge"),
        # Translators: an earlier look's header band ends in a slanted line.
        "slant": pgettext_lazy("earlier look", "Slanted edge"),
        # Translators: an earlier look's header band ends in a row of soft waves.
        "wave": pgettext_lazy("earlier look", "Wavy edge"),
    },
    "layout": {
        "list": pgettext_lazy("earlier look", "List"),
        "cards": pgettext_lazy("earlier look", "Picture cards"),
    },
    "text_size": {
        "standard": pgettext_lazy("earlier look", "Standard text size"),
        "larger": pgettext_lazy("earlier look", "Larger text"),
    },
    "dark_mode": {
        "auto": pgettext_lazy("earlier look", "Dark mode follows the device"),
        "off": pgettext_lazy("earlier look", "Always light"),
        "on": pgettext_lazy("earlier look", "Always dark"),  # Ruling 543
    },
}
# Ruling 320, §8.10: an earlier look's heading font, named where the rows differ in it.
_HEADING_FONT_LABELS = {
    "same": pgettext_lazy("earlier look", "Same font for headings"),
    "standard": pgettext_lazy("earlier look", "Headings: Standard"),
    "rounded": pgettext_lazy("earlier look", "Headings: Rounded"),
    "classic": pgettext_lazy("earlier look", "Headings: Classic"),
    "modern": pgettext_lazy("earlier look", "Headings: Modern"),
    "legible": pgettext_lazy("earlier look", "Headings: Easy to read"),
    # Translators: an earlier look's headings were in the font the club uploaded itself (Ruling 5033).
    "own": pgettext_lazy("earlier look", "Headings: Your own font"),
}
# Ruling 195: the header's choice says it is the header.
_HEADER_LABELS = {
    "light": pgettext_lazy("earlier look", "Light header"),
    "colour": pgettext_lazy("earlier look", "Club-colour header"),
    # Translators: an earlier look's header band is in the club's second colour (Ruling 4024).
    "second": pgettext_lazy("earlier look", "Second-colour header"),
}
# Ruling 350: what no ready-made style sets, so the only parts after a style's name (the card
# style too, Ruling 573, the motion, Ruling 584, the edge, Ruling 1711, the buttons, 3941.1, and
# the headings, 4341).
_NOT_IN_A_STYLE = ("heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size",
                   "dark_mode")
# Ruling 4810: the order in which an earlier look's label names what differs from the saved look, from
# the largest areas down; at most three, then how many more. The colour is named only when it is all
# that differs. A tuple of its own: _DIFFERENCES keeps its order (test_header_edge pins it).
_EARLIER_ORDER = ("header", "background", "font", "heading_font", "heading_style", "card_style", "buttons",
                  "corners", "second_colour", "pattern", "edge", "layout", "text_size", "dark_mode", "motion")


def _look_of(appearance: Appearance) -> dict:
    return {name: getattr(appearance, name) for name in LOOK}


def _stored_look() -> dict | None:
    """The saved look fresh from the database, never the 60-second cache."""
    return Appearance.objects.filter(pk=1).values(*LOOK).first()


def _same_accent(a: str, b: str) -> bool:
    try:
        return normalize_hex(a) == normalize_hex(b)
    except ValueError:
        return False  # an unreadable colour counts as a change


def _same_second(a: str, b: str) -> bool:
    """Second colours compared normalised; blank (none) equals only blank (§8.5)."""
    a, b = (a or "").strip(), (b or "").strip()
    if not a or not b:
        return a == b
    return _same_accent(a, b)


def _heading_of(look: dict) -> str:
    return normalise_heading(look["font"], look["heading_font"])


def _drawn_heading(look: dict) -> str:
    """The heading font as the pages draw it: "same" is the text font (Ruling 4861g, the labels only)."""
    return look["font"] if look["heading_font"] == "same" else look["heading_font"]


def _look_changed(stored: dict, new: dict) -> bool:
    return (
        not _same_accent(stored["accent"], new["accent"])
        or not _same_second(stored["second_colour"], new["second_colour"])
        or _heading_of(stored) != _heading_of(new)
        or any(stored[name] != new[name] for name in LOOK
               if name not in ("accent", "second_colour", "heading_font"))
    )


def _second_label(second: str):
    """What an earlier look's button says about its second colour (Ruling 285, §8.6)."""
    if second:
        return pgettext_lazy("earlier look", "Second colour %(colour)s") % {"colour": second.upper()}
    return pgettext_lazy("earlier look", "No second colour")


def _setting_words(name: str, value: str, fonts: dict):
    """What an earlier look's label says for one setting: the words the row has used since its
    rounds, the text font with its own word (Ruling 4810); a value this version does not know as
    stored."""
    if name == "header":
        return _HEADER_LABELS.get(value, value)
    if name == "font":
        # Translators: in «Recently used» in the Appearance editor, an earlier look's font for the
        # page's text, not the headings' (those read «Headings: …»), e.g. «Font: Rounded».
        return pgettext("earlier look", "Font: %(font)s") % {"font": fonts.get(value, value)}
    if name == "heading_font":
        return _HEADING_FONT_LABELS.get(value, value)
    if name == "second_colour":
        return _second_label(value)
    return _DIFFERENCES[name].get(value, value)


def _feel_words(feel: dict) -> str:
    """An earlier look's five shapes as the feel they are (Ruling 4931)."""
    # Translators: in «Recently used» in the Appearance editor, an earlier look whose corners, cards,
    # buttons, edge and pattern are those of one of the feels (the row «Feel»), e.g. «Feel: Playful».
    return pgettext("earlier look", "Feel: %(feel)s") % {"feel": feel["label"]}


def _until(moment) -> str:
    """"16 Dec, 06:12", with the year for a date outside this year."""
    local = timezone.localtime(moment)
    if local.year == timezone.localtime().year:
        fmt = pgettext("date format", "j M, H:i")
    else:
        fmt = pgettext("date format", "j M Y, H:i")
    return date_format(local, fmt)


def pattern_left_out(look: dict) -> bool:
    """Whether ``look`` names a pattern that its light palette leaves out: on a coloured band,
    the club colour's or the second colour's, a few saturated colours would show it too faintly
    (Rulings 264, 4035)."""
    theme = theme_from(Appearance(**look))
    return theme.pattern != Appearance.Pattern.NONE and theme.light.pattern == theme.light.header


def _note_a_left_out_pattern(form, look: dict) -> None:
    """The note under the pattern select when the saved ``look`` leaves its pattern out
    (Ruling 264), naming the colour of the band the pages draw (Ruling 4035). Part of the
    field's help, so the select is described by it too."""
    if "pattern" in form.fields and pattern_left_out(look):  # no field for a view-only user
        if header_of(Appearance(**look)) == "second":
            # Translators: under «Pattern» in the editor, when the header band is in the second colour.
            note = _("With this second colour the pattern would hardly show, so it is left out.")
        else:
            note = _("With this club colour the pattern would hardly show, so it is left out.")
        # The bound field keeps its own copy of the help, made when a POST was validated.
        field = form["pattern"]
        field.help_text = format_html('{}<p class="appearance-pattern-note">{}</p>', field.help_text, note)


def _note_the_second_header(form) -> None:
    """The note under the header select, always in the page and hidden by the editor's inline
    style unless «Second colour» is chosen while the second colour is empty (Ruling 4038): no
    script, and the choice stays a choice the form posts. Part of the field's help, as the
    pattern's note is."""
    if "header" in form.fields:  # no field for a view-only user
        field = form["header"]  # the bound field's own copy of the help, as for the pattern
        field.help_text = format_html(
            '{}<p class="appearance-header-note">{}</p>',
            field.help_text,
            # Translators: under «Header» in the editor, shown while «Second colour» is chosen
            # and no second colour is given; the pages then show the club colour.
            _("Choose a second colour first."),
        )


def _note_an_ended_notice(form) -> None:
    """The quiet line under "Show until" when the saved notice's last day has passed (Rulings
    490, 491, 513), so the organiser knows why the pages show none. Read fresh from the row,
    never the cache, with the date in the page language's DATE_FORMAT."""
    if "notice_until" not in form.fields:  # no field for a view-only user
        return
    stored = Appearance.objects.filter(pk=1).values("notice_text", "notice_until").first()
    until = stored and stored["notice_until"]
    if not until or not stored["notice_text"].strip() or until >= timezone.localdate():
        return
    field = form["notice_until"]
    field.help_text = format_html(
        '{}<p class="appearance-notice-ended">{}</p>',
        field.help_text,
        _("This notice ended on %(day)s and is no longer shown.") % {"day": date_format(until)},
    )


def _preset_named(values: dict, swatch: str):
    """The label of the preset this look equals in all but headings, card style, buttons, motion,
    pattern, edge, layout, text size and dark mode, if any.
    Its second colour (normalised; none equals only none) and its heading font (in its one
    spelling) count like the rest (Ruling 332)."""
    second, heading = second_colour_of(values["second_colour"]), _heading_of(values)
    for preset in PRESETS:
        if (
            swatch == normalize_hex(preset["accent"])
            and second == second_colour_of(preset["second_colour"])
            and heading == _heading_of(preset)
            and all(values[name] == preset[name] for name in ("background", "font", "corners", "header"))
        ):
            return preset["label"]
    return None


def _comparable(look: dict) -> tuple:
    """A look as a saved style and an earlier look are compared (Ruling 404): the colours as
    hex (the second as the pages show it), the heading font in its one spelling, the rest as
    stored."""
    try:
        accent = normalize_hex(look["accent"])
    except ValueError:
        accent = look["accent"]  # equals no earlier look: those are compared only with a colour
    return (accent, second_colour_of(look["second_colour"]), _heading_of(look),
            *(look[name] for name in LOOK if name not in ("accent", "second_colour", "heading_font")))


def earlier_looks_for_row(current: dict, styles=None) -> list[dict]:
    """The earlier looks to offer: every entry but the ``current`` look (the saved one), newest first.

    A look equal to one of the club's ``styles`` (read here when not given) is labelled with
    its name alone, the first in place winning (Rulings 393, 404). Every other label names only
    what the look does differently from ``current``, compared as ``_look_changed`` compares
    (Ruling 4810): a look equal to a preset gets the preset's name, then those of its differing
    settings that no style sets (Rulings 350, 573, 584, 1711, 3941.1, 4341); any other look its
    differing settings. Five shapes that are a feel's, one of them named, are named as the feel,
    once, where the corners are (Ruling 4931). At most three, in ``_EARLIER_ORDER``, then «and N
    more settings»; two after a preset's name (Ruling 4861f). Headings that look the same are not
    a difference (Ruling 4861g). A look apart only in its colour is labelled with the colour, visibly."""
    own_names = {}
    for style in SavedStyle.objects.all() if styles is None else styles:
        own_names.setdefault(_comparable({name: getattr(style, name) for name in LOOK}), style.name)
    fonts = dict(Appearance.Font.choices)
    # The saved look as the buttons give theirs: the second colour as the pages show it, the
    # heading font in its one spelling.
    saved = {**current, "second_colour": second_colour_of(current["second_colour"]),
             "heading_font": _heading_of(current)}
    rows = []
    for entry in EarlierLook.objects.all():
        values = {name: getattr(entry, name) for name in LOOK}
        if not _look_changed(current, values):
            continue
        # The second colour as the pages showed it and the heading font in its one
        # spelling: that is what the button restores.
        values = {**values, "second_colour": second_colour_of(entry.second_colour), "heading_font": _heading_of(values)}
        try:
            swatch = normalize_hex(entry.accent)
        except ValueError:
            swatch = ""  # an entry written from code can hold anything: no colour named
        own = own_names.get(_comparable(values)) if swatch else None
        preset = _preset_named(values, swatch) if swatch and not own else None
        named = [name for name in _EARLIER_ORDER if values[name] != saved[name]
                 and (name != "heading_font" or _drawn_heading(values) != _drawn_heading(saved))]
        if preset:
            named = [name for name in named if name in _NOT_IN_A_STYLE]
        most = 2 if preset else 3  # the style's name takes the room of one (Ruling 4861f)
        # Five shapes of a feel, one of them named: the feel, once, where the corners are (Ruling 4931).
        feel = feel_of(values) if any(name in named for name in FEEL_FIELDS) else None
        if feel:
            named = ["feel" if name == "corners" else name for name in _EARLIER_ORDER
                     if name == "corners" or name in named and name not in FEEL_FIELDS]
        colour = pgettext("earlier look", "colour %(hex)s") % {"hex": (swatch or DEFAULT_ACCENT).upper()}
        if own:
            parts = [own]  # the style sets every field: nothing follows its name
        elif preset or named:
            parts = [*([preset] if preset else []), *(_feel_words(feel) if name == "feel"
                                                      else _setting_words(name, values[name], fonts)
                                                      for name in named[:most])]
            if len(named) > most:
                more = len(named) - most
                # Translators: at the end of an earlier look's label in «Recently used», after three of the
                # settings in which it differs from the saved look (two after a style's name), e.g.
                # «… · and 2 more settings».
                parts.append(npgettext("earlier look", "and %(count)s more setting", "and %(count)s more settings",
                                       more) % {"count": more})
        else:
            # Apart only in its colour (or in nothing the row names): the colour, as the picture
            # shows it, visible and so no longer hidden as well.
            parts, swatch = [capfirst(colour)], ""
        rows.append({
            **values,
            "thumb": look_thumb(values),  # the default colour's for one that is not a colour (Ruling 2522)
            "label": " · ".join(str(part) for part in parts),
            "colour": colour if swatch else "",
            "until": _until(entry.used_until),
        })
    return rows


def saved_styles_for_row(styles) -> list[dict]:
    """The club's own styles as buttons, oldest first (Rulings 392, 395, 400): every look
    field as an earlier look's button gives it (the second colour as the pages show it, the
    heading font in its one spelling), and the look's picture (Ruling 2521)."""
    rows = []
    for style in styles:
        values = {name: getattr(style, name) for name in LOOK}
        values.update(second_colour=second_colour_of(style.second_colour), heading_font=_heading_of(values))
        rows.append({**values, "name": style.name, "thumb": look_thumb(values)})
    return rows


def preview_appearance(params) -> Appearance:
    """An unsaved copy of the saved appearance with the valid ``params`` applied."""
    saved = Appearance.load()
    preview = Appearance(
        **_look_of(saved),
        club_name=saved.club_name,
        welcome_text=saved.welcome_text,
        logo_alone=saved.logo_alone,
        month_overview=saved.month_overview,
        # The saved contact: the script does not send the fields (Ruling 375).
        contact_email=saved.contact_email,
        links=saved.links,
        # Ruling 507: what the text looks like, whatever its date (Ruling 490).
        notice_text=saved.notice_text,
        notice_until=None,
        logo_type=saved.logo_type,  # enough for the logo's URL; no bytes needed
        logo_dark_plate=saved.logo_dark_plate,  # its plate in the dark preview (Ruling 3201)
        logo_height=saved.logo_height,  # beside its plate (Ruling 3327)
        # The own heading font's facts, never its bytes: enough for its address (Ruling 5030).
        heading_font_type=saved.heading_font_type,
        heading_font_name=saved.heading_font_name,
        # The cover's facts, never its bytes.
        cover_width=saved.cover_width,
        cover_height=saved.cover_height,
        cover_small_width=saved.cover_small_width,
        cover_small_height=saved.cover_small_height,
        cover_focus=saved.cover_focus,
        cover_style=saved.cover_style,
        cover_tint=saved.cover_tint,
        welcome_style=saved.welcome_style,
        session_tint=saved.session_tint,
        updated_at=saved.updated_at,
    )
    try:
        preview.accent = normalize_hex(params.get("accent", ""))
    except ValueError:
        pass  # keep the saved colour
    # §8.11: present and blank means none; a colour that is not one keeps the saved one.
    if "second_colour" in params:
        second = params["second_colour"].strip()
        try:
            preview.second_colour = normalize_hex(second) if second else ""
        except ValueError:
            pass
    for name, allowed in _CHOICES.items():
        if params.get(name) in allowed:
            setattr(preview, name, params[name])
    # Trimmed as the form trims on saving, so the preview shows what Save keeps.
    if "club_name" in params:
        preview.club_name = params["club_name"].strip()[:100]
    if "welcome_text" in params:
        preview.welcome_text = params["welcome_text"].strip()[:1000]
    if "notice_text" in params:  # folded as the form folds it (Ruling 482)
        preview.notice_text = " ".join(params["notice_text"].split())[:160]
    if params.get("cover_focus") in Appearance.CoverFocus.values:
        preview.cover_focus = params["cover_focus"]
    if params.get("cover_style") in Appearance.CoverStyle.values:  # Ruling 1424
        preview.cover_style = params["cover_style"]
    # Ruling 357: the script sends 1 or 0; without it (the email preview, a direct link) the saved tick.
    if params.get("logo_alone") in ("0", "1"):
        preview.logo_alone = params["logo_alone"] == "1"
    if params.get("month_overview") in ("0", "1"):  # the same for the overview (Ruling 915)
        preview.month_overview = params["month_overview"] == "1"
    # Ruling 3022: a chosen logo file never reaches the server. With none saved, a stand-in type,
    # so the header, «Logo only in the header», the welcome card and the cover beside behave as
    # with a logo; the views draw it transparent and the editor's script puts the file in.
    if params.get("logo") == "new":
        preview.logo_type = preview.logo_type or "image/png"
        preview.logo_dark_plate = False  # decided when the file is saved (Ruling 3051a)
        preview.logo_height = 0  # unknown until then too (Ruling 3351a)
    elif params.get("logo") == "none":  # «Remove logo» ticked, no file chosen
        preview.logo_type = ""
        preview.logo_dark_plate = False
        preview.logo_height = 0
    return preview


def _logo_url(theme, params):
    """The logo's address in a preview: transparent for a chosen file (Ruling 3022)."""
    return BLANK if params.get("logo") == "new" and theme.logo_url else theme.logo_url


def _preview_src(base_url: str, params: dict) -> str:
    """A preview address short enough for the server (Ruling 49, as the script does)."""
    url = f"{base_url}?{urlencode(params)}"
    if len(url) > 8000:
        # The notice goes with the welcome text (Ruling 507).
        params = {key: value for key, value in params.items() if key not in ("welcome_text", "notice_text")}
        url = f"{base_url}?{urlencode(params)}"
    return url


def _sample_session() -> Session:
    starts_at = (timezone.localtime() + timedelta(days=3)).replace(
        hour=14, minute=0, second=0, microsecond=0
    )
    return Session(
        title="Spielnachmittag",
        place="Gemeinschaftsraum",
        starts_at=starts_at,
        ends_at=starts_at.replace(hour=16),
        fee_text="CHF 5",
        max_people=20,
        public_id="preview",
    )


def preview_context(theme, mode: str) -> dict:
    """What ``signups/session_detail.html`` needs, for a sample session."""
    return {
        "session": _sample_session(),
        "state": "open",
        "places_left": 7,
        "places_taken": 13,
        "capacity_percent": 65,
        "form": SignupForm(),
        "send_error": None,
        "theme": theme,
        "theme_css": theme.css_for_mode(mode, text=True),
        "preview_mode": mode,
        "club_name": theme.club_name,
    }


def home_preview_context(theme, mode: str) -> dict:
    """What ``signups/home.html`` needs: the real first three upcoming sessions, and the
    spotlight when the ticked session is one of them (Ruling 470). With the box ticked, their
    month overview, made as the home page makes it (Ruling 912)."""
    now = timezone.now()
    rows = upcoming_sessions(now, limit=3)
    overview = month_overview(rows, timezone.localtime(now).date()) if theme.month_overview else None
    spotlight, sessions = pick_spotlight(rows, now)
    return {
        "spotlight": spotlight,
        "sessions": sessions,
        # The labels the cards draw, three a card (Rulings 2024, 2062, 2068).
        "has_signs": any_mark(*(drawn_labels(row[0].categories.all(), card=True) for row in sessions)),
        "overview": overview,
        "theme": theme,
        "theme_css": theme.css_for_mode(mode, text=True),
        "preview_mode": mode,
        "club_name": theme.club_name,
    }


@require_safe
@xframe_options_sameorigin
def preview_view(request):
    appearance = preview_appearance(request.GET)
    theme = theme_from(appearance)
    theme = replace(theme, logo_url=_logo_url(theme, request.GET))
    cover = request.GET.get("cover")
    if cover == "none":
        theme = replace(theme, cover=None)
    elif cover == "new":
        # The chosen file never reaches the server: the editor's script puts it in. It sits as
        # the form says, as a saved cover would (Ruling 1440e).
        position = COVER_POSITIONS.get(appearance.cover_focus, COVER_POSITIONS["middle"])
        theme = replace(theme, cover=Cover(BLANK, BLANK, 640, 240, 640, 240, position,
                                           style=cover_style_of(appearance), tint=cover_tint_of(appearance)))
    mode = "dark" if request.GET.get("mode") == "dark" else "light"
    if theme.mode in ("light", "dark"):
        mode = theme.mode  # each preview shows what a device in its mode gets (Ruling 656)
    if request.GET.get("page") == "session":
        return render(request, "signups/session_detail.html", preview_context(theme, mode))
    return render(request, "signups/home.html", home_preview_context(theme, mode))


@require_safe
@xframe_options_sameorigin
def email_preview_view(request):
    """The confirmation email for a sample sign-up, with links that go nowhere."""
    theme = theme_from(preview_appearance(request.GET))
    context = {
        "session": _sample_session(),
        "signup": Signup(name="Anna", adults=2, children=1),
        "urls": SignupUrls("#", "#", "#"),
        "club_name": theme.club_name,
    }
    with translation.override(settings.LANGUAGE_CODE):
        _subject, html = render_html_email(CONFIRM, context, theme, _logo_url(theme, request.GET))
    return HttpResponse(html.strip())


@admin.register(Appearance)
class AppearanceAdmin(admin.ModelAdmin):
    form = AppearanceForm
    readonly_fields = ["current_logo", "current_heading_font", "cover_previews", "home_screen_icons", "look_code"]
    save_on_top = True

    def get_queryset(self, request):
        # Pictures are served by their own views; the editor only needs their types and sizes.
        return super().get_queryset(request).defer(*BLOB_FIELDS)

    def get_form(self, request, obj=None, **kwargs):
        """The form of the page: a style or plan field the page does not show is left out, so it
        can never refuse a post with an error no one sees (Ruling 972)."""
        fields = kwargs.pop("fields", None) or flatten_fieldsets(self.get_fieldsets(request, obj))
        form = super().get_form(request, obj, fields=fields, **kwargs)
        hidden = {name: None for name in OPTIONAL_FIELDS if name not in fields}
        return type(form)(form.__name__, (form,), hidden) if hidden else form

    def get_fieldsets(self, request, obj=None):
        has_logo = obj is not None and bool(obj.logo_type)
        has_cover = obj is not None and bool(obj.cover_width)
        has_font = obj is not None and bool(obj.heading_font_type)
        if self.has_change_permission(request, obj):
            logo = ["logo_upload"]
            if has_logo:
                logo = ["current_logo", "logo_upload", "remove_logo"]
            # The club's own font right after the font for headings, as the logo's fields (Ruling 5028).
            heading_file = ["heading_font_upload"]
            if has_font:
                heading_file = ["current_heading_font", "heading_font_upload", "remove_heading_font"]
            cover = ["cover_upload", "cover_focus", "cover_style", "cover_tint"]  # Rulings 1422, 1801
            if has_cover:
                cover = ["cover_previews", *cover, "remove_cover"]
            # Ruling 401: the tick boxes only when there is a style to remove. The planning
            # fields with a style to plan; their tick boxes whenever a plan is kept, even with
            # no style left, so a plan can always be removed (Ruling 834).
            has_styles = SavedStyle.objects.exists()
            has_plans = PlannedLook.objects.filter(ends_on__gte=timezone.localdate()).exists()
            # The look's code first, then the field that takes one over (Ruling 875).
            styles = [
                "look_code", "apply_code", "save_style_as",
                *(["remove_styles", "plan_style", "plan_from", "plan_until"] if has_styles else []),
                *(["remove_plans"] if has_plans else []),
            ]
        else:
            # Viewing only: what members see, not a form's empty fields.
            logo = ["current_logo"] if has_logo else []
            heading_file = ["current_heading_font"] if has_font else []
            cover = ["cover_previews"] if has_cover else []
            # The styles are no field of the appearance: a read-only page cannot show them. The
            # code is how a committee member passes the look on (Rulings 863, 875).
            styles = ["look_code"]
        # One heading per section, the club first (Rulings 420, 421, 447). The icons show the
        # saved logo and name, so they follow them; the tick right after the logo's own fields
        # (Rulings 351, 448). The look's fields keep their order within a section (Ruling 422).
        fieldsets = [
            (_("Your club"), {"fields": ["club_name", *logo, "logo_alone", "home_screen_icons",
                                         "welcome_text", "welcome_style"]}),  # Ruling 2727
            (_("Notice"), {"fields": ["notice_text", "notice_until"]}),  # Ruling 490
            (_("Colours"), {"fields": ["accent", "second_colour", "background", "dark_mode"]}),
            # The headings' style right after their font (Ruling 4342), and their own file (Ruling 5028).
            (_("Letters"), {"fields": ["font", "heading_font", *heading_file, "heading_style", "text_size"]}),
            # The edge right after the pattern (Ruling 1701), the buttons right after the cards (Ruling 3931).
            (_("Shapes and header"), {"fields": ["corners", "card_style", "buttons", "motion", "celebrate", "header", "pattern", "edge"]}),  # Ruling 2827
            (_("Home page"), {"fields": ["layout", "month_overview", "session_tint"]}),  # Rulings 423, 900, 4233
        ]
        if cover:
            fieldsets.append((_("Cover picture"), {"fields": cover}))
        # After the cover's (Ruling 377), for editors and, read only, for viewers.
        fieldsets.append((_("Contact"), {"fields": ["contact_email", "links"]}))
        fieldsets.append((_("Your styles"), {"fields": styles}))
        return fieldsets

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        # Pillow can need a few seconds, and SQLite holds its write lock from the start of
        # Django's save transaction (inside the view below): process the upload first.
        upload = request.FILES.get("cover_upload") if request.method == "POST" else None
        if upload is not None and self.has_change_permission(request):
            upload.processed = process_upload(upload)
        return super().changeform_view(request, object_id, form_url, extra_context)

    @admin.display(description=_("Preview"))
    def cover_previews(self, obj):
        """The cover as visitors see it, from the small file; never reads the bytes."""
        cover = theme_from(obj).cover
        if cover is None:
            return ""
        frames = format_html_join(
            "",
            '<figure><div class="cover-frame cover-frame-{}">'
            '<img src="{}" alt="" width="{}" height="{}" style="object-position: {}"></div>'
            "<figcaption>{}</figcaption></figure>",
            (
                (name, cover.small_url, cover.small_width, cover.small_height,
                 cover.position, caption)
                for name, caption in (
                    ("wide", _("On wide screens")), ("phone", _("On phones")),
                )
            ),
        )
        return format_html(
            '<div class="cover-previews">{}</div>'
            '<p><a href="{}" target="_blank" rel="noopener">{}</a></p>',
            frames, reverse("home"), _("Open the home page"),
        )

    @admin.display(description=_("On the home screen"))
    def home_screen_icons(self, obj):
        """The saved iPhone and Android icons at phone size, cut as the phones cut them
        (Ruling 132)."""
        version = icons_version(theme_from(obj))
        caption = (
            '<figcaption style="color:var(--body-quiet-color);font-size:.8125rem;padding-top:4px">'
            "{}</figcaption></figure>"
        )
        iphone = format_html(
            '<figure style="margin:0">'
            '<img src="{}?v={}" alt="" width="60" height="60" '
            'style="display:block;border-radius:13px;box-shadow:0 0 0 1px var(--border-color)">'
            + caption,
            reverse("apple_touch_icon"), version, _("iPhone"),
        )
        # Launchers show at most the inner 80 % of the maskable square, in a circle: a 60 px
        # circle holding the 512 px picture at 75 px, moved up and left by 7.5 px.
        android = format_html(
            '<figure style="margin:0">'
            '<span style="display:block;width:60px;height:60px;border-radius:50%;overflow:hidden;'
            'box-shadow:0 0 0 1px var(--border-color)">'
            '<img src="{}?v={}" alt="" width="75" height="75" '
            'style="display:block;width:75px;height:75px;max-width:none;margin:-7.5px">'
            "</span>" + caption,
            reverse("app_icon", kwargs={"name": "maskable-512"}), version, _("Android"),
        )
        figures = format_html("{}{}", iphone, android)
        # The admin indents help beside a field; this one is inside the field.
        return format_html(
            '<div style="display:flex;flex-wrap:wrap;gap:24px;text-align:center">{}</div>'
            '<p class="help" style="margin:8px 0 0;padding:0">{}</p>',
            figures,
            _("How the club appears when members add the page to their phone's home screen. "
              "Shows the saved look."),
        )

    @admin.display(description=_("Code of this look"))
    def look_code(self, obj):
        """The saved look as a code to pass on (Rulings 863, 872, 875), read fresh from the row:
        never from ``obj``, which after a failed save carries the typed values. An input with no
        name, so nothing is posted, and an empty live region; look-code.js adds the Copy button
        before it and, for editors, follows the fields, in the words it finds here. A stored
        look this version cannot write has no code: a dash, and nothing to copy."""
        code = code_of(_stored_look() or _look_of(Appearance.load()))
        if not code:
            return "–"
        # «See it on a phone» (Rulings 1011, 1026): the saved code, which look-code.js keeps in
        # step with the fields from data-base; a new tab, so the edits stay.
        phone = reverse("admin:theming_appearance_phone") + "?code="
        # The admin indents help beside a field; this one is inside the field, as the icons' is.
        return format_html(
            '<div class="look-code-row"><input type="text" class="look-code" value="{}" readonly '
            'autocomplete="off" spellcheck="false" aria-label="{}" aria-describedby="look-code-help" '
            'data-look-fields="{}" data-copy="{}" data-copied="{}" data-select="{}" data-unsaved="{}" '
            'data-taken="{}" data-error="{}"><span role="status"></span></div>'
            '<p class="look-phone-row"><a class="look-phone" href="{}{}" data-base="{}" target="_blank" '
            'rel="noopener" aria-describedby="look-phone-new-tab">{}</a>'
            '<span id="look-phone-new-tab" class="visually-hidden">{}</span></p>'
            '<p class="help look-code-help" id="look-code-help">{}</p>',
            code,
            _("Code of this look"),
            " ".join(LOOK),
            _("Copy"),
            _("Copied"),
            _("Select the text and copy it"),
            _("Not saved yet."),
            _("Look taken over. Save to keep it."),
            _("The site cannot read this code. Please paste the whole code."),
            phone,
            quote(code, safe=""),
            phone,
            _("See it on a phone"),
            _("(opens in a new tab)"),
            _("With this code another club – or you on another site – can take over this look. "
              "It holds only colours and shapes, no names and no pictures."),
        )

    # Translators: the editor's line that names the club's uploaded font for the headings.
    @admin.display(description=_("Current font"))
    def current_heading_font(self, obj):
        """The stored font's name (Rulings 5008, 5027), autoescaped, and a line in the font: the
        editor's second style draws it (Ruling 5034)."""
        return format_html(
            '<span class="heading-font-name">{}</span><p class="heading-font-sample">{}</p>',
            obj.heading_font_name,
            # Translators: in the Appearance editor, a sample line written in the club's own heading font.
            _("Games afternoon for young and old"),
        )

    @admin.display(description=_("Current logo"))
    def current_logo(self, obj):
        return format_html(
            '<img src="{}" alt="{}" height="48">', theme_from(obj).logo_url, _("Current logo")
        )

    def get_urls(self):
        return [
            path(
                "phone/",
                self.admin_site.admin_view(self.phone),
                name="theming_appearance_phone",
            ),
            # The look on one sheet (Ruling 4121): GET and HEAD only.
            path(
                "sheet/",
                self.admin_site.admin_view(require_safe(self.sheet)),
                name="theming_appearance_sheet",
            ),
            path(
                "preview/",
                self.admin_site.admin_view(self.preview),
                name="theming_appearance_preview",
            ),
            path(
                "preview/email/",
                self.admin_site.admin_view(self.email_preview),
                name="theming_appearance_email_preview",
            ),
        ] + super().get_urls()

    def _require_view_or_change(self, request):
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied

    def preview(self, request):
        self._require_view_or_change(request)
        return preview_view(request)

    def email_preview(self, request):
        self._require_view_or_change(request)
        return email_preview_view(request)

    def phone(self, request):
        """«See it on a phone» (Rulings 1010, 1025): the QR code of a signed link to the look in
        ``?code=``, read forgivingly and written again, for anyone who may see the appearance. A
        code it cannot read is a 400 with round 52's sentence. Nothing is stored, and no cache
        keeps the page, since a link is in it."""
        self._require_view_or_change(request)
        try:
            code = code_of(read_look_code(request.GET.get("code", "")))
        except ValueError:
            code = ""
        context = {
            **self.admin_site.each_context(request),
            "title": _("See it on a phone"),
            "opts": Appearance._meta,
            "editor_url": reverse("admin:theming_appearance_change", args=[Appearance.load().pk]),
        }
        if code:
            token, until = make_token(code)
            link = preview_link(token)
            context.update(link=link, qr=qr_svg(link), when=when_words(until))
        response = render(request, "admin/theming/appearance/phone.html", context,
                          status=200 if code else 400)
        patch_cache_control(response, private=True, no_store=True)
        return response

    def sheet(self, request):
        """«Your look on one sheet» (Rulings 4121, 4122, 4129): the saved look, read fresh from the
        database (a look saved a second ago is on it; a plan and the address change nothing), as a
        stand-alone page to print, for anyone who may see the appearance."""
        self._require_view_or_change(request)
        appearance = Appearance.objects.defer(*BLOB_FIELDS).get_or_create(pk=1)[0]
        context = sheet_context(appearance)
        context["editor_url"] = reverse("admin:theming_appearance_change", args=[appearance.pk])
        return render(request, "admin/theming/appearance/sheet.html", context)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        self._require_view_or_change(request)
        appearance = Appearance.load()
        return redirect("admin:theming_appearance_change", appearance.pk)

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        preview_url = reverse("admin:theming_appearance_preview")
        look = _look_of(obj)  # never None: there is no add page
        can_change = self.has_change_permission(request, obj)
        # Each with its picture, drawn once per process; the dicts are built here, as their
        # labels are lazy (Rulings 2521, 2561).
        context["presets"] = [{**preset, "thumb": thumb}
                              for preset, thumb in zip(PRESETS, preset_thumbs(), strict=True)]
        # Fresh, as save_model reads it: a read between a save's cache clear and its commit
        # can put the replaced look back in the cache, which would hide it here (Ruling 153).
        saved = _stored_look() or _look_of(Appearance.load())
        # Never cached (Ruling 405); read once, by the form, whose plan choice shows them too.
        styles = context["adminform"].form.styles
        # Only those who may change the look see these two rows, so only for them are they
        # built, pictures and all (Rulings 2530, 2561).
        context["earlier_looks"] = earlier_looks_for_row(saved, styles) if can_change else []
        context["saved_styles"] = saved_styles_for_row(styles) if can_change else []
        # The feels, each pictured on the saved look (Rulings 4909, 4928), and the samples' colours of
        # the choices drawn as cards (Ruling 4924): for those who may change the look.
        context["feels"] = [{**feel, "thumb": look_thumb({**saved, **{name: feel[name] for name in FEEL_FIELDS}})}
                            for feel in FEELS] if can_change else []
        context["choice_colours"] = choice_colours(saved) if can_change else ""
        _note_a_left_out_pattern(context["adminform"].form, saved)
        _note_the_second_header(context["adminform"].form)
        _note_an_ended_notice(context["adminform"].form)
        # While a plan runs the families see it, not the look below: the editor says so to
        # those who edit it (Rulings 814, 837). The previews keep the club's own look.
        context["plan_notice"] = running_plan_notice() if can_change else ""
        # Tips for the page, about the saved look (Rulings 3301, 3321, 3323): a fresh row without its
        # pictures, never obj, which after a failed save carries the typed values. For editors only;
        # the sessions list is linked for those who may see it (change includes view).
        user = request.user
        context["look_tips"] = look_check(
            Appearance.objects.defer(*BLOB_FIELDS).get(pk=1), timezone.now(),
            sessions_link=user.has_perm("signups.view_session") or user.has_perm("signups.change_session"),
        ) if can_change else []
        email_url = reverse("admin:theming_appearance_email_preview")
        # After a failed save obj carries the typed values, so the first previews match the form.
        text = {"club_name": obj.club_name, "welcome_text": obj.welcome_text, "notice_text": obj.notice_text,
                "cover_focus": obj.cover_focus, "cover_style": obj.cover_style, "cover_tint": obj.cover_tint,
                "welcome_style": obj.welcome_style, "session_tint": obj.session_tint,
                "logo_alone": "1" if obj.logo_alone else "0",
                "month_overview": "1" if obj.month_overview else "0"}
        # Each preview shows what a device in its mode gets; the one that shows the other mode's
        # page says so (Rulings 542, 656). Each page preview's heading holds its words for every
        # choice, and the editor's CSS shows the form's choice at once (Rulings 3001, 3021); the
        # words of the form's value are marked saved, for a viewer and a browser without :has.
        dark_mode = obj.dark_mode
        light_labels = [(choice, _("Light mode: shows the dark page") if choice == Appearance.DarkMode.ON
                         else _("Light mode"), choice == dark_mode) for choice in Appearance.DarkMode.values]
        dark_labels = [(choice, _("Dark mode: shows the light page") if choice == Appearance.DarkMode.OFF
                        else _("Dark mode"), choice == dark_mode) for choice in Appearance.DarkMode.values]
        context["previews"] = [
            {
                "mode": mode,
                "labels": labels,
                "label": next((words for _choice, words, saved in labels if saved), label),
                "title": title,
                "base_url": base_url,
                "url": _preview_src(base_url, {**look, **extra}),
                "css_class": css_class,
                "sandbox": sandbox,
            }
            for mode, labels, label, title, base_url, extra, css_class, sandbox in (
                ("light", light_labels, _("Light mode"), _("Preview, light mode"), preview_url,
                 {"mode": "light", "page": "home", **text}, "", None),
                ("dark", dark_labels, _("Dark mode"), _("Preview, dark mode"), preview_url,
                 {"mode": "dark", "page": "home", **text}, "", None),
                ("light", [], _("Email"), _("Preview, confirmation email"), email_url,
                 {"club_name": obj.club_name}, "appearance-preview-email", "allow-same-origin"),
            )
        ]
        context["dark_off"] = dark_mode == Appearance.DarkMode.OFF
        context["logo_url"] = theme_from(obj).logo_url
        context["has_cover"] = bool(obj.cover_width)
        # The stored font for the sample, chosen or not (Ruling 5034): its face under the address
        # the pages use, from the type and the version alone, never the bytes. The pages' own rule
        # with a number in the address: nothing in it comes from the upload.
        face = ""
        if obj.heading_font_type:
            url = f"{reverse('brand_heading_font')}?v={version_of(obj.updated_at)}"
            face = mark_safe(own_font_face_css(url))
        context["heading_font_face"] = face
        cover = theme_from(obj).cover
        context["cover_small_url"] = cover.small_url if cover else ""
        return super().render_change_form(request, context, add, change, form_url, obj)

    def save_model(self, request, obj, form, change):
        # The stored look, fresh from the database (never the cache): the one being replaced.
        stored = _stored_look()
        new = _look_of(obj)
        outgoing = stored is not None and _look_changed(stored, new)
        super().save_model(request, obj, form, change)
        if outgoing:
            record_earlier_look(stored, new, timezone.now())
        # From the saved look, in the same transaction; not a change of look (Rulings 394, 399).
        saved_name, removed = form.save_styles(obj)
        for name in removed:
            messages.success(request, _("Style “%(name)s” removed.") % {"name": name})
        if saved_name:
            messages.success(request, _("Style “%(name)s” saved.") % {"name": saved_name})
        if form.style_refused:
            messages.warning(request, _(
                "There was no room for the style “%(name)s”: six styles are kept. "
                "Remove one and save it again."
            ) % {"name": form.style_refused})
        # Then the plans, from the styles as they now stand (Ruling 834); not a change of look
        # either, so no earlier look (Ruling 815).
        planned_name, plans_removed = form.save_plans()
        if plans_removed:
            messages.success(request, _("Plans removed: %(names)s.") % {"names": ", ".join(plans_removed)})
        if planned_name:
            messages.success(request, _("Plan “%(name)s” saved.") % {"name": planned_name})
        if form.plan_refused:
            messages.warning(request, _(
                "The style “%(name)s” was not planned: the plans or styles changed meanwhile. "
                "Check them and plan it again."
            ) % {"name": form.plan_refused})
        if form.own_font_missing:  # Ruling 5028: «Your own font» without a file
            messages.info(request, _(
                # Translators: a message after saving the editor when «Your own font» was chosen (for
                # example by a pasted code) but no font file is stored.
                "No font of your own is stored. The headings therefore appear in the font of the text."
            ))
        look_changed = {"accent", "background"} & set(form.changed_data)
        if look_changed and theme_from(obj).light.adjusted:
            messages.info(
                request,
                _("Your colour was made a little darker for links, so that text stays readable."),
            )
