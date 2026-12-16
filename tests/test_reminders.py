"""The reminder the day before the deregistration deadline (spec §8)."""
from datetime import timedelta
from io import StringIO

import pytest
from django.core import mail
from django.core.management import CommandError, call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from modules.notifications import NotificationError
from signups import reminders, services
from signups.models import Session, Signup
from tests.factories import make_session, make_signup
from tests.test_admin import EN, change_url, session_post
from tests.test_stale_admin_pages import fresh
from tests.test_waiting_admin import signup_post, signup_url

pytestmark = pytest.mark.django_db
CONFIRMED, WAITING, PENDING, CANCELLED = (
    Signup.Status.CONFIRMED, Signup.Status.WAITING, Signup.Status.PENDING, Signup.Status.CANCELLED,
)
HOUR = timedelta(hours=1)
NOW = timezone.now().replace(microsecond=0)


def now_s():
    """Now without microseconds: the admin form posts whole seconds."""
    return timezone.now().replace(microsecond=0)


def session_with_cutoff_at(cutoff_at, cutoff_hours=24, **kw):
    return make_session(starts_at=cutoff_at + timedelta(hours=cutoff_hours), cutoff_hours=cutoff_hours, **kw)


def due(now):
    return [s.pk for s in reminders.due_reminders(now)]


class Recorder:
    def __init__(self, fail=()):
        self.sent, self.fail = [], set(fail)

    def send(self, signup, message):
        if signup.pk in self.fail:
            raise NotificationError("down")
        self.sent.append((signup.pk, message))


@pytest.fixture
def notifier(monkeypatch):
    rec = Recorder()
    monkeypatch.setattr(reminders, "get_notifier", lambda: rec)
    return rec


# ---- who is due, and when ----

def test_due_exactly_from_24_hours_before_the_cutoff_until_the_cutoff():
    cutoff = NOW + timedelta(days=3)
    s = session_with_cutoff_at(cutoff)
    a = make_signup(s)
    opens = cutoff - 24 * HOUR
    assert due(opens - timedelta(seconds=1)) == []
    assert due(opens) == [a.pk]
    assert due(cutoff - timedelta(seconds=1)) == [a.pk]
    assert due(cutoff) == []


@pytest.mark.parametrize("cutoff_hours", [0, 72])
def test_cutoff_zero_and_72(cutoff_hours):
    cutoff = NOW + timedelta(days=5)
    s = session_with_cutoff_at(cutoff, cutoff_hours=cutoff_hours)
    a = make_signup(s)
    assert reminders.reminder_opens_at(s) == cutoff - 24 * HOUR
    assert due(cutoff - 24 * HOUR - timedelta(seconds=1)) == []
    assert due(cutoff - 24 * HOUR) == [a.pk]
    assert due(cutoff) == []


def test_not_due_for_other_sessions_and_signups():
    now = NOW
    inside = dict(cutoff_at=now + 10 * HOUR)
    cancelled = session_with_cutoff_at(**inside, cancelled_at=now)
    example = session_with_cutoff_at(**inside, is_example=True)
    for s in (cancelled, example):
        make_signup(s)
    s = session_with_cutoff_at(**inside)
    for status in (WAITING, PENDING, CANCELLED):
        make_signup(s, status=status)
    make_signup(s, email="")
    make_signup(s, reminded_at=now)
    assert due(now) == []


def test_confirmed_without_confirmed_at_is_due():
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s, confirmed_at=None)
    assert due(NOW) == [a.pk]


def test_an_organiser_added_confirmed_signup_inside_the_window_is_due():
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = Signup.objects.create(session=s, name="Added", email="a@example.ch", adults=1, children=0, status=CONFIRMED)
    assert due(NOW) == [a.pk]


def test_due_reminders_makes_two_queries_for_3_and_for_30_signups():
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    for _ in range(3):
        make_signup(s)
    with CaptureQueriesContext(connection) as three:
        got = reminders.due_reminders(NOW)
        assert [x.session.title for x in got]  # attached without a query
    for _ in range(27):
        make_signup(s)
    with CaptureQueriesContext(connection) as thirty:
        assert len(reminders.due_reminders(NOW)) == 30
        [x.session.title for x in reminders.due_reminders(NOW)]
    assert len(three) == 2 and len(thirty) == 4  # two calls of two


