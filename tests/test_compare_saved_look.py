"""Round 68: compare with the saved look (Rulings 2401-2410; the builder check, 2421-2426, binds)."""
import re
from html import unescape
from pathlib import Path

import pytest
from django.core.cache import cache

from tests.test_appearance_admin import CHANGE_URL, EN, staff_client
from tests.test_editor_sections import find, outline

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/change_form.html"
WORDS = "Show the saved look"
SAID = "The previews show the saved look. Press again to see your changes."
BUTTON = re.compile(r'<button type="button" class="appearance-compare" aria-pressed="false" hidden>([^<]*)</button>')
LINE = re.compile(r'<p class="appearance-compare-said" hidden>([^<]*)</p>')


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


def editor(client) -> str:
    from theming.models import Appearance
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def viewer(client) -> str:
    return editor(staff_client(client, "view_appearance"))


# --- the button and the line (Rulings 2401, 2402, 2405, 2406, 2410, 2424; plan task 1) ------------

@pytest.mark.django_db
def test_an_editor_gets_the_button_and_the_line_hidden_with_their_words(admin_client):
    html = editor(admin_client)
    [button] = BUTTON.findall(html)
    [line] = LINE.findall(html)
    assert unescape(button) == WORDS and unescape(line) == SAID
    assert html.count("appearance-compare-said") == 4  # the line and its three rules (Ruling 2463)
    # Not a live region: the pressed state is what a screen reader says (Ruling 2405).
    assert not re.search(r'<p class="appearance-compare-said"[^>]*(aria-live|role=)', html)


@pytest.mark.django_db
def test_a_viewer_gets_neither(client):
    html = viewer(client)
    assert "appearance-compare" not in html.split("</style>")[-1]  # no element, only the rules
    assert WORDS not in html and SAID not in html
    assert "appearance-preview-tools" not in html.split("</style>")[-1]


@pytest.mark.django_db
def test_the_order_switch_button_line_note_row(admin_client):
    html = editor(admin_client)
    heading = html.index('<h2 id="appearance-previews-heading">')
    hint = html.index('<p class="appearance-pick-hint"')
    switch = html.index('id="appearance-page-switch"')
    button = BUTTON.search(html).start()
    line = LINE.search(html).start()
    note = html.index('<div class="appearance-dark-note"')
    row = html.index('<div class="appearance-preview-row">')
    assert heading < hint < switch < button < line < note < row
    # Round 65: the hint stays straight under the heading (test_point_at_the_preview.py).
    assert re.search(r'<h2 id="appearance-previews-heading">Preview</h2>\s*<p class="appearance-pick-hint" hidden>',
                     html)


@pytest.mark.django_db
def test_the_button_is_beside_the_switch_not_in_it(admin_client):
    """Ruling 2424: the switch's div keeps exactly its two buttons, and no new element carries
    its class. The button and the switch share a row of their own (Ruling 2450b)."""
    html = editor(admin_client)
    group = re.search(r'<div class="appearance-page-switch"[^>]*>(.*?)</div>', html, re.S).group(1)
    assert len(re.findall(r"<button[^>]*>", group)) == 2 and "appearance-compare" not in group
    assert html.count('class="appearance-page-switch"') == 1
    elements = outline(html)
    [(_s, switch, switch_at)] = find(elements, lambda node: node[1] == "appearance-page-switch")
    [(_b, button, button_at)] = find(elements, lambda node: "appearance-compare" in node[2])
    [(_t, tools, tools_at)] = find(elements, lambda node: "appearance-preview-tools" in node[2])
    assert tools[0] == "div" and switch_at[-1] == tools and button_at[-1] == tools
    assert switch not in button_at
    [(_l, _line, line_at)] = find(elements, lambda node: "appearance-compare-said" in node[2])
    [(_p, previews, _at)] = find(elements, lambda node: "appearance-previews" in node[2])
    assert previews in tools_at and previews in line_at and tools not in line_at
    assert len(find(elements, lambda node: node[0] == "iframe")) == 3


@pytest.mark.django_db
def test_the_button_posts_nothing(admin_client):
    """Ruling 2406: a plain button, with no name and no value, outside every field."""
    html = editor(admin_client)
    opening = re.search(r'<button[^>]*class="appearance-compare"[^>]*>', html).group(0)
    assert 'type="button"' in opening and " name=" not in opening and " value=" not in opening
    assert " form=" not in opening and " id=" not in opening


