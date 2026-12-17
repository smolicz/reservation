"""Round 65: point at the preview (Rulings 2101-2110; the builder check, 2121-2136, binds)."""
import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone, translation

from tests.factories import make_session
from tests.test_appearance_admin import EN, PNG, set_appearance
from tests.test_club_notice import member_pages
from tests.test_cover_home import set_cover
from tests.test_look_on_a_phone import wear
from theming.models import Appearance

pytestmark = pytest.mark.django_db
PREVIEW = "/admin/theming/appearance/preview/"
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
# Each key, the msgid of its label and the editor's field it leads to (Rulings 2123, 2124).
LABELS = {"header": "Header", "logo": "Logo", "club": "Club name", "cover": "Cover picture",
          "welcome": "Welcome text", "background": "Background", "cards": "Cards",
          "heading": "Font for headings", "accent": "Club colour"}
FIELDS = {"header": "id_header", "logo": "id_logo_upload", "club": "id_club_name", "cover": "id_cover_style",
          "welcome": "id_welcome_text", "background": "id_background", "cards": "id_card_style",
          "heading": "id_heading_font", "accent": "id_accent"}
MARK = re.compile(r'<(\w+)\b([^<>]*?) data-pick="([^"]*)" data-pick-label="([^"]*)"([^<>]*)>')
SHEET = '<link rel="stylesheet" href="/static/theming/pick.css">'
SCRIPT_TAG = '<script src="/static/theming/pick.js" defer></script>'


def unmarked(html):
    """``html`` without the marks for pointing at: the other rounds' tests pin the preview's
    markup as it was, and the marks are tested here (Ruling 2150b)."""
    return re.sub(r' data-pick="\w+" data-pick-label="[^"]*"', "", html)


def preview(client, headers=EN, **params):
    response = client.get(PREVIEW, {"mode": "light", **params}, **headers)
    assert response.status_code == 200
    return response.content.decode()


def marks(html):
    """(tag, key) of each marked part in page order; every label is its key's own."""
    found = MARK.findall(html)
    assert html.count("data-pick=") == len(found)
    for _tag, _before, key, label, _after in found:
        assert label == LABELS[key], key
    return [(tag, key) for tag, _before, key, _label, _after in found]


def two_months():
    """Three sessions, the first in the spotlight: the preview's list then has one in each of
    two months."""
    starts = timezone.localtime() + timedelta(days=3)
    make_session(title="Waldtag", starts_at=starts, spotlight=True)
    make_session(title="Basteln", starts_at=starts + timedelta(hours=1))
    make_session(title="Singen", starts_at=starts + timedelta(days=40))


# The home preview's marks in page order with two_months(): the spotlight's heading and card
# (the review, Rulings 2161, 2163), then a month's heading and its session in each month.
HOME = [("body", "background"), ("header", "header"), ("span", "club"), ("section", "welcome"),
        ("h1", "heading"), ("h2", "heading"), ("div", "cards"), ("h2", "heading"), ("li", "cards"),
        ("h2", "heading"), ("li", "cards")]
# With the notice under the header and the overview after the spotlight too (Ruling 2161).
HOME_ALL = HOME[:3] + [("section", "accent")] + HOME[3:7] + [("section", "cards")] + HOME[7:]


# --- the marks (Rulings 2102, 2123; plan task 1) --------------------------------------------------

@pytest.mark.parametrize("layout", ["list", "cards"])
def test_the_home_preview_marks_its_parts_in_both_layouts(admin_client, layout):
    """The notice, the spotlight and the overview too (the review, Ruling 2161, replacing 2123's
    «not the spotlight, overview, notice»); the categories are not in the preview."""
    two_months()
    set_appearance(welcome_text="Willkommen!", notice_text="Sommerpause", month_overview=True, layout=layout)
    html = preview(admin_client)
    assert "Sommerpause" in html and "Waldtag" in html  # the notice and the spotlight are there
    assert marks(html) == HOME_ALL


def test_the_session_preview_marks_its_parts(admin_client):
    html = preview(admin_client, page="session")
    assert marks(html) == [("body", "background"), ("header", "header"), ("span", "club"), ("h1", "heading"),
                           ("section", "cards"), ("h2", "heading"), ("button", "accent")]
    assert re.search(r'<section class="card" id="signup" aria-labelledby="signup-heading" data-pick="cards"', html)
    assert re.search(r'<h2 id="signup-heading" data-pick="heading"', html)
    assert re.search(r'<button type="submit" data-pick="accent"', html)


def test_the_header_stays_inert_and_the_body_is_the_background(admin_client):
    html = preview(admin_client)
    # The header's wide column (round 79, Ruling 3424) comes before the marks.
    assert re.search(r'<header class="site-header" style="--col:64rem" data-pick="header" data-pick-label="Header" inert>',
                     html)
    assert '<body data-pick="background" data-pick-label="Background">' in html
    # The name itself, not the brand link, which spans the header's row (Ruling 2150d).
    assert '<a class="brand" href="/"><span data-pick="club" data-pick-label="Club name">' in html


