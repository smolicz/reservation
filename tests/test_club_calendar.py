from datetime import datetime, timedelta, timezone as dt_tz

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups.calendar import club_ics, session_ics
from signups.links import club_calendar_links
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db

NOW = datetime(2026, 12, 1, 8, 30, 15, tzinfo=dt_tz.utc)
GERMAN_EXAMPLE = "Dies ist ein Beispiel. Es zeigt, wie die Seite aussieht; der Anlass findet nicht statt."
ESCAPED_EXAMPLE = GERMAN_EXAMPLE.replace(",", "\\,").replace(";", "\\;")


def unfold(text):
    return text.replace("\r\n ", "")


def get_feed(client, **extra):
    return client.get(reverse("club_calendar"), **extra)


def test_headers(client):
    response = get_feed(client)
    assert response.status_code == 200
    assert response["Content-Type"] == "text/calendar; charset=utf-8"
    assert response["Content-Disposition"] == 'inline; filename="calendar.ics"'
    assert response["Cache-Control"] == "public, max-age=900"
    assert not response.has_header("Vary")


def test_no_vary_even_with_a_language_header(client):
    assert not get_feed(client, HTTP_ACCEPT_LANGUAGE="en").has_header("Vary")


def test_calendar_properties_and_escaped_name():
    ics = club_ics([], "Spiel, Spass; Mehr", now=NOW)
    lines = unfold(ics).split("\r\n")
    assert lines[:4] == ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//reservation//sign-ups//EN",
                         "METHOD:PUBLISH"]
    assert "X-WR-CALNAME:Spiel\\, Spass\\; Mehr" in lines
    assert "REFRESH-INTERVAL;VALUE=DURATION:PT6H" in lines
    assert "X-PUBLISHED-TTL:PT6H" in lines
    assert lines[-2:] == ["END:VCALENDAR", ""]


def test_long_club_name_is_folded():
    ics = club_ics([], "Ä" * 100, now=NOW)
    assert all(len(line.encode()) <= 75 for line in ics.split("\r\n"))
    assert "X-WR-CALNAME:" + "Ä" * 100 in unfold(ics)


def test_feed_uses_the_club_name(client, settings):
    settings.CLUB_NAME = "Rasselbande, Bern"
    assert "X-WR-CALNAME:Rasselbande\\, Bern\r\n" in get_feed(client).content.decode()


def test_window_and_order(client):
    now = timezone.now()
    old = make_session(title="Too old", starts_at=now - timedelta(days=61, hours=2))
    edge = make_session(title="Edge", starts_at=now - timedelta(days=59, hours=2))
    late = make_session(title="Late", starts_at=now + timedelta(days=20))
    soon = make_session(title="Soon", starts_at=now + timedelta(days=2))
    body = unfold(get_feed(client).content.decode())
    assert old.public_id not in body
    positions = [body.index(f"UID:{s.public_id}@") for s in (edge, soon, late)]
    assert positions == sorted(positions)
    assert body.count("BEGIN:VEVENT") == 3


def test_cancelled_session_is_marked(client):
    s = make_session(cancelled_at=timezone.now())
    body = get_feed(client).content.decode()
    assert f"UID:{s.public_id}@" in body
    assert "STATUS:CANCELLED\r\n" in body


def test_cancelled_session_says_so_in_the_summary(client):
    s = make_session(title="Play, afternoon", cancelled_at=timezone.now())
    for lang in ("en", "de"):
        body = unfold(get_feed(client, HTTP_ACCEPT_LANGUAGE=lang).content.decode())
        assert "SUMMARY:Abgesagt: Play\\, afternoon\r\n" in body
    from django.utils import translation
    with translation.override("en"):
        single = unfold(session_ics(s, now=NOW))
    assert "SUMMARY:Abgesagt: Play\\, afternoon\r\n" in single
    assert "STATUS:CANCELLED\r\n" in single


def test_normal_session_summary_is_the_title(client):
    make_session(title="Play afternoon")
    assert "SUMMARY:Play afternoon\r\n" in get_feed(client).content.decode()


def test_feed_content_language_is_the_clubs(client):
    assert get_feed(client, HTTP_ACCEPT_LANGUAGE="en")["Content-Language"] == "de"


def test_example_session_starts_with_the_german_line_whatever_the_request_language(client):
    s = make_session(is_example=True, description="Bring a hat")
    for lang in ("en", "de"):
        body = unfold(get_feed(client, HTTP_ACCEPT_LANGUAGE=lang).content.decode())
        desc = next(x for x in body.split("\r\n") if x.startswith("DESCRIPTION:"))
        assert desc.startswith("DESCRIPTION:" + ESCAPED_EXAMPLE + "\\nBring a hat")
    single = unfold(session_ics(s, now=NOW))
    assert ("DESCRIPTION:" + ESCAPED_EXAMPLE + "\\n") in single


