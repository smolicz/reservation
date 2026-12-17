"""Round 33: a calendar for one category (Rulings 380-387)."""
import hashlib
import re
from datetime import timedelta
from html import unescape
from urllib.parse import quote

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from signups.links import club_calendar_links
from signups.models import Category
from tests.factories import make_session

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
FEED = "http://localhost:8000/calendar.ics"


@pytest.fixture(autouse=True)
def _clear_cache(settings):
    settings.SITE_URL = "http://localhost:8000"
    settings.CLUB_NAME = "Rasselbande"
    cache.clear()


def unfold(text):
    return text.replace("\r\n ", "")


def feed(client, query=""):
    return client.get(reverse("club_calendar") + query)


@pytest.fixture
def toddlers():
    return Category.objects.create(name="Toddlers", order=1)


@pytest.fixture
def school():
    return Category.objects.create(name="School children", order=2)


def in_category(category, **values):
    session = make_session(**values)
    session.categories.add(category)
    return session


# --- the feed (Rulings 380-383, 385) ---------------------------------------------------

def test_only_the_categorys_sessions(client, toddlers, school):
    mine = in_category(toddlers, title="Toddler gym")
    other = in_category(school, title="School trip")
    both = in_category(toddlers, title="Family day")
    both.categories.add(school)
    plain = make_session(title="No category")
    body = unfold(feed(client, f"?category={toddlers.slug}").content.decode())
    assert body.count("BEGIN:VEVENT") == 2
    assert f"UID:{mine.public_id}@" in body and f"UID:{both.public_id}@" in body
    assert other.public_id not in body and plain.public_id not in body


def test_the_same_window_and_cancelled_sessions_as_the_club_feed(client, toddlers):
    now = timezone.now()
    old = in_category(toddlers, title="Too old", starts_at=now - timedelta(days=61, hours=2))
    edge = in_category(toddlers, title="Edge", starts_at=now - timedelta(days=59, hours=2))
    off = in_category(toddlers, title="Called off", cancelled_at=now)
    body = unfold(feed(client, f"?category={toddlers.slug}").content.decode())
    assert old.public_id not in body
    assert f"UID:{edge.public_id}@" in body
    assert f"UID:{off.public_id}@" in body and "STATUS:CANCELLED\r\n" in body


def test_the_calendar_is_named_after_the_club_and_the_category(client):
    category = Category.objects.create(name="Kinder, gross; klein")
    in_category(category)
    body = unfold(feed(client, f"?category={category.slug}").content.decode())
    assert "X-WR-CALNAME:Rasselbande – Kinder\\, gross\\; klein\r\n" in body
    assert "X-WR-CALNAME:Rasselbande\r\n" in unfold(feed(client).content.decode())


def test_a_renamed_category_keeps_its_address_and_takes_its_new_name(client, toddlers):
    in_category(toddlers)
    slug = toddlers.slug
    toddlers.name = "Little ones"
    toddlers.save()
    toddlers.refresh_from_db()
    assert toddlers.slug == slug
    assert "X-WR-CALNAME:Rasselbande – Little ones\r\n" in feed(client, f"?category={slug}").content.decode()


def test_a_category_without_sessions_gives_an_empty_calendar(client, toddlers):
    make_session()
    response = feed(client, f"?category={toddlers.slug}")
    assert response.status_code == 200
    body = response.content.decode()
    assert body.startswith("BEGIN:VCALENDAR\r\n") and body.endswith("END:VCALENDAR\r\n")
    assert "BEGIN:VEVENT" not in body


@pytest.mark.parametrize("slug", ["nobody", "../etc", "Toddlers", "a" * 60, "tod%20dlers"])
def test_an_unknown_category_is_not_found(client, toddlers, slug):
    assert feed(client, f"?category={slug}").status_code == 404


def without_stamps(response):
    """The two requests may fall either side of a second: DTSTAMP is the time of the request."""
    return re.sub(rb"DTSTAMP:[0-9TZ]+\r\n", b"", response.content)


def test_an_empty_category_parameter_is_the_club_feed(client, toddlers):
    make_session()
    assert without_stamps(feed(client, "?category=")) == without_stamps(feed(client))


def test_headers_as_the_club_feed(client, toddlers):
    response = client.get(reverse("club_calendar") + f"?category={toddlers.slug}", HTTP_ACCEPT_LANGUAGE="en")
    assert response["Content-Type"] == "text/calendar; charset=utf-8"
    assert response["Content-Disposition"] == 'inline; filename="calendar.ics"'
    assert response["Cache-Control"] == "public, max-age=900"
    assert not response.has_header("Vary")


# --- the links (Ruling 384) ----------------------------------------------------------

def test_the_categorys_links(toddlers):
    links = club_calendar_links(toddlers)
    assert links.feed == f"{FEED}?category={toddlers.slug}"
    assert links.webcal == f"webcal://localhost:8000/calendar.ics?category={toddlers.slug}"
    cid = quote(f"webcal://localhost:8000/calendar.ics?category={toddlers.slug}", safe="")
    assert links.google == "https://calendar.google.com/calendar/r?cid=" + cid
    assert "%3Fcategory%3D" in links.google
    assert club_calendar_links() == club_calendar_links(None)
    assert club_calendar_links().feed == FEED


# --- the card (Ruling 384) -----------------------------------------------------------

def card(client, query=""):
    html = client.get("/" + query, **EN).content.decode()
    return re.search(r'<section class="card subscribe".*?</section>', html, re.S).group(0)


def hrefs(html):
    return [unescape(href) for href in re.findall(r'href="([^"]*)"', html)]


def two_in_use(toddlers, school):
    in_category(toddlers, title="Toddler gym")
    in_category(school, title="School trip")


def test_without_a_chosen_category_the_card_is_as_before(client, toddlers, school):
    two_in_use(toddlers, school)
    for query in ("", "?category=no-such-thing"):
        assert hashlib.sha256(card(client, query).encode()).hexdigest()[:16] == "142aaf11665cc611"


def test_with_a_chosen_category_the_card_offers_its_calendar(client, toddlers, school):
    two_in_use(toddlers, school)
    html = card(client, f"?category={toddlers.slug}")
    text = unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<svg.*?</svg>", "", html, flags=re.S)))
    assert "Subscribe to the «Toddlers» sessions: new ones and changes appear in your calendar by themselves." in text
    ours, club = club_calendar_links(toddlers), club_calendar_links()
    assert hrefs(html) == [ours.webcal, ours.google, club.webcal, club.google]
    assert '<p class="hint">Or all sessions:' in html
    assert ">In your calendar app</a>" in html and ">Google Calendar</a>" in html
    assert '<span aria-hidden="true">·</span>' in html
    # The dot keeps the link after it, so it never ends a line (Ruling 2930).
    assert f'</a> <span aria-hidden="true">·</span>&nbsp;<a href="{club.google}">' in html


def test_a_chosen_category_without_sessions_offers_its_calendar_too(client, toddlers, school):
    two_in_use(toddlers, school)
    empty = Category.objects.create(name="Parents")
    html = card(client, f"?category={empty.slug}")
    assert "«Parents»" in unescape(html)
    assert hrefs(html)[0] == club_calendar_links(empty).webcal


def test_the_name_is_escaped(client, toddlers):
    odd = Category.objects.create(name="<b>Tots</b> & co")
    in_category(odd)
    in_category(toddlers)
    html = card(client, f"?category={odd.slug}")
    assert "&lt;b&gt;Tots&lt;/b&gt; &amp; co" in html and "<b>" not in html
