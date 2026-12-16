"""A session that has taken place says so and points on (Rulings 277–278)."""
import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from signups.views import _session_state
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
OVER = "This session has taken place."
CLOSED = "Sign-up for this session is closed."
WAY_ON = '<p class="way-on"><a href="/">See upcoming sessions</a></p>'


def page(client, session):
    response = client.get(reverse("session_detail", args=[session.public_id]), **EN)
    assert response.status_code == 200
    return response.content.decode()


def ended(**overrides):
    now = timezone.now()
    return make_session(starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1), **overrides)


def running(**overrides):
    now = timezone.now()
    return make_session(starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(hours=1), **overrides)


def test_state_is_over_once_the_session_has_ended():
    s = ended()
    assert _session_state(s, timezone.now()) == "over"
    assert _session_state(s, s.ends_at) == "over"  # ends_at <= now
    assert _session_state(s, s.ends_at - timedelta(seconds=1)) == "closed"
    assert _session_state(s, s.starts_at - timedelta(seconds=1)) == "open"


def test_cancelled_comes_before_over():
    assert _session_state(ended(cancelled_at=timezone.now()), timezone.now()) == "cancelled"


def test_over_page_says_so_and_points_to_the_coming_sessions(client):
    s = ended(max_people=10, description="Bring a snack.")
    make_signup(s)
    html = page(client, s)
    notice = re.search(r'<p class="notice">(.*?)</p>', html, re.S).group(1)
    assert OVER in notice and "<svg" in notice
    assert html.index(OVER) < html.index(WAY_ON)
    assert CLOSED not in html
    assert "cal-link" not in html and "Add to calendar" not in html
    assert 'class="capacity"' not in html and "places taken" not in html
    assert "<form method=\"post\" novalidate>" not in html and 'name="email"' not in html
    # The facts and the description stay.
    assert 'class="facts"' in html and "Bring a snack." in html


def test_over_page_keeps_its_picture_without_the_cancelled_look(client):
    from tests.factories import make_picture

    s = ended()
    make_picture(s)
    html = page(client, s)
    assert 'class="session-hero"' in html and "is-cancelled" not in html


def test_running_session_keeps_the_closed_notice_and_the_calendar_link(client):
    s = running(max_people=10)
    html = page(client, s)
    assert CLOSED in html and OVER not in html
    assert 'class="cal-link"' in html and 'class="capacity"' in html
    assert "way-on" not in html


def test_cancelled_session_points_to_the_coming_sessions(client):
    html = page(client, make_session(cancelled_at=timezone.now()))
    assert "This session has been cancelled." in html
    assert html.index("This session has been cancelled.") < html.index(WAY_ON)
    assert OVER not in html


def test_open_session_has_no_way_on_link(client):
    assert "way-on" not in page(client, make_session())