# ---- _give_place ----

def test_give_place_inside_the_window_sets_reminded_at_before_it_clears():
    now = NOW
    s = session_with_cutoff_at(now + 10 * HOUR)
    p = make_signup(s, status=PENDING, confirmed_at=None)
    services._give_place(p, now)
    assert fresh(p).reminded_at == now
    early = session_with_cutoff_at(now + 30 * HOUR)
    q = make_signup(early, status=PENDING, confirmed_at=None, reminded_at=now)
    services._give_place(q, now)
    assert fresh(q).reminded_at is None


def test_move_up_and_rejoin_follow_the_same_rule():
    now = timezone.now()
    s = session_with_cutoff_at(now + 10 * HOUR, max_people=2)
    holder = make_signup(s, adults=1, children=1)
    waiting = make_signup(s, status=WAITING, adults=1, children=1)
    services.cancel_signup(holder, now)
    assert fresh(waiting).status == CONFIRMED and fresh(waiting).reminded_at is not None
    # rejoin after a late cancel, window not open yet
    later = session_with_cutoff_at(now + 40 * HOUR)
    r = make_signup(later, reminded_at=None)
    services.cancel_signup(r, now)
    Signup.objects.filter(pk=r.pk).update(reminded_at=now)
    services.rejoin_signup(fresh(r), now)
    assert fresh(r).status == CONFIRMED and fresh(r).reminded_at is None


# ---- sending ----

def test_running_twice_sends_once(notifier):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)
    assert reminders.send_reminders(NOW) == (1, 0)
    assert reminders.send_reminders(NOW) == (0, 0)
    assert [pk for pk, _ in notifier.sent] == [a.pk]
    assert fresh(a).reminded_at == NOW
    assert notifier.sent[0][1].kind == "reminder"


def test_a_failing_notifier_releases_and_the_next_run_sends(notifier):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)
    notifier.fail = {a.pk}
    assert reminders.send_reminders(NOW) == (0, 1)
    assert fresh(a).reminded_at is None
    notifier.fail = set()
    assert reminders.send_reminders(NOW) == (1, 0)


def test_a_claim_lost_to_another_run_sends_nothing(notifier, monkeypatch):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)
    real = reminders.due_reminders

    def selected_then_claimed_elsewhere(now):
        result = real(now)
        Signup.objects.filter(pk=a.pk).update(reminded_at=now - HOUR)
        return result

    monkeypatch.setattr(reminders, "due_reminders", selected_then_claimed_elsewhere)
    assert reminders.send_reminders(NOW) == (0, 0)
    assert notifier.sent == []
    assert fresh(a).reminded_at == NOW - HOUR


def test_release_does_not_undo_a_reset(monkeypatch):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)

    class ResetThenFail:
        def send(self, signup, message):
            Signup.objects.filter(pk=signup.pk).update(reminded_at=None)  # an organiser's reset
            Signup.objects.filter(pk=signup.pk).update(reminded_at=NOW + HOUR)  # and a newer claim
            raise NotificationError("down")

    monkeypatch.setattr(reminders, "get_notifier", ResetThenFail)
    assert reminders.send_reminders(NOW) == (0, 1)
    assert fresh(a).reminded_at == NOW + HOUR


def test_another_exception_releases_and_reraises(monkeypatch):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)

    class Boom:
        def send(self, signup, message):
            raise RuntimeError("boom")

    monkeypatch.setattr(reminders, "get_notifier", Boom)
    with pytest.raises(RuntimeError):
        reminders.send_reminders(NOW)
    assert fresh(a).reminded_at is None


def test_the_email_is_built_and_sent_through_the_mail_backend(settings):
    settings.LANGUAGE_CODE = "en"
    s = session_with_cutoff_at(now_s() + 10 * HOUR, title="Play afternoon")
    a = make_signup(s)
    assert reminders.send_reminders() == (1, 0)
    assert [m.to for m in mail.outbox] == [[a.email]]
    assert "Reminder: Play afternoon" in mail.outbox[0].subject


