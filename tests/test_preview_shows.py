"""Round 93: the preview shows what you change (Rulings 4801-4812; the builder check, 4821-4839,
binds over them, and the main session's 4840-4842 over both; built 4860a...)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from signups.models import Session
from tests.factories import make_session
from tests.test_cover_home import set_cover
from tests.test_previews_follow_the_form import in_chromium, needs_chromium

pytestmark = pytest.mark.django_db


# --- a large cover leaves room for a session (Rulings 4811, 4831) --------------------------------

COVER_AT = r"""
const found = {};
for (const [width, height] of data.sizes) {
  await page.setViewportSize({ width, height });
  await page.goto(base + "/");
  await page.evaluate(() => document.fonts.ready);
  found[width + "x" + height] = await page.evaluate(() => {
    const first = document.querySelector(".spotlight-card, .session-card");
    return { cover: document.querySelector(".cover-tall").getBoundingClientRect().height,
      first: first.getBoundingClientRect().top };
  });
}
return found;
"""


def a_cover_and_two_sessions(style):
    set_cover(cover_style=style, club_name="FC Sonnenberg", welcome_text="Willkommen!")
    if not Session.objects.exists():
        make_session(title="Waldtag", starts_at=timezone.now() + timedelta(days=3), spotlight=True)
        make_session(title="Basteln", starts_at=timezone.now() + timedelta(days=4))


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_large_cover_is_at_most_half_the_screen(live_server, admin_client):
    """Ruling 4831: 50 % of the screen's height, not 70 %, so at 1280 x 800 the first session's
    card starts in the first screen; phones in portrait and tall screens keep their height.
    Ruling 4861c: never less than the band's height and 3rem, so 368 px at 1280 x 690 with the
    spotlight's top still in view, and 301 px on a phone held sideways (195 before)."""
    a_cover_and_two_sessions("tall")
    sizes = [[1280, 800], [1280, 690], [1440, 900], [390, 844], [1920, 1080], [844, 390]]
    seen = in_chromium(live_server, admin_client, COVER_AT, sizes=sizes)
    assert round(seen["1280x800"]["cover"]) == 400 and seen["1280x800"]["first"] <= 720
    assert round(seen["1280x690"]["cover"]) == 368 and seen["1280x690"]["first"] <= 690 - 80
    assert round(seen["1440x900"]["cover"]) == 450 and seen["1440x900"]["first"] <= 900 - 80
    assert round(seen["390x844"]["cover"]) == 234  # 60vw wins
    assert round(seen["1920x1080"]["cover"]) == 540
    assert round(seen["844x390"]["cover"]) == 301  # 30vw and 3rem win over 50svh


FITS = r"""
const found = {};
for (const [width, height] of data.sizes) {
  await page.setViewportSize({ width, height });
  await page.goto(base + "/");
  await page.evaluate(() => document.fonts.ready);
  found[width + "x" + height] = await page.evaluate(() => {
    const cover = document.querySelector(".cover").getBoundingClientRect();
    const card = document.querySelector(".welcome").getBoundingClientRect();
    return [cover.height, Math.min(cover.bottom, card.top) - cover.top];
  });
}
return found;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_large_picture_is_never_smaller_than_the_band(live_server, admin_client):
    """Ruling 4861c: on a short screen 50svh made «Large picture» shorter than «Band across the
    page», and the welcome card covers 5rem of it against the band's 3rem. The two fits compared at
    four screens: the large picture's box and the part of it above the card are never the smaller."""
    sizes = [[1280, 800], [1280, 690], [844, 390], [667, 375]]
    fits = {}
    for style in ("wide", "tall"):
        a_cover_and_two_sessions(style)
        fits[style] = in_chromium(live_server, admin_client, FITS, sizes=sizes)
    for size in fits["wide"]:
        (band, band_seen), (large, large_seen) = fits["wide"][size], fits["tall"][size]
        assert large >= band and large_seen >= band_seen, (size, fits["wide"][size], fits["tall"][size])


# --- preview-shows.js without a page (Rulings 4801, 4802, 4804, 4821, 4822, 4824, 4828) -----------

