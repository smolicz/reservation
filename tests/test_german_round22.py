"""German for round 22 (a note to the families of a session)."""
import html as htmllib
import re

import pytest
from django.contrib.admin.models import LogEntry
from django.contrib.messages import get_messages
from django.core import mail
from django.core.cache import cache
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext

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
    # The heading's msgid is "Notes to the families" since round 47 (Ruling 935). Until the
    # catalogue has its German («Mitteilungen an die Familien»), this checks the msgid; pin the
    # German words here once it does.
    with translation.override("de"):
        heading = gettext("Notes to the families")
    assert f'<h2 id="notes-heading">{heading}</h2>' in html and "Gesendete Mitteilungen" not in html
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
    assert "Ohne E-Mail-Adresse, bitte selbst informieren: Meier" in html
    assert "Auch an die Warteliste" in html
    assert ">Mitteilung</label>" in html
    preview = admin_client.post(note_url(s), {"text": "Bitte Hallenschuhe mitnehmen"}, **DE).content.decode()
    assert 'value="An 2 Familien senden"' in preview
    assert "Vorschau" in preview
    email = htmllib.unescape(re.search(r'srcdoc="([^"]*)"', preview).group(1))
    assert "Eine Mitteilung von" in email and "zu «Eltern-Kind-Turnen»:" in email
    assert "Betreff: Mitteilung zu «Eltern-Kind-Turnen»" in htmllib.unescape(preview)


def test_one_family_is_singular_in_german(admin_client):
    s = make_session()
    make_signup(s)
    html = admin_client.get(note_url(s), **DE).content.decode()
    assert "Geht an 1 Familie." in html


def send(admin_client, s, text, expected, waiting=False):
    data = {"text": text, "send": "1", "expected": str(expected),
            "previewed_text": text, "previewed_waiting": "1" if waiting else "0"}
    if waiting:
        data["include_waiting"] = "on"
    return admin_client.post(note_url(s), data, **DE)


def test_sending_in_german(admin_client):
    s = make_session(title="Eltern-Kind-Turnen")
    make_signup(s)
    make_signup(s)
    expected = len(note_recipients(s, False)[0])
    response = send(admin_client, s, "Bitte Hallenschuhe mitnehmen", expected)
    shown = [str(m) for m in get_messages(response.wsgi_request)]
    assert shown == ["Mitteilung an 2 Familien gesendet."]
    assert {m.subject for m in mail.outbox} == {"Mitteilung zu «Eltern-Kind-Turnen»"}
    assert LogEntry.objects.get().get_change_message() == "Mitteilung an 2 Familien gesendet."
    page = admin_client.get(reverse("admin:signups_session_change", args=[s.pk]), **DE).content.decode()
    assert "2 Familien" in page
    again = send(admin_client, s, "Bitte Hallenschuhe mitnehmen", expected)
    shown = [str(m) for m in get_messages(again.wsgi_request)]
    assert any(re.fullmatch(r"Diese Mitteilung wurde bereits um \d\d:\d\d an 2 Familien gesendet\.", m)
               for m in shown), shown


def test_changed_count_in_german(admin_client):
    s = make_session()
    make_signup(s)
    html = send(admin_client, s, "Hallo", 5).content.decode()
    assert "Die Zahl der Familien hat sich geändert. Bitte prüfen und nochmals senden." in html


def test_changed_text_in_german(admin_client):
    s = make_session()
    make_signup(s)
    data = {"text": "Neu", "send": "1", "expected": "1", "previewed_text": "Alt", "previewed_waiting": "0"}
    html = admin_client.post(note_url(s), data, **DE).content.decode()
    assert "Die Mitteilung hat sich seit der Vorschau geändert. Bitte prüfen und nochmals senden." in html


def test_left_out_and_waiting_in_german(admin_client):
    s = make_session(title="Turnen")
    make_signup(s, name="Anna")
    make_signup(s, name="Lea", status=Signup.Status.WAITING)
    send(admin_client, s, "Hallo", 1)
    preview = admin_client.post(note_url(s), {"text": "Hallo", "include_waiting": "on"}, **DE).content.decode()
    assert "1 Familie hat diese Mitteilung um " in preview and "schon erhalten und wird ausgelassen." in preview
    mail.outbox.clear()
    send(admin_client, s, "Hallo", 1, waiting=True)
    page = admin_client.get(reverse("admin:signups_session_change", args=[s.pk]), **DE).content.decode()
    assert "mit Warteliste" in page
    [waiting_mail] = mail.outbox
    assert "Warteliste" in waiting_mail.body
    assert waiting_mail.to == [Signup.objects.get(name="Lea").email]


def test_partial_outcome_in_german(admin_client, monkeypatch):
    from django.contrib.auth.models import User

    from signups import services
    from tests.test_note import Recorder
    rec = Recorder()
    monkeypatch.setattr(services, "get_notifier", lambda: rec)
    s = make_session()
    meier = make_signup(s, name="Meier")
    make_signup(s, name="Rossi")
    rec.fail = {meier.pk}
    services.send_note(s, "Hallo", False, User.objects.create_user("org", is_staff=True))
    page = admin_client.get(reverse("admin:signups_session_change", args=[s.pk]), **DE).content.decode()
    words = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
    assert "1 von 2 Familien" in words and "nicht erreicht: Meier" in words
