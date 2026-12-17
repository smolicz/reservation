"""Accessible colour palettes derived from one club colour (WCAG 2.2 AA), an optional
second colour for the date tiles and the chosen category (round 27), the soft glow's two
colours (round 59), the colours that read on paper's grain (round 67), how far apart two
colours look (round 78), the dark header in the club's colour (round 82), the tinted and
outlined buttons' colours (round 84), colours mixed as CSS's color-mix does (round 87), and the dark
link lifted in the club's own hue and chroma, a light yellow's header kept light and the tint in the
club's hue (round 92)."""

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
# The club-colour header on a dark page (Rulings 3701, 3701a, 3701b): in OKLCH, the club colour's
# hue and chroma at no more than this lightness; a colour of less chroma than GREY_CHROMA counts
# as grey; and at least DARK_BAND_FLOOR from the cards and the page.
DARK_BAND_LIGHTNESS = 0.45
GREY_CHROMA = 0.02
DARK_BAND_FLOOR = 1.5
# Light yellow to orange keep a light band on a dark page, with ink words (Rulings 4702, 4723): OKLCH
# hues from 50° to 120°, lightness from LIGHT_BAND_FROM, chroma from LIGHT_BAND_CHROMA (Ruling 4761a:
# creams and warm greys keep the dark band, tan passes); the band at no more than LIGHT_BAND_LIGHTNESS.
LIGHT_BAND_HUES = (50.0, 120.0)
LIGHT_BAND_FROM = 0.64
LIGHT_BAND_CHROMA = 0.06
LIGHT_BAND_LIGHTNESS = 0.78
# The tinted button (Rulings 3904, 3930): the club colour's share in the card colour, from 10 % to
# 40 % in 2 % steps, the first that stands BUTTON_TINT_MIN from everything the button sits on;
# its hover BUTTON_HOVER_STEP more, at most 70 %.
BUTTON_TINT_PERCENTS = range(10, 41, 2)
BUTTON_TINT_MIN = 1.1
BUTTON_HOVER_STEP = 8
# Where no share stands out, and always on a dark page (Ruling 4703): in OKLCH the club colour's hue
# and BUTTON_TINT_CHROMA of its chroma, the card's lightness moved in BUTTON_TINT_STEP steps until the
# tint stands out; its hover BUTTON_HOVER_LIGHTNESS further.
BUTTON_TINT_CHROMA = 0.5
BUTTON_TINT_STEP = 0.01
BUTTON_HOVER_LIGHTNESS = 0.04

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


def _oklch(colour: str) -> tuple[float, float, float]:
    """A ``#rrggbb`` colour in OKLCH: lightness (0-1), chroma, and hue in degrees (0-360)."""
    lightness, a, b = _oklab(colour)
    return lightness, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def _linear_of_oklab(lightness: float, a: float, b: float) -> tuple[float, float, float]:
    """An OKLab colour as linear sRGB, unclamped (Ottosson's inverse matrices)."""
    l = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def _encoded(x: float) -> float:
    """A linear channel, clamped to 0-1, with the standard sRGB transfer."""
    x = min(1.0, max(0.0, x))
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def _srgb(lightness: float, chroma: float, hue: float) -> str | None:
    """An OKLCH colour as ``#rrggbb``, or None outside the sRGB gamut (Ottosson's inverse
    matrices, the standard sRGB transfer)."""
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    linear = _linear_of_oklab(lightness, a, b)
    if not all(-0.0005 <= x <= 1.0005 for x in linear):
        return None
    return "#%02x%02x%02x" % tuple(round(255 * _encoded(x)) for x in linear)


def oklab_mix(a: str, b: str, share: float) -> tuple[float, float, float]:
    """``a`` and ``b`` (``#rrggbb``) mixed in OKLab with ``share`` of ``a``, as CSS's
    ``color-mix(in oklab, a share, b)``: sRGB channels from 0 to 1, clamped, unrounded (the session
    pictures' filters, Ruling 4222)."""
    lab = (x * share + y * (1 - share) for x, y in zip(_oklab(a), _oklab(b)))
    return tuple(_encoded(x) for x in _linear_of_oklab(*lab))


def _oklch_colour(lightness: float, chroma: float, hue: float) -> str:
    """``_srgb``, the chroma lowered by bisection, if need be, until the colour is in the gamut:
    lightness and hue stay."""
    found = _srgb(lightness, chroma, hue)
    if found is not None:
        return found
    low, high = 0.0, chroma
    for _ in range(24):
        mid = (low + high) / 2
        if _srgb(lightness, mid, hue) is None:
            high = mid
        else:
            low = mid
    return _srgb(lightness, low, hue) or _srgb(lightness, 0.0, hue)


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


