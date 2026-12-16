"""German for round 5: the waiting list on member pages, in the email and for organisers."""
import pytest
from django.core import mail
from django.core.cache import cache
from django.urls import reverse

from signups import services
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def full_session():
    session = make_session(max_people=2)
    make_signup(session, adults=1, children=1)
    return session


def waiting(session):
    return make_signup(session, adults=1, children=0, status=Signup.Status.WAITING)


def get(client, path):
    return client.get(path, **DE).content.decode()


def test_full_session_page_in_german(client):
    html = get(client, reverse("session_detail", args=[full_session().public_id]))
    assert ">Warteliste</h2>" in html
    assert "Dieser Anlass ist ausgebucht. Tragen Sie sich auf der Warteliste ein:" in html
    assert "erhalten Sie ihn automatisch und wir schicken Ihnen eine E-Mail." in html
    assert "Auf die Warteliste setzen" in html


def test_waiting_confirmation_page_in_german(client):
    session = full_session()
    signup = make_signup(session, adults=1, children=0, status=Signup.Status.PENDING)
    html = get(client, reverse("confirm", args=[signup.token]))
    assert "Sie stehen auf der Warteliste" in html
    assert "Sie sind Nummer 1 auf der Warteliste." in html
    assert "Ändern oder von der Warteliste abmelden" in html


def test_waiting_member_page_in_german(client):
    signup = waiting(full_session())
    html = get(client, reverse("manage", args=[signup.token]))
    assert "Auf der Warteliste" in html
    assert "Sie sind Nummer 1 auf der Warteliste." in html
    assert "Von der Warteliste abmelden" in html


def test_notice_after_signing_up_again_in_german(client):
    signup = waiting(full_session())
    html = get(client, reverse("manage", args=[signup.token]) + "?waiting=1")
    assert "Es sind nicht mehr genügend Plätze frei. Sie stehen deshalb auf der Warteliste." in html


def test_moved_up_email_in_german():
    session = full_session()
    signup = waiting(session)
    session.max_people = 3
    session.save()
    moved = services.move_up(session)
    assert moved == [signup]
    assert services.send_moved_up(moved) == 0
    message = mail.outbox[-1]
    assert message.subject == f"Sie haben einen Platz: {session.title}"
    assert "Ein Platz ist frei geworden und er gehört Ihnen:" in message.body
    assert "damit die nächste Familie den Platz bekommt" in message.body


def test_home_chip_in_german(client):
    full_session()
    assert "Ausgebucht, Warteliste offen" in get(client, reverse("home"))


def test_overview_count_in_german(admin_client):
    waiting(full_session())
    html = admin_client.get(reverse("admin:index"), **DE).content.decode()
    assert "1 auf der Warteliste" in html
