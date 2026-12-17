"""Round 86, the look on one sheet (Rulings 4101-4149, builder check 4121-4139).

docs/superpowers/specs/2026-12-17-the-look-on-one-sheet-design.md
"""
import pytest

from theming.models import Appearance
from theming.palette import BLACK, WHITE, button_tint
from theming.theme import DEFAULT_ACCENT, Theme, theme_from

pytestmark = pytest.mark.django_db


# ---- task 1: the theme keeps the chosen colour and names the buttons' colours (4123, 4142) ----

def test_the_theme_keeps_the_club_colour_as_chosen():
    assert Theme.__dataclass_fields__["accent_colour"].default == DEFAULT_ACCENT
    assert theme_from(Appearance()).accent_colour == "#1f6f5c"
    # Normalised as the pages read it: lower case, six digits.
    assert theme_from(Appearance(accent="#F2C400")).accent_colour == "#f2c400"
    assert theme_from(Appearance(accent="#abc")).accent_colour == "#aabbcc"
    # A row written outside save(): the default, as the palettes take it.
    assert theme_from(Appearance(accent="green")).accent_colour == DEFAULT_ACCENT


def test_the_chosen_colour_is_not_the_drawn_one():
    # Yellow: the button keeps it (ink on it), the link is made darker (4123).
    theme = theme_from(Appearance(accent="#f2c400"))
    assert theme.accent_colour == theme.light.accent == "#f2c400"
    assert theme.light.link != "#f2c400"


@pytest.mark.parametrize("background", ["plain", "glow", "paper"])
@pytest.mark.parametrize("buttons", ["filled", "tinted", "outlined", "bold"])
def test_the_buttons_colours_are_public(buttons, background):
    """Ruling 4142: round 84 left the tint, its hover and the words in a CSS string; the theme
    names them, and the string is written from them."""
    theme = theme_from(Appearance(accent="#e4572e", buttons=buttons, background=background))
    for palette, towards in ((theme.light, BLACK), (theme.dark, WHITE)):
        found = theme.button_colours(palette)
        if buttons in ("filled", "bold"):
            assert found is None
            assert theme._button_props(palette) == ""
        else:
            assert found == button_tint(palette, towards, background == "paper")
            tint, hover, ink = found
            assert theme._button_props(palette) == f"--btn-tint:{tint};--btn-hover:{hover};--btn-ink:{ink};"


# ---- task 2: the sheet's facts, worked out from the saved look (4122-4128, 4131, 4141) ----

import math  # noqa: E402
import re  # noqa: E402
from decimal import Decimal  # noqa: E402
from pathlib import Path  # noqa: E402

from django.utils import translation  # noqa: E402

from theming.look_sheet import (  # noqa: E402
    FONT_SOURCES, card_props, contrast_grid, dark_pairs, dark_swatches, font_rows, font_sizes,
    level, light_swatches, shapes, sheet_context, truncated,
)
from theming.palette import INK, contrast  # noqa: E402
from theming.theme import FONT_FACES, RADII  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# The looks of Ruling 4137: the default green, yellow with the club-colour header, a pale yellow
# on a tinted page, black with the club-colour header, grey, a second colour, the glow, paper,
# round 84's four button styles and round 85's second header.
LOOKS = {
    "green": {},
    "yellow": {"accent": "#f2c400", "header": "colour"},
    "pale": {"accent": "#ffeb3b", "background": "tinted"},
    "black": {"accent": "#000000", "header": "colour"},
    "grey": {"accent": "#808080"},
    "second": {"accent": "#e4572e", "second_colour": "#1d3557"},
    "glow": {"accent": "#a23b72", "second_colour": "#f2b705", "background": "glow"},
    "paper": {"accent": "#b4462b", "background": "paper", "buttons": "tinted"},
    "tinted": {"accent": "#e4572e", "buttons": "tinted", "header": "colour", "pattern": "dots"},
    "outlined": {"accent": "#1f4e8c", "buttons": "outlined", "dark_mode": "on"},
    "bold": {"accent": "#b4462b", "buttons": "bold", "card_style": "bold", "corners": "round"},
    "second header": {"accent": "#f2b705", "second_colour": "#1f4e8c", "header": "second",
                      "pattern": "waves", "edge": "wave"},
    "pale second": {"accent": "#1f6f5c", "second_colour": "#777777", "header": "second"},
    "always light": {"accent": "#1f6f5c", "dark_mode": "off"},
}


@pytest.fixture(autouse=True)
def english():
    """The facts' words in English; the installation's language is German."""
    with translation.override("en"):
        yield


def look(name: str) -> Appearance:
    return Appearance(**LOOKS[name])


def by_key(swatches) -> dict:
    return {swatch.key: swatch for swatch in swatches}


