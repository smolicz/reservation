"""A failed sign-up lands at the form, with a focused error summary (Rulings 597–602, 613–616, 620)."""
import json
import re
import subprocess
from pathlib import Path
from unittest import mock

import pytest
from django.conf import settings
from django.urls import reverse

from signups.forms import NumbersForm
from tests.factories import make_session, make_signup
from tests.test_mail_hint import in_page, needs_node

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
STEPPERS_JS = ROOT / "signups/static/signups/steppers.js"
ADDRESS_JS = ROOT / "signups/static/signups/address.js"
SITE_CSS = ROOT / "signups/static/signups/site.css"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=1, website="")
SUMMARY = (
    '<div class="notice notice-bad error-summary" tabindex="-1" data-focus '
    'aria-labelledby="error-summary-heading">'
)


def session_in(kind):
    s = make_session(max_people=2)
    if kind == "full":
        make_signup(s, adults=1, children=1)
    return s


def url(s):
    return reverse("session_detail", args=[s.public_id])


def post(client, s, **changes):
    response = client.post(url(s), {**FORM, **changes}, **EN)
    assert response.status_code == 200
    return response.content.decode()


def form_of(html):
    return re.search(r"<form method=\"post\" action=\"#signup\"[^>]*>(.*?)</form>", html, re.S).group(1)


def summary_of(html):
    found = re.search(re.escape(SUMMARY) + r"(.*?)</ul></div></div>", html, re.S)
    return found and found.group(1)


def title(html):
    return re.search(r"<title>(.*?)</title>", html, re.S).group(1)


# --- the address (Ruling 597) ------------------------------------------------------

@pytest.mark.parametrize("kind", ["open", "full"])
def test_the_section_and_the_form_name_the_place_to_land(client, kind):
    s = session_in(kind)
    html = client.get(url(s), **EN).content.decode()
    assert '<section class="card" id="signup" aria-labelledby="signup-heading">' in html
    assert f'<form method="post" action="#signup" novalidate data-session="{s.public_id}">' in html
    assert html.count('id="signup"') == 1


def test_a_good_sign_up_still_goes_to_the_sent_page(client):
    s = make_session()
    response = client.post(url(s), FORM, **EN)
    assert response.status_code == 302 and response.url == reverse("signup_sent", args=[s.public_id])


# --- the summary (Rulings 598, 613, 614) -------------------------------------------

@pytest.mark.parametrize("kind", ["open", "full"])
def test_no_summary_without_errors(client, kind):
    html = client.get(url(session_in(kind)), **EN).content.decode()
    assert "error-summary" not in html and "data-focus" not in html
    assert "Please check your details" not in html


@pytest.mark.parametrize("kind", ["open", "full"])
def test_the_summary_is_the_forms_first_child_and_links_each_error(client, kind):
    html = post(client, session_in(kind), name="", email="")
    form = form_of(html)
    assert form.lstrip().startswith(SUMMARY)
    summary = summary_of(html)
    icon, rest = summary.split("</svg>", 1)
    assert icon.startswith("<svg") and 'aria-hidden="true"' in icon  # the alert icon
    assert rest == (
        '<div><h3 id="error-summary-heading">Please check your details</h3><ul class="errorlist">'
        '<li><a href="#id_name">Please enter your name.</a></li>'
        '<li><a href="#id_email">Please enter your email address.</a></li>'
    )
    # Focus comes from steppers.js, not from autofocus (the fragment would skip it), and
    # no alert: focus alone announces it (Rulings 613, 614).
    assert "autofocus" not in html and 'role="alert"' not in form
    assert html.count("data-focus") == 1 and html.count('id="error-summary-heading"') == 1


def test_the_people_error_links_to_the_adults(client):
    html = post(client, make_session(), adults=0, children=0)
    assert summary_of(html).endswith(
        '<ul class="errorlist"><li><a href="#id_adults">Please enter at least one person.</a></li>'
    )


def test_the_summary_keeps_djangos_own_messages_in_the_forms_order(client):
    html = post(client, make_session(), name="", email="anna", adults=1, children=-1)
    links = re.findall(r'<li><a href="#(id_\w+)">(.*?)</a></li>', summary_of(html))
    assert links == [
        ("id_name", "Please enter your name."),
        ("id_email", "Enter a valid email address."),
        ("id_children", "Please enter a number from 0 to 20."),
    ]


