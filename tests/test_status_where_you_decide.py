"""Round 90, the status where you decide: round 80's status language on the session page and the
organisers' pages (Rulings 4501-4542, 4560a-)."""
import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.urls import reverse
from django.utils import timezone

from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "signups/templates/signups"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def source(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


def page(client, session) -> str:
    return client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()


def a_session(max_people=10, taken=0, **values):
    session = make_session(max_people=max_people, **values)
    if taken:
        make_signup(session, adults=taken, children=0)
    return session


# --- one partial for the chip (Rulings 4501, 4521) -----------------------------------------------

CHAIN = re.compile(r"\{% if places_left == 0 %\}.*?\{% endif %\}", re.S)


def test_the_room_chip_is_one_partial_without_a_trailing_newline():
    partial = source("_room_chip.html")
    assert partial.startswith("{% load i18n %}{% if places_left == 0 %}\n        <span class=\"chip chip-wait\">")
    assert partial.endswith("\n        {% endif %}") and not partial.endswith("\n")
    assert CHAIN.fullmatch(partial[len("{% load i18n %}"):])


def test_the_home_pages_chips_include_it_with_their_indentation():
    chips = source("_session_chips.html")
    assert "places_left == 0" not in chips and "place left" not in chips
    assert '{% endif %}\n        {% include "signups/_room_chip.html" %}\n        </span>\n        {% endif %}' in chips


# --- the chip on the session page (Rulings 4501, 4521, 4530, 4531) -------------------------------

ROOM_CHIP = re.compile(r'<p class="room-chip">\n        <span class="(chip [^"]+)">(<svg .*?</svg>)([^<]*)</span>\n        </p>')


def before_signup(html: str) -> str:
    """From the facts to the sign-up card or, without one, to «More sessions» (whose rows have chips)."""
    start = html.index('<div class="before-signup">')
    ends = [html.find(mark, start) for mark in ('<section class="card" id="signup"', '<section class="more-sessions"')]
    return html[start:min([end for end in ends if end != -1] or [len(html)])]


def card(html: str) -> str:
    start = html.index('<section class="card" id="signup"')
    return html[start:html.index("</section>", start)]


@pytest.mark.parametrize("taken, chip, words", [
    (0, "chip chip-free", "10 places left"), (6, "chip chip-free", "4 places left"),
    (7, "chip chip-few", "3 places left"), (9, "chip chip-few", "1 place left"),
])
def test_an_open_session_shows_the_chip_under_the_facts_and_in_the_card(client, taken, chip, words):
    html = page(client, a_session(10, taken))
    found = ROOM_CHIP.findall(html)
    assert [(cls, text) for cls, _icon, text in found] == [(chip, words), (chip, words)]
    # Under the facts, outside them, right before the calendar link (Ruling 4521).
    facts_end = html.index("</dl>\n</div>\n\n", html.index('<div class="facts">')) + len("</dl>\n</div>\n\n")
    assert ROOM_CHIP.match(html, facts_end)
    assert html.index('<p class="add-to-calendar">') == ROOM_CHIP.match(html, facts_end).end() + 1
    # In the card, right under «Sign up», in place of the grey hint.
    assert re.search(r'<h2 id="signup-heading">Sign up</h2>\s*<p class="room-chip">', card(html))
    assert '<p class="hint">' + words not in html


def test_a_full_session_shows_the_violet_chip_under_the_facts_and_none_in_the_card(client):
    html = page(client, a_session(4, 4))
    found = ROOM_CHIP.findall(html)
    assert [(cls, text) for cls, _icon, text in found] == [("chip chip-wait", "Full, waiting list open")]
    assert ROOM_CHIP.search(before_signup(html))
    assert "room-chip" not in card(html) and "Full, waiting list open" not in card(html)
    assert "This session is full." in card(html)  # round 89's paragraph says it in words


@pytest.mark.parametrize("values", [
    {"max_people": None},
    {"starts_at": timezone.now() - timedelta(minutes=30)},  # closed: under way
    {"starts_at": timezone.now() - timedelta(hours=3)},  # over
    {"cancelled_at": timezone.now()},
], ids=["no maximum", "closed", "over", "called off"])
def test_no_chip_without_a_maximum_or_when_sign_up_is_over(client, values):
    session = make_session(**{"max_people": 10, **values})
    html = page(client, session)
    assert "room-chip" not in html and 'class="chip ' not in before_signup(html)


def test_no_day_word_and_no_example_on_the_session_pages_chip(client):
    tonight = timezone.localtime() + timedelta(hours=2)
    html = page(client, a_session(10, 9, starts_at=tonight, is_example=True))
    chips = re.findall(r'<p class="room-chip">(.*?)</p>', html, re.S)
    assert len(chips) == 2 and all("chip-soon" not in chip and "chip-neutral" not in chip for chip in chips)


def test_the_editors_preview_shows_both_chips(admin_client):
    html = admin_client.get("/admin/theming/appearance/preview/", {"page": "session"}, **EN).content.decode()
    found = ROOM_CHIP.findall(html)
    assert [(cls, text) for cls, _icon, text in found] == [("chip chip-free", "7 places left")] * 2


def test_the_chips_spacing_is_in_status_css():
    from tests.test_status_chips import declarations

    assert declarations(".room-chip") == {"margin": "-.75rem 0 1.75rem"}
    assert declarations("#signup .room-chip") == {"margin": ".75rem 0 1rem"}
