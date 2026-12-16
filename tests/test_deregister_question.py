"""Deregistering asks once, saying what will happen (Rulings 603–605, 617–619)."""
import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from signups import services
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ONLINE = "tests.test_waiting_member_pages.OnlinePayments"
GO_ON = (
    "Your places go to the next family on the waiting list. "
    "If you sign up again, you join the end of the waiting list."
)
FREE = "Your places become free for other families."
PENDING = "Your sign-up is cancelled."
WAITING = "You lose your number on the waiting list."
CARD = '<section class="card confirm-leave" id="deregister" aria-labelledby="deregister-heading">'


def manage_url(signup):
    return reverse("manage", args=[signup.token])


def ask(client, signup, **extra):
    """Press the first-step button: the question comes back, nothing changes."""
    before = Signup.objects.get(pk=signup.pk).status
    response = client.post(manage_url(signup), {"action": "cancel", **extra}, **EN)
    assert response.status_code == 200
    assert Signup.objects.get(pk=signup.pk).status == before
    return response.content.decode()


def card_of(html):
    return re.search(re.escape(CARD) + r"(.*?)</section>", html, re.S).group(1)


def text(fragment):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip()


def title(html):
    return re.search(r"<title>(.*?)</title>", html, re.S).group(1)


def sentence(card):
    return text(re.search(r"<p>(.*?)</p>", card, re.S).group(1))


def full_session(**overrides):
    s = make_session(title="Gym", max_people=2, **overrides)
    make_signup(s, adults=1, children=1)
    return s


# --- the question, for each status --------------------------------------------------

def test_a_confirmed_sign_up_with_families_waiting_is_told_its_places_go_on(client):
    s = full_session()
    su = Signup.objects.get(session=s)
    make_signup(s, status=Signup.Status.WAITING)
    card = card_of(ask(client, su))
    assert '<h2 id="deregister-heading" tabindex="-1" data-focus>Deregister from “Gym”?</h2>' in card
    assert sentence(card) == GO_ON
    assert re.search(
        r'<form method="post" action="#deregister"><input type="hidden" name="csrfmiddlewaretoken"[^>]*>'
        r'<input type="hidden" name="confirm" value="1">\s*'
        r'<p><button type="submit" name="action" value="cancel" class="danger">Yes, deregister</button></p>'
        r"\s*</form>",
        card,
    )
    assert f'<p><a class="button secondary" href="{manage_url(su)}">Keep my sign-up</a></p>' in card


def test_a_confirmed_sign_up_with_nobody_waiting_frees_its_places(client):
    su = make_signup(make_session(title="Gym", max_people=10))
    card = card_of(ask(client, su))
    assert sentence(card) == FREE and "Yes, deregister" in card


def test_without_moving_up_the_places_become_free_even_with_families_waiting(client, settings):
    settings.PAYMENT_BACKEND = ONLINE  # a freed place is never given away by itself
    s = full_session()
    su = Signup.objects.get(session=s)
    make_signup(s, status=Signup.Status.WAITING)
    assert sentence(card_of(ask(client, su))) == FREE


def test_a_pending_sign_up_is_told_it_is_cancelled(client):
    su = make_signup(make_session(title="Gym"), status=Signup.Status.PENDING)
    card = card_of(ask(client, su))
    assert "Deregister from “Gym”?" in card and sentence(card) == PENDING
    assert "Yes, deregister" in card and "Keep my sign-up" in card


def test_a_waiting_sign_up_is_told_it_loses_its_number(client):
    s = full_session()
    su = make_signup(s, status=Signup.Status.WAITING)
    card = card_of(ask(client, su))
    assert (
        '<h2 id="deregister-heading" tabindex="-1" data-focus>Leave the waiting list for “Gym”?</h2>'
        in card
    )
    assert sentence(card) == WAITING
    assert 'class="danger">Yes, leave the waiting list</button>' in card
    assert f'<a class="button secondary" href="{manage_url(su)}">Stay on the waiting list</a>' in card
    assert "Deregister" not in card and "Keep my sign-up" not in card


def test_the_title_is_escaped_in_the_heading(client):
    su = make_signup(make_session(title="<b>Gym</b> & co"))
    assert "Deregister from “&lt;b&gt;Gym&lt;/b&gt; &amp; co”?" in card_of(ask(client, su))


# --- the second step ----------------------------------------------------------------

@pytest.mark.parametrize("status", [Signup.Status.CONFIRMED, Signup.Status.PENDING, Signup.Status.WAITING])
def test_confirm_deregisters(client, status):
    s = full_session()
    su = make_signup(s, status=status) if status != Signup.Status.CONFIRMED else Signup.objects.get(session=s)
    response = client.post(manage_url(su), {"action": "cancel", "confirm": "1"}, **EN)
    assert response.status_code == 302 and response.url == manage_url(su)
    assert Signup.objects.get(pk=su.pk).status == Signup.Status.CANCELLED


