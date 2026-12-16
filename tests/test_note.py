"""A note to the families of a session (round 22, Rulings 198-205, spec §8)."""
import datetime as dt
import html as htmllib
import logging
import re
import threading
import time
from datetime import timedelta
from io import StringIO

import pytest
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth.models import Permission, User
from django.contrib.messages import get_messages
from django.core import mail
from django.core.management import call_command
from django.db import connection
from django.test import Client
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.translation import gettext, ngettext

from modules.notifications import EmailNotifier, NotificationError
from signups import messages, services
from signups.links import signup_urls
from signups.models import Session, SessionNote, Signup
from signups import notes
from signups.notes import note_allowed, note_recipients
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
UTC = dt.UTC
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"
    settings.CLUB_NAME = "Family Club"


@pytest.fixture
def organiser():
    return User.objects.create_user("organiser", password="unused", is_staff=True)


class Recorder:
    """A notifier that records each send and fails for the sign-ups named: with
    NotificationError for those in ``fail``, with the given error for those in ``raise_for``."""

    def __init__(self, fail=()):
        self.sent, self.fail, self.notes_seen, self.raise_for = [], set(fail), [], {}
        self.outcomes_seen = []

    def send(self, signup, message):
        self.notes_seen.append(list(SessionNote.objects.values_list("failed", flat=True)))
        self.outcomes_seen.append(list(SessionNote.objects.values_list("reached", "sending")))
        if signup.pk in self.raise_for:
            raise self.raise_for[signup.pk]
        if signup.pk in self.fail:
            raise NotificationError("down")
        self.sent.append((signup.pk, message))


@pytest.fixture
def recorder(monkeypatch):
    rec = Recorder()
    monkeypatch.setattr(services, "get_notifier", lambda: rec)
    return rec


# --- who gets the note (Ruling 198, §8.7) ---------------------------------------

def test_recipients_are_the_confirmed_families_with_an_email_address():
    s = make_session()
    anna = make_signup(s, name="Anna")
    make_signup(s, name="Pending Pete", status=Signup.Status.PENDING)
    make_signup(s, name="Cancelled Cara", status=Signup.Status.CANCELLED, cancelled_at=timezone.now())
    make_signup(s, name="Waiting Will", status=Signup.Status.WAITING)
    meier = make_signup(s, name="Meier", email="")
    make_signup(s, name="Pending no email", email="", status=Signup.Status.PENDING)
    with_email, without_email = note_recipients(s, include_waiting=False)
    assert with_email == [anna]
    assert without_email == [meier]
    assert all(signup.session is s for signup in with_email + without_email)


def test_the_waiting_list_only_when_ticked_in_queue_order():
    s = make_session()
    now = timezone.now()
    anna = make_signup(s, name="Anna")
    later = make_signup(s, name="Later", status=Signup.Status.WAITING, waiting_since=now)
    earlier = make_signup(s, name="Earlier", status=Signup.Status.WAITING, waiting_since=now - timedelta(hours=1))
    rossi = make_signup(s, name="Rossi", email="", status=Signup.Status.WAITING, waiting_since=now)
    meier = make_signup(s, name="Meier", email="")
    assert note_recipients(s, include_waiting=False) == ([anna], [meier])
    with_email, without_email = note_recipients(s, include_waiting=True)
    assert with_email == [anna, earlier, later]
    assert without_email == [meier, rossi]


# --- when a note is allowed (§8.6) ------------------------------------------------

def test_a_note_is_allowed_until_the_session_ends():
    s = make_session()
    assert note_allowed(s, s.starts_at - timedelta(days=1))
    assert note_allowed(s, s.starts_at + timedelta(minutes=30))  # running: still helps
    assert not note_allowed(s, s.ends_at)
    assert not note_allowed(s, s.ends_at + timedelta(days=1))


def test_no_note_for_a_cancelled_session():
    s = make_session(cancelled_at=timezone.now())
    assert not note_allowed(s, s.starts_at - timedelta(days=1))


def test_example_sessions_are_allowed():
    s = make_session(is_example=True)
    assert note_allowed(s, s.starts_at - timedelta(days=1))


# --- the email (Rulings 199, 200, §8.1, §8.2, §8.12-§8.14) -----------------------

def note_message(text, **session_values):
    signup = make_signup(make_session(**session_values), name="Anna")
    return signup, messages.build_message(messages.NOTE, signup, note=text)


def test_html_escapes_the_note_and_keeps_its_line_breaks():
    _signup, message = note_message("a<script>b\nc")
    assert "&lt;script&gt;b<br>c" in message.html
    assert "<script>" not in message.html
    assert "white-space:pre-line" not in message.html.replace(" ", "")
    assert "a<script>b\nc" in message.body


def test_subject_names_the_session_escaped_in_the_title_and_raw_in_the_subject():
    _signup, message = note_message("Bring shoes", title="Fun <b>day</b>")
    assert message.subject == "Note about «Fun <b>day</b>»"
    assert "<title>Note about «Fun &lt;b&gt;day&lt;/b&gt;»</title>" in message.html


def test_links_in_the_note_stay_plain_text():
    _signup, message = note_message("Map: https://maps.example/x and www.club.example")
    assert 'href="https://maps.example/x"' not in message.html
    assert "Map: https://maps.example/x and www.club.example" in message.html


def preheader_of(html):
    start = html.index('<div style="display:none;')
    return html[html.index(">", start) + 1:html.index("</div>", start)]


def test_preview_line_is_the_note_on_one_line_cut_at_90_characters():
    _signup, message = note_message("Please   bring\nindoor shoes.\n\n" + "x" * 200)
    line = preheader_of(message.html)
    assert line.startswith("Please bring indoor shoes. xxx")
    assert len(line) == 90 and line.endswith("…")


def test_the_email_greets_the_family_and_has_its_own_manage_button():
    signup, message = note_message("Bring shoes")
    assert "Hello Anna," in message.html and "Hello Anna," in message.body
    manage = signup_urls(signup).manage
    assert f'href="{manage}"' in message.html and manage in message.body
    assert "Manage my sign-up" in message.html


def test_the_email_opens_with_the_club_and_the_title_in_quotes():  # Ruling 257
    _signup, message = note_message("Bring shoes", title="Fun <b>day</b>")
    assert "A note from Family Club about «Fun &lt;b&gt;day&lt;/b&gt;»:" in message.html
    assert "A note from Family Club about «Fun <b>day</b>»:" in message.body


def note_cell(html):
    """The style of the table cell that holds the organiser's words."""
    return re.search(r'<td style="([^"]*)">Bring', html).group(1).replace(" ", "")


def test_a_long_link_wraps_inside_the_note_box():  # Ruling 250
    link = "https://maps.example/" + "x" * 200
    _signup, message = note_message(f"Bring shoes. Map: {link}")
    style = note_cell(message.html)
    for declaration in ("word-wrap:break-word", "overflow-wrap:anywhere", "word-break:break-word"):
        assert declaration in style, declaration
    assert link in message.html and link in message.body  # whole: nothing cut or hyphenated


# A waiting family is told where it stands (Ruling 249), with the waiting list's own words.
AUTOMATIC = "If a place becomes free, you get it automatically and we email you."
BY_HAND = "If a place becomes free, the club will contact you."


