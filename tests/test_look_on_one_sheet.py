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
    # The glow's two colours, small, inside the page background's swatch (Ruling 4150).
    glows = by_key(found["page"].subs)
    assert list(glows) == (["glow-a", "glow-b"] if theme.glow else [])
    if theme.glow:
        assert (glows["glow-a"].colour, glows["glow-b"].colour) == (light.glow_a, light.glow_b)
    # In the order of Ruling 4123.
    assert list(found)[:5] == ["chosen", "buttons", "links", "outlines", "header"]
    assert list(found)[-4:] == ["cards", "text", "muted", "border"]
    # The codes as design tools write them, the channels as numbers.
    for swatch in [*found.values(), *glows.values()]:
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
    # On the page and the cards the pages write text and links in the club colour (Ruling 4151e).
    assert used == {"page": [light.text, light.link], "cards": [light.text, light.link],
                    "accent": [light.on_accent], "second": [light.on_second]}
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
    """Rulings 4126, 4151a: each step read from its own rule in site.css, the text from the body's
    (1.0625rem: 17 px, 19 px with Larger), not from any rule that happens to say 1rem."""
    from theming.look_sheet import HEADING_PHONE_REM, HEADING_REM, SUBHEADING_REM, TEXT_REM
    css = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    h1 = re.search(r"^h1 \{ font-size: clamp\(([\d.]+)rem, 5vw, ([\d.]+)rem\); font-weight: 750;", css, re.M)
    assert (float(h1.group(1)), float(h1.group(2))) == (HEADING_PHONE_REM, HEADING_REM)
    h2 = re.search(r"^h2 \{ font-size: ([\d.]+)rem; font-weight: 700;", css, re.M)
    assert float(h2.group(1)) == SUBHEADING_REM
    assert re.search(r"^body \{[^}]*font: 1\.0625rem/", css, re.M)
    assert TEXT_REM == 1.0625
    assert font_sizes(theme_from(Appearance())) == {"heading": 34, "phone": 26, "subheading": 20, "text": 17}
    # Larger: its sizes are the main line, the standard ones the note.
    assert font_sizes(theme_from(Appearance(text_size="larger"))) == {
        "heading": 38, "phone": 29, "subheading": 23, "text": 19,
        "standard": {"heading": 34, "subheading": 20, "text": 17}}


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


# ---- task 3: the page, its address, who may see it, the link (4121, 4122, 4127, 4129, 4130) ----

from datetime import timedelta  # noqa: E402
from html import unescape  # noqa: E402

from django.contrib.auth.models import Permission, User  # noqa: E402
from django.urls import resolve, reverse  # noqa: E402
from django.utils import timezone  # noqa: E402
from django.utils.formats import date_format  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, set_appearance  # noqa: E402
from tests.test_home_screen import logo_bytes  # noqa: E402
from theming.models import PlannedLook  # noqa: E402

URL = "/admin/theming/appearance/sheet/"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def staff(client, *codenames):
    user = User.objects.create_user("helper", password="unused", is_staff=True)
    user.user_permissions.add(*Permission.objects.filter(content_type__app_label="theming", codename__in=codenames))
    client.force_login(user)
    return client


def sheet(client, headers=EN, query="") -> str:
    response = client.get(URL + query, **headers)
    assert response.status_code == 200
    return response.content.decode()


