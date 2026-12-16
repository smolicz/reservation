"""A hint under the email field for a mistyped mail domain (Rulings 265–269, spec §8)."""
import json
import re
import shutil
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest
from django.urls import reverse
from django.utils import timezone

from tests.factories import make_session, make_signup

ROOT = Path(__file__).resolve().parent.parent
ADDRESS_JS = ROOT / "signups/static/signups/address.js"
SITE_CSS = ROOT / "signups/static/signups/site.css"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=1, website="")

# The typo table (spec §4): what is typed, and what the hint suggests.
TYPOS = {
    "anna@gmial.com": "anna@gmail.com",
    "anna@gmai.com": "anna@gmail.com",
    "anna@gmail.co": "anna@gmail.com",
    "anna@gmail.con": "anna@gmail.com",
    "anna@bluwin.ch": "anna@bluewin.ch",
    "anna@bluewin.cj": "anna@bluewin.ch",
    "anna@hotmial.com": "anna@hotmail.com",
    "anna@gmx.cg": "anna@gmx.ch",
    "anna@icloud.co": "anna@icloud.com",
    "anna@outlok.com": "anna@outlook.com",
    "anna@verein.con": "anna@verein.com",
    # The part before "@" stays exactly as typed; the domain is compared in lower case.
    "Anna.Meier@GMIAL.COM": "Anna.Meier@gmail.com",
    "  anna@gmial.com ": "anna@gmail.com",
    # Two edits only from seven characters on.
    "anna@gmial.co": "anna@gmail.com",
    # Mistyped top levels of other domains.
    "anna@schule-bern.hc": "anna@schule-bern.ch",
    "anna@verein.ner": "anna@verein.net",
    # A provider's name with a mistyped top level is still put right (Ruling 301).
    "anna@gmx.vh": "anna@gmx.ch",
    "anna@outlook.cm": "anna@outlook.com",
}
NO_HINT = [
    "anna@gmx.at",
    "anna@web.de",
    "anna@verein-sonnenberg.ch",
    "anna@schule-bern.ch",
    "anna@gmail.com",
    "anna@BLUEWIN.CH",
    "a@b",
    "anna@gmailcom",  # no dot
    "anna@hotmail.it",  # known: never turned into hotmail.ch
    "anna@outlook.fr",
    "anna@protonmail.ch",  # Proton's Swiss domain, not a typo of protonmail.com
    "anna@gmx.com",  # real, not a typo of gmx.ch
    "anna@me.ch",  # two edits from gmx.ch, but shorter than seven characters
    "anna@hotmail.cm",  # one edit from both hotmail.com and hotmail.ch: a tie
    # Real domains near a suggested one (Ruling 301).
    "anna@mail.com",
    "anna@email.com",
    "anna@ymail.com",
    # A provider with a domain per country, and a real two-letter top level (Ruling 301).
    "anna@hotmail.es",
    "anna@hotmail.pt",
    "anna@hotmail.be",
    "anna@hotmail.nl",
    "anna@hotmail.se",
    "anna@hotmail.ca",
    "anna@outlook.es",
    "anna@yahoo.es",
    "anna@yahoo.co",
    "anna",
    "anna@",
    "@gmial.com",
    "",
]