def test_the_button_looks_like_the_switchs_buttons_and_hides():
    """Ruling 2424: its class joins the switch buttons' rules, the pressed look and the focus
    ring included; every new element shown with display has its [hidden] rule."""
    template = TEMPLATE.read_text(encoding="utf-8")
    assert ".appearance-page-switch button,.appearance-compare{padding:.4rem .8rem;" in template
    assert ('.appearance-page-switch button[aria-pressed="true"],.appearance-compare[aria-pressed="true"]'
            "{border-width:3px;") in template
    assert (".appearance-page-switch button:focus-visible,.appearance-compare:focus-visible"
            "{outline:2px solid var(--body-fg);outline-offset:2px}") in template
    assert ".appearance-compare[hidden],.appearance-compare-said[hidden]{display:none}" in template
    assert ".appearance-preview-tools{display:flex;" in template
    # The switch keeps its own rules (Ruling 2424: no new element carries its class).
    assert ".appearance-page-switch{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin:0 0 1rem}" \
        in template
    assert ".appearance-page-switch[hidden]{display:none}" in template


def test_the_dark_mode_note_hides_while_comparing():
    """Ruling 2463: while the line shows, the previews show the saved look, whose dark mode the
    note (which follows the form) may contradict."""
    template = TEMPLATE.read_text(encoding="utf-8")
    assert ".appearance-compare-said:not([hidden])+.appearance-dark-note{display:none}" in template


@pytest.mark.django_db
def test_the_note_is_the_lines_next_sibling(admin_client):
    """Ruling 2463: the rule's «+» holds in the rendered page: the next element after the line is
    the note, under the same parent."""
    elements = outline(editor(admin_client))
    [(at, _line, line_up)] = find(elements, lambda node: "appearance-compare-said" in node[2])
    (after, after_up) = elements[at + 1]
    assert "appearance-dark-note" in after[2] and after_up == line_up


def test_each_new_sentence_has_a_translator_comment():
    template = TEMPLATE.read_text(encoding="utf-8")
    for words in (WORDS, SAID):
        at = template.index('{% translate "' + words + '" %}')
        # The comment ends the line before the one with the words (how makemessages reads it).
        assert re.search(r"\{# Translators: [^#]+ #\}$", template[:at].splitlines()[-2]), words


# --- the script's tag (Rulings 2407, 2424; plan task 2) -------------------------------------------

TAG = '<script src="/static/theming/compare.js" defer></script>'


@pytest.mark.django_db
def test_the_tag_follows_the_other_editor_scripts_for_an_editor(admin_client):
    html = editor(admin_client)
    head = html[:html.index("</head>")]
    assert html.count(TAG) == head.count(TAG) == 1
    assert head.index("/theming/appearance-admin.js") < head.index("/theming/look-code.js") \
        < head.index("/theming/look-mix.js") < head.index("/theming/pick.js") < head.index(TAG)
    # Three tests pick the first tag that names appearance-admin.js (Ruling 878).
    tags = re.findall(r"<script[^>]*>", html)
    first = next(tag for tag in tags if "appearance-admin.js" in tag)
    assert "data-picker-label" in first and tags.index(first) < tags.index(TAG.removesuffix("</script>"))


@pytest.mark.django_db
def test_a_viewer_gets_no_script(client):
    assert "compare.js" not in viewer(client)


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/admin/", "/admin/signups/session/add/", "/admin/auth/user/"])
def test_no_other_admin_page_links_it(admin_client, url):
    response = admin_client.get(url, **EN)
    assert response.status_code == 200
    assert "compare.js" not in response.content.decode()


# --- the script, read (Rulings 2403, 2404, 2407, 2421, 2426; plan task 3) --------------------------

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

SCRIPT = ROOT / "theming/static/theming/compare.js"
PINNED = ["appearance-admin.js", "look-mix.js", "look-code.js", "pick.js"]
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")


def test_the_script_is_small():
    assert 0 < SCRIPT.stat().st_size <= 1800  # Ruling 2466 (1500 by Ruling 2407 before)


