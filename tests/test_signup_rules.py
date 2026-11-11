import pytest
from django.core import mail
from django.utils import timezone

from signups import services
from signups.models import Signup
from signups.services import ConfirmOutcome, SignupClosed
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DATA = dict(name="Anna", email="anna@example.ch", adults=1, children=2)


def test_new_signup_is_pending_and_sends_one_email():
    s = make_session()
    su, created = services.request_signup(s, **DATA)
    assert created and su.status == Signup.Status.PENDING
    assert s.headcount() == (0, 0)
    assert len(mail.outbox) == 1


def test_same_email_typed_differently_is_one_signup():
    s = make_session()
    a, _ = services.request_signup(s, **DATA)
    b, created = services.request_signup(s, **{**DATA, "email": " Anna@Example.CH "})
    assert a.pk == b.pk and not created
    assert s.signups.count() == 1


def test_repeat_while_pending_updates_numbers_and_resends_confirm():
    s = make_session()
    services.request_signup(s, **DATA)
    su, _ = services.request_signup(s, **{**DATA, "children": 3})
    assert su.children == 3 and len(mail.outbox) == 2


def test_repeat_after_confirm_sends_manage_link_and_changes_nothing():
    s = make_session()
    su, _ = services.request_signup(s, **DATA)
    services.confirm_signup(su)
    again, _ = services.request_signup(s, **{**DATA, "children": 9})
    assert again.children == 2
    assert f"/m/{su.token}/" in mail.outbox[-1].body


def test_signup_refused_after_start():
    s = make_session()
    with pytest.raises(SignupClosed):
        services.request_signup(s, now=s.starts_at, **DATA)


def test_signup_refused_when_session_cancelled():
    s = make_session(cancelled_at=timezone.now())
    with pytest.raises(SignupClosed):
        services.request_signup(s, **DATA)


def test_confirm_counts_once_even_if_link_opened_twice():
    s = make_session()
    su, _ = services.request_signup(s, **DATA)
    assert services.confirm_signup(su) is ConfirmOutcome.CONFIRMED
    su.refresh_from_db()
    assert services.confirm_signup(su) is ConfirmOutcome.ALREADY_CONFIRMED
    assert s.headcount() == (1, 2)


def test_confirm_refused_when_party_does_not_fit():
    s = make_session(max_people=4)
    make_signup(s, adults=1, children=1)
    su, _ = services.request_signup(s, **DATA)  # party of 3, 2 left
    assert services.confirm_signup(su) is ConfirmOutcome.FULL
    su.refresh_from_db()
    assert su.status == Signup.Status.PENDING


def test_two_parties_for_the_last_places_only_one_gets_in():
    s = make_session(max_people=3)
    a, _ = services.request_signup(s, **DATA)
    b, _ = services.request_signup(s, **{**DATA, "email": "b@example.ch"})
    assert services.confirm_signup(a) is ConfirmOutcome.CONFIRMED
    assert services.confirm_signup(b) is ConfirmOutcome.FULL
    assert sum(s.headcount()) == 3


def test_confirm_uses_stored_state_not_a_stale_copy():
    s = make_session()
    su, _ = services.request_signup(s, **DATA)
    stale = Signup.objects.get(pk=su.pk)
    services.confirm_signup(su)
    assert services.confirm_signup(stale) is ConfirmOutcome.ALREADY_CONFIRMED


def test_confirm_after_start_is_closed():
    s = make_session()
    su, _ = services.request_signup(s, **DATA)
    assert services.confirm_signup(su, now=s.starts_at) is ConfirmOutcome.CLOSED
