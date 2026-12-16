"""Round 57: try a new look (Rulings 1301-1315; the builder check, 1321-1334, binds)."""
import json
import math
import shutil
import subprocess
from collections import Counter
from itertools import combinations
from pathlib import Path

import pytest

from theming.models import Appearance

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/look-mix.js"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")

GROUPS = {"colours": ["accent", "second_colour", "background"], "letters": ["font", "heading_font"],
          "shapes": ["corners", "card_style", "header", "pattern"]}
NINE = [name for names in GROUPS.values() for name in names]
# The form's options, as the page reads them from each select.
OPTIONS = {name: [value for value, _label in Appearance._meta.get_field(name).choices]
           for name in NINE if name not in ("accent", "second_colour")}
CURRENT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "header": "light", "pattern": "none"}
# Ruling 1307: (text, heading); "same" where the heading is the text font.
PAIRS = {("standard", "same"), ("standard", "classic"), ("standard", "modern"), ("standard", "rounded"),
         ("rounded", "same"), ("modern", "same"), ("modern", "classic"), ("classic", "same"),
         ("legible", "same"), ("legible", "classic"), ("legible", "modern")}
HEX = r"#[0-9a-f]{6}"
SEEDS = list(range(1, 1201))

DRIVER = (
    "const {GROUPS, toHex, draw} = require(process.argv[1]);"
    # mulberry32: a small seeded random, so a draw can be repeated.
    "const seeded = (s) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s);"
    " t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };"
    "console.log(JSON.stringify(JSON.parse(process.argv[2]).map(([kind, ...a]) =>"
    " kind === 'groups' ? GROUPS : kind === 'hex' ? toHex(...a)"
    " : a[3].map((seed) => draw(a[0], a[1], a[2], seeded(seed))))));"
)


def in_node(calls):
    out = subprocess.run(["node", "-e", DRIVER, str(SCRIPT), json.dumps(calls)],
                         capture_output=True, text=True, check=True, timeout=60)
    return json.loads(out.stdout)


def draws(free, current=CURRENT, options=OPTIONS, seeds=SEEDS):
    [looks] = in_node([("draw", current, list(free), options, seeds)])
    return looks


# --- OKLCH, as Ruling 1306 says it -------------------------------------------------------------

def linear(L, C, h):
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return [4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
            -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
            -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_]


def out_of_gamut(rgb):
    return any(c < -1e-4 or c > 1 + 1e-4 for c in rgb)


def encode(c):
    c = min(1.0, max(0.0, c))
    return round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))


def expected_hex(L, C, h):
    """The chroma lowered in steps of 0.01 at the same lightness and hue (Ruling 1306)."""
    rgb = linear(L, C, h)
    while C > 0 and out_of_gamut(rgb):
        C = max(0.0, C - 0.01)
        rgb = linear(L, C, h)
    return [encode(c) for c in rgb]


def oklch(colour):
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
               for c in (v / 255 for v in bytes.fromhex(colour[1:])))
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    z = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    return L, math.hypot(a, z), math.degrees(math.atan2(z, a)) % 360


def apart(a, b):
    return 180 - abs(abs(a - b) % 360 - 180)


# --- the drawing (plan task 1) -----------------------------------------------------------------

@needs_node
def test_the_groups_are_the_nine_fields_of_the_three_sections():
    """Ruling 1301: never text size, dark mode, motion or the home page."""
    assert in_node([("groups",)]) == [GROUPS]


@needs_node
def test_to_hex_lowers_the_chroma_in_steps_until_the_colour_fits():
    grid = [(L, C, h) for L in (0.45, 0.53, 0.62, 0.6, 0.75) for C in (0.0, 0.1, 0.12, 0.17)
            for h in range(0, 360, 15)]
    got = in_node([("hex", *point) for point in grid])
    stepped = 0
    for point, colour in zip(grid, got):
        assert colour == colour.lower() and len(colour) == 7 and colour[0] == "#", colour
        channels = list(bytes.fromhex(colour[1:]))
        assert all(abs(x - y) <= 1 for x, y in zip(channels, expected_hex(*point))), (point, colour)
        if out_of_gamut(linear(*point)):
            stepped += 1
            # Lowered, not clipped: the lightness and the hue stay.
            L, C, h = oklch(colour)
            assert abs(L - point[0]) < 0.006 and C < point[1], (point, colour)
            assert C < 0.03 or apart(h, point[2]) < 4, (point, colour)
    assert stepped > 20  # the grid has colours outside sRGB


@needs_node
def test_every_drawn_value_is_one_the_form_offers():
    for look in draws(GROUPS):
        assert list(look) == NINE
        for name, values in OPTIONS.items():
            assert look[name] in values, (name, look)


@needs_node
def test_the_colours_are_six_digits_lower_case_and_the_second_may_be_none():
    import re

    looks = draws(GROUPS)
    for look in looks:
        assert re.fullmatch(HEX, look["accent"]), look
        assert look["second_colour"] == "" or re.fullmatch(HEX, look["second_colour"]), look
    nones = sum(look["second_colour"] == "" for look in looks)
    assert 0.4 * len(looks) < nones < 0.6 * len(looks)  # half the time (Ruling 1306)


