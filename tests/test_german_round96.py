"""German for round 96, loose ends («Lose Enden»): Ruling 5132's words, Swiss «ss», formal «Sie»,
«» quotes. The catalogue is written by the main session (Ruling 5142); until then these tests fail
as expected."""
import pytest
from django.urls import reverse
from django.utils import translation

from signups.forms import too_many
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = [pytest.mark.django_db, pytest.mark.xfail(reason="German written by the main session", strict=False)]
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
ONE = "Dieser Anlass hat insgesamt 1 Platz. Bitte geben Sie höchstens 1 Person an."
SEVEN = "Dieser Anlass hat insgesamt 7 Plätze. Bitte geben Sie höchstens 7 Personen an."


@pytest.mark.parametrize("max_people, sentence", [(1, ONE), (7, SEVEN)])
def test_a_party_bigger_than_the_session_is_told_in_german(max_people, sentence):
    with translation.override("de"):
        assert too_many(max_people) == sentence


def test_the_german_form_refuses_a_party_bigger_than_the_session(client):
    session = make_session(max_people=1)
    response = client.post(reverse("session_detail", args=[session.public_id]),
                           {"name": "Anna", "email": "anna@example.ch", "adults": 1, "children": 1, "website": ""},
                           **DE)
    assert response.status_code == 200 and response.content.decode().count(ONE) == 2  # under the numbers, in the summary


def test_the_german_page_of_a_party_too_big(client):
    session = make_session(max_people=7)
    make_signup(session, adults=2, children=2)
    party = make_signup(session, status=Signup.Status.PENDING, adults=4, children=4)
    html = client.get(reverse("manage", args=[party.token]), **DE).content.decode()
    assert f"<p>{SEVEN}</p>" in html and "Wartet auf Bestätigung" in html
