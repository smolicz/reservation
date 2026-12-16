"""German for round 22 (a note to the families of a session)."""
import html as htmllib
import re

import pytest
from django.contrib.admin.models import LogEntry
from django.contrib.messages import get_messages
from django.core import mail
from django.core.cache import cache
from django.urls import reverse

from signups.models import Signup
from signups.notes import note_recipients
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"
    cache.clear()


def note_url(session):
    return reverse("admin:signups_session_note", args=[session.pk])


def test_session_page_offers_the_note_in_german(admin_client):
    s = make_session()
    make_signup(s)
    html = admin_client.get(reverse("admin:signups_session_change", args=[s.pk]), **DE).content.decode()
    assert "Gesendete Mitteilungen" in html
    assert "Den Familien schreiben" in html
    assert "Noch keine Mitteilungen gesendet." in html


def test_note_page_and_preview_in_german(admin_client):
    s = make_session(title="Eltern-Kind-Turnen")
    make_signup(s, name="Anna")
    make_signup(s, name="Bruno")
    make_signup(s, name="Meier", email="")
    make_signup(s, status=Signup.Status.WAITING)
    html = admin_client.get(note_url(s), **DE).content.decode()
    assert "Geht an 2 Familien." in html
    assert "Ohne E-Mail-Adresse, bitte selbst benachrichtigen: Meier" in html
    assert "Auch an die Warteliste" in html
    assert ">Mitteilung</label>" in html
    preview = admin_client.post(note_url(s), {"text": "Bitte Hallenschuhe mitnehmen"}, **DE).content.decode()
    assert 'value="An 2 Familien senden"' in preview
    assert "Vorschau" in preview
    email = htmllib.unescape(re.search(r'srcdoc="([^"]*)"', preview).group(1))
    assert "Eine Mitteilung von" in email and "zu Eltern-Kind-Turnen:" in email


def test_one_family_is_singular_in_german(admin_client):
    s = make_session()
    make_signup(s)
    html = admin_client.get(note_url(s), **DE).content.decode()
    assert "Geht an 1 Familie." in html


def test_sending_in_german(admin_client):
    s = make_session(title="Eltern-Kind-Turnen")
    make_signup(s)
    make_signup(s)
    expected = len(note_recipients(s, False)[0])
    response = admin_client.post(
        note_url(s), {"text": "Bitte Hallenschuhe mitnehmen", "send": "1", "expected": str(expected)}, **DE
    )
    shown = [str(m) for m in get_messages(response.wsgi_request)]
    assert shown == ["Mitteilung an 2 Familien gesendet."]
    assert {m.subject for m in mail.outbox} == {"Mitteilung zu «Eltern-Kind-Turnen»"}
    assert LogEntry.objects.get().get_change_message() == "Mitteilung an 2 Familien gesendet."
    page = admin_client.get(reverse("admin:signups_session_change", args=[s.pk]), **DE).content.decode()
    assert "2 Familien" in page
    again = admin_client.post(
        note_url(s), {"text": "Bitte Hallenschuhe mitnehmen", "send": "1", "expected": str(expected)}, **DE
    )
    shown = [str(m) for m in get_messages(again.wsgi_request)]
    assert any(m.startswith("Diese Mitteilung wurde bereits um ") for m in shown)


def test_changed_count_in_german(admin_client):
    s = make_session()
    make_signup(s)
    html = admin_client.post(
        note_url(s), {"text": "Hallo", "send": "1", "expected": "5"}, **DE
    ).content.decode()
    assert "Die Zahl der Familien hat sich geändert. Bitte prüfen und nochmals senden." in html