def test_confirming_gives_the_place_to_the_next_family_as_before(client):
    s = full_session()
    su = Signup.objects.get(session=s)
    waiting = make_signup(s, status=Signup.Status.WAITING)
    client.post(manage_url(su), {"action": "cancel", "confirm": "1"}, **EN)
    assert Signup.objects.get(pk=waiting.pk).status == Signup.Status.CONFIRMED


@pytest.mark.parametrize("confirm", [None, "1"])
def test_after_the_start_nothing_happens_whatever_confirm_says(client, confirm):
    su = make_signup(make_session(starts_at=timezone.now() - timedelta(minutes=1)))
    data = {"action": "cancel"} if confirm is None else {"action": "cancel", "confirm": confirm}
    html = client.post(manage_url(su), data, **EN).content.decode()
    assert Signup.objects.get(pk=su.pk).status == Signup.Status.CONFIRMED
    assert "confirm-leave" not in html and "data-focus" not in html


def test_another_confirm_value_still_asks(client):
    su = make_signup(make_session())
    assert "confirm-leave" in ask(client, su, confirm="yes")


def test_a_cancelled_sign_up_is_not_asked(client):
    su = make_signup(make_session(), status=Signup.Status.CANCELLED)
    response = client.post(manage_url(su), {"action": "cancel"}, **EN)
    assert response.status_code == 302 and response.url == manage_url(su)


def test_keep_my_sign_up_leads_back_to_the_page_as_it_was(client):
    su = make_signup(make_session())
    html = client.get(manage_url(su), **EN).content.decode()
    assert "confirm-leave" not in html and "data-focus" not in html
    assert "Deregister?" not in title(html)


# --- the page around the question (Ruling 619) --------------------------------------

def test_the_question_replaces_the_section(client):
    su = make_signup(make_session(title="Gym"))
    html = ask(client, su)
    assert html.count('id="deregister"') == 1
    assert "<h2>Deregister</h2>" not in html and 'value="cancel" class="danger">Deregister</button>' not in html
    assert html.count("data-focus") == 1 and "autofocus" not in html
    assert "<h2>Change the numbers</h2>" in html  # the rest of the page stays
    assert re.search(r'<script src="[^"]*/signups/steppers\.js" defer></script>', html.split("</head>")[0])


def test_the_late_warning_sits_in_the_card_above_the_sentence(client):
    s = make_session(starts_at=timezone.now() + timedelta(hours=5))  # a cut-off of 24 hours
    su = make_signup(s, confirmed_at=timezone.now() - timedelta(days=3))
    card = card_of(ask(client, su))
    warning = card.index("data-late-warning")
    assert card.index("deregister-heading") < warning < card.index(FREE)
    assert "it will be recorded as a late cancellation" in card


def test_the_first_step_is_unchanged_and_posts_to_the_section(client):
    su = make_signup(make_session())
    html = client.get(manage_url(su), **EN).content.decode()
    section = re.search(r'<section id="deregister">(.*?)</section>', html, re.S).group(1)
    assert section.lstrip().startswith("<h2>Deregister</h2>")
    assert re.search(
        r'<form method="post" action="#deregister"><input type="hidden" name="csrfmiddlewaretoken"[^>]*>\s*'
        r'<button type="submit" name="action" value="cancel" class="danger">Deregister</button>\s*</form>',
        section,
    )
    waiting = make_signup(full_session(), status=Signup.Status.WAITING)
    html = client.get(manage_url(waiting), **EN).content.decode()
    section = re.search(r'<section id="deregister">(.*?)</section>', html, re.S).group(1)
    assert section.lstrip().startswith("<h2>Leave the waiting list</h2>")
    assert 'value="cancel" class="danger">Leave the waiting list</button>' in section


def test_the_title_asks_too(client):
    su = make_signup(make_session(title="Gym"))
    assert title(ask(client, su)).startswith("Deregister? ")


# --- only this (Ruling 605) ---------------------------------------------------------

def test_changing_the_numbers_and_signing_up_again_ask_nothing(client):
    su = make_signup(make_session(), adults=1, children=1)
    response = client.post(manage_url(su), {"action": "update", "adults": 2, "children": 1}, **EN)
    assert response.status_code == 302 and Signup.objects.get(pk=su.pk).adults == 2
    Signup.objects.filter(pk=su.pk).update(status=Signup.Status.CANCELLED)
    response = client.post(manage_url(su), {"action": "rejoin"}, **EN)
    assert response.status_code == 302 and Signup.objects.get(pk=su.pk).status == Signup.Status.CONFIRMED


# --- has_waiting (Ruling 617) -------------------------------------------------------

def test_has_waiting():
    s = make_session()
    make_signup(s)
    make_signup(s, status=Signup.Status.CANCELLED)
    assert services.has_waiting(s) is False
    make_signup(s, status=Signup.Status.WAITING)
    assert services.has_waiting(s) is True
