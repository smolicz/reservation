"""Round 85: a header in the second colour (Rulings 4001-4010; the builder check, 4021-4037, with
the main session's 4038-4040, binds; 4050a- in §4)."""
import importlib
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import set_appearance
from theming.look_code import look_code, read_look_code
from theming.models import Appearance, PlannedLook
from theming.plans import forget_plans
from theming.theme import Theme, current_theme, edge_of, header_of, preview_theme, theme_from

GOLD, NAVY = "#f2b705", "#1f4e8c"
# The default look, fifteen values (round 84).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}
EDGE_HELP = "Seen with the header in the club colour or the second colour."


# --- the value (Rulings 4001, 4002, 4022, 4036.12; plan task 1) --------------------------------

def test_the_header_has_a_third_value_after_the_club_colour():
    field = Appearance._meta.get_field("header")
    assert Appearance.Header.values == ["light", "colour", "second"]
    assert (field.max_length, field.default) == (10, "light")  # "second" fits: no length change
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == [
            ("light", "Light"), ("colour", "Club colour"), ("second", "Second colour")]


def test_the_edge_help_names_both_coloured_headers():
    with translation.override("en"):
        assert str(Appearance._meta.get_field("edge").help_text) == EDGE_HELP


def test_the_migration_alters_the_header_and_the_edges_help():
    migration = importlib.import_module("theming.migrations.0033_header_second").Migration
    assert migration.dependencies == [("theming", "0032_button_style")]
    operations = migration.operations
    assert [(type(op).__name__, op.model_name, op.name) for op in operations] == [
        ("AlterField", "appearance", "edge"), ("AlterField", "appearance", "header")]
    edge, header = (operation.field for operation in operations)
    assert edge.help_text == EDGE_HELP
    assert header.choices == [("light", "Light"), ("colour", "Club colour"), ("second", "Second colour")]
    assert (header.default, header.max_length) == ("light", 10)


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.parametrize("header,second,shown", [
    ("light", "", "light"), ("light", GOLD, "light"),
    ("colour", "", "colour"), ("colour", GOLD, "colour"),
    ("second", GOLD, "second"), ("second", NAVY.upper(), "second"),
    ("second", "", "colour"), ("second", "   ", "colour"),
    ("second", "gold", "colour"),  # unreadable: none, as for the date tile (Ruling 4022)
    ("dark", GOLD, "light"), ("", GOLD, "light"), ("Second", GOLD, "light"),  # unknown: light, as always
])
def test_the_effective_header(header, second, shown):
    assert header_of(Appearance(header=header, second_colour=second)) == shown
    assert theme_from(Appearance(header=header, second_colour=second)).header == shown


def test_the_theme_field_says_its_three_values():
    assert Theme.__dataclass_fields__["header"].default == "light"
    assert theme_from(Appearance()).header == "light"


@pytest.mark.django_db
def test_the_stored_value_is_kept_and_comes_back_with_a_second_colour():
    """Ruling 4002: never rewritten; without a second colour the pages show the club colour."""
    set_appearance(header="second", second_colour=NAVY)
    assert current_theme().header == "second"
    set_appearance(second_colour="")
    assert Appearance.objects.get().header == "second"
    assert current_theme().header == "colour"
    set_appearance(second_colour=GOLD)
    assert Appearance.objects.get().header == "second"
    assert current_theme().header == "second"


@pytest.mark.parametrize("second", [NAVY, ""])
@pytest.mark.parametrize("edge", ["curve", "slant", "wave"])
def test_the_second_header_wears_the_stored_edge(second, edge):
    """Ruling 1702: the shapes show with a coloured header, now either (4021.2)."""
    assert edge_of(Appearance(header="second", second_colour=second, edge=edge)) == edge
    assert theme_from(Appearance(header="second", second_colour=second, edge=edge)).edge == edge


def test_an_unknown_edge_under_the_second_header_is_straight():
    assert edge_of(Appearance(header="second", second_colour=NAVY, edge="zigzag")) == "straight"


@pytest.mark.django_db
def test_a_plan_applies_the_rule_to_its_own_look():
    """Ruling 4024: a planned look carries its own second colour, so the rule reads the plan's."""
    set_appearance(header="light", second_colour="")
    today = timezone.localdate()
    plan = PlannedLook.objects.create(name="Derby", starts_on=today, ends_on=today,
                                      **{**DEFAULT, "header": "second", "second_colour": NAVY})
    assert current_theme().header == "second"
    PlannedLook.objects.filter(pk=plan.pk).update(second_colour="")
    forget_plans()
    assert current_theme().header == "colour"
    assert PlannedLook.objects.get(pk=plan.pk).header == "second"


