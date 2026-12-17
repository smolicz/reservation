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
          "shapes": ["corners", "card_style", "header", "pattern", "edge", "buttons"]}  # the edge since round 61 (Ruling 1710), the buttons since round 84 (Ruling 3939)
TEN = [name for names in GROUPS.values() for name in names]
# The form's options, as the page reads them from each select.
OPTIONS = {name: [value for value, _label in Appearance._meta.get_field(name).choices]
           for name in TEN if name not in ("accent", "second_colour")}
CURRENT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "header": "light", "pattern": "none",
           "edge": "straight", "buttons": "filled"}
# Ruling 1307: (text, heading); "same" where the heading is the text font.
PAIRS = {("standard", "same"), ("standard", "classic"), ("standard", "modern"), ("standard", "rounded"),
         ("rounded", "same"), ("modern", "same"), ("modern", "classic"), ("classic", "same"),
         ("legible", "same"), ("legible", "classic"), ("legible", "modern")}
HEX = r"#[0-9a-f]{6}"
SEEDS = list(range(1, 1201))

DRIVER = (
    "const {GROUPS, toHex, toLch, draw} = require(process.argv[1]);"
    # mulberry32: a small seeded random, so a draw can be repeated.
    "const seeded = (s) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s);"
    " t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };"
    "console.log(JSON.stringify(JSON.parse(process.argv[2]).map(([kind, ...a]) =>"
    " kind === 'groups' ? GROUPS : kind === 'hex' ? toHex(...a) : kind === 'lch' ? toLch(...a)"
    # The logo's colours (round 83) only when the call gives them: without, draw's own default.
    " : a[3].map((seed) => draw(a[0], a[1], a[2], seeded(seed), ...a.slice(4))))));"
)


def in_node(calls):
    out = subprocess.run(["node", "-e", DRIVER, str(SCRIPT), json.dumps(calls)],
                         capture_output=True, text=True, check=True, timeout=60)
    return json.loads(out.stdout)


def draws(free, current=CURRENT, options=OPTIONS, seeds=SEEDS, logo=None):
    [looks] = in_node([("draw", current, list(free), options, seeds, *([] if logo is None else [logo]))])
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
def test_the_groups_are_the_ten_fields_of_the_three_sections():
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
        assert list(look) == TEN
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
def test_the_background_is_even_and_the_pattern_none_half_the_time():
    looks = draws(GROUPS)
    background = Counter(look["background"] for look in looks)
    # Re-pinned by Rulings 1509 and 1534 (round 59): drawn evenly from the select's options as
    # before, which now hold the soft glow too, so a third each instead of half. Again by Ruling
    # 2324 (round 67): paper too, so about a quarter each.
    assert set(background) == set(OPTIONS["background"]) == {"plain", "tinted", "glow", "paper"}
    for value in OPTIONS["background"]:
        assert 0.18 * len(looks) < background[value] < 0.32 * len(looks), background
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
        if name != "header":
            assert min(found.values()) > 0.6 * len(looks) / len(OPTIONS[name]), (name, found)
    # Ruling 4025: a third each, but the second colour's header only with a second colour, drawn
    # in about half the looks; without one it is the club colour's (1200 draws: 378, 639, 183).
    found = Counter(look["header"] for look in looks)
    assert 0.27 * len(looks) < found["light"] < 0.4 * len(looks), found
    assert 0.42 * len(looks) < found["colour"] < 0.6 * len(looks), found
    assert 0.11 * len(looks) < found["second"] < 0.22 * len(looks), found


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
    current = {**CURRENT, "accent": "#ABCDEF", "pattern": "waves", "edge": "wave"}  # as typed, upper case kept too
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


# --- the box on the page (Rulings 1302-1305, 1312, 1313, 1323, 1324, 1326, 1334; plan task 2) ---

import re  # noqa: E402
from html import unescape  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, EN, staff_client  # noqa: E402
from tests.test_editor_sections import HEADING, find, outline  # noqa: E402
from tests.test_look_code import page  # noqa: E402

TAG = '<script src="/static/theming/look-mix.js" defer></script>'
HELP = ("Mixes the colours, the letters, the shapes and the header. Text size, dark mode, motion when "
        "scrolling and the home page stay as they are. Nothing is kept until you save.")
SAID = {"data-mixed": "A new look is in the previews. Save to keep it.",
        "data-back": "The look before is back.",
        "data-none": "Nothing left to mix: untick a box."}
OPEN = '<section class="appearance-presets look-mix" aria-labelledby="look-mix-heading"'


def the_box(html) -> str:
    start = html.index(OPEN)
    return html[start:html.index("</section>", start) + len("</section>")]


@pytest.mark.django_db
def test_an_editor_gets_the_box_hidden_until_the_script_shows_it(admin_client):
    html = page(admin_client)
    assert html.count(OPEN) == 1
    box = the_box(html)
    opening = box[:box.index(">") + 1]
    assert opening.endswith(" hidden>")
    for name, words in SAID.items():  # the words the script says (Ruling 1313)
        assert f'{name}="{words}"' in opening
    assert '<h2 id="look-mix-heading">Try a new look</h2>' in box


@pytest.mark.django_db
def test_the_help_and_the_two_buttons(admin_client):
    box = the_box(page(admin_client))
    found = re.search(r'<p class="help" id="look-mix-help">(.*?)</p>', box, re.S)
    assert unescape(found.group(1)) == HELP
    buttons = re.findall(r"<button([^>]*)>([^<]*)</button>", box)
    assert buttons == [(' type="button" class="button" aria-describedby="look-mix-help"', "Try a new look"),
                       (' type="button" class="button"', "Back")]


@pytest.mark.django_db
def test_keep_is_a_group_of_three_ticks_named_like_the_sections(admin_client):
    """Rulings 1304, 1324: no fieldset, and ticks without a name, so nothing is posted."""
    box = the_box(page(admin_client))
    assert "<fieldset" not in box
    group = re.search(r'<div class="look-mix-row look-mix-keep" role="group" aria-labelledby="look-mix-keep">'
                      r'\s*<span id="look-mix-keep">Keep:</span>(.*?)</div>', box, re.S)
    ticks = re.findall(r'<label for="([\w-]+)"><input type="checkbox" id="([\w-]+)" value="(\w+)" '
                       r'autocomplete="off">([^<]*)</label>', group.group(1))
    assert ticks == [("look-mix-colours", "look-mix-colours", "colours", "Colours"),
                     ("look-mix-letters", "look-mix-letters", "letters", "Letters"),
                     ("look-mix-shapes", "look-mix-shapes", "shapes", "Shapes and header")]
    assert " name=" not in box and "checked" not in box


@pytest.mark.django_db
def test_the_live_region_is_there_and_empty(admin_client):
    box = the_box(page(admin_client))
    assert box.count('role="status"') == 1
    assert re.search(r'<p class="look-mix-said" role="status"></p>\s*</section>$', box)


@pytest.mark.django_db
def test_the_box_follows_the_ready_made_styles_in_the_left_column(admin_client):
    """Ruling 4809 (round 93) strikes Ruling 1323: the box stays where the page puts it, right after
    the ready-made styles' section and before «Your club»; without the script it stays hidden."""
    html = page(admin_client)
    presets = html.index('id="appearance-presets"')  # after the tips' box, when there is one (Ruling 3321)
    assert presets < html.index("</section>", presets) < html.index(OPEN) \
        < html.index('<p class="appearance-jump">') < html.index("<fieldset")
    elements = outline(html)
    [(_f, fields, _at)] = find(elements, lambda node: "appearance-fields" in node[2])
    [(_b, _box, box_at)] = find(elements, lambda node: "look-mix" in node[2])
    assert box_at[-1] == fields


@pytest.mark.django_db
def test_a_viewer_gets_no_box_and_no_script(client):
    html = page(staff_client(client, "view_appearance"))
    assert OPEN not in html and "look-mix.js" not in html and "Try a new look" not in html