def test_the_script_holds_no_words_of_its_own():
    """Ruling 2405: the words are in the template. Every string is a name or a selector, or holds
    no letter; no single-quoted or template strings, and nothing written into the page."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert text.startswith('"use strict";\n')
    assert "'" not in text and "`" not in text
    for writer in ("innerHTML", "outerHTML", "insertAdjacentHTML", "textContent", "innerText", ".append("):
        assert writer not in text, writer
    found = re.findall(r'"((?:[^"\\]|\\.)*)"', text)
    assert found
    for literal in found:
        assert literal == "use strict" or name_or_selector(literal) or not re.search(r"[A-Za-z]", literal), literal


def name_or_selector(literal):
    """A name («fitHeight», «aria-pressed»), a query's «?mode=» or «&page=», or a selector whose
    every part starts with #, . or [."""
    parts = literal.split(" ")
    if len(parts) == 1:
        return re.fullmatch(r"[\w\[\]().:=#,-]+|[?&][a-z]+=", literal)
    return all(re.fullmatch(r"[#.\[][\w\[\]().:=#,-]*", part) for part in parts)


def test_the_word_check_tells_selectors_from_words():
    assert name_or_selector("#appearance-page-switch [aria-pressed=true]")
    assert name_or_selector(".errornote,#id_remove_cover:checked") and name_or_selector("src")
    assert name_or_selector("?mode=") and name_or_selector("&page=")
    assert not name_or_selector("Show the saved look") and not name_or_selector("Press again")
    assert not name_or_selector("Again?") and not name_or_selector("&Changes")


def test_the_script_watches_the_frames_src_and_never_submits():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "new MutationObserver(" in text and 'attributeFilter: ["src"]' in text and "subtree: true" in text
    assert text.count(".observe(") == 1  # one observer, on the previews' row (Ruling 2421)
    # Ruling 2461: it loads in place and never writes src, so it has no writes of its own to tell
    # apart (no Map); an echo is told by the value src had before (attributeOldValue).
    assert "contentWindow.location.replace(" in text and "attributeOldValue: true" in text
    assert "new Map(" not in text and not re.search(r"\.src\s*=[^=]", text)
    assert '"aria-pressed"' in text
    assert "submit" not in text and "requestSubmit" not in text and ".click()" not in text
    assert "srcdoc" not in text and "reload" not in text
    assert "dispatchEvent" not in text  # it tells the other scripts nothing


