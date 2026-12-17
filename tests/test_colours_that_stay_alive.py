"""Round 92: colours that stay alive (Rulings 4701-4706; the builder check's 4721-4739 and the main
session's 4740-4742 bind over them; the builder's 4760a…)."""
from itertools import product

import pytest

from tests.test_dark_band import SWEEP, hue_apart
from theming.palette import (
    BLACK, DARK_BG, DARK_CARD, GREY_CHROMA, PAPER_ALPHA, TEXT_MIN, UI_MIN, WHITE, _box, _channels, _oklch,
    _oklch_colour, _srgb, build_palettes, contrast, lift_until, mix, step_until,
)

# --- task 1: the dark link keeps the club's hue and chroma (Ruling 4701) ---------------------------

# 4701's table: the dark link on a plain page, the card the lower of page and card. The three
# that read already keep their colour.
DARK_LINKS = {
    "#1f6f5c": "#499580",  # forest
    "#1d5fa8": "#498ad6",  # lake
    "#a23b72": "#ce6399",  # berry
    "#f2b705": "#f2b705",  # sunshine, reads already
    "#e4572e": "#e75930",  # coral
    "#3d4a5c": "#7a899d",  # slate
    "#1f4e8c": "#5889cc",  # alpine
    "#2e7d32": "#4a984c",  # meadow
    "#0e6f7c": "#3f93a0",  # harbour
    "#1f3a5f": "#6b89b4",  # navy
    "#6b2d5c": "#b671a3",  # plum
    "#7a1f2b": "#cd6a6f",  # burgundy
    "#2f5d8a": "#5c8bbb",  # steel blue
    "#f2c400": "#f2c400",  # yellow, reads already
    "#ff9f1c": "#ff9f1c",  # orange, reads already
}
# Before this round: the same colours stepped towards white in sRGB (Ruling 4701's «old»).
DARK_LINKS_BEFORE = {"#1f3a5f": "#79899f", "#6b2d5c": "#a37d9a", "#7a1f2b": "#af7980"}


def reads(colour, backgrounds, minimum=TEXT_MIN):
    return all(contrast(colour, background) >= minimum for background in backgrounds)


def test_a_colour_that_reads_is_returned_as_it_is():
    for colour in ("#f2c400", "#ff9f1c", "#ffffff", "#e7ecea", "#8fd6a6"):
        assert reads(colour, [DARK_BG, DARK_CARD])
        assert lift_until(colour, [DARK_BG, DARK_CARD]) == colour


@pytest.mark.parametrize("colour", ["#1f3a5f", "#6b2d5c", "#7a1f2b"])
def test_navy_plum_and_burgundy_keep_their_colour(colour):
    lifted = lift_until(colour, [DARK_BG, DARK_CARD])
    assert lifted == DARK_LINKS[colour] != DARK_LINKS_BEFORE[colour]
    assert step_until(colour, WHITE, [DARK_BG, DARK_CARD]) == DARK_LINKS_BEFORE[colour]
    lightness, chroma, hue = _oklch(lifted)
    club_lightness, club_chroma, club_hue = _oklch(colour)
    assert hue_apart(hue, club_hue) <= 1.5 and chroma >= 0.99 * club_chroma and lightness > club_lightness
    # The sRGB step greyed them: about half the chroma (Ruling 4701's «why»).
    assert _oklch(DARK_LINKS_BEFORE[colour])[1] < 0.6 * club_chroma


@pytest.mark.parametrize("colour", ["#000000", "#222222", "#3a3a3a", "#6b6b70", "#808080"])
def test_a_grey_stays_grey(colour):
    lifted = lift_until(colour, [DARK_BG, DARK_CARD])
    assert reads(lifted, [DARK_BG, DARK_CARD])
    assert len(set(_channels(lifted))) == 1, lifted


@pytest.mark.parametrize("minimum", [TEXT_MIN, UI_MIN, 7.0])
def test_the_result_reads_against_every_background_and_is_the_lowest_that_does(minimum):
    backgrounds = [DARK_BG, DARK_CARD, "#2a2f31", mix(WHITE, DARK_BG, PAPER_ALPHA[1])]
    for colour in ("#1f3a5f", "#6b2d5c", "#0000ff", "#7b46b8", "#1b2a5e", "#b4462b", "#222222", "#f2c400"):
        lifted = lift_until(colour, backgrounds, minimum)
        assert reads(lifted, backgrounds, minimum), (colour, minimum)
        if lifted != colour:
            lightness, chroma, hue = _oklch(lifted)
            # A hundredth darker falls short: no lighter than it needs.
            club_chroma = _oklch(colour)[1]
            below = _oklch_colour(lightness - 0.01, club_chroma if club_chroma >= GREY_CHROMA else 0.0,
                                  _oklch(colour)[2])
            assert not reads(below, backgrounds, minimum), (colour, minimum)


@pytest.mark.parametrize("accent", list(DARK_LINKS))
@pytest.mark.parametrize("tinted", [False, True])
def test_the_dark_link_of_the_table(accent, tinted):
    _light, dark = build_palettes(accent, tinted)
    if not tinted:
        assert dark.link == DARK_LINKS[accent]
    assert dark.link == lift_until(accent, [dark.bg, DARK_CARD])
    # The dark accent, its text and the edge follow the link (Ruling 4701).
    assert dark.accent == dark.link and dark.edge == step_until(dark.link, WHITE, [DARK_CARD, dark.bg], UI_MIN)


def test_the_light_palettes_are_untouched():
    """Ruling 4701: only dark palettes lift; the light link still steps towards black."""
    for accent in DARK_LINKS:
        light, _dark = build_palettes(accent)
        assert light.link == step_until(accent, BLACK, [light.bg, light.card])


BACKGROUND_KINDS = [(tinted, extra) for tinted in (False, True) for extra in ("plain", "glow", "paper")]


def surfaces_of(dark) -> list[str]:
    """The cards, the page, every glow's box corner and paper's strongest grain pixel."""
    found = [dark.card, dark.bg]
    if dark.glow_a:
        found += [*_box(dark.glow_a, dark.bg), *_box(dark.glow_b, dark.bg)]
    return found


@pytest.mark.parametrize("tinted, extra", BACKGROUND_KINDS)
def test_the_dark_link_sweep(tinted, extra):
    """Ruling 4705: round 82's 743 colours × plain and tinted × plain, glow and paper (4,458
    palettes). The link reads 4.5:1 and the edge 3:1 against the cards, the page, every glow
    corner and the grain's pixel; where it was lifted, its hue within 2.3° of the club colour's,
    its lightness not below it, and its chroma at least 99 % of the club's unless the gamut stops
    it, or less than one sRGB level away (Ruling 4760a); a grey stays a grey."""
    worst_hue, worst_chroma = 0.0, 1.0
    for accent in SWEEP:
        _light, dark = build_palettes(accent, tinted, glow=extra == "glow", paper=extra == "paper")
        backgrounds = surfaces_of(dark)
        if extra == "paper":
            backgrounds.append(mix(WHITE, dark.bg, PAPER_ALPHA[1]))
        assert reads(dark.link, backgrounds), accent
        assert reads(dark.edge, backgrounds, UI_MIN), accent
        if dark.link == accent:
            continue
        lightness, chroma, hue = _oklch(dark.link)
        club_lightness, club_chroma, club_hue = _oklch(accent)
        assert lightness >= club_lightness - 0.002, accent
        if club_chroma < GREY_CHROMA:
            assert chroma < 0.005, accent
            continue
        worst_hue = max(worst_hue, hue_apart(hue, club_hue))
        if _srgb(lightness, club_chroma, club_hue) is not None:
            worst_chroma = min(worst_chroma, chroma / club_chroma)
            assert chroma >= 0.99 * club_chroma - 0.002, accent
    assert worst_hue <= 2.3
    assert worst_chroma >= 0.95