def lift_until(colour: str, backgrounds, minimum: float = TEXT_MIN) -> str:
    """The dark link (Ruling 4701): ``colour`` itself if it has ``minimum`` contrast against every
    one of ``backgrounds``; else, in OKLCH, its hue and its chroma (a grey, chroma below GREY_CHROMA,
    stays grey) at the lowest lightness above its own that does, found by 24 bisection steps on
    the colour as drawn (``_oklch_colour``, which lowers the chroma only where the sRGB gamut ends).
    For dark backgrounds only: white passes against every one, so the result always passes. A
    step towards white in sRGB (``step_until``) takes chroma at every step; this keeps it."""
    backgrounds = list(backgrounds)

    def passes(candidate: str) -> bool:
        return all(contrast(candidate, bg) >= minimum for bg in backgrounds)

    if passes(colour):
        return colour
    lightness, chroma, hue = _oklch(colour)
    if chroma < GREY_CHROMA:
        chroma = 0.0
    low, high = lightness, 1.0
    for _ in range(24):
        mid = (low + high) / 2
        if passes(_oklch_colour(mid, chroma, hue)):
            high = mid
        else:
            low = mid
    return _oklch_colour(high, chroma, hue)


def _reach(colour: str, towards: str, backgrounds, minimum: float = TEXT_MIN) -> str:
    """The link (Ruling 4701) and the second colour's edge (Ruling 4761b) on a page whose colours step
    ``towards``: lifted in its own hue and chroma on a dark page (``towards`` white), stepped towards
    black in sRGB on a light one."""
    if towards == WHITE:
        return lift_until(colour, backgrounds, minimum)
    return step_until(colour, towards, backgrounds, minimum)


def _stands_out(band: str, bg: str) -> bool:
    return contrast(band, bg) >= DARK_BAND_FLOOR and contrast(band, DARK_CARD) >= DARK_BAND_FLOOR


@lru_cache(maxsize=64)  # the pages build their theme per request
def dark_band(accent: str, bg: str) -> str:
    """The club-colour header on a dark page (Rulings 3701, 3701a, 3701b), in OKLCH: the club
    colour's hue, and its chroma as the gamut allows; a grey (chroma below GREY_CHROMA) stays grey.
    The lightness the lowest of the club colour's, DARK_BAND_LIGHTNESS and the highest at which the
    page's text keeps 4.5:1 on it, found by bisection on the colour as drawn. Then the floor: if it
    is not DARK_BAND_FLOOR from the cards (the notice band, Ruling 3702) and the page, the lightness
    is raised, by bisection, to the lowest that is, in the same hue and chroma (Ruling 3750a)."""
    lightness, chroma, hue = _oklch(accent)
    if chroma < GREY_CHROMA:
        chroma = 0.0
    high = min(lightness, DARK_BAND_LIGHTNESS)
    band = _oklch_colour(high, chroma, hue)
    if contrast(DARK_TEXT, band) < TEXT_MIN:
        low = 0.0
        for _ in range(24):
            mid = (low + high) / 2
            if contrast(DARK_TEXT, _oklch_colour(mid, chroma, hue)) >= TEXT_MIN:
                low = mid
            else:
                high = mid
        high = low
        band = _oklch_colour(low, chroma, hue)
    if not _stands_out(band, bg):
        # Below the cards' luminance nothing reaches the floor; above it, the higher the lighter.
        low, high = high, 1.0
        for _ in range(24):
            mid = (low + high) / 2
            if _stands_out(_oklch_colour(mid, chroma, hue), bg):
                high = mid
            else:
                low = mid
        band = _oklch_colour(high, chroma, hue)
    return band