@pytest.mark.django_db
def test_a_preview_wears_the_rule_too():
    assert preview_theme({**DEFAULT, "header": "second", "second_colour": GOLD}).header == "second"
    assert preview_theme({**DEFAULT, "header": "second"}).header == "colour"


# --- the look code: no version bump (Ruling 4023) ----------------------------------------------

SECOND_CODE = "look4/1f6f5c/1f4e8c/plain/standard/same/soft/soft/none/second/none/list/standard/auto/wave/filled/standard"


def test_a_code_holds_the_second_header_in_its_slot():
    look = {**DEFAULT, "header": "second", "second_colour": NAVY, "edge": "wave"}
    assert look_code(look) == SECOND_CODE
    assert read_look_code(SECOND_CODE) == look
    assert look_code(read_look_code(SECOND_CODE)) == SECOND_CODE


def test_a_code_with_the_second_header_and_no_second_colour_is_read_as_given():
    """Not an error: the stored value is kept everywhere and shown as the club colour (4023)."""
    code = SECOND_CODE.replace("/1f4e8c/", "/-/")
    look = read_look_code(code)
    assert (look["header"], look["second_colour"]) == ("second", "")
    assert look_code(look) == code


# --- the pages (Rulings 4021.3, 4036.3) --------------------------------------------------------

@pytest.mark.django_db
@pytest.mark.parametrize("second", [NAVY, ""])
def test_the_pages_draw_the_band_with_the_one_class(client, second):
    """No new class and no CSS change: the band hangs on site-header-colour and its variables."""
    set_appearance(header="second", second_colour=second, edge="wave", pattern="dots")
    html = client.get("/").content.decode()
    assert '<header class="site-header site-header-colour site-header-pattern-dots edge-wave"' in html


@pytest.mark.django_db
def test_the_light_header_has_no_class(client):
    set_appearance(header="light", second_colour=NAVY, edge="wave")
    html = client.get("/").content.decode()
    assert '<header class="site-header" style=' in html


# --- the palette (Rulings 4028-4031; plan task 2) ---------------------------------------------

import inspect  # noqa: E402
from dataclasses import fields, replace  # noqa: E402

from theming.theme import NOTICE_DARK_CSS  # noqa: E402
from theming.palette import (  # noqa: E402
    BLACK, DARK_BG, DARK_CARD, DARK_TEXT, INK, LIGHT_BG, LIGHT_CARD, TEXT_MIN, WHITE, build_palettes,
    contrast, dark_header, pattern_colour,
)

CLUB = "#1f6f5c"
# The seven colours of the builder check (Ruling 4030), on the plain page of the club colour
# #1f6f5c: (band, its text, its pattern) in light and in dark, worked out by the builder check's
# own script and checked against it here. White and #ff0000 are below.
LIGHT_BANDS = {
    "#f2b705": ("#f2b705", INK, "#c69604"),  # gold
    "#1f4e8c": ("#1f4e8c", WHITE, "#476ea1"),  # navy
    "#111111": ("#111111", WHITE, "#3c3c3c"),
    "#ffffff": ("#ffffff", INK, "#d1d1d1"),  # stands out from neither page nor cards (Ruling 4031)
    "#8fd14f": ("#8fd14f", INK, "#75ab41"),
    "#c2185b": ("#c2185b", WHITE, "#9f144b"),
    "#6b6b6b": ("#6b6b6b", WHITE, "#585858"),
}
DARK_BANDS = {
    # A gold band with ink words under a gold tile since round 92 (Ruling 4702): #6d5000, an ochre
    # band with the page's text and the pattern #806721, before.
    "#f2b705": ("#e6ad00", "#bd8e00"),
    "#1f4e8c": ("#1f4e8c", "#456ca0"),
    "#111111": ("#3e3e3e", "#616161"),  # the floor
    "#ffffff": ("#555555", "#696a6a"),
    "#8fd14f": ("#396300", "#50751e"),
    "#c2185b": ("#9f0046", "#b02e67"),
    "#6b6b6b": ("#555555", "#696a6a"),
}
BAND = ("header", "on_header", "pattern")
# The band's words where they are not the page's text: ink on a light band (Ruling 4702).
DARK_WORDS = {"#f2b705": INK}


def test_the_flag_is_the_last_keyword_and_off_by_default():
    """So every caller, positional or by keyword, and round 82's 3008-palette pins are unchanged."""
    parameters = list(inspect.signature(build_palettes).parameters.values())
    assert parameters[-1].name == "second_header" and parameters[-1].default is False


@pytest.mark.parametrize("second", list(LIGHT_BANDS))
def test_the_light_band_is_the_second_colour_as_the_date_tile_wears_it(second):
    light, _dark = build_palettes(CLUB, coloured_header=True, second=second, second_header=True)
    assert (light.header, light.on_header, light.pattern) == LIGHT_BANDS[second]
    assert (light.header, light.on_header) == (light.second, light.on_second)
    assert contrast(light.on_header, light.header) >= TEXT_MIN
    assert light.pattern == pattern_colour(light.header, light.on_header, (light.on_header, BLACK, WHITE))
    assert contrast(light.on_header, light.pattern) >= TEXT_MIN and contrast(light.pattern, light.header) >= 1.15