def suggest_in_node(addresses):
    script = (
        "const {suggest} = require(process.argv[1]);"
        "console.log(JSON.stringify(JSON.parse(process.argv[2]).map(suggest)));"
    )
    out = subprocess.run(
        ["node", "-e", script, str(ADDRESS_JS), json.dumps(addresses)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    return json.loads(out.stdout)


needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")

# The script on a session page, in node: a stand-in for the few parts of the page it
# touches. A scenario sets things up, calls load(), plays events and returns a result.
# `spoken` lists what the live region was given to say, one entry per announcement.
PAGE = r"""
const ADDRESS_JS = process.argv[1];
const spoken = [], timers = [];
function target(props) {
  const listeners = {};
  return Object.assign({
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
    dispatchEvent(event) { (listeners[event.type] || []).forEach(fn => fn(event)); return true; },
    fire(type) { this.dispatchEvent({ type }); },
  }, props);
}
const status = {
  parts: [],
  get textContent() { return this.parts.map(p => typeof p === "string" ? p : p.textContent).join(""); },
  set textContent(value) { this.parts = value ? [value] : []; },
  append(...parts) { this.parts.push(...parts); spoken.push(this.textContent); },
};
const field = target({
  value: "", focused: false, selected: false,
  getAttribute: name => name === "data-hint" ? "Did you mean {address}?" : null,
  focus() { this.focused = true; }, select() { this.selected = true; },
});
const inputs = { name: target({ value: "" }), email: field, adults: target({ value: "1" }), children: target({ value: "0" }) };
const form = target({
  getAttribute: name => name === "data-session" ? "abc" : null,
  parentNode: { querySelector: () => null },
  elements: { namedItem: name => inputs[name] || null },
});
const PARTS = { "input[data-hint]": field, "#mail-hint [role=status]": status, "form[data-session]": form };
global.document = target({
  querySelector: selector => PARTS[selector] || null,
  createElement: tag => target({ tagName: tag, textContent: "" }),
});
global.window = target({});
global.location = { hash: "", pathname: "/s/abc/", search: "" };
global.history = { replaceState(state, title, url) { location.hash = ""; } };
const store = {};
global.sessionStorage = {
  getItem: key => key in store ? store[key] : null,
  setItem: (key, value) => { store[key] = String(value); },
  removeItem: key => { delete store[key]; },
};
global.setTimeout = fn => timers.push(fn);
const load = () => require(ADDRESS_JS);
const line = () => status.textContent;
const type = value => { field.value = value; field.fire("input"); };
const leave = () => field.fire("blur");
const flush = () => { while (timers.length) timers.shift()(); };
// A press on "Sign up": the field loses focus on pointerdown; the click follows.
const pressSignUp = () => { document.fire("pointerdown"); leave(); document.fire("click"); form.fire("submit"); flush(); };
const result = (function () { SCENARIO })();
console.log(JSON.stringify(result));
"""


def in_page(scenario):
    """Run `scenario` (the body of a JS function) on the stand-in page; its return value."""
    out = subprocess.run(
        ["node", "-e", PAGE.replace("SCENARIO", scenario), str(ADDRESS_JS)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    return json.loads(out.stdout)


@needs_node
def test_typo_table():
    typed = list(TYPOS)
    assert dict(zip(typed, suggest_in_node(typed))) == TYPOS


@needs_node
def test_no_hint():
    assert suggest_in_node(NO_HINT) == [""] * len(NO_HINT)


@needs_node
def test_every_suggested_and_known_domain_is_left_alone():
    js = ADDRESS_JS.read_text(encoding="utf-8")
    lists = re.search(r"var SUGGESTED = \[(.*?)\];.*?var KNOWN = SUGGESTED\.concat\(\[(.*?)\]\);", js, re.S)
    domains = re.findall(r'"([a-z.-]+)"', lists.group(1) + lists.group(2))
    # 31 in the spec, plus gmx.com and protonmail.ch, plus mail.com, email.com and ymail.com (Ruling 301)
    assert len(domains) == 12 + 36 == len(set(domains))
    assert suggest_in_node([f"x@{d}" for d in domains]) == [""] * len(domains)


# --- the script --------------------------------------------------------------------

def test_script_is_small_and_writes_no_html():
    js = ADDRESS_JS.read_text(encoding="utf-8")
    assert ADDRESS_JS.stat().st_size < 9_000
    assert 'if (typeof module === "object") module.exports = { suggest: suggest };' in js
    assert "innerHTML" not in js and "insertAdjacentHTML" not in js
    assert 'button.type = "button"' in js
    assert '.split("{address}")' in js


@needs_node
def test_the_hint_shows_when_the_field_is_left_and_its_button_puts_it_right():
    result = in_page("""
        load();
        type("anna@gmial.com");
        const typing = line();
        leave();
        const [before, button] = status.parts;
        const shown = line();
        button.fire("click");
        return [typing, before, button.type, button.textContent, shown, field.value, field.focused, line()];
    """)
    # The "?" is in the button with the address, so it wraps with a long one (Ruling 303).
    assert result == ["", "Did you mean ", "button", "anna@gmail.com?", "Did you mean anna@gmail.com?",
                      "anna@gmail.com", True, ""]


@needs_node
def test_the_live_region_speaks_at_most_once_per_visit_to_the_field():
    # Ruling 302: typing never puts a new hint up; it clears one that no longer fits.
    result = in_page("""
        load();
        type("anna@gmial.co"); leave();
        const first = line();
        type("anna@gmial.com");  // the same suggestion: the line is left alone
        const same = line();
        type("ann@gmial.com");  // another suggestion: the line goes
        const changed = line();
        type("ann@gmial.co");
        const still = line();
        leave();  // leaving the field shows it again
        const again = line();
        leave();  // and the same hint is not said twice
        type("ann@gmail.com");  // right now: the line goes, and nothing is said on leaving
        leave();
        return { first, same, changed, still, again, last: line(), spoken };
    """)
    assert result == {
        "first": "Did you mean anna@gmail.com?",
        "same": "Did you mean anna@gmail.com?",
        "changed": "",
        "still": "",
        "again": "Did you mean ann@gmail.com?",
        "last": "",
        "spoken": ["Did you mean anna@gmail.com?", "Did you mean ann@gmail.com?"],
    }


@needs_node
def test_no_hint_once_the_form_is_on_its_way():
    # Ruling 304: the hint that waits for the click on "Sign up" never appears after it.
    result = in_page("""
        load();
        type("anna@gmial.com");
        pressSignUp();
        const sent = [line(), spoken.length];
        window.fire("pageshow");  // back to the page from the next one
        field.fire("focus"); leave();
        return [sent, line()];
    """)
    assert result == [["", 0], "Did you mean anna@gmail.com?"]


@needs_node
def test_a_press_elsewhere_still_shows_the_hint_after_the_click():
    result = in_page("""
        load();
        type("anna@gmial.com");
        document.fire("pointerdown"); leave();
        const pressing = line();
        document.fire("click"); flush();
        return [pressing, line()];
    """)
    assert result == ["", "Did you mean anna@gmail.com?"]


# --- the session page -----------------------------------------------------------------

def page(client, session):
    response = client.get(reverse("session_detail", args=[session.public_id]), **EN)
    assert response.status_code == 200
    return response.content.decode()


def email_input(html):
    return re.search(r'<input type="email"[^>]*>', html).group(0)


def full_session():
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    return s


@pytest.mark.django_db
@pytest.mark.parametrize("kind", ["open", "full"])
def test_the_field_carries_the_hint(client, kind):
    s = make_session() if kind == "open" else full_session()
    html = page(client, s)
    field = email_input(html)
    assert 'data-hint="Did you mean {address}?"' in field
    assert 'aria-describedby="email-help mail-hint"' in field
    assert 'aria-describedby' not in re.search(r'<input type="text" name="name"[^>]*>', html).group(0)
    assert '<p class="hint" id="email-help">We send you one email with a link to confirm.</p>' in html
    # The live region is there before it speaks, and the line is never hidden (§8.2).
    hint = '<p class="mail-hint" id="mail-hint"><span role="status"></span></p>'
    assert hint in html
    assert html.index(field) < html.index(hint) < html.index('id="email-help"')
    assert html.count('id="mail-hint"') == html.count('id="email-help"') == 1


@pytest.mark.django_db
@pytest.mark.parametrize("kind", ["open", "full"])
def test_the_script_follows_the_steppers(client, kind):
    s = make_session() if kind == "open" else full_session()
    html = page(client, s)
    steppers = re.search(r'<script src="[^"]*/signups/steppers\.js" defer></script>', html)
    address = re.search(r'<script src="[^"]*/signups/address\.js" defer></script>', html)
    assert steppers and address and steppers.start() < address.start()


@pytest.mark.django_db
@pytest.mark.parametrize("kind", ["cancelled", "closed", "over"])
def test_no_hint_where_nobody_signs_up(client, kind):
    now = timezone.now()
    s = {
        "cancelled": lambda: make_session(cancelled_at=now),
        "closed": lambda: make_session(starts_at=now - timedelta(minutes=5)),
        "over": lambda: make_session(starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1)),
    }[kind]()
    html = page(client, s)
    assert "address.js" not in html and "mail-hint" not in html and "data-hint" not in html


@pytest.mark.django_db
def test_an_error_keeps_its_description_first(client):
    s = make_session()
    response = client.post(reverse("session_detail", args=[s.public_id]), {**FORM, "email": "anna"}, **EN)
    html = response.content.decode()
    assert response.status_code == 200
    assert 'aria-describedby="id_email_error email-help mail-hint"' in email_input(html)
    assert '<ul class="errorlist" id="id_email_error">' in html
    # A valid email next to another field's error keeps the plain description.
    response = client.post(reverse("session_detail", args=[s.public_id]), {**FORM, "name": ""}, **EN)
    assert 'aria-describedby="email-help mail-hint"' in email_input(response.content.decode())


@pytest.mark.django_db
def test_the_server_takes_a_typo_as_it_is(client):
    from signups.models import Signup

    s = make_session()
    response = client.post(reverse("session_detail", args=[s.public_id]), {**FORM, "email": "anna@gmial.com"})
    assert response.status_code == 302
    assert Signup.objects.get().email == "anna@gmial.com"


# --- the style --------------------------------------------------------------------

def rule(selector):
    css = SITE_CSS.read_text(encoding="utf-8")
    match = re.search(r"^" + re.escape(selector) + r" \{([^{}]*)\}", css, re.M)
    assert match, selector
    return match.group(1)


def test_the_suggestion_is_a_link_style_button_with_a_24px_target():
    body = rule(".mail-hint button")
    for part in ("width: auto", "min-height: 1.5rem", "padding: 0", "background: none", "border: 0",
                 "color: var(--link)", "text-decoration: underline"):
        assert part in body, part
    assert "--bad" not in body and "--bad" not in rule(".mail-hint")  # a hint, not an error


def test_a_long_address_wraps_in_the_hint_and_on_the_sent_page():
    # Ruling 303: a 43-character address never makes the page scroll sideways at 320 px.
    assert rule(".mail-hint button, .sent-to strong").strip() == "overflow-wrap: anywhere;"


def test_the_line_waits_for_a_press_to_end():
    # Shown on the blur that a press on the send button causes, the line would push the
    # button from under the pointer between mousedown and mouseup, and the click (so the
    # sign-up) would be lost. Found in the browser check; the line waits for the click.
    js = ADDRESS_JS.read_text(encoding="utf-8")
    assert 'document.addEventListener("pointerdown", function () { pressing = true; }, true);' in js
    assert '["click", "pointercancel", "keydown"].forEach(' in js
    assert "if (pressing) waiting = true; else show();" in js
