"""Accessible colour palettes derived from one club colour (WCAG 2.2 AA), an optional
second colour for the date tiles and the chosen category (round 27), the soft glow's two
colours (round 59), the colours that read on paper's grain (round 67), and how far apart two
colours look (round 78)."""

import math
import re
from dataclasses import dataclass, replace
from functools import lru_cache

LIGHT_BG = "#f7f5f0"
LIGHT_CARD = "#ffffff"
LIGHT_TEXT = "#1b2327"
LIGHT_MUTED = "#56636a"
LIGHT_BORDER = "#7b878c"
DARK_BG = "#121719"
DARK_CARD = "#1b2225"
DARK_TEXT = "#e7ecea"
DARK_MUTED = "#a3b0b3"
DARK_BORDER = "#7d8a8e"
WHITE = "#ffffff"
INK = "#0b0f10"
BLACK = "#000000"
TEXT_MIN = 4.5
UI_MIN = 3.0
# The header pattern (round 23): a blend of the band towards a target, from 18 % down
# to 6 % in 1 % steps, that the band's text keeps 4.5:1 against and that stands out
# from the band at least this much; else no pattern.
PATTERN_PERCENTS = range(18, 5, -1)
PATTERN_VISIBILITY = 1.15
# The soft glow (Rulings 1503, 1522): each colour mixed into the page, from 16 % (light) and
# 14 % (dark) down to 6 % in 1 % steps, the strongest that the text and the muted text keep
# 4.5:1 against; else no glow.
GLOW_LIGHT_PERCENTS = range(16, 5, -1)
GLOW_DARK_PERCENTS = range(14, 5, -1)
# Paper (Rulings 2303, 2322): the most the grain darkens a light page and lightens a dark one,
# ``s + o`` of the colour matrix in theming/static/theming/textures/paper.svg and paper-dark.svg
# (a test reads both from the files, so the contrast check and the picture never drift apart).
PAPER_ALPHA = (0.165, 0.143)

_HEX_RE = re.compile(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})")
_MAX_STEPS = 50  # 50 steps of 2 % reach pure black/white


def normalize_hex(value: str) -> str:
    """Return ``value`` as lowercase ``#rrggbb`` or raise ValueError."""
    match = _HEX_RE.fullmatch(str(value).strip())
    if not match:
        raise ValueError(f"Not a hex colour: {value!r}")
    digits = match.group(1).lower()
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return "#" + digits


def _channels(colour: str) -> tuple[int, int, int]:
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def _linear(c: int) -> float:
    """An sRGB channel (0-255) as linear light (0-1)."""
    s = c / 255
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def _luminance(colour: str) -> float:
    r, g, b = (_linear(c) for c in _channels(colour))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio between two ``#rrggbb`` colours."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _oklab(colour: str) -> tuple[float, float, float]:
    """A ``#rrggbb`` colour in OKLab (Björn Ottosson's matrices, as the editor's script uses)."""
    r, g, b = (_linear(c) for c in _channels(colour))
    l = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def colour_distance(a: str, b: str) -> float:
    """How far apart two colours look: the Euclidean distance in OKLab, from 0 (the same) to
    1 (black and white). Any spelling of a colour; ValueError for one that is not (Ruling 3329)."""
    return math.dist(_oklab(normalize_hex(a)), _oklab(normalize_hex(b)))


def mix(a: str, b: str, amount: float) -> str:
    """Blend per channel; ``amount`` is the share of ``a``."""
    parts = (
        round(x * amount + y * (1 - amount))
        for x, y in zip(_channels(a), _channels(b))
    )
    return "#%02x%02x%02x" % tuple(parts)


@dataclass(frozen=True)
class Palette:
    bg: str
    card: str
    text: str
    muted: str
    border: str
    accent: str
    on_accent: str
    link: str
    edge: str  # outline for buttons and date tiles: at least 3:1 on page and cards
    header: str  # band at the top of member pages
    on_header: str
    pattern: str  # the header pattern's tone; equal to header when the band has none
    adjusted: bool
    # The second colour (Ruling 281, §8.10): its text and its edge. Without one, equal to
    # accent, on_accent and edge.
    second: str = ""
    on_second: str = ""
    second_edge: str = ""
    # The soft glow's two colours (Ruling 1524): the club colour's at the top inline-start
    # corner, the second colour's (else the club colour's) at the other. Empty without a glow.
    glow_a: str = ""
    glow_b: str = ""


def step_until(colour: str, towards: str, backgrounds, minimum: float = TEXT_MIN) -> str:
    """First of ``colour``, nudged towards ``towards`` in 2 % steps, that has
    at least ``minimum`` contrast against every one of ``backgrounds``."""
    for k in range(_MAX_STEPS + 1):
        candidate = mix(towards, colour, 0.02 * k)
        if all(contrast(candidate, bg) >= minimum for bg in backgrounds):
            return candidate
    return towards