def test_every_field_keeps_its_own_message(client):
    html = post(client, make_session(), name="", email="")
    assert '<ul class="errorlist" id="id_name_error"><li>Please enter your name.</li></ul>' in html
    assert '<ul class="errorlist" id="id_email_error"><li>Please enter your email address.</li></ul>' in html


def test_the_send_error_and_the_honeypot_are_not_listed(client):
    s = make_session()
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        html = post(client, s)
    assert "We could not send the email." in html and "error-summary" not in html
    assert client.post(url(s), {**FORM, "website": "http://spam"}, **EN).status_code == 302


def test_too_many_attempts_stays_its_own_notice(client):
    s = make_session()
    with mock.patch("signups.ratelimit.allow", return_value=False):
        response = client.post(url(s), {**FORM, "name": ""}, **EN)
    html = response.content.decode()
    assert response.status_code == 429
    form = form_of(html)
    assert form.lstrip().startswith(SUMMARY)
    assert re.findall(r'<li><a href="#(id_\w+)">', summary_of(html)) == ["id_name"]
    notice = re.search(r'<div class="notice notice-bad" role="alert">.*?</div>', form, re.S).group(0)
    assert "Too many attempts. Please try again later." in notice
    assert "Too many attempts" not in summary_of(html)


# --- the title (Ruling 599) --------------------------------------------------------

def test_the_title_says_error_first(client):
    s = make_session(title="Gym")
    club = settings.CLUB_NAME
    assert title(client.get(url(s), **EN).content.decode()) == f"Gym – {club}"
    assert title(post(client, s, name="")) == f"Error: Gym – {club}"
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        assert title(post(client, s)) == f"Error: Gym – {club}"  # Ruling 626b


# --- the people error (Rulings 600, 615) -------------------------------------------

def test_the_people_error_sits_under_the_steppers(client):
    html = post(client, make_session(), adults=0, children=0)
    form = form_of(html)
    numbers = re.search(r'<div class="numbers">(.*?)</div>\s*<div class="hp"', form, re.S).group(1)
    error = (
        '<div id="people-error"><ul class="errorlist nonfield">'
        "<li>Please enter at least one person.</li></ul></div>"
    )
    assert error in numbers and numbers.index('id="id_children"') < numbers.index(error)
    assert form.count("Please enter at least one person.") == 2  # here and in the summary
    assert 'role="alert"' not in form
    adults = re.search(r'<input type="number" name="adults"[^>]*>', html).group(0)
    children = re.search(r'<input type="number" name="children"[^>]*>', html).group(0)
    assert 'aria-describedby="people-error"' in adults and "aria-describedby" not in children


def test_without_the_people_error_the_adults_are_described_by_nothing(client):
    html = post(client, make_session(), name="")
    adults = re.search(r'<input type="number" name="adults"[^>]*>', html).group(0)
    assert "aria-describedby" not in adults and 'id="people-error"' not in html


def test_the_manage_page_keeps_its_people_error_at_the_top(client):
    su = make_signup(make_session())
    response = client.post(
        reverse("manage", args=[su.token]), {"action": "update", "adults": 0, "children": 0}, **EN
    )
    html = response.content.decode()
    assert re.search(
        r'<div class="notice notice-bad" role="alert" data-error><svg.*?</svg>'
        r'<ul class="errorlist nonfield"><li>Please enter at least one person.</li></ul></div>',
        html, re.S,
    )
    assert "people-error" not in html and "error-summary" not in html


# --- the required messages (Ruling 601) --------------------------------------------

def test_clear_required_messages_on_the_sign_up_form_only(client):
    html = post(client, make_session(), name="  ", email="")
    assert "Please enter your name." in html and "Please enter your email address." in html
    assert "This field is required." not in html
    numbers = NumbersForm({"adults": "", "children": "1"})
    assert numbers.errors["adults"] == ["This field is required."]


# --- the scripts (Rulings 602, 613, 616) -------------------------------------------

