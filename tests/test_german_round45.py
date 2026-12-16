"""German for round 45 (tell families with care)."""
import re

import pytest
from django.core import mail
from django.core.cache import cache
from django.utils import translation
from django.utils.translation import gettext, ngettext

from tests.factories import make_session, make_signup
from tests.test_admin import session_post
from tests.test_tell_families import a_session_with_families, cancel_url, change_url, note_of, texts_of

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    settings.TIME_ZONE = "Europe/Zurich"
    cache.clear()


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def test_the_cancel_page_in_german(admin_client):
    s = a_session_with_families()
    html = admin_client.get(cancel_url(s), **DE).content.decode()
    assert 'value="Ja, absagen und 2 Familien benachrichtigen"' in html
    words = text(html)
    for expected in (
        "Absagen", "2 Familien erhalten eine E-Mail.",
        "Ohne E-Mail-Adresse – bitte selbst informieren:", "Grund (freiwillig)",
        "Erscheint in der E-Mail und auf der Seite des Anlasses, zum Beispiel «Wegen des "
        "Schnees findet der Waldnachmittag heute nicht statt.»",
        "Abbrechen",
    ):
        assert expected in words


def test_the_cancel_page_for_nobody_in_german(admin_client):
    s = make_session()
    html = admin_client.get(cancel_url(s), **DE).content.decode()
    assert "Niemand ist angemeldet. Es wird keine E-Mail verschickt." in text(html)
    assert 'value="Ja, absagen"' in html


def test_the_report_in_german(admin_client):
    s = make_session()
    make_signup(s, name="Anna")
    response = admin_client.post(cancel_url(s), {"post": "yes", "reason": ""}, **DE)
    assert texts_of(response)[0] == "Abgesagt. 1 Familie wurde per E-Mail benachrichtigt."


def test_the_list_actions_report_in_german(admin_client):
    sessions = [make_session(), make_session()]
    for s in sessions:
        make_signup(s)
    data = {"action": "cancel_sessions", "_selected_action": [s.pk for s in sessions], "post": "yes"}
    response = admin_client.post("/admin/signups/session/", data, **DE)
    assert texts_of(response)[0] == "2 Anlässe abgesagt. 2 Familien wurden per E-Mail benachrichtigt."


def test_the_already_called_off_and_over_messages_in_german():
    with translation.override("de"):
        assert gettext("This session is already called off.") == "Dieser Anlass ist bereits abgesagt."
        assert gettext("This session has already taken place.") == "Dieser Anlass hat bereits stattgefunden."
        assert gettext("None of the selected sessions can be called off.") == (
            "Keiner der ausgewählten Anlässe kann abgesagt werden.")
        assert gettext("Not changed:") == "Nicht geändert:"
        assert gettext("Call off session …") == "Anlass absagen …"
        assert gettext("reason for calling off") == "Grund der Absage"
        assert ngettext("%(n)d session called off.", "%(n)d sessions called off.", 1) % {"n": 1} == (
            "1 Anlass abgesagt.")


def test_the_change_note_in_german(admin_client):
    s = a_session_with_families(place="Halle A")
    html = admin_client.get(change_url(s), **DE).content.decode()
    note = text(note_of(html))
    assert "Beim Speichern erhalten 2 Familien eine E-Mail zur neuen Zeit oder zum neuen Ort." in note
    assert "Nur eine Korrektur – keine E-Mail senden" in note


def save(client, session, **changes):
    return client.post(change_url(session), session_post(session, **changes), **DE)


def test_the_reports_after_a_change_in_german(admin_client):
    s = make_session(place="Halle A")
    make_signup(s, name="Anna")
    response = save(admin_client, s, place="Halle B")
    assert "Die neue Zeit oder der neue Ort wurde 1 Familie per E-Mail geschickt." in texts_of(response)
    mail.outbox.clear()
    response = save(admin_client, s, place="Halle C", just_a_correction="on")
    assert "Die Familien wurden nicht benachrichtigt (nur eine Korrektur)." in texts_of(response)
    assert mail.outbox == []
