import re
from datetime import datetime, timedelta, timezone as dt_tz
from zoneinfo import ZoneInfo

import pytest
from django.urls import reverse
from django.utils import timezone

from signups.calendar import session_ics
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db

NOW = datetime(2026, 12, 1, 8, 30, 15, tzinfo=dt_tz.utc)


def zurich(*args):
    return datetime(*args, tzinfo=ZoneInfo("Europe/Zurich"))


def unfold(text):
    return text.replace("\r\n ", "")


def test_required_lines_and_utc_times():
    s = make_session(starts_at=zurich(2026, 12, 20, 14, 0), ends_at=zurich(2026, 12, 20, 16, 0),
                     fee_text="CHF 5")
    ics = session_ics(s, now=NOW)
    lines = unfold(ics).split("\r\n")
    for line in ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//reservation//sign-ups//EN",
                 "METHOD:PUBLISH", "BEGIN:VEVENT", "DTSTAMP:20261201T083015Z",
                 "DTSTART:20261220T130000Z", "DTEND:20261220T150000Z",
                 "SUMMARY:Play afternoon", "LOCATION:Community hall",
                 "STATUS:CONFIRMED", "END:VEVENT", "END:VCALENDAR"]:
        assert line in lines
    assert f"UID:{s.public_id}@localhost" in lines
    assert f"URL:http://localhost:8000/s/{s.public_id}/" in lines
    desc = next(x for x in lines if x.startswith("DESCRIPTION:"))
    assert desc.startswith("DESCRIPTION:CHF 5\\n") and desc.endswith(f"/s/{s.public_id}/")


def test_escaping():
    s = make_session(title="Kaffee, Kuchen; Spiele\\Basteln", description="Line one\nLine two")
    ics = unfold(session_ics(s, now=NOW))
    assert "SUMMARY:Kaffee\\, Kuchen\\; Spiele\\\\Basteln\r\n" in ics
    assert "DESCRIPTION:Line one\\nLine two\\nhttp://localhost:8000/s/" in ics


def test_folding_and_crlf():
    s = make_session(title="ä" * 120)
    ics = session_ics(s, now=NOW)
    assert ics.endswith("\r\n")
    assert "\n" not in ics.replace("\r\n", "")
    assert "\r" not in ics.replace("\r\n", "")
    for line in ics.split("\r\n"):
        raw = line.encode("utf-8")
        assert len(raw) <= 75
        raw.decode("utf-8")
    assert "SUMMARY:" + "ä" * 120 in unfold(ics)


def test_cancelled_status():
    s = make_session(cancelled_at=timezone.now())
    assert "STATUS:CANCELLED\r\n" in session_ics(s, now=NOW)


def test_view_headers_and_404(client):
    s = make_session()
    r = client.get(reverse("session_calendar", args=[s.public_id]))
    assert r.status_code == 200
    assert r["Content-Type"] == "text/calendar; charset=utf-8"
    assert r["Content-Disposition"] == f'attachment; filename="{s.public_id}.ics"'
    assert r.content.decode().startswith("BEGIN:VCALENDAR\r\n")
    assert client.get(reverse("session_calendar", args=["nope"])).status_code == 404


def test_links_on_pages(client):
    s = make_session()
    url = reverse("session_calendar", args=[s.public_id])
    assert url in client.get(reverse("session_detail", args=[s.public_id])).content.decode()
    su = make_signup(s)
    assert url in client.get(reverse("confirm", args=[su.token])).content.decode()
    assert url in client.get(reverse("manage", args=[su.token])).content.decode()


def test_links_absent_when_cancelled_or_not_ok(client):
    s = make_session(cancelled_at=timezone.now())
    url = reverse("session_calendar", args=[s.public_id])
    su = make_signup(s)
    assert url not in client.get(reverse("session_detail", args=[s.public_id])).content.decode()
    assert url not in client.get(reverse("manage", args=[su.token])).content.decode()
    # confirm page that is not ok (session cancelled -> not confirmed)
    pending = make_signup(s, status="pending", confirmed_at=None)
    r = client.get(reverse("confirm", args=[pending.token]))
    assert url not in r.content.decode()


def calendar_links(html, url):
    return re.findall(r'<a [^>]*href="%s"[^>]*>' % re.escape(url), html)


def test_calendar_links_open_the_file_directly(client):
    """No download attribute: on iPhones it sends the file to Files instead of
    the calendar."""
    s = make_session()
    url = reverse("session_calendar", args=[s.public_id])
    su = make_signup(s)
    pages = [
        client.get(reverse("session_detail", args=[s.public_id])).content.decode(),
        client.get(reverse("confirm", args=[su.token])).content.decode(),
        client.get(reverse("manage", args=[su.token])).content.decode(),
    ]
    for html in pages:
        links = calendar_links(html, url)
        assert len(links) == 1
        assert "download" not in links[0]


def test_session_page_shows_calendar_as_a_link_after_the_facts(client):
    s = make_session(max_people=20, description="Bring slippers.")
    url = reverse("session_calendar", args=[s.public_id])
    html = client.get(reverse("session_detail", args=[s.public_id])).content.decode()
    (link,) = calendar_links(html, url)
    assert 'class="cal-link"' in link and "button" not in link
    facts_end = html.index("</dl>")
    assert facts_end < html.index(link) < html.index("Bring slippers.")
    assert html.index(link) < html.index('id="signup-heading"')
    su = make_signup(s)
    # The confirm page leads with the calendar (Ruling 611); the manage page's stays secondary.
    page = client.get(reverse("confirm", args=[su.token])).content.decode()
    (link,) = calendar_links(page, url)
    assert 'class="button"' in link
    page = client.get(reverse("manage", args=[su.token])).content.decode()
    (link,) = calendar_links(page, url)
    assert 'class="button secondary"' in link


def test_no_calendar_link_after_deregistering(client):
    s = make_session()
    url = reverse("session_calendar", args=[s.public_id])
    su = make_signup(s, status="cancelled")
    assert url not in client.get(reverse("manage", args=[su.token])).content.decode()


def test_long_ascii_title_folds_at_75_octets():
    s = make_session(title="A" * 200)
    ics = session_ics(s, now=NOW)
    physical = ics.split("\r\n")[:-1]
    assert all(len(line.encode()) <= 75 for line in physical)
    start = next(i for i, line in enumerate(physical) if line.startswith("SUMMARY:"))
    assert physical[start + 1].startswith(" ")
    assert unfold(ics).count("A" * 200) == 1


def test_location_escapes_separators_and_newline():
    s = make_session(place="Hall; north, door \\ 2\nsecond floor")
    ics = unfold(session_ics(s, now=NOW))
    assert "LOCATION:Hall\\; north\\, door \\\\ 2\\nsecond floor\r\n" in ics


def test_dtstamp_is_utc_basic_format():
    ics = session_ics(make_session(), now=NOW)
    assert "DTSTAMP:20261201T083015Z\r\n" in ics
    assert re.search(r"^DTSTAMP:\d{8}T\d{6}Z\r$", ics, re.M)
