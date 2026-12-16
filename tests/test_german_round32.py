"""German for round 32 (a way to reach the club)."""
import re
from html import unescape

import pytest
from django.core.cache import cache
from django.urls import reverse

from signups import messages
from tests.factories import make_session
from tests.test_appearance_admin import CHANGE_URL, form_data
from tests.test_email_html import DEFAULT_NOTE, fixed_signup
from tests.test_reach_the_club import ADDRESS, PROGRAMME_URL, set_appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    settings.CLUB_NAME = "Familienclub"
    cache.clear()


def test_the_contact_fields_in_german(admin_client):
    set_appearance()
    html = unescape(admin_client.get(CHANGE_URL, **DE).content.decode())
    assert re.search(r"<h2[^>]*>\s*Kontakt\s*</h2>", html)
    assert re.search(r'<label[^>]*for="id_contact_email"[^>]*>E-Mail für Fragen:</label>', html)
    assert re.search(r'<label[^>]*for="id_links"[^>]*>Links:</label>', html)
    assert ("Familien sehen sie unten auf jeder Seite und unter dem Anmeldeformular, und ihre "
            "Antworten auf die E-Mails des Vereins gehen dorthin. Nehmen Sie eine Adresse des "
            "Vereins, keine private: Sie ist öffentlich sichtbar.") in html
    assert ("Bis zu drei Adressen, eine pro Zeile: die Website des Vereins, seine Instagram- oder "
            "Facebook-Seite. Sie erscheinen unten auf jeder Seite.") in html


def test_the_link_errors_in_german(admin_client):
    set_appearance()
    text = "https://a.example\nhttps://b.example\nkeine adresse\nhttps://c.example\n" + "https://d.example/" + "x" * 200
    html = unescape(admin_client.post(CHANGE_URL, form_data(links=text), **DE).content.decode())
    assert "Zeile 3 ist keine Webadresse." in html
    assert "Zeile 5 ist zu lang: höchstens 200 Zeichen." in html
    assert "Höchstens drei Links, einer pro Zeile." in html


def test_the_session_page_line_in_german(client):
    set_appearance(contact_email=ADDRESS)
    session = make_session()
    html = client.get(reverse("session_detail", args=[session.public_id]), **DE).content.decode()
    assert f'<p class="hint">Fragen? Schreiben Sie dem Verein: <a href="mailto:{ADDRESS}">' in html


def test_the_email_line_in_german():
    set_appearance(contact_email=ADDRESS)
    message = messages.build_message(messages.CONFIRM, fixed_signup(), note=DEFAULT_NOTE)
    assert "Fragen? Antworten Sie einfach auf diese E-Mail.\n" in message.body
    assert "Fragen? Antworten Sie einfach auf diese E-Mail.<br>" in message.html


def test_the_programme_line_in_german(admin_client):
    set_appearance(contact_email=ADDRESS)
    html = admin_client.get(PROGRAMME_URL + "?months=6", **DE).content.decode()
    foot = re.search(r'<footer class="foot[^"]*">(.*?)</footer>', html, re.S).group(1)
    assert f"Fragen: {ADDRESS}" in unescape(foot)
