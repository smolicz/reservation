"""German for round 55, a series of sessions: the Repeat link and page, its two steps, the
button that counts, the refusals, the message and the history line (Ruling 1141); after the
code review, the reason in place of Make and a change meanwhile (Rulings 1143, 1145)."""
import re
from datetime import datetime, timedelta
from html import unescape

import pytest
from django.contrib.admin.models import LogEntry
from django.utils import translation

from signups.models import Session
from tests.test_copy_session import ZURICH, admin, frozen, object_tools, source_session  # noqa: F401
from tests.test_repeat_session import repeat_url, told

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def german(client, session, **rule) -> str:
    response = client.get(repeat_url(session, **rule), **DE)
    assert response.status_code == 200
    return response.content.decode()


def test_the_link_and_the_first_step_are_german(admin, frozen):
    source = source_session()
    from tests.test_admin import change_url
    tools = text(admin.get(change_url(source), **DE).content.decode())
    assert "Wiederholen" in tools
    page = text(german(admin, source))
    assert "«Spielgruppe Sonnenberg» wiederholen" in page
    for words in ("Wie oft", "Jede Woche", "Alle zwei Wochen", "Alle vier Wochen", "Bis"):
        assert words in page, words
    assert "Termine anzeigen" in unescape(german(admin, source))


def test_the_second_step_is_german(admin, frozen):
    source = source_session()
    body = german(admin, source, every=1, until="2027-01-06")
    page = text(body)
    assert "Termine" in page
    assert "Angekreuzte Anlässe erstellen" in unescape(body)
    # The counting script's words: one for every number of ticks, in German (json_script
    # writes the umlaut as an escape).
    assert "1 Anlass erstellen" in body
    assert "3 Anl\\u00e4sse erstellen" in body


def test_the_refusals_are_german(admin, frozen):
    source = source_session()
    nothing = admin.post(repeat_url(source), {"every": 1, "until": "2027-01-06"}, **DE)
    assert "Bitte mindestens ein Datum ankreuzen." in text(nothing.content.decode())
    too_far = text(german(admin, source, every=1, until="2028-06-01"))
    assert "Höchstens ein Jahr nach dem Anlass." in too_far
    too_soon = text(german(admin, source, every=4, until="2026-12-17"))
    assert "Kein Datum passt. Bitte einen späteren Tag wählen." in too_soon


def test_a_taken_date_says_so_in_german(admin, frozen):
    source = source_session()
    admin.post(repeat_url(source), {"every": 1, "until": "2027-01-06", "step": ["2"]}, **DE)
    page = text(german(admin, source, every=1, until="2027-01-06"))
    assert "(schon vorhanden)" in page
    again = admin.post(repeat_url(source), {"every": 1, "until": "2027-01-06", "step": ["2"]}, **DE)
    assert "Diese Termine gibt es schon." in text(again.content.decode())


def test_the_message_is_german(admin, frozen):
    source = source_session()
    one = admin.post(repeat_url(source), {"every": 1, "until": "2027-01-06", "step": ["3"]}, **DE)
    assert told(one) == ["1 Anlass erstellt, am Mi, 30. Dezember 2026."]
    Session.objects.exclude(pk=source.pk).delete()
    two = admin.post(repeat_url(source), {"every": 1, "until": "2027-01-06", "step": ["2", "3"]}, **DE)
    assert told(two)[-1:] == ["2 Anlässe erstellt, vom Mi, 23. Dezember 2026 bis Mi, 30. Dezember 2026."]


def test_the_history_line_is_in_the_clubs_language(admin, frozen, settings):
    """Ruling 1141: «Wiederholung von «…»», written in the club's language."""
    settings.LANGUAGE_CODE = "de"
    source = source_session()
    admin.post(repeat_url(source), {"every": 1, "until": "2027-01-06", "step": ["2"]}, **DE)
    entry = LogEntry.objects.latest("pk")
    with translation.override("de"):
        assert entry.get_change_message() == "Wiederholung von «Spielgruppe Sonnenberg»"


def test_a_change_meanwhile_is_told_in_german(admin, frozen):
    # Ruling 1145: the page posts the start it was shown with.
    source = source_session()
    shown = source.starts_at.isoformat()
    Session.objects.filter(pk=source.pk).update(starts_at=source.starts_at + timedelta(weeks=1), ends_at=source.ends_at + timedelta(weeks=1))
    response = admin.post(repeat_url(source), {"every": 1, "until": "2027-01-06", "starts": shown, "step": ["2"]}, **DE)
    assert "Dieser Anlass wurde inzwischen geändert. Bitte die Termine noch einmal prüfen." in text(response.content.decode())


def test_with_every_date_there_the_reason_is_german(admin, frozen):
    # Ruling 1143.
    source = source_session()
    for day in ((2026, 12, 23), (2026, 12, 30), (2027, 1, 6)):
        start = datetime(*day, 9, 30, tzinfo=ZURICH)
        Session.objects.create(title=source.title, starts_at=start, ends_at=start + timedelta(minutes=90))
    assert "Diese Termine gibt es schon." in text(german(admin, source, every=1, until="2027-01-06"))
