"""«Saved», tab titles, cancelled first, session links and the rule's copy (Rulings 606–612, 621–623, 625)."""
import re
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest
from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from signups import services
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
SITE_CSS = ROOT / "signups/static/signups/site.css"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
CLUB = settings.CLUB_NAME


def get(client, path):
    response = client.get(path, **EN)
    assert response.status_code == 200
    return response.content.decode()


def title(html):
    return re.search(r"<title>(.*?)</title>", html, re.S).group(1)


def manage_url(signup):
    return reverse("manage", args=[signup.token])


def session_url(session):
    return reverse("session_detail", args=[session.public_id])


def main(html):
    return re.search(r"<main[^>]*>(.*)</main>", html, re.S).group(1)


def saved_notice(html):
    found = re.search(
        r'<p class="notice notice-ok" id="saved" role="status">(<svg.*?</svg>)<span>(.*?)</span></p>', html, re.S
    )
    return found and found.group(2)


# --- «Saved» (Rulings 606, 620, 623) ------------------------------------------------

def test_a_change_of_numbers_comes_back_saved(client):
    su = make_signup(make_session(), adults=1, children=1)
    response = client.post(manage_url(su), {"action": "update", "adults": 2, "children": 1}, **EN)
    # Its own fragment: else the redirect keeps the form's #numbers, below the notice (Ruling 626m).
    assert response.status_code == 302 and response.url == manage_url(su) + "?saved=1#saved"
    html = get(client, response.url)
    assert html.count('id="saved"') == 1
    assert saved_notice(html) == "Saved: 2 adults ·\u00a01 child"
    page = main(html)
    assert page.index("<h1>Your sign-up</h1>") < page.index("notice-ok") < page.index('<div class="card">')


def test_saved_while_waiting(client):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    su = make_signup(s, status=Signup.Status.WAITING, adults=2, children=0)
    response = client.post(manage_url(su), {"action": "update", "adults": 1, "children": 0}, **EN)
    assert response.url == manage_url(su) + "?saved=1#saved"
    assert saved_notice(get(client, response.url)) == "Saved: 1 adult"


def test_no_notice_without_the_parameter_or_after_deregistering(client):
    su = make_signup(make_session())
    assert "notice-ok" not in get(client, manage_url(su))
    response = client.post(manage_url(su), {"action": "cancel", "confirm": "1"}, **EN)
    assert response.url == manage_url(su)  # no «Saved» for deregistering
    assert "notice-ok" not in get(client, manage_url(su) + "?saved=1")


def test_no_notice_for_a_sign_up_not_confirmed_yet(client):
    su = make_signup(make_session(), status=Signup.Status.PENDING)
    assert "notice-ok" not in get(client, manage_url(su) + "?saved=1")


def test_no_notice_on_a_page_that_comes_back_from_a_post(client):
    # The forms post to the address as it is, ?saved=1 included (Ruling 626g).
    su = make_signup(make_session(max_people=2), adults=1, children=1)
    address = manage_url(su) + "?saved=1"
    for data in (
        {"action": "cancel"},  # the question
        {"action": "update", "adults": 0, "children": 0},  # the form's own error
        {"action": "update", "adults": 2, "children": 2},  # not enough places
    ):
        response = client.post(address, data, **EN)
        assert response.status_code == 200 and "notice-ok" not in response.content.decode(), data


def test_signing_up_again_posts_to_its_own_section(client):
    su = make_signup(make_session(), status=Signup.Status.CANCELLED, confirmed_at=timezone.now())
    html = get(client, manage_url(su))
    # To the page's own path: the address it is on still ends in #deregister after the
    # redirect that deregistered, and the page signed up again would land there (Ruling 626n).
    # Since Ruling 2921 the form has the numbers, so it lands at its own section, as
    # «Change the numbers» does at #numbers.
    assert re.search(
        rf'<form class="card" method="post" action="{manage_url(su)}#rejoin" novalidate>'
        r'<input type="hidden" name="csrfmiddlewaretoken"[^>]*>.*?'
        r'<button type="submit" name="action" value="rejoin">Sign up again</button>',
        html, re.S,
    )
    response = client.post(manage_url(su), {"action": "rejoin"}, **EN)
    assert response.url == manage_url(su)


def test_the_ok_notice_reuses_the_confirmed_colours_and_sits_after_the_notice():
    css = SITE_CSS.read_text(encoding="utf-8")
    rule = ".notice-ok { color: var(--ok); background: var(--ok-bg); }"
    assert rule in css and css.index(".notice {") < css.index(rule)
    assert SITE_CSS.stat().st_size <= 20_200


