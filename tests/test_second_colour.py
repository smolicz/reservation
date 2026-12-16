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
    assert names[-3:] == ["second", "on_second", "second_edge"]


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
from theming.theme import current_theme  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SITE_CSS = ROOT / "signups/static/signups/site.css"
CARDS_CSS = ROOT / "signups/static/signups/cards.css"
# The theme's CSS before round 27, byte for byte: a club without a second colour keeps it.
DEFAULT_CSS = (
    ":root{color-scheme:light dark;--bg:#f7f5f0;--card:#ffffff;--text:#1b2327;--muted:#56636a;"
    "--border:#7b878c;--accent:#1f6f5c;--on-accent:#ffffff;--accent-edge:#1f6f5c;--link:#1f6f5c;"
    "--header:#ffffff;--on-header:#1b2327;--pattern:#d7e5e2;"
    '--font:system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;--radius:10px;--radius-button:10px;}'
    "@media (prefers-color-scheme: dark){:root{--bg:#121719;--card:#1b2225;--text:#e7ecea;"
    "--muted:#a3b0b3;--border:#7d8a8e;--accent:#599486;--on-accent:#0b0f10;--accent-edge:#599486;"
    "--link:#599486;--header:#1b2225;--on-header:#e7ecea;--pattern:#263736;}}"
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
    assert all(inline_css(html) == DEFAULT_CSS for html in pages(client))
    set_appearance(**SUNNY)
    assert all(inline_css(html) == SUNNY_LIGHT_ONLY for html in pages(client))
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
        assert inline_css(html) == str(theme.css)
    # Everything else is as without one.
    assert str(theme.css).replace(declarations(theme.light), "").replace(
        declarations(theme.dark), "") == DEFAULT_CSS


def test_an_always_light_club_gets_the_light_second_colour(client):
    set_appearance(**SUNNY, second_colour="#1d5fa8")
    theme = current_theme()
    for html in pages(client):
        css = inline_css(html)
        assert css == SUNNY_LIGHT_ONLY.replace("--pattern:#c69604;",
                                               "--pattern:#c69604;" + declarations(theme.light))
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
    # Nowhere else (Ruling 280): buttons, the steps, the bar and the header keep the club colour.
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
