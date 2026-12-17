"""Round 82: the dark header keeps the club's colour (Rulings 3701, 3701a, 3701b; the builder's
3750a, 3750b; the review's 3752e)."""
import hashlib
from dataclasses import replace
from itertools import product

import pytest

from theming import palette
from theming.palette import (
    BLACK, DARK_BAND_FLOOR, DARK_BAND_LIGHTNESS, DARK_BG, DARK_CARD, DARK_TEXT, GREY_CHROMA, INK,
    LIGHT_BAND_CHROMA, LIGHT_BAND_FROM, LIGHT_BAND_HUES, LIGHT_BAND_LIGHTNESS, TEXT_MIN, WHITE, _channels, _oklch,
    _oklch_colour,
    _srgb, build_palettes, contrast, dark_band, dark_header, pattern_colour, step_until,
)
from theming.presets import PRESETS

# The ten colours of the builder check: the dark header, its text and its pattern, the same on a
# plain and a tinted page. Worked out once, each checked by eye (rust stays rust, amber an ochre,
# blue blue; the hue within a degree), then pasted in. Before this round: #43251e, #564112,
# #163128, #192b52, #322549, #47172d, #2d3032, #25282a, #595d5e and #103535 on the plain page.
# Round 92 keeps a light yellow to orange light (Rulings 4702, 4723): amber's band is amber at its own
# lightness .77 with ink words (#754b00, #e7ecea, #886424 before, an ochre).
PINS = {
    "#b5452b": ("#97280b", "#e7ecea", "#aa4f37"),  # rust
    "#f4a300": ("#f4a300", "#0b0f10", "#c88600"),  # amber, a light band (Ruling 4702)
    "#1f6f4a": ("#106541", "#e7ecea", "#2d7758"),  # green
    "#2a5bd7": ("#1846c1", "#e7ecea", "#3d64cb"),  # blue
    "#7b46b8": ("#6932a3", "#e7ecea", "#8255b3"),  # violet
    "#c2185b": ("#9f0046", "#e7ecea", "#b02e67"),  # raspberry: the gamut takes some chroma at .45
    "#6b6b6b": ("#555555", "#e7ecea", "#696a6a"),  # grey stays grey
    "#000000": ("#3e3e3e", "#e7ecea", "#616161"),  # black: a mid-dark grey, lifted by the floor
    "#ffffff": ("#555555", "#e7ecea", "#696a6a"),  # white: the grey at the cap
    "#0b7a75": ("#00635f", "#e7ecea", "#207672"),  # teal: the gamut takes some chroma at .45
}

# test_header_style's sweep: the ready-made colours, five extremes and a 729-colour grid.
STEPS = (0, 32, 64, 96, 128, 160, 192, 224, 255)
SWEEP = (
    [preset["accent"] for preset in PRESETS]
    + ["#000000", "#ffffff", "#ffff00", "#0000ff", "#808080"]
    + ["#%02x%02x%02x" % rgb for rgb in product(STEPS, repeat=3)]
)


