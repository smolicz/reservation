"""The look on one sheet (round 86, Rulings 4101-4149): the saved look's colours, fonts, logo and
shapes on one A4 page, for flyers, posters and pictures made elsewhere. Pure: every figure comes
from the theme of the saved row (``theme_from``), the palettes' own colours, never a CSS string
parsed back; the view adds only the request."""
import math
from dataclasses import dataclass, field
from decimal import Decimal

from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.text import slugify
from django.utils.translation import gettext as _
from django.utils.translation import pgettext

from theming.icons import icons_version
from theming.logo import logo_size
from theming.models import LOOK, Appearance, PlannedLook
from theming.palette import BLACK, INK, TEXT_MIN, UI_MIN, WHITE, _luminance, contrast
from theming.plans import plan_for
from theming.theme import FONT_FACES, FONT_STACKS, RADII, Theme, theme_from
from theming.thumbs import look_thumb

# Where each font that comes with the site can be had as installable files (Ruling 4141): the
# project's address as the first line of its licence file (theming/static/theming/fonts/
# <stem>-OFL.txt) gives it, and a test holds each to that line. Nothing else is known.
FONT_SOURCES = {
    "rounded": {"page": "https://github.com/googlefonts/nunito"},
    "classic": {"page": "https://github.com/googlefonts/literata"},
    "modern": {"page": "https://github.com/erikdkennedy/figtree"},
    "legible": {"page": "https://github.com/googlefonts/atkinson-hyperlegible-next"},
}
# The size steps of signups/static/signups/site.css (Rulings 4126, 4151a), in rem: h1 is
# clamp(1.6rem, 5vw, 2.1rem) at weight 750, h2 1.25rem at 700, the body's text 1.0625rem. A test
# reads each from its own rule there, so a change fails rather than the sheet telling an old size.
HEADING_REM, HEADING_PHONE_REM, SUBHEADING_REM, TEXT_REM = 2.1, 1.6, 1.25, 1.0625
# Round 88's heading styles (Ruling 4347) as signups/static/signups/headings.css sets them, in rem:
# the page title's size, its size on phones and the subheading's, all at weight 800. A test reads
# them from that file too. Standard keeps site.css's steps above.
HEADING_STYLE_REM = {"large": (2.8, 1.75, 1.5), "capitals": (1.75, 1.25, 1.0625)}
ROOT_PX = 16
LARGER = 1.125  # Theme.text_size "larger": html{font-size:112.5%}
# The logo's types as the upload takes them, with the extension a download gets.
LOGO_FILES = {"image/png": ("PNG", "png"), "image/jpeg": ("JPEG", "jpg"), "image/webp": ("WebP", "webp")}
# The contrast grid's marks (Ruling 4125): a word and a mark, never colour alone.
MARKS = {"good": "\u2713", "large": "~", "weak": "\u2717"}
# The pattern tiles' sizes as site.css draws them on the band (a test reads them there).
PATTERN_TILES = {"dots": "24px 24px", "waves": "48px 32px", "confetti": "48px 48px"}


def _px(rem: float, larger: bool = False) -> int:
    """``rem`` in whole pixels at the usual root, an eighth more with larger text (half up)."""
    return math.floor(rem * ROOT_PX * (LARGER if larger else 1) + 0.5)


def truncated(ratio: float) -> Decimal:
    """A contrast ratio cut, never rounded, to one decimal (Ruling 4125): 4.49 is 4.4."""
    return Decimal(math.floor(ratio * 10)) / 10


def level(ratio: float) -> str:
    """"good" from 4.5:1, "large" (large text only) from 3:1, else "weak"."""
    return "good" if ratio >= TEXT_MIN else "large" if ratio >= UI_MIN else "weak"


def level_words(key: str) -> str:
    # Translators: on «Your look on one sheet», a pair of text and background colours that reads well (4.5:1 and more).
    good = _("good")
    # Translators: on «Your look on one sheet», a pair of colours that reads only for large text (3:1 to 4.5:1).
    large = _("large text only")
    # Translators: on «Your look on one sheet», a pair of colours that does not read well (below 3:1).
    weak = _("too weak")
    return {"good": good, "large": large, "weak": weak}[key]


