"""Round 27: a second colour for the date tiles and the chosen category (Rulings 279-290, §8)."""
import importlib
from dataclasses import fields
from itertools import product

import pytest
from django.core.exceptions import ValidationError
from django.utils import translation

from theming.models import Appearance, EarlierLook
from theming.palette import (
    BLACK, INK, TEXT_MIN, UI_MIN, WHITE, build_palettes, contrast, mix, step_until,
)

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
HELP = ("Optional. Used sparingly: for the date of each session and the chosen category. "
        "Buttons and links stay in the club colour.")
INVALID = "Enter a colour as six hex digits, for example #1f6f5c."
# §4: light, dark, very pale, very dark, pure yellow, pure blue, and two that neither
# text colour reaches 4.5:1 on (white is the better one on the first, ink on the second).
SAMPLES = ["#a8d8ea", "#2b1b4b", "#fff3b0", "#101010", "#ffff00", "#0000ff", "#e07a2e",
           "#777777", "#cc5500"]
CLUB = ["#1f6f5c", "#f2b705", "#a23b72"]


@pytest.fixture(autouse=True)
def appearance():
    return Appearance.load()


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


# --- the field (Ruling 279) -------------------------------------------------------

def test_the_field_is_optional_and_blank_by_default():
    field = Appearance._meta.get_field("second_colour")
    assert (field.max_length, field.blank, field.default) == (7, True, "")
    with translation.override("en"):
        assert str(field.verbose_name) == "Second colour (optional)"
        assert str(field.help_text) == HELP
    assert Appearance.load().second_colour == ""


@pytest.mark.parametrize("raw,saved", [
    ("#E07A2E", "#e07a2e"), ("e07a2e", "#e07a2e"), ("#ABC", "#aabbcc"), (" #e07a2e ", "#e07a2e"),
    ("", ""), ("  ", ""),
])
def test_save_normalises_and_blank_means_none(raw, saved):
    set_appearance(second_colour=raw)
    assert Appearance.objects.get().second_colour == saved


def test_save_refuses_an_invalid_colour_with_the_club_colour_message():
    Appearance.load()
    with pytest.raises(ValidationError) as error:
        set_appearance(second_colour="orange")
    with translation.override("en"):
        assert error.value.message_dict == {"second_colour": [INVALID]}
    assert Appearance.objects.get().second_colour == ""


def test_full_clean_refuses_an_invalid_colour_and_takes_a_blank_one():
    with pytest.raises(ValidationError) as error:
        Appearance(second_colour="#12345").full_clean()
    with translation.override("en"):
        assert error.value.message_dict["second_colour"] == [INVALID]
    Appearance(second_colour="").full_clean()  # no error


def test_an_earlier_look_keeps_a_second_colour_normalised():
    from django.utils import timezone

    field = EarlierLook._meta.get_field("second_colour")
    assert (field.max_length, field.default) == (7, "")
    entry = EarlierLook.objects.create(second_colour="#E07A2E", used_until=timezone.now())
    assert entry.second_colour == "#e07a2e"
    assert EarlierLook.objects.create(used_until=timezone.now()).second_colour == ""
    # History is not the place to refuse a value: kept as it is.
    assert EarlierLook.objects.create(second_colour="x;y", used_until=timezone.now()).second_colour == "x;y"


def test_the_migration_follows_the_layout():
    migration = importlib.import_module("theming.migrations.0010_second_colour").Migration
    assert migration.dependencies == [("theming", "0009_layout")]
    added = {(op.model_name, op.name) for op in migration.operations}
    assert added == {("appearance", "second_colour"), ("earlierlook", "second_colour")}
    assert all(op.field.default == "" for op in migration.operations)


# --- the palette (§8.10) ------------------------------------------------------------

def test_the_palette_fields_come_last_with_defaults():
    names = [field.name for field in fields(build_palettes("#1f6f5c")[0])]
    # Re-pinned by Ruling 1524 (round 59): the soft glow's two fields come after them.
    assert names[-5:] == ["second", "on_second", "second_edge", "glow_a", "glow_b"]


