"""The reminder the day before the deregistration deadline (spec §8)."""
import datetime
from datetime import timedelta
from io import StringIO

import pytest
from django.core import mail
from django.core.management import CommandError, call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from modules.notifications import NotificationError
from signups import reminders, services
from signups.models import Session, Signup
from tests.factories import make_session, make_signup
from tests.test_admin import EN, change_url, session_post
from tests.test_stale_admin_pages import fresh
from tests.test_waiting_admin import row, signup_post, signup_url, table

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


@pytest.mark.parametrize("count", [3, 30])
def test_due_reminders_makes_two_queries_whatever_the_number_of_signups(count):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    for _ in range(count):
        make_signup(s)
    with CaptureQueriesContext(connection) as queries:
        got = reminders.due_reminders(NOW)
        assert len(got) == count
        assert [x.session.title for x in got]  # attached without a query
    assert len(queries) == 2


# ---- _give_place ----

def test_confirm_signup_inside_the_window_sets_reminded_at():
    now = NOW
    s = session_with_cutoff_at(now + 10 * HOUR)
    p = make_signup(s, status=PENDING, confirmed_at=None)
    assert services.confirm_signup(p, now) == services.ConfirmOutcome.CONFIRMED
    assert fresh(p).reminded_at == now


def test_confirm_signup_before_the_window_clears_reminded_at():
    now = NOW
    early = session_with_cutoff_at(now + 30 * HOUR)
    q = make_signup(early, status=PENDING, confirmed_at=None, reminded_at=now)
    assert services.confirm_signup(q, now) == services.ConfirmOutcome.CONFIRMED
    assert fresh(q).reminded_at is None


def test_give_place_at_the_exact_opening_instant_sets_reminded_at():
    now = NOW
    s = session_with_cutoff_at(now + 24 * HOUR)
    assert reminders.reminder_opens_at(s) == now
    p = make_signup(s, status=PENDING, confirmed_at=None)
    services._give_place(p, now)
    assert fresh(p).reminded_at == now
    just_before = session_with_cutoff_at(now + 24 * HOUR + timedelta(seconds=1))
    q = make_signup(just_before, status=PENDING, confirmed_at=None, reminded_at=now)
    services._give_place(q, now)
    assert fresh(q).reminded_at is None


def late_cancelled(session, now, **kw):
    """A sign-up confirmed before the cutoff that deregistered after it: a real late cancel."""
    signup = make_signup(session, confirmed_at=session.cutoff_at - 48 * HOUR, **kw)
    services.cancel_signup(signup, now)
    assert fresh(signup).late_cancel and fresh(signup).status == CANCELLED
    return signup


def test_rejoining_after_an_early_cancel_before_the_window_clears_reminded_at():
    # A late cancel happens after the cutoff, when the window is always open, so the
    # "before the window" case can only be an early cancel.
    now = NOW
    s = session_with_cutoff_at(now + 40 * HOUR)
    r = make_signup(s, reminded_at=now)
    services.cancel_signup(r, now)
    services.rejoin_signup(fresh(r), now)
    assert fresh(r).status == CONFIRMED and fresh(r).reminded_at is None


def test_rejoining_after_a_real_late_cancel_inside_the_window_sets_reminded_at():
    now = NOW
    s = session_with_cutoff_at(now - HOUR)  # cutoff passed: the cancel is late
    s.starts_at = now + 23 * HOUR  # still open for rejoining
    s.save()
    assert s.cutoff_at == now - HOUR and s.is_open(now)
    r = late_cancelled(s, now)
    assert services.rejoin_signup(fresh(r), now) == CONFIRMED
    got = fresh(r)
    assert not got.late_cancel and got.reminded_at == now


def test_move_up_gives_the_waiting_family_a_place_and_the_window_rule():
    now = timezone.now()
    s = session_with_cutoff_at(now + 10 * HOUR, max_people=2)
    holder = make_signup(s, adults=1, children=1)
    waiting = make_signup(s, status=WAITING, adults=1, children=1)
    services.cancel_signup(holder, now)
    assert fresh(waiting).status == CONFIRMED and fresh(waiting).reminded_at is not None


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


def test_command_failure_is_one_error_line_and_exit_1(notifier):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    ok, bad = make_signup(s), make_signup(s)
    notifier.fail = {bad.pk}
    out, err, error = run()
    assert out == "Sent 1 reminder.\n" and err == ""
    assert isinstance(error, CommandError) and str(error) == "1 could not be sent."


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


def local(dt, field="starts_at"):
    d = timezone.localtime(dt)
    return {f"{field}_0": d.date(), f"{field}_1": d.time()}


def moved(s, by):
    """Start and end both `by` later: a session ends after it starts (Ruling 309)."""
    return local(s.starts_at + by) | local(s.ends_at + by, "ends_at")