def test_the_glow_and_paper_lift_the_dark_link_and_step_the_light_one():
    """Ruling 4701: ``_with_glow`` and ``_with_paper`` lift the link where ``towards`` is white,
    against the backgrounds they check it on; light palettes step it towards black as before."""
    for accent in ("#1f3a5f", "#7a1f2b", "#1b2a5e", "#f2c400"):
        light, dark = build_palettes(accent, glow=True)
        backgrounds = [dark.card, *dict.fromkeys(_box(dark.glow_a, dark.bg) + _box(dark.glow_b, dark.bg))]
        assert dark.link == lift_until(accent, backgrounds)
        light_backgrounds = [light.card, *dict.fromkeys(_box(light.glow_a, light.bg) + _box(light.glow_b, light.bg))]
        assert light.link == step_until(accent, BLACK, light_backgrounds)
        light, dark = build_palettes(accent, paper=True)
        assert dark.link == lift_until(accent, [dark.card, dark.bg, mix(WHITE, dark.bg, PAPER_ALPHA[1])])
        assert light.link == step_until(accent, BLACK, [light.card, light.bg, mix(BLACK, light.bg, PAPER_ALPHA[0])])


def test_the_pattern_of_the_light_header_follows_the_lifted_link():
    """test_pattern_colour's rule on a dark page with the light header: the link 18 % into the
    band (#263736 before, #233735 now, for the default colour)."""
    _light, dark = build_palettes("#1f6f5c")
    assert dark.pattern == mix(dark.link, dark.header, 0.18) == "#233735"


@pytest.mark.parametrize("accent", ["#1f6f5c", "#f2c400", "#1b2a5e", "#b4462b", "#7b46b8", "#222222", "#eeeeee"])
@pytest.mark.parametrize("second", [None, "#f2c400", "#1b2a5e"])
@pytest.mark.parametrize("tinted", [False, True])
def test_the_dark_pairs_of_the_seven_colours(accent, second, tinted):
    """The pairs a dark page draws with the club colour: the link and the focus ring on the page and
    the cards, the button's words on it, the edges (3:1)."""
    _light, dark = build_palettes(accent, tinted, second=second)
    surfaces = [dark.bg, dark.card]
    assert reads(dark.link, surfaces) and reads(dark.text, surfaces) and reads(dark.muted, surfaces)
    assert contrast(dark.on_accent, dark.accent) >= TEXT_MIN
    assert contrast(dark.on_second, dark.second) >= TEXT_MIN
    assert reads(dark.edge, surfaces, UI_MIN) and reads(dark.second_edge, surfaces, UI_MIN)
    assert reads(dark.accent, surfaces, UI_MIN)  # the filled button stands out from the page


# --- task 2: a light band for light yellow and orange on dark pages (Rulings 4702, 4723) ----------

from theming.palette import (  # noqa: E402
    DARK_BAND_FLOOR, DARK_TEXT, INK, LIGHT_BAND_CHROMA, LIGHT_BAND_FROM, LIGHT_BAND_HUES, LIGHT_BAND_LIGHTNESS,
    dark_band, dark_header, pattern_colour,
)
from theming.models import Appearance  # noqa: E402
from theming.theme import theme_from  # noqa: E402

# Ruling 4702's four: the band and the dark_band it replaces.
LIGHT_BANDS = {
    "#f2b705": ("#e6ad00", "#6d5000"),  # sunshine
    "#f2c400": ("#ddb200", "#685300"),  # yellow
    "#ff9f1c": ("#fe9e1a", "#7a4800"),  # orange
    "#f4a300": ("#f4a300", "#754b00"),  # amber, at its own lightness .77
}
# Ruling 4723: oranges and ochres from lightness .64 to .70, brown bands at .70. (Its #f57c00 has
# lightness .712 and takes the light band at .70 too: #e07a2e instead, Ruling 4760d.)
FROM_64 = ["#c98000", "#d18500", "#e07a2e", "#cf8d60"]


def takes_the_light_band(colour: str) -> bool:
    lightness, chroma, hue = _oklch(colour)
    return chroma >= LIGHT_BAND_CHROMA and LIGHT_BAND_HUES[0] <= hue <= LIGHT_BAND_HUES[1] and lightness >= LIGHT_BAND_FROM


def test_the_light_band_constants():
    """Ruling 4702 with the builder check's .64 (Ruling 4723) for .70, from chroma .06 (Ruling 4761a)."""
    assert (LIGHT_BAND_HUES, LIGHT_BAND_FROM, LIGHT_BAND_LIGHTNESS) == ((50.0, 120.0), 0.64, 0.78)
    assert LIGHT_BAND_CHROMA == 0.06


@pytest.mark.parametrize("accent", list(LIGHT_BANDS))
@pytest.mark.parametrize("tinted", [False, True])
def test_the_four_colours_keep_a_light_band_with_ink_words(accent, tinted):
    _light, dark = build_palettes(accent, tinted, coloured_header=True)
    band, before = LIGHT_BANDS[accent]
    assert (dark.header, dark.on_header) == (band, INK) == dark_header(accent, dark.bg)
    assert dark_band(accent, dark.bg) == before  # dark_band itself is unchanged
    lightness, chroma, hue = _oklch(band)
    club_lightness, club_chroma, club_hue = _oklch(accent)
    assert abs(lightness - min(club_lightness, LIGHT_BAND_LIGHTNESS)) <= 0.005 and hue_apart(hue, club_hue) <= 1.5
    assert contrast(INK, band) >= 9.2
    # The pattern by the coloured band's own rule, readable under the words.
    assert dark.pattern == pattern_colour(band, INK, (INK, BLACK, WHITE))
    assert contrast(INK, dark.pattern) >= TEXT_MIN


@pytest.mark.parametrize("colour", FROM_64)
def test_from_64_the_oranges_are_light_not_brown(colour):
    """Ruling 4723: between .64 and .70 a light band at the colour's own lightness, ink 5.8:1 or
    more; the band .70 would have given is the brown dark_band."""
    lightness = _oklch(colour)[0]
    assert 0.64 <= lightness < 0.70
    band, words = dark_header(colour, DARK_BG)
    assert words == INK and contrast(INK, band) >= 5.8
    assert max(abs(x - y) for x, y in zip(_channels(band), _channels(colour))) <= 1  # its own colour
    assert _oklch(dark_band(colour, DARK_BG))[0] <= 0.45 + 0.002


