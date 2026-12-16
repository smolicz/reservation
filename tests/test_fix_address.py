""""Check your email" names the address, and a link puts it right (Rulings 270–272)."""
import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.urls import reverse
from django.utils import timezone

from tests.factories import make_session, make_signup
from tests.test_mail_hint import in_page, needs_node

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
ADDRESS_JS = ROOT / "signups/static/signups/address.js"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
SCRIPT = re.compile(r'<script src="[^"]*/signups/address\.js" defer></script>')


def get(client, path):
    response = client.get(path, **EN)
    assert response.status_code == 200
    return response.content.decode()


def sent_page(client, session):
    return get(client, reverse("signup_sent", args=[session.public_id]))


def test_sent_page_carries_the_hidden_sent_to_lines(client):
    s = make_session()
    html = sent_page(client, s)
    block = re.search(r'<div class="sent-to centred" data-session="([^"]+)" hidden>(.*?)</div>', html, re.S)
    assert block and block.group(1) == s.public_id
    lines = block.group(2)
    assert '<p data-sent-to="We sent the email to {address}."></p>' in lines  # Ruling 307
    fix = f'{reverse("session_detail", args=[s.public_id])}#fix-address'
    assert f'<p>Not your address? <a href="{fix}">Sign up again with the right address</a></p>' in lines


def test_sent_page_loads_the_script_and_keeps_the_rest(client):
    s = make_session()
    html = sent_page(client, s)
    assert SCRIPT.search(html.split("</head>")[0])
    assert html.index("Check your email") < html.index('class="sent-to') < html.index('class="steps card"')
    assert "Open the email we have just sent you." in html
    assert f'<a class="button secondary" href="{reverse("session_detail", args=[s.public_id])}">Back to the session</a>' in html


def test_the_server_never_writes_the_address(client):
    s = make_session()
    client.post(reverse("session_detail", args=[s.public_id]),
                dict(name="Anna", email="anna@gmial.com", adults=1, children=1, website=""))
    assert "gmial" not in sent_page(client, s)


@pytest.mark.parametrize("kind", ["open", "full"])
def test_the_form_names_its_session(client, kind):
    s = make_session(max_people=2)
    if kind == "full":
        make_signup(s, adults=1, children=1)
    html = get(client, reverse("session_detail", args=[s.public_id]))
    assert f'<form method="post" action="#signup" novalidate data-session="{s.public_id}">' in html


def test_the_fix_link_has_nothing_to_fill_once_the_session_has_started(client):
    s = make_session(starts_at=timezone.now() - timedelta(minutes=5))
    html = get(client, reverse("session_detail", args=[s.public_id]) + "#fix-address")
    assert "data-session" not in html and not SCRIPT.search(html)


# --- the script --------------------------------------------------------------------

def js():
    return ADDRESS_JS.read_text(encoding="utf-8")


def test_the_entry_belongs_to_the_tab_and_to_the_session():
    text = js()
    assert '"signup:" + ' in text
    assert "sessionStorage" in text and "localStorage" not in text
    # A storage error (private mode, full quota) is ignored silently.
    for use in ("sessionStorage.setItem", "sessionStorage.getItem", "sessionStorage.removeItem"):
        before = text[: text.index(use)]
        assert before.rfind("try {") > before.rfind("}")


def test_it_is_written_on_submit_and_forgotten_after_errors():
    text = js()
    assert 'addEventListener("submit"' in text
    assert '".errorlist' in text  # a page shown with errors forgets the attempt


def test_the_form_is_filled_through_the_field_values():
    text = js()
    assert 'location.hash === "#fix-address"' in text
    assert 'new Event("input", { bubbles: true })' in text
    assert text.index(".focus();", text.index("#fix-address")) < text.index(".select();")
    assert "history.replaceState(" in text


@needs_node
def test_the_refilled_form_shows_its_hint_then_forgets_the_entry():
    # Ruling 306: the hint for the refilled address at once; the entry has done its work.
    result = in_page("""
        sessionStorage.setItem("signup:abc", JSON.stringify(
            { name: "Anna", email: "anna@gmial.com", adults: "2", children: "3" }));
        sessionStorage.setItem("signup:other", "{}");
        location.hash = "#fix-address";
        load();
        return {
            values: [inputs.name.value, field.value, inputs.adults.value, inputs.children.value],
            focused: field.focused && field.selected, line: line(), spoken,
            entry: sessionStorage.getItem("signup:abc"), other: sessionStorage.getItem("signup:other"),
            hash: location.hash,
        };
    """)
    assert result == {
        "values": ["Anna", "anna@gmial.com", "2", "3"],
        "focused": True,
        "line": "Did you mean anna@gmail.com?",
        "spoken": ["Did you mean anna@gmail.com?"],
        "entry": None,
        "other": "{}",
        "hash": "",
    }


@needs_node
def test_without_the_fix_link_the_form_is_left_as_it_is():
    result = in_page("""
        sessionStorage.setItem("signup:abc", JSON.stringify({ name: "Anna", email: "anna@gmial.com" }));
        load();
        return [field.value, line(), sessionStorage.getItem("signup:abc") !== null];
    """)
    assert result == ["", "", True]


def test_the_address_is_text_not_html():
    text = js()
    assert '.split("{address}")' in text and "strong.textContent = " in text
    assert "innerHTML" not in text and "insertAdjacentHTML" not in text
    assert ".hidden = false" in text


# --- privacy (Rulings 273, 308) -----------------------------------------------------

def test_privacy_page_says_what_the_tab_keeps(client):
    html = get(client, reverse("privacy"))
    cookies = (
        "<p>We only use technical cookies. One remembers your language. The other keeps the forms "
        "secure. We do not use tracking or advertising. These pages load nothing from other servers. "
        "The links to Google Maps and Google Calendar lead to Google; Google only learns of your "
        "visit when you open one.</p>"
    )
    tab = (  # Ruling 308: browsers that restore a closed tab restore its storage too
        "<p>After you sign up, your browser keeps what you typed in the form, in this tab only, "
        "so the next page can show your address and you can correct it. None of it is sent "
        "anywhere.</p>"
    )
    assert f"{cookies}\n{tab}\n" in html