@pytest.mark.parametrize("second", list(DARK_BANDS))
def test_the_dark_band_is_the_second_colour_deepened_as_round_82_deepens_the_club_colour(second):
    _light, dark = build_palettes(CLUB, coloured_header=True, second=second, second_header=True)
    band, pattern = DARK_BANDS[second]
    assert (dark.header, dark.on_header, dark.pattern) == (band, DARK_WORDS.get(second, DARK_TEXT), pattern)
    assert (dark.header, dark.on_header) == dark_header(second, dark.bg)  # round 82's dark_band but for gold
    assert contrast(dark.on_header, dark.header) >= TEXT_MIN
    assert contrast(dark.header, DARK_CARD) >= 1.5 and contrast(dark.header, DARK_BG) >= 1.5
    assert dark.pattern == pattern_colour(dark.header, dark.on_header, (dark.on_header, BLACK, WHITE))
    # The date tile keeps the chosen colour: a gold tile on a gold band (Ruling 4029).
    assert dark.second == build_palettes(CLUB, second=second)[1].second


def test_a_colour_its_text_needs_nudged_is_the_band_nudged():
    light, _dark = build_palettes(CLUB, coloured_header=True, second="#777777", second_header=True)
    assert (light.header, light.on_header) == ("#757575", WHITE) == (light.second, light.on_second)


def test_a_bright_red_band_leaves_its_pattern_out():
    """Ruling 4030: no blend stands out 1.15:1; the pattern note's second sentence says so."""
    light, _dark = build_palettes(CLUB, coloured_header=True, second="#ff0000", second_header=True)
    assert light.pattern == light.header


@pytest.mark.parametrize("second", [*LIGHT_BANDS, "#777777", "#ff0000", "#ffff00", "#fff3b0", "#a8d8ea",
                                    "#2b1b4b", "#0000ff", "#e07a2e", "#cc5500"])
@pytest.mark.parametrize("tinted", [False, True])
@pytest.mark.parametrize("background", [{}, {"glow": True}, {"paper": True}])
def test_only_the_band_changes(second, tinted, background):
    """Ruling 4004: buttons, links, the edges, the page, the cards and the date tile keep their
    colours; the glow and paper keep the band (they never touch it)."""
    plain = build_palettes(CLUB, tinted, True, second, **background)
    banded = build_palettes(CLUB, tinted, True, second, **background, second_header=True)
    keep = [field.name for field in fields(plain[0]) if field.name not in BAND]
    for before, after in zip(plain, banded):
        assert {name: getattr(before, name) for name in keep} == {name: getattr(after, name) for name in keep}
    light, dark = banded
    assert light.header == light.second and (dark.header, dark.on_header) == dark_header(second, dark.bg)
    assert contrast(light.on_header, light.header) >= TEXT_MIN and contrast(dark.on_header, dark.header) >= TEXT_MIN
    assert contrast(dark.header, DARK_CARD) >= 1.5 and contrast(dark.header, dark.bg) >= 1.5


@pytest.mark.parametrize("accent", [CLUB, "#f2b705", "#1f4e8c", "#ffffff"])
@pytest.mark.parametrize("tinted", [False, True])
def test_without_a_second_colour_the_flag_is_the_club_colours_band(accent, tinted):
    assert build_palettes(accent, tinted, True, None, second_header=True) == build_palettes(accent, tinted, True)
    assert build_palettes(accent, tinted, True, "", second_header=True) == build_palettes(accent, tinted, True)


def test_the_light_header_palettes_ignore_the_flag_only_through_the_theme():
    """theme_from passes the flag only for the effective second header (Ruling 4022)."""
    light_header = theme_from(Appearance(accent=CLUB, second_colour="#f2b705"))
    assert (light_header.light.header, light_header.dark.header) == (LIGHT_CARD, DARK_CARD)
    without = theme_from(Appearance(accent=CLUB, header="second"))
    coloured = theme_from(Appearance(accent=CLUB, header="colour"))
    assert (without.light, without.dark) == (coloured.light, coloured.dark)


def test_on_a_tinted_page_the_light_band_is_the_same():
    light, _dark = build_palettes(CLUB, True, True, "#f2b705", second_header=True)
    assert light.header == "#f2b705" and light.bg != LIGHT_BG
    assert round(contrast(light.header, light.bg), 2) == 1.67  # Ruling 4030: about 0.01 off the plain page's


# --- the theme's CSS (Ruling 4021.3: no CSS change, the variables carry the band) ---------------