import json  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, EN, staff_client  # noqa: E402
from theming.forms import AppearanceForm  # noqa: E402
from theming.models import LOOK, Appearance, EarlierLook  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/preview-shows.js"
TAG = '<script src="/static/theming/preview-shows.js" defer></script>'
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
# Ruling 4802's table with the builder's corrections (4824): the session page's submit button, not
# the steppers; "" where the page has no such part; round 87's pictures and round 88's headings,
# and round 95's own font, whose fields lead to the headings too (Ruling 4860f).
ROWS = [
    ["header pattern edge club_name logo logo_upload remove_logo logo_alone", ".site-header", ".site-header"],
    ["notice_text notice_until", ".notice-band", ".notice-band"],
    ["cover cover_upload remove_cover cover_style cover_tint cover_focus", ".cover", ""],
    ["welcome_text welcome_style", ".welcome", ""],
    ["heading_font heading_font_upload remove_heading_font heading_style", "h1", "h1"],
    ["corners card_style", ".spotlight-card,.session-card", "#signup"],
    ["accent buttons", ".spotlight .button", "#signup button[type=submit]"],
    ["second_colour", ".date-tile", ".date-tile"],
    ["layout", ".session-list", ""],
    ["month_overview", ".month-box", ""],
    # Ruling 4861a: the same selector on both pages, so a session without a picture never switches.
    ["session_tint", ".spotlight-picture,.session-thumb,.session-hero",
     ".spotlight-picture,.session-thumb,.session-hero"],
]
# The look's fields with no part: a background or a font changes the whole page (Ruling 4802).
NO_PART = {"background", "font", "text_size", "dark_mode", "motion"}

NODE = r"""
const m = require(process.argv[1]);
const p = (s) => new URLSearchParams(s);
const calls = JSON.parse(process.argv[2]);
console.log(JSON.stringify({ rows: m.ROWS, typed: m.TYPED,
  out: calls.map(([was, now]) => [m.changed(p(was), p(now)), m.ask(p(was), p(now)) ?? null]) }));
"""


def in_node(*calls):
    out = subprocess.run(["node", "-e", NODE, str(SCRIPT), json.dumps(calls)], capture_output=True, text=True,
                         check=True, timeout=30)
    return json.loads(out.stdout)


@needs_node
def test_the_map_is_the_table_of_the_builder_check():
    found = in_node()
    assert found["rows"] == ROWS
    assert found["typed"] == ["club_name", "welcome_text", "notice_text"]


def test_every_name_in_the_map_is_a_field_of_the_form_or_a_preview_parameter():
    names = [name for row in ROWS for name in row[0].split()]
    assert len(names) == len(set(names))
    fields = set(AppearanceForm.base_fields)
    assert {name for name in names if name not in fields} == {"logo", "cover"}  # the preview's own
    assert set(LOOK) - set(names) == NO_PART


@needs_node
def test_what_a_change_asks_of_a_preview():
    base = "mode=light&page=home&accent=%231f6f5c&second_colour=&buttons=filled&motion=none&club_name=FC"
    calls = [
        (base, base),  # the same address again: the place kept
        (base, base.replace("mode=light", "mode=dark")),  # the mode is no change
        (base, base.replace("page=home", "page=session")),  # the page switch: the top
        (base, base.replace("filled", "outlined")),  # one key: its part
        (base, base.replace("filled", "outlined").replace("1f6f5c", "a23b72")),  # two: the first by row
        (base, base.replace("second_colour=", "second_colour=%23e07a2e").replace("none", "rise")),
        (base, base.replace("filled", "bold").replace("1f6f5c", "a23b72").replace("none", "rise")),  # three: top
        (base, base.replace("none", "fade")),  # a key with no part: nothing
        (base, base.replace("FC", "FC+Sonnenberg")),  # the club's name: the header
        (base, base + "&logo=new"),  # a chosen logo counts as a key
        (base, base.replace("filled", "bold").replace("1f6f5c", "a23b72") + "&logo=new"),  # three with it
        ("page=home&x=1", "page=home"),  # a key left out counts too
    ]
    found = in_node(*calls)["out"]
    assert found == [
        [[], None],
        [[], None],
        [[], "top"],
        [["buttons"], "buttons"],
        [["accent", "buttons"], "accent"],
        [["second_colour", "motion"], "second_colour"],
        [["accent", "buttons", "motion"], "top"],
        [["motion"], None],
        [["club_name"], "club_name"],
        [["logo"], "logo"],
        [["accent", "buttons", "logo"], "top"],
        [["x"], None],
    ]


def test_the_script_is_small():
    # Ruling 4828: the built size (4,983 bytes) rounded up to the next 100, at most 5,000. The review
    # moved it by the bytes it added: 96 for one selector on both pages (4861a, at most 5,100), 106
    # for the rings inside a part as wide as the frame (4861b), 60 for the frame's own address (4861d).
    assert 0 < SCRIPT.stat().st_size <= 5262


