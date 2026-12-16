"""Round 56, «My sign-ups»: the limits and the query (Rulings 1205, 1211-1213, 1221)."""
import hashlib
import hmac
from datetime import timedelta
from unittest import mock

import pytest
from django.core.cache import caches
from django.db import connection
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from signups import ratelimit
from signups.mine import MOST, address_key, coming_signups
from signups.models import Signup
from tests.factories import make_session, make_signup

ANNA = "anna@example.ch"


def request_from(address="203.0.113.5"):
    return RequestFactory().post("/my/", REMOTE_ADDR=address)


# --- the limits (Ruling 1221) ------------------------------------------------------------------

def test_allow_key_counts_each_key_up_to_its_limit():
    assert [ratelimit.allow_key("test:a", 3, 60) for _ in range(4)] == [True, True, True, False]
    assert ratelimit.allow_key("test:b", 3, 60)  # another key counts on its own


def test_allow_key_starts_again_when_the_count_ran_out_in_between():
    with mock.patch.object(ratelimit.cache, "incr", side_effect=ValueError):
        assert ratelimit.allow_key("test:c", 1, 60)


def test_allow_is_allow_key_with_the_scope_and_the_device_address():
    with mock.patch.object(ratelimit, "allow_key", return_value=False) as allow_key:
        assert ratelimit.allow(request_from(), limit=7, window=99, scope="my") is False
    allow_key.assert_called_once_with("ratelimit:my:203.0.113.5", 7, 99)


def test_allow_keeps_its_behaviour():
    device = request_from()
    assert [ratelimit.allow(device, limit=2) for _ in range(3)] == [True, True, False]
    assert ratelimit.allow(request_from("203.0.113.6"), limit=2)  # another device
    assert ratelimit.allow(device, limit=2, scope="my")  # another scope
    assert ratelimit.allow.__defaults__ == (10, ratelimit.SIGNUP_WINDOW, "signup")


# --- the address's key (Ruling 1221) -----------------------------------------------------------

def test_the_address_key_is_an_hmac_with_the_secret_not_the_address(settings):
    key = address_key(ANNA)
    assert "anna" not in key and "example" not in key
    assert key == hmac.new(settings.SECRET_KEY.encode(), ANNA.encode(), hashlib.sha256).hexdigest()
    assert key != hashlib.sha256(ANNA.encode()).hexdigest()  # a plain hash can be guessed
    settings.SECRET_KEY = "another-secret"
    assert address_key(ANNA) != key


def test_the_address_key_is_stable_and_follows_the_stored_spelling():
    assert address_key(ANNA) == address_key(ANNA) == address_key("  Anna@Example.CH ")
    assert address_key(ANNA) != address_key("bob@example.ch")


# --- the query (Rulings 1205, 1211-1213) -------------------------------------------------------

def in_days(days, **values):
    return make_session(starts_at=(timezone.now() + timedelta(days=days)).replace(microsecond=0), **values)


def anna_in(session, **values):
    return make_signup(session, email=ANNA, **values)


@pytest.mark.django_db
def test_confirmed_waiting_and_pending_sign_ups_are_listed():
    confirmed = anna_in(in_days(1))
    waiting = anna_in(in_days(2), status=Signup.Status.WAITING)
    pending = anna_in(in_days(3), status=Signup.Status.PENDING)
    assert coming_signups(ANNA, timezone.now()) == ([confirmed, waiting, pending], 0)


@pytest.mark.django_db
def test_cancelled_sign_ups_and_called_off_started_past_and_example_sessions_are_left_out():
    now = timezone.now()
    kept = anna_in(in_days(5))
    anna_in(in_days(1), status=Signup.Status.CANCELLED, cancelled_at=now)
    anna_in(in_days(2, cancelled_at=now))  # called off
    anna_in(make_session(starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(hours=1)))
    anna_in(make_session(starts_at=now - timedelta(days=2), ends_at=now - timedelta(days=2) + timedelta(hours=2)))
    anna_in(in_days(3, is_example=True))
    make_signup(in_days(4), email="bob@example.ch")
    assert coming_signups(ANNA, now) == ([kept], 0)


@pytest.mark.django_db
def test_a_session_starting_now_has_started():
    """Ruling 1213: «still to come» means not started (Session.has_started)."""
    session = in_days(1)
    anna_in(session)
    assert coming_signups(ANNA, session.starts_at) == ([], 0)
    assert coming_signups(ANNA, session.starts_at - timedelta(seconds=1))[0] != []


@pytest.mark.django_db
def test_the_address_is_matched_as_stored_whatever_its_case_and_spaces():
    signup = make_signup(in_days(1), email="  Anna@Example.CH ")
    assert Signup.objects.get().email == ANNA
    assert coming_signups(" ANNA@example.ch  ", timezone.now()) == ([signup], 0)
    assert coming_signups("anna@example.c", timezone.now()) == ([], 0)


@pytest.mark.django_db
def test_the_order_is_by_the_sessions_start_then_the_key():
    later = anna_in(in_days(9))
    first = anna_in(in_days(1))
    same_start = in_days(4).starts_at
    middle_a = anna_in(make_session(starts_at=same_start))
    middle_b = anna_in(make_session(starts_at=same_start))
    assert coming_signups(ANNA, timezone.now()) == ([first, middle_a, middle_b, later], 0)


