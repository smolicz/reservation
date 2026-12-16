"""Round 69: styles you can see (Rulings 2501-2508; the builder check, 2521-2530, binds)."""
import re
from dataclasses import replace

import pytest

from theming import thumbs
from theming.palette import LIGHT_BG, WHITE, build_palettes, mix
from theming.presets import PRESETS
from theming.thumbs import look_thumb

# A look with all fourteen fields, as own styles and earlier looks carry it: Forest exactly.
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
        "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
        "dark_mode": "auto", "edge": "straight"}
# Every class the picture may carry (Ruling 2530).
CLASSES = {"thumb-rounded", "thumb-classic", "thumb-modern", "thumb-legible", "thumb-light",
           "thumb-curve", "thumb-slant", "thumb-wave", "thumb-outline", "thumb-bold", "thumb-glow"}
# Every custom property, in this order, each a colour or a length from the table.
PROPERTY = re.compile(r"--thumb-(bg|glow-a|glow-b|band|line|card|text|accent|second|radius):"
                      r"(#[0-9a-f]{6}|[248]px)")
ORDER = ["bg", "glow-a", "glow-b", "band", "line", "card", "text", "accent", "second", "radius"]


def thumb(**changes):
    return look_thumb({**BASE, **changes})


def properties(found) -> dict:
    """The picture's custom properties as a dict, after checking each is safe and in order."""
    declarations = found["vars"].split(";")
    pairs = [PROPERTY.fullmatch(declaration) for declaration in declarations]
    assert all(pairs), found["vars"]
    names = [pair.group(1) for pair in pairs]
    assert names == [name for name in ORDER if name in names]
    return dict(pair.groups() for pair in pairs)


def classes(found) -> set:
    names = set(found["classes"].split())
    assert names <= CLASSES and len(names) == len(found["classes"].split())
    return names


# --- the default look (Rulings 2502, 2504, 2522) ------------------------------------------------

def test_the_default_look():
    light, _dark = build_palettes("#1f6f5c")
    found = thumb()
    assert found == {
        "vars": (f"--thumb-bg:{light.bg};--thumb-band:{light.header};--thumb-line:{light.edge};"
                 f"--thumb-card:{light.card};--thumb-text:{light.text};--thumb-accent:{light.accent};"
                 "--thumb-radius:4px"),
        "classes": "thumb-light",
        "second": False,
    }
    # Pinned once in full: the readable shades the site uses.
    assert found["vars"] == ("--thumb-bg:#f7f5f0;--thumb-band:#ffffff;--thumb-line:#1f6f5c;"
                             "--thumb-card:#ffffff;--thumb-text:#1b2327;--thumb-accent:#1f6f5c;"
                             "--thumb-radius:4px")


def test_the_colours_are_the_readable_shades_never_the_raw_colour():
    # A pink that neither white nor ink reads on: the button is a shade darker.
    light, _dark = build_palettes("#d0457a")
    assert properties(thumb(accent="#d0457a"))["accent"] == light.accent == "#cc4478"
    # Sunshine: ink reads on the button, but its line on the page is a darker shade.
    light, _dark = build_palettes("#f2b705")
    found = properties(thumb(accent="#f2b705"))
    assert (found["accent"], found["line"]) == (light.accent, light.edge) == ("#f2b705", "#b38704")


# --- the header and its edge (Rulings 2522, 2525) ----------------------------------------------

def test_a_club_colour_header_with_a_curve():
    light, _dark = build_palettes("#1d5fa8", coloured_header=True)
    found = thumb(accent="#1d5fa8", header="colour", edge="curve")
    assert properties(found)["band"] == light.header == light.accent
    assert classes(found) == {"thumb-curve"}  # no top line: that is the light header's


@pytest.mark.parametrize("edge", ["curve", "slant", "wave"])
def test_each_shape_with_the_club_colour_header(edge):
    assert classes(thumb(header="colour", edge=edge)) == {f"thumb-{edge}"}