@dataclass(frozen=True)
class Pair:
    """A text colour on a background as the sheet prints it: the ratio cut to one decimal, its
    level, mark and word."""
    text: str
    background: str

    @property
    def exact(self) -> float:
        return contrast(self.text, self.background)

    @property
    def ratio(self) -> Decimal:
        return truncated(self.exact)

    @property
    def level(self) -> str:
        return level(self.exact)

    @property
    def mark(self) -> str:
        return MARKS[self.level]

    @property
    def word(self) -> str:
        return level_words(self.level)


@dataclass
class Swatch:
    """One colour on the sheet: ``colour`` is what the pages draw, ``on`` the text that goes on it
    (None for a colour used as text or lines), ``fill`` the block's own colour when it is not
    ``colour`` and ``line`` a line round it (an outlined button: the card, the line in the code),
    ``caption`` a short line under the role, ``extras`` (label, colour) pairs named with it,
    ``notes`` why it is not the colour as chosen, and ``bar`` the phone's sign-up bar under tinted or
    outlined buttons: its words, its colour and its text's colour (Ruling 4761e)."""
    key: str
    role: str
    colour: str
    on: str | None = None
    fill: str | None = None
    line: str | None = None
    caption: str = ""
    extras: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    stripe: str | None = None  # the header's pattern tone, drawn on the block
    subs: list = field(default_factory=list)  # small swatches of its own: the page's glows
    dark: bool = False  # one of the dark pages' colours (Ruling 4151h)
    bar: tuple | None = None

    @property
    def block(self) -> str:
        return self.fill or self.colour

    @property
    def hex(self) -> str:
        return self.colour.upper()

    @property
    def rgb(self) -> str:
        return ", ".join(str(int(self.colour[i:i + 2], 16)) for i in (1, 3, 5))

    @property
    def extra_codes(self) -> list:
        return [(label, colour.upper()) for label, colour in self.extras]

    @property
    def bar_codes(self) -> tuple:
        """The bar's line as the sheet prints it: its words, its colour's code, «Text on it» and its
        text's code (Ruling 4761e)."""
        words, colour, on = self.bar
        return words, colour.upper(), text_on_it(), on.upper()

    @property
    def copy_name(self) -> str:
        """Its Copy button's name for screen readers: the code and the role (Ruling 4130), and
        for the dark pages' colours the section, so no two buttons read alike (Ruling 4151h)."""
        names = {"code": self.hex, "role": self.role}
        if self.dark:
            # Translators: on «Your look on one sheet», the name of a Copy button among the dark pages' colours, for screen readers: %(code)s is a colour code such as #121719, %(role)s what it is used for.
            return _("Copy %(code)s (%(role)s, dark screens)") % names
        # Translators: on «Your look on one sheet», the name of a Copy button for screen readers: %(code)s is a colour code such as #1F6F5C, %(role)s what it is used for.
        return _("Copy %(code)s (%(role)s)") % names


def _nudged(drawn: str, chosen: str) -> str | None:
    """Why ``drawn`` is not ``chosen``, for a background whose text needed it: darker or lighter,
    or None when they are the same."""
    if drawn == chosen:
        return None
    if _luminance(drawn) < _luminance(chosen):
        # Translators: on «Your look on one sheet», under a colour the pages draw a little darker than the club chose.
        return _("Made darker so the text on it stays readable.")
    # Translators: on «Your look on one sheet», under a colour the pages draw a little lighter than the club chose.
    return _("Made lighter so the text on it stays readable.")


