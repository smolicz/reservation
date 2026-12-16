"""German for round 8 (the club calendar) and the reminder email of round 9."""
import re

import pytest

from signups import messages
from tests.factories import make_session
from tests.test_email_html import fixed_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    settings.TIME_ZONE = "Europe/Zurich"


def test_the_subscribe_card_in_german(client):
    html = client.get("/", **DE).content.decode()
    assert '<h2 id="subscribe-heading">Immer auf dem neusten Stand</h2>' in html
    assert (
        "Abonnieren Sie den Vereinskalender: Neue Anlässe und Änderungen erscheinen "
        "von selbst in Ihrem Kalender."
    ) in html
    assert "In Ihrer Kalender-App abonnieren</a>" in html
    assert "Zu Google Kalender hinzufügen</a>" in html


def test_the_organiser_line_in_german(admin_client):
    make_session()
    html = admin_client.get("/admin/", **DE).content.decode()
    line = re.search(r'<p class="cu-feed">(.*?)<code>https?://', html, re.S)
    assert line
    assert line.group(1).strip() == (
        "Familien abonnieren den Vereinskalender auf der Startseite. "
        "Für «Per URL abonnieren» in einer Kalender-App verwenden Sie diese Adresse:"
    )


def test_the_reminder_in_german():
    message = messages.build_message(messages.REMINDER, fixed_signup())
    assert message.subject == "Erinnerung: Play afternoon"
    assert "Zur Erinnerung: Sie haben einen Platz für diesen Anlass." in message.body
    sentence = (
        "Falls Sie nicht kommen können, melden Sie sich bitte bis Freitag, 5. März 2027, "
        "14:00 ab, damit die nächste Familie den Platz bekommt:"
    )
    assert sentence in message.body
    assert sentence in message.html


def test_the_privacy_sentence_in_german(client):
    html = client.get("/privacy/", **DE).content.decode()
    assert "Vor einem Anlass, für den Sie einen Platz haben, senden wir Ihnen eine Erinnerung." in html
