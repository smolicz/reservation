"""Round 45: tell families with care (Rulings 658-670, as §6's Rulings 701-716 refine them)."""
import datetime as dt
import importlib
from datetime import timedelta
from io import StringIO
from unittest import mock

import pytest
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from signups import messages, services
from signups.admin import COPIED_FIELDS
from signups.models import Session, Signup
from tests.factories import make_session, make_signup
from tests.test_email_html import GOLDEN, fixed_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}

CONFIRMED = Signup.Status.CONFIRMED
WAITING = Signup.Status.WAITING
PENDING = Signup.Status.PENDING
CANCELLED = Signup.Status.CANCELLED


@pytest.fixture
def english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"
    settings.CLUB_NAME = "Family Club"
    return settings


def recipients():
    return [m.to for m in mail.outbox]


# --- task 1: who is told (Rulings 658, 715) ---------------------------------------------

def test_attending_is_the_confirmed_and_waiting_signups_in_signup_order():
    s = make_session(max_people=2)
    anna = make_signup(s, name="Anna", adults=1, children=1)
    make_signup(s, name="Pending Pete", status=PENDING)
    waiting = make_signup(s, name="Waiting Wim", status=WAITING)
    make_signup(s, name="Gone Gina", status=CANCELLED, cancelled_at=timezone.now())
    by_hand = make_signup(s, name="Lina Roth", email="", manual=True)
    make_signup(make_session(), name="Other session")
    assert list(services.attending(s)) == [anna, waiting, by_hand]


@pytest.mark.parametrize("send", [services.session_changed, services.cancel_session])
def test_the_emails_go_to_exactly_the_attending_families_with_an_address(send):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    make_signup(s, status=WAITING)
    make_signup(s, status=PENDING)
    make_signup(s, status=CANCELLED, cancelled_at=timezone.now())
    make_signup(s, email="", manual=True)
    expected = [[signup.email] for signup in services.attending(s) if signup.email]
    assert len(expected) == 2
    assert send(s) == 0
    assert recipients() == expected


# --- task 1: when a session can still be called off (Ruling 702) ------------------------

def test_a_session_has_taken_place_once_it_has_ended():
    s = make_session()
    assert not s.has_taken_place()
    assert not s.has_taken_place(now=s.starts_at)
    assert not s.has_taken_place(now=s.starts_at + timedelta(minutes=5))  # a snow day, noticed late
    assert s.has_taken_place(now=s.ends_at)
    assert s.has_taken_place(now=s.ends_at + timedelta(seconds=1))


# --- task 1: the reason and the guarded update (Rulings 661, 703, 705) -----------------

def test_the_reason_field_is_not_editable_and_never_copied():
    field = Session._meta.get_field("cancel_reason")
    assert not field.editable and field.blank and field.max_length == 300
    assert str(field.verbose_name) == "reason for calling off"
    assert "cancel_reason" not in COPIED_FIELDS


def test_the_migration_is_0014_and_complete():
    migration = importlib.import_module("signups.migrations.0014_session_cancel_reason").Migration
    assert migration.dependencies == [("signups", "0013_session_spotlight")]
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


def test_the_reason_is_stored_tidied_before_any_email_is_built(monkeypatch):
    s = make_session()
    make_signup(s)
    make_signup(s)
    seen = []
    real = messages.build_message

    def build(kind, signup, **kwargs):
        stored = Session.objects.values("cancelled_at", "cancel_reason").get(pk=s.pk)
        seen.append((stored["cancelled_at"] is not None, stored["cancel_reason"], signup.session.cancel_reason))
        return real(kind, signup, **kwargs)

    monkeypatch.setattr(messages, "build_message", build)
    assert services.cancel_session(s, reason="  Because of\n the   snow. \t") == 0
    assert seen == [(True, "Because of the snow.", "Because of the snow.")] * 2
    s.refresh_from_db()
    assert s.is_cancelled and s.cancel_reason == "Because of the snow."
    assert all("Because of the snow." in m.body for m in mail.outbox)


def test_without_a_reason_the_reason_stays_empty():
    s = make_session()
    services.cancel_session(s)
    s.refresh_from_db()
    assert s.is_cancelled and s.cancel_reason == ""


def test_two_requests_calling_off_the_same_session_send_one_round_of_emails():
    s = make_session()
    make_signup(s)
    make_signup(s, status=WAITING)
    first, second = Session.objects.get(pk=s.pk), Session.objects.get(pk=s.pk)
    assert services.cancel_session(first, reason="Snow") == 0
    assert services.cancel_session(second, reason="Rain") == 0
    assert len(mail.outbox) == 2
    s.refresh_from_db()
    assert s.cancel_reason == "Snow"
    # The request that came second changed nothing, so its copy stays as it was: its
    # view can tell that another request called the session off.
    assert first.is_cancelled and not second.is_cancelled


def test_calling_off_still_returns_the_failed_sends_and_clears_the_marks():
    s = make_session()
    make_signup(s, late_cancel=True, no_show=True)
    make_signup(s, status=WAITING)
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        assert services.cancel_session(s, reason="Snow") == 2
    assert not s.signups.filter(late_cancel=True).exists()
    assert not s.signups.filter(no_show=True).exists()


# --- task 1: the reason in the email (Rulings 662, 704) ---------------------------------

REASON = "No forest afternoon: snow & <ice>."


def cancelled_signup(reason=""):
    signup = fixed_signup()
    Session.objects.filter(pk=signup.session_id).update(
        cancelled_at=dt.datetime.now(dt.UTC), cancel_reason=reason
    )
    signup.refresh_from_db()
    return signup


def test_the_text_email_has_the_reason_as_typed_before_you_need_do_nothing(english):
    message = messages.build_message(messages.SESSION_CANCELLED, cancelled_signup(REASON))
    subject, body = GOLDEN[messages.SESSION_CANCELLED]
    assert message.subject == subject
    assert message.body == body.replace(
        "\nYou do not need to do anything.\n", f"\n{REASON}\n\nYou do not need to do anything.\n"
    )
    assert REASON in message.body  # as typed: the text part is not escaped


def test_the_html_email_has_the_reason_as_one_escaped_paragraph(english):
    without = messages.build_message(messages.SESSION_CANCELLED, cancelled_signup()).html
    Session.objects.all().delete()
    html = messages.build_message(messages.SESSION_CANCELLED, cancelled_signup(REASON)).html
    paragraph = '<p style="margin:0 0 16px;">No forest afternoon: snow &amp; &lt;ice&gt;.</p>\n'
    assert html.count(paragraph) == 1 and "<ice>" not in html
    assert html.index("Unfortunately this session will not take place:") < html.index(paragraph)
    assert html.index(paragraph) < html.index("You do not need to do anything.")
    assert html.replace(paragraph, "") == without


def test_without_a_reason_the_cancelled_email_is_byte_for_byte_as_before(english):
    message = messages.build_message(messages.SESSION_CANCELLED, cancelled_signup())
    assert (message.subject, message.body) == GOLDEN[messages.SESSION_CANCELLED]
    # The HTML: test_heading_font's and test_reach_the_club's hashes pin it.