# ---- the command ----

def run(*args):
    out, err = StringIO(), StringIO()
    try:
        call_command("send_reminders", *args, stdout=out, stderr=err)
    except CommandError as e:
        return out.getvalue(), err.getvalue(), e
    return out.getvalue(), err.getvalue(), None


def test_command_is_silent_when_idle(notifier):
    assert run() == ("", "", None)


def test_command_reports_the_count(notifier):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    make_signup(s)
    assert run()[0] == "Sent 1 reminder.\n"
    s2 = session_with_cutoff_at(now_s() + 10 * HOUR)
    make_signup(s2)
    make_signup(s2)
    assert run()[0] == "Sent 2 reminders.\n"


def test_command_failures_go_to_stderr_and_exit_1(notifier):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    ok, bad = make_signup(s), make_signup(s)
    notifier.fail = {bad.pk}
    out, err, error = run()
    assert out == "Sent 1 reminder.\n" and err == "1 could not be sent.\n"
    assert isinstance(error, CommandError)


def test_dry_run_prints_and_claims_nothing(notifier):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    a = make_signup(s)
    assert run("--dry-run")[0] == "1 reminder would be sent.\n"
    s2 = session_with_cutoff_at(now_s() + 10 * HOUR)
    make_signup(s2)
    assert run("--dry-run")[0] == "2 reminders would be sent.\n"
    assert notifier.sent == [] and fresh(a).reminded_at is None
    Signup.objects.update(reminded_at=timezone.now())
    assert run("--dry-run")[0] == "0 reminders would be sent.\n"


# ---- the admin ----

def reminded_signup(session):
    return make_signup(session, reminded_at=timezone.now())


def local(dt):
    d = timezone.localtime(dt)
    return {"starts_at_0": d.date(), "starts_at_1": d.time()}


def test_session_start_moved_before_the_window_clears_reminded_at(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR, max_people=1)
    a = reminded_signup(s)
    waiting = make_signup(s, status=WAITING, reminded_at=timezone.now())
    new_start = s.starts_at + timedelta(days=3)
    r = admin_client.post(change_url(s), session_post(s, max_people=1, **local(new_start)), **EN)
    assert r.status_code == 302
    assert fresh(a).reminded_at is None
    assert fresh(waiting).reminded_at is not None  # only CONFIRMED sign-ups


def test_cutoff_hours_changed_before_the_window_clears_reminded_at(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)  # cutoff 24 h
    a = reminded_signup(s)
    r = admin_client.post(change_url(s), session_post(s, cutoff_hours=0), **EN)
    assert r.status_code == 302
    assert fresh(a).reminded_at is None  # window now opens 24 h before the start, still ahead


def test_a_change_inside_the_window_leaves_reminded_at(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    a = reminded_signup(s)
    r = admin_client.post(change_url(s), session_post(s, **local(s.starts_at + HOUR)), **EN)
    assert r.status_code == 302
    assert fresh(a).reminded_at is not None


def test_a_change_of_place_alone_leaves_reminded_at(admin_client):
    s = session_with_cutoff_at(now_s() + 60 * HOUR)
    a = reminded_signup(s)
    r = admin_client.post(change_url(s), session_post(s, place="Elsewhere"), **EN)
    assert r.status_code == 302
    assert fresh(a).reminded_at is not None


def test_moving_a_signup_to_another_session_clears_reminded_at(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    other = session_with_cutoff_at(now_s() + 100 * HOUR)
    a = reminded_signup(s)
    r = admin_client.post(signup_url(a), signup_post(a, session=other.pk), **EN)
    assert r.status_code == 302
    assert fresh(a).session_id == other.pk and fresh(a).reminded_at is None


def test_the_signup_page_shows_the_field_read_only_and_the_stale_check_passes(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    a = reminded_signup(s)
    page = admin_client.get(signup_url(a), **EN).content.decode()
    assert "Reminder sent" in page and 'name="reminded_at"' not in page
    r = admin_client.post(signup_url(a), signup_post(a, name="Renamed"), **EN)
    assert r.status_code == 302
    assert fresh(a).name == "Renamed" and fresh(a).reminded_at is not None