def test_the_saved_address_keeps_only_mode_and_page():
    """Ruling 2403: the base address and its mode; the page only for the two page previews, not
    for the email's (data-fit-height, Ruling 2421). Both are words of the page (Ruling 2450f)."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert ('f.dataset.previewUrl + "?mode=" + f.dataset.previewMode + ("fitHeight" in f.dataset ? "" : '
            '"&page=" + page)') in text
    assert text.count("?mode=") == 1 and text.count("&page=") == 1 and "searchParams.set" not in text
    assert '"#appearance-page-switch [aria-pressed=true]"' in text  # Ruling 2426


def test_the_script_reaches_out_to_nothing():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "http://" not in text and "https://" not in text and "fetch(" not in text
    assert "XMLHttpRequest" not in text and "localStorage" not in text and "sessionStorage" not in text


# --- the script, run on a stand-in editor (Rulings 2402-2404, 2421, 2422, 2426, 2461) --------------

# The editor: the button, the line, the page switch and the previews' row with its three frames.
# Setting a frame's src records a mutation, with its old value when asked, delivered to the
# observer as a microtask, as a browser does. «admin(...)» stands for appearance-admin.js
# reloading the previews; flush() lets the observer run and the frames load.
# Each frame also has a window whose address is what it shows, and the frames share a session
# history as Chromium keeps it (Ruling 2461): a write of src pushes an entry, or replaces the
# frame's own when the address is the one shown; location.replace() puts its address in the
# frame's own entry. A navigation commits a task later, when the frame fires load, and a newer
# one of the same frame cancels one not yet committed. back() and forward() step through it;
# length() is history.length.
PAGE = r"""
const COMPARE_JS = process.argv[1];
global.location = { href: "http://club.test/admin/theming/appearance/1/change/" };
const observers = [];
global.MutationObserver = class {
  constructor(callback) { this.callback = callback; this.queue = []; observers.push(this); }
  observe(target, options) { this.target = target; this.options = options; }
};
function changed(el, name, old) {
  for (const o of observers) {
    if (!o.options || !(o.options.attributeFilter || [name]).includes(name)) continue;
    let inside = el === o.target;
    for (let up = el.parentNode; !inside && o.options.subtree && up; up = up.parentNode) inside = up === o.target;
    const record = { type: "attributes", target: el, attributeName: name, oldValue: o.options.attributeOldValue ? old : null };
    if (inside && o.queue.push(record) === 1) {
      queueMicrotask(() => o.callback(o.queue.splice(0), o));
    }
  }
}
function element(props = {}) {
  const attributes = {}, listeners = {};
  const el = Object.assign({
    hidden: false, dataset: {}, parentNode: null, focused: false,
    getAttribute: name => name in attributes ? attributes[name] : null,
    setAttribute(name, value) { const old = el.getAttribute(name); attributes[name] = String(value); changed(el, name, old); },
    hasAttribute: name => name in attributes,
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
    fire(type) {
      const event = { type, target: el, preventDefault() {} };
      (listeners[type] || []).forEach(fn => fn(event));
      if (el["on" + type]) el["on" + type](event);
    },
  }, props);
  return el;
}
const BASE = "/admin/theming/appearance/preview/", EMAIL = BASE + "email/";
const at = (base, query) => base + "?" + new URLSearchParams(query);
const steps = [];
let step = 0;
const length = () => 1 + steps.length;
// The frame's own entry: its last one before the current step, or its first load.
function own(f) {
  for (let i = step - 1; i >= 0; i--) if (steps[i].f === f) return steps[i];
  return f.first;
}
function navigate(f, url, how) {
  const going = f.going = { url: new URL(url, location.href).href };
  setImmediate(() => {
    if (f.going !== going) return;  // a newer navigation of the frame cancelled it
    f.going = null;
    if (how === "push" && going.url !== f.contentWindow.location.href) steps.splice(step, Infinity, { f, url: going.url }), step++;
    else if (how !== "traverse") own(f).url = going.url;
    f.contentWindow.location.href = going.url;
    f.fire("load");
  });
}
function back() {
  if (step) { const { f } = steps[--step]; navigate(f, own(f).url, "traverse"); }
}
function forward() {
  if (step < steps.length) { const { f, url } = steps[step++]; navigate(f, url, "traverse"); }
}
function frame(base, mode, query, fit) {
  const f = element({ dataset: { previewUrl: base, previewMode: mode } });
  if (fit) f.setAttribute("data-fit-height", ""), (f.dataset.fitHeight = "");
  f.setAttribute("src", at(base, query));
  f.first = { url: new URL(f.getAttribute("src"), location.href).href };
  f.contentWindow = { location: { href: f.first.url, replace: url => navigate(f, String(url), "replace") } };
  const set = f.setAttribute;
  f.setAttribute = (name, value) => { set(name, value); if (name === "src") navigate(f, String(value), "push"); };
  Object.defineProperty(f, "src", {
    get: () => new URL(f.getAttribute("src"), location.href).href,
    set: value => f.setAttribute("src", String(value)),
  });
  return f;
}
let LOOK = { accent: "#1f6f5c", club_name: "Chess" };
let button, said, row, frames, light, dark, email, home, session, errornote = null, removeTick = null;
function theEditor({ parts = ["button", "said", "row"], page = "home", look = LOOK } = {}) {
  LOOK = look;
  button = element({ hidden: true });
  button.setAttribute("aria-pressed", "false");
  said = element({ hidden: true });
  row = element({});
  light = frame(BASE, "light", { ...LOOK, mode: "light", page: "home" });
  dark = frame(BASE, "dark", { ...LOOK, mode: "dark", page: "home" });
  email = frame(EMAIL, "light", LOOK, true);
  frames = [light, dark, email];
  for (const f of frames) f.parentNode = element({ parentNode: row });
  home = element({ dataset: { page: "home" } });
  session = element({ dataset: { page: "session" } });
  home.setAttribute("aria-pressed", String(page === "home"));
  session.setAttribute("aria-pressed", String(page === "session"));
  row.querySelectorAll = s => s === "iframe[data-preview-url]" ? frames : [];
  const found = { ".appearance-compare": "button", ".appearance-compare-said": "said", ".appearance-preview-row": "row" };
  const pressed = () => [home, session].find(b => b.getAttribute("aria-pressed") === "true") || null;
  global.document = {
    querySelector: s => s === ".errornote,#id_remove_cover:checked" ? errornote || (removeTick?.checked ? removeTick : null)
      : s === "#appearance-page-switch [aria-pressed=true]" ? pressed()
      : found[s] && parts.includes(found[s]) ? { button, said, row }[found[s]] : null,
    querySelectorAll: s => s === "iframe[data-preview-url]" ? frames : [],
  };
  require(COMPARE_JS);
}
// appearance-admin.js: every frame loads the look in the form.
function admin(changes = {}) {
  for (const f of frames) {
    const query = { ...LOOK, ...changes, mode: f.dataset.previewMode };
    if (f !== email) query.page = [home, session].find(b => b.getAttribute("aria-pressed") === "true").dataset.page;
    f.src = at(f.dataset.previewUrl, query);
  }
}
// The same look as appearance-admin.js writes it: other parameters first, every frame with its
// mode, and line breaks as a text box gives them.
function echo(values = LOOK) {
  for (const f of frames) {
    const query = { mode: f.dataset.previewMode };
    if (f !== email) query.page = "home";
    for (const [name, value] of Object.entries(values).reverse()) query[name] = value.replace(/\r/g, "");
    f.src = at(f.dataset.previewUrl, query);
  }
}
const flush = async () => { for (let n = 0; n < 6; n++) await new Promise(resolve => setImmediate(resolve)); };
const press = async () => { button.fire("click"); await flush(); };
const state = () => ({ shown: !button.hidden, pressed: button.getAttribute("aria-pressed"), said: !said.hidden });
// What each frame shows: its window's address (Ruling 2461; its src until then).
const sources = () => frames.map(f => f.contentWindow.location.href);
// Each frame's src, resolved as the page resolves it.
const written = () => frames.map(f => f.src);
(async function () { const result = await (async function () { SCENARIO })(); console.log(JSON.stringify(result)); })();
"""

SAVED = ["http://club.test/admin/theming/appearance/preview/?mode=light&page=home",
         "http://club.test/admin/theming/appearance/preview/?mode=dark&page=home",
         "http://club.test/admin/theming/appearance/preview/email/?mode=light"]


def in_page(scenario):
    """Run ``scenario`` (the body of an async JS function) on the stand-in editor; its result."""
    out = subprocess.run(["node", "-e", PAGE.replace("SCENARIO", scenario), str(SCRIPT)],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


@needs_node
def test_the_button_waits_for_a_change_to_compare():
    """Ruling 2402, 2422: hidden at first. What counts is what a preview shows: the same address
    again, or the same look written in another order, with the email's mode, or with a text box's
    line breaks, is no change (Ruling 2450d)."""
    assert in_page("""
        theEditor({ look: { accent: "#1f6f5c", club_name: "Chess", welcome_text: "Hi\\r\\nthere" } });
        const before = state();
        const first = sources();
        for (const f of frames) f.src = f.getAttribute("src");  // the same address again
        await flush();
        const same = state();
        echo(); await flush();
        const echoed = [state(), sources().every((s, i) => s !== first[i])];
        echo({ ...LOOK, accent: "#aa3355" }); await flush();
        return [before, same, echoed, state()];
    """) == [{"shown": False, "pressed": "false", "said": False}, {"shown": False, "pressed": "false", "said": False},
             [{"shown": False, "pressed": "false", "said": False}, True], {"shown": True, "pressed": "false", "said": False}]


@needs_node
def test_a_press_loads_the_saved_look_and_a_second_brings_the_changes_back():
    """Rulings 2403, 2426: only the base address, the mode and the page; then the very addresses
    the frames had."""
    result = in_page("""
        theEditor();
        admin({ accent: "#aa3355", club_name: "Draughts" }); await flush();
        const changed = sources();
        await press();
        const pressed = [state(), sources()];
        await press();
        return [pressed, state(), sources(), changed];
    """)
    (pressed_state, pressed_sources), after_state, after_sources, changed = result
    assert pressed_state == {"shown": True, "pressed": "true", "said": True}
    assert pressed_sources == SAVED
    assert after_state == {"shown": True, "pressed": "false", "said": False}
    assert after_sources == changed and "accent=%23aa3355" in changed[0]


@needs_node
def test_the_page_comes_from_the_switch_and_the_email_never_gets_one():
    assert in_page("""
        theEditor({ page: "session" });
        admin({ accent: "#aa3355" }); await flush();
        await press();
        return sources();
    """) == [SAVED[0].replace("page=home", "page=session"), SAVED[1].replace("page=home", "page=session"), SAVED[2]]


@needs_node
def test_any_other_reload_ends_the_comparison_and_keeps_what_it_loaded():
    """Ruling 2404: typing, a style, «Try a new look», the page switch: they all reload the frames."""
    assert in_page("""
        theEditor();
        admin({ accent: "#aa3355" }); await flush();
        await press();
        admin({ accent: "#aa3355", club_name: "Draughts" }); await flush();
        const typed = [state(), sources().map(s => s.includes("Draughts"))];
        await press();
        home.setAttribute("aria-pressed", "false"); session.setAttribute("aria-pressed", "true");
        admin({ accent: "#aa3355" }); await flush();
        return [typed, state(), sources().map(s => s.includes("page=session"))];
    """) == [[{"shown": True, "pressed": "false", "said": False}, [True, True, True]],
             {"shown": True, "pressed": "false", "said": False}, [True, True, False]]


@needs_node
def test_a_reload_of_the_remembered_addresses_keeps_the_comparison():
    """Ruling 2450e: a click on the button takes the focus from a text box just typed in, whose
    change event makes appearance-admin.js load the same changes again 300 ms later. That echo
    brings nothing new: the frames get the saved look back and the button stays pressed. Once
    unpressed, an echo is left as it is; while pressed, new values still end it (Ruling 2426)."""
    assert in_page("""
        theEditor();
        admin({ accent: "#aa3355" }); await flush();
        const changed = sources();
        await press();
        admin({ accent: "#aa3355" }); await flush();
        const pressed = [state(), sources()];
        await press();
        admin({ accent: "#aa3355" }); await flush();
        const unpressed = [state(), sources().every((s, i) => s === changed[i])];
        await press();
        admin({ accent: "#aa3356" }); await flush();
        const ended = [state(), sources().every(s => s.includes("aa3356"))];
        admin({ accent: "#aa3355" }); await flush();  // undone by hand, once the press has ended
        return [pressed, unpressed, ended, state(), sources().every((s, i) => s === changed[i])];
    """) == [[{"shown": True, "pressed": "true", "said": True}, SAVED],
             [{"shown": True, "pressed": "false", "said": False}, True],
             [{"shown": True, "pressed": "false", "said": False}, True],
             {"shown": True, "pressed": "false", "said": False}, True]


@needs_node
def test_the_button_stays_when_the_changes_are_undone_by_hand():
    """Ruling 2402."""
    assert in_page("""
        theEditor();
        const first = sources();
        admin({ accent: "#aa3355" }); await flush();
        frames.forEach((f, i) => { f.src = first[i]; }); await flush();
        return state();
    """) == {"shown": True, "pressed": "false", "said": False}


@needs_node
def test_its_own_writes_are_not_taken_for_anothers():
    """Rulings 2421, 2461: the script's own loads (in place since 2461, so the observer sees no
    write, only the frames' load events) are let be; a press on, off and on again in a row keeps
    the pressed state each time."""
    assert in_page("""
        theEditor();
        admin({ accent: "#aa3355" }); await flush();
        const seen = [];
        for (let n = 0; n < 3; n++) { await press(); seen.push(state().pressed); }
        return [seen, sources()];
    """) == [["true", "false", "true"], SAVED]


@needs_node
@pytest.mark.parametrize("start, shown", [("errornote = element({});", True),
                                          ("removeTick = element({ checked: true });", True),
                                          ("removeTick = element({ checked: false });", False)])
def test_after_a_failed_save_or_with_the_remove_tick_it_shows_at_once(start, shown):
    """Ruling 2422, as built (2450a): the form then differs from the saved look before the
    script starts, and appearance-admin.js's reload for the tick ran before it."""
    assert in_page(start + """
        theEditor();
        return state();
    """) == {"shown": shown, "pressed": "false", "said": False}