def test_below_64_and_outside_the_hues_the_band_stays_dark():
    for colour in ("#b07000", "#e4572e", "#ff69b4", "#87ceeb", "#8fd14f", "#ffffff", "#c0c0c0"):
        assert not takes_the_light_band(colour), colour
        band, words = dark_header(colour, DARK_BG)
        assert band == dark_band(colour, DARK_BG) and words == step_until(DARK_TEXT, WHITE, [band])


def test_every_light_band_the_gamut_allows_reads_with_ink():
    """Every band the rule can draw: hue 50°-120°, lightness .64-.78, any chroma the gamut gives.
    Ink at least 5.3:1 (5.38 at .64, hue 51°; the builder check's 5.40 on a coarser grid, Ruling
    4760d), the band far above the floor."""
    lowest = 99.0
    for hue in range(50, 121):
        for step in range(29):
            for chroma in (0.02, 0.05, 0.08, 0.11, 0.14, 0.17, 0.2, 0.25, 0.3):
                band = _oklch_colour(0.64 + step * 0.005, chroma, hue)
                lowest = min(lowest, contrast(INK, band))
                assert contrast(band, DARK_CARD) >= 4 and contrast(band, DARK_BG) >= 4, band
    assert lowest >= 5.3


@pytest.mark.parametrize("tinted", [False, True])
@pytest.mark.parametrize("whose", ["club", "second on green", "second on yellow"])
def test_the_dark_header_sweep(tinted, whose):
    """Ruling 4705 with 4723: round 82's 743 colours, plain and tinted, as the club colour's band and
    as the second colour's on a green and on a yellow club (4,458 palettes): the words 4.5:1 (ink on a
    light band, the page's text elsewhere), the floor 1.5 from the page and the cards, the pattern
    4.5:1 under the words; the band is dark_header's."""
    for colour in SWEEP:
        if whose == "club":
            _light, dark = build_palettes(colour, tinted, coloured_header=True)
        else:
            club = "#1f6f5c" if whose == "second on green" else "#f2c400"
            _light, dark = build_palettes(club, tinted, coloured_header=True, second=colour, second_header=True)
        assert (dark.header, dark.on_header) == dark_header(colour, dark.bg), colour
        assert contrast(dark.on_header, dark.header) >= TEXT_MIN, colour
        assert contrast(dark.header, DARK_CARD) >= DARK_BAND_FLOOR and contrast(dark.header, dark.bg) >= DARK_BAND_FLOOR
        assert contrast(dark.on_header, dark.pattern) >= TEXT_MIN, colour
        if takes_the_light_band(colour):
            assert dark.on_header == INK and contrast(INK, dark.header) >= 5.8, colour
        else:
            assert dark.header == dark_band(colour, dark.bg) and dark.on_header == DARK_TEXT, colour


def test_a_yellow_second_colours_band_is_light_on_a_green_club():
    _light, dark = build_palettes("#1f6f5c", coloured_header=True, second="#f2c400", second_header=True)
    assert (dark.header, dark.on_header) == ("#ddb200", INK)
    # The date tile keeps the chosen colour (Ruling 4029); the link stays the club's.
    assert dark.second == "#f2c400" and dark.link == "#499580"


@pytest.mark.parametrize("values, band", [
    ({"accent": "#f2c400", "header": "colour"}, "#ddb200"),
    ({"accent": "#1f6f5c", "header": "second", "second_colour": "#f2b705"}, "#e6ad00"),
    ({"accent": "#1f3a5f", "header": "colour"}, "#233f64"),
])
def test_the_dark_browser_bar_is_the_band(values, band):
    theme = theme_from(Appearance(**values))
    assert theme.theme_color_dark == theme.dark.header == band


# --- task 3: the tint keeps the club's hue (Ruling 4703) ---------------------------------------------

from tests.test_button_style import BACKGROUNDS, SWEEP as TINT_SWEEP  # noqa: E402
from theming.palette import (  # noqa: E402
    BUTTON_HOVER_LIGHTNESS, BUTTON_HOVER_STEP, BUTTON_TINT_CHROMA, BUTTON_TINT_MIN, BUTTON_TINT_PERCENTS,
    BUTTON_TINT_STEP, button_surfaces, button_tint,
)

# 4701's table: the dark tinted fill and its words on a plain page, light header.
DARK_TINTS = {
    "#1f6f5c": ("#0e2f26", "#6aa897"),
    "#1d5fa8": ("#102b4a", "#6a9fdd"),
    "#a23b72": ("#471b32", "#d882ad"),
    "#f2b705": ("#382700", "#f2b705"),
    "#e4572e": ("#511605", "#ec7e5e"),
    "#3d4a5c": ("#252b33", "#929eaf"),
    "#1f4e8c": ("#162b46", "#769ed5"),
    "#2e7d32": ("#0f3010", "#6bab6c"),
    "#0e6f7c": ("#092d33", "#62a6b1"),
    "#1f3a5f": ("#1f2b3d", "#869ec2"),
    "#6b2d5c": ("#3e2236", "#c58db5"),
    "#7a1f2b": ("#471e21", "#d7888c"),
    "#2f5d8a": ("#182c40", "#79a0c7"),
    "#f2c400": ("#352900", "#f2c400"),
    "#ff9f1c": ("#402200", "#ff9f1c"),
}
# Ruling 4703: the light tints that change, all where no share stood out (glow or paper), and white's.
LIGHT_FALLBACKS = [
    ("#f2c400", "glow", "#f6e0a0"),  # #e5e0cc before
    ("#f2b705", "glow", "#f7da9f"),  # #e6e0cd before
    ("#ff9f1c", "glow", "#ffd5ad"),  # #e7dbca before
    ("#00ff88", "paper", "#a9fbc0"),  # #e0ece7 before
]


def palette_of(accent, background="plain", header=False, second=None, dark=True):
    light, dark_palette = build_palettes(accent, tinted=background == "tinted", coloured_header=header,
                                         second=second, glow=background == "glow", paper=background == "paper")
    return (dark_palette, WHITE) if dark else (light, BLACK)


def test_the_tint_constants():
    assert (BUTTON_TINT_CHROMA, BUTTON_TINT_STEP, BUTTON_HOVER_LIGHTNESS) == (0.5, 0.01, 0.04)


@pytest.mark.parametrize("accent", list(DARK_TINTS))
def test_the_dark_tints_of_the_table(accent):
    palette, towards = palette_of(accent)
    tint, _hover, ink = button_tint(palette, towards)
    assert (tint, ink) == DARK_TINTS[accent]


