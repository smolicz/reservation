from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=2, website="")


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()


def url(s):
    return reverse("session_detail", args=[s.public_id])


def test_home_lists_only_upcoming_live_sessions(client):
    make_session(title="Upcoming")
    make_session(
        title="Past",
        starts_at=timezone.now() - timedelta(days=2),
        ends_at=timezone.now() - timedelta(days=2),
    )
    make_session(title="Called off", cancelled_at=timezone.now())
    body = client.get("/").content.decode()
    assert "Upcoming" in body and "Past" not in body and "Called off" not in body


def test_session_page_shows_rule_and_form(client):
    s = make_session(fee_text="CHF 5")
    body = client.get(url(s)).content.decode()
    assert "CHF 5" in body and "24" in body and 'name="email"' in body


def test_signup_flow_end_to_end(client):
    s = make_session()
    r = client.post(url(s), FORM)
    assert r.status_code == 302 and r.url == reverse("signup_sent", args=[s.public_id])
    assert client.get(r.url).status_code == 200
    su = Signup.objects.get()
    r = client.get(reverse("confirm", args=[su.token]))
    assert r.status_code == 200 and reverse("manage", args=[su.token]) in r.content.decode()
    assert s.headcount() == (1, 2)


def test_confirm_link_opened_twice_shows_same_page(client):
    s = make_session()
    client.post(url(s), FORM)
    su = Signup.objects.get()
    first = client.get(reverse("confirm", args=[su.token]))
    second = client.get(reverse("confirm", args=[su.token]))
    assert first.status_code == second.status_code == 200
    assert s.headcount() == (1, 2)


def test_confirm_when_full_explains_and_does_not_count(client):
    s = make_session(max_people=3)
    make_signup(s, adults=1, children=1)  # FORM's party of three no longer fits
    client.post(url(s), FORM)
    su = Signup.objects.get(email=FORM["email"])
    r = client.get(reverse("confirm", args=[su.token]))
    assert r.status_code == 200 and "data-outcome=\"waiting\"" in r.content.decode()
    su.refresh_from_db()
    assert su.status == Signup.Status.WAITING
    assert s.headcount() == (1, 1)  # the waiting party takes no places


def test_confirm_link_of_a_deregistered_signup_goes_to_manage(client):
    su = make_signup(make_session(), status=Signup.Status.CANCELLED)
    r = client.get(reverse("confirm", args=[su.token]))
    assert r.status_code == 302 and r.url == reverse("manage", args=[su.token])


@pytest.mark.parametrize("adults,children", [(0, 0), (-1, 2), (500, 0), (1, 21)])
def test_nonsense_numbers_rejected(client, adults, children):
    s = make_session()
    r = client.post(url(s), {**FORM, "adults": adults, "children": children})
    assert r.status_code == 200 and Signup.objects.count() == 0


def test_email_failure_shows_message_and_retry_works(client):
    s = make_session()
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        r = client.post(url(s), FORM, HTTP_ACCEPT_LANGUAGE="en")
    assert r.status_code == 200 and "could not send" in r.content.decode().lower()
    assert client.post(url(s), FORM).status_code == 302
    assert Signup.objects.count() == 1 and len(mail.outbox) == 1


def test_honeypot_creates_nothing(client):
    s = make_session()
    assert client.post(url(s), {**FORM, "website": "http://spam"}).status_code == 302
    assert Signup.objects.count() == 0


def test_rate_limit(client):
    s = make_session()
    for i in range(10):
        client.post(url(s), {**FORM, "email": f"p{i}@example.ch"})
    assert client.post(url(s), {**FORM, "email": "p11@example.ch"}).status_code == 429


def test_full_session_shows_the_form_started_and_cancelled_hide_it(client):
    full = make_session(max_people=2)
    make_signup(full)
    assert 'name="email"' in client.get(url(full)).content.decode()
    started = make_session(starts_at=timezone.now() - timedelta(minutes=5))
    off = make_session(cancelled_at=timezone.now())
    for s in (started, off):
        assert 'name="email"' not in client.get(url(s)).content.decode()


def test_posting_to_a_started_session_creates_nothing(client):
    s = make_session(starts_at=timezone.now() - timedelta(minutes=5))
    assert client.post(url(s), FORM).status_code == 200
    assert Signup.objects.count() == 0


def test_unknown_links_are_404(client):
    assert client.get("/s/nope/").status_code == 404
    assert client.get("/c/nope/").status_code == 404
    assert client.get("/m/nope/").status_code == 404


def test_manage_cancel_update_rejoin(client):
    s = make_session()
    su = make_signup(s, adults=1, children=1)
    m = reverse("manage", args=[su.token])
    client.post(m, {"action": "update", "adults": 2, "children": 3})
    assert s.headcount() == (2, 3)
    client.post(m, {"action": "cancel", "confirm": "1"})
    assert s.headcount() == (0, 0)
    client.post(m, {"action": "rejoin"})
    assert s.headcount() == (2, 3)


def test_manage_update_beyond_capacity_keeps_old_numbers(client):
    s = make_session(max_people=3)
    su = make_signup(s, adults=1, children=1)
    r = client.post(reverse("manage", args=[su.token]), {"action": "update", "adults": 2, "children": 2})
    assert r.status_code == 200 and "data-error" in r.content.decode()
    assert s.headcount() == (1, 1)


def test_get_never_cancels(client):
    s = make_session()
    su = make_signup(s)
    client.get(reverse("manage", args=[su.token]) + "?action=cancel")
    su.refresh_from_db()
    assert su.status == Signup.Status.CONFIRMED


def test_late_warning_shown_only_when_it_applies(client):
    s = make_session(starts_at=timezone.now() + timedelta(hours=5))
    old = make_signup(s, confirmed_at=timezone.now() - timedelta(days=3))
    fresh = make_signup(s, confirmed_at=timezone.now())
    assert "data-late-warning" in client.get(reverse("manage", args=[old.token])).content.decode()
    assert "data-late-warning" not in client.get(reverse("manage", args=[fresh.token])).content.decode()


def test_manage_is_read_only_after_start(client):
    s = make_session(starts_at=timezone.now() - timedelta(minutes=1))
    su = make_signup(s)
    m = reverse("manage", args=[su.token])
    assert 'name="action"' not in client.get(m).content.decode()
    client.post(m, {"action": "cancel"})
    su.refresh_from_db()
    assert su.status == Signup.Status.CONFIRMED


def test_names_are_escaped(client):
    s = make_session(title="<script>alert(1)</script>")
    assert "<script>alert(1)" not in client.get(url(s)).content.decode()


@pytest.mark.parametrize("count", [1, 10])
def test_home_uses_a_fixed_number_of_queries(client, django_assert_max_num_queries, count):
    for n in range(count):
        s = make_session(max_people=10, starts_at=timezone.now() + timedelta(days=1 + n))
        make_signup(s, adults=1, children=1)
    # Round 51: one more with a cold cache, the planned looks' list (cached like the appearance).
    with django_assert_max_num_queries(7):
        assert client.get("/").status_code == 200


def test_home_places_left_counts_confirmed_only(client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(title="Counted", max_people=10)
    make_signup(s, adults=2, children=1)
    make_signup(s, adults=3, children=0, status=Signup.Status.PENDING)
    make_signup(s, adults=4, children=0, status=Signup.Status.CANCELLED)
    make_session(title="Unlimited", max_people=None,
                 starts_at=timezone.now() + timedelta(days=9))
    page = client.get("/").content.decode()
    assert "7 places left" in page
    assert page.count("places left") == 1
