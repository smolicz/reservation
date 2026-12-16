"""A note to the families of a session (round 22, Rulings 198-205, spec §8)."""
import datetime as dt
import logging
from datetime import timedelta
from io import StringIO

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from modules.notifications import NotificationError
from signups import messages, services
from signups.links import signup_urls
from signups.models import Session, SessionNote, Signup
from signups.notes import note_allowed, note_recipients
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
UTC = dt.UTC


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"


@pytest.fixture
def organiser():
    return User.objects.create_user("organiser", password="unused", is_staff=True)


class Recorder:
    """A notifier that records each send and fails for the sign-ups named."""

    def __init__(self, fail=()):
        self.sent, self.fail, self.notes_seen = [], set(fail), []

    def send(self, signup, message):
        self.notes_seen.append(list(SessionNote.objects.values_list("failed", flat=True)))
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
    assert str(refused.value) == "This note was already sent at 14:02."
    assert len(mail.outbox) == 1
    assert SessionNote.objects.count() == 1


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