@needs_node
@pytest.mark.parametrize("parts", [[], ["said", "row"], ["button", "row"], ["button", "said"]])
def test_without_its_parts_it_does_nothing(parts):
    """Ruling 2407: no error, no observer, nothing changed."""
    assert in_page(f"""
        theEditor({{ parts: {json.dumps(parts)} }});
        const first = sources();
        admin({{ accent: "#aa3355" }}); await flush();
        button.fire("click"); await flush();
        return [observers.length, state(), sources().every(s => s.includes("aa3355"))];
    """) == [0, {"shown": False, "pressed": "false", "said": False}, True]


@needs_node
def test_the_focus_and_the_rest_of_the_page_are_left_alone():
    """Ruling 2408: a real button keeps the focus; the script moves nothing and writes only the
    button's state, the line's and the frames' addresses."""
    assert in_page("""
        theEditor();
        admin({ accent: "#aa3355" }); await flush();
        button.focused = true;
        const touched = [];
        for (const el of [button, said, home, session, row]) {
          const set = el.setAttribute;
          el.setAttribute = (name, value) => { touched.push(name); set.call(el, name, value); };
        }
        await press();
        return [button.focused, touched];
    """) == [True, ["aria-pressed"]]


# --- the review: Back, the page, an echo after a failed save (Rulings 2461-2464, 2470a-2470c) ----

