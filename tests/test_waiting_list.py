"""The waiting list (round 5): who waits, who moves up, and the emails they get."""
import logging
from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail
from django.utils import timezone

from modules.payments import PayOnArrival, PaymentProvider
from signups import messages, services
from signups.models import Signup
from signups.services import ConfirmOutcome, NotEnoughPlaces, SignupClosed
from tests.factories import make_session, make_signup
from tests.test_change_rules import H, confirmed

pytestmark = pytest.mark.django_db

PENDING = Signup.Status.PENDING
CONFIRMED = Signup.Status.CONFIRMED
WAITING = Signup.Status.WAITING
CANCELLED = Signup.Status.CANCELLED

FULL_LINE = "The session is full at the moment. When you confirm, you are put on the waiting list."
# With places left, too few for the party, the email says so, not «full» (Ruling 4561g).
TOO_FEW_LINE = ("Not enough places are left for your party at the moment. When you confirm, you are put on "
                "the waiting list.")


@pytest.fixture(autouse=True)
def english(settings):
    settings.LANGUAGE_CODE = "en"


class OnlinePayments(PaymentProvider):
    """Takes payment online: nobody may get a place without paying."""

    def checkout_url(self, signup, return_url):
        return "https://pay.example/checkout"


class OldPayments:
    """A module written before the waiting list, not built on PaymentProvider."""

    def checkout_url(self, signup, return_url):
        return None


def status_of(signup) -> str:
    signup.refresh_from_db()
    return signup.status


def free_one_place_quietly(signup):
    """Make room without going through the services, so nothing moves up by itself."""
    Signup.objects.filter(pk=signup.pk).update(adults=signup.adults - 1)


def recipients():
    return [m.to for m in mail.outbox]


# ---- The model ----

def test_payment_modules_say_whether_people_move_up():
    assert PaymentProvider.moves_up_waiting_list is False
    assert PayOnArrival.moves_up_waiting_list is True
    assert services.moves_up_automatically() is True


def test_position_is_only_for_waiting_signups(django_assert_num_queries):
    s = make_session(max_people=2)
    taken = make_signup(s, adults=1, children=1)
    first = make_signup(s, status=WAITING)
    second = make_signup(s, status=WAITING)
    assert first.waiting_since is not None  # the factory sets it
    assert taken.position() is None
    assert make_signup(s, status=PENDING).position() is None
    with django_assert_num_queries(1):
        assert second.position() == 2
    assert first.position() == 1


# ---- Confirming ----

def test_confirm_gives_a_place_when_the_party_fits():
    s = make_session(max_people=4)
    su = make_signup(s, status=PENDING, adults=1, children=1)
    assert services.confirm_signup(su, waiting_list=True) is ConfirmOutcome.CONFIRMED
    assert status_of(su) == CONFIRMED and su.waiting_since is None
    assert su.position() is None


def test_party_that_does_not_fit_joins_the_waiting_list():
    s = make_session(max_people=4)
    make_signup(s, adults=2, children=2)
    first = make_signup(s, status=PENDING, adults=1, children=1)
    second = make_signup(s, status=PENDING, adults=1, children=0)
    now = timezone.now()
    assert services.confirm_signup(first, now, waiting_list=True) is ConfirmOutcome.WAITING
    assert services.confirm_signup(second, now + H(1), waiting_list=True) is ConfirmOutcome.WAITING
    assert status_of(first) == WAITING and first.waiting_since == now
    assert (first.position(), second.position()) == (1, 2)
    assert s.headcount() == (2, 2)  # waiting families take no places


def test_without_the_flag_a_party_that_does_not_fit_is_full():
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    su = make_signup(s, status=PENDING)
    assert services.confirm_signup(su) is ConfirmOutcome.FULL
    assert status_of(su) == PENDING and su.waiting_since is None


def test_party_bigger_than_the_session_never_waits():
    s = make_session(max_people=4)
    su = make_signup(s, status=PENDING, adults=2, children=3)
    assert services.confirm_signup(su, waiting_list=True) is ConfirmOutcome.FULL
    assert status_of(su) == PENDING and su.waiting_since is None


@pytest.mark.parametrize("flag", [True, False])
def test_opening_the_link_again_while_waiting_keeps_the_place_in_the_queue(flag):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    su = make_signup(s, status=PENDING)
    services.confirm_signup(su, waiting_list=True)
    since = su.waiting_since
    later = timezone.now() + H(1)
    assert services.confirm_signup(su, later, waiting_list=flag) is ConfirmOutcome.WAITING
    assert status_of(su) == WAITING and su.waiting_since == since