def words(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def codes(html: str) -> dict:
    """Each swatch's code on the page, by its key: the text a helper selects or copies."""
    return {key: unescape(code) for key, code in re.findall(r'<code id="code-([\w-]+)">([^<]+)</code>', html)}


def with_logo(**values):
    data = logo_bytes((400, 200))
    return set_appearance(logo=data, logo_type="image/png", logo_height=200, **values), data


def test_the_address():
    assert reverse("admin:theming_appearance_sheet") == URL
    assert resolve(URL).url_name == "theming_appearance_sheet"  # not the admin's object catch-all


def test_anonymous_goes_to_the_admin_login(client):
    response = client.get(URL)
    assert response.status_code == 302 and response["Location"].startswith(reverse("admin:login"))


def test_staff_without_an_appearance_permission_gets_403(client):
    assert staff(client, "view_plannedlook").get(URL).status_code == 403


@pytest.mark.parametrize("codename", ["view_appearance", "change_appearance"])
def test_view_or_change_is_enough(client, codename):
    assert staff(client, codename).get(URL, **EN).status_code == 200


def test_get_and_head_only(admin_client):
    assert admin_client.post(URL).status_code == 405
    assert admin_client.head(URL).status_code == 200


@pytest.mark.parametrize("codename", ["view_appearance", "change_appearance"])
def test_the_editor_links_to_it_in_its_tools_row(client, codename):
    set_appearance()
    html = staff(client, codename).get(CHANGE_URL, **EN).content.decode()
    tools = html[html.index('<ul class="object-tools">'):]
    tools = tools[: tools.index("</ul>")]
    link = re.search(r'<a href="([^"]+)" target="_blank" rel="noopener" aria-describedby="look-sheet-new-tab">'
                     r"Look on one sheet</a>", tools)
    assert link and link.group(1) == URL
    assert '<span id="look-sheet-new-tab" class="visually-hidden">(opens in a new tab)</span>' in tools


def test_the_page_stands_alone(admin_client):
    html = sheet(admin_client)
    assert html.startswith("<!doctype html>") and '<html lang="en">' in html
    assert '<meta name="robots" content="noindex">' in html
    assert "<title>Your look on one sheet – " in html
    assert '<h1>Your look on one sheet</h1>' in html
    assert 'id="header"' not in html and "nav-sidebar" not in html  # not the admin's page
    # Back to the editor; the print button shown by the page's own script.
    assert f'<a href="{CHANGE_URL}">Back to the appearance</a>' in html
    assert '<button type="button" data-print hidden>Print</button>' in html
    # No script from elsewhere, and no address outside the site but the fonts' homes.
    assert "<script src" not in html
    outside = set(re.findall(r'https?://[^"\s<)]+', html))
    assert outside <= {source["page"] for source in FONT_SOURCES.values()}


def test_the_club_and_the_date_at_the_top(admin_client):
    set_appearance(club_name="Spielgruppe Sonnenberg")
    html = sheet(admin_client)
    today = timezone.localdate()
    assert '<p class="club">Spielgruppe Sonnenberg</p>' in html
    assert f"The saved look of Spielgruppe Sonnenberg as of {date_format(today, 'DATE_FORMAT')}." in words(html)
    assert "Changes you have not saved are not on this sheet." in words(html)
    with translation.override("de"):
        german = date_format(today, "DATE_FORMAT")
    assert german in words(sheet(admin_client, DE))


@pytest.mark.parametrize("name", LOOKS)
def test_the_codes_on_the_page_are_the_themes(admin_client, name):
    row = set_appearance(**{**{"accent": "#1f6f5c", "second_colour": "", "background": "plain",
                               "header": "light", "dark_mode": "auto", "buttons": "filled"}, **LOOKS[name]})
    theme = theme_from(Appearance.objects.get(pk=row.pk))
    html = sheet(admin_client)
    found = codes(html)
    expected = {swatch.key: swatch.hex for swatch in light_swatches(theme)}
    expected.update({sub.key: sub.hex for swatch in light_swatches(theme) for sub in swatch.subs})
    expected.update({swatch.key: swatch.hex for swatch in dark_swatches(theme)})
    assert found == expected
    assert found["chosen"].lower() == theme.accent_colour and found["links"].lower() == theme.light.link
    if theme.mode != "light":
        assert found["dark-page"].lower() == theme.dark.bg and found["dark-header"].lower() == theme.dark.header
    # Each code's channels beside it.
    for key, code in found.items():
        channels = ", ".join(str(int(code[i:i + 2], 16)) for i in (1, 3, 5))
        assert re.search(rf'id="code-{key}">{code}</code>.*?RGB {channels}', html, re.S), key
    # The light section's title, and the dark one where there is one (Ruling 4131).
    title = {"auto": "On the pages and on paper", "light": "On the pages and on paper", "dark": "On paper and in emails"}
    assert f"<h3>{title[theme.mode]}</h3>" in html
    dark_title = {"auto": "On dark screens", "light": None, "dark": "On the pages"}[theme.mode]
    assert ('id="dark-heading"' in html) == bool(dark_title)
    if dark_title:
        assert f'<h2 id="dark-heading">{dark_title}</h2>' in html
    else:
        assert "Dark mode is off: devices in dark mode get the light page too." in html


def test_the_yellow_sheet_darkens_the_links_not_the_buttons(admin_client):
    set_appearance(accent="#f2c400", header="colour")
    text = words(sheet(admin_client))
    assert DARKER_LINK in text and DARKER_BUTTON not in text and AS_CHOSEN not in text
    # White on the club's yellow, in the grid: too weak.
    row = re.search(r'<tr data-row="accent">(.*?)</tr>', sheet(admin_client), re.S).group(1)
    white = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)[2]
    assert "color:#ffffff;background:#f2c400" in white and words(white).startswith("1.6 ✗ too weak")


def test_black_without_dark_pages_is_drawn_as_chosen(admin_client):
    set_appearance(accent="#000000", dark_mode="off")
    assert AS_CHOSEN in words(sheet(admin_client))


def test_a_look_saved_a_moment_ago_is_on_the_sheet(admin_client):
    Appearance.load()  # cached as it was
    Appearance.objects.filter(pk=1).update(accent="#123456")  # saved behind the cache
    assert codes(sheet(admin_client))["chosen"] == "#123456"


def test_the_address_changes_nothing(admin_client):
    set_appearance(accent="#1f6f5c")
    html = sheet(admin_client, query="?accent=%23ff0000&code=look3/ff0000")
    assert codes(html)["chosen"] == "#1F6F5C" and "FF0000" not in html