@pytest.mark.django_db
def test_the_three_scripts_in_order(admin_client):
    """Ruling 1326: after the editor's script and the look code's, deferred."""
    html = page(admin_client)
    head = html[:html.index("</head>")]
    assert html.count(TAG) == 1 and TAG in head
    assert head.index("/theming/appearance-admin.js") < head.index("/theming/look-code.js") < head.index(TAG)


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/admin/", "/admin/signups/session/add/", "/admin/auth/user/"])
def test_the_tag_is_nowhere_else(admin_client, url):
    response = admin_client.get(url, **EN)
    assert response.status_code == 200
    assert "look-mix" not in response.content.decode()


@pytest.mark.django_db
def test_the_ticks_say_the_german_section_headings(admin_client):
    """Ruling 1304: the headings' own msgids, so the words match the page in every language."""
    Appearance.load()
    html = admin_client.get(CHANGE_URL, HTTP_ACCEPT_LANGUAGE="de").content.decode()
    headings = [title for _label, _id, title in HEADING.findall(html)]
    labels = re.findall(r'value="\w+" autocomplete="off">([^<]*)</label>', the_box(html))  # the Keep ticks, not the logo's (round 83)
    assert labels == [headings[2], headings[3], headings[4]]
    assert labels[0] != "Colours"  # really German


# --- the script on the page (Rulings 1311, 1314, 1322, 1326, 1328, 1333) ------------------------

def test_the_script_is_small():
    # Ruling 4051c (round 85's review, a kept second colour's header keeps a second colour, 8377 bytes): 8400;
    # Ruling 4025 (round 85, the second colour's header: two predicates and the clamp, 8321 bytes): 8350;
    # Ruling 3953b (round 84 merged onto round 83's fixes, the buttons' draw): 8250; Rulings 3852a (twin swatches
    # count once) and 3852c (no pale cream) raised it to 8050; 7800 by Ruling 3804 (round 83, the logo's colours),
    # 5500 by Ruling 1710, 1328 and 1346 before.
    assert 0 < SCRIPT.stat().st_size <= 8400


def literals(text):
    return re.findall(r'"((?:[^"\\]|\\.)*)"', text)


def test_the_script_holds_no_words_of_its_own():
    """Its words come from the page (Ruling 1313). Every string is a name (a tag, an event, a
    selector, an attribute, a field, a value) or holds no letter; no single-quoted or template
    strings."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert text.startswith('"use strict";\n')
    assert "'" not in text and "`" not in text
    found = literals(text)
    assert found
    for literal in found:
        assert literal == "use strict" or re.fullmatch(r"[A-Za-z.\[][\w./=\[\]-]*", literal) \
            or not re.search(r"[A-Za-z]", literal), literal


def test_the_script_reads_the_words_the_page_gives_it():
    text = SCRIPT.read_text(encoding="utf-8")
    for key in ("mixed", "back", "none"):
        assert f"words.{key}" in text, key
    assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text
    assert "textContent" in text


def test_the_script_leaves_the_forms_handlers_alone():
    """Ruling 1326: addEventListener only; look-code.js owns form.oninput and the others."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert not re.search(r"\.on[a-z]+\s*=", text)
    assert "addEventListener(" in text
    assert ".click()" not in text and "appearance-preset\"" not in text
    assert "dispatchEvent(new Event(" in text and "bubbles: true" in text


# The page as far as the script sees it: the box, its buttons, ticks and region; the form's
# ten fields (selects with their options, or radio groups as form.elements gives them since round 94;
# two text boxes; no section since round 93). Since round 83
# also the tick «Colours from the logo» in its row, the club colour's row with the swatch rows the
# editor script puts there (a «rows» step replaces them and tells the observers, unless quiet),
# the editor script's tag with the logo row's first words, and MutationObserver.
PAGE = r"""
const vm = require("vm"), fs = require("fs");
const [path, input] = process.argv.slice(1);
const { values, options, missing, steps, widget } = JSON.parse(input);
const events = [];
let timers = [], prevented = null, rows = [];
const holder = { querySelectorAll: (s) => (s === ".appearance-logo-colours" ? rows : no(s)) };
const swatches = ([label, colours]) => ({ textContent: label,
  querySelectorAll: (s) => (s === "button" ? colours.map((c) => ({ style: { backgroundColor: c } })) : no(s)) });
const watched = [];
class MutationObserver {
  constructor(fn) { this.fn = fn; }
  observe(target, init) { watched.push([this.fn, target, init]); }
}
const node = (extra) => {
  const attrs = {}, handlers = {};
  return Object.assign({
    setAttribute(k, v) { attrs[k] = String(v); },
    getAttribute(k) { return k in attrs ? attrs[k] : null; },
    addEventListener(type, fn) { (handlers[type] = handlers[type] || []).push(fn); },
    fire(type, extra) { for (const fn of handlers[type] || []) fn({ type, target: this, ...extra }); },
  }, extra);
};
// A radio group as form.elements gives it, a RadioNodeList (Rulings 4906, 4922): its radios in order,
// .length and .value (set: the radio of that value checked, an unknown one leaves the choice), and no
// options, no listeners and no dispatchEvent of its own; each radio fires its own event.
const group = (name, value, choices) => {
  const radios = choices.map((v) => ({ name, type: "radio", value: v, checked: v === value,
    dispatchEvent(event) { events.push([name, event.type, event.bubbles]); return true; } }));
  return Object.defineProperty(radios, "value", {
    get: () => radios.find((radio) => radio.checked)?.value ?? "",
    set: (v) => radios.some((radio) => radio.value === v) && radios.forEach((radio) => (radio.checked = radio.value === v)),
  });
};
const elements = {};
for (const [name, value] of Object.entries(values)) {
  if (missing.includes(name)) continue;
  // A select iterates its options and has their number as its length, as the browser's does.
  const choices = options[name] && options[name].map((v) => ({ value: v }));
  elements[name] = widget === "group" && options[name] ? group(name, value, options[name]) : node({ name, value,
    options: choices, ...(choices && { length: choices.length, [Symbol.iterator]: () => choices.values() }),
    closest: (s) => no(s), parentNode: name === "accent" ? holder : null,  // the box stays where the page puts it (Ruling 4809)
    dispatchEvent(event) { events.push([name, event.type, event.bubbles]); return true; } });
}
const no = (s) => { throw new Error("unknown selector " + s); };
const buttons = [node({}), node({})];
const ticks = ["colours", "letters", "shapes"].map((value) => node({ value, checked: false }));
const logo = node({ value: "on", checked: false }); // no value of its own, as in the page
const line = { hidden: true, querySelector: (s) => (s === "input" ? logo : no(s)) };
const tick = (a) => (a === "logo" ? logo : ticks.find((t) => t.value === a));
const region = node({ textContent: "" });
const box = node({ hidden: true, dataset: { mixed: "M", back: "B", none: "N" },
  closest: (s) => (s === "form" ? form : no(s)),
  querySelector: (s) => (s === "[role=status]" ? region : s === ".look-mix-logo" ? line : no(s)),
  querySelectorAll: (s) => (s === "button" ? buttons : s === "input" ? [...ticks, logo] : no(s)) });
const form = { elements };
const editor = { dataset: { swatchesLabel: "From your logo:" } };
const document = { querySelector: (s) => (s === ".look-mix" ? box : s === "script[data-swatches-label]" ? editor : no(s)) };
class Event { constructor(type, init = {}) { this.type = type; this.bubbles = !!init.bubbles; } }
// One seeded random for both runs, so the select's and the group's draws are the same (mulberry32).
let seed = 94;
const random = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
vm.runInNewContext(fs.readFileSync(path, "utf8"), { document, Event, MutationObserver, setTimeout: (fn) => timers.push(fn),
  Math: Object.assign(Object.create(Math), { random }) });
const snap = () => ({ values: Object.fromEntries(Object.entries(elements).map(([n, f]) => [n, f.value])),
  mix: buttons[0].getAttribute("aria-disabled"), back: buttons[1].getAttribute("aria-disabled"),
  hidden: box.hidden, logo: [line.hidden, logo.checked, logo.getAttribute("aria-disabled")] });
const out = [{ ...snap(), observed: watched.map(([, target, init]) => [target === holder, init]) }];
for (const [kind, a, b] of steps) {
  events.length = 0;
  if (kind === "mix") buttons[0].fire("click");
  if (kind === "back") buttons[1].fire("click");
  if (kind === "tick") { tick(a).checked = b; tick(a).fire("change"); }
  if (kind === "edit") elements[a].value = b;
  if (kind === "key") {
    prevented = false;
    tick(a).fire("keydown", { key: b, preventDefault() { prevented = true; } });
  }
  // A click as the browser does it: the box toggles first, back if a handler prevents it.
  if (kind === "click") {
    prevented = false;
    tick(a).checked = !tick(a).checked;
    tick(a).fire("click", { preventDefault() { prevented = true; } });
    prevented ? (tick(a).checked = !tick(a).checked) : tick(a).fire("change");
  }
  if (kind === "rows") {
    rows = a.map(swatches);
    if (!b) for (const [fn, target] of watched) if (target === holder) fn([]);
  }
  const before = region.textContent;
  const queued = timers;
  timers = [];
  queued.forEach((fn) => fn());
  out.push({ ...snap(), events: [...events], right_after: before, said: region.textContent, prevented });
}
console.log(JSON.stringify(out));
"""


