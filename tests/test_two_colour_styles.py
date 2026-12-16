"""Round 29: ready-made styles with two colours and two fonts (Rulings 329-336, 350, §7)."""
from itertools import product

import pytest
from django.utils import translation
from django.utils.functional import Promise

from tests.test_second_colour import apart, oklch
from theming.palette import TEXT_MIN, UI_MIN, build_palettes, contrast
from theming.presets import PRESETS

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
# The six styles as they were before this round, every old key (Ruling 330).
OLD = [
    {"key": "forest", "label": "Forest", "accent": "#1f6f5c",
     "background": "plain", "font": "standard", "corners": "soft", "header": "light"},
    {"key": "lake", "label": "Lake", "accent": "#1d5fa8",
     "background": "plain", "font": "modern", "corners": "soft", "header": "colour"},
    {"key": "berry", "label": "Berry", "accent": "#a23b72",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "colour"},
    {"key": "sunshine", "label": "Sunshine", "accent": "#f2b705",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "light"},
    {"key": "coral", "label": "Coral", "accent": "#e4572e",
     "background": "tinted", "font": "rounded", "corners": "round", "header": "light"},
    {"key": "slate", "label": "Slate", "accent": "#3d4a5c",
     "background": "plain", "font": "classic", "corners": "square", "header": "colour"},
]
# The three new styles, as in §2 (header keys as in §7.1).
NEW = [
    {"key": "alpine", "label": "Alpine", "accent": "#1f4e8c", "second_colour": "#d52b1e",
     "background": "plain", "font": "modern", "heading_font": "classic", "corners": "soft",
     "header": "colour"},
    {"key": "meadow", "label": "Meadow", "accent": "#2e7d32", "second_colour": "#f4a300",
     "background": "tinted", "font": "standard", "heading_font": "rounded", "corners": "round",
     "header": "light"},
    {"key": "harbour", "label": "Harbour", "accent": "#0e6f7c", "second_colour": "#e4572e",
     "background": "plain", "font": "classic", "heading_font": "modern", "corners": "square",
     "header": "colour"},
]
NEW_KEYS = ["alpine", "meadow", "harbour"]


def style(key):
    return next(preset for preset in PRESETS if preset["key"] == key)


def english(preset):
    with translation.override("en"):
        return {**preset, "label": str(preset["label"])}


# --- the data (Rulings 329, 330) ------------------------------------------------------

def test_nine_styles_the_old_six_first():
    assert [p["key"] for p in PRESETS] == [
        "forest", "lake", "berry", "sunshine", "coral", "slate", "alpine", "meadow", "harbour"]


def test_every_style_sets_the_second_colour_and_the_heading_font():
    keys = {"key", "label", "accent", "second_colour", "background", "font", "heading_font",
            "corners", "header"}
    assert all(set(preset) == keys for preset in PRESETS)  # still no pattern, layout or dark mode


def test_the_old_six_keep_every_old_value_and_set_none_and_same():
    for preset, old in zip(PRESETS[:6], OLD, strict=True):
        assert english(preset) == {**old, "second_colour": "", "heading_font": "same"}


def test_the_new_three_are_as_in_the_spec():
    assert [english(preset) for preset in PRESETS[6:]] == NEW


def test_the_labels_are_translatable():
    assert all(isinstance(preset["label"], Promise) for preset in PRESETS)


# --- the colours are checked (Ruling 331, §7) -----------------------------------------

@pytest.mark.parametrize("tinted,coloured_header", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("key", NEW_KEYS)
def test_the_second_colour_keeps_round_27s_guarantees(key, tinted, coloured_header):
    preset = style(key)
    for palette in build_palettes(preset["accent"], tinted, coloured_header,
                                  second=preset["second_colour"]):
        assert palette.second == preset["second_colour"]  # shown as chosen, never nudged
        assert contrast(palette.on_second, palette.second) >= TEXT_MIN
        # The edge (the colour itself where it is strong enough) on the page and the card.
        assert contrast(palette.second_edge, palette.bg) >= UI_MIN
        assert contrast(palette.second_edge, palette.card) >= UI_MIN


@pytest.mark.parametrize("key", NEW_KEYS)
def test_the_second_colour_is_a_second_hue_not_a_shade(key):
    preset = style(key)
    assert apart(oklch(preset["accent"])[2], oklch(preset["second_colour"])[2]) >= 60