def pattern_colour(header: str, on_header: str, targets) -> str:
    """The tone of the header pattern: ``header`` blended towards one of ``targets``.

    For each target, the strongest blend (18 % down to 6 %) that ``on_header`` keeps
    4.5:1 against, should text ever cross the pattern; of those, the one that stands
    out most from the band. ``header`` itself (no pattern) when none stands out by
    PATTERN_VISIBILITY: readability is never traded for visibility."""
    best, best_visibility = header, 0.0
    for target in targets:
        for percent in PATTERN_PERCENTS:
            candidate = mix(target, header, percent / 100)
            if contrast(on_header, candidate) >= TEXT_MIN:
                visibility = contrast(candidate, header)
                if visibility > best_visibility:
                    best, best_visibility = candidate, visibility
                break
    return best if best_visibility >= PATTERN_VISIBILITY else header


def _better_text(background: str) -> str:
    return WHITE if contrast(WHITE, background) >= contrast(INK, background) else INK


def _pattern_targets(link: str, on_header: str, coloured_header: bool) -> tuple[str, ...]:
    """A light-style band takes a tone of the club's link colour; a coloured band one
    of its text colour, black or white, whichever shows best."""
    return (on_header, BLACK, WHITE) if coloured_header else (link,)


def _light(accent: str, tinted: bool, coloured_header: bool) -> Palette:
    bg = mix(accent, WHITE, 0.06) if tinted else LIGHT_BG
    if max(contrast(WHITE, accent), contrast(INK, accent)) >= TEXT_MIN:
        button, on_accent = accent, _better_text(accent)
    else:
        button = step_until(accent, BLACK, [WHITE])
        on_accent = WHITE
    link = step_until(accent, BLACK, [bg, LIGHT_CARD])
    header = button if coloured_header else LIGHT_CARD
    on_header = on_accent if coloured_header else LIGHT_TEXT
    return Palette(
        bg=bg, card=LIGHT_CARD, text=LIGHT_TEXT, muted=LIGHT_MUTED,
        border=LIGHT_BORDER, accent=button, on_accent=on_accent, link=link,
        edge=step_until(button, BLACK, [LIGHT_CARD, bg], UI_MIN),
        header=header, on_header=on_header,
        pattern=pattern_colour(header, on_header, _pattern_targets(link, on_header, coloured_header)),
        adjusted=button != accent or link != accent,
    )


def _dark(accent: str, tinted: bool, coloured_header: bool) -> Palette:
    bg = mix(accent, DARK_BG, 0.08) if tinted else DARK_BG
    link = step_until(accent, WHITE, [bg, DARK_CARD])
    header, on_header = DARK_CARD, DARK_TEXT
    if coloured_header:
        # A deep tinted band, lifted until it stands out from the page.
        header = step_until(mix(accent, bg, 0.3), WHITE, [bg], 1.2)
        on_header = step_until(DARK_TEXT, WHITE, [header])
    return Palette(
        bg=bg, card=DARK_CARD, text=DARK_TEXT, muted=DARK_MUTED,
        border=DARK_BORDER, accent=link, on_accent=_better_text(link), link=link,
        edge=step_until(link, WHITE, [DARK_CARD, bg], UI_MIN),
        header=header, on_header=on_header,
        pattern=pattern_colour(header, on_header, _pattern_targets(link, on_header, coloured_header)),
        adjusted=link != accent,
    )


def _with_second(palette: Palette, second: str | None, edge_towards: str) -> Palette:
    """``palette`` with the second colour's fields (§8.10). The text is whichever of white
    and ink reads better on it; if even that is below 4.5:1 the colour is nudged away from
    the text. Its edge follows the club colour's rule, on this palette's backgrounds."""
    if second is None:
        return replace(palette, second=palette.accent, on_second=palette.on_accent,
                       second_edge=palette.edge)
    on_second = _better_text(second)
    if contrast(on_second, second) < TEXT_MIN:
        second = step_until(second, BLACK if on_second == WHITE else WHITE, [on_second])
    return replace(
        palette, second=second, on_second=on_second,
        second_edge=step_until(second, edge_towards, [palette.card, palette.bg], UI_MIN),
    )


def _box(glow: str, base: str) -> tuple[str, str]:
    """The two corners of the box between ``glow`` and ``base`` (Ruling 1542): per channel the
    lower of the two, then the higher. Every colour a browser draws for a gradient from one to
    the other lies in the box, the exact mixes and the pixels a browser dithers around them
    alike. Luminance rises with each channel, so the corners are the box's darkest and lightest
    colours."""
    pairs = list(zip(_channels(glow), _channels(base)))
    return ("#%02x%02x%02x" % tuple(min(pair) for pair in pairs),
            "#%02x%02x%02x" % tuple(max(pair) for pair in pairs))


