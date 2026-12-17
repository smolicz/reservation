"""Round 69: styles you can see (Rulings 2501-2508; the builder check, 2521-2530, binds)."""
import re
from dataclasses import replace

import pytest

from theming import thumbs
from theming.palette import LIGHT_BG, WHITE, build_palettes, mix
from theming.presets import PRESETS
from theming.thumbs import look_thumb

# A look with all fifteen fields, as own styles and earlier looks carry it: Forest exactly.
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
        "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
        "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}
# Every class the picture may carry (Ruling 2530; the dark palette's, 2562).
CLASSES = {"thumb-rounded", "thumb-classic", "thumb-modern", "thumb-legible", "thumb-light",
           "thumb-curve", "thumb-slant", "thumb-wave", "thumb-outline", "thumb-bold", "thumb-glow",
           "thumb-dark", "thumb-button"}  # the bar in its button style (Ruling 3950f)
# Every custom property, in this order, each a colour or a length from the table.
PROPERTY = re.compile(r"--thumb-(bg|glow-a|glow-b|band|line|card|text|accent|fill|ring|drop|second|radius):"
                      r"(#[0-9a-f]{6}|[248]px)")
ORDER = ["bg", "glow-a", "glow-b", "band", "line", "card", "text", "accent", "fill", "ring", "drop", "second",
         "radius"]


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


@pytest.mark.parametrize(("mode", "dark"), [("on", True), ("auto", False), ("off", False), ("on;", False)])
@pytest.mark.parametrize("header", ["light", "colour"])
def test_the_dark_palette_has_its_class(mode, dark, header):
    """Ruling 2562: only «Always dark» draws the dark palette, and says so, for its lines."""
    found = classes(thumb(dark_mode=mode, header=header))
    assert ("thumb-dark" in found) is dark
    assert ("thumb-light" in found) is (header == "light")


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
    section = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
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
    # Every own style's picture is its look's: six different ones. The earlier looks repeat them,
    # as they differ only in the text size, which the picture does not show (Ruling 2566).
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
    assert html.count('class="look-thumb') == 9 + 6 + 6 + FEELS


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


# Round 94: an editor's page also draws the four feels on the saved look (Ruling 4909), and
# reads the cards' sample colours from nine more looks (choice_colours, Ruling 4924), every time.
FEELS = 4
PER_EDITOR = FEELS + 9


def queries(client) -> int:
    """The editor's queries, after a first request has filled the caches."""
    editor(client)
    with CaptureQueriesContext(connection) as captured:
        html = editor(client)
    assert html.count('class="look-thumb') == 9 + SavedStyle.objects.count() + EarlierLook.objects.count() + FEELS
    return len(captured.captured_queries)