def test_waiting_signup_that_now_fits_is_confirmed():
    s = make_session(max_people=2)
    taken = make_signup(s, adults=2, children=0)
    su = make_signup(s, status=WAITING, adults=1, children=0)
    free_one_place_quietly(taken)
    now = timezone.now()
    assert services.confirm_signup(su, now) is ConfirmOutcome.CONFIRMED  # a payment module's call
    assert status_of(su) == CONFIRMED
    assert su.waiting_since is None and su.confirmed_at == now


def test_without_give_place_a_party_that_fits_waits_instead():
    """The confirmation link gives a place unpaid only when it saw the party fit (Ruling 52)."""
    s = make_session(max_people=4)
    pending = make_signup(s, status=PENDING)
    waiting = make_signup(s, status=WAITING)
    since = waiting.waiting_since
    now = timezone.now()
    outcome = services.confirm_signup(pending, now, waiting_list=True, give_place=False)
    assert outcome is ConfirmOutcome.WAITING
    assert status_of(pending) == WAITING and pending.waiting_since == now
    outcome = services.confirm_signup(waiting, waiting_list=True, give_place=False)
    assert outcome is ConfirmOutcome.WAITING
    assert status_of(waiting) == WAITING and waiting.waiting_since == since
    assert s.headcount() == (0, 0)


def test_confirm_on_a_closed_session_is_closed():
    s = make_session(max_people=2)
    su = make_signup(s, status=WAITING)
    assert services.confirm_signup(su, s.starts_at, waiting_list=True) is ConfirmOutcome.CLOSED
    assert status_of(su) == WAITING


# ---- The queue ----

def test_first_who_fits_moves_up_and_the_bigger_party_keeps_its_place():
    s = make_session(max_people=4)
    leaving = make_signup(s, adults=1, children=0)
    make_signup(s, adults=2, children=1)
    big = make_signup(s, status=WAITING, adults=2, children=1)
    small = make_signup(s, status=WAITING, adults=1, children=0)
    assert services.cancel_signup(leaving) == 0
    assert status_of(small) == CONFIRMED and status_of(big) == WAITING
    assert big.position() == 1
    assert recipients() == [[small.email]]


def test_positions_agree_with_the_order_people_move_up_in():
    s = make_session(max_people=1)
    make_signup(s, adults=1, children=0)
    now = timezone.now()
    third = make_signup(s, status=WAITING, adults=1, children=0, waiting_since=now + H(2))
    first = make_signup(s, status=WAITING, adults=1, children=0, waiting_since=now)
    second = make_signup(s, status=WAITING, adults=1, children=0, waiting_since=now + H(1))
    assert [x.position() for x in (first, second, third)] == [1, 2, 3]
    s.max_people = 4
    s.save()
    assert services.move_up(s) == [first, second, third]


def test_a_waiting_signup_without_a_time_queues_by_when_it_was_made():
    s = make_session(max_people=1)
    make_signup(s, adults=1, children=0)
    now = timezone.now()
    early = make_signup(s, status=WAITING, waiting_since=now - timedelta(days=1))
    unknown = make_signup(s, status=WAITING)
    late = make_signup(s, status=WAITING, waiting_since=now + timedelta(days=1))
    Signup.objects.filter(pk=unknown.pk).update(waiting_since=None)
    unknown.refresh_from_db()
    assert [x.position() for x in (early, unknown, late)] == [1, 2, 3]
    s.max_people = None
    s.save()
    assert services.move_up(s) == [early, unknown, late]


# ---- Moving up ----

def test_deregistering_a_confirmed_party_moves_the_next_family_up():
    s = make_session(max_people=2)
    leaving = make_signup(s, adults=1, children=1)
    su = make_signup(s, status=WAITING, adults=1, children=1)
    now = timezone.now()
    assert services.cancel_signup(leaving, now) == 0
    assert status_of(su) == CONFIRMED
    assert su.waiting_since is None and su.confirmed_at == now and not su.late_cancel
    [sent] = mail.outbox
    assert sent.to == [su.email] and sent.subject == "You have a place: Play afternoon"


def test_deregistering_a_pending_or_waiting_party_moves_nobody():
    s = make_session(max_people=4)
    taken = make_signup(s, adults=2, children=2)
    su = make_signup(s, status=WAITING, adults=1, children=0)
    pending = make_signup(s, status=PENDING)
    other = make_signup(s, status=WAITING)
    free_one_place_quietly(taken)  # su would fit now
    services.cancel_signup(pending)
    services.cancel_signup(other)
    assert status_of(su) == WAITING and mail.outbox == []