def oklch_rule(palette, towards, paper=False):
    """Ruling 4703's rule worked out here on its own: the accent's hue and half its chroma (a grey
    stays grey), the lightness moved from the card's in steps of .01 until the tint stands 1.1 from
    every surface; the hover .04 further."""
    surfaces = button_surfaces(palette, towards, paper)
    start = _oklch(palette.card)[0]
    _lightness, chroma, hue = _oklch(palette.accent)
    chroma = 0.0 if chroma < GREY_CHROMA else chroma / 2
    sign = 1 if towards == WHITE else -1
    for k in range(1, 101):
        tint = _oklch_colour(start + sign * 0.01 * k, chroma, hue)
        if all(contrast(tint, surface) >= 1.1 for surface in surfaces):
            return tint, _oklch_colour(start + sign * 0.01 * (k + 4), chroma, hue), k
    raise AssertionError("no tint")


def share_rule(palette, surfaces):
    """The light page's rule as before (Rulings 3904, 3930): the first share that stands out."""
    for percent in BUTTON_TINT_PERCENTS:
        tint = mix(palette.accent, palette.card, percent / 100)
        if all(contrast(tint, surface) >= BUTTON_TINT_MIN for surface in surfaces):
            return tint, mix(palette.accent, palette.card, min(percent + BUTTON_HOVER_STEP, 70) / 100)
    return None


@pytest.mark.parametrize("accent, background, tint", LIGHT_FALLBACKS)
def test_where_no_share_stands_out_the_light_tint_keeps_the_hue(accent, background, tint):
    palette, towards = palette_of(accent, background, dark=False)
    paper = background == "paper"
    assert share_rule(palette, button_surfaces(palette, towards, paper)) is None
    found, hover, _ink = button_tint(palette, towards, paper)
    assert found == tint and (found, hover) == oklch_rule(palette, towards, paper)[:2]
    assert hue_apart(_oklch(found)[2], _oklch(palette.accent)[2]) <= 2


def test_whites_tint_is_a_grey():
    """Ruling 4703 for 3930's white: no share of it stands out from the white card, and the tint is a
    grey, #e8e8e8 as before, its hover #dbdbdb (#dddddd before)."""
    palette, towards = palette_of("#ffffff", dark=False)
    tint, hover, ink = button_tint(palette, towards)
    assert (tint, hover) == ("#e8e8e8", "#dbdbdb")
    assert len(set(_channels(tint))) == len(set(_channels(hover))) == 1
    assert contrast(ink, hover) >= TEXT_MIN


@pytest.mark.parametrize("accent", TINT_SWEEP)
@pytest.mark.parametrize("background", BACKGROUNDS)
def test_the_tint_sweep(accent, background):
    """Ruling 4705's 672 cases: test_button_style's 21 colours × 4 backgrounds × both headers × with
    and without a second colour × light and dark. The tint 1.1 from every surface, the words 4.5:1
    on the tint, the hover and every surface, the hover a step further, the edge 3:1; on a light page
    the share as before where one stands out, else (and always on a dark page) the OKLCH rule."""
    paper = background == "paper"
    for header, second, dark in product((False, True), (None, "#2e86ab"), (False, True)):
        palette, towards = palette_of(accent, background, header, second, dark)
        surfaces = button_surfaces(palette, towards, paper)
        tint, hover, ink = button_tint(palette, towards, paper)
        where = (accent, background, header, second, dark)
        assert min(contrast(tint, surface) for surface in surfaces) >= BUTTON_TINT_MIN, where
        assert min(contrast(ink, colour) for colour in (tint, hover, *surfaces)) >= TEXT_MIN, where
        assert contrast(hover, palette.card) > contrast(tint, palette.card), where
        assert min(contrast(palette.edge, surface) for surface in surfaces) >= UI_MIN, where
        assert ink == step_until(palette.link, towards, [tint, hover, *surfaces]), where
        shared = None if dark else share_rule(palette, surfaces)
        if shared:
            assert (tint, hover) == shared, where
            continue
        assert (tint, hover) == oklch_rule(palette, towards, paper)[:2], where
        _lightness, chroma, hue = _oklch(tint)
        club_chroma, club_hue = _oklch(palette.accent)[1:]
        if club_chroma < GREY_CHROMA:
            assert len(set(_channels(tint))) == 1, where
        else:
            assert chroma <= club_chroma / 2 + 0.005, where
            if chroma >= 0.02:  # the hue of a dark, near-grey tint is the hex rounding's (2.7° at .018)
                assert hue_apart(hue, club_hue) <= 2, where


def test_the_sweep_changes_only_the_fallbacks_on_light_pages():
    """Ruling 4705: of the 336 light cases, the ones where no share stands out take the OKLCH
    rule (the builder check's 72, all fallbacks); every dark one does."""
    fallbacks = 0
    for accent, background in product(TINT_SWEEP, BACKGROUNDS):
        for header, second in product((False, True), (None, "#2e86ab")):
            palette, towards = palette_of(accent, background, header, second, dark=False)
            if share_rule(palette, button_surfaces(palette, towards, background == "paper")) is None:
                fallbacks += 1
    assert fallbacks == 72


# --- task 4: the phone's bar always filled (Ruling 4704) ------------------------------------------

import re  # noqa: E402
from pathlib import Path  # noqa: E402

from django.core.cache import cache  # noqa: E402
from django.urls import reverse  # noqa: E402

from tests.factories import make_session  # noqa: E402
from tests.test_appearance_admin import set_appearance  # noqa: E402
from tests.test_button_style import MEASURE, hex_of, specificity  # noqa: E402
from tests.test_card_style import rules  # noqa: E402
from tests.test_organisers_pages_tidy import in_chromium, needs_chromium, site  # noqa: E402
from tests.test_the_session_page import LONG  # noqa: E402
from theming.theme import current_theme  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BUTTONS_CSS = ROOT / "signups/static/signups/buttons.css"
BAR_CSS = ROOT / "signups/static/signups/signup-bar.css"
LEFT_OUT = ":not(.secondary, .danger, .signup-bar)"


def test_every_style_rule_leaves_the_bar_out():
    """Ruling 4704: the three styles, their hovers, Bold's press and the forced-colours line each
    end in ``:not(.secondary, .danger, .signup-bar)``; the outlined secondary's thinner line is the
    one rule without it (the bar is never secondary). No rule names the bar otherwise, so the four
    bar rules (Outlined's card fill, Bold's shadow and offset, the ring colour, the forced colours of
    3954a) are gone."""
    css = BUTTONS_CSS.read_text(encoding="utf-8")
    found = rules(css)
    assert len(found) == 9
    for _context, selector, _declarations in found:
        if selector == '[data-buttons="outlined"] .secondary':
            continue
        assert selector.endswith(LEFT_OUT) and selector.count("signup-bar") == 1, selector
    code = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    assert "signup-bar" not in code.replace(LEFT_OUT, "")
    assert "--card" not in code and "rgb(0 0 0" not in code and "ButtonFace" not in code


def test_the_sheet_within_its_cap_of_2100_bytes():
    """Ruling 4704: 2,450 bytes before; the builder measured 2,030, this tree 2,035 (Ruling 4760g)."""
    assert 0 < BUTTONS_CSS.stat().st_size <= 2100