def test_a_running_plan_is_named_and_the_clubs_own_look_shown(admin_client):
    set_appearance(accent="#1f6f5c")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today + timedelta(days=3), accent="#aa3300")
    html = sheet(admin_client)
    assert codes(html)["chosen"] == "#1F6F5C"
    assert re.search(r'<p class="plan">Until [^<]+ the site shows the style “Winter”. This sheet shows your own look.</p>', html)
    assert "As the site shows it today." in words(html)
    # Without one, neither.
    PlannedLook.objects.all().delete()
    html = sheet(admin_client)
    assert 'class="plan"' not in html and "As the site shows it today." not in html


def test_the_ratios_and_their_words(admin_client):
    set_appearance(accent="#e4572e", second_colour="#1d3557")
    html = sheet(admin_client)
    theme = theme_from(Appearance.objects.get(pk=1))
    grid = contrast_grid(theme)
    for row in grid["rows"]:
        cells = re.findall(r"<td[^>]*>(.*?)</td>", re.search(rf'<tr data-row="{row["key"]}">(.*?)</tr>', html, re.S).group(1), re.S)
        for cell, found in zip(row["cells"], cells, strict=True):
            if cell is None:
                assert found == "–"
                continue
            pair = cell["pair"]
            assert words(found).startswith(f"{pair.ratio:.1f} {pair.mark}")
            assert pair.word in words(found)
            assert ("used on your pages" in found) == cell["used"]
    # German writes the decimal comma (Ruling 4145).
    german = sheet(admin_client, DE)
    page = re.search(r'<tr data-row="page">(.*?)</tr>', german, re.S).group(1)
    first = grid["rows"][0]["cells"][0]["pair"].ratio
    assert f'<span class="ratio">{first:.1f}</span>'.replace(".", ",") in page


def test_the_fonts_on_the_page(admin_client):
    set_appearance(font="modern", heading_font="classic")
    html = sheet(admin_client)
    assert '<a href="https://github.com/erikdkennedy/figtree">github.com/erikdkennedy/figtree</a>' in html
    assert '<a href="/static/theming/fonts/literata-OFL.txt">Licence: SIL Open Font Licence 1.1</a>' in html
    assert "Text: Figtree" in words(html) and "Headings: Literata" in words(html)
    # The fonts' own faces are on the page, so the samples are drawn in them.
    assert '@font-face{font-family:"Figtree"' in html and '@font-face{font-family:"Literata"' in html
    assert "With the text size" not in words(html)
    assert "Heading: 34 px, bold (26 px on phones) Subheading: 20 px, bold Text: 17 px" in words(html)
    # Larger (Ruling 4151a): the club's own sizes first, the standard ones in the note.
    set_appearance(text_size="larger")
    text = words(sheet(admin_client))
    assert "Heading: 38 px, bold (29 px on phones) Subheading: 23 px, bold Text: 19 px" in text
    assert "With the text size “Standard”: heading 34 px, subheading 20 px, text 17 px." in text
    assert "“Larger”" not in text
    set_appearance(font="standard", heading_font="same")
    text = words(sheet(admin_client))
    assert "Text and headings: Standard" in text and "The device's own font. Nothing to install." in text
    assert "github.com" not in text


def test_the_logo_downloads_and_tiles(admin_client):
    with_logo(club_name="Spielgruppe Sonnenberg", header="colour", dark_mode="auto")
    Appearance.objects.filter(pk=1).update(logo_dark_plate=False)
    html = sheet(admin_client)
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    assert f'<a href="{theme.logo_url}" download="spielgruppe-sonnenberg-logo.png">' in html
    assert re.search(r"Download the logo \(PNG, 400 × 200 px, \d+ KB\)", words(html))
    tiles = re.findall(r'<div class="tile" style="background:(#\w+)">(.*?)</div>', html, re.S)
    # The dark one on the dark band (Ruling 4151b).
    assert [colour for colour, _img in tiles] == [theme.light.bg, theme.light.header, theme.dark.header]
    # On the coloured band always on the white plate, on dark pages too (Ruling 4151b).
    assert ['class="plate"' in img for _colour, img in tiles] == [False, True, True]
    # The logo link answers with the file.
    response = admin_client.get(theme.logo_url)
    assert response.status_code == 200 and response["Content-Type"] == "image/png"


def test_the_logo_on_the_light_header_and_without_dark_pages(admin_client):
    with_logo(header="light", dark_mode="off")
    html = sheet(admin_client)
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    tiles = re.findall(r'<div class="tile" style="background:(#\w+)">', html)
    assert tiles == [theme.light.bg, theme.light.accent]  # no dark tile
    assert "On the club colour" in words(html) and "On a dark page" not in words(html)
    with_logo(header="second", second_colour="#1f4e8c", dark_mode="auto")
    html = sheet(admin_client)
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    assert re.findall(r'<div class="tile" style="background:(#\w+)">', html)[1] == theme.light.header
    assert "On the second colour" in words(html)


