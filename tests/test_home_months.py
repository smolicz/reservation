"""Month headings on the home page, the subscribe card and the organiser's feed line."""
import re
import zoneinfo
from datetime import datetime
from pathlib import Path

import pytest
from django.core.cache import cache
from django.utils import timezone

from signups.links import club_calendar_links
from tests.factories import make_session

pytestmark = pytest.mark.django_db
ZURICH = zoneinfo.ZoneInfo("Europe/Zurich")
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"
LIST = '<ul class="session-list" role="list">'


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()


def future(year_offset, month, day=10, hour=18, minute=0):
    year = timezone.now().year + year_offset
    return datetime(year, month, day, hour, minute, tzinfo=ZURICH)


def home(client, **extra):
    response = client.get("/", **extra)
    assert response.status_code == 200
    return response.content.decode()


def test_one_month_has_no_heading(client):
    make_session(title="A", starts_at=future(2, 3, 5))
    make_session(title="B", starts_at=future(2, 3, 20))
    html = home(client)
    assert 'class="month"' not in html
    assert html.count(LIST) == 1


def test_two_months_get_headings_and_one_list_each(client):
    make_session(title="Jan one", starts_at=future(2, 1, 5))
    make_session(title="Mar one", starts_at=future(2, 3, 5))
    make_session(title="Mar two", starts_at=future(2, 3, 6))
    html = home(client)
    assert html.count('<h2 class="month">') == 2
    assert html.count(LIST) == 2
    year = timezone.now().year + 2
    assert f'<h2 class="month">Januar {year}</h2>' in html
    assert f'<h2 class="month">März {year}</h2>' in html
    jan, mar = html.index("Januar"), html.index("März")
    assert jan < html.index("Jan one") < mar < html.index("Mar one") < html.index("Mar two")


def test_english_month_names(client, settings):
    settings.LANGUAGE_CODE = "en"
    make_session(title="Jan one", starts_at=future(2, 1, 5))
    make_session(title="Mar one", starts_at=future(2, 3, 5))
    html = home(client, HTTP_ACCEPT_LANGUAGE="en")
    year = timezone.now().year + 2
    assert f'<h2 class="month">January {year}</h2>' in html
    assert f'<h2 class="month">March {year}</h2>' in html


def test_grouping_uses_local_time(client):
    # 00:30 in Zurich on 1 February is still 31 January in UTC.
    start = future(2, 2, 1, 0, 30)
    assert start.astimezone(zoneinfo.ZoneInfo("UTC")).month == 1
    make_session(title="Late January", starts_at=future(2, 1, 20))
    make_session(title="Midnight session", starts_at=start)
    html = home(client)
    year = timezone.now().year + 2
    jan_heading = f'<h2 class="month">Januar {year}</h2>'
    feb_heading = f'<h2 class="month">Februar {year}</h2>'
    assert html.count('<h2 class="month">') == 2
    assert html.index(jan_heading) < html.index("Late January") < html.index(feb_heading)
    assert html.index(feb_heading) < html.index("Midnight session")


def test_the_card_has_both_links(client):
    make_session()
    html = home(client, **EN)
    links = club_calendar_links()
    assert 'aria-labelledby="subscribe-heading"' in html
    assert ">Always up to date</h2>" in html
    assert "Subscribe to the club calendar: new sessions and changes appear in your calendar by themselves." in html
    assert re.search(rf'<a class="cal-link" href="{re.escape(links.webcal)}">.*?Subscribe in your calendar app', html, re.S)
    assert links.webcal.startswith("webcal://") and links.webcal.endswith("/calendar.ics")
    assert "Add to Google Calendar" in html
    assert links.google.replace("&", "&amp;") in html
    assert 'target="_blank"' not in html.split("subscribe-heading")[1].split("</section>")[0]


def test_the_empty_home_page_still_has_the_card(client):
    html = home(client, **EN)
    assert "There are no upcoming sessions at the moment." in html
    assert club_calendar_links().webcal in html


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_the_card_is_absent_in_the_theme_preview(admin_client, mode):
    make_session()
    response = admin_client.get(
        "/admin/theming/appearance/preview/", {"page": "home", "mode": mode}, **EN
    )
    html = response.content.decode()
    assert ">Upcoming sessions</h1>" in html  # the home page did render (its h1 marked, round 65)
    assert "subscribe-heading" not in html
    assert "webcal://" not in html


def test_the_card_is_hidden_in_print():
    css = CSS.read_text()
    printed = re.search(r"@media print \{(.*?)\n\}", css, re.S).group(1)
    # .subscribe itself, not .subscribe-links, in a rule that hides it
    assert re.search(r"(?:^|[\s,])\.subscribe(?=\s*[,{])[^{]*\{[^}]*display: none", printed)


def test_css_budget_for_this_round():
    assert len(CSS.read_bytes()) <= 20200  # round 24 added the categories, round 26 the mail hint, round 24's review 500, round 26's review; 400 for the wrapping labels (Ruling 440), the contact (round 32) and the category dots (round 35); 400 for the notice (Ruling 514); 400 for the more sessions (Ruling 551), shared with printing always light (Ruling 545b)


def test_the_organiser_panel_shows_the_feed_address(admin_client):
    make_session()
    html = admin_client.get("/admin/", **EN).content.decode()
    assert ("Families subscribe to the club calendar on the home page. "
            "For \u201csubscribe by URL\u201d in a calendar app, use this address:") in html
    assert f"<code>{club_calendar_links().feed}</code>" in html


def test_the_organiser_line_shows_without_sessions(admin_client):
    # Without sessions the panel (and its line) is still shown.
    html = admin_client.get("/admin/", **EN).content.decode()
    assert club_calendar_links().feed in html