@pytest.mark.parametrize("edge", ["curve", "slant", "wave"])
def test_a_light_header_with_a_shape_is_straight(edge):
    found = thumb(header="light", edge=edge)
    assert classes(found) == {"thumb-light"}
    assert properties(found)["band"] == "#ffffff"


def test_an_unknown_edge_or_header_is_straight_and_light():
    assert classes(thumb(header="colour", edge="zigzag")) == set()
    found = thumb(header="stripes", edge="curve")
    assert classes(found) == {"thumb-light"}  # not the club colour: the light band
    assert properties(found)["band"] == "#ffffff"


# --- the cards and the corners (Rulings 2502, 2530) --------------------------------------------

@pytest.mark.parametrize("style", ["outline", "bold"])
def test_outline_and_bold_cards(style):
    assert classes(thumb(card_style=style)) == {"thumb-light", f"thumb-{style}"}


def test_soft_and_unknown_cards_are_the_pictures_own():
    assert classes(thumb(card_style="soft")) == classes(thumb(card_style="outlined")) == {"thumb-light"}


@pytest.mark.parametrize(("corners", "radius"), [("square", "2px"), ("soft", "4px"), ("round", "8px"),
                                                 ("pill", "4px"), ("", "4px")])
def test_the_corners_scaled_and_unknown_ones_soft(corners, radius):
    assert properties(thumb(corners=corners))["radius"] == radius


# --- the colours (Ruling 2522) -------------------------------------------------------------------

def test_a_second_colour_draws_the_dot():
    light, _dark = build_palettes("#1f4e8c", coloured_header=True, second="#d52b1e")
    found = thumb(accent="#1f4e8c", second_colour="#d52b1e", header="colour")
    assert found["second"] is True
    assert properties(found)["second"] == light.second == "#d52b1e"


def test_no_second_colour_no_dot():
    found = thumb()
    assert found["second"] is False and "--thumb-second" not in found["vars"]


def test_the_second_colour_is_read_as_the_pages_read_it():
    # Padded and in capitals: the pages show it. Not a colour: none, as the pages show it.
    assert properties(thumb(second_colour=" #D52B1E"))["second"] == "#d52b1e"
    found = thumb(second_colour='"><i>')
    assert found["second"] is False and "--thumb-second" not in found["vars"]


def test_a_tinted_page():
    found = properties(thumb(background="tinted"))
    assert found["bg"] == mix("#1f6f5c", WHITE, 0.06) != LIGHT_BG


def test_a_glow_draws_its_two_corners():
    light, _dark = build_palettes("#2e7d32", second="#f4a300", glow=True)
    found = thumb(accent="#2e7d32", second_colour="#f4a300", background="glow")
    assert "thumb-glow" in classes(found)
    values = properties(found)
    assert (values["glow-a"], values["glow-b"]) == (light.glow_a, light.glow_b)
    assert light.glow_a and light.glow_a != light.glow_b
    assert values["bg"] == light.bg == LIGHT_BG  # the glow lies over the plain page


def test_a_glow_that_does_not_pass_is_the_page_colour(monkeypatch):
    real = thumbs.build_palettes

    def no_glow(*args, **kwargs):
        return tuple(replace(palette, glow_a="", glow_b="") for palette in real(*args, **kwargs))

    monkeypatch.setattr(thumbs, "build_palettes", no_glow)
    values = properties(thumb(background="glow"))
    assert values["glow-a"] == values["glow-b"] == values["bg"] == LIGHT_BG


def test_glow_colours_only_with_the_glow():
    assert "glow" not in thumb(background="tinted")["vars"] + thumb(background="tinted")["classes"]


@pytest.mark.parametrize("background", ["paper", "stripes", ""])
def test_paper_or_any_unknown_background_is_plain(background):
    assert thumb(background=background) == thumb(background="plain")