def test_without_a_logo(admin_client):
    set_appearance(logo=None, logo_type="")
    html = sheet(admin_client)
    assert 'class="tile"' not in html and "Download the logo" not in html
    assert "No logo uploaded yet." in words(html)
    assert f'<a href="{CHANGE_URL}#id_logo_upload">Logo</a>' in html


def test_the_icons_download(admin_client):
    set_appearance(club_name="Spielgruppe Sonnenberg")
    html = sheet(admin_client)
    found = re.findall(r'<a href="([^"]+)" download="([^"]+)">([^<]+)</a>', html)
    icons = [(url, name, label) for url, name, label in found if "icon" in name]
    assert [(name, label) for _url, name, label in icons] == [
        ("spielgruppe-sonnenberg-icon-512.png", "Home-screen icon, 512 px"),
        ("spielgruppe-sonnenberg-icon-180.png", "iPhone, 180 px")]
    for url, _name, _label in icons:
        response = admin_client.get(unescape(url))
        assert response.status_code == 200 and response["Content-Type"] == "image/png"


def test_the_shapes_on_the_page(admin_client):
    set_appearance(corners="round", card_style="bold", buttons="tinted", header="colour", pattern="dots", edge="wave")
    html = sheet(admin_client)
    theme = theme_from(Appearance.objects.get(pk=1))
    assert f'<div class="shape-card" style="{theme._card_props(theme.light)}border-radius:18px"></div>' in html
    tint, hover, ink = theme.button_colours(theme.light)
    assert f'class="shape-button tinted" style="border-radius:999px;--btn-tint:{tint};--btn-hover:{hover};--btn-ink:{ink};"' in html
    assert "--mask:url(/static/theming/patterns/dots.svg);--tile:24px 24px;" in html
    assert "--edge-shape:url(/static/theming/edges/wave.svg) bottom / calc(4 * var(--edge)) var(--edge) repeat-x;" in html
    assert "Round: cards 18 px, buttons fully round" in words(html)
    assert "Club colour · Dots · Wave" in words(html)
    # Soft cards, no pattern, a straight edge: their names, no empty drawing.
    set_appearance(card_style="soft", pattern="none", header="light")
    html = sheet(admin_client)
    cards = re.search(r"<dt>Cards</dt>\s*<dd>(.*?)</dd>", html, re.S).group(1)
    assert "shape-card" not in cards and "--mask:" not in html and "--edge-shape:" not in html
    assert "Light · No pattern · Straight edge" in words(html) and "Soft shadow" in words(html)


def test_the_pattern_tiles_are_site_css():
    css = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    from theming.look_sheet import PATTERN_TILES
    for name, size in PATTERN_TILES.items():
        assert re.search(rf'patterns/{name}\.svg"\), [^;]+;\s*-webkit-mask-size: {size}, 100% 100%;', css), name


def test_the_copy_buttons_name_their_colour(admin_client):
    set_appearance(accent="#1f6f5c")
    html = sheet(admin_client)
    buttons = re.findall(r'<button type="button" class="copy" data-copy="code-([\w-]+)" aria-label="([^"]+)" hidden>Copy</button>', html)
    assert dict(buttons)["chosen"] == "Copy #1F6F5C (Club colour as chosen)"
    assert dict(buttons)["buttons"] == "Copy #1F6F5C (Buttons)"
    assert sorted(key for key, _label in buttons) == sorted(codes(html))  # one for each code
    assert 'role="status" id="copy-said" data-done="Copied" data-failed="Select the text and copy it"' in html


def test_the_print_rules(admin_client):
    html = sheet(admin_client)
    assert "@page { size: A4; margin: 15mm; }" in html
    assert "-webkit-print-color-adjust: exact; print-color-adjust: exact;" in html
    assert "overflow: hidden; }" not in re.search(r"@media print \{(.*?)\n\}", html, re.S).group(1)


def test_the_plate_is_site_css():
    """The logo's white plate on the club-colour band is site.css's rule, repeated (Ruling 4127)."""
    css = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    assert ".site-header-colour .brand img { background: #fff; padding: 4px; border-radius: min(var(--radius), 8px); }" in css
    sheet_source = (ROOT / "theming/templates/admin/theming/appearance/sheet.html").read_text(encoding="utf-8")
    assert ".tile .plate { display: block; padding: 4px; background: #fff; border-radius: min(var(--radius), 8px); }" in sheet_source


@pytest.mark.parametrize("fmt, mime, name, label", [("JPEG", "image/jpeg", "spielgruppe-logo.jpg", "JPEG"),
                                                    ("WEBP", "image/webp", "spielgruppe-logo.webp", "WebP")])
def test_the_logos_download_keeps_its_kind(admin_client, fmt, mime, name, label):
    set_appearance(club_name="Spielgruppe", logo=logo_bytes((300, 100), fmt=fmt), logo_type=mime)
    html = sheet(admin_client)
    assert f'download="{name}"' in html
    assert re.search(rf"Download the logo \({label}, 300 × 100 px, \d+ KB\)", words(html))


# ---- task 4: in Chromium, on screen and on A4 (Rulings 4129, 4130, 4137, 4144) ----

