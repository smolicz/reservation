"""Round 60, task 4: the privacy page and the example data (Rulings 1609, 1611, 1631, 1650k)."""
import re
from io import StringIO

import pytest
from django.core.management import call_command
from django.urls import reverse

from signups import demo
from signups.models import Session, Signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
SENTENCE = (
    "If a session asks a question, only the club's organising team sees your answer, "
    "and it is deleted the day after the session."
)


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


# ---- the privacy page (Ruling 1609) ----

def test_the_privacy_page_says_who_sees_the_answer_and_when_it_goes(client):
    html = client.get(reverse("privacy"), **EN).content.decode()
    section = html.split("<h2>When it is deleted</h2>", 1)[1].split("<h2>", 1)[0]
    paragraphs = re.findall(r"<p>(.*?)</p>", section, re.S)
    assert paragraphs[0].startswith("We delete your sign-up 365 days after the session has ended.")
    assert paragraphs[1] == SENTENCE
    assert len(paragraphs) == 2


# ---- the example data (Rulings 1611, 1631) ----

def test_the_gym_asks_and_two_families_answer():
    demo.create_examples()
    gym = Session.objects.get(title="Parent-and-child gym")
    assert gym.question == "Allergies, or anything we should know?"
    answered = dict(gym.signups.exclude(answer="").values_list("name", "answer"))
    assert answered == {
        "Anna Meier": "Lukas is allergic to nuts.",
        "Sara Keller": "We bring a pram for the little one.",
    }
    assert set(gym.signups.filter(name__in=answered).values_list("status", flat=True)) == {Signup.Status.CONFIRMED}


def test_no_other_example_asks_or_answers():
    demo.create_examples()
    assert list(Session.objects.exclude(question="").values_list("title", flat=True)) == ["Parent-and-child gym"]
    assert not Signup.objects.exclude(session__title="Parent-and-child gym").exclude(answer="").exists()


def test_the_purge_leaves_the_examples_answers():
    # Ruling 1631: on a session to come, so a first look sees them.
    demo.create_examples()
    out = StringIO()
    call_command("purge_old_signups", stdout=out)
    assert out.getvalue().splitlines()[0] == "Cleared 0 answers."
    assert Signup.objects.exclude(answer="").count() == 2


def test_the_examples_answers_are_on_the_list_at_the_door(admin_client):
    demo.create_examples()
    gym = Session.objects.get(title="Parent-and-child gym")
    html = admin_client.get(reverse("admin:signups_session_attendance", args=[gym.pk]), **EN).content.decode()
    assert '<p class="answers-question">Allergies, or anything we should know?</p>' in html
    assert '<div class="answer">Lukas is allergic to nuts.</div>' in html
    assert '<div class="answer">We bring a pram for the little one.</div>' in html


def test_the_examples_session_page_shows_the_box(client):
    demo.create_examples()
    gym = Session.objects.get(title="Parent-and-child gym")
    html = client.get(reverse("session_detail", args=[gym.public_id]), **EN).content.decode()
    assert '<label for="id_answer">Allergies, or anything we should know?</label>' in html
    assert "Lukas" not in html and "a pram for" not in html  # the answer, not round 64's sign