@pytest.mark.parametrize("alone", [False, True])
def test_with_a_logo_the_logo_is_marked_and_the_name_beside_it(admin_client, alone):
    set_appearance(logo=PNG, logo_type="image/png", logo_alone=alone)
    html = preview(admin_client)
    brand = re.search(r'<a class="brand[^"]*" href="/">(.*?)</a>', html).group(1)
    assert re.fullmatch(r'<img [^>]* data-pick="logo" data-pick-label="Logo">'
                        + ("" if alone else r'<span data-pick="club" data-pick-label="Club name">[^<]*</span>'), brand)
    assert ("brand-alone" in html) == alone


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_each_cover_style_marks_the_cover_once(admin_client, style):
    """Both places the cover renders (Ruling 2123): over the page, or in the welcome card."""
    set_cover(cover_style=style, welcome_text="Willkommen!")
    html = preview(admin_client)
    found = marks(html)
    assert found.count(("div", "cover")) == 1
    tag = re.search(r'<div class="cover[^"]*"[^>]*>', html).group(0)
    assert tag.endswith(' data-pick="cover" data-pick-label="Cover picture">')
    if style == "beside":
        assert '<div class="cover cover-beside" data-pick' in html
        assert found.index(("section", "welcome")) < found.index(("div", "cover"))
    else:
        assert found.index(("div", "cover")) < found.index(("section", "welcome"))


def test_a_cover_just_chosen_is_marked_too(admin_client):
    html = preview(admin_client, cover="new", cover_style="tall")
    assert '<div class="cover cover-tall" data-pick="cover" data-pick-label="Cover picture">' in html


def test_the_dark_preview_is_marked_as_the_light_one(admin_client):
    two_months()
    set_appearance(welcome_text="Willkommen!")
    assert marks(preview(admin_client, mode="dark")) == marks(preview(admin_client)) == HOME


def test_the_labels_are_the_fields_german_names(admin_client):
    """Rulings 2102, 2134: the outline reads «Kopfzeile» in German."""
    two_months()
    set_cover(welcome_text="Willkommen!")
    html = preview(admin_client, DE)
    labels = dict((key, label) for _tag, _b, key, label, _a in MARK.findall(html))
    labels.update((key, label) for _tag, _b, key, label, _a in MARK.findall(preview(admin_client, DE, page="session")))
    assert set(labels) == set(LABELS) - {"logo"}
    with translation.override("de"):
        assert labels == {key: translation.gettext(LABELS[key]) for key in labels}
    assert labels["header"] == "Kopfzeile" and labels["cover"] == "Titelbild"


# --- no part falls through to the background (the review, Rulings 2161, 2163) ----------------------

NOTICE = ('<section class="notice-band" style="--col:64rem" aria-label="Notice from the club" data-pick="accent" '
          'data-pick-label="Club colour" inert>')
OVERVIEW = ('<section class="card month-box" aria-labelledby="month-overview-heading" data-pick="cards" '
            'data-pick-label="Cards">')


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_the_notice_the_spotlight_and_the_overview_lead_to_their_own_settings(admin_client, layout):
    """Ruling 2161: unmarked, they were the body's, so pointing at them outlined the whole page as
    «Background». The notice's tint is the club colour's; the spotlight's card and the overview
    are cards, which «Cards» changes. The spotlight's heading is drawn in the headings' font
    (Ruling 2163). The footer sits on the page's background and stays the body's."""
    two_months()
    set_appearance(notice_text="Sommerpause", month_overview=True, layout=layout)
    html = preview(admin_client)
    assert html.count(NOTICE) == html.count(OVERVIEW) == 1
    assert len(re.findall(r'<h2 id="spotlight-heading" data-pick="heading" data-pick-label="Font for headings">',
                          html)) == 1
    assert len(re.findall(r'<div class="card spotlight-card"(?: id="s-[\w-]+")? data-pick="cards" '
                          r'data-pick-label="Cards">', html)) == 1
    assert '<footer class="site-footer" style="--col:64rem" inert>' in html  # Ruling 3424


def test_the_session_preview_marks_the_notice_too(admin_client):
    set_appearance(notice_text="Sommerpause")
    html = preview(admin_client, page="session")
    assert html.count(NOTICE) == 1 and ("section", "accent") in marks(html)


def test_the_real_home_page_with_the_notice_the_spotlight_and_the_overview_carries_none(client):
    two_months()
    set_appearance(notice_text="Sommerpause", month_overview=True)
    html = client.get("/", **EN).content.decode()
    assert "notice-band" in html and "spotlight-card" in html and "month-box" in html
    assert "data-pick" not in html and "pick." not in html


# --- real pages are as they were (Rulings 2102, 2135) ---------------------------------------------

def test_real_pages_carry_no_marks_and_no_pick_files(client):
    set_cover(welcome_text="Willkommen!", notice_text="Sommerpause", cover_style="beside", layout="cards",
              logo=PNG, logo_type="image/png")
    for name, html in member_pages(client).items():
        assert "data-pick" not in html and "pick.css" not in html and "pick.js" not in html, name


