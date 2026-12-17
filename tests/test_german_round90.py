"""German for round 90, the status where you decide («Der Stand, wo man entscheidet»): the session
page's chip and the organisers' badges, chips and add link say what the home page says (Rulings
4511, 4529). No new message: every word below is already in the catalogue."""
import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
FULL = "Ausgebucht, Warteliste offen"
CANCELLED = "Abgesagt"
TAKEN_PLACE = "Hat stattgefunden"
ADD = "Anlass hinzufügen"


def few(n: int) -> str:
    return f"Noch {n} Platz frei" if n == 1 else f"Noch {n} Plätze frei"


def session_with(max_people, taken, **values):
    session = make_session(max_people=max_people, **values)
    if taken:
        make_signup(session, adults=taken, children=0)
    return session


def chips(html: str) -> list:
    return [" ".join(re.sub(r"<[^>]+>", " ", chip).split())
            for chip in re.findall(r'<p class="room-chip[^"]*">(.*?)</p>', html, re.S)]


def test_the_session_pages_chip_in_german(client):
    open_one = session_with(10, 9)
    html = client.get(reverse("session_detail", args=[open_one.public_id]), **DE).content.decode()
    assert chips(html) == [few(1), few(1)]
    full = session_with(2, 2)
    html = client.get(reverse("session_detail", args=[full.public_id]), **DE).content.decode()
    assert chips(html) == [FULL]


def badges(cell: str) -> list:
    return re.findall(r'<span class="gl-badge[^"]*">([^<]+)</span>', cell)


def test_the_sessions_list_says_each_state_in_german(admin_client):
    full = session_with(2, 2, title="Turnen")
    make_signup(full, status=Signup.Status.WAITING)
    session_with(10, 7, title="Basteln")
    session_with(10, 0, title="Malen", cancelled_at=timezone.now())
    session_with(10, 2, title="Laternen", starts_at=timezone.now() - timedelta(days=2))
    html = admin_client.get(reverse("admin:signups_session_changelist"), **DE).content.decode()
    rows = {title: row for row in re.findall(r"<tr.*?</tr>", html, re.S)
            for title in ("Turnen", "Basteln", "Malen", "Laternen") if f">{title} <" in row}
    assert badges(rows["Turnen"]) == [FULL]
    assert badges(rows["Basteln"]) == [few(3)]
    assert badges(rows["Malen"]) == [CANCELLED]
    assert badges(rows["Laternen"]) == [TAKEN_PLACE]
    assert re.search(r'class="addlink">\s*' + ADD + r"\s*</a>", html)


def test_coming_up_says_it_in_german(admin_client):
    session_with(2, 2, title="Turnen")
    session_with(10, 9, title="Basteln")
    html = admin_client.get("/admin/", **DE).content.decode()
    assert f'<span class="gl-badge gl-full">{FULL}</span>' in html
    assert f'<span class="gl-badge gl-few">{few(1)}</span>' in html


def test_the_change_pages_card_says_it_in_german(admin_client):
    session = session_with(10, 8)
    html = admin_client.get(reverse("admin:signups_session_change", args=[session.pk]), **DE).content.decode()
    heading = re.search(r'<h2 id="glance-heading">(.*?)</h2>', html, re.S).group(1)
    assert badges(heading) == [few(2)]


# --- the code review (Ruling 4561a) ----------------------------------------------------------------

TOO_FEW = ("Im Moment sind nicht mehr genügend Plätze für Ihre Anmeldung frei. Wenn Sie bestätigen, kommen Sie "
           "auf die Warteliste.")


def test_the_sent_page_shows_the_real_room_in_german(client):
    session = session_with(10, 8)
    html = client.get(reverse("signup_sent", args=[session.public_id]) + "?wait=4", **DE).content.decode()
    assert few(2) in html and FULL not in html


def test_the_manage_pages_sentence_for_too_few_places_in_german(client):
    signup = make_signup(session_with(10, 8), status=Signup.Status.PENDING, adults=4, children=0)
    html = client.get(reverse("manage", args=[signup.token]), **DE).content.decode()
    assert TOO_FEW in html and "ausgebucht" not in html


# --- the confirmation email (Ruling 4561g) -----------------------------------------------------------

def test_the_confirmation_email_for_too_few_places_in_german(settings):
    from signups import messages

    settings.LANGUAGE_CODE = "de"
    signup = make_signup(session_with(10, 8), status=Signup.Status.PENDING, adults=4, children=0)
    message = messages.build_message(messages.CONFIRM, signup)
    for text in (message.body, message.html):
        assert text.count(TOO_FEW) == 1 and "ausgebucht" not in text