@pytest.mark.parametrize("name", LOOKS)
def test_the_light_colours_are_the_themes(name):
    theme = theme_from(look(name))
    light = theme.light
    found = by_key(light_swatches(theme))
    assert found["chosen"].colour == theme.accent_colour
    assert found["links"].colour == light.link
    assert found["outlines"].colour == light.edge
    assert (found["header"].colour, found["header"].on) == (light.header, light.on_header)
    assert found["page"].colour == light.bg
    assert found["cards"].colour == light.card
    assert (found["text"].colour, found["muted"].colour, found["border"].colour) == (light.text, light.muted, light.border)
    buttons = found["buttons"]
    if theme.buttons in ("filled", "bold"):
        assert (buttons.colour, buttons.on, buttons.block) == (light.accent, light.on_accent, light.accent)
    else:
        tint, _hover, ink = theme.button_colours(light)
        if theme.buttons == "tinted":
            assert (buttons.colour, buttons.on, buttons.block) == (tint, ink, tint)
        else:
            assert (buttons.colour, buttons.on, buttons.block, buttons.line) == (light.edge, ink, light.card, light.edge)
    if theme.has_second:
        second = found["second"]
        assert (second.colour, second.on) == (light.second, light.on_second)
        assert dict(second.extras)["Outline"] == light.second_edge
    else:
        assert "second" not in found
    assert ("glow-a" in found) == ("glow-b" in found) == theme.glow
    if theme.glow:
        assert (found["glow-a"].colour, found["glow-b"].colour) == (light.glow_a, light.glow_b)
    # In the order of Ruling 4123.
    assert list(found)[:5] == ["chosen", "buttons", "links", "outlines", "header"]
    assert list(found)[-4:] == ["cards", "text", "muted", "border"]
    # The codes as design tools write them, the channels as numbers.
    for swatch in found.values():
        assert swatch.hex == swatch.colour.upper() and re.fullmatch(r"#[0-9A-F]{6}", swatch.hex)
        assert swatch.rgb == ", ".join(str(int(swatch.colour[i:i + 2], 16)) for i in (1, 3, 5))


@pytest.mark.parametrize("name", LOOKS)
def test_the_dark_colours_are_the_themes(name):
    theme = theme_from(look(name))
    dark = theme.dark
    found = by_key(dark_swatches(theme))
    if theme.mode == "light":
        assert found == {} and dark_pairs(theme) == []
        return
    assert found["dark-page"].colour == dark.bg
    assert found["dark-cards"].colour == dark.card
    assert found["dark-text"].colour == dark.text
    assert found["dark-links"].colour == dark.link
    assert (found["dark-header"].colour, found["dark-header"].on) == (dark.header, dark.on_header)
    if theme.buttons in ("filled", "bold"):
        assert (found["dark-buttons"].colour, found["dark-buttons"].on) == (dark.accent, dark.on_accent)
    assert ("dark-second" in found) == theme.has_second
    pairs = dict(dark_pairs(theme))
    assert (pairs["Page background"].text, pairs["Page background"].background) == (dark.text, dark.bg)
    assert (pairs["Header"].text, pairs["Header"].background) == (dark.on_header, dark.header)


def notes(swatches) -> dict:
    return {swatch.key: swatch.notes for swatch in swatches if swatch.notes}


DARKER_BUTTON = "Made darker so the text on it stays readable."
DARKER_LINK = "Made darker so it stays readable as text on the page."
LIGHTER = "Made lighter for dark pages."
AS_CHOSEN = "The pages draw this colour as chosen."


def test_yellow_keeps_its_buttons_and_darkens_its_links():
    """Ruling 4123: the roles compared one by one, not Palette.adjusted (True for yellow)."""
    theme = theme_from(look("yellow"))
    assert theme.light.adjusted
    found = notes(light_swatches(theme))
    assert found == {"links": [DARKER_LINK]}
    # On dark pages it reads as it is.
    assert theme.dark.accent == theme.dark.link == "#f2c400" and notes(dark_swatches(theme)) == {}


def test_a_mid_tone_darkens_its_buttons_and_the_band():
    theme = theme_from(Appearance(accent="#cc5500", header="colour"))
    assert theme.light.accent != "#cc5500"
    found = notes(light_swatches(theme))
    assert found["buttons"] == [DARKER_BUTTON] and found["header"] == [DARKER_BUTTON]
    assert found["links"] == [DARKER_LINK]


