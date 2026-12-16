import re
from datetime import timedelta
from pathlib import Path

from django.urls import reverse
from django.utils import timezone

import pytest

from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parent.parent
SHARE_JS = ROOT / "signups/static/signups/share.js"
SITE_CSS = ROOT / "signups/static/signups/site.css"


def page(client, session):
    return client.get(reverse("session_detail", args=[session.public_id])).content.decode()


def test_open_session_has_hidden_share_button_with_exact_url(client, settings):
    settings.SITE_URL = "https://club.example"
    s = make_session()
    html = page(client, s)
    url = f"https://club.example/s/{s.public_id}/"
    assert reverse("session_detail", args=[s.public_id]) == f"/s/{s.public_id}/"
    assert "data-share" in html
    button = re.search(r"<button[^>]*data-share[^>]*>", html, re.S).group(0)
    assert re.search(r"\bhidden\b", button)
    assert f'data-url="{url}"' in button
    assert 'class="cal-link"' in button
    assert 'data-title="Play afternoon"' in button
    assert 'role="status"' in html
    # sits in the calendar paragraph, after the calendar link
    para = re.search(r'<p class="add-to-calendar">.*?</p>', html, re.S).group(0)
    assert para.index("data-share") > para.index("cal-link")


def test_share_line_is_the_meta_description(client):
    s = make_session(place="Community hall")
    html = page(client, s)
    button = re.search(r"<button[^>]*data-share[^>]*>", html, re.S).group(0)
    assert "Community hall" in re.search(r'data-text="([^"]*)"', button).group(1)


def test_no_share_button_when_full_closed_or_cancelled(client):
    full = make_session(max_people=1)
    make_signup(full, adults=1, children=0)
    closed = make_session(
        starts_at=timezone.now() - timedelta(hours=3), ends_at=timezone.now() - timedelta(hours=1)
    )
    cancelled = make_session(cancelled_at=timezone.now())
    for s in (full, closed, cancelled):
        html = page(client, s)
        assert "data-share" not in html
        assert "share.js" not in html


def test_script_only_when_open(client):
    assert "signups/share.js" in page(client, make_session())


def test_share_js_budget_and_apis():
    js = SHARE_JS.read_text(encoding="utf-8")
    assert SHARE_JS.stat().st_size < 2_000
    assert "navigator.share" in js and "navigator.clipboard" in js
    assert "AbortError" in js


def test_css_hides_hidden_elements():
    css = re.sub(r"\s+", "", SITE_CSS.read_text(encoding="utf-8"))
    assert re.search(r"\[hidden\]\{[^}]*display:none", css)
    assert "button.cal-link" in css


def test_page_loads_nothing_from_other_servers(client, settings):
    settings.SITE_URL = "https://club.example"
    html = page(client, make_session())
    urls = re.findall(r"https?://[^\s\"'<>]+", html)
    assert urls
    # The "Open map" link leads to Google Maps; the page itself loads nothing from there.
    # Only that link is let through: a picture or script from Google would still fail.
    maps = set(re.findall(r'<a class="map-link" href="(https://www\.google\.com/maps/search/[^"]+)"', html))
    assert maps
    urls = [u for u in urls if u not in maps]
    assert [u for u in urls if not u.startswith("https://club.example")] == []
