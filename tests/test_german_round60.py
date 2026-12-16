"""German for round 60, a question for families (Rulings 1612, 1633): the session's field, the
box on the sign-up form, its error, the manage page, the list at the door, the privacy page
and the example data."""
import re
from html import unescape

import pytest
from django.urls import reverse
from django.utils import translation

from signups import demo
from signups.models import Session
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
QUESTION = "Allergien oder etwas, das wir wissen sollten?"
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=1, website="")


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_session_field_and_its_help(admin_client):
    s = make_session(question=QUESTION)
    page = text(admin_client.get(reverse("admin:signups_session_change", args=[s.pk]), **DE).content.decode())
    assert "Frage an die Familien" in page
    assert ("Freiwillig. Familien können sie bei der Anmeldung beantworten, zum Beispiel zu "
            "Allergien. Die Antworten werden am Tag nach dem Anlass gelöscht.") in page


def test_the_box_on_the_sign_up_form_and_its_error(client):
    s = make_session(question=QUESTION)
    url = reverse("session_detail", args=[s.public_id])
    page = text(client.get(url, **DE).content.decode())
    assert ("Freiwillig. Nur das Organisationsteam des Vereins sieht Ihre Antwort; sie wird am "
            "Tag nach dem Anlass gelöscht.") in page
    sent = text(client.post(url, {**FORM, "answer": "x" * 520}, **DE).content.decode())
    assert "Bitte kürzen Sie Ihre Antwort auf 500 Zeichen (sie hat 520)." in sent


def test_the_manage_page_heading_with_the_box(client):
    s = make_session(question=QUESTION)
    signup = make_signup(s, answer="Nüsse")
    page = text(client.get(reverse("manage", args=[signup.token]), **DE).content.decode())
    assert "Anmeldung ändern" in page


def test_the_list_at_the_door_heads_answers_without_a_question(admin_client):
    s = make_session(question=QUESTION)
    make_signup(s, name="Anna", answer="Nüsse")
    s.question = ""
    s.save()
    html = admin_client.get(reverse("admin:signups_session_attendance", args=[s.pk]), **DE).content.decode()
    assert '<p class="answers-question">Antworten</p>' in html


def test_the_privacy_page(client):
    page = text(client.get(reverse("privacy"), **DE).content.decode())
    assert ("Wenn ein Anlass eine Frage stellt, sieht nur das Organisationsteam des Vereins Ihre "
            "Antwort, und sie wird am Tag nach dem Anlass gelöscht.") in page


def test_the_example_question_and_answers_are_german():
    with translation.override("de"):
        demo.create_examples()
    gym = Session.objects.exclude(question="").get()
    assert gym.question == QUESTION
    assert sorted(gym.signups.exclude(answer="").values_list("answer", flat=True)) == [
        "Lukas hat eine Nussallergie.", "Wir bringen den Kinderwagen für die Kleine mit.",
    ]


def test_the_models_words():
    from signups.models import Signup
    with translation.override("de"):
        assert str(Session._meta.get_field("question").verbose_name) == "Frage an die Familien"
        assert str(Signup._meta.get_field("answer").verbose_name) == "Antwort"