@pytest.mark.parametrize("style", ["band", "tall"])
def test_the_home_page_with_a_cover_carries_none(client, style):
    set_cover(cover_style=style, welcome_text="Willkommen!")
    html = client.get("/", **EN).content.decode()
    assert "cover" in html and "data-pick" not in html and "pick." not in html


def test_the_shared_look_preview_carries_none(client):
    """Round 54's preview is a real page in a new look: no preview_mode (Ruling 2135)."""
    session = make_session()
    wear(client)
    for url in ("/", reverse("session_detail", args=[session.public_id])):
        html = client.get(url, **EN).content.decode()
        assert "look-preview-band" in html and "data-pick" not in html and "pick." not in html, url


# --- the links in the preview (Ruling 2127) -------------------------------------------------------

@pytest.mark.parametrize("page", ["home", "session"])
def test_the_preview_links_the_sheet_and_the_script_after_site_css(admin_client, page):
    html = preview(admin_client, page=page)
    head = html[:html.index("</head>")]
    assert html.count(SHEET) == head.count(SHEET) == 1
    assert html.count(SCRIPT_TAG) == head.count(SCRIPT_TAG) == 1
    site = '<link rel="stylesheet" href="/static/signups/site.css">'
    status = '<link rel="stylesheet" href="/static/signups/status.css">'
    assert head.index(site) < head.index(SHEET) < head.index(SCRIPT_TAG)
    # Not in the scripts block, which each page fills: right after site.css, the status chips'
    # sheet, which comes with it (Ruling 3521), and lines.css, which comes right after those on
    # every themed page (Rulings 3605, 3653a).
    lines = '<link rel="stylesheet" href="/static/signups/lines.css">'
    assert head[head.index(site) + len(site):].lstrip().startswith(status)
    assert head[head.index(status) + len(status):].lstrip().startswith(lines)
    assert head[head.index(lines) + len(lines):].lstrip().startswith(SHEET)


def test_the_email_preview_has_none(admin_client):
    html = admin_client.get("/admin/theming/appearance/preview/email/", **EN).content.decode()
    assert "data-pick" not in html and "pick." not in html


def test_the_keys_in_the_pages_are_the_nine(admin_client):
    set_cover(welcome_text="Willkommen!", logo=PNG, logo_type="image/png")
    two_months()
    keys = {key for _tag, key in marks(preview(admin_client)) + marks(preview(admin_client, page="session"))}
    assert keys == set(FIELDS)
    set_appearance(logo_type="")
    assert ("img", "logo") not in marks(preview(admin_client))


# --- the script and its sheet (Rulings 2104, 2122, 2124, 2127, 2130; plan task 2) -----------------

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from html import unescape  # noqa: E402
from pathlib import Path  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, staff_client  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PICK_JS = ROOT / "theming/static/theming/pick.js"
PICK_CSS = ROOT / "theming/static/theming/pick.css"
HINT = "Click a part of a preview to go to its setting."
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")


def editor(client) -> str:
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_the_files_keep_to_their_caps():
    # Ruling 4961e: a group of cards gets its chosen card's focus, from a preview or from its label
    # (3,746 bytes; no editor script's cap had room for it). Ruling 2162 (2150f said 3,400; 2122 2,200).
    assert 0 < PICK_JS.stat().st_size <= 3800
    # Ruling 4826 (round 93, the mark of what changed; 2122: 900), and 146 bytes more for the rings
    # inside a part as wide as the frame (Ruling 4861b: the cap moves by the bytes added).
    assert 0 < PICK_CSS.stat().st_size <= 1346


def test_neither_file_reaches_out():
    for path in (PICK_JS, PICK_CSS):
        text = path.read_text(encoding="utf-8")
        assert "http://" not in text and "https://" not in text and "url(" not in text, path.name
        assert "@import" not in text, path.name


def test_the_script_holds_no_words_of_its_own():
    """Ruling 2127: every string is a name, a selector or the reduced-motion query, or holds no
    letter; no single-quoted or template strings, and no HTML written."""
    text = PICK_JS.read_text(encoding="utf-8")
    assert text.startswith('"use strict";\n')
    assert "'" not in text and "`" not in text
    assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text
    found = re.findall(r'"((?:[^"\\]|\\.)*)"', text)
    assert found
    for literal in found:
        assert literal == "use strict" or literal == "(prefers-reduced-motion: reduce)" \
            or re.fullmatch(r"[\w\[\]().:=-]+", literal) or not re.search(r"[A-Za-z]", literal), literal


def test_the_map_is_the_nine_keys():
    """Ruling 2124: one map, used by both sides."""
    text = PICK_JS.read_text(encoding="utf-8")
    assert dict(re.findall(r'\b(\w+): "(id_\w+)"', text)) == FIELDS
    assert len(re.findall(r'"id_\w+"', text)) == 9