@lru_cache(maxsize=64)  # the pages build their theme per request
def dark_header(colour: str, bg: str) -> tuple[str, str]:
    """The (band, words) of a header in ``colour`` on a dark page whose page is ``bg`` (Rulings 4702,
    4723). A light yellow to orange (chroma LIGHT_BAND_CHROMA or more, OKLCH hue within
    LIGHT_BAND_HUES, lightness LIGHT_BAND_FROM or more) has no dark version that reads as itself, only
    olive or brown: its band stays light, its hue and chroma at no more than LIGHT_BAND_LIGHTNESS, with
    ink words. Every other colour's band is ``dark_band``, with the page's text stepped to 4.5:1: a
    cream or a warm grey too, which looks almost like a grey and gets a grey's kind of band (Ruling
    4761a)."""
    lightness, chroma, hue = _oklch(colour)
    if chroma >= LIGHT_BAND_CHROMA and LIGHT_BAND_HUES[0] <= hue <= LIGHT_BAND_HUES[1] and lightness >= LIGHT_BAND_FROM:
        return _oklch_colour(min(lightness, LIGHT_BAND_LIGHTNESS), chroma, hue), INK
    band = dark_band(colour, bg)
    return band, step_until(DARK_TEXT, WHITE, [band])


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
    link = lift_until(accent, [bg, DARK_CARD])  # the club's hue and chroma (Ruling 4701)
    header, on_header = DARK_CARD, DARK_TEXT
    if coloured_header:
        # The club colour, deepened only as far as needed (Ruling 3701), or a light yellow to
        # orange kept light (Ruling 4702).
        header, on_header = dark_header(accent, bg)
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
    the text. Its edge has 3:1 on this palette's backgrounds: stepped towards black on a light page,
    on a dark one lifted in its own hue and chroma as the link is (``_reach``, Ruling 4761b)."""
    if second is None:
        return replace(palette, second=palette.accent, on_second=palette.on_accent,
                       second_edge=palette.edge)
    on_second = _better_text(second)
    if contrast(on_second, second) < TEXT_MIN:
        second = step_until(second, BLACK if on_second == WHITE else WHITE, [on_second])
    return replace(
        palette, second=second, on_second=on_second,
        second_edge=_reach(second, edge_towards, [palette.card, palette.bg], UI_MIN),
    )


def _second_header(palette: Palette, second: str, dark: bool) -> Palette:
    """``palette`` with its header band in the second colour (Rulings 4028, 4029): on a light page
    the second colour as the date tile wears it, nudged if its text needed it, with that text; on
    a dark page ``dark_header`` of the chosen colour on this palette's page, as for the club colour:
    deepened as round 82 deepens it, with the page's text stepped to 4.5:1, or a light yellow to
    orange kept light with ink words (Ruling 4702). The pattern by the coloured band's own rule.
    Nothing else changes: the date tile keeps its colours (a gold tile on a gold band)."""
    if dark:
        header, on_header = dark_header(second, palette.bg)
    else:
        header, on_header = palette.second, palette.on_second
    return replace(palette, header=header, on_header=on_header,
                   pattern=pattern_colour(header, on_header, (on_header, BLACK, WHITE)))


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
    the glows, by the rule they follow without one; on a dark page the link and the second colour's
    edge are lifted in their own hue and chroma instead (``_reach``, Rulings 4701, 4761b); without a
    second colour its edge is the club colour's. Against a glow means against both corners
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
    link = _reach(accent, towards, backgrounds)
    edge = step_until(palette.accent, towards, backgrounds, UI_MIN)
    return replace(
        palette,
        link=link,
        border=step_until(palette.border, towards, backgrounds, UI_MIN),
        edge=edge,
        second_edge=edge if second is None else _reach(palette.second, towards, backgrounds, UI_MIN),
        # Today's meaning with the glow's link (Ruling 1540b): only light is read, by the editor.
        adjusted=palette.accent != accent or link != accent,
        glow_a=glow_a,
        glow_b=glow_b,
    )


@lru_cache(maxsize=64)  # the pages build their theme per request
def _with_paper(palette: Palette, accent: str, second: str | None, towards: str, alpha: float) -> Palette:
    """``palette`` on paper (Rulings 2305, 2322): the grain's specks, ``towards`` at up to
    ``alpha`` over the page, make every pixel of it lie between the page and its strongest pixel,
    ``mix(towards, bg, alpha)``. So the colours drawn on the page, the text, the muted text and
    the link (4.5:1), the border and both edges (3:1), are checked against the cards, the page and
    that pixel, and stepped towards ``towards`` by the rule they follow on a plain page if they fall
    short: the link from the club colour, the edges from theirs; on a dark page the link and the
    second colour's edge are lifted in their own hue and chroma instead (``_reach``, Rulings 4701,
    4761b), and without a second colour its edge is the club colour's. The page, the cards, the buttons,
    the header and its pattern keep their colours: the page is under the grain, the rest opaque
    above it."""
    backgrounds = [palette.card, palette.bg, mix(towards, palette.bg, alpha)]
    link = _reach(accent, towards, backgrounds)
    edge = step_until(palette.accent, towards, backgrounds, UI_MIN)
    return replace(
        palette,
        text=step_until(palette.text, towards, backgrounds),
        muted=step_until(palette.muted, towards, backgrounds),
        link=link,
        border=step_until(palette.border, towards, backgrounds, UI_MIN),
        edge=edge,
        second_edge=edge if second is None else _reach(palette.second, towards, backgrounds, UI_MIN),
        # The meaning it has on a plain page, with paper's link, as for the glow (Ruling 1540b).
        adjusted=palette.accent != accent or link != accent,
    )


def button_surfaces(palette: Palette, towards: str, paper: bool = False) -> list[str]:
    """What a button sits on (Ruling 3930), as ``palette``'s own colours are checked against it:
    the cards and the page; with a glow, the corners of both glows' boxes (``_with_glow``); on
    paper, the grain's strongest pixel, ``towards`` over the page (``_with_paper``)."""
    surfaces = [palette.card, palette.bg]
    if palette.glow_a:
        surfaces += [*_box(palette.glow_a, palette.bg), *_box(palette.glow_b, palette.bg)]
    if paper:
        surfaces.append(mix(towards, palette.bg, PAPER_ALPHA[1 if towards == WHITE else 0]))
    return list(dict.fromkeys(surfaces))