def test_a_smaller_party_lets_the_next_family_up():
    s = make_session(max_people=4)
    shrinking = make_signup(s, adults=2, children=2)
    su = make_signup(s, status=WAITING, adults=1, children=0)
    assert services.change_numbers(shrinking, 2, 1) == 0
    assert status_of(su) == CONFIRMED and recipients() == [[su.email]]


def test_a_waiting_party_that_gets_smaller_may_move_itself_up():
    s = make_session(max_people=4)
    make_signup(s, adults=2, children=1)
    su = make_signup(s, status=WAITING, adults=1, children=1)
    assert services.change_numbers(su, 1, 0) == 0
    assert status_of(su) == CONFIRMED and recipients() == [[su.email]]


def test_everyone_moves_up_when_the_maximum_is_removed():
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    big = make_signup(s, status=WAITING, adults=2, children=2)
    small = make_signup(s, status=WAITING, adults=1, children=0)
    s.max_people = None
    s.save()
    moved = services.move_up(s)
    assert moved == [big, small]
    assert status_of(big) == CONFIRMED and status_of(small) == CONFIRMED
    assert s.headcount() == (4, 3)
    assert mail.outbox == []  # the caller sends the emails


def test_nothing_moves_on_a_started_or_cancelled_session():
    s = make_session(max_people=4)
    taken = make_signup(s, adults=2, children=2)
    su = make_signup(s, status=WAITING, adults=1, children=0)
    free_one_place_quietly(taken)
    assert services.move_up(s, now=s.starts_at) == []
    s.cancelled_at = timezone.now()
    s.save()
    assert services.move_up(s) == []
    assert status_of(su) == WAITING


def test_nothing_moves_when_an_organiser_confirmed_beyond_the_maximum():
    s = make_session(max_people=4)
    make_signup(s, adults=2, children=2)
    leaving = make_signup(s, adults=1, children=1)  # two more than the maximum
    su = make_signup(s, status=WAITING, adults=1, children=0)
    services.cancel_signup(leaving)
    assert status_of(su) == WAITING and mail.outbox == []


@pytest.mark.parametrize("module", ["OnlinePayments", "OldPayments"])
def test_nobody_moves_up_without_the_payment_modules_say(
    settings, module, django_assert_num_queries
):
    settings.PAYMENT_BACKEND = f"tests.test_waiting_list.{module}"
    assert services.moves_up_automatically() is False
    s = make_session(max_people=2)
    leaving = make_signup(s, adults=1, children=1)
    su = make_signup(s, status=WAITING, adults=1, children=1)
    services.cancel_signup(leaving)
    assert status_of(su) == WAITING and mail.outbox == []
    with django_assert_num_queries(0):  # not even a lock
        assert services.move_up(s) == []


# ---- Emails ----

def test_one_email_per_family_moved_up_and_none_without_an_address():
    s = make_session(max_people=4)
    leaving = make_signup(s, adults=2, children=2)
    a = make_signup(s, status=WAITING, adults=1, children=0)
    by_hand = make_signup(s, status=WAITING, adults=1, children=0, email="", manual=True)
    c = make_signup(s, status=WAITING, adults=1, children=1)
    assert services.cancel_signup(leaving) == 0
    assert all(status_of(x) == CONFIRMED for x in (a, by_hand, c))
    assert recipients() == [[a.email], [c.email]]


def test_moved_up_email_says_the_place_is_theirs():
    s = make_session(max_people=2, fee_text="Free")
    leaving = make_signup(s, adults=1, children=1)
    su = make_signup(s, status=WAITING, name="Anna", adults=1, children=1)
    services.cancel_signup(leaving)
    [sent] = mail.outbox
    for text in (
        "Hello Anna,",
        "A place has become free and it is yours: you are now signed up for this session.",
        "Your sign-up: 1 adult ·\u00a01 child",  # as on the site (Ruling 3603)
        "If you cannot come after all, please deregister so the next family can have the place:",
        f"/m/{su.token}/",
        "Please note: deregistering less than 24 hours before the start",
    ):
        assert text in sent.body, text
    html = sent.alternatives[0][0]
    assert "A place has become free and it is yours" in html and "Change or deregister" in html


