from datetime import timedelta

import pytest
from django.db import IntegrityError
from django.utils import timezone

from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db


def test_cutoff_is_24_hours_before_start():
    s = make_session()
    assert s.cutoff_at == s.starts_at - timedelta(hours=24)


def test_headcount_counts_only_confirmed():
    s = make_session()
    make_signup(s, adults=2, children=3)
    make_signup(s, adults=1, children=1, status=Signup.Status.PENDING)
    make_signup(s, adults=1, children=1, status=Signup.Status.CANCELLED)
    assert s.headcount() == (2, 3)


def test_places_left():
    assert make_session().places_left() is None
    s = make_session(max_people=10)
    a = make_signup(s, adults=2, children=2)
    assert s.places_left() == 6
    assert s.places_left(exclude=a) == 10
    make_signup(s, adults=10, children=0, manual=True)
    assert s.places_left() == 0


def test_open_states():
    s = make_session()
    assert s.is_open()
    assert not s.is_open(now=s.starts_at)
    s.cancelled_at = timezone.now()
    assert not s.is_open()


def test_same_email_twice_in_one_session_is_rejected():
    s = make_session()
    make_signup(s, email="a@example.ch")
    with pytest.raises(IntegrityError):
        make_signup(s, email="a@example.ch")


def test_blank_emails_do_not_collide():
    s = make_session()
    make_signup(s, email="", manual=True)
    make_signup(s, email="", manual=True)


def test_tokens_are_long_and_unique():
    s = make_session()
    a, b = make_signup(s), make_signup(s)
    assert a.token != b.token and len(a.token) >= 40