@pytest.mark.django_db
def test_the_pictures_add_no_query(admin_client, monkeypatch):
    """Ruling 2507 (2550l): the pictures are drawn from the rows already read. With one own style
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
    """Each once on the first page; on every page after, the ready-made ones not again (2561)."""
    many()
    thumbs.preset_thumbs.cache_clear()
    drawn = counting(monkeypatch)
    editor(admin_client)
    assert len(drawn) == 9 + 6 + 6 + PER_EDITOR
    editor(admin_client)
    assert len(drawn) == 9 + 6 + 6 + 6 + 6 + 2 * PER_EDITOR


# --- what a page does not show it does not draw (Ruling 2561) -------------------------------------

def counting(monkeypatch) -> list:
    """Every look drawn from now on, wherever the drawing is asked for."""
    drawn = []

    def counted(values):
        drawn.append(values)
        return look_thumb(values)

    monkeypatch.setattr(theming_admin, "look_thumb", counted)
    monkeypatch.setattr(thumbs, "look_thumb", counted)
    return drawn


@pytest.mark.django_db
def test_a_viewers_editor_draws_only_the_ready_made_pictures(client, monkeypatch):
    """A viewer sees the ready-made row only (2530): the twelve pictures of the rows it never
    sees are not drawn (the review counted 21 drawn and 9 shown)."""
    many()
    viewer = staff_client(client, "view_appearance")
    drawn = counting(monkeypatch)
    html = editor(viewer)
    assert html.count('class="look-thumb') == 9
    assert [values for values in drawn if values not in PRESETS] == []


@pytest.mark.django_db
def test_the_ready_made_pictures_are_not_drawn_again_per_request(admin_client, monkeypatch):
    editor(admin_client)  # whatever ran before, they are drawn by now
    drawn = counting(monkeypatch)
    editor(admin_client)
    editor(admin_client)
    assert [values for values in drawn if values in PRESETS] == []
    # From nothing: once each, for every request after.
    thumbs.preset_thumbs.cache_clear()
    del drawn[:]
    editor(admin_client)
    editor(admin_client)
    assert [values for values in drawn if values in PRESETS] == list(PRESETS)
    assert len(drawn) == len(PRESETS) + 2 * PER_EDITOR  # and the editor's own, every time


@pytest.mark.django_db
def test_the_drawn_pictures_serve_every_language(admin_client):
    """The picture holds no words, so one drawing serves English and German; the names stay lazy."""
    Appearance.load()
    found = {}
    for language in ("en", "de", "en"):
        buttons = rows(admin_client.get(CHANGE_URL, HTTP_ACCEPT_LANGUAGE=language).content.decode())["ready"]
        pictures = [PICTURE.search(button) for button in buttons]
        found[language] = [(picture.group(0), button[picture.end():].removesuffix("</button>").strip())
                           for picture, button in zip(pictures, buttons, strict=True)]
    assert [name for _picture, name in found["en"]][:3] == ["Forest", "Lake", "Berry"]
    assert [name for _picture, name in found["de"]][:3] == ["Wald", "See", "Beere"]
    assert [picture for picture, _name in found["en"]] == [picture for picture, _name in found["de"]]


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
                               "dark_mode", "edge", "buttons", "heading_style")) + ">")  # round 88's headings last (4342)
    assert all(button.count("data-") == 16 for button in found["own"] + found["earlier"])
    assert all("<small>until " in button for button in found["earlier"])
    assert Appearance.load().accent == "#3d4a5c"


# --- look-thumb.css (Rulings 2503, 2505, 2523, 2526-2528; plan task 3) ----------------------------

from django.templatetags.static import static  # noqa: E402

from tests.test_club_notice import member_pages  # noqa: E402
from theming.theme import FONT_FACES, font_faces_css  # noqa: E402

THEMING = ROOT / "theming/static/theming"
SHEET = THEMING / "look-thumb.css"
LINK = f'<link rel="stylesheet" href="{static("theming/look-thumb.css")}">'


def css() -> str:
    """The sheet without its comments."""
    return re.sub(r"/\*.*?\*/", "", SHEET.read_text(encoding="utf-8"), flags=re.S)


def rule(selector, text=None) -> str:
    """The declarations of the one rule for exactly this selector, outside the sheet's @supports
    and @media blocks unless ``text`` is one of them."""
    if text is None:
        text = css().replace(block(SUPPORTS), "").replace(block(FORCED), "")
    [found] = re.findall(r"(?:^|[}\n])" + re.escape(selector) + r"\{([^{}]*)\}", text)
    return found


def block(at_rule) -> str:
    """The rules inside the sheet's one ``at_rule`` block."""
    text = css()
    start = text.index(at_rule + "{") + len(at_rule) + 1
    depth, end = 1, start
    while depth:
        depth += {"{": 1, "}": -1}.get(text[end], 0)
        end += 1
    return text[start:end - 1]


SUPPORTS = "@supports ((mask-image:url(x)) or (-webkit-mask-image:url(x)))"
FORCED = "@media (forced-colors:active)"


def test_the_sheet_is_within_its_cap():
    assert len(SHEET.read_bytes()) <= 3800  # Ruling 2527, the four faces included; 2567 raised it