def test_the_script_keeps_the_projects_style():
    """Ruling 4828: as pick.js; every string is a name, a selector, the reduced-motion query or
    holds no letter; nothing written as HTML, no message, no ``.onX =`` (Ruling 1326), and nothing
    that would move the editor (Ruling 4825)."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert text.startswith('"use strict";\n')
    assert "'" not in text and "`" not in text
    for word in ("innerHTML", "outerHTML", "insertAdjacentHTML", "postMessage", "scrollIntoView", "focus("):
        assert word not in text, word
    assert not re.search(r"\.on[a-z]+\s*=", text) and "addEventListener(" in text
    found = re.findall(r'"((?:[^"\\]|\\.)*)"', text)
    for literal in found:
        assert literal in ("use strict", "(prefers-reduced-motion: reduce)") \
            or re.fullmatch(r"[\w\[\]().:=#,* -]+", literal) or not re.search(r"[A-Za-z]", literal), literal
    assert "module.exports" in text


def test_it_reaches_only_the_two_page_previews():
    text = SCRIPT.read_text(encoding="utf-8")
    assert text.count("iframe[") == 1 and '"iframe[data-preview-mode]:not([data-fit-height])"' in text
    assert "contentWindow" in text and "w.scrollTo(" in text and "window.scrollTo" not in text


# --- the editor links it (Rulings 4801, 4827, 4828) ----------------------------------------------

def editor(client) -> str:
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_the_editor_links_it_right_after_pick_js_for_editors_only(client, admin_client):
    html = editor(admin_client)
    head = html[:html.index("</head>")]
    assert html.count(TAG) == head.count(TAG) == 1
    assert head.index("/theming/pick.js") < head.index(TAG) < head.index("/theming/compare.js")
    viewer = editor(staff_client(client, "view_appearance"))
    assert "preview-shows.js" not in viewer and "/theming/pick.js" in viewer


@pytest.mark.parametrize("url", ["/admin/", "/admin/signups/session/add/", "/admin/auth/user/", "/"])
def test_no_other_page_links_it(admin_client, url):
    response = admin_client.get(url, **EN)
    assert response.status_code == 200
    assert "preview-shows" not in response.content.decode()


def test_the_previews_do_not_link_it(admin_client):
    for path in ("/admin/theming/appearance/preview/", "/admin/theming/appearance/preview/email/"):
        response = admin_client.get(path, {"mode": "light"}, **EN)
        assert response.status_code == 200
        assert "preview-shows" not in response.content.decode() and "pick-shown" not in response.content.decode()


# --- following in Chromium (Rulings 4803-4807, 4821-4826, 4832, 4835, 4842) -----------------------

from tests.test_appearance_admin import set_appearance  # noqa: E402
from tests.test_earlier_looks import BASE as LOOK_BASE  # noqa: E402
from tests.test_point_at_the_preview import two_months  # noqa: E402
from theming.look_code import look_code  # noqa: E402

# Helpers in every body: the frames, their state, waits. A page frame «settled» has loaded a
# document other than the one marked old, with its fonts in, and the script has had its turn.
HELPERS = r"""
const PAGES = "iframe[data-preview-mode]:not([data-fit-height])";
const settled = () => page.waitForFunction((PAGES) => [...document.querySelectorAll(PAGES)].every((f) =>
  f.contentWindow.location.href != "about:blank" && !f.contentWindow.old && f.contentDocument.readyState == "complete"),
  PAGES, { timeout: 10000 }).then(() => page.evaluate(() => Promise.all([...document.querySelectorAll("iframe")]
  .map((f) => f.contentDocument.fonts.ready)))).then(() => page.waitForTimeout(250));
const old = () => page.evaluate(() => document.querySelectorAll("iframe").forEach((f) => (f.contentWindow.old = 1)));
const still = () => page.evaluate(() => [scrollY, document.querySelector(".appearance-previews").scrollTop]);
const scroll = (y) => page.evaluate((y) => document.querySelectorAll("iframe").forEach((f) =>
  f.contentWindow.scrollTo({ top: y, behavior: "instant" })), y);
// Per frame: the email preview or a page, its scroll, whether a part is wholly in view, the marks,
// and the mark against the part in view: [left, top, width, height] apart, in px.
const where = (sel) => page.evaluate((sel) => [...document.querySelectorAll("iframe[data-preview-mode]")].map((f) => {
  const w = f.contentWindow, d = f.contentDocument, high = w.innerHeight;
  const shown = [...d.querySelectorAll(sel)].map((p) => p.getBoundingClientRect()).find((r) => r.top >= 0 && r.bottom <= high);
  const mark = d.getElementById("pick-shown")?.getBoundingClientRect();
  return { email: f.hasAttribute("data-fit-height"), y: Math.round(w.scrollY), shown: !!shown,
    marks: d.querySelectorAll("#pick-shown").length,
    fit: mark && shown ? [mark.left - shown.left, mark.top - shown.top, mark.width - shown.width,
      mark.height - shown.height].map(Math.round) : null };
}), sel);
const inView = (sel) => page.waitForFunction(([PAGES, sel]) => [...document.querySelectorAll(PAGES)].every((f) =>
  [...f.contentDocument.querySelectorAll(sel)].some((p) => {
    const r = p.getBoundingClientRect();
    return r.top >= 0 && r.bottom <= f.contentWindow.innerHeight;
  })), [PAGES, sel], { timeout: 5000 }).catch(() => null).then(() => page.waitForTimeout(700));