def test_every_css_carries_the_second_band():
    theme = theme_from(Appearance(accent=CLUB, second_colour="#1f4e8c", header="second"))
    light, dark = theme.light, theme.dark
    assert (light.header, dark.header) == ("#1f4e8c", "#1f4e8c")
    css = str(theme.css)
    light_block, dark_block = css.split("@media", 1)
    for block, palette in ((light_block, light), (dark_block, dark)):
        assert f"--header:{palette.header};--on-header:{palette.on_header};--pattern:{palette.pattern};" in block
    for mode, palette in (("light", light), ("dark", dark)):
        for only in (False, True):
            for text in (False, True):
                assert f"--header:{palette.header};" in str(theme.css_for_mode(mode, only=only, text=text))
    page = str(theme_from(Appearance(accent=CLUB, second_colour="#1f4e8c", header="second", dark_mode="on")).page_css)
    assert f"--header:{dark.header};" in page.split("@media print")[0]
    # On paper the print block keeps the light palette, as for the club colour's band.
    assert f"--header:{light.header};" in page.split("@media print")[1]


def test_the_glow_and_paper_keep_the_band_in_the_theme():
    for background in ("glow", "paper"):
        theme = theme_from(Appearance(accent=CLUB, second_colour="#f2b705", header="second", background=background))
        assert theme.light.header == "#f2b705" and theme.dark.header == "#e6ad00", background  # Ruling 4702
        assert theme.admin_palettes is not None


# --- the dark notice band (Ruling 4040) ---------------------------------------------------------

@pytest.mark.parametrize("second", ["#1f4e8c", "#f2b705", ""])
def test_the_dark_notice_band_takes_the_cards_colour_under_the_second_band(second):
    """The second colour's band is a coloured header too: Theme._notice tests != "light"."""
    theme = theme_from(Appearance(accent=CLUB, second_colour=second, header="second", notice_text="Derby"))
    assert theme.header == ("second" if second else "colour")
    assert NOTICE_DARK_CSS in str(theme.css)
    assert NOTICE_DARK_CSS in str(theme.css_for_mode("dark", only=True, text=True))
    assert NOTICE_DARK_CSS not in str(theme.css_for_mode("light", only=True, text=True))
    # Round 82's numbers hold: the band stands 1.5:1 or more from the notice band (the cards).
    assert contrast(theme.dark.header, theme.dark.card) >= 1.5


# --- the browser bar and the home-screen manifest (Ruling 4033; plan task 3) --------------------

import json  # noqa: E402

from theming.icons import render_icon  # noqa: E402


def manifest(client) -> dict:
    return json.loads(client.get("/manifest.webmanifest").content)


@pytest.mark.django_db
def test_the_browser_bar_follows_the_second_band():
    set_appearance(accent=CLUB, header="second", second_colour="#f2b705")
    theme = current_theme()
    assert theme.theme_color_light == theme.light.header == "#f2b705" != theme.light.accent
    assert theme.theme_color_dark == theme.dark.header == "#e6ad00"  # the light band (Ruling 4702)


@pytest.mark.django_db
@pytest.mark.parametrize("values", [{"header": "light", "second_colour": "#f2b705"},
                                    {"header": "colour", "second_colour": "#f2b705"},
                                    {"header": "second", "second_colour": ""}])
def test_without_the_second_band_the_bar_is_as_before(values):
    """The light header's bar is the club colour over a white band, on purpose (round 22); the
    club colour's band is the club colour; "second" with no second colour is that (Ruling 4022)."""
    set_appearance(accent=CLUB, **values)
    theme = current_theme()
    assert theme.theme_color_light == theme.light.accent == CLUB


@pytest.mark.django_db
def test_the_pages_meta_names_the_band(client):
    set_appearance(accent=CLUB, header="second", second_colour="#1f4e8c")
    html = client.get("/").content.decode()
    assert '<meta name="theme-color" content="#1f4e8c" media="(prefers-color-scheme: light)">' in html
    assert '<meta name="theme-color" content="#1f4e8c" media="(prefers-color-scheme: dark)">' in html
    set_appearance(dark_mode="off")
    assert '<meta name="theme-color" content="#1f4e8c">' in client.get("/").content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize("dark_mode, colour", [("auto", "#f2b705"), ("off", "#f2b705"), ("on", "#e6ad00")])
def test_the_manifest_names_the_band_and_the_icons_keep_the_club_colour(client, dark_mode, colour):
    """views.manifest reads theme_color_light, so the installed app's bar is the band's too; the
    page behind and the icons stay the club colour's (round 27, Ruling 280)."""
    set_appearance(accent=CLUB, header="second", second_colour="#f2b705", dark_mode=dark_mode)
    theme = current_theme()
    data = manifest(client)
    assert data["theme_color"] == colour
    assert data["background_color"] == (theme.dark if dark_mode == "on" else theme.light).bg
    coloured = theme_from(Appearance(accent=CLUB, header="colour", dark_mode=dark_mode))
    assert render_icon(theme, None, "icon-192") == render_icon(coloured, None, "icon-192")