def test_the_main_buttons_keep_their_weight():
    """Ruling 4704: ``:not()`` counts its most specific argument, so (0,3,2) as before; the hovers and
    the press (0,5,0)."""
    css = BUTTONS_CSS.read_text(encoding="utf-8")
    for style in ("tinted", "outlined", "bold"):
        selector = f'[data-buttons="{style}"] :is(main button[type="submit"], .button){LEFT_OUT}'
        assert selector in css and specificity(selector) == (0, 3, 2), style
    for _context, selector, _declarations in rules(css):
        if ":hover" in selector or ":active" in selector:
            assert specificity(selector) == (0, 5, 0), selector


def test_the_bar_is_drawn_by_its_own_sheet():
    """Ruling 4704: signup-bar.css draws the bar as Filled shows it: its one shadow, the ring in
    ``--on-accent`` inside it and, in forced colours, ButtonText on ButtonFace with a 2px line."""
    bar = BAR_CSS.read_text(encoding="utf-8")
    assert bar.count("box-shadow: 0 -2px 12px rgb(0 0 0 / .12)") == 1
    assert ".signup-bar:focus-visible { outline: 3px solid var(--on-accent); outline-offset: -.35rem; }" in bar
    assert "  .signup-bar { color: ButtonText; background: ButtonFace; border: 2px solid ButtonText; }" in bar


# The bar at a phone's foot, as Filled draws it: the club colour, its words, its shadow and,
# focused, its ring inside it.
@needs_chromium
@pytest.mark.django_db
def test_in_chromium_the_bar_is_filled_in_every_style(client):
    """Ruling 4704: at 390 px, light and dark, for a navy club (white words) and a yellow one (dark
    words), the bar in every style is the filled bar: the palette's accent, its on-accent words and
    ring, signup-bar.css's shadow; before, tinted showed the tint, outlined the card."""
    session = make_session(title="Basteln", description=LONG)  # the form below the screen: the bar shows
    url = reverse("session_detail", args=[session.public_id])
    sites, visits, keys = {}, [], []
    for accent, mode, style in product(("#1b2a5e", "#f2c400"), ("light", "dark"), ("filled", "tinted", "outlined", "bold")):
        set_appearance(accent=accent, buttons=style, card_style="soft", dark_mode="on" if mode == "dark" else "off")
        cache.clear()
        name = f"{accent[1:]}-{mode}-{style}"
        sites[name] = site(client, [url])
        theme = current_theme()
        keys.append((accent, mode, style, theme.dark if mode == "dark" else theme.light))
        visits.append({"site": name, "url": url, "width": 390, "measure": MEASURE})
    filled = {}
    for (accent, mode, style, palette), seen in zip(keys, in_chromium(sites, visits), strict=True):
        where = (accent, mode, style)
        bar = seen["bar"]
        assert bar["focused"] and (bar["ringStyle"], bar["ringWidth"], bar["ringOffset"]) == ("solid", "3px", "-5px"), where
        assert (hex_of(bar["bg"]), hex_of(bar["color"]), hex_of(bar["ring"])) == (
            palette.accent, palette.on_accent, palette.on_accent), where
        assert bar["shadow"] == "rgba(0, 0, 0, 0.12) 0px -2px 12px 0px", where
        assert contrast(palette.on_accent, palette.accent) >= TEXT_MIN, where
        if style == "filled":
            filled[(accent, mode)] = bar
        assert bar == filled[(accent, mode)], where


# --- task 5: the dark pages in Chromium, every pair measured (Rulings 4701-4704, 4730) -------------

import json  # noqa: E402
import subprocess  # noqa: E402
from datetime import timedelta  # noqa: E402

from django.utils import timezone  # noqa: E402

from signups.models import Category  # noqa: E402
from tests.factories import make_signup  # noqa: E402
from tests.test_organisers_pages_tidy import VISIT  # noqa: E402
from theming.palette import dark_header  # noqa: E402