const focus = (sel) => page.evaluate((sel) => document.querySelector(sel).focus({ preventScroll: true }), sel);
// A change as the organiser makes it, without moving the editor: the value, then the event.
const change = (sel, value, type = "change") => page.evaluate(([sel, value, type]) => {
  // A group of cards (round 94, Ruling 4932): its radio of that value, chosen as by hand.
  const own = document.querySelector(sel), field = own.querySelector(`input[value="${value}"]`) || own;
  if (field.type == "radio") field.checked = true;
  else field.value = value;
  field.dispatchEvent(new Event(type, { bubbles: true }));
}, [sel, value, type]);
await page.setViewportSize({ width: data.size[0], height: data.size[1] });
await page.goto(base + data.change);
await settled();
"""


def follow(live_server, client, body, size=(1280, 800), **data):
    return in_chromium(live_server, client, HELPERS + body, size=list(size), change=CHANGE_URL, **data)


def a_long_home_page(**fields):
    """A club with a notice, a welcome text and sessions, so the spotlight's button is below the
    preview's first screen."""
    set_appearance(**{**LOOK_BASE, "club_name": "FC Sonnenberg", "notice_text": "Am 24. Dezember geschlossen.",
                      "welcome_text": "Willkommen beim FC Sonnenberg! " * 6, **fields})
    two_months()


FOCUS = r"""
const seen = { before: await still(), start: await where(".spotlight .button") };
await focus("#id_buttons");
await inView(".spotlight .button");
seen.buttons = await where(".spotlight .button");
await page.waitForTimeout(1500);
seen.gone = await where(".spotlight .button");
await scroll(0);
await focus(".field-accent input[type=color]");
await inView(".spotlight .button");
seen.picker = await where(".spotlight .button");
await focus("#id_card_style");
await focus("#id_second_colour");
await page.waitForTimeout(700);
seen.twice = await where(".date-tile");
seen.after = await still();
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("size", [(1280, 800), (1440, 900)])
def test_focus_brings_the_part_into_both_page_previews_and_marks_it(live_server, admin_client, size):
    """Rulings 4803, 4825, 4826, 4842: the field «Buttons» and the colour picker bring the
    spotlight's button into view and ring it, in both page previews, for 2 s; the email preview,
    the editor page and the preview column do not move."""
    a_long_home_page()
    seen = follow(live_server, admin_client, FOCUS, size=size)
    pages = [frame for frame in seen["start"] if not frame["email"]]
    assert len(pages) == 2 and not any(frame["shown"] for frame in pages)  # below the first screen
    for step in ("buttons", "picker"):
        light, dark, email = seen[step]
        for frame in (light, dark):
            assert frame["shown"] and frame["y"] > 0 and frame["marks"] == 1, (step, frame)
            assert frame["fit"] == [0, 0, 0, 0], (step, frame)  # the mark at the part's own box
        assert email == {"email": True, "y": 0, "shown": False, "marks": 0, "fit": None}
    assert [frame["marks"] for frame in seen["gone"]] == [0, 0, 0]  # removed after 2 s
    # Two marks in a row: one element, on the last part.
    assert [frame["marks"] for frame in seen["twice"]] == [1, 1, 0]
    assert all(frame["shown"] for frame in seen["twice"][:2])
    assert seen["after"] == seen["before"]


CHANGES = r"""
const seen = { before: await still(), first: await page.evaluate(() => [...document.querySelectorAll("iframe")]
  .map((f) => [...new URL(f.getAttribute("src"), location.href).searchParams.keys()].sort())) };
// A change with no difference: the script writes the address (Ruling 4821's parity).
await old();
await change("#id_motion", "none");
await settled();
seen.parity = await page.evaluate(() => [...document.querySelectorAll("iframe")]
  .map((f) => [...new URL(f.src).searchParams.keys()].sort()));