def button_swatch(theme: Theme, palette, key: str = "buttons") -> Swatch:
    """The main buttons in ``palette`` as round 84's style draws them (Ruling 4123): filled and
    bold the club colour with its text, tinted the tint with its words, outlined a line round the
    card with the words. Every style names its words' colour (Ruling 4151f)."""
    # Translators: on «Your look on one sheet», the colour of the families' main buttons (Sign up and the like).
    role = _("Buttons")
    style = Appearance.ButtonStyle(theme.buttons).label if theme.buttons != "filled" else ""
    colours = theme.button_colours(palette)
    if colours is None:
        return Swatch(key, role, palette.accent, on=palette.on_accent, caption=str(style),
                      extras=[(text_on_it(), palette.on_accent)])
    tint, _hover, ink = colours
    if theme.buttons == "tinted":
        return Swatch(key, role, tint, on=ink, caption=str(style), extras=[(text_on_it(), ink)])
    return Swatch(key, role, palette.edge, on=ink, fill=palette.card, line=palette.edge,
                  caption=str(style), extras=[(text_on_it(), ink)])


def button_pair(theme: Theme, palette) -> Pair:
    """The words on the main button and what they sit on, as the pages draw them."""
    colours = theme.button_colours(palette)
    if colours is None:
        return Pair(palette.on_accent, palette.accent)
    tint, _hover, ink = colours
    return Pair(ink, tint if theme.buttons == "tinted" else palette.card)


def phone_bar(theme: Theme, palette) -> tuple | None:
    """The phone's sign-up bar is always filled (Ruling 4704): where the buttons are tinted or
    outlined, their swatch says so with the bar's colours in ``palette``, the club colour and its
    text (Ruling 4761e). None for filled and bold buttons, which are the bar's colours already."""
    if theme.buttons not in ("tinted", "outlined"):
        return None
    # Translators: on «Your look on one sheet», under the buttons' colour when they are tinted or outlined: the sign-up button that stays at the bottom of a phone's screen is always drawn filled in the club colour. The two colour codes it uses follow.
    return _("On phones the sign-up button at the foot of the screen is always filled."), palette.accent, palette.on_accent


def text_on_it() -> str:
    # Translators: on «Your look on one sheet», under a colour swatch: the colour of the text that goes on it, then its code.
    return _("Text on it")


def light_swatches(theme: Theme) -> list[Swatch]:
    """The light look's colours in the order of Ruling 4123: the club colour as chosen, the
    buttons, the links, the outlines, the header, the second colour, the page (and its glows),
    the cards, the text, the quiet text, the lines."""
    light, chosen = theme.light, theme.accent_colour
    darker = _nudged(light.accent, chosen)
    # Translators: on «Your look on one sheet», the club colour exactly as the organiser picked it.
    swatches = [Swatch("chosen", _("Club colour as chosen"), chosen,
                       on=WHITE if contrast(WHITE, chosen) >= contrast(INK, chosen) else INK)]
    buttons = button_swatch(theme, light)
    if theme.buttons in ("filled", "bold") and darker:
        buttons.notes.append(darker)
    if theme.mode != "dark":  # the pages' bar; with dark mode always on, under the dark buttons
        buttons.bar = phone_bar(theme, light)
    swatches.append(buttons)
    # Translators: on «Your look on one sheet», the club colour as the pages use it for links and words.
    links = Swatch("links", _("Links and words in the club colour"), light.link)
    if light.link != chosen:
        # Translators: on «Your look on one sheet», under the links' colour when the pages draw it darker than the club chose.
        links.notes.append(_("Made darker so it stays readable as text on the page."))
    swatches.append(links)
    # Translators: on «Your look on one sheet», the colour of the lines round buttons and date tiles.
    swatches.append(Swatch("outlines", _("Outlines"), light.edge))
    header = Swatch("header", _("Header"), light.header, on=light.on_header,
                    caption=str(Appearance.Header(theme.header).label),
                    extras=[(text_on_it(), light.on_header)])
    if theme.header == "colour" and darker:
        header.notes.append(darker)
    elif theme.header == "second":
        note = _nudged(light.header, theme.second_colour)
        if note:
            header.notes.append(note)
    if theme.pattern != "none" and light.pattern != light.header:
        header.stripe = light.pattern
        header.extras.append((_("Pattern"), light.pattern))
    swatches.append(header)
    if theme.has_second:
        second = Swatch("second", _("Second colour"), light.second, on=light.on_second,
                        # Translators: on «Your look on one sheet», under the second colour: the colour of the line round its date tiles, then its code.
                        extras=[(text_on_it(), light.on_second), (_("Outline"), light.second_edge)])
        note = _nudged(light.second, theme.second_colour)
        if note:
            second.notes.append(note)
        swatches.append(second)
    # Translators: on «Your look on one sheet», the colour of the page behind the cards.
    page = Swatch("page", _("Page background"), light.bg, on=light.text)
    if theme.grain:
        # Translators: on «Your look on one sheet», under the page background when the club chose «Paper».
        page.notes.append(_("With a fine paper grain."))
    if theme.glow and light.glow_a:
        # The glows as two small swatches of the page's own (Rulings 4123, 4129): a row less on A4.
        page.subs = [
            # Translators: on «Your look on one sheet», the soft glow's colour at the top left of the page.
            Swatch("glow-a", _("Glow, left"), light.glow_a),
            # Translators: on «Your look on one sheet», the soft glow's colour at the top right of the page.
            Swatch("glow-b", _("Glow, right"), light.glow_b),
        ]
    swatches.append(page)
    swatches.append(Swatch("cards", _("Cards"), light.card, on=light.text))
    # Translators: on «Your look on one sheet», the colour of the text.
    swatches.append(Swatch("text", _("Text"), light.text))
    # Translators: on «Your look on one sheet», the colour of quieter text, such as dates and hints.
    swatches.append(Swatch("muted", _("Quiet text"), light.muted))
    # Translators: on «Your look on one sheet», the colour of thin lines and the borders of fields.
    swatches.append(Swatch("border", _("Lines and borders"), light.border))
    if drawn_as_chosen(theme):
        # Translators: on «Your look on one sheet», under the club colour when the pages never change it.
        swatches[0].notes.append(_("The pages draw this colour as chosen."))
    return swatches