def hue_apart(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def lifted(band: str, bg: str) -> bool:
    return contrast(band, bg) >= DARK_BAND_FLOOR and contrast(band, DARK_CARD) >= DARK_BAND_FLOOR


def test_the_constants():
    assert (DARK_BAND_LIGHTNESS, GREY_CHROMA, DARK_BAND_FLOOR) == (0.45, 0.02, 1.5)
    # The light band (Ruling 4702), from .64 (Ruling 4723), from chroma .06 (Ruling 4761a).
    assert (LIGHT_BAND_FROM, LIGHT_BAND_LIGHTNESS, LIGHT_BAND_HUES) == (0.64, 0.78, (50, 120))
    assert LIGHT_BAND_CHROMA == 0.06


def light_band(accent: str) -> bool:
    """A light yellow to orange, whose dark header stays light (Rulings 4702, 4723, 4761a)."""
    lightness, chroma, hue = _oklch(accent)
    return chroma >= LIGHT_BAND_CHROMA and LIGHT_BAND_HUES[0] <= hue <= LIGHT_BAND_HUES[1] and lightness >= LIGHT_BAND_FROM


@pytest.mark.parametrize("accent", list(PINS))
@pytest.mark.parametrize("tinted", [False, True])
def test_the_ten_colours(accent, tinted):
    _light, dark = build_palettes(accent, tinted, coloured_header=True)
    assert (dark.header, dark.on_header, dark.pattern) == PINS[accent]
    assert dark.header == dark_header(accent, dark.bg)[0]


@pytest.mark.parametrize("accent", list(PINS))
def test_the_ten_colours_keep_their_hue_and_read(accent):
    header, on_header, pattern = PINS[accent]
    lightness, chroma, hue = _oklch(header)
    club_lightness, club_chroma, club_hue = _oklch(accent)
    if club_chroma >= GREY_CHROMA:
        assert chroma >= 0.07 and hue_apart(hue, club_hue) <= 1.1
    else:
        assert chroma < 0.005
    cap = LIGHT_BAND_LIGHTNESS if light_band(accent) else 0.45  # Ruling 4702
    assert lightness <= min(club_lightness, cap) + 0.002 or accent == "#000000"
    assert contrast(on_header, header) >= 5.9
    assert contrast(header, DARK_CARD) >= 1.5 and contrast(header, DARK_BG) >= 1.5
    if accent != "#000000":  # the floor holds only black: the others stand out by far
        assert contrast(header, DARK_CARD) >= 1.95 and contrast(header, DARK_BG) >= 2.2
    assert contrast(on_header, pattern) >= TEXT_MIN and contrast(pattern, header) >= 1.15


@pytest.mark.parametrize("tinted", [False, True])
def test_the_sweep(tinted):
    """Ruling 3701 over test_header_style's 743 colours: the club colour's hue, its chroma as the
    gamut allows, the lightness at most the club colour's and 0.45, unless the floor (Ruling 3701b)
    lifted it, and then no more than it needs; today's text, at least 4.5:1; a grey stays grey.
    Since round 92 a light yellow to orange keeps a light band, at most .78, with ink words
    (Rulings 4702, 4723): 66 of the 743, from chroma .06 (Ruling 4761a; 73 before, with the creams and
    warm greys #a0a080, #c0a080, #c0c0a0, #e0c0a0, #e0e0c0, #ffe0c0 and #ffffe0)."""
    light_bands = 0
    for accent in SWEEP:
        _light, dark = build_palettes(accent, tinted, coloured_header=True)
        band = dark.header
        lightness, chroma, hue = _oklch(band)
        club_lightness, club_chroma, club_hue = _oklch(accent)
        assert band == dark_header(accent, dark.bg)[0], accent
        if light_band(accent):
            light_bands += 1
            assert dark.on_header == INK and contrast(INK, band) >= 5.8, accent
            assert abs(lightness - min(club_lightness, LIGHT_BAND_LIGHTNESS)) <= 0.005, accent
            assert hue_apart(hue, club_hue) <= 3 and chroma <= club_chroma + 0.005, accent
            assert contrast(band, DARK_CARD) >= 1.5 and contrast(band, dark.bg) >= 1.5, accent
            continue
        # The text: by construction the page's own, at least 4.5:1.
        assert dark.on_header == DARK_TEXT and contrast(DARK_TEXT, band) >= TEXT_MIN, accent
        # The floor (Ruling 3701b): 1.5:1 from the cards and the page, so 1.2:1 from the page too.
        assert contrast(band, DARK_CARD) >= 1.5 and contrast(band, dark.bg) >= 1.5, accent
        if club_chroma < GREY_CHROMA:
            assert chroma < 0.01, accent  # no hue is invented
            continue
        # The hue within 3 degrees (at most 2.3 here; Ruling 3750b).
        assert hue_apart(hue, club_hue) <= 3, accent
        # The chroma: the club colour's, less only where the gamut ends at this lightness.
        assert chroma <= club_chroma + 0.005, accent
        assert chroma >= club_chroma - 0.005 or _srgb(lightness, club_chroma, hue) is None, accent
        if lightness > min(club_lightness, DARK_BAND_LIGHTNESS) + 0.005:
            # Lifted by the floor, in OKLCH (Ruling 3750a): a hundredth lower falls short.
            assert not lifted(_oklch_colour(lightness - 0.01, club_chroma, club_hue), dark.bg), accent
    assert light_bands == 66


def test_a_grey_stays_grey_whatever_its_shade():
    for level in range(0, 256, 5):
        grey = "#%02x%02x%02x" % (level, level, level)
        band = dark_band(grey, DARK_BG)
        assert len(set(_channels(band))) == 1, grey
    # A trace of colour below the threshold is dropped, not invented.
    assert _oklch("#6b6b70")[1] < GREY_CHROMA
    assert len(set(_channels(dark_band("#6b6b70", DARK_BG)))) == 1


def test_a_dark_club_colour_is_lifted_in_its_own_colour():
    """Ruling 3750a: a navy stays a navy, not the grey-blue a mix towards white would make."""
    for accent, expected in (("#0b2545", "#243f61"), ("#4a0e0e", "#682b27"), ("#013220", "#184632")):
        band = dark_band(accent, DARK_BG)
        assert band == expected, accent
        assert hue_apart(_oklch(band)[2], _oklch(accent)[2]) <= 1, accent
        assert abs(_oklch(band)[1] - _oklch(accent)[1]) <= 0.003, accent
        assert 1.5 <= contrast(band, DARK_CARD) < 1.56, accent


# --- the text's bisection (Ruling 3752e) -------------------------------------------------------

def test_at_the_cap_the_text_reads_on_every_band():
    """Ruling 3752e: at DARK_BAND_LIGHTNESS the bisection on the text never runs, since the page's
    text stands at least 5.8:1 from every band the gamut allows there."""
    lowest = min(contrast(DARK_TEXT, _oklch_colour(DARK_BAND_LIGHTNESS, chroma / 100, hue))
                 for hue in range(360) for chroma in range(0, 41, 5))
    assert lowest >= 5.8


@pytest.fixture
def cap_at_80(monkeypatch):
    """The lightness cap patched to .8, where the page's text falls short on light club colours,
    so the bisection runs; dark_band's cache and dark_header's (round 92) emptied before and after."""
    monkeypatch.setattr(palette, "DARK_BAND_LIGHTNESS", 0.8)
    dark_band.cache_clear()
    dark_header.cache_clear()
    yield
    dark_band.cache_clear()
    dark_header.cache_clear()


@pytest.mark.parametrize("accent", ["#f4a300", "#87ceeb", "#ffeb3b", "#ff69b4", "#7fffd4", "#e0c0a0", "#ffffff"])
@pytest.mark.parametrize("tinted", [False, True])
def test_the_text_bisection_keeps_the_text_and_the_hue(cap_at_80, accent, tinted):
    """Ruling 3752e: the safety net works. With the cap at .8 the band at the cap is too light for
    the page's text, so the bisection runs; the band it finds reads at 4.5:1 and is as light as
    that allows, in the club colour's hue and its chroma as the gamut allows; a grey stays grey.
    Since round 92 the light yellows and oranges among them take the light band (Ruling 4702), so
    the net is checked on dark_band itself, which every other colour's header still is."""
    club_lightness, club_chroma, club_hue = _oklch(accent)
    chroma = club_chroma if club_chroma >= GREY_CHROMA else 0.0
    assert contrast(DARK_TEXT, _oklch_colour(min(club_lightness, 0.8), chroma, club_hue)) < TEXT_MIN
    _light, dark = build_palettes(accent, tinted, coloured_header=True)
    band = dark_band(accent, dark.bg)
    assert dark.header == (dark_header(accent, dark.bg)[0] if light_band(accent) else band)
    lightness, band_chroma, hue = _oklch(band)
    assert step_until(DARK_TEXT, WHITE, [band]) == DARK_TEXT and contrast(DARK_TEXT, band) >= TEXT_MIN
    assert contrast(DARK_TEXT, _oklch_colour(lightness + 0.01, chroma, club_hue)) < TEXT_MIN
    assert lightness < 0.7  # the text's limit, well under the patched cap and the club colour's
    if chroma:
        assert hue_apart(hue, club_hue) <= 3
        assert band_chroma <= club_chroma + 0.005
        assert band_chroma >= club_chroma - 0.005 or _srgb(lightness, club_chroma, hue) is None
    else:
        assert len(set(_channels(band))) == 1


def test_oklch_round_trips_within_one_level():
    worst = 0
    for rgb in product(range(0, 256, 17), repeat=3):
        colour = "#%02x%02x%02x" % rgb
        back = _srgb(*_oklch(colour))
        assert back is not None, colour
        worst = max(worst, *(abs(x - y) for x, y in zip(_channels(back), rgb)))
    assert worst <= 1


def test_oklch_of_known_colours():
    lightness, chroma, hue = _oklch("#ff0000")
    assert (round(lightness, 3), round(chroma, 3), round(hue, 1)) == (0.628, 0.258, 29.2)
    assert _oklch("#ffffff")[0] == pytest.approx(1, abs=1e-6)
    assert _oklch("#000000")[:2] == (0, 0)
    assert 0 <= _oklch("#0000ff")[2] < 360


def test_out_of_gamut_is_none_and_the_colour_takes_chroma_off():
    assert _srgb(0.45, 0.4, 30) is None
    colour = _oklch_colour(0.45, 0.4, 30)
    lightness, chroma, hue = _oklch(colour)
    assert abs(lightness - 0.45) < 0.005 and hue_apart(hue, 30) < 1.5 and 0.15 < chroma < 0.4
    assert _oklch_colour(0.45, 0.05, 30) == _srgb(0.45, 0.05, 30)


# --- nothing else changes (Ruling 3701) -----------------------------------------------------------

# sha256 of the light palettes, and of the dark ones with the coloured header's three colours
# blanked, over the sweep (plain and tinted, both header styles) and the ready-made colours with
# the glow and with paper: taken at the round's base commit by a script and pasted in.
LIGHT_BEFORE = "45e5b1494e1d79139484ba82e5abd38aff080cb7c20f5f89f286c6d75fee66aa"
# The dark rest re-pinned for Ruling 4701 (round 92): the lifted link, accent and edge, and what
# follows them; the prototype's digest and the code's agree (Ruling 4760c). 83f2105d… before. Then for
# Ruling 4761b: Alpine's red second colour's dark edge on paper, lifted in its hue (#dd5146 → #ea4232),
# the one field that moved; 39202681… before.
DARK_REST_BEFORE = "354351bf6de48625cfd5706b7efd2a4523d8f270cb37db4bfea1f472ff1cb26d"


def test_the_light_palettes_and_the_rest_of_the_dark_ones_are_as_before():
    light, dark = [], []

    def add(palettes, coloured):
        lighter, darker = palettes
        light.append(repr(lighter))
        dark.append(repr(replace(darker, header="", on_header="", pattern="")) if coloured else repr(darker))

    for accent, tinted, coloured in product(SWEEP, (False, True), (False, True)):
        add(build_palettes(accent, tinted, coloured), coloured)
    for preset in PRESETS:
        for background in ({"glow": True}, {"paper": True}):
            for coloured in (False, True):
                add(build_palettes(preset["accent"], False, coloured, preset["second_colour"] or None,
                                   **background), coloured)
    assert len(light) == 3008
    assert hashlib.sha256("\n".join(light).encode()).hexdigest() == LIGHT_BEFORE
    assert hashlib.sha256("\n".join(dark).encode()).hexdigest() == DARK_REST_BEFORE


def test_the_pattern_follows_the_new_band_by_its_own_rule():
    for accent in PINS:
        _light, dark = build_palettes(accent, coloured_header=True)
        assert dark.pattern == pattern_colour(dark.header, dark.on_header, (dark.on_header, BLACK, WHITE))


@pytest.mark.parametrize("second", list(PINS))
def test_a_second_colours_band_is_deepened_as_the_club_colours(second):
    """Round 85 (Ruling 4029): the band in the second colour is ``dark_band`` of it on the club
    colour's page, so on a plain page the ten colours give their own pins whatever the club colour."""
    for accent in ("#1f6f5c", "#f2b705", "#1f4e8c"):
        _light, dark = build_palettes(accent, coloured_header=True, second=second, second_header=True)
        assert (dark.header, dark.on_header, dark.pattern) == PINS[second], accent


def test_the_light_header_is_still_the_card():
    for accent in PINS:
        _light, dark = build_palettes(accent)
        assert (dark.header, dark.on_header) == (DARK_CARD, DARK_TEXT)