// One key with a part: shown and marked after the reload.
await old();
await change("#id_buttons", "outlined");
await settled();
await inView(".spotlight .button");
seen.buttons = await where(".spotlight .button");
await old();
await change("#id_second_colour", "#e07a2e", "input");
await settled();
await inView(".date-tile");
seen.second = await where(".date-tile");
// No part: the place kept, also through «Show the saved look» and the same address again.
await scroll(600);
seen.at = await where("h1");
await old();
await change("#id_motion", "fade");
await settled();
seen.motion = await where("h1");
await old();
await page.evaluate(() => document.querySelector(".appearance-compare").click());
await settled();
seen.saved = await where("h1");
await old();
await page.evaluate(() => document.querySelector(".appearance-compare").click());
await settled();
seen.back = await where("h1");
await old();
await page.evaluate(() => document.querySelectorAll("iframe").forEach((f) => (f.src = f.src)));
await settled();
seen.same = await where("h1");
// Typing the club name: its header shown, at the top, and never marked.
await old();
await change("#id_club_name", "FC Sonnenberg Nord", "input");
await settled();
seen.name = await where(".site-header");
// A whole look: a ready-made style, a pasted code: the top.
await scroll(777);
await old();
await page.evaluate(() => document.querySelector("#appearance-presets [data-accent='#a23b72']").click());  // Berry
await settled();
seen.style = await where("h1");
await scroll(777);
await old();
await change("#id_apply_code", data.code, "input");
await settled();
seen.code = await where("h1");
seen.after = await still();
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_change_shows_its_part_keeps_the_place_or_goes_to_the_top(live_server, admin_client):
    """Rulings 4804, 4821, 4822, 4835: after the reload a change shows its part (marked, but not
    for typed text), a change with no part and a reload not from the address keep the place, and a
    whole new look starts at the top; the editor and the column do not move."""
    a_long_home_page()
    other = {**LOOK_BASE, "accent": "#a23b72", "font": "rounded", "header": "colour", "corners": "round"}
    seen = follow(live_server, admin_client, CHANGES, code=look_code(other))
    # The server's first address and the script's carry the same keys in the page previews (the
    # email preview's first has no mode; the script never reads it).
    assert seen["parity"][:2] == seen["first"][:2] and len(seen["first"][0]) == 28
    for step in ("buttons", "second"):
        light, dark, email = seen[step]
        assert light["shown"] and dark["shown"] and light["y"] > 0, step
        assert light["fit"] == dark["fit"] == [0, 0, 0, 0], step  # the mark where the part is after the scroll
        assert (light["marks"], dark["marks"], email["marks"], email["y"]) == (1, 1, 0, 0), step
    assert [frame["y"] for frame in seen["at"]] == [600, 600, 0]
    for step in ("motion", "saved", "back", "same"):
        assert [frame["y"] for frame in seen[step]] == [600, 600, 0], step
        assert [frame["marks"] for frame in seen[step]] == [0, 0, 0], step
    assert [(frame["y"], frame["shown"], frame["marks"]) for frame in seen["name"][:2]] == [(0, True, 0)] * 2
    for step in ("style", "code"):
        assert [frame["y"] for frame in seen[step]] == [0, 0, 0], step
    assert seen["after"] == seen["before"]