def test_an_editor_has_the_nine_fields_and_a_viewer_none(client, admin_client):
    """Ruling 2125: the preview asks the editor for each field, so a viewer gets no outline."""
    html = editor(admin_client)
    for key, field in FIELDS.items():
        assert html.count(f'id="{field}"') == 1, key
    viewer = editor(staff_client(client, "view_appearance"))
    for key, field in FIELDS.items():
        assert f'id="{field}"' not in viewer, key


def test_the_sheet_draws_one_box_and_its_tag():
    css = PICK_CSS.read_text(encoding="utf-8")
    box = re.search(r"#pick-box\{([^}]*)\}", css).group(1)
    for rule in ("position:fixed", "pointer-events:none", "box-sizing:border-box",
                 "outline:2px dashed var(--link)", "outline-offset:-2px", "z-index:9",
                 "box-shadow:inset 0 0 0 2px var(--bg)"):  # the gaps in the page's colour (Ruling 2150e)
        assert rule in box, rule
    tag = re.search(r"#pick-box::after\{([^}]*)\}", css).group(1)
    for rule in ("content:attr(data-label)", "position:absolute", "background:var(--link)", "color:var(--bg)",
                 "font:600 12px/1.4 system-ui", "padding:",
                 "box-shadow:0 0 0 1px var(--bg)"):  # a ring, for a header in the club colour (2150e)
        assert rule in tag, rule
    # The tag sits on the line, lowered to stay in the frame: inside when the part is at the top
    # (Ruling 2150e). 1.4em is its height.
    assert "top:max(-1.4em,calc(0px - var(--top)))" in tag and "bottom" not in tag
    assert "html[data-picking]{cursor:pointer}" in css
    forced = css[css.index("@media (forced-colors:active)"):]
    assert "outline-color:Highlight" in forced and "background:Highlight" in forced
    assert "color:HighlightText" in forced
    assert ":hover" not in css  # the preview is inert: the script reads the pointer (Ruling 2121)


def test_the_sheet_draws_the_mark_of_what_the_editor_shows():
    """Rulings 4806, 4826 (round 93): the part the editor brought into view is ringed for 2 s, at
    its own size, under the box, fading only for those who allow motion; a solid line in forced
    colours."""
    css = PICK_CSS.read_text(encoding="utf-8")
    mark = re.search(r"#pick-shown\{([^}]*)\}", css).group(1)
    for rule in ("position:absolute", "pointer-events:none", "border-radius:6px", "z-index:8",
                 "box-shadow:0 0 0 3px var(--bg),0 0 0 6px var(--link),0 0 0 8px var(--bg)"):
        assert rule in mark.split(";"), rule
    assert "animation" not in mark and "transition" not in css
    motion = css[css.index("@media (prefers-reduced-motion:no-preference)"):]
    motion = motion[:motion.index("}}") + 2]
    assert re.search(r"#pick-shown\{animation:pick-shown 2s [\w-]+ both\}", motion)
    assert css.count("animation") == 1
    frames = re.search(r"@keyframes pick-shown\{(.*?)\}\}", css).group(1)
    assert frames.startswith("0%,to{opacity:0}")
    forced = css[css.index("@media (forced-colors:active)"):]
    assert "#pick-shown{outline:3px solid Highlight;box-shadow:none}" in forced


def test_a_mark_as_wide_as_the_frame_draws_its_rings_inside():
    """Ruling 4861b: the frame's edges would cut an outer ring on the header, the notice band or
    the band cover to a line that reads as a border, so the script marks such a part «wide» and
    the same three rings are drawn inside it; in forced colours the line moves in by 3 px."""
    css = PICK_CSS.read_text(encoding="utf-8")
    forced = css.index("@media (forced-colors:active)")
    assert css.index("#pick-shown{") < css.index(
        "#pick-shown.wide{box-shadow:inset 0 0 0 3px var(--bg),inset 0 0 0 6px var(--link),inset 0 0 0 8px var(--bg)}"
    ) < forced
    assert "#pick-shown.wide{outline-offset:-3px}" in css[forced:]
    assert css.count("#pick-shown.wide{") == 2 and css.count("inset") == 4  # the box's own one, and three


# --- the editor (Rulings 2106, 2126-2128) ----------------------------------------------------------

TAG = '<script src="/static/theming/pick.js" defer></script>'


def test_the_editor_links_the_script_after_look_mix_for_everyone(client, admin_client):
    html = editor(admin_client)
    head = html[:html.index("</head>")]
    assert html.count(TAG) == head.count(TAG) == 1
    assert head.index("/theming/appearance-admin.js") < head.index("/theming/look-code.js") \
        < head.index("/theming/look-mix.js") < head.index(TAG)
    assert "pick.css" not in html  # the editor draws no box
    viewer = editor(staff_client(client, "view_appearance"))
    head = viewer[:viewer.index("</head>")]
    assert viewer.count(TAG) == head.count(TAG) == 1 and "look-mix.js" not in viewer
    assert head.index("/theming/look-code.js") < head.index(TAG)


