from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail
from django.utils import timezone

from signups import services
from signups.models import Signup
from signups.services import NotEnoughPlaces, SignupClosed
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db


def H(n):
    return timedelta(hours=n)


def confirmed(s, hours_before_start, **kw):
    return make_signup(s, confirmed_at=s.starts_at - H(hours_before_start), **kw)


def test_cancel_before_cutoff_is_free():
    s = make_session()
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(25))
    assert su.status == Signup.Status.CANCELLED and not su.late_cancel
    assert s.headcount() == (0, 0)


def test_cancel_inside_cutoff_is_late_but_allowed():
    s = make_session()
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(23))
    assert su.status == Signup.Status.CANCELLED and su.late_cancel


def test_cancel_exactly_at_cutoff_is_late():
    s = make_session()
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.cutoff_at)
    assert su.late_cancel


def test_signup_made_inside_cutoff_is_never_late():
    s = make_session()
    su = confirmed(s, 3)
    services.cancel_signup(su, now=s.starts_at - H(1))
    assert not su.late_cancel


def test_custom_cutoff_hours():
    s = make_session(cutoff_hours=48)
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(30))
    assert su.late_cancel


def test_cancelling_a_pending_signup_is_never_late():
    s = make_session()
    su = make_signup(s, status=Signup.Status.PENDING)
    services.cancel_signup(su, now=s.starts_at - H(1))
    assert su.status == Signup.Status.CANCELLED and not su.late_cancel


def test_cancelling_twice_keeps_the_first_result():
    s = make_session()
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(30))
    services.cancel_signup(su, now=s.starts_at - H(2))
    assert not su.late_cancel


def test_no_cancel_after_start():
    s = make_session()
    su = confirmed(s, 100)
    with pytest.raises(SignupClosed):
        services.cancel_signup(su, now=s.starts_at)


def test_rejoin_clears_late_flag():
    s = make_session()
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(5))
    services.rejoin_signup(su, now=s.starts_at - H(4))
    assert su.status == Signup.Status.CONFIRMED and not su.late_cancel


def test_rejoin_when_full_joins_the_waiting_list():
    s = make_session(max_people=2)
    su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(50))
    make_signup(s, adults=1, children=1)
    assert services.rejoin_signup(su, now=s.starts_at - H(40)) == Signup.Status.WAITING
    assert su.status == Signup.Status.WAITING and su.waiting_since == s.starts_at - H(40)
    assert s.headcount() == (1, 1)


def test_rejoin_does_not_confirm_a_pending_signup():
    s = make_session()
    su = make_signup(s, status=Signup.Status.PENDING)
    services.rejoin_signup(su)
    assert su.status == Signup.Status.PENDING


def test_change_numbers_within_and_beyond_capacity():
    s = make_session(max_people=5)
    su = confirmed(s, 100, adults=1, children=1)
    make_signup(s, adults=1, children=1)
    services.change_numbers(su, 1, 2)  # 3 of 3 available to this party
    with pytest.raises(NotEnoughPlaces):
        services.change_numbers(su, 2, 2)
    services.change_numbers(su, 1, 0)  # lowering always works
    assert su.party_size == 1


def test_change_numbers_allowed_inside_cutoff_but_not_after_start():
    s = make_session()
    su = confirmed(s, 100)
    services.change_numbers(su, 2, 2, now=s.starts_at - H(1))
    with pytest.raises(SignupClosed):
        services.change_numbers(su, 1, 1, now=s.starts_at)


def test_session_changed_clears_late_flags_and_notifies_confirmed_only():
    s = make_session()
    make_signup(s, email="in@example.ch")
    make_signup(s, email="out@example.ch", status=Signup.Status.CANCELLED, late_cancel=True)
    make_signup(s, email="", manual=True)
    assert services.session_changed(s) == 0
    assert [m.to for m in mail.outbox] == [["in@example.ch"]]
    assert not s.signups.filter(late_cancel=True).exists()


def test_session_changed_counts_failed_emails_and_carries_on():
    s = make_session()
    make_signup(s)
    make_signup(s)
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        assert services.session_changed(s) == 2


def test_cancel_session_notifies_and_wipes_penalties():
    s = make_session()
    make_signup(s, email="in@example.ch", no_show=True, arrived_at=timezone.now())
    services.cancel_session(s)
    assert s.is_cancelled and len(mail.outbox) == 1
    assert not s.signups.filter(no_show=True).exists()
    assert not s.signups.filter(arrived_at__isnull=False).exists()  # Ruling 688


def test_cancelling_a_session_twice_sends_one_round_of_emails():
    s = make_session()
    make_signup(s)
    services.cancel_session(s)
    services.cancel_session(s)
    assert len(mail.outbox) == 1
