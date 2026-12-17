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
