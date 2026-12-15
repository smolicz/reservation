from itertools import product

import pytest

from theming.palette import (
    BLACK, DARK_BG, LIGHT_BG, INK, WHITE, TEXT_MIN, UI_MIN,
    build_palettes, contrast, mix, normalize_hex, step_until,
)

PRESET_COLOURS = ["#1f6f5c", "#1d5fa8", "#a23b72", "#f2b705", "#e4572e", "#3d4a5c"]
GRID = ["#%02x%02x%02x" % c for c in product(range(0, 256, 51), repeat=3)]


@pytest.mark.parametrize("raw,expected", [
    ("#1f6f5c", "#1f6f5c"), ("1F6F5C", "#1f6f5c"), ("  #1F6F5C ", "#1f6f5c"), ("#AbC", "#aabbcc"),
])
def test_normalize_hex_accepts(raw, expected):
    assert normalize_hex(raw) == expected


@pytest.mark.parametrize("raw", ["red", "#12345", "#1234567", "", "#ggg", "rgb(1,2,3)", "#12;}"])
def test_normalize_hex_rejects(raw):
    with pytest.raises(ValueError):
        normalize_hex(raw)


def test_contrast_matches_wcag_reference_values():
    assert contrast("#000000", "#ffffff") == pytest.approx(21.0)
    assert contrast("#ffffff", "#ffffff") == pytest.approx(1.0)
    assert contrast("#777777", "#ffffff") == pytest.approx(4.48, abs=0.01)


def test_mix_endpoints_and_middle():
    assert mix("#000000", "#ffffff", 1.0) == "#000000"
    assert mix("#000000", "#ffffff", 0.0) == "#ffffff"
    assert mix("#000000", "#ffffff", 0.5) == "#808080"


@pytest.mark.parametrize("accent", PRESET_COLOURS + GRID)
@pytest.mark.parametrize("tinted", [False, True])
def test_every_colour_gives_readable_palettes(accent, tinted):
    for p in build_palettes(accent, tinted):
        for fg in (p.text, p.muted, p.link):
            assert contrast(fg, p.bg) >= TEXT_MIN and contrast(fg, p.card) >= TEXT_MIN
        assert contrast(p.on_accent, p.accent) >= TEXT_MIN
        assert contrast(p.border, p.card) >= UI_MIN and contrast(p.border, p.bg) >= UI_MIN


def test_plain_backgrounds_and_unchanged_light_buttons():
    light, dark = build_palettes("#1f6f5c")
    assert (light.bg, dark.bg) == (LIGHT_BG, DARK_BG)
    assert light.accent == "#1f6f5c" and light.on_accent == WHITE and light.adjusted is False


def test_sunshine_keeps_yellow_buttons_with_dark_text_and_darker_links():
    light, _ = build_palettes("#f2b705")
    assert light.accent == "#f2b705" and light.on_accent == INK
    assert light.link != "#f2b705" and light.adjusted is True


def test_tinted_background_carries_the_colour():
    light, dark = build_palettes("#a23b72", tinted=True)
    assert light.bg == mix("#a23b72", WHITE, 0.06) and dark.bg == mix("#a23b72", DARK_BG, 0.08)


def test_dark_mode_lightens_a_dark_colour():
    _, dark = build_palettes("#1f6f5c")
    assert dark.link != "#1f6f5c" and dark.accent == dark.link and dark.adjusted is True


def test_step_until_keeps_a_colour_that_already_passes():
    assert step_until("#1f6f5c", BLACK, ["#ffffff"], TEXT_MIN) == "#1f6f5c"


def test_step_until_moves_in_two_percent_steps_until_every_background_passes():
    backgrounds = ["#ffffff", "#ffffcc"]
    result = step_until("#f2b705", BLACK, backgrounds, TEXT_MIN)
    assert all(contrast(result, bg) >= TEXT_MIN for bg in backgrounds)
    steps = [mix(BLACK, "#f2b705", 0.02 * k) for k in range(51)]
    previous = steps[steps.index(result) - 1]
    assert not all(contrast(previous, bg) >= TEXT_MIN for bg in backgrounds)