def test_example_line_is_german_in_the_single_file_under_english(settings):
    from django.utils import translation
    s = make_session(is_example=True)
    with translation.override("en"):
        single = unfold(session_ics(s, now=NOW))
    assert "DESCRIPTION:" + ESCAPED_EXAMPLE in single


def test_no_signup_data_in_the_feed(client):
    s = make_session()
    signup = make_signup(s, name="Secret Sam", email="sam@private.example")
    body = get_feed(client).content.decode()
    assert "Secret Sam" not in body and "sam@private.example" not in body
    assert signup.token not in body


def test_lines_are_short_and_crlf(client):
    make_session(title="ä" * 150, description="x" * 300, place="ö" * 100)
    text = get_feed(client).content.decode()
    assert text.endswith("\r\n")
    assert "\n" not in text.replace("\r\n", "") and "\r" not in text.replace("\r\n", "")
    for line in text.split("\r\n"):
        assert len(line.encode("utf-8")) <= 75


def test_single_session_file_is_byte_identical_for_a_normal_session():
    s = make_session(title="Kaffee, Kuchen", place="Hall; East", fee_text="CHF 5",
                     description="One\nTwo",
                     starts_at=datetime(2026, 12, 20, 13, 0, tzinfo=dt_tz.utc),
                     ends_at=datetime(2026, 12, 20, 15, 0, tzinfo=dt_tz.utc))
    link = f"http://localhost:8000/s/{s.public_id}/"
    expected = "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//reservation//sign-ups//EN", "METHOD:PUBLISH",
        "BEGIN:VEVENT", f"UID:{s.public_id}@localhost", "DTSTAMP:20261201T083015Z",
        "DTSTART:20261220T130000Z", "DTEND:20261220T150000Z", "SUMMARY:Kaffee\\, Kuchen",
        "LOCATION:Hall\\; East", f"DESCRIPTION:CHF 5\\nOne\\nTwo\\n{link}", f"URL:{link}",
        "STATUS:CONFIRMED", "END:VEVENT", "END:VCALENDAR", ""])
    assert unfold(session_ics(s, now=NOW)) == unfold(expected)


def test_feed_events_equal_single_files(client):
    s = make_session(fee_text="CHF 5")
    single = unfold(session_ics(s, now=NOW))
    feed = unfold(club_ics([s], "Club", now=NOW))
    event = single[single.index("BEGIN:VEVENT"):single.index("END:VCALENDAR")]
    assert event in feed


def test_head_and_post(client):
    assert client.head(reverse("club_calendar")).status_code == 200
    assert client.post(reverse("club_calendar")).status_code == 405


def test_cap_keeps_the_latest_500_by_start(client):
    base = timezone.now() + timedelta(days=1)
    for i in range(502):
        make_session(title=f"S{i}", starts_at=base + timedelta(hours=i))
    from signups.models import Session
    Session.objects.filter(title__in=["S0", "S1"]).update(title="gone")
    body = get_feed(client).content.decode()
    assert body.count("BEGIN:VEVENT") == 500
    assert "SUMMARY:gone" not in body
    assert "SUMMARY:S2\r\n" in body and "SUMMARY:S501\r\n" in body


def test_query_count_is_constant(client):
    def count():
        with CaptureQueriesContext(connection) as q:
            assert get_feed(client).status_code == 200
        return len(q)

    for i in range(3):
        make_session(title=f"A{i}")
    count()  # the first request fills the appearance cache
    few = count()
    for i in range(27):
        make_session(title=f"B{i}")
    assert count() == few


def test_links_https(settings):
    settings.SITE_URL = "https://club.example"
    links = club_calendar_links()
    assert links.feed == "https://club.example/calendar.ics"
    assert links.webcal == "webcal://club.example/calendar.ics"
    assert links.google == ("https://calendar.google.com/calendar/r?cid="
                            "webcal%3A%2F%2Fclub.example%2Fcalendar.ics")
    with pytest.raises(Exception):
        links.feed = "x"


def test_links_http(settings):
    settings.SITE_URL = "http://localhost:8000"
    links = club_calendar_links()
    assert links.feed == "http://localhost:8000/calendar.ics"
    assert links.webcal == "webcal://localhost:8000/calendar.ics"
    assert links.google.endswith("=webcal%3A%2F%2Flocalhost%3A8000%2Fcalendar.ics")


def test_middleware_removes_only_the_accept_language_token():
    from django.http import HttpResponse
    from signups.middleware import DropVaryWhenAsked

    def run(vary):
        response = HttpResponse()
        response["Vary"] = vary
        response.drop_vary = True
        return DropVaryWhenAsked(lambda request: response)(None)

    assert run("Accept-Language, Cookie")["Vary"] == "Cookie"
    assert run("cookie, accept-language")["Vary"] == "cookie"
    assert not run("Accept-Language").has_header("Vary")


def test_home_page_still_varies_on_language(client):
    assert "Accept-Language" in client.get("/")["Vary"]
