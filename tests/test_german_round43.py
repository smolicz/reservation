"""German for round 43 (sign up with care)."""
import re

import pytest
from django.core.cache import cache
from django.urls import reverse

from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def title(html):
    return re.search(r"<title>(.*?)</title>", html, re.S).group(1)


def test_a_failed_sign_up_in_german(client):
    s = make_session()
    form = dict(name="", email="", adults=0, children=0, website="")
    html = client.post(reverse("session_detail", args=[s.public_id]), form, **DE).content.decode()
    assert title(html).startswith("Fehler: ")
    words = text(html)
    for expected in ("Bitte prüfen Sie Ihre Angaben", "Bitte geben Sie Ihren Namen ein.",
                     "Bitte geben Sie Ihre E-Mail-Adresse ein."):
        assert expected in words


def ask(client, signup):
    url = reverse("manage", args=[signup.token])
    return text(client.post(url, {"action": "cancel"}, **DE).content.decode())


def test_the_question_for_a_confirmed_family_in_german(client):
    s = make_session(title="Waldtag")
    words = ask(client, make_signup(s))
    assert "Von «Waldtag» abmelden?" in words
    assert "Ihre Plätze werden für andere Familien frei." in words
    assert "Ja, abmelden" in words and "Angemeldet bleiben" in words


def test_the_question_for_a_waiting_family_in_german(client):
    s = make_session(title="Waldtag", max_people=2)
    make_signup(s, adults=1, children=1)
    words = ask(client, make_signup(s, status=Signup.Status.WAITING))
    assert "Warteliste für «Waldtag» verlassen?" in words
    assert "Sie verlieren Ihre Nummer auf der Warteliste." in words
    assert "Ja, Warteliste verlassen" in words and "Auf der Warteliste bleiben" in words


def test_the_title_of_the_question_and_saved_in_german(client):
    su = make_signup(make_session(title="Waldtag"))
    url = reverse("manage", args=[su.token])
    assert title(client.post(url, {"action": "cancel"}, **DE).content.decode()).startswith("Wirklich abmelden?")
    assert "Gespeichert: " in text(client.get(url + "?saved=1", **DE).content.decode())


def test_the_rule_in_german(client):
    s = make_session()
    words = text(client.get(reverse("session_detail", args=[s.public_id]), **DE).content.decode())
    assert re.search(r"Sie können sich bis zum Beginn abmelden\. Bitte tun Sie es spätestens \d+ "
                     r"Stunden vorher, damit eine andere Familie nachrücken kann\. Spätere "
                     r"Abmeldungen und Nichterscheinen werden vermerkt\.", words)