def drawn_as_chosen(theme: Theme) -> bool:
    """Every page draws the club colour as chosen (Ruling 4123): the buttons and the links in
    light, and on dark pages, where there are any, the dark buttons and links."""
    drawn = {theme.light.accent, theme.light.link}
    if theme.mode != "light":
        drawn |= {theme.dark.accent, theme.dark.link}
    return drawn == {theme.accent_colour}


def dark_swatches(theme: Theme) -> list[Swatch]:
    """The dark look (Rulings 4123, 4131): the page, the cards, the text, the buttons, the links,
    the header and the second colour, each a small chip. None when dark mode is off."""
    if theme.mode == "light":
        return []
    dark, chosen = theme.dark, theme.accent_colour
    # Translators: on «Your look on one sheet», under a colour the dark pages draw lighter than the club chose.
    lighter = _("Made lighter for dark pages.")
    buttons = button_swatch(theme, dark, "dark-buttons")
    if theme.buttons in ("filled", "bold") and dark.accent != chosen:
        buttons.notes.append(lighter)
    if theme.mode == "dark":  # the pages are these: the bar under their buttons (Ruling 4761e)
        buttons.bar = phone_bar(theme, dark)
    links = Swatch("dark-links", _("Links and words in the club colour"), dark.link)
    if dark.link != chosen:
        links.notes.append(lighter)
    chips = [
        Swatch("dark-page", _("Page background"), dark.bg, on=dark.text),
        Swatch("dark-cards", _("Cards"), dark.card, on=dark.text),
        Swatch("dark-text", _("Text"), dark.text),
        buttons,
        links,
        Swatch("dark-header", _("Header"), dark.header, on=dark.on_header),
    ]
    if theme.has_second:
        chips.append(Swatch("dark-second", _("Second colour"), dark.second, on=dark.on_second))
    for chip in chips:
        chip.dark = True
    return chips


