"""Round 74: signing up again after deregistering takes the numbers just typed
(Rulings 2901, 2921, 2922, 2931)."""
import re
from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone

from signups import services
from signups.models import Signup
from signups.services import NotEnoughPlaces
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PENDING, CONFIRMED, WAITING, CANCELLED = (
    Signup.Status.PENDING, Signup.Status.CONFIRMED, Signup.Status.WAITING, Signup.Status.CANCELLED,
)
QUESTION = "Allergies, or anything we should know?"
EARLIER = "Peanut allergy"
REJOIN_WORDS = "You deregistered from this session. To sign up again, open this link:"
NOT_ENOUGH = "There are not enough places left for that many people."


@pytest.fixture(autouse=True)
def english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.SITE_URL = "https://club.example"


def fresh(signup) -> Signup:
    return Signup.objects.get(pk=signup.pk)


def had_a_place(session, **overrides) -> Signup:
    values = {"status": CANCELLED, "adults": 1, "children": 1,
              "confirmed_at": timezone.now(), "cancelled_at": timezone.now()}
    return make_signup(session, **{**values, **overrides})


def manage_url(signup) -> str:
    return reverse("manage", args=[signup.token])


# ---- the service (Ruling 2921) ----

def test_rejoining_with_numbers_writes_them_and_gives_a_place_when_they_fit():
    s = make_session(max_people=4)
    su = had_a_place(s)
    assert services.rejoin_signup(su, adults=3, children=0) == CONFIRMED
    saved = fresh(su)
    assert (saved.status, saved.adults, saved.children) == (CONFIRMED, 3, 0)
    assert s.headcount() == (3, 0)


def test_too_many_people_writes_nothing():
    s = make_session(max_people=4)
    su = had_a_place(s, answer=EARLIER)
    with pytest.raises(NotEnoughPlaces):
        services.rejoin_signup(su, adults=3, children=2, answer="Rewritten")
    saved = fresh(su)
    assert (saved.status, saved.adults, saved.children, saved.answer) == (CANCELLED, 1, 1, EARLIER)


def test_the_answer_is_written_with_the_numbers():
    s = make_session(max_people=4, question=QUESTION)
    su = had_a_place(s, answer=EARLIER)
    services.rejoin_signup(su, adults=2, children=1, answer="Gluten free")
    saved = fresh(su)
    assert (saved.adults, saved.children, saved.answer) == (2, 1, "Gluten free")


def test_without_numbers_the_sign_up_keeps_its_own():
    # An old tab's post, and every caller from before (they pass ``now`` by position).
    s = make_session(max_people=4)
    su = had_a_place(s, adults=2, children=1, answer=EARLIER)
    assert services.rejoin_signup(su, timezone.now()) == CONFIRMED
    saved = fresh(su)
    assert (saved.adults, saved.children, saved.answer) == (2, 1, EARLIER)


def test_never_confirmed_goes_back_to_pending_with_the_new_numbers():
    s = make_session(max_people=4)
    su = make_signup(s, status=CANCELLED, adults=1, children=1)
    assert services.rejoin_signup(su, adults=2, children=2) == PENDING
    saved = fresh(su)
    assert (saved.status, saved.adults, saved.children) == (PENDING, 2, 2)


def test_full_joins_the_waiting_list_with_the_new_numbers():
    s = make_session(max_people=4)
    make_signup(s, adults=2, children=1)
    su = had_a_place(s)
    assert services.rejoin_signup(su, adults=2, children=0) == WAITING
    saved = fresh(su)
    assert (saved.status, saved.adults, saved.children) == (WAITING, 2, 0)


def test_a_sign_up_no_longer_cancelled_is_left_as_it_is():
    s = make_session(max_people=10)
    su = make_signup(s, adults=1, children=1)
    assert services.rejoin_signup(su, adults=4, children=4, answer="x") == CONFIRMED
    assert (fresh(su).adults, fresh(su).children, fresh(su).answer) == (1, 1, "")


