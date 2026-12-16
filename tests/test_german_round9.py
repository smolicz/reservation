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


def test_the_help_texts_in_german(admin_client):
    signup = make_signup(make_session())
    html = admin_client.get(signup_url(signup), **DE).content.decode()
    assert (
        "Auch gesetzt, wenn die Familie ihren Platz erst innerhalb eines Tages vor der "
        "Abmeldefrist erhalten hat: Dann braucht es keine Erinnerung."
    ) in html
    html = admin_client.get("/admin/signups/session/add/", **DE).content.decode()
    assert (
        "Familien, die ihre Erinnerung schon erhalten haben, erfahren nichts von einer Änderung."
    ) in html


def test_a_session_without_cutoff_in_german(client):
    session = make_session(cutoff_hours=0)
    html = client.get(f"/s/{session.public_id}/", **DE).content.decode()
    assert '<p class="rule">Sie können sich bis zum Beginn jederzeit abmelden.</p>' in html