import json  # noqa: E402
import subprocess  # noqa: E402

from tests.test_organisers_pages_tidy import FIND_CHROMIUM, needs_chromium, site  # noqa: E402

# The organisers' VISIT cannot print: this one opens the sheet on screen at a width, or in print,
# and returns what it finds; files come from `site`, as there.
SHEET_VISIT = FIND_CHROMIUM + r"""
const fs = require("fs");
let input = "";
process.stdin.on("data", (chunk) => (input += chunk));
process.stdin.on("end", async () => {
  const { files, visits } = JSON.parse(input);
  const browser = await chromium.launch();
  const seen = [];
  try {
    for (const visit of visits) {
      const context = await browser.newContext({ viewport: { width: visit.width, height: 900 } });
      await context.route("**/*", (route) => {
        const url = new URL(route.request().url());
        const file = url.host === "testserver" && (files[url.pathname + url.search] || files[url.pathname]);
        if (!file) return route.fulfill({ status: 404, body: "" });
        const body = file.path ? fs.readFileSync(file.path) : Buffer.from(file.body, "base64");
        return route.fulfill({ status: 200, contentType: file.type, body });
      });
      if (visit.clipboard) {
        await context.addInitScript(() => Object.defineProperty(navigator, "clipboard", {
          value: { writeText: (text) => { window.copied = text; return Promise.resolve(); } },
        }));
      }
      const page = await context.newPage();
      await page.goto("http://testserver" + visit.url);
      await page.evaluate(() => document.fonts.ready);
      const found = await page.evaluate(() => ({
        sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
        copyShown: [...document.querySelectorAll("[data-copy]")].filter((b) => !b.hidden).length,
        copies: document.querySelectorAll("[data-copy]").length,
        printShown: !document.querySelector("[data-print]").hidden,
        saidEmpty: (() => {
          const said = document.getElementById("copy-said"), style = getComputedStyle(said), box = said.getBoundingClientRect();
          return { display: style.display, visibility: style.visibility, width: box.width, height: box.height };
        })(),
      }));
      found.statuses = await page.getByRole("status").count();  // in the accessibility tree, empty
      if (visit.measure) found.measured = await page.evaluate(`(${visit.measure})()`);
      // The same page measured again at each of `widths`, resized where it stands (Ruling 5161e).
      for (const width of visit.widths || []) {
        await page.setViewportSize({ width, height: 900 });
        (found.across ??= []).push(await page.evaluate(`(${visit.measure})()`));
      }
      if (visit.clipboard) {
        await page.click("[data-copy='code-chosen']");
        await page.waitForFunction(() => document.getElementById("copy-said").textContent !== "");
        found.copied = await page.evaluate(() => window.copied);
        found.said = await page.evaluate(() => document.getElementById("copy-said").textContent);
        found.saidBox = await page.evaluate(() => {
          const box = document.getElementById("copy-said").getBoundingClientRect();
          return { width: box.width, height: box.height };
        });
      }
      if (visit.print) {
        await page.emulateMedia({ media: "print" });
        Object.assign(found, await page.evaluate(() => {
          const style = (selector) => getComputedStyle(document.querySelector(selector));
          return {
            toolbar: style(".toolbar").display,
            copy: style(".copy").display,
            adjust: [".block", ".chip", ".aa", ".tile", ".shape"].filter((s) => document.querySelector(s))
              .map((s) => style(s).printColorAdjust),
          };
        }));
        const pdf = await page.pdf({ format: "A4", printBackground: false });
        found.pages = (pdf.toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
        if (visit.pdf) fs.writeFileSync(visit.pdf, pdf);
      }
      if (visit.shot) await page.screenshot({ path: visit.shot, fullPage: true });
      seen.push(found);
      await context.close();
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(seen));
});
"""