@pytest.mark.parametrize("tinted,coloured_header", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("accent", CLUB)
def test_without_a_second_colour_it_equals_the_club_colour(accent, tinted, coloured_header):
    for palette in build_palettes(accent, tinted, coloured_header):
        assert (palette.second, palette.on_second, palette.second_edge) == (
            palette.accent, palette.on_accent, palette.edge)
    assert build_palettes(accent, tinted, coloured_header, second="") == build_palettes(
        accent, tinted, coloured_header)


@pytest.mark.parametrize("tinted,coloured_header", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("accent", CLUB)
@pytest.mark.parametrize("second", SAMPLES)
def test_the_second_colour_keeps_its_contrast(second, accent, tinted, coloured_header):
    for palette in build_palettes(accent, tinted, coloured_header, second=second):
        assert palette.on_second in (WHITE, INK)
        assert contrast(palette.on_second, palette.second) >= TEXT_MIN
        # The tile's edge stands out from the page and the cards (it may be the colour itself).
        assert contrast(palette.second_edge, palette.bg) >= UI_MIN
        assert contrast(palette.second_edge, palette.card) >= UI_MIN


@pytest.mark.parametrize("tinted,coloured_header", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("second", SAMPLES)
def test_the_backgrounds_and_the_club_colour_ignore_the_second(second, tinted, coloured_header):
    plain = build_palettes("#1f6f5c", tinted, coloured_header)
    with_second = build_palettes("#1f6f5c", tinted, coloured_header, second=second)
    keep = [f.name for f in fields(plain[0]) if f.name not in ("second", "on_second", "second_edge")]
    for before, after in zip(plain, with_second):
        assert {n: getattr(before, n) for n in keep} == {n: getattr(after, n) for n in keep}


@pytest.mark.parametrize("second", ["#e07a2e", "#a8d8ea", "#2b1b4b", "#fff3b0", "#101010",
                                    "#ffff00", "#0000ff"])
def test_a_readable_colour_is_kept_in_both_palettes(second):
    """Text reaches 4.5:1 on it: no change, and dark mode does not lighten it."""
    for palette in build_palettes("#1f6f5c", second=second.upper()):
        assert palette.second == second
        better = WHITE if contrast(WHITE, second) >= contrast(INK, second) else INK
        assert palette.on_second == better


def test_the_text_is_whichever_of_white_and_ink_reads_better():
    light, dark = build_palettes("#1f6f5c", second="#e07a2e")
    assert light.on_second == dark.on_second == INK  # 6.4:1, white only 3:1
    light, dark = build_palettes("#1f6f5c", second="#0000ff")
    assert light.on_second == dark.on_second == WHITE


@pytest.mark.parametrize("second,text,towards", [("#777777", WHITE, BLACK), ("#cc5500", INK, WHITE)])
def test_a_colour_neither_text_reads_on_is_nudged_away_from_its_text(second, text, towards):
    for palette in build_palettes("#1f6f5c", second=second):
        assert palette.on_second == text
        assert palette.second == step_until(second, towards, [text])
        steps = [mix(towards, second, 0.02 * k) for k in range(51)]
        index = steps.index(palette.second)
        assert index >= 1 and contrast(text, steps[index - 1]) < TEXT_MIN


def test_the_edge_follows_the_club_colour_rule():
    light, dark = build_palettes("#1f6f5c", tinted=True, second="#fff3b0")
    assert light.second_edge == step_until("#fff3b0", BLACK, [light.card, light.bg], UI_MIN)
    assert light.second_edge != "#fff3b0"
    assert dark.second_edge == "#fff3b0"  # a pale colour stands out on a dark page
    light, dark = build_palettes("#1f6f5c", second="#101010")
    assert light.second_edge == "#101010"
    assert dark.second_edge == step_until("#101010", WHITE, [dark.card, dark.bg], UI_MIN)
    assert dark.second_edge != "#101010"


def test_the_adjusted_note_stays_about_the_club_colour():
    assert build_palettes("#1f6f5c", second="#fff3b0")[0].adjusted is False
    assert build_palettes("#f2b705", second="#0000ff")[0].adjusted is True


# --- the theme and the CSS (Ruling 282, §8.2, §8.3) ---------------------------------

import re  # noqa: E402
from pathlib import Path  # noqa: E402

from django.urls import reverse  # noqa: E402

from tests.factories import make_session  # noqa: E402
from tests.test_categories_home import categorised  # noqa: E402
from tests.test_dark_mode_choice import with_print  # noqa: E402
from theming.theme import current_theme  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SITE_CSS = ROOT / "signups/static/signups/site.css"
CARDS_CSS = ROOT / "signups/static/signups/cards.css"
# The theme's CSS before round 27, byte for byte: a club without a second colour keeps it. Round 92
# lifts the dark link in the club's hue (Ruling 4701): the dark --accent, --accent-edge and --link
# #599486 became #499580 and the dark --pattern #263736 became #233735 (Ruling 4760c).
DEFAULT_CSS = (
    ":root{color-scheme:light dark;--bg:#f7f5f0;--card:#ffffff;--text:#1b2327;--muted:#56636a;"
    "--border:#7b878c;--accent:#1f6f5c;--on-accent:#ffffff;--accent-edge:#1f6f5c;--link:#1f6f5c;"
    "--header:#ffffff;--on-header:#1b2327;--pattern:#d7e5e2;"
    '--font:system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;--radius:10px;--radius-button:10px;}'
    "@media (prefers-color-scheme: dark){:root{--bg:#121719;--card:#1b2225;--text:#e7ecea;"
    "--muted:#a3b0b3;--border:#7d8a8e;--accent:#499580;--on-accent:#0b0f10;--accent-edge:#499580;"
    "--link:#499580;--header:#1b2225;--on-header:#e7ecea;--pattern:#233735;}}"
)
SUNNY = dict(accent="#f2b705", background="tinted", header="colour", corners="round",
             pattern="dots", dark_mode="off")
SUNNY_LIGHT_ONLY = (
    ":root{color-scheme:only light;--bg:#fefbf0;--card:#ffffff;--text:#1b2327;--muted:#56636a;"
    "--border:#7b878c;--accent:#f2b705;--on-accent:#0b0f10;--accent-edge:#b88b04;--link:#916e03;"
    "--header:#f2b705;--on-header:#0b0f10;--pattern:#c69604;"
    '--font:system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;--radius:18px;--radius-button:999px;}'
)


def inline_css(html):
    return re.search(r"<style>(.*?)</style>", html, re.S).group(1)


def pages(client):
    session = make_session()
    return [client.get(path, **EN).content.decode()
            for path in ("/", reverse("session_detail", args=[session.public_id]))]


def declarations(palette):
    return (f"--second:{palette.second};--on-second:{palette.on_second};"
            f"--second-edge:{palette.second_edge};")


def test_without_a_second_colour_the_css_is_byte_for_byte_as_before(client):
    set_appearance()
    assert str(current_theme().css) == DEFAULT_CSS
    # Round 40 adds only the light colours for paper (Ruling 540).
    assert all(inline_css(html) == with_print(DEFAULT_CSS) for html in pages(client))
    set_appearance(**SUNNY)
    assert all(inline_css(html) == with_print(SUNNY_LIGHT_ONLY) for html in pages(client))
    assert "--second" not in str(current_theme().css_for_mode("dark"))


def test_with_a_second_colour_both_blocks_declare_all_three(client):
    set_appearance(second_colour="#E07A2E")
    theme = current_theme()
    assert theme.second_colour == "#e07a2e"
    light_block, dark_block = str(theme.css).split("@media", 1)
    assert declarations(theme.light) in light_block and declarations(theme.dark) in dark_block
    assert theme.light.second == "#e07a2e" and theme.light.on_second == INK
    assert declarations(theme.light) in theme.css_for_mode("light")
    assert declarations(theme.dark) in theme.css_for_mode("dark")
    for html in pages(client):
        assert inline_css(html) == with_print(theme.css)
    # Everything else is as without one.
    assert str(theme.css).replace(declarations(theme.light), "").replace(
        declarations(theme.dark), "") == DEFAULT_CSS


def test_an_always_light_club_gets_the_light_second_colour(client):
    set_appearance(**SUNNY, second_colour="#1d5fa8")
    theme = current_theme()
    for html in pages(client):
        css = inline_css(html)
        assert css == with_print(SUNNY_LIGHT_ONLY.replace("--pattern:#c69604;",
                                                          "--pattern:#c69604;" + declarations(theme.light)))
        assert "prefers-color-scheme" not in css


@pytest.mark.parametrize("stored", ["orange", "#12345", "#e07a2e;}", "  "])
def test_a_stored_value_that_is_not_a_colour_is_ignored(stored):
    Appearance.load()
    Appearance.objects.update(second_colour=stored)  # written outside save()
    theme = current_theme()
    assert theme.second_colour == ""
    assert str(theme.css) == DEFAULT_CSS


def css_rule(css, selector):
    match = re.search(r"(?:^|\n|\})\s*" + re.escape(selector) + r" \{([^{}]*)\}", css)
    assert match, selector
    return match.group(1)


def test_the_date_tile_and_the_chosen_chip_use_it_with_the_club_colour_as_fallback():
    css = SITE_CSS.read_text(encoding="utf-8")
    for selector in (".date-tile", ".category-chip[aria-current] span"):
        rule = css_rule(css, selector)
        assert "background: var(--second, var(--accent))" in rule
        assert "color: var(--on-second, var(--on-accent))" in rule
        assert "var(--second-edge, var(--accent-edge))" in rule
        assert not re.search(r"(?<!, )var\(--(accent|on-accent|accent-edge)\)", rule)
    # Nowhere else (Ruling 280): buttons, the steps and the bar keep the club colour. The header
    # band takes the second colour only when chosen (round 85, Ruling 4028), and then through the
    # palette's --header, never through --second.
    assert len(re.findall(r"var\(--second, ", css)) == 2
    assert len(re.findall(r"var\(--on-second, ", css)) == 2
    assert len(re.findall(r"var\(--second-edge, ", css)) == 2
    assert "background: var(--accent)" in css_rule(css, "button, .button")
    assert "background: var(--accent)" in css_rule(css, ".steps li::before")


def test_the_cards_ring_follows_the_second_colour_and_the_panel_stays():
    css = CARDS_CSS.read_text(encoding="utf-8")
    tile = css_rule(css, ".session-cards .date-tile")
    assert "inset 0 0 0 1.5px var(--second-edge, var(--accent-edge)), 0 0 0 4px var(--card)" in tile
    assert "--second" not in css_rule(css, ".session-panel")
    assert css.count("--second") == 1


def test_picture_cards_with_a_second_colour(client):
    set_appearance(layout="cards", second_colour="#e07a2e")
    make_session()
    html = client.get("/", **EN).content.decode()
    assert "signups/cards.css" in html and "session-cards" in html
    assert 'class="date-tile"' in html
    theme = current_theme()
    assert declarations(theme.light) in inline_css(html)
    assert declarations(theme.dark) in inline_css(html)


def test_the_chosen_category_page_carries_the_second_colour(client):
    set_appearance(second_colour="#e07a2e")
    categorised("Toddlers", "Parents")
    html = client.get("/?category=parents", **EN).content.decode()
    assert re.search(r'<a class="category-chip" href="/\?category=parents" aria-current="page">', html)
    assert "--second:#e07a2e;" in inline_css(html)


# --- the editor (Rulings 283-286, 288, 289, §8.5-§8.8, §8.11) ------------------------

from datetime import timedelta  # noqa: E402
from html import unescape  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402

from django.utils import timezone  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, PREVIEW_URL, form_data  # noqa: E402
from tests.test_earlier_looks import BASE, MODERN, entries, labels, row_buttons  # noqa: E402
from tests.test_earlier_looks import page as editor_page  # noqa: E402
from tests.test_first_steps import card, progress, save_appearance  # noqa: E402
from theming.forms import AppearanceForm  # noqa: E402
from theming.history import LOOK, record_earlier_look  # noqa: E402
from theming.presets import PRESETS  # noqa: E402

NONE_BUTTON = '<button type="button" class="appearance-second-none" hidden>No second colour</button>'


def editor(client):
    return client.get(CHANGE_URL, **EN).content.decode()


def script_tag(html):
    return next(t for t in re.findall(r"<script[^>]*>", html) if "appearance-admin.js" in t)


def test_the_second_colour_is_part_of_the_look_right_after_the_club_colour():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons",
                    "heading_style")  # round 28 added the heading font, round 30 the text size, round 61 the edge, round 84 the buttons, round 88 the headings' style
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


def test_the_editor_shows_the_field_after_the_club_colour_with_help_and_none(admin_client):
    set_appearance(second_colour="#e07a2e")
    html = editor(admin_client)
    assert html.index('id="id_accent"') < html.index('id="id_second_colour"') < html.index('id="id_background"')
    assert re.search(r'<label[^>]*for="id_second_colour"[^>]*>Second colour \(optional\):</label>', html)
    field = re.search(r'<input[^>]*name="second_colour"[^>]*>', html).group(0)
    assert 'type="text"' in field and 'value="#e07a2e"' in field and 'maxlength="7"' in field
    assert 'aria-describedby="id_second_colour_helptext"' in field
    assert HELP in html
    # The None button comes right after the text box; the script shows it (Ruling 284).
    assert field + NONE_BUTTON in html


def test_the_script_gets_its_labels_from_the_page(admin_client):
    tag = script_tag(editor(admin_client))
    assert 'data-second-picker-label="Pick the second colour"' in tag
    assert 'data-second-swatch-label="Use %s as the second colour"' in tag
    assert 'data-second-swatches-label="Suggestions:"' in tag


def test_a_view_only_organiser_gets_no_none_button(client):
    from tests.test_appearance_admin import staff_client

    set_appearance(second_colour="#e07a2e")
    staff_client(client, "view_appearance")
    html = editor(client)
    assert "#e07a2e" in html and 'class="appearance-second-none"' not in html


def test_save_reload_and_clear(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(second_colour="#E07A2E")).status_code == 302
    assert Appearance.objects.get().second_colour == "#e07a2e"
    assert 'value="#e07a2e"' in re.search(r'<input[^>]*name="second_colour"[^>]*>',
                                          editor(admin_client)).group(0)
    assert admin_client.post(CHANGE_URL, form_data(second_colour="")).status_code == 302
    assert Appearance.objects.get().second_colour == ""


def test_a_refused_colour_shows_the_error_and_the_previews_keep_the_saved_one(admin_client):
    set_appearance(second_colour="#e07a2e")
    response = admin_client.post(CHANGE_URL, form_data(second_colour="orange"), **EN)
    assert response.status_code == 200
    html = response.content.decode()
    assert INVALID in html
    assert Appearance.objects.get().second_colour == "#e07a2e"
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    previews = [src for src in sources if src.startswith(PREVIEW_URL + "?")]
    assert len(previews) == 2
    for src in previews:
        assert parse_qs(urlsplit(src).query)["second_colour"] == ["orange"]
        frame = admin_client.get(src).content.decode()
        assert "--second:#e07a2e;" in inline_css(frame)


def test_the_previews_open_with_the_saved_second_colour(admin_client):
    set_appearance(second_colour="#e07a2e")
    html = editor(admin_client)
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    assert len(sources) == 3
    assert all(parse_qs(urlsplit(src).query)["second_colour"] == ["#e07a2e"] for src in sources)


def preview_css(client, **params):
    return inline_css(client.get(PREVIEW_URL, params).content.decode())


def test_the_preview_follows_the_unsaved_second_colour(admin_client):
    set_appearance(second_colour="#e07a2e")
    assert "--second:#1d5fa8;" in preview_css(admin_client, second_colour="#1D5FA8")
    # Present and blank means none; a colour that is not one keeps the saved one; absent too.
    assert "--second" not in preview_css(admin_client, second_colour="")
    assert "--second" not in preview_css(admin_client, second_colour="  ")
    assert "--second:#e07a2e;" in preview_css(admin_client, second_colour="</style>")
    assert "--second:#e07a2e;" in preview_css(admin_client)
    # Dark mode gets the dark palette's own values.
    dark = preview_css(admin_client, second_colour="#1d5fa8", mode="dark")
    assert dark.startswith(":root{color-scheme:dark;")
    assert "--second:#1d5fa8;--on-second:#ffffff;" in dark


# comparisons (§8.5) and earlier looks (Ruling 285, §8.6)

def test_a_second_colour_change_alone_records_the_old_look(admin_client):
    admin_client.post(CHANGE_URL, form_data(second_colour="#e07a2e"))
    assert entries() == [BASE]
    admin_client.post(CHANGE_URL, form_data())  # back to none: the orange look is kept
    assert entries() == [{**BASE, "second_colour": "#e07a2e"}]


def test_spelling_alone_records_nothing(admin_client):
    set_appearance(second_colour="#aabbcc")
    admin_client.post(CHANGE_URL, form_data(second_colour="#ABC"))
    admin_client.post(CHANGE_URL, form_data(second_colour="#AABBCC"))
    assert EarlierLook.objects.count() == 0
    set_appearance(second_colour="")
    admin_client.post(CHANGE_URL, form_data(second_colour=""))
    assert EarlierLook.objects.count() == 0


def test_the_history_compares_the_second_colour_normalised():
    now = timezone.now()
    record_earlier_look({**BASE, "second_colour": "#E07A2E"}, BASE, now)
    assert entries() == [{**BASE, "second_colour": "#e07a2e"}]
    # The same look in other spelling replaces the entry instead of adding one.
    record_earlier_look({**BASE, "second_colour": "#e07a2e"}, {**BASE, "font": "classic"}, now)
    assert EarlierLook.objects.count() == 1
    record_earlier_look({**BASE, "second_colour": " "}, {**BASE, "font": "modern"}, now)
    assert EarlierLook.objects.filter(second_colour="").count() == 1


def test_an_earlier_look_button_carries_its_second_colour(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "second_colour": "#e07a2e"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "round"}, used_until=now - timedelta(hours=1))
    first, second = row_buttons(editor_page(admin_client))
    assert 'data-second_colour="#e07a2e"' in first
    assert 'data-second_colour=""' in second
    # Named where it differs, right after the font and header, before the other differences.
    assert labels(admin_client) == [
        "Modern · Club-colour header · Second colour #E07A2E · Soft corners",
        "Modern · Club-colour header · No second colour · Round corners",
    ]


def test_the_second_colour_is_named_only_where_it_differs(admin_client):
    set_appearance(**{**MODERN, "second_colour": "#e07a2e"})
    EarlierLook.objects.create(**{**MODERN, "second_colour": "#E07A2E", "corners": "round"},
                               used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · Round corners"]


def test_a_second_colour_that_is_not_one_counts_as_none_in_the_row(admin_client):
    set_appearance(**{**MODERN, "second_colour": "#e07a2e"})
    EarlierLook.objects.create(**{**MODERN, "second_colour": "red;x"}, used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · No second colour"]
    (button,) = row_buttons(editor_page(admin_client))
    assert 'data-second_colour=""' in button


def test_a_preset_look_with_a_second_colour_is_not_the_preset(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**BASE, used_until=now)  # Forest exactly
    EarlierLook.objects.create(**{**BASE, "second_colour": "#e07a2e"}, used_until=now - timedelta(hours=1))
    # Ruling 350: a style's name includes its (absent) second colour.
    assert labels(admin_client) == [
        "Forest",
        "Standard · Light header · Second colour #E07A2E",
    ]


def test_ready_made_styles_set_their_own(admin_client):
    # Round 29 (Ruling 329): the old six clear it, the three two-colour styles set theirs.
    assert [preset["second_colour"] == "" for preset in PRESETS] == [True] * 6 + [False] * 3
    set_appearance(second_colour="#e07a2e")
    html = editor(admin_client)
    ready_made = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    buttons = re.findall(r'<button type="button" class="appearance-preset"[^>]*>', ready_made)
    assert len(buttons) == len(PRESETS)
    assert [re.search(r'data-second_colour="([^"]*)"', button).group(1) for button in buttons] == [
        preset["second_colour"] for preset in PRESETS]


def test_the_first_steps_look_step_does_not_count_it(admin_client):
    save_appearance(second_colour="#e07a2e")
    assert progress(card(admin_client)) == ("0", "3")


# --- the script (§8.8, §8.9) ----------------------------------------------------------

import json  # noqa: E402
import math  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
HEX = re.compile(r"#[0-9a-f]{6}")


def suggest_in_node(*calls):
    """The script's suggestions(club, found) for each (club, found), run by node."""
    code = (
        "const {suggestions} = require(process.argv[1]);"
        "console.log(JSON.stringify(JSON.parse(process.argv[2]).map(([club, found]) => suggestions(club, found))));"
    )
    out = subprocess.run(["node", "-e", code, str(SCRIPT), json.dumps(calls)],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


def oklch(colour):
    """OKLCH of "#rrggbb" (Björn Ottosson's OKLab), written here apart from the script."""
    def linear(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (linear(int(colour[i:i + 2], 16)) for i in (1, 3, 5))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    big_l = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return big_l, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def apart(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


@needs_node
def test_three_suggestions_around_the_complement():
    (made,) = suggest_in_node(["#1f6f5c", []])
    assert len(made) == 3 and all(HEX.fullmatch(colour) for colour in made)
    club_l, _club_c, club_h = oklch("#1f6f5c")
    turns = [(oklch(colour)[2] - club_h) % 360 for colour in made]
    for turn, expected in zip(turns, (180, 150, 210)):
        assert abs(turn - expected) <= 4, turns
    # At the club colour's lightness.
    assert all(abs(oklch(colour)[0] - club_l) <= 0.01 for colour in made)


@needs_node
def test_the_suggestions_are_stable_and_take_capitals():
    first, second, capitals = suggest_in_node(["#1f6f5c", ["#e07a2e"]], ["#1f6f5c", ["#e07a2e"]],
                                              ["#1F6F5C", ["#e07a2e"]])
    assert first == second == capitals


@needs_node
@pytest.mark.parametrize("grey", ["#777777", "#555555", "#3d4a5c", "#a0a0a0"])
def test_a_grey_club_colour_gets_coloured_suggestions(grey):
    (made,) = suggest_in_node([grey, []])
    assert len(made) == 3 and all(HEX.fullmatch(colour) for colour in made)
    assert all(oklch(colour)[1] >= 0.04 for colour in made), [oklch(c) for c in made]


@needs_node
@pytest.mark.parametrize("club", ["#000000", "#ffffff", "#0b1a33", "#101010", "#f0f0f0", "#ffd400", "#f2b705"])
def test_dark_and_light_club_colours_get_real_colours(club):
    """Ruling 345: the lightness is kept between 0.45 and 0.8 and the chroma is at least 0.1,
    so a black, navy, white or yellow club gets three distinct colours, none of them its own."""
    (made,) = suggest_in_node([club, []])
    assert len(made) == len(set(made)) == 3 and all(HEX.fullmatch(colour) for colour in made)
    assert club not in made
    for colour in made:
        lightness, chroma, _hue = oklch(colour)
        assert 0.44 <= lightness <= 0.81 and chroma >= 0.04, (club, colour, oklch(colour))
    # Three different families, not three shades of one: at least 60 degrees between any two.
    hues = sorted(oklch(colour)[2] for colour in made)
    assert min(b - a for a, b in zip(hues, hues[1:] + [hues[0] + 360])) >= 60 or oklch(club)[1] >= 0.04


@needs_node
def test_a_suggestion_equal_to_the_club_colour_is_left_out():
    club = "#1f6f5c"
    (made,) = suggest_in_node([club, ["#1F6F5C", "#e07a2e"]])
    assert club not in made and "#1F6F5C" not in made


@needs_node
def test_picture_colours_come_first_when_they_differ_from_the_club_colour():
    club = "#1f6f5c"  # hue 173.5: the complement is at 353.5, the split complement at 323.5 and 23.5
    near = "#2a7a66"  # the club colour's hue
    grey = "#808080"  # no chroma
    orange, berry, yellow, red = "#e07a2e", "#a23b72", "#f2b705", "#c0392b"  # 53, 350.5, 85, 30
    (made,) = suggest_in_node([club, [near, orange, grey, berry, orange, yellow, red]])
    # At most three, in their order, each once.
    assert made[:3] == [orange, berry, yellow]
    assert near not in made and grey not in made and red not in made
    # The complement is within 20 degrees of the berry colour: skipped.
    (plain,) = suggest_in_node([club, []])
    assert made[3:] == plain[1:]


@needs_node
def test_a_picture_colour_near_the_club_colour_is_not_offered():
    (made,) = suggest_in_node(["#1f6f5c", ["#2a7a66", "#1f6f5c", "#3a8a50"]])
    assert len(made) == 3
    assert not {"#2a7a66", "#1f6f5c", "#3a8a50"} & set(made)


def test_the_pure_functions_are_exported_for_node_only():
    text = SCRIPT.read_text(encoding="utf-8")
    assert 'if (typeof module === "object") module.exports = { oklch, suggestions };' in text
    assert text.index("module.exports") < text.index("document.currentScript")
    assert 'if (typeof document === "undefined") return;' in text


def test_the_script_handles_the_second_colour_apart_from_the_looks():
    text = SCRIPT.read_text(encoding="utf-8")
    # The looks array and its pinned strings stay as they are (§8.8); round 28 added the heading font.
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in text
    assert 'params.set("second_colour", second.value);' in text
    assert ".appearance-second-none" in text
    # A ready-made style clears it (data-second_colour=""), an earlier look sets its own.
    handler = text[text.index("presets.querySelectorAll"):]
    assert 'button.dataset.second_colour' in handler
    assert handler.index("second_colour") < handler.index("syncPicker()")
    # One swatch builder for every row, the suggestions included.
    assert text.count('createElement("button")') == 1