SWITCH = r"""
const on = (name) => page.waitForFunction(([PAGES, name]) => [...document.querySelectorAll(PAGES)].every((f) =>
  new URL(f.contentWindow.location.href).searchParams.get("page") == name && !f.contentWindow.old
  && f.contentDocument.readyState == "complete"), [PAGES, name], { timeout: 10000 });
const pressed = () => page.evaluate(() => document.querySelector("#appearance-page-switch [aria-pressed=true]").dataset.page);
await page.evaluate(() => {
  window.clicks = 0;
  document.querySelectorAll("#appearance-page-switch button").forEach((b) => b.addEventListener("click", () => window.clicks++));
});
const seen = { before: await still() };
if (data.start == "session") {
  await old();
  await page.evaluate(() => document.querySelector("#appearance-page-switch [data-page=session]").click());
  await on("session");
  await settled();
  seen.start = await pressed();
  await page.evaluate(() => (window.clicks = 0));
}
await old();
await change(data.field, data.value);
await on(data.page);
await settled();
await inView(data.part);
seen.clicks = await page.evaluate(() => window.clicks);
seen.pressed = await pressed();
seen.part = await where(data.part);
seen.after = await still();
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_cover_chosen_on_the_session_page_presses_home_once_and_shows_it(live_server, admin_client):
    """Rulings 4805, 4832: the session page has no cover, the home page does, so the page switch's
    other button is pressed once, as the organiser would, and both previews show the cover."""
    a_long_home_page()
    set_cover(cover_style="wide")
    seen = follow(live_server, admin_client, SWITCH, start="session", field="#id_cover_style", value="tall",
                  page="home", part=".cover")
    assert seen["start"] == "session"
    assert (seen["clicks"], seen["pressed"]) == (1, "home")
    assert [(frame["shown"], frame["marks"]) for frame in seen["part"]] == [(True, 1), (True, 1), (False, 0)]
    assert [frame["fit"] for frame in seen["part"][:2]] == [[0, 0, 0, 0]] * 2
    assert seen["after"] == seen["before"]


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_without_a_spotlight_the_buttons_are_shown_on_the_session_page(live_server, admin_client):
    """Ruling 4832: with no session coming the home page has no spotlight and so no button; the
    sample session page has its sign-up button, so the switch is pressed once for it."""
    set_appearance(**LOOK_BASE, club_name="FC Sonnenberg")
    seen = follow(live_server, admin_client, SWITCH, field="#id_buttons", value="bold", page="session",
                  part="#signup button[type=submit]")
    assert (seen["clicks"], seen["pressed"]) == (1, "session")
    assert [(frame["shown"], frame["marks"]) for frame in seen["part"]] == [(True, 1), (True, 1), (False, 0)]
    assert [frame["fit"] for frame in seen["part"][:2]] == [[0, 0, 0, 0]] * 2
    assert seen["after"] == seen["before"]


MOTION = r"""
await page.emulateMedia({ reducedMotion: data.motion, forcedColors: data.forced });
// Read in the same turn as the focus: a smooth scroll has not started yet, an instant one is done.
const at = await page.evaluate(() => {
  document.getElementById("id_buttons").focus({ preventScroll: true });
  return [...document.querySelectorAll("iframe[data-preview-mode]:not([data-fit-height])")].map((f) => f.contentWindow.scrollY);
});
await page.waitForTimeout(100);
const mark = await page.evaluate(() => [...document.querySelectorAll("iframe[data-preview-mode]:not([data-fit-height])")].map((f) => {
  const d = f.contentDocument, style = getComputedStyle(d.getElementById("pick-shown"));
  const probe = d.body.appendChild(d.createElement("i"));
  probe.style.color = "Highlight";
  const highlight = getComputedStyle(probe).color;
  probe.remove();
  return { animation: style.animationName, outline: style.outlineStyle, same: style.outlineColor == highlight,
    shadow: style.boxShadow != "none", events: style.pointerEvents, z: style.zIndex,
    hidden: d.getElementById("pick-shown").getAttribute("aria-hidden") };
}));
return { at, mark };
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("motion,forced", [("no-preference", "none"), ("reduce", "none"), ("no-preference", "active")])
def test_reduced_motion_scrolls_at_once_with_no_fade_and_forced_colours_draw_a_line(live_server, admin_client,
                                                                                     motion, forced):
    """Rulings 4806, 4807, 4826: smooth unless the editor asks for reduced motion, then instant and
    no fade; in forced colours a solid line in Highlight instead of the rings."""
    a_long_home_page()
    seen = follow(live_server, admin_client, MOTION, motion=motion, forced=forced)
    if motion == "reduce":
        assert all(y > 0 for y in seen["at"])
    else:
        assert seen["at"] == [0, 0]
    for mark in seen["mark"]:
        assert (mark["events"], mark["z"], mark["hidden"]) == ("none", "8", "true")
        assert mark["animation"] == ("none" if motion == "reduce" else "pick-shown")
        if forced == "active":
            assert (mark["outline"], mark["same"], mark["shadow"]) == ("solid", True, False)
        else:
            assert (mark["outline"], mark["shadow"]) == ("none", True)


CLICK = r"""
const seen = { before: await still() };
await page.evaluate(() => document.querySelector("iframe[data-preview-mode=light]").contentWindow.scrollTo({ top: 400, behavior: "instant" }));
const light = await page.$("iframe[data-preview-mode=light]");
const frame = await light.contentFrame();
const box = await frame.evaluate(() => {
  const r = document.querySelector(".spotlight-card").getBoundingClientRect();
  return [r.left + r.width / 2, r.top + 8];
});
const own = await light.boundingBox();
seen.top = await frame.evaluate(() => scrollY);
await page.mouse.click(own.x + box[0], own.y + box[1]);
await page.waitForFunction(() => document.activeElement?.name == "card_style", null, { timeout: 5000 }).catch(() => null);
await page.waitForTimeout(900);
seen.focused = await page.evaluate(() => [document.activeElement.name, document.activeElement.checked]);
seen.part = await where(".spotlight-card");
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_click_in_a_preview_marks_the_part_where_it_is(live_server, admin_client):
    """Ruling 4825: a click on a part goes to its field (round 65); the clicked preview already
    shows the part, so it is only marked there; the other page preview brings it into view."""
    a_long_home_page()
    seen = follow(live_server, admin_client, CLICK)
    assert seen["focused"] == ["card_style", True]  # the chosen card of «Cards» (Ruling 4961e)
    light, dark, email = seen["part"]
    assert (light["y"], light["shown"], light["marks"]) == (seen["top"], True, 1)
    assert dark["shown"] and dark["marks"] == 1 and dark["y"] > 0
    assert (email["y"], email["marks"]) == (0, 0)


# --- the review (Rulings 4861a-4861g) ------------------------------------------------------------

KEEP = r"""
const pressed = () => page.evaluate(() => document.querySelector("#appearance-page-switch [aria-pressed=true]").dataset.page);
await page.evaluate(() => {
  window.clicks = 0;
  document.querySelectorAll("#appearance-page-switch button").forEach((b) => b.addEventListener("click", () => window.clicks++));
});
const seen = { before: await still() };
for (const [field, value, type] of data.changes) {
  await scroll(600);
  await old();
  await change(field, value, type);
  await settled();
  await page.waitForTimeout(600);  // a switch would have been pressed by now
  seen[field] = { clicks: await page.evaluate(() => window.clicks), pressed: await pressed(), part: await where("h1") };
}
seen.after = await still();
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_part_neither_page_has_keeps_the_place_and_never_switches(live_server, admin_client):
    """Ruling 4861a: a row whose selector is the same on both pages never switches. A cleared
    notice is on neither page, nor is a session picture when no session has one: the place is
    kept (4805), and the page switch is not pressed."""
    a_long_home_page()
    changes = [["#id_notice_text", "", "input"], ["#id_session_tint", "duo", "change"]]
    seen = follow(live_server, admin_client, KEEP, changes=changes)
    for field, _value, _type in changes:
        step = seen[field]
        assert (step["clicks"], step["pressed"]) == (0, "home"), field
        assert [(frame["y"], frame["marks"]) for frame in step["part"]] == [(600, 0), (600, 0), (0, 0)], field
    assert seen["after"] == seen["before"]