def test_the_four_fonts_latin_only_with_their_weights():
    faces = re.findall(r"@font-face\{([^}]*)\}", css())
    assert len(faces) == 4 == len(FONT_FACES)  # standard is the system font (Ruling 2523)
    for face, (family, stem, weights) in zip(faces, FONT_FACES.values(), strict=True):
        assert face.split(";") == [f'font-family:"{family}"', "font-display:swap", f"font-weight:{weights}",
                                   f'src:url(fonts/{stem}-latin-wght-normal.woff2) format("woff2")']
    assert "latin-ext" not in css()
    # The members' pages' rules are as they were (Ruling 2523).
    assert font_faces_css(*FONT_FACES["rounded"]).startswith(
        '@font-face{font-family:"Nunito";font-style:normal;font-display:swap;font-weight:200 1000;'
        f'src:url({static("theming/fonts/nunito-latin-wght-normal.woff2")}) format("woff2");unicode-range:')


def test_each_heading_font_has_its_family():
    for key, (family, _stem, _weights) in FONT_FACES.items():
        assert rule(f".thumb-{key} .thumb-card::before").startswith(f'font-family:"{family}",')
    assert "font:700 13px/1 system-ui," in rule(".thumb-card::before")  # standard: the system font
    assert rule(".thumb-card::before").startswith('content:"Aa";')


def test_every_file_it_names_is_on_disk_and_nothing_is_fetched_from_elsewhere():
    urls = re.findall(r"url\(([^)]*)\)", css())
    files = [url for url in urls if url != "x"]  # @supports' test
    assert sorted(files) == sorted([*(f"fonts/{face[1]}-latin-wght-normal.woff2" for face in FONT_FACES.values()),
                                    "edges/curve.svg", "edges/slant.svg", "edges/wave.svg"])
    assert all((THEMING / file).is_file() for file in files)
    assert "http" not in css() and "//" not in css() and "@import" not in css()


def test_the_picture():
    picture_rule = rule(".look-thumb").split(";")
    assert {"flex:none", "width:64px", "height:44px", "box-sizing:border-box", "overflow:hidden",
            "border:1px solid var(--body-quiet-color)", "background:var(--thumb-bg)"} <= set(picture_rule)
    assert "height:12px" in rule(".thumb-band") and "background:var(--thumb-band)" in rule(".thumb-band")
    assert rule(".thumb-light .thumb-band").startswith("border-top:2px solid var(--thumb-line)")
    card = rule(".thumb-card").split(";")
    assert {"width:40px", "height:20px", "bottom:5px", "left:5px", "border-radius:var(--thumb-radius)",
            "background:var(--thumb-card)"} <= set(card)
    assert any(part.startswith("box-shadow:") for part in card)  # soft: a small shadow
    assert {"width:10px", "height:4px", "background:var(--thumb-accent)"} <= set(rule(".thumb-bar").split(";"))
    assert {"width:4px", "height:4px", "border-radius:50%",
            "background:var(--thumb-second)"} <= set(rule(".thumb-dot").split(";"))


def test_the_card_styles():
    """Outlined: a 1px line of the text colour, 30 % as on the pages; bold: a 2px line in the text
    colour and a 2px offset shadow in the club colour's edge shade. Drawn inside the card, so «Aa»,
    the bar and the dot sit alike on every card (2550e)."""
    assert rule(".thumb-outline .thumb-card") == (
        "height:21px;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--thumb-text) 30%,transparent)")
    # The outlined line's 1px: the card 1px taller, «Aa» 1px lower in it (2568).
    assert rule(".thumb-outline .thumb-card::before") == "top:1px"
    assert rule(".thumb-bold .thumb-card") == (
        "height:22px;box-shadow:inset 0 0 0 2px var(--thumb-text),2px 2px 0 var(--thumb-line)")
    # The bold line's 2px: the card 2px taller, «Aa» 2px lower in it (2564).
    assert rule(".thumb-bold .thumb-card::before") == "top:2px"
    cards = rule(".thumb-card") + rule(".thumb-outline .thumb-card") + rule(".thumb-bold .thumb-card")
    assert "border:" not in cards and "border-width" not in cards


def px(selector, name) -> int:
    """The length ``name`` of the rule for ``selector``, in px."""
    return int(re.search(rf"(?:^|;){name}:(-?\d+)(?:px)?(?:;|$)", rule(selector)).group(1))