# The suite's visit in the scheme a visit names: always dark needs none, auto-dark the device's.
NEW_PAGE = "const page = await context.newPage();"
SCHEME_VISIT = VISIT.replace(NEW_PAGE, NEW_PAGE + " if (visit.scheme) await page.emulateMedia({ colorScheme: visit.scheme });")
# Every pair a page draws, as Chromium computes it: each piece of text against the colours behind
# it (4.5:1, large text 3:1), each main button's fill or line against what is around it, each focus ring (every element
# focused as a keyboard reaches it) against what is around it or, inside, under it. A phone has no
# classic scrollbar: up to 430 px the suite's visit lays the page out at its width (Rulings 4371a, 5106).
WALK = r"""() => {
  const parse = (value) => {
    const m = /rgba?\(([^)]+)\)/.exec(value);
    if (!m) return null;
    const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  };
  const over = (top, under) => top[3] >= 1 ? top : [0, 1, 2].map((i) => top[i] * top[3] + under[i] * (1 - top[3])).concat([1]);
  const lum = (c) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
  };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const hex = (c) => "#" + c.slice(0, 3).map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
  const root = parse(getComputedStyle(document.documentElement).backgroundColor);
  const page = parse(getComputedStyle(document.body).backgroundColor);
  const base = page && page[3] > 0 ? over(page, root && root[3] > 0 ? root : [255, 255, 255, 1]) : (root || [255, 255, 255, 1]);
  // The opaque colour behind an element's own content: its and its ancestors' backgrounds, composed;
  // none under a picture (the header's pattern is drawn faint on its band: test_dark_band's 4.5).
  const behind = (el) => {
    const layers = [];
    for (let e = el; e && e !== document.body && e !== document.documentElement; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage !== "none" && !e.matches(".site-header")) return null;
      const c = parse(s.backgroundColor);
      if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
    }
    let colour = base;
    for (const layer of layers.reverse()) colour = over(layer, colour);
    return colour;
  };
  const shown = (el) => {
    const s = getComputedStyle(el);
    if (s.visibility !== "visible" || s.display === "none") return false;
    const box = el.getBoundingClientRect();
    if (box.width < 2 || box.height < 2) return false;
    for (let e = el; e; e = e.parentElement) {
      const t = getComputedStyle(e);
      if (Number(t.opacity) < 1 || (t.clip !== "auto" && t.position === "absolute")) return false;
      if (t.clipPath && t.clipPath !== "none" && t.clipPath.startsWith("inset(50%")) return false;
    }
    return true;
  };
  const kind = (el) => {
    if (el.closest(".site-header")) return "band";
    if (el.closest(".signup-bar")) return "bar";
    if (el.closest(".chip, .date-state, .status-waiting, .room-chip")) return "chip";
    if (el.closest(".date-tile")) return "tile";
    if (el.closest(".button, button")) return el.closest(".secondary, .danger, .lang") ? "other button" : "button";
    if (el.closest("a")) return "link";
    if (el.closest(".notice-band")) return "notice";
    return "text";
  };
  const name = (el) => el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).join(".") : "");
  const out = { texts: {}, rings: {}, edges: {}, failures: [], skipped: 0, counted: 0 };
  const note = (table, key, value, what) => {
    if (!(key in table) || value < table[key].ratio) table[key] = { ratio: Math.floor(value * 100) / 100, what };
  };
  for (const el of document.querySelectorAll("body *")) {
    if (el.closest("svg, script, style, template, noscript, option")) continue;
    const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!own || !shown(el) || el.matches(":disabled")) continue;
    const bg = behind(el);
    if (!bg) { out.skipped += 1; continue; }
    const s = getComputedStyle(el);
    const colour = over(parse(s.color), bg);
    const value = ratio(colour, bg);
    // Large text, 3:1 (WCAG 1.4.3): 18pt, or 14pt bold.
    const size = parseFloat(s.fontSize), large = size >= 24 || (size >= 18.66 && Number(s.fontWeight) >= 700);
    out.counted += 1;
    const what = `${name(el)} ${hex(colour)} on ${hex(bg)}`;
    note(out.texts, kind(el) + (large ? " (large)" : ""), value, what);
    if (value < (large ? 3 : 4.5)) out.failures.push(`text ${what} ${value.toFixed(2)} «${el.textContent.trim().slice(0, 30)}»`);
  }
  // A tinted button is told by its words and its place, not its fill (Ruling 3904's 1.1).
  for (const el of document.querySelectorAll(".button, main button[type=submit]")) {
    if (!shown(el) || el.matches(".secondary, .danger")) continue;
    const s = getComputedStyle(el);
    const around = behind(el.parentElement) || base;
    const fill = parse(s.backgroundColor);
    const line = parseFloat(s.borderTopWidth) >= 1 ? over(parse(s.borderTopColor), around) : null;
    const style = document.documentElement.getAttribute("data-buttons") || "filled";
    const edge = Math.max(fill && fill[3] >= 1 ? ratio(fill, around) : 1, line ? ratio(line, around) : 1);
    const key = el.matches(".signup-bar") ? "bar" : `button (${style})`;
    note(out.edges, key, edge, `${name(el)} ${fill ? hex(over(fill, around)) : ""}/${line ? hex(line) : ""} on ${hex(around)}`);
    if (edge < 3 && (style !== "tinted" || el.matches(".signup-bar"))) out.failures.push(`edge ${key} ${name(el)} ${edge.toFixed(2)}`);
  }
  const focusable = "a[href], button, input:not([type=hidden]), select, textarea, summary, [tabindex]:not([tabindex='-1'])";
  for (const el of document.querySelectorAll(focusable)) {
    if (!shown(el) || el.matches(":disabled")) continue;
    el.focus();
    if (document.activeElement !== el || !el.matches(":focus-visible")) continue;
    const s = getComputedStyle(el);
    if (s.outlineStyle === "none" || parseFloat(s.outlineWidth) === 0) { out.failures.push(`no ring ${name(el)}`); continue; }
    const ring = parse(s.outlineColor);
    const inside = parseFloat(s.outlineOffset) + parseFloat(s.outlineWidth) <= 0;
    const around = inside ? behind(el) : (behind(el.parentElement) || base);
    if (!around) { out.skipped += 1; continue; }
    const value = ratio(over(ring, around), around);
    note(out.rings, kind(el), value, `${name(el)} ${hex(ring)} on ${hex(around)}`);
    if (value < 3) out.failures.push(`ring ${name(el)} ${hex(ring)} on ${hex(around)} ${value.toFixed(2)}`);
  }
  if (document.activeElement) document.activeElement.blur();
  const rootStyle = getComputedStyle(document.documentElement);
  out.vars = Object.fromEntries(["--accent", "--on-accent", "--link", "--header", "--on-header", "--bg", "--card"]
    .map((v) => [v, rootStyle.getPropertyValue(v).trim()]));
  const header = document.querySelector(".site-header");
  out.header = header ? hex(parse(getComputedStyle(header).backgroundColor)) : null;
  const bar = document.querySelector(".signup-bar");
  out.bar = bar && shown(bar) ? { bg: hex(parse(getComputedStyle(bar).backgroundColor)), color: hex(parse(getComputedStyle(bar).color)) } : null;
  out.dark = lum(base) < 0.2;
  out.sideways = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  return out;
}"""
# The seven club colours the round is measured on and the plan's burgundy and orange, each with
# and without a second colour (yellow; navy for the yellow club), in always dark and in auto-dark
# on a dark device; the four button styles and backgrounds in turn, so every style is seen with a
# light and a dark club colour.
CLUB_COLOURS = {"#1f6f5c": "green", "#f2c400": "yellow", "#1b2a5e": "navy", "#b4462b": "red",
                "#7b46b8": "violet", "#222222": "near-black", "#eeeeee": "near-white",
                "#7a1f2b": "burgundy", "#ff9f1c": "orange"}
STYLE_TURNS = ("filled", "tinted", "outlined", "bold")
BACKGROUND_TURNS = ("plain", "tinted", "glow", "paper")


def the_club_pages():
    """A home page with a notice, a category, two spotlights (one nearly full, one full) and a plain
    session; the nearly full one's page with a long description, so the phone's bar shows."""
    category = Category.objects.create(name="Kleinkinder", colour="green")
    soon = timezone.now() + timedelta(days=7)
    session = make_session(title="Basteln", spotlight=True, description=LONG, max_people=10, starts_at=soon,
                           map_link="https://example.org/map")
    session.categories.add(category)
    make_signup(session, adults=1, children=7)
    full = make_session(title="Tanzen", spotlight=True, max_people=2, starts_at=soon + timedelta(days=1))
    make_signup(full, adults=1, children=1)
    make_session(title="Waldnachmittag", starts_at=soon + timedelta(days=8))
    return ["/", reverse("session_detail", args=[session.public_id])]