@pytest.mark.parametrize("url", ["/admin/", "/admin/signups/session/add/", "/admin/auth/user/"])
def test_no_other_admin_page_links_it(admin_client, url):
    response = admin_client.get(url, **EN)
    assert response.status_code == 200
    assert "pick.js" not in response.content.decode()


def test_the_hint_is_under_the_preview_heading_hidden_until_the_script_shows_it(admin_client):
    html = editor(admin_client)
    found = re.search(r'<h2 id="appearance-previews-heading">Preview</h2>\s*'
                      r'<p class="appearance-pick-hint" hidden>([^<]*)</p>', html)
    assert found and unescape(found.group(1)) == HINT
    assert html.count("appearance-pick-hint") == 2  # the paragraph and its rule
    assert ".appearance-pick-hint{margin:0 0 .5rem;font-size:.8125rem;color:var(--body-quiet-color)}" in html


def test_the_highlight_rule_is_in_the_change_forms_style(admin_client):
    html = editor(admin_client)
    style = html[html.index(".appearance-presets{"):]
    style = style[:style.index("</style>")]
    assert ".appearance-picked{outline:2px solid var(--link-fg);outline-offset:2px}" in style


# --- the script in node, on a stand-in page (Rulings 2121, 2122, 2125, 2126, 2128, 2131-2133) ------

# A scenario sets up a preview or the editor, loads the script, plays events and returns a result.
# Frames and timers run only when the scenario says so: step() and settle() for the animation
# frames, wait() for the timers.
PAGE = r"""
const PICK_JS = process.argv[1];
const FIELDS = JSON.parse(process.argv[2]);
const ORIGIN = "http://club.test";
const sent = [], frames = [], timers = [];
function target(props) {
  const listeners = {};
  return Object.assign({
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
    fire(type, props) {
      const event = { type, ...props };
      (listeners[type] || []).forEach(fn => fn(event));
      if (this["on" + type]) this["on" + type](event);
    },
  }, props);
}
function element(props) {
  const attributes = {}, classes = new Set();
  return Object.assign({
    style: { setProperty(name, value) { this[name] = value; } }, dataset: {}, hidden: false, up: null,
    setAttribute(name, value) { attributes[name] = String(value); },
    hasAttribute(name) { return name in attributes; },
    toggleAttribute(name, force) {
      if (force === undefined ? !(name in attributes) : force) attributes[name] = ""; else delete attributes[name];
      return name in attributes;
    },
    contains(other) { for (let e = other; e; e = e.up) if (e === this) return true; return false; },
    classList: { add: c => classes.add(c), remove: c => classes.delete(c), contains: c => classes.has(c) },
  }, props);
}
// A part: its key, its label, its rectangle [left, top, width, height] and the part around it.
function part(key, label, [left, top, width, height], up = null) {
  const p = element({ up, dataset: { pick: key, pickLabel: label } });
  p.move = (l, t) => { left = l; top = t; };
  p.getBoundingClientRect = () => ({ left, top, width, height, right: left + width, bottom: top + height });
  return p;
}
global.window = target({});
global.addEventListener = window.addEventListener;
global.location = { origin: ORIGIN };
global.requestAnimationFrame = fn => frames.push(fn);
let clock = 1000;
global.setTimeout = (fn, ms, ...args) => timers.push({ fn, ms, args });
global.clearTimeout = id => { if (id) timers[id - 1] = null; };
let reduced = false;
global.matchMedia = query => ({ matches: query === "(prefers-reduced-motion: reduce)" && reduced });
// One frame, 16 ms on; or frames until none is asked for.
const step = () => { clock += 16; frames.splice(0).forEach(fn => fn(clock)); };
const settle = () => { for (let n = 0; frames.length && n < 100; n++) step(); };
// Each timer runs once; an id is never given twice.
const wait = () => timers.forEach((t, i) => { if (t) { timers[i] = null; t.fn(...t.args); } });
// The waits still pending, by their delay.
const pending = () => timers.filter(Boolean).map(t => t.ms);

// A preview frame: inside the editor (framed) or alone, with the editor's fields given by id.
let box = null, root = null;
function preview(parts, { framed = true, ids = Object.values(FIELDS) } = {}) {
  root = element({ clientWidth: 400, clientHeight: 300 });
  const body = element({ appendChild(child) { return (box = child); } });
  global.document = target({
    documentElement: root, body,
    querySelector: s => s === "[data-pick]" ? parts[0] || null : null,
    querySelectorAll: s => s === "[data-pick]" ? parts : [],
    createElement: tag => element({ tagName: tag }),
  });
  const editor = { getElementById: id => ids.includes(id) ? element({}) : null };
  global.parent = framed ? { document: editor, postMessage: (data, origin) => sent.push([data, origin]) } : window;
  require(PICK_JS);
}
const move = (x, y, pointerType = "mouse") => { document.fire("pointermove", { clientX: x, clientY: y, pointerType }); step(); };
const click = (x, y) => document.fire("click", { clientX: x, clientY: y });
const seen = () => box && (box.hidden ? null : box.dataset.label);
// The box: top right bottom left in a 400 by 300 frame, 4px round the part and within the frame.
const at = () => box && box.style.inset;
// The room above the box, for its tag.
const room = () => box.style["--top"];
const picking = () => root.hasAttribute("data-picking");

// The editor: a field and a row per id, the two preview frames and the email's. A field named in
// `groups` is a group of cards (Ruling 4921) with its chosen card's radio, which has its own focus.
let fields = {}, hint = null;
const light = {}, dark = {}, email = {};
function theEditor({ ids = Object.values(FIELDS), rows = true, groups = [] } = {}) {
  hint = element({ hidden: true });
  fields = {};
  for (const id of ids) {
    const row = element({ id: "row-" + id }), parent = element({ id: "parent-" + id });
    const chosen = groups.includes(id) ? element({ id: id + "_1", focuses: [], focus(options) { this.focuses.push(options); } }) : null;
    fields[id] = element({ id, parentNode: parent, scrolls: [], focuses: [], chosen, role: chosen ? "radiogroup" : null,
      closest: s => s === ".form-row" && rows ? row : null, querySelector: s => s === "input:checked" ? chosen : null,
      scrollIntoView(options) { this.scrolls.push(options); }, focus(options) { this.focuses.push(options); } });
    fields[id].row = rows ? row : parent;
  }
  global.document = target({
    querySelector: s => s === ".appearance-pick-hint" ? hint : null,
    querySelectorAll: s => s === "iframe[data-preview-mode]:not([data-fit-height])"
      ? [{ contentWindow: light }, { contentWindow: dark }] : [],
    getElementById: id => fields[id] || null,
  });
  global.parent = window;
  require(PICK_JS);
}
const message = (data, source = light, origin = ORIGIN) => window.fire("message", { data, source, origin });
const lit = () => Object.values(fields).filter(f => f.row.classList.contains("appearance-picked")).map(f => f.id);
const result = (function () { SCENARIO })();
console.log(JSON.stringify(result));
"""