@pytest.mark.django_db
def test_no_sign_ups_give_an_empty_list():
    assert coming_signups(ANNA, timezone.now()) == ([], 0)


@pytest.mark.django_db
def test_one_query_with_the_session_and_at_most_31_rows():
    for days in range(1, MOST + 1):
        anna_in(in_days(days))
    with CaptureQueriesContext(connection) as queries:
        signups, more = coming_signups(ANNA, timezone.now())
        titles = [signup.session.title for signup in signups]  # no query per row
    assert MOST == 30 and len(signups) == 30 and len(titles) == 30 and more == 0
    assert len(queries) == 1 and "LIMIT 31" in queries[0]["sql"]


@pytest.mark.django_db
def test_more_than_30_give_the_first_30_and_how_many_more():
    """Ruling 1240a: past 30, one COUNT gives the number the email's last line names."""
    signups = [anna_in(in_days(days)) for days in range(1, MOST + 3)]
    with CaptureQueriesContext(connection) as queries:
        listed, more = coming_signups(ANNA, timezone.now())
    assert listed == signups[:30] and more == 2
    assert len(queries) == 2 and "COUNT" in queries[1]["sql"].upper()


# --- after the code review (Rulings 1242-1245) -------------------------------------------------

def test_the_limits_count_in_a_cache_of_their_own(settings):
    """Ruling 1242: a flood of other keys in Django's default cache (300 entries) once pushed
    an address's count out, and the address could be mailed again."""
    from django.core.cache import cache as default

    assert settings.CACHES["ratelimit"]["OPTIONS"]["MAX_ENTRIES"] >= 50000
    assert isinstance(caches["ratelimit"], ratelimit.ForgettingCache)
    assert [ratelimit.allow_key("ratelimit:my-address:victim", 3, 3600) for _ in range(3)] == [True] * 3
    for n in range(1000):
        default.set(f"junk:{n}", n)
    for n in range(1000):
        ratelimit.allow_key(f"ratelimit:my-address:junk{n}", 3, 3600)
    assert ratelimit.allow_key("ratelimit:my-address:victim", 3, 3600) is False


@pytest.mark.parametrize(
    ("address", "device"),
    [
        ("203.0.113.5", "203.0.113.5"),
        ("2001:db8:1:2:aaaa:bbbb:cccc:dddd", "2001:db8:1:2::/64"),
        ("2001:db8:1:2::1", "2001:db8:1:2::/64"),
        ("::ffff:203.0.113.5", "203.0.113.5"),
        ("not an address", "not an address"),
    ],
    ids=["ipv4", "ipv6", "ipv6-same-64", "ipv4-mapped", "other"],
)
def test_an_ipv6_device_is_its_64_network(address, device):
    """Ruling 1242: a /64 is one household or one phone; changing the rest is no new device."""
    assert ratelimit.client_address(request_from(address)) == device


def test_addresses_of_one_64_share_their_limit():
    one, other = request_from("2001:db8:1:2::1"), request_from("2001:db8:1:2:ffff::9")
    assert [ratelimit.allow(one, limit=2), ratelimit.allow(other, limit=2), ratelimit.allow(one, limit=2)] == [
        True, True, False,
    ]
    assert ratelimit.allow(request_from("2001:db8:1:3::1"), limit=2)  # the next /64 is another device


def test_the_proxys_address_is_read_the_same_way(settings):
    settings.TRUST_PROXY = True
    request = RequestFactory().post("/my/", REMOTE_ADDR="10.0.0.1", HTTP_X_FORWARDED_FOR="2001:db8::5, 10.0.0.1")
    assert ratelimit.client_address(request) == "2001:db8::/64"


def test_counts_past_their_time_are_deleted_not_only_skipped():
    """Ruling 1244: LocMemCache drops an expired entry only when it is read again or the cache is
    full; the rate limits' cache deletes them, at most once a minute."""
    store = caches["ratelimit"]
    ratelimit.allow_key("ratelimit:my:203.0.113.5", 10, 3600)
    ratelimit.allow_key("ratelimit:my:203.0.113.6", 10, 1)
    later = __import__("time").time() + 5
    store._swept = 0.0
    assert store.sweep(later) == 1
    assert [key for key in store._cache if "203.0.113" in key] == [store.make_and_validate_key("ratelimit:my:203.0.113.5")]
    assert store.sweep(later + 30) == 0  # within the minute: not again
    store._swept = 0.0
    assert store.sweep(later + 3600) == 1 and not store._cache


@pytest.mark.django_db
def test_every_request_gives_the_sweep_a_chance(client):
    store = caches["ratelimit"]
    with mock.patch.object(type(store), "sweep", autospec=True, return_value=0) as sweep:
        client.get("/")
        client.get("/privacy/")
    assert sweep.call_count == 2


@pytest.mark.django_db
def test_the_more_line_never_counts_below_none():
    """Ruling 1243: a sign-up cancelled between the two reads once gave «-1 more»."""
    for _ in range(MOST + 1):
        make_signup(make_session(), email=ANNA)
    with mock.patch("django.db.models.query.QuerySet.count", return_value=MOST - 1):
        rows, more = coming_signups(ANNA, timezone.now())
    assert len(rows) == MOST and more == 0