# --- the manage page's own errors (Ruling 622) --------------------------------------

def test_the_numbers_section_is_the_place_to_land(client):
    su = make_signup(make_session())
    html = get(client, manage_url(su))
    section = re.search(r'<section id="numbers">(.*?)</section>', html, re.S).group(1)
    assert section.lstrip().startswith("<h2>Change the numbers</h2>")
    assert '<form class="card" method="post" action="#numbers" novalidate>' in section
    assert html.count('id="numbers"') == 1


def test_a_failed_change_says_error_in_the_title_and_shows_its_error_in_the_form(client):
    s = make_session(title="Gym", max_people=2)
    su = make_signup(s, adults=1, children=1)
    base = f"Your sign-up – Gym – {CLUB}"
    for data in ({"action": "update", "adults": 0, "children": 0}, {"action": "update", "adults": 2, "children": 2}):
        html = client.post(manage_url(su), data, **EN).content.decode()
        assert title(html) == f"Error: {base}", data
        section = re.search(r'<section id="numbers">(.*?)</section>', html, re.S).group(1)
        assert "data-error" in section and html.count("data-error") == 1, data
    assert "There are not enough places left for that many people." in section


def test_an_error_without_the_numbers_keeps_its_place_at_the_top(client):
    # «Sign up again» has the numbers since Ruling 2921, and shows its error in its own
    # section (tests/test_sign_up_again.py); deregistering has none, and its error stays on top.
    su = make_signup(make_session())
    with mock.patch.object(services, "cancel_signup", side_effect=services.SignupClosed):
        html = client.post(manage_url(su), {"action": "cancel", "confirm": "1"}, **EN).content.decode()
    assert title(html).startswith("Error: ")
    page = main(html)
    assert "This session can no longer be changed." in page and page.count("data-error") == 1
    assert page.index("data-error") < page.index('<section id="numbers">')


def test_a_session_closed_meanwhile_says_so(client):
    su = make_signup(make_session())
    with mock.patch.object(services, "change_numbers", side_effect=services.SignupClosed):
        html = client.post(manage_url(su), {"action": "update", "adults": 2, "children": 1}, **EN).content.decode()
    assert title(html).startswith("Error: ") and "This session can no longer be changed." in html


# --- titles (Rulings 607, 621) ------------------------------------------------------

def test_the_sent_page_title_and_its_session_link(client):
    s = make_session(title="Gym")
    html = get(client, reverse("signup_sent", args=[s.public_id]))
    assert title(html) == f"Check your email – Gym – {CLUB}"
    # Ruling 608: the session's title under the heading, linked; the button stays.
    assert re.search(
        rf'<h1 class="centred">Check your email</h1>\s*<p class="title centred"><a href="{session_url(s)}">Gym</a></p>',
        html,
    )
    assert f'<a class="button secondary" href="{session_url(s)}">Back to the session</a>' in html


@pytest.mark.parametrize("outcome, heading", [
    ("confirmed", "You are signed up"),
    ("waiting", "You are on the waiting list"),
    ("full", "This session is full"),
    ("closed", "Sign-up is closed"),
])
def test_the_confirm_page_title_is_its_heading_and_the_session(client, outcome, heading):
    now = timezone.now()
    if outcome == "confirmed":
        su = make_signup(make_session(title="Gym"), status=Signup.Status.PENDING)
    elif outcome == "waiting":
        s = make_session(title="Gym", max_people=2)
        make_signup(s, adults=1, children=1)
        su = make_signup(s, status=Signup.Status.PENDING)
    elif outcome == "full":  # a party bigger than the whole session
        su = make_signup(make_session(title="Gym", max_people=2), status=Signup.Status.PENDING, adults=3)
    else:
        su = make_signup(make_session(title="Gym", starts_at=now - timedelta(minutes=5)), status=Signup.Status.PENDING)
    html = get(client, reverse("confirm", args=[su.token]))
    assert f'data-outcome="{outcome}"' in html
    assert title(html) == f"{heading} – Gym – {CLUB}"
    assert f'<h1 class="centred">{heading}</h1>' in html


def test_the_manage_page_title(client):
    su = make_signup(make_session(title="Gym"))
    assert title(get(client, manage_url(su))) == f"Your sign-up – Gym – {CLUB}"
    html = client.post(manage_url(su), {"action": "cancel"}, **EN).content.decode()
    assert title(html) == f"Deregister? Your sign-up – Gym – {CLUB}"