PRESSED = {"shown": True, "pressed": "true", "said": True}
UNPRESSED = {"shown": True, "pressed": "false", "said": False}


@needs_node
def test_the_stand_in_history_counts_as_chromium_does():
    """The model the next tests rely on, as measured in Chromium (Ruling 2461): a write of src
    pushes an entry, the same address again does not, location.replace() never does, and
    back() steps the frame whose entry is last."""
    assert in_page("""
        theEditor();
        const counts = [length()];
        admin({ font: "modern" }); await flush();
        counts.push(length());
        admin({ font: "modern" }); await flush();
        counts.push(length());
        light.contentWindow.location.replace(SAVED_LIGHT); await flush();
        counts.push(length());
        const written_ = written()[0];
        back(); await flush();
        return [counts, sources()[0] === SAVED_LIGHT, written_ === written()[0], sources()[2].includes("font")];
    """.replace("SAVED_LIGHT", json.dumps(SAVED[0]))) == [[1, 4, 4, 4], True, True, False]


@needs_node
def test_a_press_loads_in_place_and_adds_no_history_entry():
    """Ruling 2461: the saved look and the changes come back with location.replace(), so pressing
    leaves every frame's src alone and adds no history entry."""
    result = in_page("""
        theEditor();
        admin({ font: "modern" }); await flush();
        const changed = written(), before = length();
        await press();
        const pressed = [state(), sources(), written(), length() - before];
        await press();
        return [pressed, state(), sources(), written(), length() - before, changed];
    """)
    [pressed, pressed_shows, pressed_src, pressed_grew], after, after_shows, after_src, grew, changed = result
    assert [pressed, pressed_shows, pressed_src, pressed_grew] == [PRESSED, SAVED, changed, 0]
    assert [after, after_shows, after_src, grew] == [UNPRESSED, changed, changed, 0]


