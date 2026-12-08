import pathlib
import re

import pytest
from django.core import mail
from django.urls import reverse

from signups import services
from tests.factories import make_session

pytestmark = pytest.mark.django_db
LOCALE = pathlib.Path(__file__).resolve().parent.parent / "locale"


@pytest.mark.parametrize("language", ["de", "fr", "it"])
def test_every_string_is_translated(language):
    text = (LOCALE / language / "LC_MESSAGES/django.po").read_text(encoding="utf-8")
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