def test_the_colour_as_chosen_where_every_page_draws_it():
    # Black: buttons and links as chosen in light; with dark mode off nothing else counts.
    theme = theme_from(Appearance(accent="#000000", dark_mode="off"))
    assert notes(light_swatches(theme)) == {"chosen": [AS_CHOSEN]}
    # With dark pages, black is lightened there: no «as chosen», the dark links say why.
    theme = theme_from(Appearance(accent="#000000"))
    assert "chosen" not in notes(light_swatches(theme))
    assert notes(dark_swatches(theme)) == {"dark-buttons": [LIGHTER], "dark-links": [LIGHTER]}
    # Green: its links stay, the dark pages lighten it.
    assert "chosen" not in notes(light_swatches(theme_from(Appearance())))


def test_a_second_colour_nudged_for_its_text_says_so():
    theme = theme_from(look("pale second"))
    assert theme.light.second == "#757575" != theme.second_colour
    found = notes(light_swatches(theme))
    assert found["second"] == [DARKER_BUTTON] and found["header"] == [DARKER_BUTTON]


def test_paper_and_the_pattern_are_named_with_their_swatch():
    theme = theme_from(look("paper"))
    assert by_key(light_swatches(theme))["page"].notes == ["With a fine paper grain."]
    theme = theme_from(look("tinted"))
    header = by_key(light_swatches(theme))["header"]
    assert header.stripe == theme.light.pattern != theme.light.header
    assert dict(header.extras)["Pattern"] == theme.light.pattern
    assert header.caption == "Club colour"
    assert by_key(light_swatches(theme_from(look("green"))))["header"].stripe is None


def test_the_header_is_named_as_the_pages_draw_it():
    """Ruling 4143: the effective header, so «second» without a second colour is the club colour."""
    for values, caption in (({}, "Light"), ({"header": "colour"}, "Club colour"),
                            ({"header": "second", "second_colour": "#1f4e8c"}, "Second colour"),
                            ({"header": "second"}, "Club colour")):
        assert by_key(light_swatches(theme_from(Appearance(**values))))["header"].caption == caption


# The contrast grid (Ruling 4125).

def test_ratios_are_cut_not_rounded():
    assert truncated(4.4999) == Decimal("4.4") and truncated(4.5) == Decimal("4.5")
    assert truncated(1.6612) == Decimal("1.6") and truncated(21.0) == Decimal("21")
    assert (level(4.4999), level(4.5), level(2.9999), level(3.0)) == ("large", "good", "weak", "large")


@pytest.mark.parametrize("name", LOOKS)
def test_every_cell_is_the_pairs_contrast(name):
    theme = theme_from(look(name))
    grid = contrast_grid(theme)
    colours = [colour for _key, _label, colour in grid["columns"]]
    assert [key for key, _label, _colour in grid["columns"]] == ["text", "link", "white", "dark"]
    assert len(grid["rows"]) <= 5
    for row in grid["rows"]:
        for colour, cell in zip(colours, row["cells"], strict=True):
            if colour == row["colour"]:
                assert cell is None
                continue
            pair = cell["pair"]
            assert (pair.text, pair.background) == (colour, row["colour"])
            assert float(pair.ratio) == math.floor(contrast(colour, row["colour"]) * 10) / 10
            assert pair.level == level(contrast(colour, row["colour"]))


def test_the_rows_and_the_pairs_the_site_uses():
    theme = theme_from(look("second"))
    rows = {row["key"]: row for row in contrast_grid(theme)["rows"]}
    assert list(rows) == ["page", "cards", "accent", "second"]
    used = {key: [cell["pair"].text for cell in row["cells"] if cell and cell["used"]] for key, row in rows.items()}
    light = theme.light
    assert used == {"page": [light.text], "cards": [light.text], "accent": [light.on_accent],
                    "second": [light.on_second]}
    # The cards are white: white on them is left out.
    assert rows["cards"]["cells"][2] is None


def test_the_colour_as_chosen_has_a_row_only_when_the_pages_draw_it_otherwise():
    assert "chosen" not in [row["key"] for row in contrast_grid(theme_from(look("yellow")))["rows"]]
    theme = theme_from(Appearance(accent="#cc5500"))
    rows = {row["key"]: row for row in contrast_grid(theme)["rows"]}
    assert rows["chosen"]["colour"] == "#cc5500" and not any(cell and cell["used"] for cell in rows["chosen"]["cells"])


def test_white_on_the_clubs_yellow_is_too_weak():
    theme = theme_from(look("yellow"))
    accent = {row["key"]: row for row in contrast_grid(theme)["rows"]}["accent"]
    assert accent["colour"] == "#f2c400"
    white = accent["cells"][2]["pair"]
    assert (str(white.ratio), white.level, white.word, white.mark) == ("1.6", "weak", "too weak", "\u2717")
    dark = accent["cells"][3]
    assert dark["used"] and dark["pair"].text == INK and dark["pair"].word == "good"


