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


# --- the editor's three rows (Rulings 2501, 2506, 2508, 2521, 2524, 2529; plan task 2) ------------

from datetime import timedelta  # noqa: E402
from pathlib import Path  # noqa: E402

from django.db import connection  # noqa: E402
from django.template.loader import render_to_string  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402
from django.utils import timezone  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, EN, set_appearance, staff_client  # noqa: E402
from theming import admin as theming_admin  # noqa: E402
from theming.models import Appearance, EarlierLook, SavedStyle  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INCLUDE = "admin/theming/appearance/_look_thumb.html"
TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/change_form.html"
# The include's markup, whatever its look.
PICTURE = re.compile(r'<span class="look-thumb[^"]*" style="[^"]*" aria-hidden="true">'
                     r'<span class="thumb-band"></span><span class="thumb-card"><span class="thumb-bar"></span>'
                     r'(?:<span class="thumb-dot"></span>)?</span></span>')
# Six own styles as varied as the editor allows, and six other earlier looks.
OWN = [
    {**BASE, "card_style": "bold", "accent": "#e4572e"},
    {**BASE, "card_style": "outline", "font": "classic", "corners": "square"},
    {**BASE, "corners": "round", "font": "rounded", "second_colour": "#f4a300"},
    {**BASE, "background": "glow", "accent": "#1d5fa8", "second_colour": "#e4572e"},
    {**BASE, "header": "colour", "edge": "wave", "accent": "#0e6f7c", "heading_font": "modern"},
    {**BASE, "dark_mode": "on", "header": "colour", "accent": "#a23b72", "font": "legible"},
]
EARLIER = [{**look, "text_size": "larger"} for look in OWN]


def picture(thumb) -> str:
    """The include's markup for ``thumb`` (a look_thumb result): what every button shows first."""
    classes = f" {thumb['classes']}" if thumb["classes"] else ""
    dot = '<span class="thumb-dot"></span>' if thumb["second"] else ""
    return (f'<span class="look-thumb{classes}" style="{thumb["vars"]}" aria-hidden="true">'
            '<span class="thumb-band"></span><span class="thumb-card"><span class="thumb-bar"></span>'
            f"{dot}</span></span>")


def editor(client) -> str:
    Appearance.load()  # the one row the editor edits
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def rows(html) -> dict:
    """The buttons of each row of the section, whole."""
    section = html[html.index('id="appearance-presets"'):html.index("</section>")]
    found = {}
    for name, start, end in (("ready", 0, 'id="appearance-styles-heading"'),
                             ("own", 'id="appearance-styles-heading"', 'id="appearance-earlier-heading"'),
                             ("earlier", 'id="appearance-earlier-heading"', None)):
        if start and start not in section:
            found[name] = []
            continue
        part = section[section.index(start) if start else 0:]
        part = part[:part.index(end)] if end and end in part else part
        found[name] = re.findall(r'<button type="button" class="appearance-preset".*?</button>', part, re.S)
    return found


def many():
    """Six own styles and six earlier looks, none of them the current look."""
    set_appearance(accent="#3d4a5c", font="modern")
    start = timezone.now() - timedelta(days=1)
    for number, look in enumerate(OWN):
        style = SavedStyle.objects.create(name=f"Style {number}", **look)
        SavedStyle.objects.filter(pk=style.pk).update(saved_at=start + timedelta(minutes=number))
    for hours, look in enumerate(EARLIER):
        EarlierLook.objects.create(**look, used_until=timezone.now() - timedelta(hours=hours))


@pytest.mark.django_db
def test_each_ready_made_button_shows_its_picture_then_its_name(admin_client):
    buttons = rows(editor(admin_client))["ready"]
    assert len(buttons) == len(PRESETS) == 9
    for button, preset in zip(buttons, PRESETS, strict=True):
        start = button.index(">") + 1
        assert button[start:] == f"\n      {picture(look_thumb(preset))}{preset['label']}\n    </button>"


@pytest.mark.django_db
def test_each_own_style_and_earlier_look_shows_its_own_picture(admin_client):
    many()
    found = rows(editor(admin_client))
    assert len(found["own"]) == len(found["earlier"]) == 6
    for button, look in zip(found["own"] + found["earlier"], OWN + EARLIER, strict=True):
        assert PICTURE.findall(button) == [picture(look_thumb(look))]
        # Before the label, as the dot was (Ruling 2529).
        assert f'{picture(look_thumb(look))}<span class="appearance-preset-label">' in button
    # Every picture is its look's: twelve different ones.
    assert len({PICTURE.search(button).group(0) for button in found["own"]}) == 6