@needs_chromium
@pytest.mark.django_db
def test_in_chromium_every_dark_pair_reads(client):
    """Rulings 4701-4704 and 4730 on the pages: for the nine colours, with and without a second
    colour, always dark and auto-dark, the home page at 390 px and the session page at 390 and
    1280: every text 4.5:1 on what is behind it (large text 3:1), every main button's fill or line and every focus
    ring 3:1 (the tinted fill excepted, 3904); the page's colours are the palette's; a lifted link
    keeps the club's hue; a light yellow's band stays light with dark words; the bar is filled."""
    urls = the_club_pages()
    sites, visits, keys = {}, [], []
    for n, (accent, mode) in enumerate(product(CLUB_COLOURS, ("on", "auto"))):
        style, background = STYLE_TURNS[n % 4], BACKGROUND_TURNS[(n // 2) % 4]
        for second in (None, "#1b2a5e" if accent == "#f2c400" else "#f2c400"):
            set_appearance(accent=accent, second_colour=second or "", header="second" if second else "colour",
                           buttons=style, background=background, dark_mode=mode, notice_text="Sommerpause",
                           links="https://example.org\nhttps://www.instagram.com/club")
            cache.clear()
            name = f"{accent[1:]}-{mode}-{second and second[1:]}"
            sites[name] = site(client, urls)
            palette = current_theme().dark
            for url, width in ((urls[0], 390), (urls[1], 390), (urls[1], 1280)):
                visits.append({"site": name, "url": url, "width": width, "measure": WALK,
                               "scheme": "dark" if mode == "auto" else None})
                keys.append((accent, mode, second, style, background, url, width, palette))
    out = subprocess.run(["node", "-e", SCHEME_VISIT], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=1200)
    assert out.returncode == 0, out.stderr
    minima = {}
    for key, seen in zip(keys, json.loads(out.stdout), strict=True):
        accent, mode, second, style, background, url, width, palette = key
        where = (CLUB_COLOURS[accent], mode, second, style, background, url, width)
        assert seen["dark"] and not seen["failures"], (where, seen["failures"])
        assert seen["counted"] > 25 and seen["sideways"] == 0, where
        assert {name: value for name, value in seen["vars"].items()} == {
            "--accent": palette.accent, "--on-accent": palette.on_accent, "--link": palette.link,
            "--header": palette.header, "--on-header": palette.on_header, "--bg": palette.bg,
            "--card": palette.card}, where
        assert seen["header"] == palette.header, where
        band, words = dark_header(second or accent, palette.bg)
        assert (palette.header, palette.on_header) == (band, words), where
        if accent == "#f2c400" and not second or second == "#f2c400":
            assert _oklch(palette.header)[0] >= .64 and contrast(words, band) >= 7, where
        if palette.link != accent and _oklch(accent)[1] >= GREY_CHROMA:
            assert hue_apart(_oklch(palette.link)[2], _oklch(accent)[2]) <= 2.3, where
        if width == 390 and url != "/":
            assert seen["bar"] == {"bg": palette.accent, "color": palette.on_accent}, where
        for table in ("texts", "edges", "rings"):
            for category, found in seen[table].items():
                if found["ratio"] < minima.get((table, category), (99,))[0]:
                    minima[(table, category)] = (found["ratio"], found["what"], where)
    for (table, category), (ratio, what, where) in sorted(minima.items()):
        print(f"{table:6} {category:13} {ratio:5.2f}  {what}  {where}")
    assert {category for table, category in minima if table == "texts"} >= {"band", "bar", "button", "link", "text", "notice"}


# --- the review (Rulings 4761a-4761f) -------------------------------------------------------------

from theming.palette import colour_distance  # noqa: E402


def light_kind(colour: str) -> bool:
    """Whether ``colour``'s dark header is a light band with ink words (Ruling 4702)."""
    return dark_header(colour, DARK_BG)[1] == INK


def test_the_light_band_needs_its_own_chroma():
    """Ruling 4761a: a light band only from chroma .06, which tan (.064) passes; below it round 82's
    dark band, with the page's text. #989888 took a light band and #989898 a dark one before, and
    ivory a dark one but cream a light one."""
    assert LIGHT_BAND_CHROMA == 0.06
    assert 0.06 <= _oklch("#d2b48c")[1] < 0.065 and light_kind("#d2b48c")
    for colour in ("#989888", "#989898", "#fffff0", "#fffdd0"):
        band, words = dark_header(colour, DARK_BG)
        assert (band, words) == (dark_band(colour, DARK_BG), step_until(DARK_TEXT, WHITE, [band])), colour


# Off-whites by their CSS names: ivory, cream, beige, linen, old lace, cornsilk, lemon chiffon, floral
# white, antique white, seashell, and a few paper and sand tones; khaki-grey and a warm grey.
OFF_WHITES = ["#fffff0", "#fffdd0", "#f5f5dc", "#faf0e6", "#fdf5e6", "#fff8dc", "#fffacd", "#fffaf0", "#faebd7",
              "#fff5ee", "#f5f0e1", "#faf3e0", "#fff8e0", "#e8dcc4", "#c3b091", "#989888"]


def near_the_greys() -> list[str]:
    """Every colour within 16 levels of a grey in red and blue (green the grey), the grey in steps of
    four: 4,940 colours, from the greys out to chroma .056."""
    found = []
    for grey in range(0, 256, 4):
        for red, blue in product(range(-16, 17, 4), repeat=2):
            found.append("#%02x%02x%02x" % (min(255, max(0, grey + red)), grey, min(255, max(0, grey + blue))))
    return list(dict.fromkeys(found))


def test_near_greys_and_off_whites_keep_the_dark_band():
    """Ruling 4761a's sweep: every off-white above and every near-grey (chroma below .04: 4,908 of
    the 4,940) takes round 82's dark band, and so does every colour closer than ΔE .02 to one of them
    (280,767 pairs), so a near-grey and a colour that looks almost the same never get different kinds
    of band. Before, 217 near-greys took the light band, 15,282 of these pairs differed, and 12 of the 16
    off-whites (all but ivory, linen, floral white and seashell) had a light band."""
    for colour in OFF_WHITES:
        assert not light_kind(colour), colour
    colours = [(colour, _oklch(colour), light_kind(colour)) for colour in near_the_greys()]
    colours.sort(key=lambda item: item[1][0])
    lightness = [item[1][0] for item in colours]
    from bisect import bisect_left, bisect_right
    pairs = 0
    for colour, (lit, chroma, _hue), kind in colours:
        if chroma >= 0.04:
            continue
        assert not kind, colour
        nearby = colours[bisect_left(lightness, lit - 0.02):bisect_right(lightness, lit + 0.02)]
        for other, _oklch_other, other_kind in nearby:
            if other != colour and colour_distance(colour, other) < 0.02:
                pairs += 1
                assert other_kind == kind, (colour, other)
    assert pairs == 280767


def test_the_second_colours_dark_edge_keeps_its_hue():
    """Ruling 4761b: on a dark page the second colour's edge (the date tiles' ring, the spotlight's
    date) is lifted in its own hue and chroma to 3:1 against the cards and the page, as 4701 lifts the
    link; on a light page it steps towards black as before. Yellow with a navy second colour on a
    plain dark page drew #5f6a8e before: 3.02:1, chroma .058 of navy's .095."""
    light, dark = build_palettes("#f2c400", second="#1b2a5e")
    assert dark.second_edge == lift_until("#1b2a5e", [dark.card, dark.bg], UI_MIN) == "#5469a2"
    assert reads(dark.second_edge, [dark.card, dark.bg], UI_MIN)
    lightness, chroma, hue = _oklch(dark.second_edge)
    navy_lightness, navy_chroma, navy_hue = _oklch("#1b2a5e")
    assert hue_apart(hue, navy_hue) <= 0.5 and chroma >= 0.99 * navy_chroma - 0.002 and lightness > navy_lightness
    assert light.second_edge == step_until("#1b2a5e", BLACK, [light.card, light.bg], UI_MIN)


def edge_backgrounds(palette, background: str) -> list[str]:
    """What the second colour's edge is checked against (Rulings 1542, 2322): the cards and the page,
    with the glow the corners of both glows' boxes, on paper the grain's strongest pixel."""
    if background == "glow":
        return [palette.card, *dict.fromkeys(_box(palette.glow_a, palette.bg) + _box(palette.glow_b, palette.bg))]
    found = [palette.card, palette.bg]
    if background == "paper":
        found.append(mix(WHITE, palette.bg, PAPER_ALPHA[1]))
    return found


@pytest.mark.parametrize("background", ["plain", "tinted", "glow", "paper"])
def test_the_second_colours_dark_edge_sweep(background):
    """Ruling 4761b over round 82's 743 colours as the second colour of a yellow club, on a plain,
    tinted, glow and paper page: the dark edge is the second colour lifted to 3:1 against what it is
    checked on, in its hue where it was lifted (within 2.5°: slate #3d4a5c, chroma .035, is 2.34° off
    on the tinted page, the hex's rounding; chroma as 4760a's link keeps it); a grey stays grey; the
    light edge is the sRGB step towards black, as before; and without a second colour the edge is
    still the club colour's."""
    kinds = {"tinted": background == "tinted", "glow": background == "glow", "paper": background == "paper"}
    worst_hue = 0.0
    for second in SWEEP:
        light, dark = build_palettes("#f2c400", second=second, **kinds)
        plain_light = build_palettes("#f2c400", second=second, tinted=kinds["tinted"])[0]
        backgrounds = edge_backgrounds(dark, background)
        assert dark.second_edge == lift_until(dark.second, backgrounds, UI_MIN), second
        assert reads(dark.second_edge, backgrounds, UI_MIN), second
        if background == "glow":
            light_backgrounds = [light.card, *dict.fromkeys(_box(light.glow_a, light.bg) + _box(light.glow_b, light.bg))]
        elif background == "paper":
            light_backgrounds = [light.card, light.bg, mix(BLACK, light.bg, PAPER_ALPHA[0])]
        else:
            light_backgrounds = [light.card, light.bg]
        assert light.second_edge == step_until(plain_light.second, BLACK, light_backgrounds, UI_MIN), second
        if dark.second_edge != dark.second:
            lightness, chroma, hue = _oklch(dark.second_edge)
            own_lightness, own_chroma, own_hue = _oklch(dark.second)
            assert lightness >= own_lightness - 0.002, second
            if own_chroma < GREY_CHROMA:
                assert chroma < 0.005, second
                continue
            worst_hue = max(worst_hue, hue_apart(hue, own_hue))
            if _srgb(lightness, own_chroma, own_hue) is not None:
                assert chroma >= 0.99 * own_chroma - 0.002, second
    assert worst_hue <= 2.5
    for accent in ("#f2c400", "#1b2a5e", "#1f6f5c"):
        for palette in build_palettes(accent, **kinds):
            assert palette.second_edge == palette.edge, accent


# The walk, and the colour Chromium draws the spotlight's date in, with what is behind it.
SPOTLIGHT_WALK = (
    "() => { const out = (" + WALK + ")();"
    " out.when = [...document.querySelectorAll('.spotlight-when')].map((el) => getComputedStyle(el).color);"
    " return out; }"
)


@needs_chromium
@pytest.mark.django_db
def test_in_chromium_a_navy_second_colour_keeps_its_hue_on_a_plain_dark_page(client):
    """Ruling 4761b's walk: a yellow club with a navy second colour on a plain dark page (4761b's
    worst case, 3.02:1 in the grey #5f6a8e before), always dark and auto-dark, the home page at 390 and
    1280 px and the session page at 390: every pair reads (large text 3:1: the spotlight's date is 19 px
    and bold), and the spotlight's date is the lifted edge, in navy's hue."""
    urls = the_club_pages()
    sites, visits, palettes = {}, [], []
    for mode in ("on", "auto"):
        set_appearance(accent="#f2c400", second_colour="#1b2a5e", header="second", buttons="filled",
                       background="plain", dark_mode=mode, notice_text="Sommerpause")
        cache.clear()
        sites[mode] = site(client, urls)
        palette = current_theme().dark
        for url, width in ((urls[0], 390), (urls[0], 1280), (urls[1], 390)):
            visits.append({"site": mode, "url": url, "width": width, "measure": SPOTLIGHT_WALK,
                           "scheme": "dark" if mode == "auto" else None})
            palettes.append((mode, url, width, palette))
    out = subprocess.run(["node", "-e", SCHEME_VISIT], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    navy_hue = _oklch("#1b2a5e")[2]
    for (mode, url, width, palette), seen in zip(palettes, json.loads(out.stdout), strict=True):
        where = (mode, url, width)
        assert seen["dark"] and not seen["failures"], (where, seen["failures"])
        assert palette.second_edge == lift_until("#1b2a5e", [palette.card, palette.bg], UI_MIN), where
        if url == "/":
            assert seen["when"] and {hex_of(colour) for colour in seen["when"]} == {palette.second_edge}, where
            assert contrast(palette.second_edge, palette.card) >= UI_MIN, where
            assert hue_apart(_oklch(palette.second_edge)[2], navy_hue) <= 0.5, where



# --- the picture's tint on paper (Ruling 4761d) ----------------------------------------------------

import theming.thumbs  # noqa: E402
from tests.test_look_thumb import BASE as THUMB_BASE, properties  # noqa: E402
from theming.thumbs import look_thumb  # noqa: E402


@pytest.mark.parametrize("accent", [*TINT_SWEEP, "#00ff88", "#f2c400"])
def test_the_pictures_tint_on_paper_is_as_before(accent):
    """Ruling 4761d: the picture's tint on paper is the tint the pages draw, worked out from paper's
    own palette as before. The tint reads the page, the cards and the club colour, which paper leaves
    as they are, so the plain palette gives the same."""
    for header, second, dark_mode in product(("light", "colour", "second"), ("", "#1b2a5e"), ("auto", "on")):
        look = {**THUMB_BASE, "accent": accent, "background": "paper", "header": header, "second_colour": second,
                "dark_mode": dark_mode, "buttons": "tinted"}
        # The band as the pages draw it: "second" without a second colour is the club colour's.
        on_paper = build_palettes(accent, coloured_header=header != "light", second=second or None, paper=True,
                                  second_header=header == "second")[1 if dark_mode == "on" else 0]
        towards = WHITE if dark_mode == "on" else BLACK
        expected = button_tint(on_paper, towards, True)[0]
        assert properties(look_thumb(look))["fill"] == expected, (header, second, dark_mode)


def test_the_picture_builds_one_pair_of_palettes(monkeypatch):
    """Ruling 4761d: paper's palette, built for the tint alone, has gone; the picture is drawn from
    one pair of palettes."""
    calls = []
    real = theming.thumbs.build_palettes

    def counted(*args, **kwargs):
        calls.append(kwargs)
        return real(*args, **kwargs)

    monkeypatch.setattr(theming.thumbs, "build_palettes", counted)
    look_thumb({**THUMB_BASE, "accent": "#00ff88", "background": "paper", "buttons": "tinted"})
    assert len(calls) == 1 and not calls[0].get("paper")