def in_page(scenario):
    """Run ``scenario`` (the body of a JS function) on the stand-in page; its return value."""
    out = subprocess.run(["node", "-e", PAGE.replace("SCENARIO", scenario), str(PICK_JS), json.dumps(FIELDS)],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


# The page, in page order: the background, the header with the logo in it, and a card.
PARTS = """
    const background = part("background", "Background", [0, -100, 400, 1000]);
    const header = part("header", "Header", [0, 0, 400, 60], background);
    const logo = part("logo", "Logo", [10, 10, 100, 40], header);
    const card = part("cards", "Cards", [20, 100, 360, 80], background);
    const parts = [background, header, logo, card];
"""


@needs_node
def test_the_innermost_part_under_the_pointer_wins():
    """Rulings 2121, 2132: the logo over the header, the header over the background."""
    assert in_page(PARTS + """
        preview(parts);
        const before = [seen(), picking()];
        move(50, 30); const onLogo = [seen(), at(), picking()];
        move(200, 140); const onCard = [seen(), at(), room()];
        move(250, 30); const onHeader = seen();
        return [before, onLogo, onCard, onHeader];
    """) == [[None, False], ["Logo", "6px 286px 246px 6px", True],
             ["Cards", "96px 16px 116px 16px", "96px"], "Header"]


@needs_node
def test_of_two_parts_that_overlap_the_one_on_top_wins():
    """The welcome card drawn over the cover wins there, though it is the larger (Ruling 2150a)."""
    assert in_page("""
        const background = part("background", "Background", [0, 0, 400, 1000]);
        const cover = part("cover", "Cover picture", [0, 60, 400, 120], background);
        const welcome = part("welcome", "Welcome text", [20, 150, 360, 200], background);
        preview([background, cover, welcome]);
        move(200, 100); const onCover = seen();
        move(200, 160); const onBoth = seen();
        move(200, 300);
        return [onCover, onBoth, seen()];
    """) == ["Cover picture", "Welcome text", "Welcome text"]


@needs_node
def test_the_box_goes_out_to_a_part_around_it_only_after_a_pause():
    """Crossing the gap between two cards never flashes the whole page (Ruling 2150c)."""
    assert in_page(PARTS + """
        preview(parts);
        move(200, 140);
        move(200, 190);  // the gap under the card: the background, around it
        const inGap = [seen(), frames.length];
        move(200, 150); settle();  // back on the card before the pause is over
        const back = seen();
        move(200, 190);
        const left = clock;
        while (seen() == "Cards") step();
        const paused = clock - left;
        move(50, 30); move(250, 30);  // from the logo out to the header
        const out = seen(); settle();
        return [inGap, back, seen() && paused, out, seen()];
    """) == [["Cards", 1], "Cards", 256, "Logo", "Header"]


@needs_node
def test_after_a_pause_has_run_out_the_next_move_out_waits_its_own():
    """The review, Ruling 2162: from the logo out to the header the box waits, then rests on the
    header. A move from there out to the background waits 250 ms again. Before, the first pause's
    start stayed set, and the box went round the whole page at once."""
    assert in_page(PARTS + """
        preview(parts);
        move(50, 30); move(250, 30);  // from the logo out to the header
        settle(); clock += 1000;  // the box goes to the header, and the pointer rests there
        const rested = seen();
        move(200, 80);  // one move out to the background, between the header and the card
        const first = seen();
        const left = clock;
        while (seen() == "Header") step();
        return [rested, first, clock - left, seen()];
    """) == ["Header", "Header", 256, "Background"]


@needs_node
def test_the_box_shows_what_is_in_the_frame_and_its_tag_goes_inside_at_the_top():
    assert in_page(PARTS + """
        preview(parts);
        move(200, 250);
        const page = [seen(), at(), room()];
        move(200, 140);
        const onCard = room();
        // Scrolled: the box follows the card, off the pointer now, then goes to the background.
        card.move(20, 12); window.fire("scroll"); step();
        const followed = [seen(), at(), room()];
        settle();
        return [page, onCard, followed, seen()];
    """) == [["Background", "0px 0px 0px 0px", "0px"], "96px", ["Cards", "8px 16px 204px 16px", "8px"],
             "Background"]


@needs_node
def test_the_sheet_is_told_the_room_above_the_box_for_its_tag():
    """Ruling 2150e: none for a part above the frame's top edge."""
    assert in_page("""
        const welcome = part("welcome", "Welcome text", [20, 30, 360, 100]);
        preview([welcome]);
        const seenAt = [];
        for (const top of [30, 21, 5, 4, -50]) { welcome.move(20, top); move(200, top + 60); seenAt.push(room()); }
        return seenAt;
    """) == ["26px", "17px", "1px", "0px", "0px"]


@needs_node
def test_the_box_is_one_hidden_div_for_no_reader():
    assert in_page(PARTS + """
        preview(parts);
        return [box.tagName, box.id, box.hidden, box.hasAttribute("aria-hidden")];
    """) == ["div", "pick-box", True, True]


@needs_node
def test_leaving_the_frame_hides_the_box():
    assert in_page(PARTS + """
        preview(parts);
        move(50, 30);
        document.fire("pointerleave"); step();
        return [seen(), picking(), frames.length];
    """) == [None, False, 0]


@needs_node
def test_a_click_sends_the_key_of_the_smallest_part_to_the_editor():
    assert in_page(PARTS + """
        preview(parts);
        click(50, 30); click(200, 140); click(200, 250); click(500, 30);
        return sent;
    """) == [[{"pick": key}, "http://club.test"] for key in ("logo", "cards", "background")]


@needs_node
def test_a_tap_picks_at_once_with_no_outline_first():
    """Ruling 2131."""
    assert in_page(PARTS + """
        preview(parts);
        move(50, 30, "touch");
        const touched = seen();
        click(50, 30);
        return [touched, frames.length, sent];
    """) == [None, 0, [[{"pick": "logo"}, "http://club.test"]]]


@needs_node
def test_no_message_and_no_box_outside_a_frame():
    """Ruling 2125: opened on its own, the preview sends nothing."""
    assert in_page(PARTS + """
        preview(parts, { framed: false });
        move(50, 30); click(50, 30);
        return [box, sent];
    """) == [None, []]


@needs_node
def test_a_viewer_gets_no_outline_and_sends_nothing():
    """Ruling 2125: a part counts only when the editor has its field."""
    assert in_page(PARTS + """
        preview(parts, { ids: [] });
        move(50, 30); move(200, 140); click(50, 30);
        return [seen(), picking(), sent];
    """) == [None, False, []]


@needs_node
def test_a_part_counts_only_if_its_field_is_in_the_editor():
    assert in_page(PARTS + """
        preview(parts, { ids: ["id_header", "id_background"] });
        move(50, 30); click(50, 30);
        return [seen(), sent];
    """) == ["Header", [[{"pick": "header"}, "http://club.test"]]]


# The home preview's regions the review found falling through to the body (Ruling 2161), as the
# stand-in draws them in its 400 by 300 frame: the opening tag that starts each, and its rectangle.
REGIONS = [('<section class="notice-band"', [0, 60, 400, 30]), ('<h2 id="spotlight-heading"', [20, 100, 360, 20]),
           ('<div class="card spotlight-card"', [20, 125, 360, 60]),
           ('<section class="card month-box"', [20, 195, 360, 60]), ('<footer class="site-footer"', [0, 265, 400, 35])]


def mark_on(html, start):
    """[key, label] of the mark on the element whose opening tag starts with ``start``, or None."""
    found = MARK.match(html, html.index(start))
    return [found.group(3), found.group(4)] if found else None


@needs_node
def test_pointing_at_the_notice_the_spotlight_and_the_overview_names_their_own_settings(admin_client):
    """Ruling 2161 in the script: each region carries the mark the preview gives it, over the body.
    Before, the notice, the spotlight and the overview had none: «Background» round the whole page,
    and a click led to its field. The footer still has none (Ruling 2161), nor needs one."""
    two_months()
    set_appearance(notice_text="Sommerpause", month_overview=True)
    html = preview(admin_client)
    regions = json.dumps([[mark_on(html, start), rect] for start, rect in REGIONS])
    assert in_page("""
        const page = part(...BODY, [0, 0, 400, 300]), parts = [page];
        for (const [mark, rect] of REGIONS) if (mark) parts.push(part(...mark, rect, page));
        preview(parts);
        const labels = [];
        for (const [, [left, top, width, height]] of REGIONS) {
          move(left + width / 2, top + height / 2); settle();
          labels.push(seen());
          click(left + width / 2, top + height / 2);
        }
        return [labels, sent.map(([data]) => data.pick)];
    """.replace("BODY", json.dumps(mark_on(html, "<body"))).replace("REGIONS", regions)) == [
        ["Club colour", "Font for headings", "Cards", "Cards", "Background"],
        ["accent", "heading", "cards", "cards", "background"]]


@needs_node
def test_the_editor_goes_to_the_field_and_lights_its_row():
    """Ruling 2126: scrolled to the centre, smoothly; focused without a second scroll; the row lit
    for two seconds."""
    assert in_page("""
        theEditor();
        message({ pick: "cards" });
        const field = fields.id_card_style;
        const now = [field.scrolls, field.focuses, lit(), pending()];
        wait();
        return [now, lit()];
    """) == [[[{"block": "center", "behavior": "smooth"}], [{"preventScroll": True}], ["id_card_style"], [2000]], []]


@needs_node
def test_in_a_group_of_cards_the_chosen_card_takes_the_focus():
    """Ruling 4961e: the group is scrolled to and its row lit as a select's, but the focus goes to its
    chosen card, so the arrow keys choose instead of scrolling the page."""
    assert in_page("""
        theEditor({ groups: ["id_card_style"] });
        message({ pick: "cards" });
        const field = fields.id_card_style;
        return [field.scrolls, field.focuses, field.chosen.focuses, lit()];
    """) == [[{"block": "center", "behavior": "smooth"}], [], [{"preventScroll": True}], ["id_card_style"]]


@needs_node
def test_a_click_on_a_groups_label_focuses_its_chosen_card():
    """Ruling 4961e: the admin prints a group's label (no ``for``) right before the group; a click on
    it focuses the chosen card, as a click on a select's label focuses the select. A click on
    anything else, or before a field that is no group, focuses nothing."""
    assert in_page("""
        theEditor({ groups: ["id_card_style"] });
        const click = (target) => window.fire("click", { target });
        click({ nextElementSibling: fields.id_card_style });
        click({ nextElementSibling: fields.id_header });
        click({ nextElementSibling: null });
        click({});
        return [fields.id_card_style.chosen.focuses.length, fields.id_card_style.focuses, fields.id_header.focuses, lit()];
    """) == [1, [], [], []]


@needs_node
def test_with_reduced_motion_the_scroll_is_instant():
    assert in_page("""
        theEditor(); reduced = true;
        message({ pick: "header" }, dark);
        return fields.id_header.scrolls;
    """) == [{"block": "center", "behavior": "auto"}]


@needs_node
def test_a_second_pick_moves_the_light():
    assert in_page("""
        theEditor();
        message({ pick: "cards" });
        message({ pick: "accent" });
        const now = lit();
        wait();
        return [now, lit()];
    """) == [["id_accent"], []]


@needs_node
def test_without_a_row_the_fields_parent_is_lit():
    assert in_page("""
        theEditor({ rows: false });
        message({ pick: "welcome" });
        return lit();
    """) == ["id_welcome_text"]


@needs_node
def test_the_editor_ignores_other_origins_windows_and_keys():
    """Ruling 2125: the origin, a preview frame (not the email's), a key of the map with its field."""
    assert in_page("""
        theEditor({ ids: ["id_header", "id_card_style"] });
        message({ pick: "header" }, light, "http://elsewhere.test");
        message({ pick: "header" }, email);
        message({ pick: "header" }, window);
        for (const key of ["nope", "constructor", "__proto__", "toString", "", null]) message({ pick: key });
        message("header"); message(null); message({});
        message({ pick: "accent" });  // in the map, but no field: a viewer's page
        const fieldsTouched = Object.values(fields).map(f => f.scrolls.length + f.focuses.length);
        return [fieldsTouched, lit(), pending()];
    """) == [[0, 0], [], []]


@needs_node
@pytest.mark.parametrize("ids, shown", [(None, True), ([], False), (["id_accent"], True)])
def test_the_hint_shows_when_a_field_is_there(ids, shown):
    """Ruling 2128: revealed by the script, so only when it runs, and only for an editor."""
    setup = "theEditor();" if ids is None else f"theEditor({{ ids: {json.dumps(ids)} }});"
    assert in_page(setup + " return !hint.hidden;") is shown