@needs_node
def test_back_while_pressed_ends_the_comparison():
    """Ruling 2461: Back steps the frame with the last entry, one appearance-admin.js added, to an
    earlier look; its src stays. That load shows neither the saved address nor the frame's src,
    so the comparison ends, and every frame shows its src again, the one Back moved included
    (Ruling 2470c): no frame shows the saved look, or an older one, under an unpressed button."""
    result = in_page("""
        theEditor();
        const first = sources();
        admin({ font: "modern" }); await flush();
        const changed = sources();
        await press();
        back(); await flush();
        return [state(), sources(), changed, first];
    """)
    after, shows, changed, first = result
    assert after == UNPRESSED and shows == changed and first[2] not in changed


@needs_node
def test_forward_onto_the_frames_own_src_keeps_the_comparison():
    """Ruling 2470b: a load of what the frame's src says while pressed (Forward, or the changes'
    own load landing after the press) gets the saved look again; the button stays pressed and
    every frame shows the saved look."""
    assert in_page("""
        theEditor();
        admin({ font: "modern" }); await flush();
        admin({ font: "classic" }); await flush();
        back(); await flush();
        const went_back = state();
        await press();
        forward(); await flush();
        return [went_back, state(), sources()];
    """) == [UNPRESSED, PRESSED, SAVED]


@needs_node
def test_the_changes_own_load_landing_after_the_press_keeps_it():
    """Ruling 2461: only an address that is neither the saved one nor the frame's src ends it."""
    assert in_page("""
        theEditor();
        admin({ font: "modern" }); await flush();
        button.fire("click");
        light.fire("load");  // the changes' load, before the saved look's commits
        await flush();
        return [state(), sources()];
    """) == [PRESSED, SAVED]


