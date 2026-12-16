"""Round 23 (§8.1): the header pattern's tone never costs readability."""
import colorsys

import pytest

from theming.palette import (
    BLACK, PATTERN_VISIBILITY, TEXT_MIN, WHITE, build_palettes, contrast, mix, pattern_colour,
)
from theming.presets import PRESETS


def _hls(hue, lightness):
    r, g, b = colorsys.hls_to_rgb(hue / 360, lightness, 0.7)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


# 24 hues x 3 lightnesses: the sweep the builder measured (§8.1).
SWEEP = [_hls(hue, lightness) for hue in range(0, 360, 15) for lightness in (0.25, 0.5, 0.75)]


def targets(palette, coloured):
    return (palette.on_header, BLACK, WHITE) if coloured else (palette.link,)


def every_palette(accents, tints=(False, True)):
    for accent in accents:
        for tinted in tints:
            for coloured in (False, True):
                for palette in build_palettes(accent, tinted, coloured):
                    yield accent, coloured, palette


def test_the_sweep_has_72_colours():
    assert len(set(SWEEP)) == 72


@pytest.mark.parametrize("preset", PRESETS, ids=[p["key"] for p in PRESETS])
@pytest.mark.parametrize("coloured", [False, True], ids=["light", "colour"])
def test_every_preset_shows_a_readable_pattern(preset, coloured):
    tinted = preset["background"] == "tinted"
    for palette in build_palettes(preset["accent"], tinted, coloured):
        assert contrast(palette.on_header, palette.pattern) >= TEXT_MIN
        assert contrast(palette.pattern, palette.header) >= 1.2


def test_the_text_stays_readable_over_the_pattern_for_every_colour():
    for accent, coloured, palette in every_palette(SWEEP + [p["accent"] for p in PRESETS]):
        assert contrast(palette.on_header, palette.pattern) >= TEXT_MIN, (accent, coloured)


def test_a_pattern_is_visible_or_dropped():
    for accent, coloured, palette in every_palette(SWEEP):
        if palette.pattern != palette.header:
            assert contrast(palette.pattern, palette.header) >= PATTERN_VISIBILITY, (accent, coloured)


def test_no_palette_of_the_sweep_loses_its_pattern():
    """The builder's measurement: none of the 288 palettes (and their tinted twins) drops."""
    dropped = [(accent, coloured) for accent, coloured, palette in every_palette(SWEEP)
               if palette.pattern == palette.header]
    assert dropped == []


def test_the_blend_is_between_6_and_18_percent_of_a_target():
    for accent, coloured, palette in every_palette(SWEEP):
        blends = {mix(target, palette.header, percent / 100)
                  for target in targets(palette, coloured) for percent in range(6, 19)}
        assert palette.pattern in blends | {palette.header}, (accent, coloured)


def test_a_light_band_blends_towards_the_link_colour():
    light, dark = build_palettes("#1f6f5c")
    assert light.pattern == mix(light.link, light.header, 0.18)
    assert dark.pattern == mix(dark.link, dark.header, 0.18)


def test_a_coloured_band_takes_the_target_that_stands_out_most():
    lake, _ = build_palettes("#1d5fa8", coloured_header=True)
    # White text on the blue band: 18 % and 17 % of white cost the text its 4.5:1.
    assert lake.pattern == mix(WHITE, lake.header, 0.16)
    sunshine, _ = build_palettes("#f2b705", tinted=True, coloured_header=True)
    assert sunshine.pattern == mix(BLACK, sunshine.header, 0.18)


def test_steps_down_one_percent_until_the_text_is_readable():
    header, text = "#1d5fa8", WHITE
    assert contrast(text, mix(WHITE, header, 0.17)) < TEXT_MIN
    assert pattern_colour(header, text, (WHITE,)) == mix(WHITE, header, 0.16)


def test_no_pattern_when_only_less_than_6_percent_keeps_the_text_readable():
    header = "#6e6e6e"  # white text 5.1:1; 5 % of white keeps 4.5:1, 6 % does not
    assert contrast(WHITE, mix(WHITE, header, 0.05)) >= TEXT_MIN
    assert contrast(WHITE, mix(WHITE, header, 0.06)) < TEXT_MIN
    assert pattern_colour(header, WHITE, (WHITE,)) == header


def test_no_pattern_when_the_best_blend_is_too_faint():
    # A near-white target on a white band: readable, but nobody would see it.
    assert contrast(mix("#f4f4f4", WHITE, 0.18), WHITE) < PATTERN_VISIBILITY
    assert pattern_colour(WHITE, "#1b2327", ("#f4f4f4",)) == WHITE


def test_readability_is_never_traded_for_visibility():
    header = "#767676"  # white text 4.54:1
    lighter, darker = mix(WHITE, header, 0.18), mix(BLACK, header, 0.18)
    assert contrast(lighter, header) > contrast(darker, header)  # white would show more...
    assert contrast(WHITE, mix(WHITE, header, 0.06)) < TEXT_MIN  # ...but no step is readable
    assert pattern_colour(header, WHITE, (WHITE, BLACK)) == darker
