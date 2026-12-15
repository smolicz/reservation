import pathlib
import re

import pytest
from django.core import mail
from django.urls import reverse

from signups import services
from tests.factories import make_session

pytestmark = pytest.mark.django_db
PO = pathlib.Path(__file__).resolve().parent.parent / "locale/de/LC_MESSAGES/django.po"


def test_every_string_is_translated():
    text = PO.read_text(encoding="utf-8")
    entries = text.split("\n\n")[1:]  # skip the header entry
    untranslated = [
        e for e in entries
        if re.search(r'^msgstr(\[\d\])? ""\s*$', e, re.M) and not re.search(r'^msgstr(\[\d\])? ""\n"', e, re.M)
    ]
    assert untranslated == []
    assert "#, fuzzy" not in text


def test_german_page_and_email(client, settings):
    settings.LANGUAGE_CODE = "de"
    s = make_session()
    body = client.get(
        reverse("session_detail", args=[s.public_id]), HTTP_ACCEPT_LANGUAGE="de"
    ).content.decode()
    assert "Anmelden" in body and "Sign up" not in body
    services.request_signup(s, name="Anna", email="a@example.ch", adults=1, children=1)
    assert "bestätigen" in mail.outbox[0].body.lower()


def test_english_for_english_browsers(client):
    s = make_session()
    body = client.get(
        reverse("session_detail", args=[s.public_id]), HTTP_ACCEPT_LANGUAGE="en"
    ).content.decode()
    assert "Sign up" in body


def test_new_pages_are_german(client):
    s = make_session(max_people=20)
    de = {"HTTP_ACCEPT_LANGUAGE": "de"}
    session_page = client.get(reverse("session_detail", args=[s.public_id]), **de).content.decode()
    assert "Zum Kalender hinzufügen" in session_page
    assert "Datenschutz" in session_page
    privacy_page = client.get(reverse("privacy"), **de).content.decode()
    assert "Datenschutz" in privacy_page
    home_page = client.get(reverse("home"), **de).content.decode()
    assert 'aria-label="Sprache"' in home_page
    for body in (session_page, privacy_page, home_page):
        for english in ("Add to calendar", "places taken", "Privacy"):
            assert english not in body


def test_appearance_admin_is_german(admin_client):
    response = admin_client.get("/admin/theming/appearance/", follow=True, HTTP_ACCEPT_LANGUAGE="de")
    assert response.redirect_chain == [("/admin/theming/appearance/1/change/", 302)]
    body = response.content.decode()
    assert "Erscheinungsbild" in body