def on_the_page(steps, missing=(), values=CURRENT, options=OPTIONS):
    """The script on the fake page, once with selects and once with radio groups (Rulings 4906, 4922):
    both see the same, so a test of either holds for the other. A group cannot hold a value it does
    not offer (its value is then ""), so a test that starts so runs with selects alone."""
    found = []
    widgets = ["select", "group"] if all(values[name] in choices for name, choices in options.items()) else ["select"]
    for widget in widgets:
        setup = {"values": values, "options": options, "missing": list(missing), "steps": steps, "widget": widget}
        out = subprocess.run(["node", "-e", PAGE, str(SCRIPT), json.dumps(setup)],
                             capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, f"{widget}: {out.stderr}"
        found.append(json.loads(out.stdout))
    assert found[-1] == found[0]
    return found[-1]


def changed(before, after):
    return {name for name in TEN if before["values"][name] != after["values"][name]}


@needs_node
@pytest.mark.parametrize("name", TEN)
def test_without_one_of_the_ten_the_box_stays_hidden(name):
    """Ruling 1322: a viewer's page, or a form without the field."""
    start, pressed = on_the_page([["mix"]], missing=[name])
    assert start["hidden"] is True and start["mix"] is None
    assert pressed["events"] == [] and pressed["said"] == ""


@needs_node
def test_the_box_is_shown_where_the_page_puts_it():
    """Ruling 4809 strikes Ruling 1323's move before the Colours section: the stand-in fields
    have no ``closest``, so a script that looks for their section fails here."""
    [start] = on_the_page([])
    assert start["hidden"] is False
    assert "before(box)" not in SCRIPT.read_text(encoding="utf-8")
    assert (start["mix"], start["back"]) == ("false", "true")  # nothing to go back to yet
    assert start["values"] == CURRENT


@needs_node
def test_a_press_changes_fields_each_with_its_own_event():
    """Ruling 1311: change on a select, input on a text box, bubbling; nothing for the others."""
    start, *presses = on_the_page([["mix"]] * 5)
    before = start
    for pressed in presses:
        fields = changed(before, pressed)
        assert fields
        assert sorted(pressed["events"]) == sorted(
            [name, "input" if name in ("accent", "second_colour") else "change", True] for name in fields)
        assert (pressed["right_after"], pressed["said"]) == ("", "M")  # emptied first (Ruling 1334)
        assert (pressed["mix"], pressed["back"]) == ("false", "false")
        before = pressed


@needs_node
def test_back_puts_each_press_back_in_turn():
    start, one, two, back, back_again, nothing = on_the_page([["mix"], ["mix"], ["back"], ["back"], ["back"]])
    assert back["values"] == one["values"] and back_again["values"] == start["values"]
    assert sorted(back["events"]) == sorted(
        [name, "input" if name in ("accent", "second_colour") else "change", True] for name in changed(two, back))
    assert (back["right_after"], back["said"]) == ("", "B")
    assert (back["back"], back_again["back"]) == ("false", "true")
    # Ruling 1332: with nothing to go back to, silent: no event and the region as it was.
    assert nothing["events"] == [] and nothing["values"] == start["values"]
    assert nothing["right_after"] == nothing["said"] == "B"


@needs_node
def test_a_kept_section_holds_also_through_back():
    """Ruling 1329: Back puts back what the press was free to change, whatever is ticked now; a
    hand edit to a kept field stays, one to a mixed field is undone."""
    start, ticked, pressed, edited, edited_too, unticked, back = on_the_page([
        ["tick", "colours", True], ["mix"], ["edit", "accent", "#123456"], ["edit", "font", "modern"],
        ["tick", "colours", False], ["back"]])
    assert changed(start, pressed) and not changed(start, pressed) & set(GROUPS["colours"])
    assert back["values"] == {**start["values"], "accent": "#123456"}
    assert ["accent", "input", True] not in back["events"]


@needs_node
def test_all_kept_the_button_says_so_and_changes_nothing():
    """Rulings 1305, 1333: aria-disabled, kept current on every tick, and a press only speaks."""
    steps = [["tick", group, True] for group in GROUPS] + [["mix"], ["tick", "letters", False], ["mix"]]
    start, *ticked, pressed, untick, mixed = on_the_page(steps)
    assert [step["mix"] for step in ticked] == ["false", "false", "true"]
    assert pressed["events"] == [] and pressed["values"] == start["values"]
    assert (pressed["right_after"], pressed["said"]) == ("", "N")
    assert (pressed["back"], untick["mix"]) == ("true", "false")
    assert changed(start, mixed) <= set(GROUPS["letters"]) and changed(start, mixed)


@needs_node
def test_back_keeps_at_most_twenty_looks():
    steps = [["mix"]] * 25 + [["back"]] * 21
    out = on_the_page(steps)
    assert out[25 + 20]["values"] == out[5]["values"]  # the five oldest fell off
    assert out[25 + 20]["back"] == "true" and out[25 + 21]["events"] == []


# --- the look of the box (plan task 3) ----------------------------------------------------------

TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/change_form.html"


def rule(selector) -> str:
    """The declarations of the template's one rule for exactly this selector."""
    css = TEMPLATE.read_text(encoding="utf-8")
    [found] = re.findall(r"(?:^|[}\n])" + re.escape(selector) + r"\{([^}]*)\}", css)
    return found


def test_the_rows_wrap_on_a_phone():
    assert {"display:flex", "flex-wrap:wrap"} <= set(rule(".look-mix-row").split(";"))


def test_the_buttons_and_the_ticks_are_big_enough_to_hit():
    """WCAG 2.2 target size: at least 24 px; the box's buttons are 44 px like the look code's."""
    assert "min-block-size:44px" in rule(".look-mix .button").split(";")
    keep = rule(".look-mix-keep label,.look-mix-logo label").split(";")  # the logo tick too since round 83 (Ruling 3801)
    assert "display:inline-flex" in keep and "min-block-size:44px" in keep


@pytest.mark.parametrize("selector", [".look-mix .button", ".look-code-row .button"])
def test_the_buttons_have_room_at_their_sides(selector):
    """Round 70 (Rulings 2607, 2627): base.css squeezes every form .button to 2px 3px; the one
    rule for each (0,2,0) gives Django's own button padding back, beside the 44 px height."""
    declarations = rule(selector).split(";")
    assert "padding:10px 15px" in declarations and "min-block-size:44px" in declarations


def test_an_aria_disabled_button_looks_dimmed_and_keeps_its_focus_ring():
    dimmed = set(rule(".look-mix .button[aria-disabled=true]").split(";"))
    assert {"opacity:.55", "cursor:not-allowed"} <= dimmed
    assert "outline:2px solid var(--body-fg)" in rule(".look-mix .button:focus-visible").split(";")
    # The admin darkens a focused or hovered button; a dimmed one stays as it is.
    assert rule(".look-mix .button[aria-disabled=true]:focus,.look-mix .button[aria-disabled=true]:hover") \
        == "background:var(--button-bg)"


# --- after the code review (Rulings 1342-1346) ---------------------------------------------------

@needs_node
@pytest.mark.parametrize("group", list(GROUPS))
def test_enter_on_a_tick_does_not_submit_the_form(group):
    """Ruling 1342: in Chromium, Enter on a checkbox submits its form, and Save would keep the
    look on trial. Space still ticks; other keys pass."""
    _start, enter, space, tab = on_the_page([["key", group, "Enter"], ["key", group, " "], ["key", group, "Tab"]])
    assert enter["prevented"] is True
    assert space["prevented"] is False and tab["prevented"] is False
    assert enter["events"] == [] and enter["said"] == ""


@needs_node
def test_the_same_fonts_written_two_ways_are_not_a_new_look():
    """Ruling 1344: classic text under classic headings shows as classic/same; drawing that
    pair with only the letters free is no new look, so it is drawn again."""
    for heading in ("classic", "same"):
        current = {**CURRENT, "font": "classic", "heading_font": heading}
        looks = draws(["letters"], current=current, seeds=SEEDS[:300])
        assert all(look is not None for look in looks)
        assert not [look for look in looks if (look["font"], look["heading_font"]) == ("classic", "same")]


EDITOR_SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"


def test_fields_the_browser_restores_tell_the_rest():
    """Ruling 1343: after the browser's Back, Chromium puts the last values back without an
    event, and the previews and the look code showed the saved look while Save would store
    another. On pageshow, every field unlike the page as sent fires the event a hand would:
    change on a select, a tick box, a choice or a file box, input on the rest. Ruling 3052a: a file
    the browser kept counts too (before, a file box never), so the previews and swatches show it."""
    text = EDITOR_SCRIPT.read_text(encoding="utf-8")
    handler = text[text.index('addEventListener("pageshow"'):]
    assert "for (const own of form.elements)" in handler
    for compared in ("o.selected !== o.defaultSelected", "own.selectedIndex !== first",
                     "own.checked !== own.defaultChecked", "o.defaultSelected"):
        assert compared in handler, compared
    assert ": box ? own.checked !== own.defaultChecked : own.value !== own.defaultValue;" in handler
    assert '"file"' not in handler
    assert 'new Event(own.options || box || own.files ? "change" : "input", { bubbles: true })' in handler



def test_the_restore_leaves_the_scripts_own_boxes_alone():
    """Ruling 2365: the loop also met the colour pickers the script adds itself. They have no
    name and no value in the page as sent, so every load «moved» them, and the second picker,
    which shows the club colour while there is none, wrote the club colour into the second
    colour: the look code changed, «Not saved yet.» showed, and a save stored a second colour
    nobody chose. Only named fields are the page's; the loop skips the rest first."""
    text = EDITOR_SCRIPT.read_text(encoding="utf-8")
    handler = text[text.index('addEventListener("pageshow"'):]
    loop = handler[handler.index("for (const own of form.elements) {") + len("for (const own of form.elements) {"):]
    assert loop.lstrip().startswith("if (!own.name) {\n        continue;\n      }")

# --- the edge of the header (round 61, Ruling 1710) ---------------------------------------------

@needs_node
def test_the_draw_gives_a_light_header_a_straight_edge():
    looks = draws(["shapes"], current={**CURRENT, "header": "colour", "edge": "wave"})
    light = [look for look in looks if look["header"] == "light"]
    assert light and all(look["edge"] == "straight" for look in light)


@needs_node
def test_the_draw_gives_a_coloured_header_any_shape_half_the_time():
    looks = [look for look in draws(GROUPS) if look["header"] == "colour"]
    found = Counter(look["edge"] for look in looks)
    assert set(found) == set(OPTIONS["edge"]) == {"straight", "curve", "slant", "wave"}
    assert 0.4 * len(looks) < found["straight"] < 0.6 * len(looks), found
    for value in ("curve", "slant", "wave"):
        assert 0.1 * len(looks) < found[value] < 0.24 * len(looks), found  # a sixth each


@needs_node
def test_an_edge_under_a_light_header_counts_as_straight():
    """Only the shapes free and nothing else to draw: a stored wave under a light header looks
    like the straight edge drawn, so no press brings a new look."""
    options = {**OPTIONS, "corners": ["soft"], "card_style": ["soft"], "header": ["light"], "pattern": ["none"],
               "buttons": ["filled"]}  # round 84: the buttons held too (Ruling 3939)
    assert draws(["shapes"], current={**CURRENT, "edge": "wave"}, options=options, seeds=SEEDS[:50]) == [None] * 50
    # With the club-colour header the same press draws a shape: the straight edge is the form's.
    options = {**options, "header": ["colour"]}
    looks = draws(["shapes"], current={**CURRENT, "header": "colour"}, options=options, seeds=SEEDS[:200])
    assert {look["edge"] for look in looks} == {"curve", "slant", "wave"}


@needs_node
def test_a_kept_shapes_section_keeps_the_edge():
    current = {**CURRENT, "header": "colour", "edge": "slant"}
    for look in draws(["colours", "letters"], current=current, seeds=SEEDS[:200]):
        assert (look["header"], look["edge"]) == ("colour", "slant")


@needs_node
def test_back_undoes_the_edge():
    """The press draws a light header, so the wave goes straight; Back brings it back."""
    start = {**CURRENT, "header": "colour", "edge": "wave"}
    options = {**OPTIONS, "header": ["light"]}
    begin, kept, kept_too, pressed, back = on_the_page(
        [["tick", "colours", True], ["tick", "letters", True], ["mix"], ["back"]], values=start, options=options)
    assert (pressed["values"]["header"], pressed["values"]["edge"]) == ("light", "straight")
    assert ["edge", "change", True] in pressed["events"]
    assert back["values"] == begin["values"] == start
    assert ["edge", "change", True] in back["events"]


# --- colours from the logo: the draw (round 83, Rulings 3802, 3804; plan task 1) -----------------

import hashlib  # noqa: E402

# The form's options as round 83 found them, frozen: the pin below is of the draw, not of the
# model's choices.
FROZEN = {"background": ["plain", "tinted", "glow", "paper"],
          "font": ["standard", "rounded", "classic", "modern", "legible"],
          "heading_font": ["same", "standard", "rounded", "classic", "modern", "legible"],
          "corners": ["square", "soft", "round"], "card_style": ["soft", "outline", "bold"],
          "header": ["light", "colour"], "pattern": ["none", "dots", "waves", "confetti"],
          "edge": ["straight", "curve", "slant", "wave"],
          # Round 84: a form that offers only filled buttons draws no random number for them
          # (Ruling 3939), so the sequence below is round 83's, each look also filled.
          "buttons": ["filled"]}
# The sha256 of the 1200 seeded looks as the script drew them before round 83.
BEFORE = {("colours", "letters", "shapes"): "cb1709aba390b42a5608fe4b0f2e788c9c179b1ad7552cf404b580237c6aa8c6",
          ("colours",): "66a49f05bcac747a246780e50eca89cc85022607a5dbc929e8d14e66dbf8eaf9"}
# A logo's swatches as the editor script writes them: lower case, its pixels' averages.
RED, BLUE, YELLOW, PLUM = "#c81e28", "#1e3cc8", "#f4d000", "#3a1f5c"


def digest(looks):
    return hashlib.sha256(json.dumps(looks, sort_keys=True).encode()).hexdigest()


@needs_node
def test_to_lch_is_to_hex_the_other_way():
    """Ruling 3804: the lightness, chroma and hue of a #rrggbb, as this file's own OKLCH reading;
    a colour toHex wrote without lowering its chroma comes back within 1 degree of its hue."""
    grid = [(L, C, h) for L in (0.45, 0.55, 0.62, 0.7, 0.75) for C in (0.1, 0.14, 0.17) for h in range(0, 360, 10)]
    colours = in_node([("hex", *point) for point in grid])
    found = in_node([("lch", colour) for colour in colours])
    whole = 0
    for point, colour, (L, C, h) in zip(grid, colours, found):
        L2, C2, h2 = oklch(colour)
        assert abs(L - L2) < 1e-9 and abs(C - C2) < 1e-9 and apart(h, h2) < 1e-6, (colour, L, C, h)
        assert abs(L - point[0]) < 0.006, (point, colour)
        if not out_of_gamut(linear(*point)):
            whole += 1
            assert abs(C - point[1]) < 0.006 and apart(h, point[2]) < 1, (point, colour, h)
    assert whole > 200
    # Known colours: sRGB red is oklch(0.628 0.2577 29.23); white and black have no chroma.
    red, white, black = in_node([("lch", "#ff0000"), ("lch", "#ffffff"), ("lch", "#000000")])
    assert red == pytest.approx([0.628, 0.2577, 29.23], abs=0.005)
    assert white[0] == pytest.approx(1, abs=1e-6) and white[1] < 1e-6
    assert black[:2] == pytest.approx([0, 0], abs=1e-9)


@needs_node
@pytest.mark.parametrize("free", [tuple(GROUPS), ("colours",)])
def test_without_the_logo_the_draw_is_as_before(free):
    """Ruling 3802: the tick off, or no colour to lend, draws exactly as before, the same random
    sequence included; an empty logo is no logo."""
    plain = draws(free, options=FROZEN)
    assert {look["buttons"] for look in plain} == {"filled"}
    assert digest([{name: value for name, value in look.items() if name != "buttons"} for look in plain]) == BEFORE[free]
    assert draws(free, options=FROZEN, logo=[]) == plain


@needs_node
def test_with_the_logo_the_club_colour_is_one_of_its_colours_each_as_often():
    """Ruling 3802: taken as it is, not moved into Ruling 1306's band: a yellow stays yellow."""
    logo = [RED, BLUE, YELLOW]
    looks = draws(GROUPS, logo=logo)
    found = Counter(look["accent"] for look in looks)
    assert set(found) == set(logo)
    for colour in logo:
        assert 0.28 * len(looks) < found[colour] < 0.39 * len(looks), found
    assert oklch(YELLOW)[0] > 0.8  # far above the band's 0.62, and still drawn
    # The background as without the logo: a quarter each.
    background = Counter(look["background"] for look in looks)
    for value in OPTIONS["background"]:
        assert 0.18 * len(looks) < background[value] < 0.32 * len(looks), background


@needs_node
def test_the_second_colour_is_another_of_the_logos_colours_or_none():
    for logo in ([RED, BLUE], [RED, BLUE, YELLOW]):
        looks = draws(GROUPS, logo=logo)
        nones = sum(look["second_colour"] == "" for look in looks)
        assert 0.4 * len(looks) < nones < 0.6 * len(looks)  # half the time, as before
        pairs = Counter((look["accent"], look["second_colour"]) for look in looks if look["second_colour"])
        assert set(pairs) == {(a, b) for a in logo for b in logo if a != b}, pairs


@needs_node
def test_with_one_logo_colour_the_second_is_a_partner_of_its_hue():
    """Ruling 3802: Ruling 1306's partner (lightness 0.60-0.75, chroma 0.12-0.17), its hue the
    logo colour's plus 30, 150, 180 or 210 degrees."""
    for colour in (RED, YELLOW, PLUM):
        looks = draws(GROUPS, logo=[colour])
        assert {look["accent"] for look in looks} == {colour}
        hue = oklch(colour)[2]
        turns = Counter()
        partners = [look["second_colour"] for look in looks if look["second_colour"]]
        assert 0.4 * len(looks) < len(partners) < 0.6 * len(looks)
        for partner in partners:
            L2, C2, h2 = oklch(partner)
            assert 0.595 < L2 < 0.755 and C2 < 0.175, partner
            if C2 >= 0.06:
                [near] = [step for step in (30, 150, 180, 210) if apart((h2 - hue) % 360, step) < 3]
                turns[near] += 1
        assert set(turns) == {30, 150, 180, 210}, (colour, turns)


@needs_node
def test_one_logo_colour_and_only_the_colours_free_still_bring_a_new_look():
    """Ruling 1309 holds: the club colour already the logo's one colour, a press changes the
    second colour or the background, every time."""
    current = {**CURRENT, "accent": RED, "second_colour": "", "background": "plain"}
    looks = draws(["colours"], current=current, logo=[RED])
    assert None not in looks
    for look in looks:
        assert look["accent"] == RED
        assert (look["second_colour"], look["background"]) != ("", "plain"), look


@needs_node
def test_kept_colours_take_nothing_from_the_logo():
    """Ruling 3801: while «Colours» is kept, the logo changes nothing, the other sections' draws
    included."""
    free = ["letters", "shapes"]
    assert draws(free, seeds=SEEDS[:300], logo=[RED, BLUE]) == draws(free, seeds=SEEDS[:300])


# --- colours from the logo: the tick (round 83, Rulings 3801, 3803, 3804; plan task 2) -----------

from tests.test_editor_sections import first_style, wide_rules  # noqa: E402

LOGO_TICK = ('<div class="look-mix-row look-mix-logo" hidden><label for="look-mix-logo"><input type="checkbox" '
             'id="look-mix-logo" autocomplete="off">Colours from the logo</label></div>')
LOGO_CSS = [".look-mix-keep label,.look-mix-logo label{display:inline-flex;align-items:center;gap:.375rem;"
            "min-block-size:44px;cursor:pointer}",
            ".look-mix-keep input,.look-mix-logo input{margin:0}",
            ".look-mix-logo[hidden]{display:none}",
            ".look-mix-logo:has(input[aria-disabled=true]) label{opacity:.55;cursor:not-allowed}"]


@pytest.mark.django_db
def test_the_logo_tick_is_a_row_after_keep_hidden_until_the_script_shows_it(admin_client):
    """Ruling 3801: after the «Keep:» group, not in it (it keeps nothing); like the Keep ticks it
    has no name and no tick in the page, so it is never posted and never brought back."""
    box = the_box(page(admin_client))
    keep = box.index('<div class="look-mix-row look-mix-keep"')
    assert box.count(LOGO_TICK) == 1
    assert box.index("</div>", keep) < box.index(LOGO_TICK) < box.index('<p class="look-mix-said"')
    assert " name=" not in box and "checked" not in box


def test_the_logo_tick_has_a_word_for_the_translators():
    template = TEMPLATE.read_text(encoding="utf-8")
    at = template.index('{% translate "Colours from the logo" %}')
    # The comment ends the line before the one with the words (how makemessages reads it).
    assert re.search(r"\{# Translators: [^#]+ #\}$", template[:at].splitlines()[-2])


def test_the_logo_tick_is_as_big_as_the_keep_ticks_hides_and_dims():
    """Ruling 3801: a 44 px target like the Keep ticks; the row is a flex row, so «hidden» needs a
    rule; dimmed while «Colours» is kept, as a dimmed button is (Ruling 1340g). In the first style
    block, outside the container block (whose lines are pinned)."""
    template = TEMPLATE.read_text(encoding="utf-8")
    lines = first_style(template).split("\n")
    for css in LOGO_CSS:
        assert lines.count(css) == 1 and template.count(css) == 1, css
        assert css not in wide_rules(template)
    assert set(rule(".look-mix-logo:has(input[aria-disabled=true]) label").split(";")) == {
        "opacity:.55", "cursor:not-allowed"}


LABEL, COVER = "From your logo:", "From your cover picture:"
RED_RGB, BLUE_RGB, GREEN_RGB = "rgb(200, 30, 40)", "rgb(30, 60, 200)", "rgb(20, 150, 90)"
# OKLCH chroma below 0.04: a grey, a greige, a near-black brown and a cream.
GREYS = ["rgb(128, 128, 128)", "rgb(150, 140, 120)", "rgb(60, 40, 30)", "rgb(235, 225, 200)"]
# Just above it: a dark brown (0.045), lent. A pale cream (0.049) was lent too until Ruling 3852c:
# at OKLCH lightness 0.913, above 0.9 with chroma under 0.08, it is a badge's fill and lends nothing.
PALE = ["rgb(70, 45, 30)"]
CREAM = "rgb(240, 225, 190)"


def row(*colours, label=LABEL):
    return [label, list(colours)]


@needs_node
def test_the_script_watches_the_club_colours_row():
    """Ruling 3804: one observer, on the club colour's row where the editor script puts the
    swatch rows; a row is built, replaced or removed, never hidden (Ruling 3052d)."""
    [start] = on_the_page([])
    assert start["observed"] == [[True, {"childList": True}]]


@needs_node
def test_without_a_logo_colour_the_tick_stays_hidden():
    """Ruling 3801: no logo row, the cover's row alone, or a logo of greys: nothing to lend. Since
    Ruling 3852c also a logo of greys and a pale cream (Ruling 3852f)."""
    out = on_the_page([["rows", []], ["rows", [row(RED_RGB, label=COVER)]], ["rows", [row(*GREYS)]],
                       ["rows", [row(*GREYS, CREAM)]]])
    for step in out:
        assert step["logo"] == [True, False, "false"], step["logo"]


@needs_node
def test_a_logo_row_with_colour_shows_the_tick_ticked():
    _start, shown = on_the_page([["rows", [row(RED_RGB, BLUE_RGB), row(GREEN_RGB, label=COVER)]]])
    assert shown["logo"] == [False, True, "false"]
    _start, pale = on_the_page([["rows", [row(*GREYS, CREAM, *PALE)]]])
    assert pale["logo"] == [False, True, "false"]


@needs_node
def test_the_persons_choice_holds_while_shown_and_a_return_ticks_it_again():
    """Ruling 3801: ticked each time it goes from hidden to shown; while it stays shown, an untick
    stays, also when a new file brings a new row."""
    _start, shown, unticked, replaced, removed, back = on_the_page([
        ["rows", [row(RED_RGB)]], ["click", "logo"], ["rows", [row(BLUE_RGB)]], ["rows", []],
        ["rows", [row(RED_RGB)]]])
    assert shown["logo"][:2] == [False, True]
    assert unticked["logo"][:2] == [False, False] and unticked["prevented"] is False
    assert replaced["logo"][:2] == [False, False]
    assert removed["logo"][0] is True
    assert back["logo"][:2] == [False, True]


@needs_node
def test_a_press_with_the_tick_takes_the_club_colour_from_the_logo():
    """Ruling 3802 on the page: the logo row's coloured swatches, not its greys, not the cover's."""
    keep = [["tick", "letters", True], ["tick", "shapes", True]]
    rows = [["rows", [row(RED_RGB, *GREYS, BLUE_RGB), row(GREEN_RGB, label=COVER)]]]
    out = on_the_page(keep + rows + [["mix"]] * 30 + [["click", "logo"]] + [["mix"]] * 10)
    lent, unticked, free = out[4:34], out[34], out[35:]
    for pressed in lent:
        accent, second = pressed["values"]["accent"], pressed["values"]["second_colour"]
        assert accent in {RED, BLUE} and second in {"", RED, BLUE} and second != accent, pressed["values"]
        assert (pressed["said"], pressed["logo"]) == ("M", [False, True, "false"])
    assert {pressed["values"]["accent"] for pressed in lent} == {RED, BLUE}
    assert unticked["logo"] == [False, False, "false"]
    for pressed in free:  # the whole colour wheel again
        assert pressed["values"]["accent"] not in {RED, BLUE, "#14965a"}


@needs_node
def test_a_press_reads_the_row_on_screen():
    """Ruling 3803: a press right after a file is chosen uses the row the page shows then."""
    keep = [["tick", "letters", True], ["tick", "shapes", True]]
    *_, pressed = on_the_page(keep + [["rows", [row(RED_RGB)]], ["rows", [row(BLUE_RGB)], True], ["mix"]])
    assert pressed["values"]["accent"] == BLUE


@needs_node
def test_kept_colours_dim_the_tick_and_a_click_changes_nothing():
    """Ruling 3801: aria-disabled while «Colours» is kept; a click or Space does not tick or
    untick it (each handler checks the state, Ruling 1340f), and the press keeps the colours."""
    _start, _shown, kept, clicked, pressed, unkept, unticked = on_the_page([
        ["rows", [row(RED_RGB)]], ["tick", "colours", True], ["click", "logo"], ["mix"],
        ["tick", "colours", False], ["click", "logo"]])
    assert kept["logo"] == [False, True, "true"]
    assert clicked["prevented"] is True and clicked["logo"] == [False, True, "true"] and clicked["events"] == []
    assert not changed(kept, pressed) & set(GROUPS["colours"]) and changed(kept, pressed)
    assert unkept["logo"] == [False, True, "false"]
    assert unticked["prevented"] is False and unticked["logo"] == [False, False, "false"]


@needs_node
def test_the_logo_tick_is_no_section_to_keep():
    """Ruling 3801: never counted by Ruling 1305; «Nothing left to mix» only for all three kept."""
    out = on_the_page([["tick", group, True] for group in GROUPS] + [["mix"], ["tick", "shapes", False], ["mix"]])
    start, *ticked, pressed, untick, mixed = out
    assert start["logo"][1] is False  # unticked: were it a section, it would be free
    assert [step["mix"] for step in ticked] == ["false", "false", "true"]
    assert pressed["events"] == [] and pressed["said"] == "N"
    assert untick["mix"] == "false" and changed(start, mixed) <= set(GROUPS["shapes"]) and changed(start, mixed)


@needs_node
def test_enter_on_the_logo_tick_does_not_submit_the_form():
    """Ruling 3801, as Ruling 1342 for the Keep ticks."""
    _start, enter, space, tab = on_the_page([["key", "logo", "Enter"], ["key", "logo", " "], ["key", "logo", "Tab"]])
    assert enter["prevented"] is True
    assert space["prevented"] is False and tab["prevented"] is False


@needs_node
def test_back_restores_the_colour_a_logo_press_replaced():
    """Ruling 3803: the stack holds the fields, not the tick; a logo removed since changes nothing."""
    start, shown, pressed, removed, back = on_the_page([["rows", [row(RED_RGB)]], ["mix"], ["rows", []], ["back"]])
    assert pressed["values"]["accent"] == RED
    assert removed["logo"][0] is True and removed["values"] == pressed["values"]
    assert back["values"] == start["values"] and back["said"] == "B"


# --- the review: twins count once, a pale cream is not lent (Rulings 3852a, 3852c, 3852f) -------

from theming.look_check import CLOSE_COLOURS  # noqa: E402
from theming.palette import colour_distance  # noqa: E402

# Near-twins of one colour, as JPEG noise across a lightness band gives them: closer than the look
# check's 0.03 in OKLab (0.006, 0.020 and 0.027).
TWINS = [("#669935", "#689732"), ("#0133cd", "#0331c1"), ("#cc0002", "#bf0503")]


def rgb(colour):
    """A #rrggbb as the swatch's style gives it back."""
    return "rgb({}, {}, {})".format(*bytes.fromhex(colour[1:]))


def pressed(*colours, presses=40):
    """The looks of presses with only the colours free, a logo row of these swatches on the page."""
    keep = [["tick", "letters", True], ["tick", "shapes", True]]
    out = on_the_page(keep + [["rows", [row(*map(rgb, colours))]]] + [["mix"]] * presses)
    assert out[3]["logo"] == [False, True, "false"]
    return [step["values"] for step in out[4:]]


def none_or_partners(club, looks):
    """Ruling 3802 for a logo of one colour: the second colour none, or a partner (lightness
    0.60-0.75, chroma up to 0.17) whose hue is the club colour's plus 30, 150, 180 or 210."""
    hue = oklch(club)[2]
    seconds = [look["second_colour"] for look in looks]
    assert "" in seconds and {*seconds} != {""}
    for partner in filter(None, seconds):
        L2, C2, h2 = oklch(partner)
        assert 0.595 < L2 < 0.755 and C2 < 0.175, partner
        if C2 >= 0.06:
            assert any(apart((h2 - hue) % 360, step) < 3 for step in (30, 150, 180, 210)), (club, partner)


@needs_node
@pytest.mark.parametrize("twins", TWINS + [pair[::-1] for pair in TWINS])
def test_twin_swatches_lend_one_colour(twins):
    """Ruling 3852a: the first of two swatches closer than 0.03 is lent, the other not; the badge
    then has one colour, so the second colour is Ruling 3802's partner or none, never the twin
    that the look check would call «close to the club colour, so it hardly shows»."""
    first, twin = twins
    assert colour_distance(first, twin) < CLOSE_COLOURS
    looks = pressed(first, twin)
    assert {look["accent"] for look in looks} == {first}
    assert twin not in {look["second_colour"] for look in looks}
    none_or_partners(first, looks)


@needs_node
def test_a_twin_is_held_against_every_colour_kept_before_it():
    """Ruling 3852a: in the row's order, a twin after another colour is dropped too; 0.031 apart are
    two colours, 0.029 apart one. Ruling 3852f: only colours kept count, so a grey just beside a
    brown does not take the brown's place."""
    red, blue, near, far = "#cc0002", "#0133cd", "#be0503", "#bd0503"
    assert colour_distance(red, near) < CLOSE_COLOURS <= colour_distance(red, far)
    looks = pressed(red, blue, near)
    assert {look["accent"] for look in looks} == {red, blue}
    assert {look["second_colour"] for look in looks} == {"", red, blue}
    assert {look["accent"] for look in pressed(red, far)} == {red, far}
    grey, brown = "#443026", "#462d1e"  # OKLCH chroma 0.034 and 0.045, 0.012 apart
    assert colour_distance(grey, brown) < CLOSE_COLOURS
    looks = pressed(grey, brown)
    assert {look["accent"] for look in looks} == {brown}
    none_or_partners(brown, looks)


@needs_node
def test_a_pale_cream_is_not_lent():
    """Ruling 3852c: above OKLCH lightness 0.9 with chroma under 0.08 is a badge's fill, not a club
    colour (it stays in the swatch row to click). A light yellow of more chroma, and a beige just
    below 0.9, are lent."""
    cream, pale, yellow, beige = "#f0e1be", "#f4e3a8", "#f5e4a4", "#ebdcb4"
    assert [round(n, 3) for n in oklch(pale)[:2]] == [0.916, 0.078]
    assert [round(n, 3) for n in oklch(yellow)[:2]] == [0.918, 0.084]
    assert [round(n, 3) for n in oklch(beige)[:2]] == [0.897, 0.055]
    for skipped in (cream, pale):  # each first in its row, so the twin rule has nothing to hold it against
        assert {look["accent"] for look in pressed(skipped, RED)} == {RED}, skipped
    assert {look["accent"] for look in pressed(cream, pale, yellow)} == {yellow}
    assert {look["accent"] for look in pressed(cream, beige)} == {beige}


# --- colours from the logo in Chromium (round 83; plan task 3) -----------------------------------

from tests.test_appearance_admin import set_appearance  # noqa: E402
from tests.test_previews_follow_the_form import in_chromium, needs_chromium, two_colour_png  # noqa: E402

FROM_THE_LOGO = r"""
await page.goto(base + data.change);
const shown = (yes) => document.querySelector(".look-mix-logo").hidden !== yes;
const state = () => page.evaluate(() => {
  const tick = document.getElementById("look-mix-logo");
  const label = tick.closest("label");
  return { shown: tick.checkVisibility(), ticked: tick.checked, disabled: tick.getAttribute("aria-disabled"),
    height: label.getBoundingClientRect().height, opacity: getComputedStyle(label).opacity,
    accent: document.querySelector("[name=accent]").value, second: document.querySelector("[name=second_colour]").value };
});
const seen = {};
await settle(shown, true);
seen.first = await state();
// The letters and the shapes kept: ten presses draw the colours alone.
await page.check("#look-mix-letters");
await page.check("#look-mix-shapes");
seen.presses = [];
for (let i = 0; i < 10; i++) {
  await page.click(".look-mix button >> nth=0");
  seen.presses.push(await state());
}
// Enter on the tick sends nothing: no POST (a saved form comes back to this address, Ruling 3852b).
seen.posts = [];
const post = (request) => request.method() == "POST" && seen.posts.push(request.url());
page.on("request", post);
await page.focus("#look-mix-logo");
await page.keyboard.press("Enter");
await page.waitForTimeout(300);
page.off("request", post);
// With the colours kept, Space leaves the tick as it is.
await page.check("#look-mix-colours");
await page.focus("#look-mix-logo");
await page.keyboard.press("Space");
seen.kept = await state();
await page.uncheck("#look-mix-colours");
// Unticked by hand, then «Remove logo» and back: ticked again.
await page.uncheck("#look-mix-logo");
seen.unticked = await state();
await page.check("#id_remove_logo");
await settle(shown, false);
seen.removed = await state();
await page.uncheck("#id_remove_logo");
await settle(shown, true);
seen.back = await state();
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_the_logo_lends_its_colours_in_the_editor(live_server, admin_client):
    """Rulings 3801-3804 in Chromium, with a saved red and blue logo: the tick shows ticked, ten
    presses take the club colour from the logo only, Enter sends nothing, kept colours dim the
    tick and hold it, and «Remove logo» hides it until unticked, when it comes back ticked."""
    set_appearance(logo=two_colour_png(), logo_type="image/png", accent="#1f6f5c", second_colour="")
    seen = in_chromium(live_server, admin_client, FROM_THE_LOGO, change=CHANGE_URL)
    first = seen["first"]
    assert (first["shown"], first["ticked"], first["disabled"], first["opacity"]) == (True, True, "false", "1")
    assert first["height"] >= 44
    for pressed in seen["presses"]:
        assert pressed["accent"] in {RED, BLUE}, pressed
        assert pressed["second"] in {"", RED, BLUE} and pressed["second"] != pressed["accent"], pressed
    assert seen["posts"] == []  # Ruling 3852b: the form was not sent
    kept = seen["kept"]
    assert (kept["shown"], kept["ticked"], kept["disabled"], kept["opacity"]) == (True, True, "true", "0.55")
    assert (seen["unticked"]["shown"], seen["unticked"]["ticked"]) == (True, False)
    assert seen["removed"]["shown"] is False
    assert (seen["back"]["shown"], seen["back"]["ticked"]) == (True, True)


# --- a header in the second colour (round 85, Ruling 4025) ---------------------------------------

NAVY = "#1f4e8c"
# The form's options with the header's third value; the rest as round 83 froze them. FROZEN's
# 1,200-look digests above stay pinned: the two predicates and the clamp draw no random number, and
# Ruling 4051c's test draws more only for a kept second colour's header.
THREE = {**FROZEN, "header": ["light", "colour", "second"]}


def test_the_form_offers_the_three_headers():
    assert OPTIONS["header"] == THREE["header"] and FROZEN["header"] == ["light", "colour"]


@needs_node
def test_a_second_header_is_never_drawn_without_a_second_colour():
    """The colours free: half the draws have no second colour, and none of those has the second
    colour's header; the other half has it about a third of the time."""
    looks = draws(GROUPS, options=THREE)
    without = [look for look in looks if not look["second_colour"]]
    with_one = [look for look in looks if look["second_colour"]]
    assert {look["header"] for look in without} == {"light", "colour"}
    found = Counter(look["header"] for look in with_one)
    assert set(found) == {"light", "colour", "second"}
    for value in found:
        assert 0.25 * len(with_one) < found[value] < 0.42 * len(with_one), found


@needs_node
def test_kept_colours_decide_it_too():
    """The colours kept: the form's second colour, none or one, is the one the draw reads."""
    assert {look["header"] for look in draws(["shapes"], options=THREE)} == {"light", "colour"}
    looks = draws(["shapes"], current={**CURRENT, "second_colour": NAVY}, options=THREE)
    assert {look["header"] for look in looks} == {"light", "colour", "second"}


@needs_node
def test_the_second_header_gets_any_shape_half_the_time():
    """The edge is drawn for either coloured header (Rulings 1710, 4021.8)."""
    looks = [look for look in draws(["shapes"], current={**CURRENT, "second_colour": NAVY}, options=THREE)
             if look["header"] == "second"]
    found = Counter(look["edge"] for look in looks)
    assert set(found) == {"straight", "curve", "slant", "wave"}
    assert 0.4 * len(looks) < found["straight"] < 0.6 * len(looks), found


@needs_node
def test_a_drawn_second_header_without_a_second_colour_is_the_club_colours_and_not_new():
    """The clamp makes them one value: with only the two coloured headers to draw and nothing
    else, a press from the club colour's header brings nothing new without a second colour, and
    the second colour's band with one."""
    options = {**THREE, "corners": ["soft"], "card_style": ["soft"], "header": ["colour", "second"],
               "pattern": ["none"], "edge": ["straight"], "buttons": ["filled"]}
    current = {**CURRENT, "header": "colour"}
    assert draws(["shapes"], current=current, options=options, seeds=SEEDS[:50]) == [None] * 50
    looks = draws(["shapes"], current={**current, "second_colour": NAVY}, options=options, seeds=SEEDS[:50])
    assert {look["header"] for look in looks} == {"second"}


@needs_node
def test_an_edge_under_the_second_header_is_seen():
    """A stored wave under the second colour's band shows, so the straight edge drawn is new."""
    options = {**THREE, "corners": ["soft"], "card_style": ["soft"], "header": ["second"],
               "pattern": ["none"], "edge": ["straight"], "buttons": ["filled"]}
    current = {**CURRENT, "header": "second", "second_colour": NAVY, "edge": "wave"}
    looks = draws(["shapes"], current=current, options=options, seeds=SEEDS[:50])
    assert all(look and (look["header"], look["edge"]) == ("second", "straight") for look in looks)


@needs_node
def test_a_kept_shapes_section_keeps_the_second_header():
    """Kept means kept: the header and its edge stay the form's."""
    current = {**CURRENT, "header": "second", "second_colour": NAVY, "edge": "slant"}
    looks = draws(["colours", "letters"], current=current, options=THREE, seeds=SEEDS[:200])
    assert {(look["header"], look["edge"]) for look in looks} == {("second", "slant")}


@needs_node
@pytest.mark.parametrize("free", [["colours"], ["colours", "letters"]])
@pytest.mark.parametrize("second", [NAVY, ""])
@pytest.mark.parametrize("logo", [None, [RED, BLUE], [RED]])
def test_a_kept_second_header_keeps_a_second_colour(free, second, logo):
    """Ruling 4051c: with «Shapes and header» kept at the second colour's header, the colours drawn
    anew always bring a second colour, so the band the form keeps is the one the pages show (a
    stored «second» without one included: the press brings the band)."""
    current = {**CURRENT, "header": "second", "second_colour": second}
    looks = draws(free, current=current, options=THREE, seeds=SEEDS[:200], logo=logo)
    assert len(looks) == 200 and all(look["header"] == "second" for look in looks)
    assert all(re.fullmatch(HEX, look["second_colour"]) for look in looks), Counter(look["second_colour"] for look in looks)
    # The partner of Ruling 1306, or the logo's other colour, as when the draw keeps one by chance.
    if logo == [RED, BLUE]:
        assert {(look["accent"], look["second_colour"]) for look in looks} == {(RED, BLUE), (BLUE, RED)}


# Ruling 4051c: the random numbers drawn are the same, so every draw that does not keep the second
# colour's header is as before. The sha256 of 300 seeded looks each, drawn by the script before the
# ruling: (free sections, the form's header, its second colour, the logo's colours).
UNKEPT = {
    (("colours", "letters", "shapes"), "second", NAVY, None):
        "1ff9ac5dcb7d3d3257efaf82e222943a73977a6622df3b452dd052993da72feb",
    (("colours", "shapes"), "second", "", None): "82e8d6f9d10aa3da5ff2be2b1a0d27a0b8616bde425684ae1144588a6da0be6d",
    (("colours", "shapes"), "second", NAVY, (RED, BLUE)):
        "9cc11913d7a92e9963b51910c8fdc78d0ccd02e372960a2af392b013eb4048ae",
    (("colours",), "colour", NAVY, None): "d7e7225a1b1764ddbac64a5cbdac259c2a8b05c458f208bd23eb28496bb6d274",
    (("colours", "letters"), "light", "", None): "09d4dca55678458bdeffc0ee50e11deee1fb437cce160a15859a246f590f7f78",
    (("colours",), "colour", "", (RED, BLUE)): "78f4d327c83fcfdd4d4dce37661ecfcbba186f2bf50fc0bc74c4a68bdc113062",
    (("colours",), "light", "", (RED,)): "abf27adfdfbc99a34e26ac448492805309d626c3e65f86fb0a5622fa9081d002",
    (("colours", "letters", "shapes"), "second", "", (RED,)):
        "a47c26d8259e5ffd5f98cd1a953d6cb6beb62273fd08ed2fe2d43186f2883265",
}


@needs_node
def test_a_draw_that_does_not_keep_the_second_header_is_as_before():
    calls = [("draw", {**CURRENT, "header": header, "second_colour": second}, list(free), THREE, SEEDS[:300],
              *([] if logo is None else [list(logo)])) for free, header, second, logo in UNKEPT]
    assert [digest(looks) for looks in in_node(calls)] == list(UNKEPT.values())


# --- under the ready-made styles in Chromium (round 93, Rulings 4809, 4829) -----------------------

from django.utils import timezone  # noqa: E402

from tests.test_earlier_looks import BASE as LOOK_BASE  # noqa: E402
from theming.models import EarlierLook  # noqa: E402

BOX_PLACE = r"""
await page.goto(base + data.change);
await settle(() => !document.querySelector(".look-mix").hidden);
return page.evaluate(() => {
  const top = (element) => element.getBoundingClientRect().top + scrollY;
  const bottom = (element) => element.getBoundingClientRect().bottom + scrollY;
  const box = document.querySelector(".look-mix");
  const rows = document.querySelectorAll("#appearance-presets .appearance-preset-row");
  const fieldsets = [...document.querySelectorAll("#appearance_form fieldset")];
  // Round 94's «Feel» sits between them (Rulings 4928, 4960f): the section before it is the saved looks'.
  const feel = box.previousElementSibling;
  return { previous: feel.classList.contains("appearance-feel") ? feel.previousElementSibling.id : feel.id,
    feel: feel.classList.contains("appearance-feel"), after: bottom(rows[rows.length - 1]) <= top(box),
    recent: !!document.getElementById("appearance-earlier-heading"),
    before: bottom(box) <= top(fieldsets[0]), first: fieldsets[0].querySelector("h2").textContent,
    colours: fieldsets.findIndex((fieldset) => top(fieldset) > top(box)) };
});
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("history", [False, True])
def test_the_box_comes_right_after_the_ready_made_styles_and_before_your_club(live_server, admin_client, history):
    """Ruling 4809: «Try a new look» follows «Recently used» (or the styles, with no history) and
    comes before «Your club», as the page draws it; the script no longer moves it before the colours."""
    set_appearance(**LOOK_BASE)
    if history:
        EarlierLook.objects.create(**{**LOOK_BASE, "accent": "#a23b72"}, used_until=timezone.now())
    seen = in_chromium(live_server, admin_client, BOX_PLACE, change=CHANGE_URL)
    assert seen["recent"] is history
    assert seen["previous"] == "appearance-presets" and seen["after"] is True
    assert seen["feel"] is True  # «Feel» right above the box (round 94, Ruling 4928)
    assert seen["before"] is True and seen["first"] == "Your club" and seen["colours"] == 0