def dark_pairs(theme: Theme) -> list[tuple[str, Pair]]:
    """The dark pages' own pairs, one line each (Ruling 4125): the text on the page, the words on
    the buttons, the words on the header."""
    if theme.mode == "light":
        return []
    dark = theme.dark
    return [
        (_("Page background"), Pair(dark.text, dark.bg)),
        (_("Buttons"), button_pair(theme, dark)),
        (_("Header"), Pair(dark.on_header, dark.header)),
    ]


def contrast_grid(theme: Theme) -> dict:
    """«Text on colour» (Rulings 4125, 4129a): the light backgrounds the pages draw (the page, the
    cards, the club colour, the second colour) and the club colour as chosen when the pages draw
    it otherwise, against the page text, the club-colour text, white and dark. The header's band
    is always one of them (the cards' white, the club colour or the second colour), so it has no
    row of its own. A cell of one colour on itself is left out; the pairs the site uses on a row
    are marked."""
    light = theme.light
    columns = [
        # Translators: on «Your look on one sheet», a column of the contrast table: the pages' text colour.
        ("text", _("Page text"), light.text),
        # Translators: on «Your look on one sheet», a column of the contrast table: text in the club colour, as links are.
        ("link", _("Club-colour text"), light.link),
        # Translators: on «Your look on one sheet», a column of the contrast table: white text.
        ("white", _("White"), WHITE),
        # Translators: on «Your look on one sheet», a column of the contrast table: very dark (nearly black) text.
        ("dark", _("Dark"), INK),
    ]
    # Each row with the text colours the pages write on it: on the page and the cards the text
    # and the links in the club colour (Ruling 4151e).
    rows = [
        ("page", _("Page background"), light.bg, (light.text, light.link)),
        ("cards", _("Cards"), light.card, (light.text, light.link)),
        ("accent", _("Club colour"), light.accent, (light.on_accent,)),
    ]
    if theme.has_second:
        rows.append(("second", _("Second colour"), light.second, (light.on_second,)))
    if theme.accent_colour != light.accent:
        rows.append(("chosen", _("Club colour as chosen"), theme.accent_colour, ()))
    grid = []
    for key, role, background, used in rows:
        cells = []
        for _column, _label, text in columns:
            if text == background:
                cells.append(None)
                continue
            cells.append({"pair": Pair(text, background), "used": text in used})
        grid.append({"key": key, "role": role, "colour": background, "cells": cells})
    return {"columns": [(key, label, colour) for key, label, colour in columns], "rows": grid}


def font_rows(theme: Theme) -> list[dict]:
    """The text font and the heading font (Rulings 4126, 4141): one row when they are the same."""
    text = theme.font if theme.font in FONT_STACKS else "standard"
    heading = theme.heading_font if theme.heading_font in FONT_STACKS else "standard"
    if theme.heading_file:
        heading = Appearance.HeadingFont.OWN  # the club's own file (Ruling 5035): always a row of its own
    # Translators: on «Your look on one sheet», the font used for both the text and the headings.
    uses = [(_("Text and headings"), text, True, True)] if text == heading else [
        (_("Text"), text, True, False),
        # Translators: on «Your look on one sheet», the font used for the headings.
        (_("Headings"), heading, False, True),
    ]
    rows = []
    for use, key, as_text, as_heading in uses:
        if key == Appearance.HeadingFont.OWN:
            # Its stored name and the choice's label; no address and no licence: the sheet is for
            # print, and many web fonts' licences forbid it. The organiser has the file anyway.
            rows.append({"use": use, "key": key, "label": Appearance.HeadingFont.OWN.label,
                         "family": theme.heading_file_name, "own": True, "text": False, "heading": True,
                         "stack": "var(--heading-font, var(--font))"})
            continue
        face = FONT_FACES.get(key)
        row = {"use": use, "key": key, "label": Appearance.Font(key).label, "family": None,
               "text": as_text, "heading": as_heading,
               "stack": "var(--font)" if as_text else "var(--heading-font, var(--font))"}
        if face:
            page = FONT_SOURCES[key]["page"]
            row.update(family=face[0], page=page, page_text=page.removeprefix("https://"),
                       licence=static(f"theming/fonts/{face[1]}-OFL.txt"))
        rows.append(row)
    return rows