# ---- the email and its link (Rulings 2901a, 2901b, 2922) ----

FORM = dict(name="Anna Neu", email="anna@example.ch", adults=2, children=1)


def test_a_cancelled_sign_up_gets_its_own_words_and_a_link_with_the_numbers():
    s = make_session(max_people=10, question=QUESTION)
    su = had_a_place(s, name="Anna", email="anna@example.ch", adults=1, children=0, answer=EARLIER)
    services.request_signup(s, **FORM, answer="Typed now")
    message = mail.outbox[-1]
    link = f"https://club.example/m/{su.token}/?adults=2&children=1#rejoin"
    assert f"{REJOIN_WORDS}\n{link}\n" in message.body
    assert "already on the list" not in message.body
    html = message.alternatives[0][0]
    assert REJOIN_WORDS in html
    href = link.replace("&", "&amp;")
    assert re.search(rf'<a href="{re.escape(href)}"[^>]*>Sign up again</a>', html)
    assert "Manage my sign-up" not in html
    # Nothing of the sign-up changes from the form (Rulings 1624, 1650e).
    saved = fresh(su)
    assert (saved.status, saved.name, saved.adults, saved.children, saved.answer) == (
        CANCELLED, "Anna", 1, 0, EARLIER)
    # The answer never goes into an address.
    assert "Typed" not in message.body and "Typed" not in html


@pytest.mark.parametrize("status, words", [
    (CONFIRMED, "You are already on the list for this session. View, change or cancel your sign-up here:"),
    (WAITING, "You are already on the waiting list for this session. View, change or cancel your sign-up here:"),
])
def test_confirmed_and_waiting_keep_their_words_and_their_link(status, words):
    s = make_session(max_people=10)
    su = make_signup(s, status=status, email="anna@example.ch")
    services.request_signup(s, **FORM)
    message = mail.outbox[-1]
    assert f"{words}\nhttps://club.example/m/{su.token}/\n" in message.body
    assert "rejoin" not in message.body and REJOIN_WORDS not in message.body
    html = message.alternatives[0][0]
    assert f'<a href="https://club.example/m/{su.token}/"' in html and "Manage my sign-up</a>" in html


def test_the_subject_stays():
    s = make_session(title="Gym")
    had_a_place(s, email="anna@example.ch")
    services.request_signup(s, **FORM)
    assert mail.outbox[-1].subject == "Your sign-up: Gym"