def test_failed_emails_are_counted_and_logged_and_the_move_stands(caplog):
    s = make_session(max_people=2)
    leaving = make_signup(s, adults=1, children=1)
    su = make_signup(s, status=WAITING, name="Anna Secret", adults=1, children=1)
    with caplog.at_level(logging.WARNING, logger="signups"), \
            mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        assert services.cancel_signup(leaving) == 1
    assert status_of(su) == CONFIRMED
    [record] = [r for r in caplog.records if r.name == "signups"]
    assert record.levelno == logging.WARNING and str(su.pk) in record.getMessage()
    assert su.email not in record.getMessage() and "Anna" not in record.getMessage()


def test_change_numbers_counts_failed_emails_too():
    s = make_session(max_people=2)
    shrinking = make_signup(s, adults=1, children=1)
    make_signup(s, status=WAITING, adults=1, children=0)
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        assert services.change_numbers(shrinking, 1, 0) == 1


def test_cancelling_or_changing_a_session_emails_waiting_families_too():
    s = make_session(max_people=2)
    make_signup(s, email="in@example.ch", adults=1, children=1)
    make_signup(s, email="waiting@example.ch", status=WAITING)
    make_signup(s, email="pending@example.ch", status=PENDING)
    make_signup(s, email="gone@example.ch", status=CANCELLED)
    assert services.session_changed(s) == 0
    assert recipients() == [["in@example.ch"], ["waiting@example.ch"]]
    mail.outbox.clear()
    assert services.cancel_session(s) == 0
    assert recipients() == [["in@example.ch"], ["waiting@example.ch"]]


def test_confirmation_email_mentions_the_waiting_list_only_when_the_party_does_not_fit():
    s = make_session(max_people=4)
    make_signup(s, adults=2, children=0)
    fits = make_signup(s, status=PENDING, adults=1, children=1)
    waits = make_signup(s, status=PENDING, adults=2, children=1)
    too_big = make_signup(s, status=PENDING, adults=3, children=2)  # could never get in
    unlimited = make_signup(make_session(), status=PENDING, adults=5, children=5)
    for signup, expected in ((fits, False), (waits, True), (too_big, False), (unlimited, False)):
        message = messages.build_message(messages.CONFIRM, signup)
        assert (TOO_FEW_LINE in message.body) is expected, signup
        assert (TOO_FEW_LINE in message.html) is expected, signup
        assert FULL_LINE not in message.body and FULL_LINE not in message.html, signup  # 2 places left
    body = messages.build_message(messages.CONFIRM, waits).body
    # The sentence comes first, then the link (Ruling 4426).
    assert body.index(TOO_FEW_LINE) < body.index(f"/c/{waits.token}/") < body.index("Play afternoon")


def contexts_of(kind, signup) -> list[dict]:
    """Every context build_message renders a template with."""
    seen = []
    real = messages.render_to_string

    def spy(template, context=None, *args, **kwargs):
        seen.append(context)
        return real(template, context, *args, **kwargs)

    with mock.patch.object(messages, "render_to_string", spy):
        messages.build_message(kind, signup)
    return seen


def test_emails_know_whether_people_move_up(settings):
    su = make_signup(make_session(max_people=2), status=PENDING)
    assert all(c["moves_up"] is True for c in contexts_of(messages.SESSION_CHANGED, su))
    assert all("full_now" not in c for c in contexts_of(messages.SESSION_CHANGED, su))
    assert all("full_now" in c for c in contexts_of(messages.CONFIRM, su))
    settings.PAYMENT_BACKEND = "tests.test_waiting_list.OnlinePayments"
    assert all(c["moves_up"] is False for c in contexts_of(messages.CONFIRM, su))


def test_changed_email_speaks_to_waiting_families():
    su = make_signup(make_session(max_people=2), status=WAITING)
    message = messages.build_message(messages.SESSION_CHANGED, su)
    for text in (
        "The time or place of a session you are on the waiting list for has changed.",
        "If this no longer suits you, leave the waiting list or change the numbers here:",
    ):
        assert text in message.body and text in message.html, text
    assert "you signed up for" not in message.body and "deregister" not in message.body


def test_manage_link_email_speaks_to_waiting_families():
    s = make_session(max_people=2)
    su = make_signup(s, status=WAITING, name="Anna")
    services.request_signup(s, name="Anna", email=su.email, adults=1, children=1)
    [sent] = mail.outbox
    assert "You are already on the waiting list for this session." in sent.body
    assert "You are already on the waiting list for this session." in sent.alternatives[0][0]
    assert f"/m/{su.token}/" in sent.body
    assert status_of(su) == WAITING  # asking again changes nothing