def test_session_page_titles_by_state(client):
    now = timezone.now()
    cancelled = make_session(title="Gym", cancelled_at=now)
    over = make_session(title="Swim", starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1))
    assert title(get(client, session_url(cancelled))) == f"Cancelled: Gym – {CLUB}"
    assert title(get(client, session_url(over))) == f"Swim – {CLUB}"


def test_titles_are_escaped(client):
    s = make_session(title="<b>Gym</b> & co", cancelled_at=timezone.now())
    su = make_signup(s)
    escaped = "&lt;b&gt;Gym&lt;/b&gt; &amp; co"
    assert title(get(client, session_url(s))) == f"Cancelled: {escaped} – {CLUB}"
    assert title(get(client, manage_url(su))) == f"Your sign-up – {escaped} – {CLUB}"
    assert title(get(client, reverse("signup_sent", args=[s.public_id]))) == f"Check your email – {escaped} – {CLUB}"


# --- cancelled, over and closed say so first (Rulings 609, 621) ---------------------

def states():
    now = timezone.now()
    return {
        "cancelled": (make_session(cancelled_at=now, description="Bring a snack.", is_example=True),
                      '<div class="notice notice-bad"><svg', "This session has been cancelled."),
        "over": (make_session(starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1),
                              description="Bring a snack.", is_example=True),
                 '<p class="notice"><svg', "This session has taken place."),
        "closed": (make_session(starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(hours=1),
                                description="Bring a snack.", is_example=True),
                   '<p class="notice"><svg', "Sign-up for this session is closed."),
    }


@pytest.mark.parametrize("state", ["cancelled", "over", "closed"])
def test_the_notice_comes_first(client, state):
    session, start, words = states()[state]
    page = main(get(client, session_url(session)))
    notice = page.index(words)
    assert page.index("</h1>") < page.index("data-example") < notice < page.index('class="facts"')
    assert page.index("Bring a snack.") > notice
    assert page.count(words) == 1 and page.rfind(start, 0, notice) > page.index("data-example")


@pytest.mark.parametrize("state", ["cancelled", "over"])
def test_the_way_on_stays_where_it_was(client, state):
    session, _start, words = states()[state]
    page = main(get(client, session_url(session)))
    way_on = page.index('<p class="way-on"><a href="/">See upcoming sessions</a></p>')
    assert page.index("Bring a snack.") < way_on


def test_an_open_session_has_no_state_notice_under_its_heading(client):
    page = main(get(client, session_url(make_session())))
    assert re.search(r"</h1>\s*<div class=\"before-signup\">\s*<div class=\"facts\">", page)


# --- the cards link their session (Ruling 610) --------------------------------------

def test_the_manage_card_links_its_session(client):
    s = make_session(title="Gym")
    su = make_signup(s)
    html = get(client, manage_url(su))
    assert f'<div class="card">\n  <p class="title"><a href="{session_url(s)}">Gym</a></p>' in html


@pytest.mark.parametrize("full", [False, True])
def test_the_confirm_card_links_its_session(client, full):
    s = make_session(title="Gym", max_people=2)
    if full:
        make_signup(s, adults=1, children=1)
    su = make_signup(s, status=Signup.Status.PENDING)
    html = get(client, reverse("confirm", args=[su.token]))
    assert f'<p class="title"><a href="{session_url(s)}">Gym</a></p>' in html


# --- the confirm page leads with the calendar (Ruling 611) --------------------------

def test_the_confirm_page_leads_with_the_calendar(client):
    s = make_session()
    su = make_signup(s, status=Signup.Status.PENDING)
    html = get(client, reverse("confirm", args=[su.token]))
    calendar = reverse("session_calendar", args=[s.public_id])
    assert re.search(rf'<p><a class="button" href="{calendar}"><svg.*?</svg>Add to calendar</a></p>', html, re.S)
    assert f'<p><a class="button secondary" href="{manage_url(su)}">Change or deregister</a></p>' in html
    assert html.index("Add to calendar</a>") < html.index("Change or deregister")


# --- the rule's copy (Rulings 612, 625) ---------------------------------------------

def test_the_rule_invites_rather_than_warns(client):
    html = get(client, session_url(make_session(cutoff_hours=24)))
    assert (
        '<p class="rule">You can deregister until the start. Please do so at least 24 hours before, '
        "so another family can take your place. Later deregistrations and not turning up are noted.</p>"
    ) in html
    html = get(client, session_url(make_session(cutoff_hours=0)))
    assert '<p class="rule">You can deregister at any time before the start.</p>' in html