@needs_node
def test_the_accent_and_the_second_colour_keep_to_their_ranges():
    """Ruling 1306: the accent at lightness 0.45-0.62 and chroma 0.10-0.17, the second at
    0.60-0.75 and 0.12-0.17, its hue 30, 150, 180 or 210 degrees on; both in sRGB."""
    turns = Counter()
    for look in draws(GROUPS):
        L, C, h = oklch(look["accent"])
        assert 0.445 < L < 0.625 and C < 0.175, look
        if look["second_colour"]:
            L2, C2, h2 = oklch(look["second_colour"])
            assert 0.595 < L2 < 0.755 and C2 < 0.175, look
            if C >= 0.06 and C2 >= 0.06:
                turn = (h2 - h) % 360
                [near] = [step for step in (30, 150, 180, 210) if apart(turn, step) < 6]
                turns[near] += 1
    assert set(turns) == {30, 150, 180, 210}


@needs_node
def test_the_background_and_the_pattern_are_none_or_plain_half_the_time():
    looks = draws(GROUPS)
    background = Counter(look["background"] for look in looks)
    assert set(background) == {"plain", "tinted"}
    assert 0.4 * len(looks) < background["plain"] < 0.6 * len(looks)
    pattern = Counter(look["pattern"] for look in looks)
    assert 0.4 * len(looks) < pattern["none"] < 0.6 * len(looks)
    for value in ("dots", "waves", "confetti"):
        assert 0.1 * len(looks) < pattern[value] < 0.24 * len(looks), pattern  # a sixth each


@needs_node
def test_corners_cards_and_header_take_each_of_their_values():
    looks = draws(GROUPS)
    for name in ("corners", "card_style", "header"):
        found = Counter(look[name] for look in looks)
        assert set(found) == set(OPTIONS[name])
        assert min(found.values()) > 0.6 * len(looks) / len(OPTIONS[name]), (name, found)


@needs_node
def test_the_letters_are_one_of_the_pairs_with_same_for_the_text_font():
    looks = draws(GROUPS)
    found = Counter((look["font"], look["heading_font"]) for look in looks)
    assert set(found) == PAIRS  # every pair, and nothing else
    assert all(look["heading_font"] != look["font"] for look in looks)


@needs_node
def test_only_the_pairs_the_form_offers():
    """Ruling 1330: a pair whose heading font the form lacks is never drawn."""
    options = {**OPTIONS, "heading_font": [v for v in OPTIONS["heading_font"] if v != "classic"]}
    found = {(look["font"], look["heading_font"]) for look in draws(["letters"], options=options)}
    # The form's own pair, standard/same, is drawn again (Ruling 1309).
    assert found == {pair for pair in PAIRS if pair[1] != "classic"} - {("standard", "same")}


@needs_node
def test_without_a_pair_the_fonts_are_drawn_evenly_and_same_is_written():
    options = {**OPTIONS, "font": ["serif", "sans"], "heading_font": ["same", "serif", "sans"]}
    current = {**CURRENT, "font": "serif"}
    looks = draws(["letters"], current=current, options=options)
    found = Counter((look["font"], look["heading_font"]) for look in looks)
    assert set(found) == {("serif", "sans"), ("sans", "same"), ("sans", "serif")}
    # The draws equal to the form are drawn again: serif/same never comes back.
    assert all(look["heading_font"] != look["font"] for look in looks)


@needs_node
@pytest.mark.parametrize("kept", [kept for size in (1, 2) for kept in combinations(GROUPS, size)])
def test_a_kept_section_never_changes(kept):
    free = [group for group in GROUPS if group not in kept]
    current = {**CURRENT, "accent": "#ABCDEF", "pattern": "waves"}  # as typed, upper case kept too
    for look in draws(free, current=current, seeds=SEEDS[:300]):
        for group in kept:
            assert {name: look[name] for name in GROUPS[group]} == {name: current[name] for name in GROUPS[group]}


@needs_node
@pytest.mark.parametrize("free", [[group] for group in GROUPS] + [list(GROUPS)])
def test_each_press_changes_at_least_one_free_field(free):
    for look in draws(free, seeds=SEEDS[:300]):
        assert any(look[name] != CURRENT[name] for group in free for name in GROUPS[group]), look


@needs_node
def test_a_look_equal_to_the_form_is_drawn_again():
    """Ruling 1309: with two pairs and the form on one, every press gives the other."""
    options = {**OPTIONS, "font": ["standard", "classic"], "heading_font": ["same"]}
    looks = draws(["letters"], options=options, seeds=SEEDS[:200])
    assert {(look["font"], look["heading_font"]) for look in looks} == {("classic", "same")}


@needs_node
def test_nothing_new_to_draw_gives_null():
    """Ruling 1331: twenty draws that all match the form, or nothing free."""
    options = {**OPTIONS, "font": ["standard"], "heading_font": ["same", "standard"]}
    assert draws(["letters"], options=options, seeds=[1, 2, 3]) == [None, None, None]
    assert draws([], seeds=[1, 2]) == [None, None]


@needs_node
def test_a_seeded_random_gives_the_same_look_twice():
    first, again = in_node([("draw", CURRENT, list(GROUPS), OPTIONS, [7, 8]),
                            ("draw", CURRENT, list(GROUPS), OPTIONS, [7, 8])])
    assert first == again
    assert first[0] != first[1]