def test_session_start_moved_before_the_window_clears_reminded_at(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR, max_people=1)
    a = reminded_signup(s)
    waiting = make_signup(s, status=WAITING, reminded_at=timezone.now())
    r = admin_client.post(change_url(s), session_post(s, max_people=1, **moved(s, timedelta(days=3))), **EN)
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


# ---- the admin never writes reminded_at back ----

CLAIM = timezone.now().replace(microsecond=0) + timedelta(minutes=5)


@pytest.fixture
def claimed_behind_the_page(monkeypatch):
    """A cron claim lands after the page loaded the sign-up and before it saves."""
    from signups import admin as signup_admin

    original = signup_admin._prepare_for_save

    def claim_then_prepare(signup, is_new):
        if not is_new:
            Signup.objects.filter(pk=signup.pk).update(reminded_at=CLAIM)
        return original(signup, is_new)

    monkeypatch.setattr(signup_admin, "_prepare_for_save", claim_then_prepare)


def test_the_signup_page_does_not_undo_a_claim_made_meanwhile(admin_client, claimed_behind_the_page):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    a = make_signup(s)
    r = admin_client.post(signup_url(a), signup_post(a, name="Renamed"), **EN)
    assert r.status_code == 302
    assert fresh(a).name == "Renamed" and fresh(a).reminded_at == CLAIM


def test_the_signup_page_still_saves_the_timestamps_it_sets(admin_client, claimed_behind_the_page):
    s = session_with_cutoff_at(now_s() + 10 * HOUR, max_people=1)
    make_signup(s)
    a = make_signup(s, status=WAITING)
    r = admin_client.post(signup_url(a), signup_post(a, status=CANCELLED), **EN)
    assert r.status_code == 302
    got = fresh(a)
    assert got.status == CANCELLED and got.cancelled_at is not None and got.waiting_since is None
    assert got.reminded_at == CLAIM


def test_the_session_page_does_not_undo_a_claim_made_meanwhile(admin_client, claimed_behind_the_page):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    a = make_signup(s)
    data = session_post(s)
    data.update(table(row(0, a, name="Renamed")))
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    assert fresh(a).name == "Renamed" and fresh(a).reminded_at == CLAIM


def test_a_session_page_inline_status_change_still_saves_its_timestamps(admin_client, claimed_behind_the_page):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    a = make_signup(s)
    data = session_post(s)
    data.update(table(row(0, a, status=CANCELLED)))
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    got = fresh(a)
    assert got.status == CANCELLED and got.cancelled_at is not None and got.reminded_at == CLAIM


def test_an_organiser_added_signup_inside_the_window_is_due_via_the_inline(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    data = session_post(s)
    data.update({
        "signups-TOTAL_FORMS": 1, "signups-INITIAL_FORMS": 0,
        "signups-0-name": "Added", "signups-0-email": "added@example.ch",
        "signups-0-adults": 1, "signups-0-children": 0, "signups-0-status": CONFIRMED,
    })
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    added = Signup.objects.get(email="added@example.ch")
    assert added.status == CONFIRMED and added.reminded_at is None
    assert added.pk in due(timezone.now())


def test_an_organiser_added_signup_inside_the_window_is_due_via_the_add_view(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    r = admin_client.post(reverse("admin:signups_signup_add"), {
        "session": s.pk, "name": "Added", "email": "added@example.ch",
        "adults": 1, "children": 0, "status": CONFIRMED,
    }, **EN)
    assert r.status_code == 302
    added = Signup.objects.get(email="added@example.ch")
    assert added.reminded_at is None and added.pk in due(timezone.now())


def test_a_start_change_with_an_edited_inline_row_clears_reminders_and_saves_the_edit(admin_client):
    s = session_with_cutoff_at(now_s() + 10 * HOUR)
    a, b = reminded_signup(s), reminded_signup(s)
    data = session_post(s, **moved(s, timedelta(days=3)))
    data.update(table(row(0, a, name="Renamed"), row(1, b)))
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    assert fresh(a).name == "Renamed" and fresh(a).reminded_at is None
    assert fresh(b).reminded_at is None


# ---- final review follow-ups (spec §9) ----

def test_a_family_that_deregisters_between_selection_and_claim_gets_no_reminder(notifier, monkeypatch):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)
    real = reminders.due_reminders

    def selected_then_deregistered(now):
        result = real(now)
        Signup.objects.filter(pk=a.pk).update(status=CANCELLED)
        return result

    monkeypatch.setattr(reminders, "due_reminders", selected_then_deregistered)
    assert reminders.send_reminders(NOW) == (0, 0)
    assert notifier.sent == []
    assert fresh(a).reminded_at is None


def test_a_session_cancelled_between_selection_and_claim_sends_nothing(notifier, monkeypatch):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)
    real = reminders.due_reminders

    def selected_then_cancelled(now):
        result = real(now)
        Session.objects.filter(pk=s.pk).update(cancelled_at=now)
        return result

    monkeypatch.setattr(reminders, "due_reminders", selected_then_cancelled)
    assert reminders.send_reminders(NOW) == (0, 0)
    assert notifier.sent == []
    assert fresh(a).reminded_at is None


