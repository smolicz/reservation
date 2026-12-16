"""Round 60, task 4: the answer is on no public page, in no feed and in nothing printed or
shared but the list at the door (Rulings 1604, 1605, 1650n)."""
from datetime import datetime, time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_link_card import card_path

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
QUESTION = "Allergies, or anything we should know?"
SECRET = "Peanut allergy, carries an EpiPen"


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


@pytest.fixture
def answered():
    """A session to come and one that ended as today began (its answers not yet expired,
    Ruling 1663), each with a confirmed, a pending and a waiting family that answered, and
    one that did not."""
    midnight = timezone.make_aware(datetime.combine(timezone.localdate(), time.min))
    coming = make_session(title="Gym to come", question=QUESTION, max_people=4)
    ended = make_session(title="Gym just ended", question=QUESTION,
                         starts_at=midnight - timedelta(hours=2), ends_at=midnight)
    quiet = {}
    for s in (coming, ended):
        make_signup(s, adults=1, children=1, answer=SECRET)
        make_signup(s, adults=1, children=0, status=Signup.Status.PENDING, answer=SECRET)
        make_signup(s, adults=1, children=0, status=Signup.Status.WAITING, answer=SECRET)
        quiet[s] = make_signup(s, adults=1, children=0, email="quiet@example.ch")
    return coming, ended, quiet


def holds_no_answer(content: bytes) -> bool:
    text = content.decode("latin-1")  # a picture or a feed is searched as bytes
    return "Peanut" not in text and "EpiPen" not in text


def test_the_list_at_the_door_shows_it(admin_client, answered):
    # The needle is right: where the answer belongs, it is found.
    coming, _ended, _quiet = answered
    response = admin_client.get(reverse("admin:signups_session_attendance", args=[coming.pk]), **EN)
    assert SECRET in response.content.decode()


def test_no_public_page_or_feed_holds_it(client, answered):
    coming, ended, quiet = answered
    urls = [
        reverse("home"),
        reverse("club_calendar"),
        reverse("privacy"),
        reverse("my_signups"),
        reverse("my_sent"),
    ]
    for s in (coming, ended):
        urls += [
            reverse("session_detail", args=[s.public_id]),
            reverse("session_calendar", args=[s.public_id]),
            reverse("signup_sent", args=[s.public_id]),
            card_path(s),
            # Another family of the same session sees its own page only.
            reverse("manage", args=[quiet[s].token]),
        ]
    for url in urls:
        response = client.get(url, **EN)
        assert response.status_code == 200, url
        assert holds_no_answer(response.content), url


def test_the_session_page_shows_the_question_but_no_answer(client, answered):
    coming, _ended, _quiet = answered
    html = client.get(reverse("session_detail", args=[coming.public_id]), **EN).content.decode()
    assert f'<label for="id_answer">{QUESTION}</label>' in html
    assert holds_no_answer(html.encode())


def test_nothing_printed_or_shared_but_the_list_holds_it(admin_client, answered):
    # The programme, the year in numbers (and its CSV), the poster, the QR code and the
    # picture to share leave the building; the sign-ups' and sessions' lists do not show it.
    coming, ended, _quiet = answered
    urls = [
        reverse("admin:signups_session_programme"),
        reverse("admin:signups_session_year"),
        reverse("admin:signups_session_year") + "?format=csv",
        reverse("admin:signups_session_changelist"),
        reverse("admin:signups_signup_changelist"),
        reverse("admin:index"),
    ]
    for s in (coming, ended):
        urls += [
            reverse("admin:signups_session_poster", args=[s.pk]),
            reverse("admin:signups_session_qr", args=[s.pk]),
            reverse("admin:signups_session_share_picture", args=[s.pk]),
        ]
    for url in urls:
        response = admin_client.get(url, **EN)
        assert response.status_code == 200, url
        assert holds_no_answer(response.content), url