def on_sheet(client, visits, headers=EN) -> list:
    files = site(client, [URL], headers)
    out = subprocess.run(["node", "-e", SHEET_VISIT], input=json.dumps({"files": files, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


# Ruling 4144's worst case: a 60-character name, a logo, all of 4123's swatches (a second colour,
# the glow, always dark: both section titles), round corners, outlined buttons, bold cards, a
# pattern and a wave edge, two fonts, larger text, a running plan. In German: test_german_round86.
WORST = {
    "club_name": "Familien- und Freizeitverein Sonnenberg-Hinterwald und Umgeb", "accent": "#cc5500",
    "second_colour": "#777777", "background": "glow", "dark_mode": "on", "header": "second",
    "pattern": "waves", "edge": "wave", "corners": "round", "buttons": "outlined", "card_style": "bold",
    "font": "legible", "heading_font": "classic", "text_size": "larger",
    "heading_style": "capitals",  # the longest size steps since round 88 (Ruling 4370h)
}
A4_LOOKS = {
    "green": {},
    "yellow": {"accent": "#f2c400", "header": "colour", "second_colour": "#1d3557", "background": "glow",
               "dark_mode": "auto"},
    "worst": WORST,
}


@needs_chromium
@pytest.mark.parametrize("name", A4_LOOKS)
def test_one_a4_page(admin_client, name):
    values = A4_LOOKS[name]
    if name == "worst":
        assert len(values["club_name"]) == 60
        with_logo(logo_alone=False, **values)
        today = timezone.localdate()
        PlannedLook.objects.create(name="Winterzauber am Sonnenberg", starts_on=today,
                                   ends_on=today + timedelta(days=20), accent="#1f4e8c")
    else:
        set_appearance(**values)
    [found] = on_sheet(admin_client, [{"url": URL, "width": 1280, "print": True}])
    assert found["pages"] == 1
    assert found["toolbar"] == found["copy"] == "none"
    assert found["adjust"] and set(found["adjust"]) == {"exact"}


@needs_chromium
def test_on_screen_and_the_copy_buttons(admin_client):
    with_logo(**WORST)
    plain, narrow, copying = on_sheet(admin_client, [
        {"url": URL, "width": 1280}, {"url": URL, "width": 390}, {"url": URL, "width": 1280, "clipboard": True}])
    # No sideways scrolling, on a desktop or a phone.
    assert not plain["sideways"] and not narrow["sideways"]
    # The print button by the page's script; Copy only where there is a clipboard (http://testserver has none).
    assert plain["printShown"] and plain["copyShown"] == 0 < plain["copies"]
    assert copying["copyShown"] == copying["copies"]
    assert copying["copied"] == theme_from(Appearance.objects.defer("logo").get(pk=1)).accent_colour.upper()
    assert copying["said"] == "Copied"


# ---- round 86's review (Rulings 4151b-4151h) ----

from theming.theme import PLATE_CSS  # noqa: E402

# Where the pages put the header's logo on its white plate (Ruling 4151b): the coloured band
# always (site.css's .site-header-colour .brand img), dark pages also a logo that needs it
# (PLATE_CSS). (the header, the logo's own plate) -> (on the light band, on dark pages).
PLATE_CASES = {
    ("light", False): (False, False),
    ("light", True): (False, True),
    ("colour", False): (True, True),
    ("colour", True): (True, True),
    ("second", False): (True, True),
    ("second", True): (True, True),
}


def plate_look(header: str, plate: bool, **values) -> dict:
    return {"header": header, "second_colour": "#1f4e8c" if header == "second" else "",
            "logo_dark_plate": plate, **values}


@pytest.mark.parametrize("header, plate", PLATE_CASES)
def test_the_theme_says_where_the_pages_plate_the_logo(header, plate):
    theme = theme_from(Appearance(logo_type="image/png", **plate_look(header, plate)))
    assert (theme.logo_on_plate("light"), theme.logo_on_plate("dark")) == PLATE_CASES[header, plate]


@pytest.mark.parametrize("dark_mode", ["auto", "on"])
@pytest.mark.parametrize("header, plate", PLATE_CASES)
def test_the_pages_plate_the_logo_as_the_theme_says(client, header, plate, dark_mode):
    """The families' pages decide it with the same code: base.html's coloured band and the dark
    CSS's PLATE_CSS."""
    with_logo(**plate_look(header, plate, dark_mode=dark_mode))
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    html = client.get("/").content.decode()
    band = re.search(r'<header class="([^"]+)"', html).group(1).split()
    assert ("site-header-colour" in band) == theme.coloured_header == PLATE_CASES[header, plate][0]
    assert ("site-header-colour" in band or PLATE_CSS in html) == theme.logo_on_plate("dark")


@pytest.mark.parametrize("dark_mode", ["auto", "on"])
@pytest.mark.parametrize("header, plate", PLATE_CASES)
def test_the_dark_tile_is_the_dark_band_with_the_pages_plate(admin_client, header, plate, dark_mode):
    """Ruling 4151b: the logo on the band as dark pages draw it (dark.header), on the white plate
    exactly where the pages put it there."""
    with_logo(**plate_look(header, plate, dark_mode=dark_mode))
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    tiles = re.findall(r'<div class="tile" style="background:(#\w+)">(.*?)</div>', sheet(admin_client), re.S)
    assert len(tiles) == 3 and tiles[2][0] == theme.dark.header
    assert ('class="plate"' in tiles[2][1]) == theme.logo_on_plate("dark") == PLATE_CASES[header, plate][1]


def screen_css() -> str:
    """The sheet's own CSS without its print part."""
    source = (ROOT / "theming/templates/admin/theming/appearance/sheet.html").read_text(encoding="utf-8")
    css = source[source.index("<style>\n"):source.index("</style>", source.index("<style>\n"))]
    start = css.index("@media print {")
    return css[:start] + css[css.index("\n}\n", start) + 3:]


def test_the_status_line_is_never_display_none_on_screen():
    """Ruling 4151c: the live region stays rendered, as admin-share's does, so «Copied» is
    announced; empty, it is hidden visually only."""
    assert not re.search(r"\.said[^{]*\{[^}]*display:\s*none", screen_css())
    assert '<p class="said" role="status" id="copy-said"' in (
        ROOT / "theming/templates/admin/theming/appearance/sheet.html").read_text(encoding="utf-8")


@needs_chromium
def test_the_status_line_is_rendered_empty_and_shows_copied(admin_client):
    set_appearance()
    [found] = on_sheet(admin_client, [{"url": URL, "width": 1280, "clipboard": True}])
    empty = found["saidEmpty"]
    assert empty["display"] != "none" and empty["visibility"] == "visible"
    assert empty["width"] <= 1 and empty["height"] <= 1  # nothing to see while it says nothing
    assert found["statuses"] == 1  # yet a screen reader's live region before anything is said
    assert found["said"] == "Copied" and found["saidBox"]["width"] > 20 and found["saidBox"]["height"] > 10


@pytest.mark.parametrize("name", ["glow", "tinted", "second header", "outlined"])
def test_each_copy_is_under_its_code(admin_client, name):
    """Ruling 4151d: a swatch's Copy follows its own code before any other code, so the page
    background's comes before its glows' and the header's before «Text on it»."""
    set_appearance(**{**{"accent": "#1f6f5c", "second_colour": "", "background": "plain", "header": "light",
                         "dark_mode": "auto", "buttons": "filled", "pattern": "none"}, **LOOKS[name]})
    html = sheet(admin_client)
    found = codes(html)
    assert found
    for key in found:
        code = html.index(f'<code id="code-{key}">')
        button = html.index(f'data-copy="code-{key}"')
        assert code < button and "<code" not in html[code + 5:button], key



def test_the_links_on_the_page_and_the_cards_are_marked_used(admin_client):
    """Ruling 4151e: the dot and «used on your pages» on the club-colour text of the page and cards."""
    set_appearance(accent="#1f6f5c")
    html = sheet(admin_client)
    for row in ("page", "cards"):
        cells = re.findall(r"<td([^>]*)>(.*?)</td>", re.search(rf'<tr data-row="{row}">(.*?)</tr>', html, re.S).group(1), re.S)
        text, link = cells[0], cells[1]
        for attributes, cell in (text, link):
            assert "data-used" in attributes and "•" in cell and "used on your pages" in cell, row


@pytest.mark.parametrize("buttons", ["filled", "tinted", "outlined", "bold"])
def test_every_button_style_names_its_text_colour(admin_client, buttons):
    """Ruling 4151f: «Text on it» with its code for the buttons in every style, light and dark."""
    theme = theme_from(Appearance(accent="#e4572e", buttons=buttons))
    swatches = ((by_key(light_swatches(theme))["buttons"], theme.light),
                (by_key(dark_swatches(theme))["dark-buttons"], theme.dark))
    for swatch, palette in swatches:
        words_colour = palette.on_accent if buttons in ("filled", "bold") else theme.button_colours(palette)[2]
        assert swatch.on == dict(swatch.extras)["Text on it"] == words_colour
    set_appearance(accent="#e4572e", buttons=buttons)
    html = sheet(admin_client)
    for key in ("buttons", "dark-buttons"):
        block = re.search(rf'<div class="swatch" data-swatch="{key}">(.*?)</div>', html, re.S).group(1)
        assert re.search(r"<dd>Text on it <code>#[0-9A-F]{6}</code></dd>", block), key


def declarations(rule: str) -> set:
    return {" ".join(part.split()) for part in rule.split(";") if part.strip()}


def css_rule(css: str, selector: str) -> set:
    return declarations(re.search(rf"^\s*{re.escape(selector)} \{{([^}}]*)\}}", css, re.M).group(1))


SHEET_SOURCE = ROOT / "theming/templates/admin/theming/appearance/sheet.html"


def test_the_drawn_buttons_and_cards_are_the_pages_rules():
    """Ruling 4151g: the sample buttons wear buttons.css's declarations (bold's shadow 3px), the
    sample cards site.css's .card line and shadow with its tokens (the sample is never focused, so
    no outline-offset)."""
    sheet_css = SHEET_SOURCE.read_text(encoding="utf-8")
    buttons = (ROOT / "signups/static/signups/buttons.css").read_text(encoding="utf-8")
    for style in ("tinted", "outlined", "bold"):
        # The bar left out since Ruling 4704.
        pages = css_rule(buttons, f'[data-buttons="{style}"] :is(main button[type="submit"], .button):not(.secondary, .danger, .signup-bar)')
        assert css_rule(sheet_css, f".shape-button.{style}") == {d for d in pages if not d.startswith("outline-offset")}, style
    assert "box-shadow: 3px 3px 0 var(--accent-edge)" in css_rule(sheet_css, ".shape-button.bold")
    site_css = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    card = {d for d in css_rule(site_css, ".card") if d.startswith(("border:", "box-shadow:"))}
    assert len(card) == 2 and card <= css_rule(sheet_css, ".shape-card")
    tokens = {d for d in css_rule(site_css, ":root") if d.startswith(("--line:", "--shadow:"))}
    assert len(tokens) == 2 and tokens <= css_rule(sheet_css, ".shape")


@pytest.mark.parametrize("values, card, button", [
    ({"corners": "round", "card_style": "bold", "buttons": "tinted"}, "bold", "tinted"),
    ({"corners": "square", "card_style": "outline", "buttons": "bold"}, "outline", "bold"),
    ({}, "soft", "filled"),
])
def test_the_corners_sample_wears_the_clubs_cards_and_buttons(admin_client, values, card, button):
    """Ruling 4151g: the card holding the button is the club's card, the button the club's."""
    set_appearance(**values)
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    corners = re.search(r"<dt>Corners</dt>\s*<dd>(.*?)</dd>", sheet(admin_client), re.S).group(1)
    assert re.search(rf'<div class="shape-card[^"]*" style="{re.escape(theme._card_props(theme.light))}border-radius:{theme.radius}">', corners)
    assert (theme._card_props(theme.light) == "") == (card == "soft")
    assert f'<span class="shape-button {button}" style="border-radius:{theme.button_radius};{shapes(theme)["button_css"]}">' in corners


@pytest.mark.parametrize("dark_mode", ["auto", "off"])
@pytest.mark.parametrize("header, plate", PLATE_CASES)
def test_the_plate_note_only_where_the_pages_show_the_plate(admin_client, header, plate, dark_mode):
    """Ruling 4151g: «… as on the pages» only where a tile shows the plate the pages show: the
    coloured band, or dark pages with their plate."""
    with_logo(**plate_look(header, plate, dark_mode=dark_mode))
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    band, dark = PLATE_CASES[header, plate]
    shown = band or (dark_mode == "auto" and dark)
    assert shown == (theme.logo_on_plate("light") or (theme.mode != "light" and theme.logo_on_plate("dark")))
    assert ("The logo sits on a white plate here, as on the pages." in words(sheet(admin_client))) == shown


@pytest.mark.parametrize("dark_mode", ["auto", "on"])
def test_the_dark_copy_buttons_say_so(admin_client, dark_mode):
    """Ruling 4151h: a Copy button among the dark colours names the dark section, so no two
    buttons read alike to a screen reader."""
    set_appearance(accent="#1f6f5c", second_colour="#1d3557", background="glow", dark_mode=dark_mode)
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    names = dict(re.findall(r'<button type="button" class="copy" data-copy="code-([\w-]+)" aria-label="([^"]+)" hidden>Copy</button>',
                            sheet(admin_client)))
    assert names["dark-page"] == f"Copy {theme.dark.bg.upper()} (Page background, dark screens)"
    assert names["page"] == f"Copy {theme.light.bg.upper()} (Page background)"
    assert names["glow-a"] == f"Copy {theme.light.glow_a.upper()} (Glow, left)"
    for key, name in names.items():
        assert name.endswith(", dark screens)") == key.startswith("dark-"), key
    assert len(set(names.values())) == len(names)


# ---- round 92's review: the phone's bar under «Buttons» (Ruling 4761e) ----

BAR = "On phones the sign-up button at the foot of the screen is always filled."


@pytest.mark.parametrize("name", LOOKS)
def test_the_buttons_name_the_phones_bar(name):
    """Ruling 4761e: the bar is always filled (Ruling 4704), so where the buttons are tinted or
    outlined their swatch says so, with the bar's two colours: the club colour and its text, as the
    pages draw them. Under the buttons of the section that shows the pages: the light one, the dark
    one when dark mode is always on. Filled and bold buttons are the bar's colours already."""
    theme = theme_from(look(name))
    light = by_key(light_swatches(theme))["buttons"]
    dark = by_key(dark_swatches(theme)).get("dark-buttons")
    pages, chip, other = (theme.dark, dark, light) if theme.mode == "dark" else (theme.light, light, dark)
    if theme.buttons in ("tinted", "outlined"):
        assert chip.bar == (BAR, pages.accent, pages.on_accent)
        assert chip.bar_codes == (BAR, pages.accent.upper(), "Text on it", pages.on_accent.upper())
    else:
        assert chip.bar is None
    assert other is None or other.bar is None


@pytest.mark.parametrize("values, key, scheme", [
    ({"accent": "#e4572e", "buttons": "tinted"}, "buttons", "light"),
    ({"accent": "#1f4e8c", "buttons": "outlined", "dark_mode": "on"}, "dark-buttons", "dark"),
])
def test_the_bar_line_on_the_page(admin_client, values, key, scheme):
    set_appearance(**values)
    theme = theme_from(Appearance.objects.defer("logo").get(pk=1))
    palette = getattr(theme, scheme)
    html = sheet(admin_client)
    swatch = re.search(rf'<div class="swatch" data-swatch="{key}">(.*?)</div>', html, re.S).group(1)
    fill, on = palette.accent.upper(), palette.on_accent.upper()
    assert (f'<dd class="bar">{BAR} <span class="chip" style="background:{palette.accent}"></span><code>{fill}</code>, '
            f"Text on it <code>{on}</code></dd>") in swatch
    assert html.count('<dd class="bar">') == 1