def font_sizes(theme: Theme) -> dict:
    """The size steps in pixels, those of the saved heading style (Rulings 4126, 4151a, 4347): the
    club's own text size on the main line; with Larger, the standard sizes under ``standard`` for
    the note."""
    heading, phone, subheading = HEADING_STYLE_REM.get(
        theme.heading_style, (HEADING_REM, HEADING_PHONE_REM, SUBHEADING_REM))
    larger = theme.text_size == "larger"
    sizes = {"heading": _px(heading, larger), "phone": _px(phone, larger),
             "subheading": _px(subheading, larger), "text": _px(TEXT_REM, larger)}
    if larger:
        sizes["standard"] = {"heading": _px(heading), "subheading": _px(subheading), "text": _px(TEXT_REM)}
    return sizes


def logo_facts(theme: Theme, appearance: Appearance) -> dict | None:
    """The logo as uploaded (Ruling 4127): its download name, format, pixel size and weight, and
    the three tiles' colours. None without a logo. The bytes are read alone, fresh."""
    if not theme.logo_url:
        return None
    data = Appearance.objects.filter(pk=appearance.pk).values_list("logo", flat=True).first()
    data = bytes(data) if data else b""
    kind, extension = LOGO_FILES.get(appearance.logo_type, ("", "png"))
    width, height = logo_size(data) or (0, 0)
    light = theme.light
    return {
        "url": theme.logo_url,
        "download": f"{file_stem(theme)}-logo.{extension}",
        "format": kind,
        "size": f"{width} \u00d7 {height} px, {max(1, round(len(data) / 1024))} KB",
        "page": light.bg,
        # The coloured band's plate is unconditional (site.css, Ruling 4032); without a coloured
        # header the tile shows the club colour as the buttons draw it.
        "band": light.header if theme.coloured_header else light.accent,
        "band_is_second": theme.header == "second",
        # The band as dark pages draw it, the logo on its plate where they put it (Ruling 4151b).
        "dark": theme.dark.header if theme.mode != "light" else None,
        "dark_plate": theme.logo_on_plate("dark"),
        # «… as on the pages» only where a tile shows a plate the pages show (Ruling 4151g).
        "plate_note": theme.logo_on_plate("light") or (theme.mode != "light" and theme.logo_on_plate("dark")),
    }


def file_stem(theme: Theme) -> str:
    return slugify(theme.club_name) or "club"


def icon_facts(theme: Theme) -> list[dict]:
    """The two home-screen icons a helper can use (Ruling 4127): 512 and Apple's 180 px."""
    version = icons_version(theme)
    stem = file_stem(theme)
    return [
        # Translators: on «Your look on one sheet», a download: the icon phones show on their home screen.
        {"url": f"{reverse('app_icon', kwargs={'name': 'icon-512'})}?v={version}", "label": _("Home-screen icon, 512 px"),
         "download": f"{stem}-icon-512.png", "size": 64},
        # Translators: on «Your look on one sheet», a download: the icon an iPhone shows on its home screen.
        {"url": f"{reverse('apple_touch_icon')}?v={version}", "label": _("iPhone, 180 px"),
         "download": f"{stem}-icon-180.png", "size": 60},
    ]


def card_props(theme: Theme) -> str:
    """The cards' line and shadow as the light pages write them (Ruling 4128): the one wrapper
    round ``Theme._card_props``, so the sheet never copies the card CSS."""
    return theme._card_props(theme.light)