@pytest.mark.parametrize(("style", "line"), [("outline", 1), ("bold", 2)])
def test_a_lined_card_has_room_inside_its_lines(style, line):
    """Ruling 2564: the bold card's two 2 px lines, the 13 px «Aa» and the 4 px bar came to 21 px
    in a 20 px card; Ruling 2568: «Aa» reached into the outlined card's 1 px top line. Each is
    taller by its line, upwards, so «Aa», the bar and the dot sit where they sit on the soft card,
    with the line above them, and air and the line below."""
    letters, bar = 13, 4  # «Aa»'s 13px/1 line; the bar's height
    height = px(f".thumb-{style} .thumb-card", "height")
    top = px(f".thumb-{style} .thumb-card::before", "top")
    foot = px(".thumb-bar", "bottom")
    assert top >= line and foot > line  # «Aa» under the top line, the bar clear of the bottom one
    assert top + letters + bar + foot <= height
    # Nothing moves on the soft card, and on a lined one only the lines: its foot, «Aa», the bar
    # and the dot are where every card has them.
    assert (px(".thumb-card", "height"), px(".thumb-card", "bottom"), px(".thumb-card::before", "top")) == (20, 5, 0)
    assert height - top == px(".thumb-card", "height") - px(".thumb-card::before", "top")
    assert "bottom" not in rule(f".thumb-{style} .thumb-card") and foot == px(".thumb-dot", "bottom") == 3
    assert f".thumb-{style} .thumb-bar" not in css() and f".thumb-{style} .thumb-dot" not in css()


def test_the_dark_pages_lines_and_shadow():
    """Ruling 2562: on a dark picture the light band's line and the soft card's shadow are as
    site.css's dark --line and --shadow, not black."""
    site = (ROOT / "signups/static/signups/site.css").read_text()
    assert site.count("--line: rgb(255 255 255 / .07);") == site.count("--shadow: none;") == 2
    assert rule(".thumb-light .thumb-band").endswith(";box-shadow:0 1px rgb(0 0 0/.08)")  # the light one
    assert rule(".thumb-dark.thumb-light .thumb-band") == "box-shadow:0 1px rgb(255 255 255/.07)"
    assert rule(".thumb-dark .thumb-card") == "box-shadow:none"
    # Before the outlined and bold cards' lines, drawn as box-shadows, so they win: the site
    # keeps the bold card's offset shadow in the dark too (theme.py's --card-shadow).
    sheet = css()
    assert (sheet.index(".thumb-card{") < sheet.index(".thumb-dark .thumb-card{")
            < sheet.index(".thumb-outline .thumb-card{") < sheet.index(".thumb-bold .thumb-card{"))


def test_the_glow():
    glow = rule(".thumb-glow")
    assert glow.startswith("background:radial-gradient(") and glow.endswith(",var(--thumb-bg)")
    assert " at 0 0,var(--thumb-glow-a)," in glow and " at 100% 0,var(--thumb-glow-b)," in glow


def test_the_edges_as_the_pages_draw_them():
    """Ruling 2526: two layers, the solid top and the tile, a 4 px edge, the wave at its 4:1, inside
    edge.css's @supports."""
    assert SUPPORTS.replace(" ", "") in (ROOT / "signups/static/signups/edge.css").read_text().replace(" ", "")
    inside = block(SUPPORTS)
    assert rule(".thumb-curve", inside) == "--thumb-edge:url(edges/curve.svg) bottom/100% 4px no-repeat"
    assert rule(".thumb-slant", inside) == "--thumb-edge:url(edges/slant.svg) bottom/100% 4px no-repeat"
    assert rule(".thumb-wave", inside) == "--thumb-edge:url(edges/wave.svg) bottom/16px 4px repeat-x"
    mask = "linear-gradient(#000 0 0) top/100% 9px no-repeat,var(--thumb-edge)"
    assert rule(".thumb-curve .thumb-band,.thumb-slant .thumb-band,.thumb-wave .thumb-band", inside) == (
        f"-webkit-mask:{mask};mask:{mask}")
    assert "mask" not in css().replace(inside, "").replace(block(FORCED), "").replace(SUPPORTS, "")


