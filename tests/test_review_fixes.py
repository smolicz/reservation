"""Tests added after the whole-branch review."""
import csv
import io
import threading

import pytest
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.urls import reverse

from signups import services
from signups.models import Session, Signup
from signups.services import ConfirmOutcome
from tests.factories import make_session, make_signup
from tests.test_change_rules import H, confirmed


def at_once(monkeypatch, *calls) -> list:
    """Run the calls in threads, each request inside its transaction while the
    others are too. Returns what each call returned or raised, in order."""
    all_inside = threading.Barrier(len(calls))
    original = Session.places_left

    def slow_places_left(self, exclude=None):
        try:  # hold the transaction open until the other requests are in theirs too
            all_inside.wait(timeout=0.5)
        except threading.BrokenBarrierError:
            pass
        return original(self, exclude=exclude)

    monkeypatch.setattr(Session, "places_left", slow_places_left)
    results = [None] * len(calls)

    def run(index, call):
        try:
            results[index] = call()
        except Exception as exc:  # the failure these tests exist to catch
            results[index] = exc
        finally:
            connection.close()

    threads = [threading.Thread(target=run, args=pair) for pair in enumerate(calls)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def again(signup) -> Signup:
    """The sign-up as another request reads it."""
    return Signup.objects.get(pk=signup.pk)


@pytest.mark.django_db(transaction=True)
def test_simultaneous_confirmations_never_error(monkeypatch):
    s = make_session(max_people=3)
    a = make_signup(s, adults=1, children=2, status=Signup.Status.PENDING)
    b = make_signup(s, adults=1, children=2, status=Signup.Status.PENDING)
    results = at_once(
        monkeypatch,
        lambda: services.confirm_signup(again(a)),
        lambda: services.confirm_signup(again(b)),
    )
    assert sorted(r.value for r in results if isinstance(r, ConfirmOutcome)) == [
        "confirmed", "full",
    ], results
    assert sum(s.headcount()) == 3


@pytest.mark.django_db(transaction=True)
def test_two_cancellations_at_once_move_each_family_once(monkeypatch):
    s = make_session(max_people=4)
    a = make_signup(s, adults=1, children=1)
    b = make_signup(s, adults=1, children=1)
    waiting = [make_signup(s, status=Signup.Status.WAITING, adults=1, children=1) for _ in range(3)]
    results = at_once(
        monkeypatch,
        lambda: services.cancel_signup(again(a)),
        lambda: services.cancel_signup(again(b)),
    )
    assert results == [0, 0]
    assert [again(w).status for w in waiting] == [
        Signup.Status.CONFIRMED, Signup.Status.CONFIRMED, Signup.Status.WAITING,
    ]
    assert sum(s.headcount()) == 4
    assert sorted(m.to[0] for m in mail.outbox) == sorted([waiting[0].email, waiting[1].email])


@pytest.mark.django_db(transaction=True)
def test_a_cancellation_racing_a_confirmation_never_overbooks(monkeypatch):
    s = make_session(max_people=2)
    leaving = make_signup(s, adults=1, children=1)
    waiting = make_signup(s, status=Signup.Status.WAITING, adults=1, children=1)
    pending = make_signup(s, status=Signup.Status.PENDING, adults=1, children=1)
    results = at_once(
        monkeypatch,
        lambda: services.cancel_signup(again(leaving)),
        lambda: services.confirm_signup(again(pending), waiting_list=True),
    )
    assert results == [0, ConfirmOutcome.WAITING]
    assert again(waiting).status == Signup.Status.CONFIRMED  # first in the queue
    assert again(pending).status == Signup.Status.WAITING
    assert sum(s.headcount()) == 2


@pytest.mark.django_db
def test_late_cancellation_cannot_be_erased_by_rejoining_and_cancelling_again():
    s = make_session()
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(5))
    services.rejoin_signup(su, now=s.starts_at - H(4))
    assert not su.late_cancel  # coming back clears it, as the design says
    services.cancel_signup(su, now=s.starts_at - H(3))
    assert su.late_cancel


@pytest.mark.django_db
def test_rejoin_after_an_early_cancellation_counts_as_a_fresh_signup():
    s = make_session()
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(50))
    services.rejoin_signup(su, now=s.starts_at - H(3))
    services.cancel_signup(su, now=s.starts_at - H(2))
    assert not su.late_cancel


@pytest.mark.django_db
def test_email_typed_by_an_organiser_matches_the_member_typing_it_differently(admin_client):
    s = make_session()
    admin_client.post(
        reverse("admin:signups_signup_add"),
        {"session": s.pk, "name": "Anna", "email": "Anna@Example.ch", "adults": 1, "children": 1,
         "status": Signup.Status.CONFIRMED},
    )
    assert Signup.objects.get().email == "anna@example.ch"
    services.request_signup(s, name="Anna", email="anna@example.ch", adults=1, children=1)
    assert s.signups.count() == 1


@pytest.mark.django_db
def test_penalty_csv_opens_cleanly_in_excel(admin_client):
    make_signup(make_session(), name="Müller", no_show=True)
    raw = admin_client.get(reverse("admin:signups_penalties") + "?format=csv").content
    assert raw.startswith(b"\xef\xbb\xbf")  # tells Excel the file is UTF-8
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"))
    assert rows[0] == ["name", "email", "session", "date", "kind"]
    assert rows[1][0] == "Müller"


@pytest.mark.django_db
def test_admin_login_attempts_are_limited(client):
    cache.clear()
    login = reverse("admin:login")
    for _ in range(10):
        assert client.post(login, {"username": "x", "password": "wrong"}).status_code == 200
    assert client.post(login, {"username": "x", "password": "wrong"}).status_code == 429
    assert client.get(login).status_code == 200
    cache.clear()