WIDE = r"""
await page.emulateMedia({ forcedColors: data.forced });
const seen = { before: await still() };
for (const [field, part] of data.parts) {
  await focus(field);
  await inView(part);
  const marks = await page.evaluate(() => [...document.querySelectorAll("iframe[data-preview-mode]:not([data-fit-height])")]
    .map((f) => {
      const d = f.contentDocument, mark = d.getElementById("pick-shown"), style = getComputedStyle(mark);
      return { wide: mark.classList.contains("wide"), inset: /inset/.test(style.boxShadow), shadow: style.boxShadow != "none",
        outline: style.outlineStyle, offset: style.outlineOffset,
        spill: d.documentElement.scrollWidth - d.documentElement.clientWidth };
    }));
  seen[field] = { marks, at: await where(part) };
}
seen.after = await still();
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("forced", ["none", "active"])
def test_a_part_as_wide_as_its_frame_is_ringed_inside(live_server, admin_client, forced):
    """Ruling 4861b: the header, the notice band and the band cover reach both side edges of the
    frame, which would cut an outer ring to a line that reads as a border. The script marks them
    and the rings are drawn inside; in forced colours the line moves in by 3 px. A smaller part,
    the spotlight's button, keeps the outer ring."""
    a_long_home_page()
    set_cover(cover_style="wide")
    parts = [["#id_header", ".site-header"], ["#id_notice_text", ".notice-band"], ["#id_cover_style", ".cover"],
             ["#id_buttons", ".spotlight .button"]]
    seen = follow(live_server, admin_client, WIDE, forced=forced, parts=parts)
    for field, _part in parts:
        wide = field != "#id_buttons"
        for mark in seen[field]["marks"]:
            assert mark["wide"] == wide and mark["spill"] == 0, (field, mark)
            if forced == "active":
                assert (mark["outline"], mark["shadow"]) == ("solid", False), (field, mark)
                assert mark["offset"] == ("-3px" if wide else "0px"), (field, mark)
            else:
                assert (mark["outline"], mark["shadow"], mark["inset"]) == ("none", True, wide), (field, mark)
        assert [frame["fit"] for frame in seen[field]["at"][:2]] == [[0, 0, 0, 0]] * 2, field
    assert seen["after"] == seen["before"]