def test_a_waiting_family_learns_it_has_no_place_yet():
    s = make_session()
    make_signup(s, name="Anna")
    make_signup(s, status=Signup.Status.WAITING, waiting_since=timezone.now() - timedelta(hours=1))
    will = make_signup(s, name="Will", status=Signup.Status.WAITING)
    message = messages.build_message(messages.NOTE, will, note="Bring shoes")
    line = f"You are number 2 on the waiting list. {AUTOMATIC}"
    for text in (message.html, message.body):
        assert line in text
        # After the note, before the session's facts.
        assert text.index("Bring shoes") < text.index(line) < text.index("Community hall")


def test_the_waiting_line_promises_nothing_the_payment_module_cannot_keep(settings):
    settings.PAYMENT_BACKEND = "tests.test_waiting_member_pages.OnlinePayments"
    s = make_session()
    will = make_signup(s, name="Will", status=Signup.Status.WAITING)
    message = messages.build_message(messages.NOTE, will, note="Bring shoes")
    for text in (message.html, message.body):
        assert f"You are number 1 on the waiting list. {BY_HAND}" in text
        assert AUTOMATIC not in text


def test_a_family_with_a_place_gets_no_waiting_line():
    _signup, message = note_message("Bring shoes")
    for text in (message.html, message.body):
        assert "waiting list" not in text


# --- sending (§8.8, §8.9) -----------------------------------------------------

def test_one_email_per_family_with_its_own_link_and_only_its_own_address(organiser):
    s = make_session(title="Play afternoon")
    a = make_signup(s, name="Anna", email="anna@example.ch")
    b = make_signup(s, name="Bruno", email="bruno@example.ch")
    make_signup(s, name="Meier", email="")
    make_signup(s, name="Waiting Will", email="will@example.ch", status=Signup.Status.WAITING)
    note = services.send_note(s, "Bring indoor shoes", False, organiser)
    assert len(mail.outbox) == 2
    by_address = {m.to[0]: m for m in mail.outbox}
    assert set(by_address) == {"anna@example.ch", "bruno@example.ch"}
    for signup, other in ((a, b), (b, a)):
        sent = by_address[signup.email]
        assert sent.to == [signup.email] and sent.cc == [] and sent.bcc == []
        assert sent.subject == "Note about «Play afternoon»"
        html = sent.alternatives[0][0]
        assert "Bring indoor shoes" in sent.body and "Bring indoor shoes" in html
        assert signup_urls(signup).manage in sent.body and signup_urls(signup).manage in html
        for text in (sent.body, html):
            assert other.email not in text and other.token not in text and other.name not in text
    assert (note.recipients, note.failed, note.include_waiting) == (2, 0, False)
    assert note.text == "Bring indoor shoes"
    assert (note.sent_by, note.sent_by_name) == (organiser, "organiser")
    assert list(s.notes.all()) == [note]


def test_the_waiting_list_gets_it_when_ticked(organiser):
    s = make_session()
    make_signup(s, email="anna@example.ch")
    make_signup(s, email="will@example.ch", status=Signup.Status.WAITING)
    note = services.send_note(s, "Bring shoes", True, organiser)
    assert sorted(m.to[0] for m in mail.outbox) == ["anna@example.ch", "will@example.ch"]
    assert (note.recipients, note.include_waiting) == (2, True)


def test_text_is_normalised_before_it_is_stored_and_sent(organiser):
    s = make_session()
    make_signup(s)
    note = services.send_note(s, "  \r\nFirst line\r\nsecond\rthird \n\n", False, organiser)
    assert note.text == "First line\nsecond\nthird"
    assert SessionNote.objects.get().text == "First line\nsecond\nthird"
    assert "First line\nsecond\nthird\n" in mail.outbox[0].body


def test_the_note_is_stored_before_the_emails_go_out(organiser, recorder):
    s = make_session()
    make_signup(s)
    make_signup(s)
    services.send_note(s, "Bring shoes", False, organiser)
    assert recorder.notes_seen == [[0], [0]]


def test_a_failing_send_is_counted_warned_and_stored_and_the_others_still_go(
    organiser, recorder, caplog
):
    s = make_session()
    a = make_signup(s)
    b = make_signup(s)
    c = make_signup(s)
    recorder.fail = {b.pk}
    with caplog.at_level(logging.WARNING, logger="signups"):
        note = services.send_note(s, "Bring shoes", False, organiser)
    assert [pk for pk, _message in recorder.sent] == [a.pk, c.pk]
    assert (note.recipients, note.failed) == (3, 1)
    assert SessionNote.objects.get().failed == 1
    assert f"sign-up {b.pk}" in caplog.text
    assert b.name not in caplog.text and b.email not in caplog.text  # Ruling 252: no names in logs