@lru_cache(maxsize=64)  # the pages build their theme per request
def _with_glow(
    palette: Palette, accent: str, second: str | None, base: str, towards: str, percents: range
) -> Palette:
    """``palette`` with a soft glow (Rulings 1522, 1523, 1542): the club colour and the second
    colour (else the club colour again) mixed into ``base`` at the first of ``percents`` that
    the text and the muted text keep 4.5:1 against, both glows at one strength. Then the link
    (4.5:1), the lines and the edges (3:1) are stepped towards ``towards`` against the cards and
    the glows, by the rule they follow without one. Against a glow means against both corners
    of its box (``_box``), which hold the page, the glow and every colour drawn between them: for
    a pale, very bright colour a colour in between can be darker than both ends, and a dithered
    pixel darker than every exact mix. No glow's box spans more than about 1.5:1 between its
    corners, far below 3 × 3, so a colour that keeps 3:1 against both is darker or lighter than
    the whole box, and keeps it against every colour in it. ``palette`` itself when no strength
    passes. The header, its pattern and the buttons keep their colours: the header is opaque and
    above the glow."""
    for percent in percents:
        glow_a = mix(accent, base, percent / 100)
        glow_b = mix(second or accent, base, percent / 100)
        corners = list(dict.fromkeys(_box(glow_a, base) + _box(glow_b, base)))
        if all(contrast(text, corner) >= TEXT_MIN for text in (palette.text, palette.muted) for corner in corners):
            break
    else:
        return palette
    backgrounds = [palette.card, *corners]  # the page and the glows lie in their boxes
    link = step_until(accent, towards, backgrounds)
    return replace(
        palette,
        link=link,
        border=step_until(palette.border, towards, backgrounds, UI_MIN),
        edge=step_until(palette.accent, towards, backgrounds, UI_MIN),
        second_edge=step_until(palette.second, towards, backgrounds, UI_MIN),
        # Today's meaning with the glow's link (Ruling 1540b): only light is read, by the editor.
        adjusted=palette.accent != accent or link != accent,
        glow_a=glow_a,
        glow_b=glow_b,
    )


@lru_cache(maxsize=64)  # the pages build their theme per request
def _with_paper(palette: Palette, accent: str, towards: str, alpha: float) -> Palette:
    """``palette`` on paper (Rulings 2305, 2322): the grain's specks, ``towards`` at up to
    ``alpha`` over the page, make every pixel of it lie between the page and its strongest pixel,
    ``mix(towards, bg, alpha)``. So the colours drawn on the page, the text, the muted text and
    the link (4.5:1), the border and both edges (3:1), are checked against the cards, the page and
    that pixel, and stepped towards ``towards`` by the rule they follow on a plain page if they fall
    short: the link from the club colour, the edges from theirs. The page, the cards, the buttons,
    the header and its pattern keep their colours: the page is under the grain, the rest opaque
    above it."""
    backgrounds = [palette.card, palette.bg, mix(towards, palette.bg, alpha)]
    link = step_until(accent, towards, backgrounds)
    return replace(
        palette,
        text=step_until(palette.text, towards, backgrounds),
        muted=step_until(palette.muted, towards, backgrounds),
        link=link,
        border=step_until(palette.border, towards, backgrounds, UI_MIN),
        edge=step_until(palette.accent, towards, backgrounds, UI_MIN),
        second_edge=step_until(palette.second, towards, backgrounds, UI_MIN),
        # The meaning it has on a plain page, with paper's link, as for the glow (Ruling 1540b).
        adjusted=palette.accent != accent or link != accent,
    )


def build_palettes(
    accent: str, tinted: bool = False, coloured_header: bool = False, second: str | None = None,
    glow: bool = False, paper: bool = False,
) -> tuple[Palette, Palette]:
    """Return the (light, dark) palettes for a club colour and an optional second colour,
    with the soft glow's colours when ``glow`` and the colours that read on the grain when
    ``paper`` (one background: never both). The backgrounds come from the club colour only."""
    accent = normalize_hex(accent)
    second = normalize_hex(second) if second else None
    light = _with_second(_light(accent, tinted, coloured_header), second, BLACK)
    dark = _with_second(_dark(accent, tinted, coloured_header), second, WHITE)
    if glow:  # applied last, so a palette without a glow is as before (Ruling 1524)
        light = _with_glow(light, accent, second, light.bg, BLACK, GLOW_LIGHT_PERCENTS)
        dark = _with_glow(dark, accent, second, dark.bg, WHITE, GLOW_DARK_PERCENTS)
    if paper:  # applied last too, so plain, tinted and glow palettes are as before (Ruling 2322)
        light = _with_paper(light, accent, BLACK, PAPER_ALPHA[0])
        dark = _with_paper(dark, accent, WHITE, PAPER_ALPHA[1])
    return light, dark