def test_a_session_moved_out_of_the_window_between_selection_and_claim_sends_nothing(
    notifier, monkeypatch
):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)
    real = reminders.due_reminders

    def selected_then_moved(now):
        result = real(now)
        later = s.starts_at + timedelta(days=2)
        Session.objects.filter(pk=s.pk).update(starts_at=later, ends_at=later + 2 * HOUR)
        return result

    monkeypatch.setattr(reminders, "due_reminders", selected_then_moved)
    assert reminders.send_reminders(NOW) == (0, 0)
    assert notifier.sent == []
    assert fresh(a).reminded_at is None


def test_the_email_is_built_from_the_session_as_it_is_at_the_claim(notifier, monkeypatch):
    s = session_with_cutoff_at(NOW + 10 * HOUR, place="Old hall")
    make_signup(s)
    real = reminders.due_reminders

    def selected_then_changed(now):
        result = real(now)
        Session.objects.filter(pk=s.pk).update(place="New hall")
        return result

    monkeypatch.setattr(reminders, "due_reminders", selected_then_changed)
    assert reminders.send_reminders(NOW) == (1, 0)
    body = notifier.sent[0][1].body
    assert "New hall" in body and "Old hall" not in body


def test_the_failure_log_names_the_reason(notifier, caplog):
    s = session_with_cutoff_at(NOW + 10 * HOUR)
    a = make_signup(s)
    notifier.fail = {a.pk}
    with caplog.at_level("WARNING", logger="signups"):
        reminders.send_reminders(NOW)
    messages_ = [r.getMessage() for r in caplog.records]
    assert f"Could not send the reminder for sign-up {a.pk}: down" in messages_


def test_cutoff_at_is_the_same_instant_on_a_daylight_saving_weekend():
    import zoneinfo

    zurich = zoneinfo.ZoneInfo("Europe/Zurich")
    starts = datetime.datetime(2027, 3, 28, 10, 0, tzinfo=zurich)  # clocks go forward that night
    s = Session(title="x", place="y", starts_at=starts, ends_at=starts + 2 * HOUR, cutoff_hours=24)
    expected = datetime.datetime(2027, 3, 27, 9, 0, tzinfo=zurich)
    assert expected == datetime.datetime(2027, 3, 27, 8, 0, tzinfo=datetime.UTC)
    assert s.cutoff_at == expected
    assert s.cutoff_at.utcoffset() == timedelta(0)
    s.save()
    assert Session.objects.get(pk=s.pk).cutoff_at == s.cutoff_at == expected


def test_the_reminded_at_help_text_shows_on_the_signup_page(admin_client):
    a = make_signup(session_with_cutoff_at(now_s() + 10 * HOUR))
    page = admin_client.get(signup_url(a), **EN).content.decode()
    assert (
        "Also set when the family got its place within a day of the deadline: "
        "no reminder is needed then."
    ) in page


def test_the_cutoff_help_text_shows_on_the_session_add_page(admin_client):
    page = admin_client.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert (
        "Deregistering later than this many hours before the start is recorded as late. "
        "Families who already had their reminder are not told about a change."
    ) in page


# ---- a cutoff of 0 hours has no "late" sentence ----

NOTE = "Please note: deregistering less than"


def six_parts(session):
    from signups.messages import CONFIRM, MOVED_UP, REMINDER, build_message

    signup = make_signup(session)
    parts = []
    for kind in (CONFIRM, MOVED_UP, REMINDER):
        message = build_message(kind, signup)
        parts += [message.body, message.html]
    return parts


@pytest.mark.parametrize("language", ["en"])
def test_a_normal_session_keeps_the_late_sentence_in_all_six_parts(settings, language):
    settings.LANGUAGE_CODE = language
    parts = six_parts(make_session(cutoff_hours=24))
    assert len(parts) == 6
    assert all(f"{NOTE} 24 hours before the start" in p for p in parts)


def test_a_session_without_cutoff_has_no_late_sentence_in_any_email_part(settings):
    settings.LANGUAGE_CODE = "en"
    parts = six_parts(make_session(cutoff_hours=0))
    assert len(parts) == 6 and all(p for p in parts)
    assert not any("less than 0 hours" in p or NOTE in p for p in parts)
    for p in parts[::2]:  # the text versions: no stray run of blank lines
        assert "\n\n\n" not in p


def test_the_session_page_for_a_cutoff_of_0_says_any_time(client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(cutoff_hours=0)
    page = client.get(reverse("session_detail", args=[s.public_id])).content.decode()
    assert "You can deregister at any time before the start." in page
    assert "less than 0 hours" not in page
    s24 = make_session(cutoff_hours=24)
    page = client.get(reverse("session_detail", args=[s24.public_id])).content.decode()
    assert "Please do so at least 24 hours before" in page  # Ruling 612
