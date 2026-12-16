from itertools import product

import pytest

from theming.palette import (
    BLACK, DARK_BG, LIGHT_BG, INK, WHITE, TEXT_MIN, UI_MIN,
    build_palettes, contrast, mix, normalize_hex, step_until,
)

PRESET_COLOURS = ["#1f6f5c", "#1d5fa8", "#a23b72", "#f2b705", "#e4572e", "#3d4a5c",
                  "#1f4e8c", "#2e7d32", "#0e6f7c"]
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
        # Buttons and date tiles keep a visible edge, however light the colour.
        assert contrast(p.edge, p.card) >= UI_MIN and contrast(p.edge, p.bg) >= UI_MIN


def test_plain_backgrounds_and_unchanged_light_buttons():
    light, dark = build_palettes("#1f6f5c")
    assert (light.bg, dark.bg) == (LIGHT_BG, DARK_BG)
    assert light.accent == "#1f6f5c" and light.on_accent == WHITE and light.adjusted is False


def test_sunshine_keeps_yellow_buttons_with_dark_text_and_darker_links():
    light, _ = build_palettes("#f2b705")
    assert light.accent == "#f2b705" and light.on_accent == INK
    assert light.link != "#f2b705" and light.adjusted is True


def test_sunshine_buttons_get_a_darker_edge_in_light_mode():
    light, dark = build_palettes("#f2b705", tinted=True)
    assert light.accent == "#f2b705"  # the button itself stays yellow
    assert light.edge != "#f2b705"
    assert light.edge == step_until("#f2b705", BLACK, [light.card, light.bg], UI_MIN)
    assert dark.edge == dark.accent  # the dark button colour already stands out


def test_readable_colour_is_its_own_edge():
    light, dark = build_palettes("#1f6f5c")
    assert light.edge == light.accent and dark.edge == dark.accent


def test_grey_that_fits_neither_text_colour_gets_a_darker_button():
    """#777777 has 4.48:1 with white and less with ink, so the button is darkened."""
    light, _ = build_palettes("#777777")
    assert light.accent != "#777777"
    assert light.on_accent == WHITE
    assert contrast(WHITE, light.accent) >= TEXT_MIN
    assert light.adjusted is True
    steps = [mix(BLACK, "#777777", 0.02 * k) for k in range(51)]
    # The button is the first 2 % step that white text is readable on.
    button_step = steps.index(light.accent)
    assert button_step >= 1 and contrast(WHITE, steps[button_step - 1]) < TEXT_MIN
    # The link is the first step readable on both the page and the cards.
    link_step = steps.index(light.link)
    assert link_step >= 1
    previous = steps[link_step - 1]
    assert min(contrast(previous, LIGHT_BG), contrast(previous, WHITE)) < TEXT_MIN
    assert min(contrast(light.link, LIGHT_BG), contrast(light.link, WHITE)) >= TEXT_MIN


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