@pytest.mark.django_db
def test_the_manifest_is_as_before_without_the_second_band(client):
    set_appearance(accent=CLUB, header="second", second_colour="")
    assert manifest(client)["theme_color"] == CLUB
    set_appearance(header="light", second_colour="#f2b705")
    assert manifest(client)["theme_color"] == CLUB


# --- the editor (Rulings 4007, 4024, 4026, 4027, 4035, 4038; plan task 4) ------------------------

import re  # noqa: E402
from datetime import timedelta  # noqa: E402
from pathlib import Path  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, EN, PREVIEW_URL, form_data, staff_client  # noqa: E402
from tests.test_earlier_looks import labels  # noqa: E402
from theming.models import EarlierLook  # noqa: E402
from theming.thumbs import look_thumb  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FORM_TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/change_form.html"
HEADER_HELP = "The band at the top of every page."
NOTE = "Choose a second colour first."
NOTE_P = f'<p class="appearance-header-note">{NOTE}</p>'
# Ruling 4038, word for word: the note shows while the second colour is empty and «Second colour»
# is the chosen header, by one rule in the editor's inline style block; no script.
SHOW = ('#appearance_form:has(#id_second_colour:placeholder-shown):has(#id_header option[value="second"]:checked)'
        " .appearance-header-note{display:block}")
CLUB_LEFT_OUT = "With this club colour the pattern would hardly show, so it is left out."
SECOND_LEFT_OUT = "With this second colour the pattern would hardly show, so it is left out."


def header_help(html):
    return re.search(r'<div class="help" id="id_header_helptext">\s*<div>(.*?)</div>\s*</div>', html, re.S).group(1)


def pattern_help(html):
    return re.search(r'<div class="help" id="id_pattern_helptext">\s*<div>(.*?)</div>\s*</div>', html, re.S).group(1)


def inline_style(html):
    return re.search(r"<style>\n\.appearance-presets\{.*?</style>", html, re.S).group(0)


@pytest.mark.django_db
def test_the_select_offers_the_second_colour_last_and_never_disabled(admin_client):
    """Ruling 4038: always there, never disabled: a selected disabled option is not posted."""
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    select = re.search(r'<select name="header"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"([^>]*)>([^<]+)</option>', select) == [
        ("light", " selected", "Light"), ("colour", "", "Club colour"), ("second", "", "Second colour")]
    assert "disabled" not in select


@pytest.mark.django_db
@pytest.mark.parametrize("values", [{}, {"header": "second"}, {"header": "second", "second_colour": GOLD}])
def test_the_note_is_always_in_the_header_help(admin_client, values):
    set_appearance(**values)
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert header_help(html) == HEADER_HELP + NOTE_P
    assert html.count(NOTE) == 1
    assert re.search(r'<select name="header"[^>]*aria-describedby="id_header_helptext"', html)


def test_one_inline_rule_shows_the_note():
    """Hidden by its own rule, shown by the one of Ruling 4038, after it; nothing else names it."""
    text = FORM_TEMPLATE.read_text(encoding="utf-8")
    assert text.count("appearance-header-note") == 2
    hide = re.search(r"\n\.appearance-header-note\{display:none;[^}]*\}\n", text)
    assert hide and SHOW in text and text.index(hide.group(0)) < text.index(SHOW)


