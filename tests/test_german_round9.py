"""German for round 9 (reminders): the organiser's label for the reminder time."""
import pytest

from tests.factories import make_session, make_signup
from tests.test_waiting_admin import signup_url

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"


def test_the_reminder_label_in_german(admin_client):
    signup = make_signup(make_session())
    html = admin_client.get(signup_url(signup), **DE).content.decode()
    assert "Erinnerung gesendet:" in html