def test_always_dark_draws_the_dark_palette():
    _light, dark = build_palettes("#a23b72", tinted=True, coloured_header=True)
    found = properties(thumb(accent="#a23b72", background="tinted", header="colour", dark_mode="on"))
    assert (found["bg"], found["band"], found["card"], found["text"], found["accent"]) == (
        dark.bg, dark.header, dark.card, dark.text, dark.accent)


@pytest.mark.parametrize("mode", ["auto", "off", "night"])
def test_every_other_mode_draws_the_light_palette(mode):
    assert thumb(dark_mode=mode) == thumb()


@pytest.mark.parametrize("accent", ["red;x", "", "#12345", "url(x)", None])
def test_an_accent_that_is_not_a_colour_is_the_default(accent):
    assert thumb(accent=accent) == thumb(accent="#1f6f5c")


def test_a_short_or_shouting_accent_is_read_as_a_colour():
    assert thumb(accent="#ABC") == thumb(accent="#aabbcc")


# --- the letters (Ruling 2523) -------------------------------------------------------------------

@pytest.mark.parametrize(("font", "heading", "drawn"), [
    ("standard", "same", None),
    ("rounded", "same", "thumb-rounded"),
    ("modern", "classic", "thumb-classic"),
    ("standard", "rounded", "thumb-rounded"),
    ("legible", "legible", "thumb-legible"),  # the heading spelt out as the text font
    ("classic", "standard", None),  # standard headings over classic text: the system font
    ("modern", "comic", "thumb-modern"),  # an unknown heading font: the text font's
    ("comic", "same", None),  # an unknown font: the standard stack
    ("<u>", "same", None),
])
def test_the_letters_are_the_heading_font(font, heading, drawn):
    found = classes(thumb(font=font, heading_font=heading))
    fonts = found & {"thumb-rounded", "thumb-classic", "thumb-modern", "thumb-legible"}
    assert fonts == ({drawn} if drawn else set())


def test_no_stored_string_reaches_the_picture():
    look = {**BASE, "accent": "red;x", "second_colour": '"><i>', "background": "<b>", "font": "<u>",
            "heading_font": "x;y", "corners": "a b", "card_style": "c\"d", "header": "e<f",
            "edge": "url(x)", "dark_mode": "on;"}
    found = look_thumb(look)
    properties(found)
    classes(found)
    text = found["vars"] + found["classes"]
    for stored in look.values():
        assert stored in ("", "none", "list", "standard") or stored not in text


def test_every_look_is_safe():
    """Every combination the editor can offer: safe values only (Ruling 2530)."""
    for preset in PRESETS:
        for extra in ({}, {"card_style": "bold", "edge": "wave", "dark_mode": "on", "background": "glow"}):
            found = look_thumb({**preset, **extra})
            properties(found)
            classes(found)


# --- a ready-made style's seven (Ruling 2521) ---------------------------------------------------

def test_a_ready_made_style_is_drawn_with_the_defaults_for_the_rest():
    for preset in PRESETS:
        seven = {name: preset[name] for name in ("accent", "second_colour", "background", "font",
                                                 "heading_font", "corners", "header")}
        assert look_thumb(preset) == look_thumb(seven) == look_thumb(
            {**BASE, **seven, "card_style": "soft", "edge": "straight", "dark_mode": "auto"})


def test_lake_and_harbour():
    lake, harbour = (next(p for p in PRESETS if p["key"] == key) for key in ("lake", "harbour"))
    assert classes(look_thumb(lake)) == {"thumb-modern"}  # club-colour header, straight
    assert classes(look_thumb(harbour)) == {"thumb-modern"}  # classic text, modern headings
    assert look_thumb(harbour)["second"] is True


# --- the cost (Ruling 2507) ----------------------------------------------------------------------

@pytest.mark.django_db
def test_no_query(django_assert_num_queries):
    with django_assert_num_queries(0):
        for preset in PRESETS:
            look_thumb(preset)
        thumb(card_style="bold", header="colour", edge="wave", background="glow", dark_mode="on")