def shapes(theme: Theme) -> dict:
    """The corners, the cards, the buttons and the header with its pattern and edge (Ruling 4128),
    each named by the editor's own words and drawn from the theme's values."""
    corners = next((key for key, value in RADII.items() if value == (theme.radius, theme.button_radius)), "soft")
    card_px, button_px = RADII[corners]
    # Translators: on «Your look on one sheet», how round the buttons' corners are with «Round» corners.
    button_words = _("fully round") if button_px == "999px" else button_px.replace("px", " px")
    pattern = theme.pattern if theme.pattern != "none" and theme.light.pattern != theme.light.header else "none"
    return {
        # Translators: on «Your look on one sheet»; %(corners)s is the corners' choice («Soft»), the others sizes such as «10 px».
        "corners": _("%(corners)s: cards %(card)s, buttons %(button)s") % {
            "corners": Appearance.Corners(corners).label, "card": card_px.replace("px", " px"),
            "button": button_words},
        "card_radius": card_px, "button_radius": button_px,
        "card_style": theme.card_style, "card_label": Appearance.CardStyle(theme.card_style).label,
        "card_props": card_props(theme),
        "buttons": theme.buttons, "buttons_label": Appearance.ButtonStyle(theme.buttons).label,
        "header": theme.header, "header_label": Appearance.Header(theme.header).label,
        "pattern": pattern,
        "pattern_label": Appearance.Pattern(pattern).label,
        "pattern_mask": static(f"theming/patterns/{pattern}.svg") if pattern != "none" else "",
        "edge": theme.edge,
        # Translators: on «Your look on one sheet», the header band's lower edge when it is a straight line.
        "edge_label": Appearance.Edge(theme.edge).label if theme.edge != "straight" else _("Straight edge"),
        "edge_mask": static(f"theming/edges/{theme.edge}.svg") if theme.edge != "straight" else "",
        "pattern_tile": PATTERN_TILES.get(pattern, ""),
        "button_css": button_css(theme),
    }


def button_css(theme: Theme) -> str:
    """The tinted and outlined sample button's colours, from ``Theme.button_colours``."""
    colours = theme.button_colours(theme.light)
    if colours is None:
        return ""
    tint, hover, ink = colours
    return f"--btn-tint:{tint};--btn-hover:{hover};--btn-ink:{ink};"


def running_plan(today) -> PlannedLook | None:
    """Today's plan, read fresh as the editor reads it (Ruling 4122)."""
    return plan_for(today, list(PlannedLook.objects.filter(ends_on__gte=today)))


def sheet_context(appearance: Appearance, today=None) -> dict:
    """Everything the sheet shows of ``appearance`` (the saved row, read fresh by the view)."""
    today = today or timezone.localdate()
    theme = theme_from(appearance)
    plan = running_plan(today)
    plan_note = ""
    if plan is not None:
        # Translators: on «Your look on one sheet» while a planned style is worn. %(date)s is the plan's last day.
        plan_note = _("Until %(date)s the site shows the style “%(name)s”. This sheet shows your own look.") % {
            "date": date_format(plan.ends_on, "DATE_FORMAT"), "name": plan.name}
    titles = {
        # Translators: on «Your look on one sheet», the heading over the light colours (pages, print and emails).
        "auto": (_("On the pages and on paper"), _("On dark screens")),
        "light": (_("On the pages and on paper"), ""),
        # Translators: on «Your look on one sheet», the heading over the light colours of a club whose pages are always dark.
        "dark": (_("On paper and in emails"), _("On the pages")),
    }[theme.mode]
    return {
        "theme": theme,
        "theme_css": theme.css_for_mode("light"),
        "today": date_format(today, "DATE_FORMAT"),
        "plan_note": plan_note,
        "thumb": look_thumb({name: getattr(appearance, name) for name in LOOK}),
        "light_title": titles[0],
        "dark_title": titles[1],
        "swatches": light_swatches(theme),
        "dark_swatches": dark_swatches(theme),
        "dark_pairs": dark_pairs(theme),
        "grid": contrast_grid(theme),
        "fonts": font_rows(theme),
        "sizes": font_sizes(theme),
        "headings": Appearance.HeadingStyle(theme.heading_style).label,  # Ruling 4347
        "logo": logo_facts(theme, appearance),
        "icons": icon_facts(theme),
        "shapes": shapes(theme),
        "words": {key: level_words(key) for key in MARKS},
        # Translators: on «Your look on one sheet», a sample line written in each of the club's fonts.
        "sample": _("Games afternoon for young and old"),
    }