def test_forced_colours():
    """Rulings 2505, 2528: no gradient, no mask; the picture, the band's line, the card, the bar and
    the dot as outlines."""
    inside = block(FORCED)
    assert rule(".look-thumb", inside) == "border-color:CanvasText;background-image:none"
    assert rule(".look-thumb .thumb-band", inside) == "-webkit-mask:none;mask:none;border-bottom:1px solid CanvasText"
    # Lines inside their boxes, which move nothing: «Aa» and the bar stay apart (2550i).
    assert rule(".thumb-card,.thumb-bar,.thumb-dot", inside) == "outline:1px solid CanvasText;outline-offset:-1px"
    assert css().index(SUPPORTS) < css().index(FORCED)  # after the masks, so it wins


def test_forced_colours_draw_no_backplate_behind_the_letters():
    """Ruling 2563: Chrome's backplate behind «Aa» hid the card's top outline. The letters keep
    their own colours, which here are the system's text colour, so there is no backplate."""
    assert rule(".thumb-card::before", block(FORCED)) == "forced-color-adjust:none;color:CanvasText"


def test_every_class_and_property_it_draws_is_one_the_picture_carries():
    drawn = set(re.findall(r"\.(thumb-[a-z]+)", css())) - {"thumb-band", "thumb-card", "thumb-bar", "thumb-dot"}
    assert drawn == CLASSES
    used = set(re.findall(r"var\(--thumb-([a-z-]+)[,)]", css())) - {"edge"}  # a fallback after a comma (Ruling 3950f)
    assert used == set(ORDER)


def test_the_buttons_own_rules_are_unchanged():
    template = TEMPLATE.read_text()
    assert (".appearance-preset{display:inline-flex;align-items:center;gap:.5rem;padding:.4rem .8rem;"
            "border:1px solid var(--body-quiet-color);border-radius:4px;background:var(--body-bg);"
            "color:var(--body-fg);font:inherit;cursor:pointer;max-inline-size:100%}") in template
    assert ".appearance-preset-label{text-align:start;overflow-wrap:anywhere}" in template
    assert ".appearance-preset-row{display:flex;flex-wrap:wrap;gap:.5rem}" in template
    assert "appearance-swatch" not in template  # the dot's rule went with it


# --- where it is linked (Rulings 2503, 2527) ------------------------------------------------------

def test_the_editor_links_it_once_in_its_head(admin_client):
    html = editor(admin_client)
    head = html[:html.index("</head>")]
    assert html.count("look-thumb.css") == head.count(LINK) == 1
    source = TEMPLATE.read_text()
    extrastyle = source[source.index("{% block extrastyle %}"):]
    extrastyle = extrastyle[:extrastyle.index("{% endblock %}")]
    assert extrastyle.startswith("{% block extrastyle %}{{ block.super }}\n"
                                 "<link rel=\"stylesheet\" href=\"{% static 'theming/look-thumb.css' %}\">\n")


@pytest.mark.django_db
def test_a_viewer_gets_it_too(client):
    html = editor(staff_client(client, "view_appearance"))
    assert html.count(LINK) == 1


def test_no_other_template_names_it():
    named = [path for path in ROOT.glob("*/templates/**/*.html") if "look-thumb.css" in path.read_text()]
    # Round 86's sheet shows the look's thumbnail once, as its overview (Ruling 4128).
    assert sorted(named) == sorted([TEMPLATE, TEMPLATE.parent / "sheet.html"])


@pytest.mark.django_db
def test_no_other_admin_page_and_no_members_page_links_it(admin_client, client):
    from tests.factories import make_session

    session = make_session()
    pages = ["/admin/", "/admin/signups/session/", f"/admin/signups/session/{session.pk}/change/",
             "/admin/theming/appearance/phone/?code=x", "/admin/theming/appearance/preview/",
             "/admin/theming/appearance/preview/email/", "/admin/password_change/"]
    for url in pages:
        response = admin_client.get(url, **EN)
        assert response.status_code in (200, 400), url
        assert "look-thumb" not in response.content.decode(), url
    for name, html in member_pages(client).items():
        assert "look-thumb" not in html, name