def test_the_sent_page_is_the_same_for_every_address(client):
    # Ruling 1203: it never tells whether the address was known (Ruling 2901e).
    s = make_session(max_people=10)
    had_a_place(s, email="known@example.ch")
    pages = []
    for email in ("known@example.ch", "new@example.ch"):
        data = {**FORM, "email": email, "website": ""}
        response = client.post(reverse("session_detail", args=[s.public_id]), data, **EN)
        assert response.status_code == 302
        html = client.get(response.url, **EN).content.decode()
        pages.append((response.url, re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", html)))
    assert pages[0] == pages[1]


# ---- the page (Rulings 2901c, 2921, 2922) ----

def value_of(html, name):
    field = re.search(rf'<input[^>]*name="{name}"[^>]*>', html).group(0)
    return re.search(r'value="([^"]*)"', field).group(1)


def rejoin_section(html):
    return re.search(r'<section id="rejoin">(.*?)</section>', html, re.S).group(1)


def page(client, signup, query=""):
    response = client.get(manage_url(signup) + query, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_the_numbers_from_the_address_fill_the_steppers(client):
    su = had_a_place(make_session(max_people=10), adults=1, children=0)
    html = page(client, su, "?adults=3&children=2")
    section = rejoin_section(html)
    assert section.lstrip().startswith("<h2>Sign up again</h2>")
    assert f'<form class="card" method="post" action="{manage_url(su)}#rejoin" novalidate>' in section
    assert section.count("data-stepper") == 2 and '<div class="numbers">' in section
    assert (value_of(section, "adults"), value_of(section, "children")) == ("3", "2")
    assert re.search(r'<button type="submit" name="action" value="rejoin">Sign up again</button>\s*</form>', section)
    assert f'<script src="{static("signups/steppers.js")}" defer></script>' in html
    assert html.count('id="rejoin"') == 1 and 'id="numbers"' not in html


@pytest.mark.parametrize("query", [
    "", "?adults=99&children=1", "?adults=0&children=0", "?adults=x&children=1", "?adults=3",
    "?children=2", "?adults=-1&children=2",
])
def test_numbers_the_form_would_refuse_leave_the_sign_ups_own(client, query):
    su = had_a_place(make_session(max_people=10), adults=2, children=1)
    section = rejoin_section(page(client, su, query))
    assert (value_of(section, "adults"), value_of(section, "children")) == ("2", "1")


def test_only_a_cancelled_sign_up_reads_the_address(client):
    su = make_signup(make_session(max_people=10), adults=2, children=1)
    html = page(client, su, "?adults=3&children=2")
    assert (value_of(html, "adults"), value_of(html, "children")) == ("2", "1")


def test_the_answer_box_starts_with_the_earlier_answer(client):
    su = had_a_place(make_session(max_people=10, question=QUESTION), answer=EARLIER)
    response = client.get(manage_url(su) + "?adults=2&children=0", **EN)
    section = rejoin_section(response.content.decode())
    assert re.search(rf'<textarea name="answer"[^>]*>\s*{EARLIER}</textarea>', section)
    assert section.index("answer") < section.index('value="rejoin"')
    # A page that holds an answer is kept by no cache (Ruling 1650g).
    assert "no-store" in response["Cache-Control"]


def test_no_box_without_a_question(client):
    su = had_a_place(make_session(max_people=10), answer=EARLIER)
    html = page(client, su)
    assert "id_answer" not in html and EARLIER not in html


def test_no_form_once_the_session_started(client):
    s = make_session(max_people=10, starts_at=timezone.now() - timedelta(minutes=5))
    su = had_a_place(s)
    html = page(client, su, "?adults=3&children=2")
    assert 'id="rejoin"' not in html and "steppers.js" not in html


def post(client, signup, **data):
    return client.post(manage_url(signup), {"action": "rejoin", **data}, **EN)


def test_signing_up_again_with_numbers_gives_a_place(client):
    s = make_session(max_people=10)
    su = had_a_place(s)
    response = post(client, su, adults=3, children=2)
    assert response.status_code == 302 and response.url == manage_url(su)
    saved = fresh(su)
    assert (saved.status, saved.adults, saved.children) == (CONFIRMED, 3, 2)


def test_signing_up_again_with_numbers_when_full_waits(client):
    s = make_session(max_people=4)
    make_signup(s, adults=2, children=1)
    su = had_a_place(s)
    response = post(client, su, adults=2, children=0)
    assert response.url == manage_url(su) + "?waiting=1"
    assert (fresh(su).status, fresh(su).adults, fresh(su).children) == (WAITING, 2, 0)


def test_signing_up_again_without_a_place_before_goes_to_the_link(client):
    s = make_session(max_people=10)
    su = make_signup(s, status=CANCELLED, adults=1, children=1)
    response = post(client, su, adults=2, children=3)
    assert response.url == reverse("confirm", args=[su.token])
    assert (fresh(su).adults, fresh(su).children) == (2, 3)


def test_the_answer_goes_with_the_numbers(client):
    s = make_session(max_people=10, question=QUESTION)
    su = had_a_place(s, answer=EARLIER)
    post(client, su, adults=1, children=1, answer="  Gluten\r\nfree ")
    assert fresh(su).answer == "Gluten\nfree"


def test_too_many_people_come_back_to_the_form_with_the_numbers_typed(client):
    s = make_session(max_people=4, title="Gym")
    su = had_a_place(s, adults=1, children=1)
    response = post(client, su, adults=4, children=1)
    assert response.status_code == 200
    html = response.content.decode()
    assert re.search(r"<title>Error: Your sign-up – Gym", html)
    section = rejoin_section(html)
    assert NOT_ENOUGH in section and html.count("data-error") == 1
    assert section.index("data-error") < section.index('class="numbers"')
    assert (value_of(section, "adults"), value_of(section, "children")) == ("4", "1")
    saved = fresh(su)
    assert (saved.status, saved.adults, saved.children) == (CANCELLED, 1, 1)


@pytest.mark.parametrize("data", [
    {"adults": 0, "children": 0}, {"adults": 21, "children": 0}, {"adults": "x", "children": 1},
])
def test_numbers_the_form_refuses_come_back_with_their_error(client, data):
    su = had_a_place(make_session(max_people=10))
    response = post(client, su, **data)
    assert response.status_code == 200
    html = response.content.decode()
    section = rejoin_section(html)
    assert "<title>Error: " in html and ("data-error" in section or "errorlist" in section)
    assert (fresh(su).status, fresh(su).adults, fresh(su).children) == (CANCELLED, 1, 1)


def test_a_bare_rejoin_keeps_the_sign_ups_numbers(client):
    su = had_a_place(make_session(max_people=10), adults=2, children=2)
    response = post(client, su)
    assert response.url == manage_url(su)
    assert (fresh(su).status, fresh(su).adults, fresh(su).children) == (CONFIRMED, 2, 2)


def test_a_bare_rejoin_refused_shows_its_error_in_the_section(client):
    su = had_a_place(make_session(max_people=10))
    with mock.patch.object(services, "rejoin_signup", side_effect=NotEnoughPlaces):
        html = post(client, su).content.decode()
    assert NOT_ENOUGH in rejoin_section(html) and html.count("data-error") == 1


@pytest.mark.parametrize("data", [
    {"adults": 0, "children": 0}, {"adults": 21, "children": 0}, {"adults": 3, "children": 3},
])
def test_an_old_sign_up_again_tab_on_a_confirmed_sign_up_changes_nothing(client, data):
    """Ruling 2952e: a sign-up that is no longer cancelled takes the post as a bare rejoin,
    which does nothing; its numbers are not checked, and the page comes back without errors."""
    su = make_signup(make_session(max_people=10, title="Gym"), adults=2, children=1)
    response = post(client, su, **data)
    assert response.status_code == 302 and response.url == manage_url(su)
    html = page(client, su)
    assert re.search(r"<title>Your sign-up – Gym", html)
    assert "errorlist" not in html and "data-error" not in html and 'id="rejoin"' not in html
    assert (fresh(su).status, fresh(su).adults, fresh(su).children) == (CONFIRMED, 2, 1)


def test_an_update_from_a_cancelled_sign_up_still_writes_nothing(client):
    # Ruling 1665 stands for «update».
    su = had_a_place(make_session(max_people=10), adults=1, children=1)
    response = client.post(manage_url(su), {"action": "update", "adults": 3, "children": 3}, **EN)
    assert response.status_code == 302 and response.url == manage_url(su)
    assert (fresh(su).status, fresh(su).adults, fresh(su).children) == (CANCELLED, 1, 1)


def test_the_link_in_the_email_opens_the_form_with_the_numbers(client):
    s = make_session(max_people=10)
    su = had_a_place(s, email="anna@example.ch", adults=1, children=0)
    services.request_signup(s, **FORM)
    link = re.search(r"https://club\.example(/m/\S+)", mail.outbox[-1].body).group(1)
    section = rejoin_section(page(client, su, link.removeprefix(manage_url(su)).split("#")[0]))
    assert (value_of(section, "adults"), value_of(section, "children")) == ("2", "1")
