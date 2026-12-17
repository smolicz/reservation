"""The people on the confirm and manage pages, counted in words (Ruling 275)."""
import re

import pytest
from django.urls import reverse

from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
WAITING = Signup.Status.WAITING


def get(client, name, signup, lang=EN):
    response = client.get(reverse(name, args=[signup.token]), **lang)
    assert response.status_code == 200
    return response.content.decode()


def party(html):
    """The people line of the confirm page's card."""
    return re.search(r'<p class="party">.*?<span>(.*?)</span></p>', html, re.S).group(1)


def status_lines(html):
    """The paragraphs in the manage page's status block, in order."""
    block = re.search(r'<div class="status">(.*?)</div>', html, re.S).group(1)
    return re.findall(r"<p>(.*?)</p>", block, re.S)


COUNTS = [
    (1, 1, "1 adult ·\u00a01 child"),  # the dot keeps what follows (Ruling 2930)
    (2, 3, "2 adults ·\u00a03 children"),
    (2, 0, "2 adults"),
    (0, 3, "3 children"),
    (0, 1, "1 child"),
]


# 0 and 0 (only an organiser can save that) always fits, so it never waits.
@pytest.mark.parametrize(
    "status, adults, children, words",
    [(Signup.Status.CONFIRMED, *c) for c in [*COUNTS, (0, 0, "0 people")]]
    + [(WAITING, *c) for c in COUNTS],
)
def test_confirm_page_counts_in_words(client, status, adults, children, words):
    s = make_session(max_people=5 if status == WAITING else None)
    if status == WAITING:
        make_signup(s, adults=5, children=0)  # every place is taken
    signup = make_signup(s, adults=adults, children=children, status=status)
    html = get(client, "confirm", signup)
    assert ('data-outcome="waiting"' in html) == (status == WAITING)
    assert party(html) == words
    assert "Adults:" not in html and "Children:" not in html


@pytest.mark.parametrize(
    "adults, children, words",
    [(1, 2, "1 adult ·\u00a02 children"), (2, 0, "2 adults"), (0, 3, "3 children"), (0, 0, "0 people")],
)
@pytest.mark.parametrize("status", [Signup.Status.CONFIRMED, WAITING])
def test_manage_page_puts_the_name_above_the_words(client, adults, children, words, status):
    signup = make_signup(make_session(), name="Test Familie", adults=adults, children=children, status=status)
    html = get(client, "manage", signup)
    lines = status_lines(html)
    assert lines[:2] == ["Test Familie", words]
    assert "—" not in html.split('<div class="status">', 1)[1].split("</div>", 1)[0]
    assert "Adults:" not in html


def test_the_name_is_escaped(client):
    signup = make_signup(make_session(), name="<b>Anna</b>")
    assert status_lines(get(client, "manage", signup))[0] == "&lt;b&gt;Anna&lt;/b&gt;"


def test_words_in_german(client, settings):
    settings.LANGUAGE_CODE = "de"
    one = make_signup(make_session(), name="Test Familie", adults=1, children=1)
    assert party(get(client, "confirm", one, DE)) == "1 Erwachsener ·\u00a01 Kind"
    assert status_lines(get(client, "manage", one, DE))[:2] == ["Test Familie", "1 Erwachsener ·\u00a01 Kind"]
    two = make_signup(make_session(), adults=2, children=0)
    assert party(get(client, "confirm", two, DE)) == "2 Erwachsene"
    three = make_signup(make_session(), adults=0, children=3)
    assert party(get(client, "confirm", three, DE)) == "3 Kinder"
    none = make_signup(make_session(), adults=0, children=0)
    assert party(get(client, "confirm", none, DE)) == "0 Personen"
