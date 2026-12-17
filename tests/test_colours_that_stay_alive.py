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
    DARK_BAND_FLOOR, DARK_TEXT, INK, LIGHT_BAND_FROM, LIGHT_BAND_HUES, LIGHT_BAND_LIGHTNESS, dark_band,
    dark_header, pattern_colour,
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
    return chroma >= GREY_CHROMA and LIGHT_BAND_HUES[0] <= hue <= LIGHT_BAND_HUES[1] and lightness >= LIGHT_BAND_FROM


def test_the_light_band_constants():
    """Ruling 4702 with the builder check's .64 (Ruling 4723) for .70."""
    assert (LIGHT_BAND_HUES, LIGHT_BAND_FROM, LIGHT_BAND_LIGHTNESS) == ((50.0, 120.0), 0.64, 0.78)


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
