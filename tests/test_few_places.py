"""Polish after round 40: few places left, and row text that wraps well (Rulings 580-582)."""
import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.utils import timezone

from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
SITE_CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"


def a_session(max_people, taken):
    starts = (timezone.now() + timedelta(days=3)).replace(microsecond=0)
    session = make_session(title="Crafts", starts_at=starts, ends_at=starts + timedelta(hours=2),
                           max_people=max_people)
    if taken:
        make_signup(session, adults=1, children=taken - 1)
    return session


def places_chip(client):
    html = client.get("/", **EN).content.decode()
    found = re.search(r'<span class="(chip [^"]*)"><svg.*?</svg>([^<]*)</span>', html, re.S)
    return found.group(1), found.group(2)


@pytest.mark.parametrize("max_people, taken, cls, text", [
    (10, 0, "chip chip-ok", "10 places left"),
    (10, 6, "chip chip-ok", "4 places left"),
    (10, 7, "chip chip-wait", "3 places left"),  # Ruling 580: a family of four no longer fits
    (10, 9, "chip chip-wait", "1 place left"),
    (3, 0, "chip chip-wait", "3 places left"),
])
def test_few_places_left_turn_the_chip_amber(client, max_people, taken, cls, text):
    a_session(max_people, taken)
    assert places_chip(client) == (cls, text)


def test_few_places_keep_the_people_icon_not_the_clock(client):
    """Ruling 581: the colour says «soon gone», the icon still says «places»: the clock stays
    the full session's (waiting list)."""
    a_session(10, 8)
    html = client.get("/", **EN).content.decode()
    chip = re.search(r'<span class="chip chip-wait">(.*?)</span>', html, re.S).group(1)
    users = (Path(__file__).resolve().parent.parent / "signups/templates/signups/icons/users.svg").read_text().strip()
    assert chip.startswith(users) and chip.endswith("2 places left")


def test_a_full_session_is_unchanged(client):
    a_session(2, 2)
    html = client.get("/", **EN).content.decode()
    assert '<span class="chip chip-wait">' in html and "Full, waiting list open" in html


def test_the_row_text_wraps_without_a_lone_last_word():
    """Ruling 582: titles and places in a row («Kirchgemeindehaus, Saal / 2») wrap like
    paragraphs do already: text-wrap: pretty, inherited by the title and the meta lines."""
    css = SITE_CSS.read_text()
    rule = re.search(r"^\.session-text \{([^}]*)\}", css, re.M).group(1)
    assert "text-wrap: pretty;" in rule