def _oklch_tint(palette: Palette, towards: str, surfaces) -> tuple[str, str]:
    """The tint and its hover in OKLCH (Ruling 4703): the palette's accent's hue and
    BUTTON_TINT_CHROMA of its chroma (a grey stays grey), the card's lightness moved ``towards`` in
    steps of BUTTON_TINT_STEP until the tint stands BUTTON_TINT_MIN from every one of ``surfaces``;
    the hover BUTTON_HOVER_LIGHTNESS further. Black and white stand out from every surface, so a
    step always does."""
    start = _oklch(palette.card)[0]
    _lightness, chroma, hue = _oklch(palette.accent)
    chroma = 0.0 if chroma < GREY_CHROMA else chroma * BUTTON_TINT_CHROMA
    sign = 1 if towards == WHITE else -1
    steps = round(1 / BUTTON_TINT_STEP)
    for k in range(1, steps + 1):
        lightness = min(1.0, max(0.0, start + sign * BUTTON_TINT_STEP * k))
        tint = _oklch_colour(lightness, chroma, hue)
        if all(contrast(tint, surface) >= BUTTON_TINT_MIN for surface in surfaces):
            break
    hover = min(1.0, max(0.0, start + sign * (BUTTON_TINT_STEP * k + BUTTON_HOVER_LIGHTNESS)))
    return tint, _oklch_colour(hover, chroma, hue)


@lru_cache(maxsize=64)  # the pages build their theme per request
def button_tint(palette: Palette, towards: str, paper: bool = False) -> tuple[str, str, str]:
    """The tinted and outlined buttons' (tint, hover, words) in ``palette`` (Rulings 3904, 3930,
    4703), ``towards`` black for a light palette and white for a dark one. On a light page the tint
    is the club colour (the palette's ``accent``) mixed into the card colour, at the first share
    that stands BUTTON_TINT_MIN from every surface (``button_surfaces``), so it reads as a button,
    and the hover is that colour BUTTON_HOVER_STEP more. Where no share does (a pale or very light
    colour, a yellow with the glow), and always on a dark page, where a share of the card's blue-green
    grey takes the club's hue away, it is drawn in OKLCH in the club colour's hue (``_oklch_tint``).
    The words are the link colour, stepped ``towards`` until they keep 4.5:1 on the tint, the hover
    and every surface: an outlined button has no fill."""
    surfaces = button_surfaces(palette, towards, paper)
    found = None
    if towards == BLACK:
        for percent in BUTTON_TINT_PERCENTS:
            tint = mix(palette.accent, palette.card, percent / 100)
            if all(contrast(tint, surface) >= BUTTON_TINT_MIN for surface in surfaces):
                found = tint, mix(palette.accent, palette.card, min(percent + BUTTON_HOVER_STEP, 70) / 100)
                break
    tint, hover = found or _oklch_tint(palette, towards, surfaces)
    ink = step_until(palette.link, towards, [tint, hover, *surfaces])
    return tint, hover, ink


def build_palettes(
    accent: str, tinted: bool = False, coloured_header: bool = False, second: str | None = None,
    glow: bool = False, paper: bool = False, second_header: bool = False,
) -> tuple[Palette, Palette]:
    """Return the (light, dark) palettes for a club colour and an optional second colour,
    with the soft glow's colours when ``glow`` and the colours that read on the grain when
    ``paper`` (one background: never both). The backgrounds come from the club colour only.
    ``second_header`` draws the header band in the second colour, if there is one (Ruling 4028);
    without one the band is as ``coloured_header`` makes it. Last, so every caller is as before."""
    accent = normalize_hex(accent)
    second = normalize_hex(second) if second else None
    light = _with_second(_light(accent, tinted, coloured_header), second, BLACK)
    dark = _with_second(_dark(accent, tinted, coloured_header), second, WHITE)
    if second_header and second:  # before the glow and paper, which keep the band
        light = _second_header(light, second, dark=False)
        dark = _second_header(dark, second, dark=True)
    if glow:  # applied last, so a palette without a glow is as before (Ruling 1524)
        light = _with_glow(light, accent, second, light.bg, BLACK, GLOW_LIGHT_PERCENTS)
        dark = _with_glow(dark, accent, second, dark.bg, WHITE, GLOW_DARK_PERCENTS)
    if paper:  # applied last too, so plain, tinted and glow palettes are as before (Ruling 2322)
        light = _with_paper(light, accent, second, BLACK, PAPER_ALPHA[0])
        dark = _with_paper(dark, accent, second, WHITE, PAPER_ALPHA[1])
    return light, dark