def focus_in_node(has_target, scenario=""):
    """steppers.js on a stand-in page: what it focuses, on running and then at load.

    `scenario` runs between the two, as the browser and the family would."""
    script = r"""
    const focused = [], loads = [];
    const target = { focus() { focused.push("target"); document.activeElement = target; } };
    const inside = (...nodes) => ({ contains: (node) => node === target && nodes.includes(node) });
    const body = { tagName: "BODY", ...inside(target) }, field = { tagName: "INPUT", ...inside() };
    const card = { id: "signup", ...inside(target) };
    target.contains = (node) => node === target;
    global.addEventListener = (type, fn) => { if (type === "load") loads.push(fn); };
    global.document = {
      body, activeElement: body,
      querySelectorAll: () => [],
      querySelector: selector => selector === "[data-focus]" && HAS ? target : null,
    };
    require(process.argv[1]);
    SCENARIO
    loads.forEach(fn => fn());
    console.log(JSON.stringify(focused));
    """.replace("HAS", "true" if has_target else "false").replace("SCENARIO", scenario)
    out = subprocess.run(
        ["node", "-e", script, str(STEPPERS_JS)], capture_output=True, text=True, check=True, timeout=30
    )
    return json.loads(out.stdout)


@needs_node
def test_steppers_js_focuses_the_first_marked_element():
    assert focus_in_node(True) == ["target"]  # still focused at load: nothing again
    assert focus_in_node(False) == []


@needs_node
def test_focus_comes_back_at_load_after_the_fragment_took_it():
    # The browser's own step for #signup or #deregister, a target that takes no focus,
    # leaves focus on the page after the script has run (Ruling 626k).
    assert focus_in_node(True, "document.activeElement = body;") == ["target", "target"]


@needs_node
def test_focus_comes_back_at_load_after_the_fragment_focused_the_scrolling_card():
    # From 60rem the sign-up card scrolls (round 79), so the browser's step for #signup
    # focuses the card around the summary: that is the fragment too (Ruling 3450h).
    assert focus_in_node(True, "document.activeElement = card;") == ["target", "target"]


@needs_node
def test_focus_never_comes_back_once_something_else_has_it():
    assert focus_in_node(True, "document.activeElement = field;") == ["target"]
    assert focus_in_node(False, "document.activeElement = body;") == []


def test_the_focus_lines_and_the_script_stays_small():
    js = STEPPERS_JS.read_text(encoding="utf-8")
    lines = [line.strip() for line in js.splitlines() if "first" in line and "//" not in line]
    assert lines == [
        'var first = document.querySelector("[data-focus]"); if (first) first.focus();',
        'addEventListener("load", function () { var at = document.activeElement; '
        'if (first && at !== first && at.contains(first)) first.focus(); });',
    ]
    assert js.count("[data-focus]") == 1
    assert STEPPERS_JS.stat().st_size < 4_000


@pytest.mark.parametrize("kind", ["open", "full"])
def test_steppers_js_loads_where_the_summary_shows(client, kind):
    html = post(client, session_in(kind), name="")
    assert re.search(r'<script src="[^"]*/signups/steppers\.js" defer></script>', html.split("</head>")[0])


@needs_node
def test_the_hint_shows_at_once_for_an_address_already_in_the_field():
    # Ruling 616: back with errors, the address that came back gets its hint on load.
    result = in_page("""
        field.value = "anna@gmial.com";
        load();
        return { line: line(), spoken };
    """)
    assert result == {"line": "Did you mean anna@gmail.com?", "spoken": ["Did you mean anna@gmail.com?"]}


@needs_node
def test_no_hint_on_load_for_an_empty_or_right_address():
    assert in_page("load(); return [line(), spoken];") == ["", []]
    assert in_page('field.value = "anna@gmail.com"; load(); return [line(), spoken];') == ["", []]


@needs_node
def test_the_hint_on_load_is_not_said_twice_when_leaving_the_field():
    result = in_page("""
        field.value = "anna@gmial.com";
        load();
        leave();
        return spoken;
    """)
    assert result == ["Did you mean anna@gmail.com?"]


def test_the_load_call_is_one_line_and_the_script_stays_within_its_pin():
    js = ADDRESS_JS.read_text(encoding="utf-8")
    assert "    if (field.value) show();" in js.splitlines()
    assert ADDRESS_JS.stat().st_size < 9_000


# --- the CSS (Ruling 620) ----------------------------------------------------------

def test_the_summary_heading_has_one_small_rule():
    css = SITE_CSS.read_text(encoding="utf-8")
    assert ".notice h3 { margin: 0 0 .4rem; font-size: 1rem; }" in css
    assert css.index(".notice {") < css.index(".notice h3 {")
    # The summary's links take the notice's colour: the link colour fails on the dark
    # notice's background (Ruling 626l).
    assert ".notice-bad a { color: inherit; }" in css
    assert css.index(".notice-bad {") < css.index(".notice-bad a {")
    assert "error-summary" not in css
    assert SITE_CSS.stat().st_size <= 20_200