@pytest.mark.parametrize("sent_at", [
    dt.datetime(2027, 1, 15, 13, 2, tzinfo=UTC),  # winter: Zurich is UTC+1
    dt.datetime(2027, 7, 15, 12, 2, tzinfo=UTC),  # summer: Zurich is UTC+2
])
def test_the_same_note_again_within_ten_minutes_is_refused_with_the_local_time(organiser, sent_at):
    s = make_session(starts_at=sent_at + timedelta(days=3))
    make_signup(s)
    services.send_note(s, "Bring shoes\nand a snack", False, organiser, now=sent_at)
    with pytest.raises(services.NoteAlreadySent) as refused:
        # A reload or double click; the browser sends CRLF, which counts as the same text.
        services.send_note(
            s, "Bring shoes\r\nand a snack ", False, organiser, now=sent_at + timedelta(minutes=10)
        )
    assert str(refused.value) == "This note was already sent at 14:02 to 1 family."
    assert len(mail.outbox) == 1
    assert SessionNote.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_two_sends_of_the_same_note_at_once_send_it_once(monkeypatch, organiser):
    """A double click arrives as two requests at the same moment: the session lock makes
    the second wait until the first has stored its note, which holds every family it is
    for, and then refuses. The first is still sending then: the second waits for its
    outcome and repeats it, since the browser shows only the second's answer (Ruling 251)."""
    s = make_session()
    make_signup(s, email="anna@example.ch")
    bruno = make_signup(s, email="bruno@example.ch")
    both_inside = threading.Barrier(2)
    original = notes.note_recipients

    def slow_recipients(session, include_waiting):
        try:  # inside the locked transaction: hold it open for the other request
            both_inside.wait(timeout=0.5)
        except threading.BrokenBarrierError:
            pass  # the other request is waiting for the lock, as it should
        return original(session, include_waiting)

    class SlowMailServer(EmailNotifier):
        """Takes its time, so the second request comes while the first is sending; refuses Bruno."""

        def send(self, signup, message):
            time.sleep(0.4)
            if signup.pk == bruno.pk:
                raise NotificationError("mailbox unavailable")
            super().send(signup, message)

    monkeypatch.setattr(notes, "note_recipients", slow_recipients)
    monkeypatch.setattr(services, "get_notifier", SlowMailServer)
    results = [None, None]

    def run(index):
        try:
            results[index] = services.send_note(
                Session.objects.get(pk=s.pk), "Bring shoes", False, organiser
            )
        except Exception as exc:  # the outcome this test checks
            results[index] = exc
        finally:
            connection.close()

    threads = [threading.Thread(target=run, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(type(r).__name__ for r in results) == ["NoteAlreadySent", "SessionNote"], results
    note = SessionNote.objects.get()
    assert [m.to[0] for m in mail.outbox] == ["anna@example.ch"]  # Bruno once, and refused
    assert (note.not_reached, note.failed, note.sending) == ([bruno.pk], 1, False)
    [refused] = [r for r in results if isinstance(r, services.NoteAlreadySent)]
    assert not refused.note.sending  # it waited for the first request's outcome
    sent_at = timezone.localtime(note.sent_at)
    assert str(refused) == f"This note was already sent at {sent_at:%H:%M} to 1 of 2 families."


def test_a_count_that_changed_before_the_lock_stores_and_sends_nothing(organiser, recorder):
    s = make_session()
    make_signup(s)
    make_signup(s)
    with pytest.raises(services.NoteCountChanged) as changed:
        services.send_note(s, "Bring shoes", False, organiser, expected=1)
    assert changed.value.count == 2
    assert SessionNote.objects.count() == 0 and recorder.sent == []


def test_the_expected_count_is_sent(organiser, recorder):
    s = make_session()
    make_signup(s)
    make_signup(s)
    note = services.send_note(s, "Bring shoes", False, organiser, expected=2)
    assert note.recipients == 2 and len(recorder.sent) == 2


def test_the_same_note_after_ten_minutes_or_another_text_is_sent(organiser):
    sent_at = timezone.now()
    s = make_session()
    make_signup(s)
    services.send_note(s, "Bring shoes", False, organiser, now=sent_at)
    services.send_note(s, "Bring a lantern", False, organiser, now=sent_at + timedelta(minutes=1))
    services.send_note(
        s, "Bring shoes", False, organiser, now=sent_at + timedelta(minutes=10, seconds=1)
    )
    assert SessionNote.objects.count() == 3 and len(mail.outbox) == 3


def test_the_same_text_for_another_session_is_not_a_repeat(organiser):
    first, second = make_session(), make_session()
    make_signup(first)
    make_signup(second)
    services.send_note(first, "Bring shoes", False, organiser)
    services.send_note(second, "Bring shoes", False, organiser)
    assert SessionNote.objects.count() == 2


def test_the_sender_may_be_gone_later(organiser):
    s = make_session()
    make_signup(s)
    services.send_note(s, "Bring shoes", False, organiser)
    organiser.delete()
    note = SessionNote.objects.get()
    assert note.sent_by is None and note.sent_by_name == "organiser"


# --- each family once, and the outcome kept (Rulings 251, 252, 254) -----------------

def test_the_note_keeps_which_families_it_reached_and_which_not(organiser, recorder):
    s = make_session()
    a, b, c = make_signup(s), make_signup(s), make_signup(s)
    recorder.fail = {b.pk}
    note = services.send_note(s, "Bring shoes", False, organiser)
    stored = SessionNote.objects.get()
    assert (stored.reached, stored.not_reached) == ([a.pk, c.pk], [b.pk])
    assert (stored.recipients, stored.failed, stored.sending) == (3, 1, False)
    assert (note.reached, note.not_reached, note.sending) == ([a.pk, c.pk], [b.pk], False)


def test_while_the_emails_go_out_the_note_holds_every_family_it_is_for(organiser, recorder):
    """So a second request meanwhile leaves them all out; the outcome replaces it after."""
    s = make_session()
    a, b = make_signup(s), make_signup(s)
    services.send_note(s, "Bring shoes", False, organiser)
    assert recorder.outcomes_seen == [[([a.pk, b.pk], True)]] * 2


def test_a_family_that_got_the_note_is_left_out_the_next_time(organiser, recorder):
    s = make_session()
    a, b = make_signup(s), make_signup(s)
    recorder.fail = {b.pk}
    services.send_note(s, "Bring shoes", False, organiser)
    recorder.fail, recorder.sent = set(), []
    again = services.send_note(s, "Bring shoes\r\n", False, organiser)
    assert [pk for pk, _message in recorder.sent] == [b.pk]
    assert (again.recipients, again.reached, again.not_reached) == (1, [b.pk], [])
    assert a.pk not in again.reached


def test_a_note_that_reached_nobody_can_be_sent_again_at_once(organiser, recorder):
    s = make_session()
    a, b = make_signup(s), make_signup(s)
    recorder.fail = {a.pk, b.pk}
    first = services.send_note(s, "Bring shoes", False, organiser)
    assert (first.reached, first.not_reached) == ([], [a.pk, b.pk])
    recorder.fail = set()
    again = services.send_note(s, "Bring shoes", False, organiser)
    assert [pk for pk, _message in recorder.sent] == [a.pk, b.pk]
    assert again.reached == [a.pk, b.pk] and SessionNote.objects.count() == 2


def test_ticking_the_waiting_list_afterwards_reaches_the_waiting_families_only(organiser, recorder):
    s = make_session()
    anna = make_signup(s)
    will = make_signup(s, status=Signup.Status.WAITING)
    services.send_note(s, "Bring shoes", False, organiser)
    again = services.send_note(s, "Bring shoes", True, organiser, expected=1)
    assert [pk for pk, _message in recorder.sent] == [anna.pk, will.pk]
    assert (again.recipients, again.reached, again.include_waiting) == (1, [will.pk], True)


def test_the_expected_count_is_of_the_families_left(organiser, recorder):
    s = make_session()
    make_signup(s)
    make_signup(s, status=Signup.Status.WAITING)
    services.send_note(s, "Bring shoes", False, organiser)
    with pytest.raises(services.NoteCountChanged) as changed:
        services.send_note(s, "Bring shoes", True, organiser, expected=2)
    assert changed.value.count == 1 and SessionNote.objects.count() == 1


def test_with_nobody_left_the_refusal_repeats_that_sends_outcome(organiser, recorder):
    sent_at = dt.datetime(2027, 1, 15, 13, 2, tzinfo=UTC)
    s = make_session(starts_at=sent_at + timedelta(days=3))
    make_signup(s)
    make_signup(s)
    gone = make_signup(s)
    recorder.fail = {gone.pk}
    services.send_note(s, "Bring shoes", False, organiser, now=sent_at)
    Signup.objects.filter(pk=gone.pk).update(status=Signup.Status.CANCELLED)  # nobody left to try
    with pytest.raises(services.NoteAlreadySent) as refused:
        services.send_note(s, "Bring shoes", False, organiser, now=sent_at + timedelta(minutes=5))
    assert str(refused.value) == "This note was already sent at 14:02 to 2 of 3 families."
    assert refused.value.note.failed == 1
    assert SessionNote.objects.count() == 1


def test_with_nobody_left_after_several_sends_the_refusal_counts_them_all(organiser, recorder):
    """The confirmed families at 14:02, the waiting one at 14:05: a third send says both."""
    sent_at = dt.datetime(2027, 1, 15, 13, 2, tzinfo=UTC)
    s = make_session(starts_at=sent_at + timedelta(days=3))
    make_signup(s)
    make_signup(s)
    make_signup(s, status=Signup.Status.WAITING)
    services.send_note(s, "Bring shoes", False, organiser, now=sent_at)
    services.send_note(s, "Bring shoes", True, organiser, now=sent_at + timedelta(minutes=3))
    with pytest.raises(services.NoteAlreadySent) as refused:
        services.send_note(s, "Bring shoes", True, organiser, now=sent_at + timedelta(minutes=5))
    assert str(refused.value) == "This note was already sent at 14:05 to 3 families."
    assert refused.value.failed == 0
    assert SessionNote.objects.count() == 2


def test_the_refusal_names_the_note_that_reached_the_families(organiser, recorder):
    """A later note that reached none of them (say, to a family since gone) is not the one."""
    sent_at = dt.datetime(2027, 1, 15, 13, 2, tzinfo=UTC)
    s = make_session(starts_at=sent_at + timedelta(days=3))
    make_signup(s)
    late = make_signup(s)
    Signup.objects.filter(pk=late.pk).update(status=Signup.Status.PENDING)
    services.send_note(s, "Bring shoes", False, organiser, now=sent_at)
    Signup.objects.filter(pk=late.pk).update(status=Signup.Status.CONFIRMED)
    recorder.fail = {late.pk}
    services.send_note(s, "Bring shoes", False, organiser, now=sent_at + timedelta(minutes=2))
    Signup.objects.filter(pk=late.pk).update(status=Signup.Status.CANCELLED)
    with pytest.raises(services.NoteAlreadySent) as refused:
        services.send_note(s, "Bring shoes", False, organiser, now=sent_at + timedelta(minutes=5))
    assert str(refused.value) == "This note was already sent at 14:02 to 1 family."


def test_a_refused_request_waits_only_a_while_for_a_note_still_going_out(organiser, monkeypatch):
    """A note whose sending never ended (its worker was killed) holds its families for ten
    minutes; a request refused meanwhile waits a little, then says when it went out."""
    monkeypatch.setattr(services, "NOTE_OUTCOME_WAIT", 0.3)
    sent_at = dt.datetime(2027, 1, 15, 13, 2, tzinfo=UTC)
    s = make_session(starts_at=sent_at + timedelta(days=3))
    anna = make_signup(s)
    SessionNote.objects.create(
        session=s, text="Bring shoes", recipients=1, reached=[anna.pk], sending=True, sent_at=sent_at
    )
    started = time.monotonic()
    with pytest.raises(services.NoteAlreadySent) as refused:
        services.send_note(s, "Bring shoes", False, organiser, now=sent_at + timedelta(minutes=1))
    assert 0.3 <= time.monotonic() - started < 2
    assert str(refused.value) == "This note was already sent at 14:02."
    assert mail.outbox == []


def test_an_unexpected_error_is_logged_with_its_traceback_and_the_others_still_go(
    organiser, recorder, caplog
):
    s = make_session()
    a, b, c = make_signup(s), make_signup(s), make_signup(s)
    recorder.raise_for = {b.pk: RuntimeError("template broke")}
    with caplog.at_level(logging.WARNING, logger="signups"):
        note = services.send_note(s, "Bring shoes", False, organiser)
    assert [pk for pk, _message in recorder.sent] == [a.pk, c.pk]
    assert (note.reached, note.not_reached, note.failed) == ([a.pk, c.pk], [b.pk], 1)
    [record] = [r for r in caplog.records if f"sign-up {b.pk}" in r.getMessage()]
    assert record.exc_info and record.exc_info[0] is RuntimeError
    assert b.name not in caplog.text


class Interrupted(BaseException):
    """Stands for what no except clause catches, such as the worker being stopped."""


def test_an_interrupted_send_still_stores_its_outcome(organiser, recorder):
    s = make_session()
    a, b, c = make_signup(s), make_signup(s), make_signup(s)
    recorder.raise_for = {b.pk: Interrupted()}
    with pytest.raises(Interrupted):
        services.send_note(s, "Bring shoes", False, organiser)
    stored = SessionNote.objects.get()
    assert (stored.reached, stored.not_reached) == ([a.pk], [b.pk, c.pk])
    assert (stored.recipients, stored.failed, stored.sending) == (3, 2, False)


# --- the record goes with its session (§8.15) --------------------------------------

def test_notes_are_deleted_with_their_session(organiser):
    s = make_session(is_example=True)
    make_signup(s)
    services.send_note(s, "Bring shoes", False, organiser)
    Session.objects.filter(pk=s.pk).delete()
    assert SessionNote.objects.count() == 0


def test_newest_note_first(organiser):
    s = make_session()
    make_signup(s)
    now = timezone.now()
    old = services.send_note(s, "First", False, organiser, now=now - timedelta(hours=1))
    new = services.send_note(s, "Second", False, organiser, now=now)
    assert list(s.notes.all()) == [new, old]


def test_no_migration_is_missing():
    out = StringIO()
    call_command("makemigrations", "--check", "--dry-run", stdout=out)


# --- the page (Rulings 198, 201, 204, §8.5, §8.10, §8.11, §8.17) --------------------

def note_url(session):
    return reverse("admin:signups_session_note", args=[session.pk])


def change_url(session):
    return reverse("admin:signups_session_change", args=[session.pk])


def staff_client(client, *codenames):
    user = User.objects.create_user("helper", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    client.force_login(user)
    return client


def page(client, session, **data):
    """GET the note page, or POST ``data`` to it; the response's text."""
    if data:
        response = client.post(note_url(session), data, **EN)
    else:
        response = client.get(note_url(session), **EN)
    assert response.status_code == 200
    return response.content.decode()


def srcdoc(html):
    return htmllib.unescape(re.search(r'<iframe[^>]*srcdoc="([^"]*)"', html).group(1))


def messages_of(response):
    return [str(m) for m in get_messages(response.wsgi_request)]


def test_page_for_a_session_ahead_running_or_an_example(admin_client):
    ahead = make_session()
    running = make_session(starts_at=timezone.now() - timedelta(minutes=30))
    example = make_session(is_example=True)
    for session in (ahead, running, example):
        assert admin_client.get(note_url(session), **EN).status_code == 200


def test_no_page_for_a_cancelled_or_ended_or_unknown_session(admin_client):
    cancelled = make_session(cancelled_at=timezone.now())
    ended = make_session(starts_at=timezone.now() - timedelta(hours=3))
    for session in (cancelled, ended):
        assert admin_client.get(note_url(session)).status_code == 404
        assert admin_client.post(note_url(session), {"text": "Hi", "send": "1", "expected": "0"}).status_code == 404
    assert admin_client.get(reverse("admin:signups_session_note", args=[99999])).status_code == 404


def test_page_needs_the_change_permission(client):
    s = make_session()
    make_signup(s)
    staff_client(client, "view_session")
    assert client.get(note_url(s)).status_code == 403
    assert client.post(note_url(s), {"text": "Hi", "send": "1", "expected": "1"}).status_code == 403
    assert mail.outbox == []


def test_page_needs_login(client):
    response = client.get(note_url(make_session()))
    assert response.status_code == 302 and "login" in response["Location"]


def test_page_for_an_organiser_who_may_change_sessions(client):
    s = make_session()
    staff_client(client, "change_session")
    assert client.get(note_url(s), **EN).status_code == 200


def test_empty_form_says_who_it_goes_to(admin_client):
    s = make_session(title="Play afternoon")
    make_signup(s)
    make_signup(s)
    make_signup(s, status=Signup.Status.WAITING)
    make_signup(s, name="Meier", email="")
    make_signup(s, name="Rossi", email="")
    make_signup(s, name="Pending Pete", email="", status=Signup.Status.PENDING)
    html = page(admin_client, s)
    assert "<h1>Write to the families</h1>" in html
    assert "Play afternoon" in html
    assert "Goes to 2 families." in html
    assert "No email address, please tell them yourself: Meier, Rossi" in html
    assert "Pending Pete" not in html
    assert re.search(r'<label[^>]*for="id_text"[^>]*>Note', html)
    assert re.search(r'<textarea[^>]*maxlength="1000"', html)
    assert re.search(r'<label[^>]*for="id_include_waiting"[^>]*>Also the waiting list', html)
    assert 'value="Preview"' in html
    assert "<iframe" not in html and 'name="send"' not in html


def test_one_family(admin_client):
    s = make_session()
    make_signup(s)
    assert "Goes to 1 family." in page(admin_client, s)


def test_names_without_email_are_escaped_and_at_most_twenty(admin_client):
    s = make_session()
    make_signup(s, name="<b>Bold</b>", email="")
    for n in range(24):
        make_signup(s, name=f"Family {n:02d}", email="")
    html = page(admin_client, s)
    assert "&lt;b&gt;Bold&lt;/b&gt;, Family 00" in html and "<b>Bold</b>" not in html
    assert "Family 18 and 5 more" in html
    assert "Family 19" not in html


def test_waiting_families_without_email_are_named_when_ticked(admin_client):
    s = make_session()
    make_signup(s, name="Rossi", email="", status=Signup.Status.WAITING)
    make_signup(s, status=Signup.Status.WAITING)
    assert "Rossi" not in page(admin_client, s)
    html = page(admin_client, s, text="Hi", include_waiting="on")
    assert "No email address, please tell them yourself: Rossi" in html
    assert "Goes to 1 family." in html


@pytest.mark.parametrize("text", ["", "   \r\n  ", "x" * 1001])
def test_empty_or_too_long_notes_are_refused(admin_client, text):
    s = make_session()
    make_signup(s)
    html = page(admin_client, s, text=text)
    assert 'class="errorlist"' in html
    assert "<iframe" not in html and 'name="send"' not in html


def test_a_thousand_characters_are_accepted_and_a_line_break_counts_once(admin_client):
    s = make_session()
    make_signup(s)
    assert "<iframe" in page(admin_client, s, text="x" * 1000)
    html = page(admin_client, s, text="x" * 500 + "\r\n" + "y" * 499)  # 1001 as sent, 1000 kept
    assert 'class="errorlist"' not in html and "<iframe" in html


def test_preview_shows_the_email_the_count_and_the_send_button(admin_client):
    s = make_session(title="Play afternoon")
    first = make_signup(s, name="Anna")
    second = make_signup(s, name="Bruno")
    html = page(admin_client, s, text="Bring <shoes>\r\nand a snack")
    frame = re.search(r"<iframe[^>]*>", html).group(0)
    # Same origin, so the page can fit the frame to the email; never scripts inside it.
    assert 'sandbox="allow-same-origin"' in frame and "allow-scripts" not in frame and "title=" in frame
    assert "data-fit-height" in frame
    email = srcdoc(html)
    assert "Hello Anna," in email  # the first family, as it will get it
    assert "Bring &lt;shoes&gt;<br>and a snack" in email
    assert "A note from Family Club about «Play afternoon»:" in email
    for signup in (first, second):  # no family's link in the organiser's page
        assert signup.token not in html
    assert 'href="#"' in email
    assert html.count("Goes to 2 families.") == 2  # above the form and with the preview
    assert re.search(r'<input type="submit" name="send" value="Send to 2 families"', html)
    assert 'name="expected" value="2"' in html
    assert re.search(
        r'<input type="hidden" name="previewed_text" value="Bring &lt;shoes&gt;\nand a snack"', html
    )
    assert '<input type="hidden" name="previewed_waiting" value="0">' in html  # not ticked
    assert mail.outbox == [] and SessionNote.objects.count() == 0


def test_preview_keeps_the_text_in_the_box(admin_client):
    s = make_session()
    make_signup(s)
    html = page(admin_client, s, text="Bring shoes", include_waiting="on")
    assert re.search(r"<textarea[^>]*>\s*Bring shoes</textarea>", html)
    assert re.search(r'<input type="checkbox" name="include_waiting"[^>]*checked', html)
    assert '<input type="hidden" name="previewed_waiting" value="1">' in html


def test_preview_send_singular(admin_client):
    s = make_session()
    make_signup(s)
    html = page(admin_client, s, text="Hi")
    assert 'value="Send to 1 family"' in html


def test_nobody_to_write_to_shows_the_count_and_no_send_button(admin_client):
    s = make_session()
    make_signup(s, name="Meier", email="")
    html = page(admin_client, s)
    assert "Goes to 0 families." in html
    html = page(admin_client, s, text="Bring shoes")
    assert "Goes to 0 families." in html
    assert "<iframe" in html and "Hello Anna," in srcdoc(html)  # a placeholder family
    assert 'name="send"' not in html
    response = admin_client.post(
        note_url(s), {"text": "Bring shoes", "previewed_text": "Bring shoes", "send": "1", "expected": "0"}, **EN
    )
    assert response.status_code == 200 and mail.outbox == [] and SessionNote.objects.count() == 0


def test_a_changed_count_shows_the_preview_again_and_sends_nothing(admin_client):
    s = make_session()
    make_signup(s)
    make_signup(s)
    response = admin_client.post(
        note_url(s), {"text": "Bring shoes", "previewed_text": "Bring shoes", "send": "1", "expected": "1"}, **EN
    )
    html = response.content.decode()
    assert response.status_code == 200
    assert "The number of families changed; check and send again." in html
    assert "Goes to 2 families." in html and 'value="Send to 2 families"' in html
    assert "<iframe" in html
    assert mail.outbox == [] and SessionNote.objects.count() == 0


def test_a_family_joining_between_the_check_and_the_lock_shows_the_preview_again(
    admin_client, monkeypatch
):
    s = make_session()
    make_signup(s)
    original = services.send_note
    calls = []

    def joining_meanwhile(*args, **kwargs):
        # The page has counted one family; another signs up before the lock is taken.
        calls.append(kwargs.get("expected"))
        make_signup(s, name="Late Lina", email="lina@example.ch")
        return original(*args, **kwargs)

    monkeypatch.setattr(services, "send_note", joining_meanwhile)
    response = admin_client.post(
        note_url(s), {"text": "Bring shoes", "previewed_text": "Bring shoes", "send": "1", "expected": "1"}, **EN
    )
    html = response.content.decode()
    assert response.status_code == 200
    assert calls == [1]  # the page passed the count it checked
    assert "The number of families changed; check and send again." in html
    assert "Goes to 2 families." in html and 'value="Send to 2 families"' in html
    assert 'name="expected" value="2"' in html and "<iframe" in html
    assert mail.outbox == [] and SessionNote.objects.count() == 0
    assert LogEntry.objects.count() == 0


@pytest.mark.parametrize("expected", ["", "two", "-1"])
def test_a_missing_or_odd_count_sends_nothing(admin_client, expected):
    s = make_session()
    make_signup(s)
    admin_client.post(
        note_url(s), {"text": "Bring shoes", "previewed_text": "Bring shoes", "send": "1", "expected": expected}, **EN
    )
    assert mail.outbox == [] and SessionNote.objects.count() == 0


def test_send_rechecks_the_text(admin_client):
    s = make_session()
    make_signup(s)
    response = admin_client.post(
        note_url(s), {"text": "x" * 1001, "previewed_text": "x" * 1001, "send": "1", "expected": "1"}, **EN
    )
    assert response.status_code == 200 and 'class="errorlist"' in response.content.decode()
    assert mail.outbox == [] and SessionNote.objects.count() == 0


def test_get_never_sends(admin_client):
    s = make_session()
    make_signup(s)
    admin_client.get(note_url(s), {"text": "Hi", "send": "1", "expected": "1"}, **EN)
    assert mail.outbox == [] and SessionNote.objects.count() == 0


def test_send_needs_the_csrf_token():
    s = make_session()
    make_signup(s)
    user = User.objects.create_superuser("boss", password="unused")
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    response = client.post(note_url(s), {"text": "Hi", "send": "1", "expected": "1"})
    assert response.status_code == 403 and mail.outbox == []


def send(client, session, text="Bring indoor shoes", expected=None, **extra):
    """Press Send on the preview of ``text``: the box and its hidden copies say the same."""
    waiting = bool(extra.get("include_waiting"))
    if expected is None:  # the families the preview would count: those the note has not reached
        families = notes.note_families(session, notes.normalise_note(text), waiting, timezone.now())
        expected = len(families.to_send)
    data = {
        "text": text, "previewed_text": text, "previewed_waiting": "1" if waiting else "0",
        "send": "1", "expected": str(expected), **extra,
    }
    return client.post(note_url(session), data, **EN)


def test_send_emails_each_family_and_lands_on_the_session_page(admin_client):
    s = make_session(title="Play afternoon")
    make_signup(s, email="anna@example.ch")
    make_signup(s, email="bruno@example.ch")
    make_signup(s, email="will@example.ch", status=Signup.Status.WAITING)
    response = send(admin_client, s)
    assert response.status_code == 302 and response["Location"] == change_url(s)
    assert sorted(m.to[0] for m in mail.outbox) == ["anna@example.ch", "bruno@example.ch"]
    assert all(m.subject == "Note about «Play afternoon»" for m in mail.outbox)
    assert messages_of(response) == ["Note sent to 2 families."]
    note = SessionNote.objects.get()
    assert (note.recipients, note.failed, note.include_waiting) == (2, 0, False)
    assert note.sent_by_name == "admin"


def test_send_with_the_waiting_list(admin_client):
    s = make_session()
    make_signup(s, email="anna@example.ch")
    make_signup(s, email="will@example.ch", status=Signup.Status.WAITING)
    response = send(admin_client, s, include_waiting="on")
    assert sorted(m.to[0] for m in mail.outbox) == ["anna@example.ch", "will@example.ch"]
    assert messages_of(response) == ["Note sent to 2 families."]
    assert SessionNote.objects.get().include_waiting


def test_send_singular_message(admin_client):
    s = make_session()
    make_signup(s)
    assert messages_of(send(admin_client, s)) == ["Note sent to 1 family."]


def test_send_writes_the_history(admin_client):
    s = make_session()
    make_signup(s)
    make_signup(s)
    send(admin_client, s)
    entry = LogEntry.objects.get()
    assert (entry.action_flag, entry.object_id) == (CHANGE, str(s.pk))
    assert entry.get_change_message() == "Note sent to 2 families."
    history = admin_client.get(reverse("admin:signups_session_history", args=[s.pk]), **EN)
    assert "Note sent to 2 families." in history.content.decode()


def test_failed_sends_are_warned_and_the_note_kept(admin_client, recorder):
    s = make_session()
    a = make_signup(s)
    b = make_signup(s)
    make_signup(s)
    recorder.fail = {a.pk, b.pk}
    shown = messages_of(send(admin_client, s))
    assert shown == [
        "Note sent to 1 family.",
        "2 emails could not be sent. Please tell those people yourself.",
    ]
    assert SessionNote.objects.get().failed == 2


def test_when_every_send_fails_only_the_warning_shows(admin_client, recorder):
    s = make_session()
    a = make_signup(s)
    recorder.fail = {a.pk}
    shown = messages_of(send(admin_client, s))
    assert shown == ["1 email could not be sent. Please tell that person yourself."]
    assert SessionNote.objects.get().failed == 1


def test_history_counts_the_families_reached_when_some_sends_fail(admin_client, recorder):
    s = make_session()
    a = make_signup(s)
    make_signup(s)
    recorder.fail = {a.pk}
    send(admin_client, s)
    assert LogEntry.objects.get().get_change_message() == "Note sent to 1 family."


def test_history_says_when_the_note_reached_no_family(admin_client, recorder):
    s = make_session()
    a = make_signup(s)
    b = make_signup(s)
    recorder.fail = {a.pk, b.pk}
    shown = messages_of(send(admin_client, s))
    assert shown == ["2 emails could not be sent. Please tell those people yourself."]
    entry = LogEntry.objects.get()
    assert (entry.action_flag, entry.object_id) == (CHANGE, str(s.pk))
    assert entry.get_change_message() == "The note could not be sent to any family."


def test_a_second_send_of_the_same_note_is_refused(admin_client):
    s = make_session()
    make_signup(s)
    send(admin_client, s, text="Bring shoes")
    admin_client.get(change_url(s), **EN)  # shows (and so clears) "Note sent to 1 family."
    response = send(admin_client, s, text="Bring shoes")
    assert response.status_code == 302 and response["Location"] == change_url(s)
    sent_at = timezone.localtime(SessionNote.objects.get().sent_at)
    assert messages_of(response) == [f"This note was already sent at {sent_at:%H:%M} to 1 family."]
    assert len(mail.outbox) == 1 and SessionNote.objects.count() == 1


def test_preview_leaves_out_the_families_that_already_got_the_note(admin_client):
    s = make_session()
    make_signup(s, name="Anna")
    make_signup(s, name="Bruno")
    make_signup(s, name="Will", status=Signup.Status.WAITING)
    send(admin_client, s, text="Bring shoes")
    sent_at = timezone.localtime(SessionNote.objects.get().sent_at)
    html = page(admin_client, s, text="Bring shoes", include_waiting="on")
    assert f"2 families already got this note at {sent_at:%H:%M} and are left out." in html
    assert "Goes to 1 family." in html and 'value="Send to 1 family"' in html
    assert 'name="expected" value="1"' in html
    email = srcdoc(html)
    assert "Hello Will," in email  # the first family it goes to: a waiting one, told so
    assert "You are number 1 on the waiting list." in email
    assert "already sent" not in html


def test_preview_says_so_when_one_family_already_got_it(admin_client):
    s = make_session()
    make_signup(s)
    make_signup(s, status=Signup.Status.WAITING)
    send(admin_client, s, text="Bring shoes")
    html = page(admin_client, s, text="Bring shoes", include_waiting="on")
    assert re.search(r"1 family already got this note at \d\d:\d\d and is left out\.", html)


def test_preview_of_another_text_leaves_nobody_out(admin_client):
    s = make_session()
    make_signup(s)
    send(admin_client, s, text="Bring shoes")
    html = page(admin_client, s, text="Bring a lantern")
    assert "left out" not in html and 'value="Send to 1 family"' in html


def test_preview_with_nobody_left_says_the_note_was_already_sent(admin_client, recorder):
    s = make_session()
    make_signup(s)
    make_signup(s)
    gone = make_signup(s)
    recorder.fail = {gone.pk}
    send(admin_client, s, text="Bring shoes")
    Signup.objects.filter(pk=gone.pk).update(status=Signup.Status.CANCELLED)
    sent_at = timezone.localtime(SessionNote.objects.get().sent_at)
    html = page(admin_client, s, text="Bring shoes")
    assert f"This note was already sent at {sent_at:%H:%M} to 2 of 3 families." in html
    assert "Goes to 0 families." in html
    assert 'name="send"' not in html and "left out" not in html


def test_preview_with_nobody_left_after_two_sends_counts_both(admin_client):
    s = make_session()
    make_signup(s)
    make_signup(s, status=Signup.Status.WAITING)
    send(admin_client, s, text="Bring shoes")
    send(admin_client, s, text="Bring shoes", include_waiting="on")
    html = page(admin_client, s, text="Bring shoes", include_waiting="on")
    assert re.search(r"This note was already sent at \d\d:\d\d to 2 families\.", html)
    assert 'name="send"' not in html


def test_a_second_send_repeats_the_first_sends_outcome(admin_client, recorder):
    """A double click: the browser shows only the second answer, so it says what the
    first did, failures included; the names stay on the session page (Ruling 252)."""
    s = make_session()
    make_signup(s, name="Anna")
    meier = make_signup(s, name="Meier")
    recorder.fail = {meier.pk}
    first = messages_of(send(admin_client, s, text="Bring shoes"))
    admin_client.get(change_url(s), **EN)  # shows (and so clears) the first send's messages
    Signup.objects.filter(pk=meier.pk).update(status=Signup.Status.CANCELLED)
    sent_at = timezone.localtime(SessionNote.objects.get().sent_at)
    shown = messages_of(send(admin_client, s, text="Bring shoes", expected=1))
    assert shown == [
        f"This note was already sent at {sent_at:%H:%M} to 1 of 2 families.",
        "1 email could not be sent. Please tell that person yourself.",
    ]
    assert all("Meier" not in m for m in first + shown)
    assert SessionNote.objects.count() == 1 and LogEntry.objects.count() == 1


def test_after_every_send_failed_the_same_note_goes_out_at_once(admin_client, recorder):
    s = make_session()
    a, b = make_signup(s), make_signup(s)
    recorder.fail = {a.pk, b.pk}
    send(admin_client, s, text="Bring shoes")
    admin_client.get(change_url(s), **EN)  # shows (and so clears) the warning
    recorder.fail = set()
    html = page(admin_client, s, text="Bring shoes")
    assert 'value="Send to 2 families"' in html and "left out" not in html
    assert messages_of(send(admin_client, s, text="Bring shoes")) == ["Note sent to 2 families."]
    assert [pk for pk, _message in recorder.sent] == [a.pk, b.pk]


def test_ticking_the_waiting_list_afterwards_sends_to_the_waiting_families_only(admin_client, recorder):
    s = make_session()
    make_signup(s)
    will = make_signup(s, status=Signup.Status.WAITING)
    send(admin_client, s, text="Bring shoes")
    admin_client.get(change_url(s), **EN)  # shows (and so clears) "Note sent to 1 family."
    recorder.sent = []
    shown = messages_of(send(admin_client, s, text="Bring shoes", include_waiting="on"))
    assert shown == ["Note sent to 1 family."]
    assert [pk for pk, _message in recorder.sent] == [will.pk]


# --- what is sent is what is in the box (Ruling 248) ---------------------------------

def test_send_with_a_text_changed_after_the_preview_shows_the_preview_again(admin_client):
    s = make_session()
    make_signup(s)
    page(admin_client, s, text="We meet at 13 Uhr")
    # The organiser corrects the box below the preview, then presses Send.
    response = admin_client.post(note_url(s), {
        "text": "We meet at 12 Uhr", "previewed_text": "We meet at 13 Uhr", "previewed_waiting": "0",
        "send": "1", "expected": "1",
    }, **EN)
    html = response.content.decode()
    assert response.status_code == 200
    assert "The note changed since the preview; check and send again." in html
    assert "12 Uhr" in srcdoc(html) and "13 Uhr" not in srcdoc(html)
    assert '<input type="hidden" name="previewed_text" value="We meet at 12 Uhr">' in html
    assert "The number of families changed" not in html
    assert mail.outbox == [] and SessionNote.objects.count() == 0
    send(admin_client, s, text="We meet at 12 Uhr")  # Send on the new preview
    [sent] = mail.outbox
    assert "We meet at 12 Uhr" in sent.body and "13 Uhr" not in sent.body


def test_ticking_the_waiting_list_after_the_preview_shows_the_preview_again(admin_client):
    s = make_session()
    make_signup(s)
    make_signup(s, status=Signup.Status.WAITING)
    response = admin_client.post(note_url(s), {
        "text": "Bring shoes", "include_waiting": "on",
        "previewed_text": "Bring shoes", "previewed_waiting": "0", "send": "1", "expected": "1",
    }, **EN)
    html = response.content.decode()
    assert "The note changed since the preview; check and send again." in html
    assert "Goes to 2 families." in html and 'value="Send to 2 families"' in html
    assert '<input type="hidden" name="previewed_waiting" value="1">' in html
    assert mail.outbox == [] and SessionNote.objects.count() == 0


def test_send_without_the_previews_copy_sends_nothing(admin_client):
    s = make_session()
    make_signup(s)
    response = admin_client.post(note_url(s), {"text": "Bring shoes", "send": "1", "expected": "1"}, **EN)
    assert response.status_code == 200
    assert "The note changed since the preview; check and send again." in response.content.decode()
    assert mail.outbox == [] and SessionNote.objects.count() == 0


def test_a_line_break_sent_as_crlf_is_the_same_note(admin_client):
    s = make_session()
    make_signup(s)
    response = admin_client.post(note_url(s), {
        "text": "Bring shoes\r\nand a snack", "previewed_text": "Bring shoes\nand a snack\r\n",
        "previewed_waiting": "0", "send": "1", "expected": "1",
    }, **EN)
    assert response.status_code == 302 and len(mail.outbox) == 1


def test_the_box_and_send_are_one_form(admin_client):
    """Send posts the box itself; the preview's copies only check it (Ruling 248)."""
    s = make_session()
    make_signup(s)
    html = page(admin_client, s, text="Bring shoes")
    [form] = re.findall(r'<form method="post" class="note-form"[^>]*>.*?</form>', html, re.S)
    for part in ('name="text"', 'name="include_waiting"', 'name="previewed_text"', 'name="send"', "<iframe"):
        assert part in form, part
    assert html.count("<form") == 2  # this one and the admin's sign-out form


# --- the buttons are pressed once (Ruling 253) -------------------------------------

def test_the_page_disables_its_buttons_when_the_form_is_sent(admin_client):
    s = make_session()
    make_signup(s)
    html = page(admin_client, s, text="Bring shoes")
    [script] = [js for js in re.findall(r"<script>(.*?)</script>", html, re.S) if "note-form" in js]
    assert '"submit"' in script and ".disabled = " in script
    assert "preventDefault" in script  # a second submit while the first is on its way
    assert "setTimeout" in script  # disabled after the submit event, so "send" is still posted


# --- the preview shows the subject (Ruling 255) --------------------------------------

def test_preview_shows_the_subject_above_the_email(admin_client):
    s = make_session(title="Fun <b>day</b>")
    make_signup(s)
    html = page(admin_client, s, text="Bring shoes")
    assert "Subject: Note about «Fun &lt;b&gt;day&lt;/b&gt;»" in html
    assert html.index("Subject: ") < html.index("<iframe")


# --- the history in the club's language (Ruling 256) ---------------------------------

def test_the_history_is_in_the_installations_language(admin_client, settings):
    settings.LANGUAGE_CODE = "de"
    s = make_session()
    make_signup(s)
    response = send(admin_client, s)
    assert messages_of(response) == ["Note sent to 1 family."]  # the organiser's own language
    with translation.override("de"):
        german = ngettext("Note sent to %(n)d family.", "Note sent to %(n)d families.", 1) % {"n": 1}
    assert german != "Note sent to 1 family."  # the catalogue has it
    assert LogEntry.objects.get().get_change_message() == german


def test_the_email_is_in_the_installations_language_under_an_english_browser(admin_client, settings):
    settings.LANGUAGE_CODE = "de"
    s = make_session(title="Spielnachmittag")
    make_signup(s, name="Anna")
    response = send(admin_client, s)
    [sent] = mail.outbox
    with translation.override("de"):
        assert sent.subject == gettext("Note about «%(title)s»") % {"title": "Spielnachmittag"}
        assert gettext("Hello %(name)s,") % {"name": "Anna"} in sent.body
    assert "Guten Tag Anna" in sent.body and "Meine Anmeldung verwalten" in sent.alternatives[0][0]
    assert "Hello Anna" not in sent.body
    assert messages_of(response) == ["Note sent to 1 family."]  # the organiser's own language


# --- the session page (Ruling 203, §8.18) ---------------------------------------

def session_page(client, session):
    response = client.get(change_url(session), **EN)
    assert response.status_code == 200
    return response.content.decode()


def notes_panel(html):
    if 'id="notes-heading"' not in html:
        return None
    return html.split('id="notes-heading"', 1)[1].split("</section>", 1)[0]


def words(html):
    """The text of some HTML, without its tags."""
    return re.sub(r"<[^>]+>", "", html)


def test_session_page_links_to_the_note_page(admin_client):
    s = make_session()
    panel = notes_panel(session_page(admin_client, s))
    assert f'href="{note_url(s)}"' in panel and "Write to the families" in panel
    assert "No notes sent yet." in panel


def test_session_page_panel_follows_the_share_panel(admin_client):
    html = session_page(admin_client, make_session())
    assert html.index('id="share-heading"') < html.index('id="notes-heading"')


@pytest.mark.parametrize("kind", ["cancelled", "ended"])
def test_no_link_when_a_note_is_not_allowed(admin_client, kind):
    if kind == "cancelled":
        s = make_session(cancelled_at=timezone.now())
    else:
        s = make_session(starts_at=timezone.now() - timedelta(hours=3))
    html = session_page(admin_client, s)
    assert note_url(s) not in html
    assert notes_panel(html) is None  # nothing sent, nothing to write


def test_no_link_for_view_only_organisers_but_the_record(client, organiser):
    s = make_session()
    make_signup(s)
    services.send_note(s, "Bring shoes", False, organiser)
    staff_client(client, "view_session")
    html = session_page(client, s)
    assert note_url(s) not in html
    panel = notes_panel(html)
    assert "Notes to the families" in html and "Bring shoes" in panel


def test_record_lists_each_note_newest_first(admin_client, organiser, settings):
    s = make_session()
    make_signup(s)
    make_signup(s)
    sent_at = dt.datetime(2027, 7, 15, 12, 2, tzinfo=UTC)
    services.send_note(s, "First line\nSecond <line>", False, organiser, now=sent_at)
    make_signup(s, email="")
    services.send_note(s, "One line only", False, organiser, now=sent_at + timedelta(hours=2))
    panel = notes_panel(session_page(admin_client, s))
    assert "Notes to the families" in session_page(admin_client, s)
    assert panel.index("One line only") < panel.index("First line")
    assert "July 15, 2027, 14:02 · 2 families · organiser" in panel
    assert "July 15, 2027, 16:02 · 2 families · organiser" in panel
    assert re.search(r"<details>\s*<summary>First line</summary>\s*<p>Second &lt;line&gt;</p>\s*</details>", panel)
    assert "<details><summary>One line only" not in panel and "One line only" in panel
    assert "No notes sent yet." not in panel


def test_record_counts_the_families_reached(admin_client, organiser, recorder):
    s = make_session()
    a = make_signup(s, name="Meier")
    make_signup(s)
    recorder.fail = {a.pk}
    services.send_note(s, "Bring shoes", False, organiser)
    assert "· 1 of 2 families · not reached: Meier ·" in words(notes_panel(session_page(admin_client, s)))


def test_record_names_the_families_not_reached(admin_client, organiser, recorder):
    s = make_session()
    make_signup(s, name="Anna")
    meier = make_signup(s, name="Meier")
    rossi = make_signup(s, name="<i>Rossi</i>")
    make_signup(s, name="Dora")
    recorder.fail = {meier.pk, rossi.pk}
    services.send_note(s, "Bring shoes", False, organiser)
    panel = notes_panel(session_page(admin_client, s))
    assert "· 2 of 4 families · not reached: Meier, &lt;i&gt;Rossi&lt;/i&gt; · organiser" in words(panel)
    assert re.search(r'<span class="notes-not-reached">not reached: Meier', panel)  # stands out


def test_record_says_when_the_waiting_list_was_included(admin_client, organiser):
    s = make_session()
    make_signup(s)
    make_signup(s, status=Signup.Status.WAITING)
    services.send_note(s, "Bring shoes", True, organiser)
    assert "· 2 families · with the waiting list · organiser" in notes_panel(session_page(admin_client, s))


def test_record_of_a_note_kept_before_the_families_were(admin_client, organiser):
    """Notes stored before round 22's fixes have their counts but no families."""
    s = make_session()
    SessionNote.objects.create(session=s, text="Bring shoes", recipients=3, failed=1, sent_by_name="organiser")
    assert "· 2 of 3 families · organiser" in notes_panel(session_page(admin_client, s))


def test_record_stays_when_the_session_is_cancelled(admin_client, organiser):
    s = make_session()
    make_signup(s)
    services.send_note(s, "Bring shoes", False, organiser)
    Session.objects.filter(pk=s.pk).update(cancelled_at=timezone.now())
    panel = notes_panel(session_page(admin_client, s))
    assert "Bring shoes" in panel and note_url(s) not in panel


def test_add_page_has_no_notes_panel(admin_client):
    html = admin_client.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert 'id="notes-heading"' not in html