COMPARING = r"""
const pressed = () => page.evaluate(() => document.querySelector(".appearance-compare").getAttribute("aria-pressed"));
const compare = async () => {
  await old();
  await page.evaluate(() => document.querySelector(".appearance-compare").click());
  await settled();
};
const seen = { before: await still() };
await old();
await change("#id_motion", "rise");
await settled();
// While the saved look shows, a change with no part keeps the place, and one with a part shows it.
for (const [field, value, part] of [["#id_motion", "fade", "h1"], ["#id_buttons", "outlined", ".spotlight .button"]]) {
  await scroll(600);
  await compare();
  seen[field + " saved"] = [await pressed(), await where(part)];
  await old();
  await change(field, value);
  await settled();
  await inView(part);
  seen[field] = [await pressed(), await where(part)];
}
// The page switch while comparing shows the saved session page; a change then shows its part there.
await compare();
await old();
await page.evaluate(() => document.querySelector("#appearance-page-switch [data-page=session]").click());
await settled();
seen.switched = [await pressed(), await where("h1")];
await old();
await change("#id_buttons", "bold");
await settled();
await inView("#signup button[type=submit]");
seen.session = [await pressed(), await where("#signup button[type=submit]")];
seen.after = await still();
return seen;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_change_while_comparing_is_read_against_the_form_not_the_saved_look(live_server, admin_client):
    """Ruling 4861d: «Show the saved look» loads the saved document in place (not from the
    address), so the change after it is read against the frame's own address, the form's look,
    and not against the saved document's: a motion keeps the place, the buttons show the button.
    Decided in 4862a: also after the page switch while comparing (the saved session page)."""
    a_long_home_page()
    seen = follow(live_server, admin_client, COMPARING)
    for field in ("#id_motion", "#id_buttons"):
        state, frames = seen[field + " saved"]
        assert state == "true" and [frame["y"] for frame in frames] == [600, 600, 0], field
    state, frames = seen["#id_motion"]
    assert state == "false" and [(frame["y"], frame["marks"]) for frame in frames] == [(600, 0), (600, 0), (0, 0)]
    state, frames = seen["#id_buttons"]
    assert state == "false" and [(frame["shown"], frame["marks"]) for frame in frames] == [(True, 1), (True, 1), (False, 0)]
    assert [frame["fit"] for frame in frames[:2]] == [[0, 0, 0, 0]] * 2
    state, frames = seen["switched"]
    assert state == "true" and [frame["y"] for frame in frames] == [0, 0, 0]
    state, frames = seen["session"]
    assert state == "false" and [(frame["shown"], frame["marks"]) for frame in frames] == [(True, 1), (True, 1), (False, 0)]
    assert seen["after"] == seen["before"]


LINES = r"""
await page.context().addCookies([{ name: "django_language", value: "de", url: base }]);
await page.setViewportSize({ width: 390, height: 844 });
await page.goto(base + data.change);
await page.evaluate(() => document.fonts.ready);
// The lines of each «Recently used» label's words (the date after them is a line of its own).
return await page.evaluate(() => [...document.querySelectorAll(".appearance-preset-label")].filter((label) =>
  label.querySelector("small")).map((label) => {
  const words = document.createRange();
  words.selectNodeContents(label.firstChild);
  return [label.firstChild.textContent.trim(), new Set([...words.getClientRects()].map((r) => Math.round(r.top))).size];
}));
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_every_german_label_keeps_to_two_lines_at_390_px(live_server, admin_client):
    """Ruling 4861f: the review's labels, measured in German at 390 px. A preset's name, three
    settings and «und N weitere» ran to three lines; with two settings the label keeps to two. A
    label of three settings and the rest still took three (Ruling 4862b), so every label names two
    (Ruling 4863, built in round 94's 4961f): with a style's name, without, and with a feel, two
    lines; only the two longest German settings take three."""
    saved = {**LOOK_BASE, "accent": "#b4462b", "second_colour": "#2f5d8a", "background": "paper",
             "heading_font": "classic", "card_style": "bold", "header": "colour", "pattern": "dots",
             "layout": "cards", "edge": "wave"}
    set_appearance(**saved)
    now = timezone.now()
    for hours, look in enumerate([
        {**LOOK_BASE, "pattern": "confetti"},  # Forest and four of what styles leave alone
        {**LOOK_BASE, "accent": "#a23b72", "background": "tinted", "font": "rounded", "corners": "round",
         "header": "colour"},  # Berry
        {**saved, "header": "light", "background": "plain", "heading_font": "same", "pattern": "none"},
        {**saved, "header": "light", "font": "classic", "corners": "round", "motion": "rise"},
        # The longest words of 4862b, and a feel (round 94).
        {**saved, "header": "second", "background": "glow", "font": "legible", "corners": "round", "motion": "rise"},
        {**saved, "corners": "round", "card_style": "bold", "buttons": "bold", "edge": "wave", "pattern": "confetti",
         "background": "glow"},
    ]):
        EarlierLook.objects.create(**look, used_until=now - timedelta(hours=hours))
    found = in_chromium(live_server, admin_client, LINES, change=CHANGE_URL)
    assert found == [
        ["Wald · Karten sanft · Konfettimuster · und 2 weitere Einstellungen", 2],
        ["Beere · Karten sanft · Kein Muster · und 2 weitere Einstellungen", 2],
        # Three settings and the rest took three lines at 390 px (Ruling 4862b); two settings, two.
        ["Kopfzeile hell · Hintergrund schlicht · und 2 weitere Einstellungen", 2],
        ["Kopfzeile hell · Schrift: Klassisch · und 2 weitere Einstellungen", 2],
        # The two longest German settings still take three (Ruling 4962f): two settings is 4863's rule.
        ["Kopfzeile in zweiter Farbe · Hintergrund mit sanftem Leuchten · und 3 weitere Einstellungen", 3],
        ["Hintergrund mit sanftem Leuchten · Wirkung: Verspielt", 2],
    ]