@pytest.mark.django_db
def test_the_hidden_colour_words_stay_inside_the_label(admin_client):
    set_appearance(accent="#3d4a5c", font="modern")
    EarlierLook.objects.create(**BASE, used_until=timezone.now())
    (button,) = rows(editor(admin_client))["earlier"]
    assert (f'{picture(look_thumb(BASE))}<span class="appearance-preset-label">Forest'
            '<span class="visually-hidden">, colour #1F6F5C</span> <small>until ') in button


@pytest.mark.django_db
def test_the_dot_is_gone(admin_client):
    many()
    html = editor(admin_client)
    assert "appearance-swatch" not in html.replace(".appearance-swatch{", "") and "linear-gradient" not in html
    assert html.count('class="look-thumb') == 9 + 6 + 6


@pytest.mark.django_db
def test_a_viewer_sees_the_ready_made_pictures_only(client):
    many()
    found = rows(editor(staff_client(client, "view_appearance")))
    assert len(found["ready"]) == 9 and found["own"] == found["earlier"] == []
    assert all(len(PICTURE.findall(button)) == 1 for button in found["ready"])


def test_the_include_writes_no_data_no_tick_and_no_button_class():
    """Ruling 2524: the ready-made section's counts and absences hold with the pictures in it."""
    for look in [*PRESETS, *OWN, {**BASE, "accent": "red;x", "font": "<u>"}]:
        html = render_to_string(INCLUDE, {"thumb": look_thumb(look)})
        assert PICTURE.fullmatch(html), html  # no newline before or after: the label follows
        assert "data-" not in html and "logo_alone" not in html and 'class="appearance-preset"' not in html
        assert "<u>" not in html and "red" not in html


def test_the_picture_holds_no_words():
    """Decoration a screen reader skips (Ruling 2502): hidden, and no text in the markup («Aa» is
    the stylesheet's)."""
    html = render_to_string(INCLUDE, {"thumb": look_thumb(BASE)})
    assert re.sub(r"<[^>]*>", "", html) == ""
    assert html.startswith('<span class="look-thumb') and 'aria-hidden="true"' in html
    assert html.count("aria-hidden") == 1  # the whole picture, once


def queries(client) -> int:
    """The editor's queries, after a first request has filled the caches."""
    editor(client)
    with CaptureQueriesContext(connection) as captured:
        html = editor(client)
    assert html.count('class="look-thumb') == 9 + SavedStyle.objects.count() + EarlierLook.objects.count()
    return len(captured.captured_queries)


@pytest.mark.django_db
def test_the_pictures_add_no_query(admin_client, monkeypatch):
    """Ruling 2507 (2550c): the pictures are drawn from the rows already read. With one own style
    and one earlier look, and with six of each, the same number; with six of each, the same as
    with no pictures. Without any style the page has one query less: the tick boxes that remove
    styles, shown only when there is one, read them again (round 34, test_own_styles)."""
    set_appearance(accent="#3d4a5c", font="modern")
    none = queries(admin_client)
    SavedStyle.objects.create(name="One", **OWN[0])
    EarlierLook.objects.create(**EARLIER[0], used_until=timezone.now())
    one = queries(admin_client)
    SavedStyle.objects.all().delete()
    EarlierLook.objects.all().delete()
    many()
    six = queries(admin_client)
    assert none + 1 == one == six
    monkeypatch.setattr(theming_admin, "look_thumb", lambda values: {"vars": "", "classes": "", "second": False})
    assert queries(admin_client) == six


@pytest.mark.django_db
def test_each_picture_is_drawn_once_per_page(admin_client, monkeypatch):
    many()
    drawn = []

    def counted(values):
        drawn.append(values)
        return look_thumb(values)

    monkeypatch.setattr(theming_admin, "look_thumb", counted)
    editor(admin_client)
    assert len(drawn) == 9 + 6 + 6


@pytest.mark.django_db
def test_the_buttons_and_their_names_are_unchanged(admin_client):
    """Ruling 2506: the data attributes the scripts read, the names and the dates stay."""
    many()
    found = rows(editor(admin_client))
    for button, look in zip(found["own"], OWN, strict=True):
        opening = button[:button.index(">") + 1]
        assert opening == ('<button type="button" class="appearance-preset" '
                           + " ".join(f'data-{name}="{look[name]}"' for name in (
                               "accent", "second_colour", "background", "font", "heading_font", "corners",
                               "card_style", "motion", "header", "pattern", "layout", "text_size",
                               "dark_mode", "edge")) + ">")
    assert all(button.count("data-") == 14 for button in found["own"] + found["earlier"])
    assert all("<small>until " in button for button in found["earlier"])
    assert Appearance.load().accent == "#3d4a5c"