@pytest.mark.django_db
def test_the_page_carries_the_rule_in_its_style_block(admin_client):
    set_appearance()
    style = inline_style(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert SHOW in style and ".appearance-header-note{display:none;" in style


@pytest.mark.django_db
def test_the_second_colour_box_has_the_placeholder_the_rule_reads(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    box = re.search(r'<input[^>]*id="id_second_colour"[^>]*>', html).group(0)
    assert 'placeholder="Club colour"' in box and 'value=' not in box.replace('value=""', "")


@pytest.mark.django_db
def test_no_script_is_added():
    """Ruling 4038: appearance-admin.js untouched (its size and SHA are pinned elsewhere), no
    header-second.js."""
    assert not (ROOT / "theming/static/theming/header-second.js").exists()
    assert "header-second" not in FORM_TEMPLATE.read_text(encoding="utf-8")


@pytest.mark.django_db
def test_a_viewer_sees_neither_the_select_nor_the_note(client):
    set_appearance(header="second")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="header"' not in html and NOTE not in html
    assert re.search(r"<label[^>]*>\s*Header:?\s*</label>\s*<div class=\"readonly\">Second colour</div>", html)


@pytest.mark.django_db
def test_the_second_header_without_a_second_colour_is_saved_and_shows_the_club_colour(admin_client, client):
    """Ruling 4022: the stored value kept, the pages in the club colour, until a second colour."""
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(header="second", second_colour=""))
    assert response.status_code == 302
    assert Appearance.objects.get().header == "second"
    theme = current_theme()
    assert theme.header == "colour" and theme.light.header == theme.light.accent == CLUB
    html = client.get("/").content.decode()
    assert "site-header-colour" in html and f"--header:{CLUB};" in html
    # The editor keeps showing «Second colour» chosen.
    page = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert '<option value="second" selected>Second colour</option>' in page
    response = admin_client.post(CHANGE_URL, form_data(header="second", second_colour=NAVY))
    assert response.status_code == 302
    assert current_theme().light.header == NAVY
    assert f"--header:{NAVY};" in client.get("/").content.decode()


@pytest.mark.django_db
def test_the_preview_shows_the_band_at_once(admin_client):
    """Ruling 4027: the preview takes the value by itself."""
    html = admin_client.get(PREVIEW_URL, {"header": "second", "second_colour": GOLD}).content.decode()
    assert "site-header-colour" in html and f"--header:{GOLD};" in html
    html = admin_client.get(PREVIEW_URL, {"header": "second", "second_colour": ""}).content.decode()
    assert "site-header-colour" in html and f"--header:{CLUB};" in html


@pytest.mark.django_db
def test_an_earlier_look_names_the_second_colours_header(admin_client):
    """Ruling 4024: the stored value, as every earlier look's header is named (Ruling 195)."""
    modern = {**DEFAULT, "accent": "#a23b72", "font": "modern", "header": "colour"}
    set_appearance(**modern)
    EarlierLook.objects.create(**{**modern, "header": "second"}, used_until=timezone.now())
    EarlierLook.objects.create(**{**modern, "header": "second", "second_colour": "#e07a2e"},
                               used_until=timezone.now() - timedelta(hours=1))
    assert labels(admin_client) == [  # only what differs from the saved look (Ruling 4810, round 93)
        "Second-colour header",
        "Second-colour header · Second colour #E07A2E",
    ]


@pytest.mark.django_db
def test_the_pattern_note_names_the_second_colour_when_it_leaves_the_pattern_out(admin_client):
    set_appearance(accent=CLUB, header="second", second_colour="#ff0000", pattern="dots")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert pattern_help(html).endswith(f'<p class="appearance-pattern-note">{SECOND_LEFT_OUT}</p>')
    assert CLUB_LEFT_OUT not in html


@pytest.mark.django_db
@pytest.mark.parametrize("values, note", [
    ({"accent": "#cc00ff", "header": "second", "second_colour": NAVY}, None),  # navy keeps it
    ({"accent": "#cc00ff", "header": "second", "second_colour": ""}, CLUB_LEFT_OUT),  # the club colour's band
    ({"accent": "#cc00ff", "header": "colour", "second_colour": "#ff0000"}, CLUB_LEFT_OUT),
    ({"accent": CLUB, "header": "colour", "second_colour": "#ff0000"}, None),
], ids=["navy band", "no second colour", "club band", "club band keeps it"])
def test_the_note_follows_the_band_the_pages_draw(admin_client, values, note):
    set_appearance(**values, pattern="waves")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    shown = [text for text in (CLUB_LEFT_OUT, SECOND_LEFT_OUT) if text in html]
    assert shown == ([note] if note else [])


# --- the pictures on the style buttons (Rulings 4007, 4024) ---------------------------------------

def thumb(**changes):
    return look_thumb({**DEFAULT, **changes})


def test_a_style_with_the_second_header_draws_its_band():
    found = thumb(header="second", second_colour=NAVY, edge="wave")
    light, _dark = build_palettes(CLUB, coloured_header=True, second=NAVY, second_header=True)
    assert f"--thumb-band:{light.header};" in found["vars"] and light.header == NAVY
    assert found["classes"] == "thumb-wave" and found["second"] is True


def test_always_dark_draws_the_dark_band():
    found = thumb(header="second", second_colour=GOLD, dark_mode="on")
    assert "--thumb-band:#e6ad00;" in found["vars"] and f"--thumb-second:{GOLD};" in found["vars"]  # Ruling 4702
    assert found["classes"] == "thumb-dark"


def test_without_a_second_colour_the_picture_is_the_club_colours_band():
    assert thumb(header="second", edge="curve") == thumb(header="colour", edge="curve")


# --- the look check's tip (Ruling 4031; plan task 6) --------------------------------------------

from datetime import datetime  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

from theming.look_check import look_check  # noqa: E402

NOW = datetime(2026, 12, 17, 10, 0, tzinfo=ZoneInfo("Europe/Zurich"))
PALE_TEXT = ("The header in the second colour hardly stands out from the page. Pick a deeper second "
             "colour or another header.")
PALE_LINKS = (("Second colour (optional)", "#id_second_colour"), ("Header", "#id_header"))


def tips(**values):
    """The tips of an unsaved look that gives no other tip, with ``values``."""
    with translation.override("en"):
        return look_check(Appearance(contact_email="club@example.ch", **values), NOW)


@pytest.mark.parametrize("second, ratio", [("#ffffff", 1.00), ("#fff3b0", 1.03), ("#ffff00", 1.01),
                                           ("#e0e0e0", 1.21)])
@pytest.mark.parametrize("background", ["plain", "tinted", "glow", "paper"])
def test_a_pale_second_band_gets_a_tip(second, ratio, background):
    found = tips(accent=CLUB, second_colour=second, header="second", background=background)
    assert [(tip.key, tip.text, tip.links) for tip in found] == [("header_second_pale", PALE_TEXT, PALE_LINKS)]
    light = theme_from(Appearance(accent=CLUB, second_colour=second, header="second", background=background)).light
    assert round(min(contrast(light.header, light.bg), contrast(light.header, light.card)), 2) == pytest.approx(ratio, abs=0.02)


@pytest.mark.parametrize("second", ["#f2b705", "#8fd14f", "#1f4e8c", "#a8d8ea", "#c8c8c8"])
def test_a_band_that_stands_out_gets_none(second):
    """Gold 1.67 and light green 1.69 from the page pass; 1.3 is the line (Ruling 4031)."""
    assert tips(accent=CLUB, second_colour=second, header="second") == []


@pytest.mark.parametrize("values", [
    {"header": "colour", "second_colour": "#ffffff"},  # the club colour's band
    {"header": "light", "second_colour": "#fff3b0"},  # the light band: the page's own, on purpose
    {"header": "second", "second_colour": ""},  # no second colour: the club colour's band
    {"header": "second", "second_colour": "", "accent": "#fff3b0"},  # a pale club colour: no tip today either
    {"header": "colour", "second_colour": "", "accent": "#ffffff"},
])
def test_only_the_second_colours_band_is_measured(values):
    assert tips(**{"accent": CLUB, **values}) == []


def test_it_comes_right_after_the_close_second_colour_tip():
    """A pale club colour and a paler second colour close to it: both tips, the colours' first."""
    found = tips(accent="#fff8c0", second_colour="#fff3b0", header="second")
    assert [tip.key for tip in found] == ["second_colour", "header_second_pale"]


@pytest.mark.parametrize("dark_mode, tip", [("on", False), ("auto", True), ("off", True)])
def test_an_always_dark_site_gets_no_tip_about_its_light_page(dark_mode, tip):
    """Ruling 4051a: an always-dark site never shows its light palette. White on club #1f6f5c is
    1.00 from the light cards, but the pages draw the dark band #555555, 2.42:1 from the dark page."""
    found = tips(accent=CLUB, second_colour="#ffffff", header="second", dark_mode=dark_mode)
    assert [tip.key for tip in found] == (["header_second_pale"] if tip else [])
    dark = theme_from(Appearance(accent=CLUB, second_colour="#ffffff", header="second", dark_mode="on")).dark
    assert (dark.header, round(contrast(dark.header, dark.bg), 2)) == ("#555555", 2.42)


# Ruling 4051b: what the band touches besides the page and the cards.
from theming.look_check import PALE_BAND  # noqa: E402
from theming.palette import mix  # noqa: E402

SHOWN = {"notice_text": "Sommerpause"}
PALE_TIP = [("header_second_pale", PALE_TEXT, PALE_LINKS)]


def test_a_band_that_hardly_stands_out_from_the_notice_band_gets_the_tip():
    """Light blue under navy stands 1.41:1 from the page and 1.54:1 from the cards, but 1.27:1 from
    the notice band, 12 % of the navy in the cards' white."""
    look = {"accent": NAVY, "second_colour": "#a8d8ea", "header": "second"}
    assert tips(**look) == []
    assert [(tip.key, tip.text, tip.links) for tip in tips(**look, **SHOWN)] == PALE_TIP
    light = theme_from(Appearance(**look)).light
    notice = mix(light.accent, light.card, 0.12)
    assert (light.header, notice, round(contrast(light.header, notice), 2)) == ("#a8d8ea", "#e4eaf1", 1.27)


def test_the_notice_band_is_mixed_as_site_css_mixes_it():
    """site.css's tint, ``color-mix(in srgb, var(--accent) 12%, var(--card))``: the two colours
    blended per channel in sRGB, as ``mix`` blends them."""
    from theming.theme import NOTICE_TINT, notice_band
    site = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    assert f"background: color-mix(in srgb, var(--accent) {NOTICE_TINT:.0%}, var(--card));" in site
    for accent in (CLUB, NAVY, GOLD, "#ffffff", "#000000"):
        for tinted in (False, True):
            for palette in build_palettes(accent, tinted):
                assert notice_band(palette) == mix(palette.accent, palette.card, 0.12)


@pytest.mark.parametrize("text, days, shown", [("Sommerpause", None, True), ("Sommerpause", 0, True),
                                               ("Sommerpause", -1, False), ("  ", None, False)])
def test_only_a_notice_the_pages_show_then_is_measured(text, days, shown):
    """As theming.theme.notice_of decides (Ruling 506), at the look check's ``now``: the last day
    included, in the club's time zone; a blank text is no notice."""
    until = None if days is None else NOW.date() + timedelta(days=days)
    found = tips(accent=NAVY, second_colour="#a8d8ea", header="second", notice_text=text, notice_until=until)
    assert ("header_second_pale" in [tip.key for tip in found]) == shown


def test_a_band_that_hardly_stands_out_from_the_glow_gets_the_tip():
    """A turquoise band on a deep green club stands 1.32:1 from the page and 1.44:1 from the cards;
    on the glow, 1.05:1 from the club colour's and 1.25:1 from the second colour's."""
    look = {"accent": "#046136", "second_colour": "#4aeee1", "header": "second"}
    assert tips(**look) == []
    assert [(tip.key, tip.text, tip.links) for tip in tips(**look, background="glow")] == PALE_TIP
    light = theme_from(Appearance(**look, background="glow")).light
    assert [round(contrast(light.header, glow), 2) for glow in (light.glow_a, light.glow_b)] == [1.05, 1.25]


@pytest.mark.parametrize("second", ["#ffffff", "#e0e0e0", "#c8c8c8", "#a8d8ea", "#4aeee1", GOLD, NAVY])
@pytest.mark.parametrize("accent", [CLUB, NAVY, "#046136"])
@pytest.mark.parametrize("background", ["plain", "tinted", "paper"])
def test_without_a_notice_and_the_glow_the_page_and_the_cards_decide_as_before(second, accent, background):
    look = {"accent": accent, "second_colour": second, "header": "second", "background": background}
    light = theme_from(Appearance(**look)).light
    pale = min(contrast(light.header, light.bg), contrast(light.header, light.card)) < PALE_BAND
    assert ("header_second_pale" in [tip.key for tip in tips(**look)]) == pale


@pytest.mark.django_db
def test_the_editor_shows_it(admin_client):
    set_appearance(contact_email="club@example.ch", header="second", second_colour="#ffffff")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    tips_box = re.search(r'<section class="appearance-tips".*?</section>', html, re.S).group(0)
    assert PALE_TEXT in tips_box
    assert '<a href="#id_second_colour">Second colour (optional)</a>' in tips_box
    assert '<a href="#id_header">Header</a>' in tips_box


# --- in Chromium (plan task 7): the note comes and goes with the form, no script of its own ------

from tests.test_previews_follow_the_form import in_chromium, needs_chromium  # noqa: E402

THE_NOTE = r"""
await page.goto(base + data.change);
await page.waitForFunction(() => document.querySelector(".appearance-picker"));  // the editor's script has run
const seen = [];
const state = async (step) => seen.push([step, ...await page.evaluate(() => {
  const select = document.querySelector("#id_header");
  const note = document.querySelector(".appearance-header-note");
  return [select.value, document.querySelector("#id_second_colour").value, getComputedStyle(note).display,
          [...select.options].some((option) => option.disabled)];
})]);
await state("loaded");
await page.fill("#id_second_colour", "#1f4e8c");
await state("typed");
await page.fill("#id_second_colour", "");
await state("emptied");
await page.selectOption("#id_header", "colour");
await state("club colour");
await page.selectOption("#id_header", "second");
await state("second again");
await page.fill("#id_second_colour", "#f2b705");
await state("gold");
await page.click(".appearance-second-none");
await state("no second colour");
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_the_note_shows_only_while_the_second_colours_header_has_no_colour(live_server, admin_client):
    """Ruling 4038 in Chromium: by the one rule, live as the organiser types, picks a header or
    presses «No second colour»; no option is ever disabled."""
    set_appearance(header="second", second_colour="")
    seen = in_chromium(live_server, admin_client, THE_NOTE, change=CHANGE_URL)
    assert seen == [
        ["loaded", "second", "", "block", False],
        ["typed", "second", NAVY, "none", False],
        ["emptied", "second", "", "block", False],
        ["club colour", "colour", "", "none", False],
        ["second again", "second", "", "block", False],
        ["gold", "second", GOLD, "none", False],
        ["no second colour", "second", "", "block", False],
    ]
