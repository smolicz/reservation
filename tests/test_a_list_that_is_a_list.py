"""Round 91, a list that is a list: the compact row on a phone, the home page's series row in
one row, the session page's «Other dates» in one row, the year on a chip only a year or more
away, and the sign-up bar that leaves no band (Rulings 4601-4609; the builder check's 4621-4639
and the main session's 4640-4642 bind over them; built 4660a-).

docs/superpowers/specs/2026-12-17-a-list-that-is-a-list-design.md
"""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from django.template import engines
from django.utils import timezone, translation

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "signups/static/signups"
TEMPLATES = ROOT / "signups/templates/signups"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ZURICH = ZoneInfo("Europe/Zurich")
UTC = ZoneInfo("UTC")


@pytest.fixture(autouse=True)
def zurich(settings):
    settings.TIME_ZONE = "Europe/Zurich"


def at(year, month, day, hour=15, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=ZURICH)


# --- task 1: the year on a chip when it is a year or more away (Rulings 4603, 4627) ---------------

def chip(when, now):
    """What the chip of ``when`` says in English, seen at ``now``, through a template (which
    takes the local time before the filter sees it, Ruling 2952d)."""
    from unittest import mock

    with mock.patch.object(timezone, "now", lambda: now), translation.override("en"):
        return engines["django"].from_string("{% load daywords %}{{ when|chip_date }}").render({"when": when})


def test_a_chip_names_the_year_only_from_the_same_day_next_year_on():
    seen = at(2026, 12, 17, 9)
    assert chip(at(2026, 12, 24), seen) == "Thu 24 Dec"
    assert chip(at(2027, 1, 7), seen) == "Thu 7 Jan"  # next January: «Do 7.1.» (Ruling 4603)
    assert chip(at(2027, 12, 16), seen) == "Thu 16 Dec"  # the day before the same day next year
    assert chip(at(2027, 12, 17), seen) == "Fri 17 Dec 2027"
    assert chip(at(2028, 1, 1), seen) == "Sat 1 Jan 2028"


def test_seen_on_29_february_the_year_starts_on_1_march():
    seen = at(2028, 2, 29, 9)
    assert chip(at(2029, 2, 28), seen) == "Wed 28 Feb"
    assert chip(at(2029, 3, 1), seen) == "Thu 1 Mar 2029"


def test_the_local_date_decides_both_the_day_and_today():
    # 00:30 on 17 December 2027 in Zurich is still the 16th in UTC: the chip's own date is local.
    late = at(2027, 12, 17, 0, 30)
    assert late.astimezone(UTC).day == 16
    assert chip(late.astimezone(UTC), at(2026, 12, 17, 9)) == "Fri 17 Dec 2027"
    # Seen at 00:30 on 17 December 2026 in Zurich (the 16th in UTC), today is the 17th: a date on
    # 16 December 2027 is under a year away.
    early = at(2026, 12, 17, 0, 30).astimezone(UTC)
    assert early.day == 16
    assert chip(at(2027, 12, 16), early) == "Thu 16 Dec"
    # 2952d's New Year's Day: 00:30 on 1 January 2027, under a year away, names no year.
    assert chip(at(2027, 1, 1, 0, 30).astimezone(UTC), at(2026, 12, 17, 9)) == "Fri 1 Jan"
    # Ruling 4660a: a date in an earlier year keeps its year. Chips are only of dates to come
    # (4627), but the sent page's date line may be of a date gone by, and in January «Thu 31 Dec»
    # would read as the coming one.
    assert chip(at(2026, 12, 31), at(2027, 1, 2, 9)) == "Thu 31 Dec 2026"
    assert chip(at(2027, 1, 1), at(2027, 1, 2, 9)) == "Fri 1 Jan"


def test_the_words_and_the_rule_are_where_they_were():
    source = (ROOT / "signups/templatetags/daywords.py").read_text(encoding="utf-8")
    assert 'pgettext("date chip, another year", "D j M Y")' in source
    assert "4603" in source


def test_a_german_chip_next_january_is_short():
    from unittest import mock

    with mock.patch.object(timezone, "now", lambda: at(2026, 12, 17, 9)), translation.override("de"):
        template = engines["django"].from_string("{% load daywords %}{{ when|chip_date }}")
        assert template.render({"when": at(2027, 1, 7)}) == "Do 7.1."
        assert template.render({"when": at(2028, 1, 1)}) == "Sa 1.1.2028"