def test_the_header_never_needs_a_row_of_its_own():
    for name in LOOKS:
        theme = theme_from(look(name))
        rows = [row["colour"] for row in contrast_grid(theme)["rows"]]
        assert theme.light.header in rows, name


# The fonts (Rulings 4126, 4141).

def test_every_font_that_comes_with_the_site_has_its_source():
    assert FONT_SOURCES.keys() == FONT_FACES.keys()
    for key, (_family, stem, _weights) in FONT_FACES.items():
        licence = ROOT / f"theming/static/theming/fonts/{stem}-OFL.txt"
        first = licence.read_text(encoding="utf-8").splitlines()[0]
        assert FONT_SOURCES[key] == {"page": re.search(r"\((https://[^)]+)\)", first).group(1)}, key


def test_the_font_rows():
    rows = font_rows(theme_from(Appearance(font="modern", heading_font="classic")))
    assert [(row["use"], row["family"], str(row["label"])) for row in rows] == [
        ("Text", "Figtree", "Modern"), ("Headings", "Literata", "Classic")]
    assert rows[0]["page"] == "https://github.com/erikdkennedy/figtree"
    assert rows[0]["page_text"] == "github.com/erikdkennedy/figtree"
    assert rows[0]["licence"].endswith("/theming/fonts/figtree-OFL.txt")
    # The same font for both: one row.
    [row] = font_rows(theme_from(Appearance(font="rounded", heading_font="same")))
    assert (row["use"], row["family"], row["text"], row["heading"]) == ("Text and headings", "Nunito", True, True)
    # Standard: the device's own, nothing to fetch.
    [row] = font_rows(theme_from(Appearance()))
    assert row["family"] is None and "page" not in row and "licence" not in row


def test_the_sizes_are_site_css():
    css = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    assert "h1 { font-size: clamp(1.6rem, 5vw, 2.1rem); font-weight: 750;" in css
    assert "h2 { font-size: 1.25rem; font-weight: 700;" in css
    assert re.search(r"^body \{[^}]*font: 1rem/", css, re.M) or "font-size: 1rem" in css
    assert font_sizes(theme_from(Appearance())) == {"heading": 34, "phone": 26, "subheading": 20, "text": 16}
    larger = font_sizes(theme_from(Appearance(text_size="larger")))
    assert larger["larger"] == {"heading": 38, "subheading": 23, "text": 18}


# The shapes (Ruling 4128).

def test_the_shapes_are_the_themes():
    theme = theme_from(look("bold"))
    found = shapes(theme)
    assert (found["card_radius"], found["button_radius"]) == RADII["round"]
    assert found["corners"] == "Round: cards 18 px, buttons fully round"
    assert found["card_props"] == card_props(theme) == theme._card_props(theme.light) != ""
    assert str(found["buttons_label"]) == "Bold"
    found = shapes(theme_from(Appearance()))
    assert found["corners"] == "Soft: cards 10 px, buttons 10 px"
    assert (found["pattern"], found["pattern_label"], found["edge"], found["edge_label"]) == (
        "none", "No pattern", "straight", "Straight edge")
    found = shapes(theme_from(look("second header")))
    assert (found["pattern"], found["edge"]) == ("waves", "wave")
    assert found["pattern_mask"].endswith("/theming/patterns/waves.svg")
    assert found["edge_mask"].endswith("/theming/edges/wave.svg")


def test_the_drawn_patterns_and_edges_are_the_editors():
    for value in Appearance.Pattern.values:
        if value != "none":
            assert (ROOT / f"theming/static/theming/patterns/{value}.svg").exists()
            assert shapes(theme_from(Appearance(pattern=value, header="colour")))["pattern"] == value
    for value in Appearance.Edge.values:
        if value != "straight":
            assert (ROOT / f"theming/static/theming/edges/{value}.svg").exists()
            assert shapes(theme_from(Appearance(edge=value, header="colour")))["edge"] == value
    # The light header has no edge (Ruling 1702).
    assert shapes(theme_from(Appearance(edge="wave")))["edge"] == "straight"


def test_the_section_titles_follow_dark_mode():
    """Ruling 4131: auto, always light (no dark section), always dark (the pages are dark)."""
    titles = {mode: (sheet_context(Appearance(dark_mode=mode))["light_title"],
                     sheet_context(Appearance(dark_mode=mode))["dark_title"]) for mode in ("auto", "off", "on")}
    assert titles == {"auto": ("On the pages and on paper", "On dark screens"),
                      "off": ("On the pages and on paper", ""),
                      "on": ("On paper and in emails", "On the pages")}


def test_the_context_is_in_the_active_language():
    with translation.override("en"):
        assert sheet_context(Appearance())["today"]