# ---- Late cancellations ----

def test_a_late_cancellation_stays_late_on_the_waiting_list_and_after_leaving_it():
    s = make_session(max_people=2)
    su = confirmed(s, 100, adults=1, children=1)
    services.cancel_signup(su, now=s.starts_at - H(5))
    assert su.late_cancel
    make_signup(s, adults=1, children=1)  # someone else takes the places
    assert services.rejoin_signup(su, now=s.starts_at - H(4)) == WAITING
    assert status_of(su) == WAITING and su.late_cancel
    services.cancel_signup(su, now=s.starts_at - H(3))
    assert status_of(su) == CANCELLED and su.late_cancel and su.waiting_since is None


def test_moving_up_clears_the_late_flag_but_keeps_the_confirmation_time():
    s = make_session(max_people=2)
    su = confirmed(s, 100, adults=1, children=1)
    services.cancel_signup(su, now=s.starts_at - H(5))
    other = confirmed(s, 6, adults=1, children=1)
    services.rejoin_signup(su, now=s.starts_at - H(4))
    first_confirmed = su.confirmed_at
    services.cancel_signup(other, now=s.starts_at - H(3))
    assert status_of(su) == CONFIRMED and not su.late_cancel
    assert su.confirmed_at == first_confirmed
    services.cancel_signup(su, now=s.starts_at - H(2))
    assert su.late_cancel  # late again, not wiped clean


def test_leaving_the_waiting_list_is_never_late():
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    su = make_signup(s, status=WAITING, confirmed_at=s.starts_at - H(100))
    services.cancel_signup(su, now=s.starts_at - H(1))
    assert status_of(su) == CANCELLED and not su.late_cancel


# ---- Signing up again ----

def test_rejoin_when_the_party_fits_gives_a_place():
    s = make_session(max_people=4)
    su = make_signup(s, status=CANCELLED, adults=1, children=1, confirmed_at=timezone.now())
    assert services.rejoin_signup(su) == CONFIRMED
    assert status_of(su) == CONFIRMED and su.waiting_since is None


def test_rejoin_when_full_joins_the_end_of_the_queue():
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    ahead = make_signup(s, status=WAITING)
    su = make_signup(s, status=CANCELLED, cancelled_at=timezone.now(), confirmed_at=timezone.now())
    now = timezone.now()
    assert services.rejoin_signup(su, now) == WAITING
    assert status_of(su) == WAITING and su.waiting_since == now and su.cancelled_at is None
    assert (ahead.position(), su.position()) == (1, 2)


def test_rejoin_without_ever_having_had_a_place_goes_back_to_unconfirmed():
    """Only the confirmation link may give such a family a place: it asks for payment (Ruling 51)."""
    s = make_session(max_people=4)
    # An organiser flagged it by hand; signing up again leaves the flag as it is.
    su = make_signup(s, status=CANCELLED, cancelled_at=timezone.now(), late_cancel=True)
    assert su.confirmed_at is None
    assert services.rejoin_signup(su) == PENDING
    assert status_of(su) == PENDING and su.cancelled_at is None and su.late_cancel
    assert su.confirmed_at is None and su.waiting_since is None
    assert s.headcount() == (0, 0)


def test_rejoin_without_a_place_before_is_still_refused_once_the_session_started():
    s = make_session(max_people=4)
    su = make_signup(s, status=CANCELLED)
    with pytest.raises(SignupClosed):
        services.rejoin_signup(su, now=s.starts_at)
    assert status_of(su) == CANCELLED


def test_rejoin_of_a_party_bigger_than_the_session_is_refused():
    s = make_session(max_people=2)
    su = make_signup(s, status=CANCELLED, adults=2, children=1)
    with pytest.raises(NotEnoughPlaces):
        services.rejoin_signup(su)
    assert status_of(su) == CANCELLED


# ---- Changing the numbers while waiting ----

def test_waiting_party_may_grow_up_to_the_session_size_and_shrink():
    s = make_session(max_people=4)
    make_signup(s, adults=2, children=2)
    su = make_signup(s, status=WAITING, adults=1, children=0)
    since = su.waiting_since
    assert services.change_numbers(su, 2, 2) == 0  # as many as the whole session
    with pytest.raises(NotEnoughPlaces):
        services.change_numbers(su, 3, 2)
    services.change_numbers(su, 1, 1)
    assert status_of(su) == WAITING and su.party_size == 2 and su.waiting_since == since