@needs_node
def test_switching_pages_alone_never_shows_the_button():
    """Ruling 2462: the page is not part of the look; «Session page» then «Home page»."""
    assert in_page("""
        theEditor();
        const seen = [];
        for (const [on, off] of [[session, home], [home, session]]) {
          on.setAttribute("aria-pressed", "true"); off.setAttribute("aria-pressed", "false");
          admin(); await flush();
          seen.push(state(), sources()[0].includes("page=" + on.dataset.page));
        }
        return seen;
    """) == [{"shown": False, "pressed": "false", "said": False}, True] * 2


@needs_node
def test_the_page_switch_while_pressed_shows_the_saved_look_of_that_page():
    """Ruling 2470a: the switch brings no new look, so the comparison stays, on the page chosen;
    pressed again, that page with the changes."""
    assert in_page("""
        theEditor();
        admin({ accent: "#aa3355" }); await flush();
        await press();
        home.setAttribute("aria-pressed", "false"); session.setAttribute("aria-pressed", "true");
        admin({ accent: "#aa3355" }); await flush();
        const pressed = [state(), sources()];
        await press();
        return [pressed, state(), sources().map(s => s.includes("page=session") && s.includes("aa3355"))];
    """) == [[PRESSED, [SAVED[0].replace("page=home", "page=session"), SAVED[1].replace("page=home", "page=session"),
                        SAVED[2]]], UNPRESSED, [True, True, False]]


@needs_node
def test_after_a_failed_save_an_echo_in_another_order_keeps_the_comparison():
    """Rulings 2464, 2450e: the first frames hold the server's order and the \r\n a browser
    posts; appearance-admin.js loads the same look in its own order, with \n. Both are read
    with the one helper, so that load brings nothing new and the button stays pressed."""
    assert in_page("""
        errornote = element({});
        theEditor({ look: { accent: "#1f6f5c", club_name: "Chess", welcome_text: "Hi\\r\\nthere" } });
        await press();
        echo(); await flush();
        return [state(), sources()];
    """) == [PRESSED, SAVED]


def test_the_pinned_scripts_are_not_named_or_changed():
    """Ruling 2407: compare.js learns of the other scripts' reloads by watching, so they stay as
    they were (their own tests pin their sizes and hashes)."""
    text = SCRIPT.read_text(encoding="utf-8")
    for name in PINNED:
        assert name not in text, name


# --- what «saved» shows: the preview view without the look's parameters (Rulings 2403, 2423) -------

from tests.test_appearance_admin import PREVIEW_URL, set_appearance  # noqa: E402
from tests.test_preview_home import get  # noqa: E402
from theming.palette import build_palettes  # noqa: E402

SAVED_ACCENT, TYPED_ACCENT = "#1d5fa8", "#aa3355"


@pytest.mark.django_db
@pytest.mark.parametrize("page", ["home", "session"])
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_only_mode_and_page_show_the_saved_look(admin_client, page, mode):
    """The address compare.js builds: the saved row's colour and name, not a changed one."""
    set_appearance(accent=SAVED_ACCENT, club_name="Chess Club", font="modern")
    saved = dict(zip(["light", "dark"], build_palettes(SAVED_ACCENT)))[mode]
    typed = dict(zip(["light", "dark"], build_palettes(TYPED_ACCENT)))[mode]
    assert saved.accent != typed.accent
    html = get(admin_client, mode=mode, page=page)
    assert f"--accent:{saved.accent};" in html and f"--accent:{typed.accent};" not in html
    assert "Chess Club" in html and "Draughts" not in html
    changed = get(admin_client, mode=mode, page=page, accent=TYPED_ACCENT, club_name="Draughts", font="standard")
    assert f"--accent:{typed.accent};" in changed and f"--accent:{saved.accent};" not in changed
    assert "Draughts" in changed and "Chess Club" not in changed
    assert changed != html


@pytest.mark.django_db
def test_only_mode_shows_the_saved_look_in_the_email(admin_client):
    set_appearance(accent=SAVED_ACCENT, club_name="Chess Club")
    response = admin_client.get(PREVIEW_URL + "email/", {"mode": "light"}, **EN)
    assert response.status_code == 200
    html = response.content.decode()
    assert "Chess Club" in html and SAVED_ACCENT in html.lower()
    typed = admin_client.get(PREVIEW_URL + "email/", {"mode": "light", "accent": TYPED_ACCENT,
                                                       "club_name": "Draughts"}, **EN).content.decode()
    assert "Draughts" in typed and TYPED_ACCENT in typed.lower() and SAVED_ACCENT not in typed.lower()
