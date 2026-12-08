from unittest import mock

import pytest
from django.core import mail

from modules import loader
from modules.identity import EmailLinkIdentity
from modules.notifications import EmailNotifier, NotificationError
from modules.payments import PayOnArrival
from signups import messages
from signups.links import session_url, signup_urls
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db


class FakePayments(PayOnArrival):
    pass


def test_loader_returns_configured_defaults():
    assert isinstance(loader.get_notifier(), EmailNotifier)
    assert isinstance(loader.get_identity(), EmailLinkIdentity)
    assert isinstance(loader.get_payments(), PayOnArrival)


def test_loader_honours_settings(settings):
    settings.PAYMENT_BACKEND = "tests.test_modules.FakePayments"
    assert isinstance(loader.get_payments(), FakePayments)


def test_urls_are_absolute(settings):
    settings.SITE_URL = "https://club.example"
    su = make_signup(make_session())
    urls = signup_urls(su)
    assert urls.confirm == f"https://club.example/c/{su.token}/"
    assert urls.manage == f"https://club.example/m/{su.token}/"
    assert urls.session == f"https://club.example/s/{su.session.public_id}/"
    assert session_url(su.session) == urls.session


def test_identity_start_sends_confirm_link():
    su = make_signup(
        make_session(title="Spielnachmittag"), status=Signup.Status.PENDING, email="p@example.ch"
    )
    EmailLinkIdentity().start(su)
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["p@example.ch"]
    assert signup_urls(su).confirm in mail.outbox[0].body
    assert "Spielnachmittag" in mail.outbox[0].subject


def test_identity_resolve():
    su = make_signup(make_session())
    assert EmailLinkIdentity().resolve(su.token) == su
    assert EmailLinkIdentity().resolve("nope") is None


def test_confirm_message_states_the_cancellation_rule():
    su = make_signup(make_session())
    body = messages.build_message(messages.CONFIRM, su).body
    assert "24" in body and signup_urls(su).manage in body


def test_subject_is_a_single_line():
    su = make_signup(make_session(title="Line one\nBcc: evil@example.ch"))
    assert "\n" not in messages.build_message(messages.CONFIRM, su).subject


def test_notifier_skips_blank_email():
    su = make_signup(make_session(), email="", manual=True)
    EmailNotifier().send(su, messages.build_message(messages.SESSION_CANCELLED, su))
    assert mail.outbox == []


def test_notifier_wraps_send_failures():
    su = make_signup(make_session())
    with mock.patch("modules.notifications.EmailMessage.send", side_effect=OSError("down")):
        with pytest.raises(NotificationError):
            EmailNotifier().send(su, messages.build_message(messages.CONFIRM, su))


def test_pay_on_arrival_needs_nothing():
    assert PayOnArrival().checkout_url(make_signup(make_session()), "https://x/") is None


def test_sms_numbers_and_sending(settings):
    from datetime import timedelta

    from modules.sms import normalise_phone

    assert normalise_phone("079 123 45 67") == "+41791234567"
    assert normalise_phone("0049 151 2345678") == "+491512345678"
    assert normalise_phone("abc") is None
    settings.SMS_BACKEND = "tests.test_modules.RecordingSms"
    from salon import booking as rules
    from tests.salon_factories import make_salon, tomorrow_at

    tenant, cut, *_ = make_salon()
    RecordingSms.sent.clear()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=rules.CustomerDetails("E", "e@example.ch", "079 123 45 67"), verified=True)
    assert not RecordingSms.sent  # nothing for what the customer just did themselves
    rules.send_reminders(now=booking.starts_at - timedelta(hours=2))
    assert RecordingSms.sent and RecordingSms.sent[0][0] == "+41791234567" and "/b/" in RecordingSms.sent[0][1]


class RecordingSms:
    sent = []

    def send(self, phone, text):
        self.sent.append((phone, text))
