"""Lists that fit: the organiser's sessions and sign-ups lists (round 48).

Rulings 743-754 (§2) and 766-781 (§4) of docs/superpowers/specs/2026-12-16-lists-that-fit-design.md.
"""
from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import User
from django.db import connection
from django.db.models import QuerySet
from django.test.utils import CaptureQueriesContext
from django.utils import timezone, translation

from signups.models import Session, Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ZH = ZoneInfo("Europe/Zurich")
CONFIRMED, PENDING, WAITING, CANCELLED = (
    Signup.Status.CONFIRMED, Signup.Status.PENDING, Signup.Status.WAITING, Signup.Status.CANCELLED,
)


def at(days):
    return (timezone.now() + timedelta(days=days)).replace(microsecond=0)


def local(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=ZH)


def every_status(**overrides):
    """One session with a sign-up in each status: 3 adults and 3 children confirmed."""
    s = make_session(**{"title": "Mixed", "max_people": 20, **overrides})
    make_signup(s, adults=2, children=3)
    make_signup(s, adults=1, children=0)
    make_signup(s, adults=1, children=1, status=PENDING)
    make_signup(s, adults=2, children=2, status=WAITING)
    make_signup(s, adults=1, children=4, status=WAITING)
    make_signup(s, adults=5, children=5, status=CANCELLED, cancelled_at=timezone.now())
    return s


# ---- task 1: the shared numbers and the day label (Rulings 744, 773, 775) ----

def test_with_numbers_counts_each_status():
    from signups.organiser import with_numbers

    mixed = every_status()
    empty = make_session(title="Empty")
    rows = {s.pk: s for s in with_numbers(Session.objects.all())}
    got = rows[mixed.pk]
    assert (got.taken, got.adults, got.children, got.pending, got.waiting) == (6, 3, 3, 1, 2)
    got = rows[empty.pk]
    assert (got.taken, got.adults, got.children, got.pending, got.waiting) == (0, 0, 0, 0, 0)
    assert mixed.headcount() == (3, 3)  # the change form's own count agrees


def test_with_numbers_returns_the_queryset_and_costs_one_query():
    from signups.organiser import with_numbers

    every_status()
    every_status(title="Second")
    make_session(title="Third")
    numbers = with_numbers(Session.objects.filter(cancelled_at__isnull=True))
    assert isinstance(numbers, QuerySet)
    with CaptureQueriesContext(connection) as queries:
        assert len(list(numbers)) == 3
    assert len(queries) == 1


@pytest.mark.parametrize("taken, max_people, percent", [
    (0, None, 0),  # no limit
    (7, None, 0),
    (0, 20, 0),
    (13, 20, 65),
    (1, 3, 33),  # rounded down
    (20, 20, 100),
    (6, 4, 100),  # overbooked: never more than full
])
def test_fill_percent(taken, max_people, percent):
    from signups.organiser import fill_percent

    assert fill_percent(SimpleNamespace(taken=taken, max_people=max_people)) == percent


def test_coming_up_keeps_its_numbers_and_its_one_query():
    """The same taken, pending, waiting and percent as before, on the same fixture (Ruling 775)."""
    from signups.templatetags.organiser import coming_up

    boss = User.objects.create_superuser("boss", password="unused")
    every_status()
    full = make_session(title="Full", max_people=4, starts_at=at(8))
    make_signup(full, adults=3, children=3)
    make_signup(full, adults=1, children=0, status=WAITING)
    unlimited = make_session(title="Unlimited", max_people=None, starts_at=at(9))
    make_signup(unlimited, adults=2, children=1)
    make_session(title="Called off", cancelled_at=timezone.now(), starts_at=at(2))
    with CaptureQueriesContext(connection) as queries:
        rows = coming_up(boss)
    assert len(queries) == 1
    assert [(s.title, s.taken, s.pending, s.waiting, s.percent) for s in rows] == [
        ("Mixed", 6, 1, 2, 30), ("Full", 6, 0, 1, 100), ("Unlimited", 3, 0, 0, 0),
    ]
    assert [(s.adults, s.children) for s in rows] == [(3, 3), (3, 3), (2, 1)]  # the shared annotation


def test_coming_up_slices_after_the_annotation():
    from signups.templatetags.organiser import coming_up

    boss = User.objects.create_superuser("boss", password="unused")
    for day in range(1, 5):
        make_signup(make_session(title=f"Day {day}", starts_at=at(day)))
    with CaptureQueriesContext(connection) as queries:
        rows = coming_up(boss, limit=2)
    assert [s.title for s in rows] == ["Day 1", "Day 2"]
    assert len(queries) == 1 and "LIMIT 2" in queries[0]["sql"]


def sess(starts, hours=2, **kw):
    return make_session(starts_at=starts, ends_at=starts + timedelta(hours=hours), **kw)


@pytest.mark.parametrize("starts, english, german", [
    (local(2026, 12, 16, 8, 30), "Happening now", "Läuft gerade"),
    (local(2026, 12, 16, 18, 0), "Today", "Heute"),
    (local(2026, 12, 17, 18, 0), "Tomorrow", "Morgen"),
    (local(2026, 12, 18, 18, 0), "", ""),
])
def test_day_label(starts, english, german):
    from signups.daywords import day_label

    now = local(2026, 12, 16, 9, 0)
    session = sess(starts)
    with translation.override("en"):
        assert day_label(session, now) == english
    with translation.override("de"):
        assert day_label(session, now) == german


def test_day_label_is_empty_for_a_cancelled_or_ended_session():
    from signups.daywords import day_label

    now = local(2026, 12, 16, 9, 0)
    with translation.override("en"):
        assert day_label(sess(local(2026, 12, 16, 18, 0), cancelled_at=now), now) == ""
        assert day_label(sess(local(2026, 12, 16, 8, 30), cancelled_at=now), now) == ""
        assert day_label(sess(local(2026, 12, 16, 6, 0)), now) == ""  # over at 8:00


def test_the_day_word_tag_says_what_day_label_says(monkeypatch):
    from signups.templatetags import daywords as tag

    session = make_session()
    seen = []
    monkeypatch.setattr(tag, "day_label", lambda s, now: seen.append((s, now)) or "[label]")
    assert tag.day_word(session) == "[label]"
    assert seen and seen[0][0] is session
