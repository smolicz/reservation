"""Round 63: dates on one card (Rulings 1901-1914, 1921-1934; built 1950a…)."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups import dates, views
from signups.models import Category
from tests.factories import make_picture, make_session, make_signup
from tests.test_appearance_admin import set_appearance

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ZURICH = ZoneInfo("Europe/Zurich")


@pytest.fixture(autouse=True)
def zurich(settings):
    settings.TIME_ZONE = "Europe/Zurich"


def at(month, day, hour=15, minute=0, year=2030):
    return datetime(year, month, day, hour, minute, tzinfo=ZURICH)


def weekly(count, first=(3, 7), hour=15, length=2, **values):
    """``count`` sessions a week apart from 2030-03-07 (a Thursday), all of one kind."""
    start = at(*first, hour=hour)
    return [
        make_session(**{"title": "Forest afternoon", "place": "Forest hut", **values,
                        "starts_at": start + timedelta(weeks=n),
                        "ends_at": start + timedelta(weeks=n, hours=length)})
        for n in range(count)
    ]


@pytest.fixture
def in_2030(monkeypatch):
    """It is March 2030, the year of the sessions above: their chips name no year (Ruling 2926)."""
    monkeypatch.setattr(timezone, "now", lambda: datetime(2030, 3, 1, 8, 0, tzinfo=ZURICH))


def rows(now=None):
    return views.upcoming_sessions(now or timezone.now())


def titles(found):
    return [row[0].title for row in found]


def pks(found):
    return [row[0].pk for row in found]


# --- the key (Rulings 1901, 1925) -----------------------------------------------------------

def key_of(session):
    (row,) = [row for row in rows() if row[0].pk == session.pk]
    return dates.kind_key(row[0])


def test_title_and_place_are_trimmed_and_compared_without_case():
    one = make_session(title="Forest afternoon", place="Forest hut", starts_at=at(3, 7))
    two = make_session(title="  FOREST Afternoon ", place="forest HUT  ", starts_at=at(3, 14))
    other = make_session(title="Forest afternoons", place="Forest hut", starts_at=at(3, 21))
    assert key_of(one) == key_of(two) != key_of(other)


def test_the_fee_is_trimmed():
    one = make_session(fee_text="CHF 5", starts_at=at(3, 7))
    two = make_session(fee_text=" CHF 5  ", starts_at=at(3, 14))
    free = make_session(starts_at=at(3, 21))
    other = make_session(fee_text="CHF 6", starts_at=at(3, 28))
    assert key_of(one) == key_of(two)
    assert key_of(one) != key_of(free) and key_of(one) != key_of(other)


def test_local_times_hold_across_the_change_to_summer_time():
    # Summer time starts on 31 March 2030: 09:00 is 08:00 UTC before, 07:00 UTC after.
    before = make_session(starts_at=at(3, 28, 9), ends_at=at(3, 28, 11))
    after = make_session(starts_at=at(4, 4, 9), ends_at=at(4, 4, 11))
    assert before.starts_at.astimezone(ZoneInfo("UTC")).hour != after.starts_at.astimezone(ZoneInfo("UTC")).hour
    assert key_of(before) == key_of(after)


def test_another_start_or_end_is_another_kind():
    plain = make_session(starts_at=at(3, 7, 15), ends_at=at(3, 7, 17))
    later = make_session(starts_at=at(3, 14, 16), ends_at=at(3, 14, 18))
    longer = make_session(starts_at=at(3, 21, 15), ends_at=at(3, 21, 18))
    assert len({key_of(plain), key_of(later), key_of(longer)}) == 3


def test_the_same_set_of_categories():
    music, crafts = Category.objects.create(name="Music"), Category.objects.create(name="Crafts")
    one, two, three, four = (make_session(starts_at=at(3, 7 + 7 * n)) for n in range(4))
    one.categories.set([music, crafts])
    two.categories.set([crafts, music])
    three.categories.set([music])
    assert key_of(one) == key_of(two)
    assert len({key_of(one), key_of(three), key_of(four)}) == 3


def test_the_limit_the_picture_and_the_description_may_differ():
    one = make_session(starts_at=at(3, 7), max_people=10, description="Bring boots.")
    two = make_session(starts_at=at(3, 14), max_people=None)
    make_picture(two)
    assert key_of(one) == key_of(two)


def test_the_key_asks_the_database_nothing(django_assert_num_queries):
    weekly(3)
    found = rows()
    with django_assert_num_queries(0):
        assert len({dates.kind_key(session) for session, _left in found}) == 1


# --- gather (Rulings 1901, 1902, 1909) ------------------------------------------------------

def test_three_dates_share_one_card():
    sessions = weekly(3)
    kept = dates.gather(rows())
    assert pks(kept) == [sessions[0].pk]
    first = kept[0][0]
    assert [session.pk for session, _left in first.more_dates] == [s.pk for s in sessions[1:]]
    assert all(isinstance(row, tuple) and len(row) == 2 for row in first.more_dates)


def test_two_dates_stay_two_cards():
    sessions = weekly(2)
    kept = dates.gather(rows())
    assert pks(kept) == [s.pk for s in sessions]
    assert not any(hasattr(session, "more_dates") for session, _left in kept)


def test_the_threshold_can_be_given():
    weekly(2)
    assert len(dates.gather(rows(), least=2)) == 1


def test_the_order_of_the_cards_and_of_the_dates():
    forest = weekly(4)  # 7, 14, 21, 28 March
    singing = [make_session(title="Singing", starts_at=at(3, day, 10), ends_at=at(3, day, 11))
               for day in (8, 15, 22)]
    alone = make_session(title="Lantern evening", starts_at=at(3, 10, 18), ends_at=at(3, 10, 20))
    kept = dates.gather(rows())
    assert pks(kept) == [forest[0].pk, singing[0].pk, alone.pk]
    assert [s.pk for s, _left in kept[0][0].more_dates] == [s.pk for s in forest[1:]]
    assert [s.pk for s, _left in kept[1][0].more_dates] == [s.pk for s in singing[1:]]
    assert not hasattr(kept[2][0], "more_dates")


def test_places_left_stay_with_their_date():
    sessions = weekly(3, max_people=4)
    make_signup(sessions[2], adults=2, children=2)
    (card,) = dates.gather(rows())
    assert card[1] == 4 and [left for _s, left in card[0].more_dates] == [4, 0]


def test_nothing_is_asked_of_the_database(django_assert_num_queries):
    weekly(5)
    weekly(3, hour=10, title="Singing")
    found = rows()
    with django_assert_num_queries(0):
        assert len(dates.gather(found)) == 2


# --- the home page (Rulings 1902, 1904, 1909) -----------------------------------------------

def home_context(client, query=""):
    response = client.get("/" + query, **EN)
    assert response.status_code == 200
    return response.context


def test_the_home_page_lists_one_card_for_a_kind(client):
    sessions = weekly(4)
    other = make_session(title="Singing", starts_at=at(3, 9))
    context = home_context(client)
    assert pks(context["sessions"]) == [sessions[0].pk, other.pk]
    assert len(context["sessions"][0][0].more_dates) == 3
    assert context["any_more_dates"] is True


def test_without_a_kind_the_flag_is_off(client):
    weekly(2)
    context = home_context(client)
    assert len(context["sessions"]) == 2 and context["any_more_dates"] is False


def test_a_spotlight_first_leaves_the_list_and_the_rest_count(client):
    sessions = weekly(4, spotlight=False)
    sessions[0].spotlight = True
    sessions[0].save()
    context = home_context(client)
    assert context["spotlight"][0].pk == sessions[0].pk
    assert pks(context["sessions"]) == [sessions[1].pk]
    assert [s.pk for s, _left in context["sessions"][0][0].more_dates] == [s.pk for s in sessions[2:]]


def test_a_spotlight_first_of_three_leaves_two_cards(client):
    sessions = weekly(3)
    sessions[0].spotlight = True
    sessions[0].save()
    context = home_context(client)
    assert pks(context["sessions"]) == [s.pk for s in sessions[1:]]
    assert context["any_more_dates"] is False


def test_a_spotlight_not_first_stays_in_the_list_as_a_date(client):
    first = make_session(title="Singing", starts_at=at(3, 6))
    sessions = weekly(3)
    sessions[1].spotlight = True
    sessions[1].save()
    context = home_context(client)
    assert context["spotlight"][0].pk == sessions[1].pk
    assert pks(context["sessions"]) == [first.pk, sessions[0].pk]
    assert [s.pk for s, _left in context["sessions"][1][0].more_dates] == [s.pk for s in sessions[1:]]


def test_a_chosen_category_filters_first(client):
    music, crafts = Category.objects.create(name="Music"), Category.objects.create(name="Crafts")
    sessions = weekly(3)
    for session in sessions:
        session.categories.set([music])
    make_session(title="Crafts", starts_at=at(3, 8)).categories.set([crafts])
    context = home_context(client, "?category=music")
    assert pks(context["sessions"]) == [sessions[0].pk]
    assert len(context["sessions"][0][0].more_dates) == 2
    context = home_context(client, "?category=crafts")
    assert titles(context["sessions"]) == ["Crafts"] and context["any_more_dates"] is False


def test_the_overview_still_counts_every_date(client):
    weekly(4)
    set_appearance(month_overview=True)
    overview = home_context(client)["overview"]
    anchors = [day.anchor for month in overview.months for week in month.weeks for day in week if day.anchor]
    assert len(anchors) == 4


def home_queries(client):
    client.get("/", **EN)  # the appearance is read once per process
    with CaptureQueriesContext(connection) as queries:
        assert client.get("/", **EN).status_code == 200
    return len(queries.captured_queries)


def test_the_home_page_asks_no_more_with_kinds(client):
    music = Category.objects.create(name="Music")
    sessions = [make_session(title=f"Session {n}", starts_at=at(3, 7) + timedelta(days=n), max_people=8)
                for n in range(12)]
    for session in sessions:
        session.categories.set([music])
    without = home_queries(client)
    for session in sessions:
        session.title = "Forest afternoon"
        session.starts_at = session.starts_at.replace(day=1) + timedelta(weeks=sessions.index(session))
        session.ends_at = session.starts_at + timedelta(hours=2)
        session.save()
    context = home_context(client)
    assert len(context["sessions"]) == 1 and len(context["sessions"][0][0].more_dates) == 11
    assert home_queries(client) == without


# --- the session page: «Other dates» (Ruling 1905) -------------------------------------------

def test_other_dates_are_the_kinds_other_upcoming_dates():
    sessions = weekly(4)
    found, every = dates.other_dates(sessions[1], rows(), timezone.now())
    assert pks(found) == pks(every) == [sessions[0].pk, sessions[2].pk, sessions[3].pk]


def test_other_dates_need_two_others():
    sessions = weekly(2)
    assert dates.other_dates(sessions[0], rows(), timezone.now()) == ([], [])
    sessions.append(weekly(1, first=(3, 21))[0])
    assert len(dates.other_dates(sessions[0], rows(), timezone.now())[0]) == 2


def test_other_dates_leave_out_dates_under_way():
    now = timezone.now().replace(microsecond=0)
    start = timezone.localtime(now - timedelta(minutes=30))  # weeks on the wall clock (Ruling 1965i)
    same = {"title": "Forest afternoon", "place": "Forest hut"}
    under_way = make_session(**same, starts_at=start, ends_at=start + timedelta(hours=2))
    later = [make_session(**same, starts_at=start + timedelta(weeks=n), ends_at=start + timedelta(weeks=n, hours=2))
             for n in (1, 2, 3)]
    found, every = dates.other_dates(later[0], rows(now), now)
    assert pks(found) == pks(every) == [later[1].pk, later[2].pk]
    # Only one other date not under way: no «Other dates».
    later[2].delete()
    assert dates.other_dates(later[0], rows(now), now) == ([], [])


def test_no_other_dates_for_a_page_under_way_cancelled_or_over():
    now = timezone.now().replace(microsecond=0)
    start = timezone.localtime(now - timedelta(minutes=30))
    same = {"title": "Forest afternoon", "place": "Forest hut"}
    under_way = make_session(**same, starts_at=start, ends_at=start + timedelta(hours=2))
    over = make_session(**same, starts_at=start - timedelta(weeks=1), ends_at=start - timedelta(weeks=1, hours=-2))
    cancelled = make_session(**same, starts_at=start + timedelta(weeks=1), ends_at=start + timedelta(weeks=1, hours=2),
                             cancelled_at=now)
    for n in (2, 3, 4):
        make_session(**same, starts_at=start + timedelta(weeks=n), ends_at=start + timedelta(weeks=n, hours=2))
    found = rows(now)
    for page in (under_way, over, cancelled):
        assert dates.other_dates(page, found, now) == ([], [])


def test_at_most_page_dates_the_following_ones_first():
    # dates.PAGE_DATES of them: twelve until round 79, four since (Ruling 3423).
    most = dates.PAGE_DATES
    sessions = weekly(20)
    first, every = dates.other_dates(sessions[0], rows(), timezone.now())
    assert pks(first) == [s.pk for s in sessions[1:1 + most]] and pks(every) == [s.pk for s in sessions[1:]]
    at = 19 - most // 2  # fewer follow it than there is room for
    middle, every = dates.other_dates(sessions[at], rows(), timezone.now())
    # Those that follow, then the nearest before, shown in date order.
    assert pks(middle) == [s.pk for s in sessions[at - (most - most // 2):at] + sessions[at + 1:20]]
    # Every one of them, in date order (Rulings 1961, 1963).
    assert pks(every) == [s.pk for s in sessions[:at] + sessions[at + 1:]]
    last, _every = dates.other_dates(sessions[19], rows(), timezone.now())
    assert pks(last) == [s.pk for s in sessions[19 - most:19]]


def test_page_dates_others_are_not_cut():
    sessions = weekly(dates.PAGE_DATES + 1)
    found, every = dates.other_dates(sessions[dates.PAGE_DATES // 2], rows(), timezone.now())
    assert len(found) == dates.PAGE_DATES and found == every


# --- «More sessions» (Ruling 1905, amending Rulings 495 and 496) -----------------------------

def test_more_sessions_keeps_its_signature():
    own = make_session(title="Own", starts_at=at(3, 1))
    make_session(title="Next", starts_at=at(3, 2))
    assert [s.title for s in views.more_sessions(own, timezone.now(), 3, None)] == ["Next"]


def test_more_sessions_leaves_out_what_it_is_told():
    own = make_session(title="Own", starts_at=at(3, 1))
    left_out = make_session(title="Left out", starts_at=at(3, 2))
    make_session(title="Next", starts_at=at(3, 3))
    found = rows()
    chosen = views.more_sessions(own, timezone.now(), rows=found, leave_out=[left_out])
    assert [s.title for s in chosen] == ["Next"]


def test_more_sessions_shows_one_date_of_another_kind():
    own = make_session(title="Own", starts_at=at(3, 1))
    forest = weekly(3)
    make_session(title="Singing", starts_at=at(3, 30))
    chosen = views.more_sessions(own, timezone.now())
    assert [s.title for s in chosen] == ["Forest afternoon", "Singing"] and chosen[0].pk == forest[0].pk


def test_two_dates_of_another_afternoon_both_stay():
    own = make_session(title="Own", starts_at=at(3, 1))
    weekly(2)
    assert [s.title for s in views.more_sessions(own, timezone.now())] == ["Forest afternoon"] * 2


def test_the_session_page_leaves_its_own_kind_out_of_more_sessions(client):
    sessions = weekly(4)
    singing = weekly(3, hour=10, title="Singing")
    lantern = make_session(title="Lantern evening", starts_at=at(5, 1))
    response = client.get(reverse("session_detail", args=[sessions[1].public_id]), **EN)
    assert pks(response.context["other_dates"]) == [sessions[0].pk, sessions[2].pk, sessions[3].pk]
    assert [s.pk for s in response.context["more_sessions"]] == [singing[0].pk, lantern.pk]


def test_a_kind_of_two_keeps_its_other_date_in_more_sessions(client):
    sessions = weekly(2)
    response = client.get(reverse("session_detail", args=[sessions[0].public_id]), **EN)
    assert response.context["other_dates"] == []
    assert [s.pk for s in response.context["more_sessions"]] == [sessions[1].pk]


def test_a_cancelled_page_has_no_other_dates_and_shows_its_kinds_next_date(client):
    sessions = weekly(4)
    sessions[0].cancelled_at = timezone.now()
    sessions[0].save()
    response = client.get(reverse("session_detail", args=[sessions[0].public_id]), **EN)
    assert response.context["other_dates"] == []
    assert [s.pk for s in response.context["more_sessions"]] == [sessions[1].pk]


def test_the_session_page_fetches_the_list_once(client):
    music = Category.objects.create(name="Music", colour="green")
    sessions = weekly(6, max_people=10)
    for session in sessions:
        session.categories.set([music])
        make_picture(session)
    make_signup(sessions[0])
    for days in range(2, 5):
        other = make_session(title=f"Day {days}", starts_at=at(5, days), max_people=5)
        other.categories.set([music])
    url = reverse("session_detail", args=[sessions[0].public_id])
    client.get(url, **EN)  # the appearance is read once per process
    with CaptureQueriesContext(connection) as queries:
        response = client.get(url, **EN)
    assert response.status_code == 200 and len(response.context["other_dates"]) == min(5, dates.PAGE_DATES)
    assert len(queries.captured_queries) <= 8
    category_queries = [q["sql"] for q in queries.captured_queries if 'FROM "signups_category"' in q["sql"]]
    assert len(category_queries) == 2  # the page's own, once, and the list's
    session_lists = [q["sql"] for q in queries.captured_queries if "confirmed_people" in q["sql"]]
    assert len(session_lists) == 1


# --- the chips on the home page (Rulings 1902, 1903, 1907, 1912) ----------------------------

import re  # noqa: E402
from html import unescape  # noqa: E402
from pathlib import Path  # noqa: E402
from unittest import mock  # noqa: E402

from django.template import engines  # noqa: E402
from django.template.loader import render_to_string  # noqa: E402
from django.utils import translation  # noqa: E402
from django.utils.formats import date_format  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "signups/templates/signups"
DATES_CSS = ROOT / "signups/static/signups/dates.css"
SHEET = '<link rel="stylesheet" href="/static/signups/dates.css">'
BLOCK = re.compile(r'<div class="more-dates"[^>]*>.*?</ul>.*?</div>', re.S)
CHIP = re.compile(r'<a class="date-chip[^"]*"[^>]*>.*?</a>', re.S)
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')


def home(client, query=""):
    response = client.get("/" + query, **EN)
    assert response.status_code == 200
    return response.content.decode()


def url(session):
    return reverse("session_detail", args=[session.public_id])


def chips(html):
    return CHIP.findall(html)


def visible(chip):
    """What a chip shows: its text without the hidden words, white space folded."""
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", re.sub(r'<span class="vh">.*?</span>', "", chip, flags=re.S))).split())


def name(chip):
    """What a screen reader hears: all its text."""
    return " ".join(unescape(re.sub(r"<[^>]+>", "", chip)).split())


def full_date(session):
    local = timezone.localtime(session.starts_at)
    with translation.override("en"):
        return f'{date_format(local, "l")}, {date_format(local, "DATE_FORMAT")}'


def test_a_kind_is_one_card_with_its_further_dates_as_chips(client):
    sessions = weekly(4)
    html = home(client)
    assert html.count('class="card session-card"') == 1
    (block,) = BLOCK.findall(html)
    found = chips(block)
    assert [re.search(r'href="([^"]+)"', chip).group(1) for chip in found] == [url(s) for s in sessions[1:]]
    first = sessions[0].public_id
    # In the card's <li>, right after the card: links cannot nest (Ruling 1902).
    assert re.search(rf'<li>\s*<a class="card session-card" href="{url(sessions[0])}">.*?</a>'
                     rf'<div class="more-dates">\s*<p class="dates-label" id="dates-{first}">More dates</p>\s*'
                     rf'<ul class="dates" role="list" aria-labelledby="dates-{first}">', html, re.S)
    assert "session-list" not in block and "session-card" not in block
    assert re.search(r"</div>\s*</li>", html[html.index('<div class="more-dates">'):])


def test_each_label_id_is_unique(client):
    weekly(3)
    weekly(3, hour=10, title="Singing")
    html = home(client)
    labels = re.findall(r'id="(dates-[^"]+)"', html)
    assert len(labels) == 2 == len(set(labels))
    assert sorted(re.findall(r'aria-labelledby="(dates-[^"]+)"', html)) == sorted(labels)


def test_the_chips_words(client, in_2030):
    roomy, few, full, free, one = weekly(5, max_people=10)
    make_signup(few, adults=3, children=4)
    make_signup(full, adults=5, children=5)
    make_signup(one, adults=4, children=5)
    for session in (free,):
        session.max_people = None
        session.save()
    html = home(client)
    # Two chips and «All 4 dates» under the card since round 91 (Ruling 4604); the four chips' words
    # as the card's own page shows them, the same partial (Ruling 1963).
    assert [visible(chip) for chip in chips(html)] == ["Thu 14 Mar 3 left", "Thu 21 Mar Waiting list", "All 4 dates"]
    assert roomy.title in html
    html = page(client, roomy)
    found = chips(html)
    assert [visible(chip) for chip in found] == [
        "Thu 14 Mar 3 left", "Thu 21 Mar Waiting list", "Thu 28 Mar", "Thu 4 Apr 1 left"]
    assert [name(chip) for chip in found] == [
        f"Thu 14 Mar 3 left, {full_date(few)}, 3 places left",
        f"Thu 21 Mar Waiting list, {full_date(full)}, Full, waiting list open",
        f"Thu 28 Mar, {full_date(free)}",
        f"Thu 4 Apr 1 left, {full_date(one)}, 1 place left",
    ]
    assert '<span class="date-state chip-few">3 left</span>' in found[0]  # Ruling 3521
    assert '<span class="date-state chip-wait">Waiting list</span>' in found[1]
    assert "date-state" not in found[2]


def test_more_than_three_left_has_no_colour(client, in_2030):
    sessions = weekly(3, max_people=10)
    html = home(client)
    assert [visible(chip) for chip in chips(html)] == ["Thu 14 Mar 10 left", "Thu 21 Mar 10 left"]
    assert '<span class="date-state chip-free">10 left</span>' in chips(html)[0]  # Ruling 3521
    assert sessions


def test_a_date_under_way_has_no_state(client):
    now = timezone.now().replace(microsecond=0)
    start = timezone.localtime(now - timedelta(days=7, minutes=30))
    same = {"title": "Forest afternoon", "place": "Forest hut", "max_people": 10}
    for n in (1, 2, 3):
        make_session(**same, starts_at=start + timedelta(weeks=n), ends_at=start + timedelta(weeks=n, hours=2))
    (card_row,) = home_context(client)["sessions"]
    assert card_row[1] is None  # the card under way: no places
    assert all(re.search(r"\d+ left", visible(chip)) for chip in chips(home(client)))


def test_ids_only_with_the_month_overview(client):
    sessions = weekly(4)
    assert 'id="s-' not in home(client)
    set_appearance(month_overview=True)
    html = home(client)
    assert f'<li id="s-{sessions[0].public_id}">' in html
    found = chips(html)
    assert [re.search(r'id="([^"]+)"', chip).group(1) for chip in found] == [f"s-{s.public_id}" for s in sessions[1:]]
    for anchor in re.findall(r'href="#(s-[^"]+)"', html):
        assert html.count(f'id="{anchor}"') == 1, anchor


def test_the_spotlights_date_keeps_its_id_on_the_spotlight(client):
    make_session(title="Singing", starts_at=at(3, 6))
    sessions = weekly(3)
    sessions[1].spotlight = True
    sessions[1].save()
    set_appearance(month_overview=True)
    html = home(client)
    spot = sessions[1].public_id
    assert f'<div class="card spotlight-card" id="s-{spot}">' in html
    assert html.count(f'id="s-{spot}"') == 1
    assert [bool(re.search(r' id="', chip)) for chip in chips(html)] == [False, True]
    for anchor in re.findall(r'href="#(s-[^"]+)"', html):
        assert html.count(f'id="{anchor}"') == 1, anchor


def test_two_chips_then_all_dates(client, in_2030):
    # Two chips and «All N dates» from four further dates on since round 91 (Ruling 4604; at most
    # eight and «+N more» before, 1902).
    sessions = weekly(12)
    html = home(client)
    found = chips(html)
    assert len(found) == 3
    assert [visible(chip) for chip in found[:2]] == ["Thu 14 Mar", "Thu 21 Mar"]
    # «All N dates» open there (Ruling 3452d).
    assert found[2] == f'<a class="date-chip date-more" href="{url(sessions[0])}?dates=all#other-dates">All 11 dates</a>'
    assert 'id="s-' not in html


def test_all_dates_counts_every_further_date(client):
    weekly(10)
    assert visible(chips(home(client))[-1]) == "All 9 dates"


def test_more_dates_land_on_the_all_chip_with_the_overview(client):
    sessions = weekly(12)
    set_appearance(month_overview=True)
    html = home(client)
    more = re.search(r"<li>((?:<span id=\"[^\"]+\"></span>)*)\s*<a class=\"date-chip date-more\"", html)
    assert re.findall(r'id="([^"]+)"', more.group(1)) == [f"s-{s.public_id}" for s in sessions[3:]]
    for anchor in re.findall(r'href="#(s-[^"]+)"', html):
        assert html.count(f'id="{anchor}"') == 1, anchor


def test_with_the_first_under_way_more_leads_to_the_next_date(client):
    now = timezone.now().replace(microsecond=0)
    start = timezone.localtime(now - timedelta(minutes=30))
    sessions = [make_session(title="Forest afternoon", place="Forest hut", starts_at=start + timedelta(weeks=n),
                             ends_at=start + timedelta(weeks=n, hours=2)) for n in range(11)]
    more = chips(home(client))[-1]
    assert f'href="{url(sessions[1])}?dates=all#other-dates"' in more
    # That page has «Other dates».
    assert 'id="other-dates"' in client.get(url(sessions[1]), **EN).content.decode()


def test_month_headings_follow_the_cards_that_remain(client):
    weekly(9)  # March to May: one card, in March
    html = home(client)
    assert '<h2 class="month">' not in html
    make_session(title="Lantern evening", starts_at=at(5, 2))
    html = home(client)
    assert re.findall(r'<h2 class="month">([^<]+)</h2>', html) == ["March 2030", "May 2030"]


def test_picture_cards_keep_the_chips_in_the_li(client):
    set_appearance(layout="cards", pattern="dots")
    sessions = weekly(3)
    make_picture(sessions[0])
    html = home(client)
    assert re.search(r'<ul class="session-list session-cards[^"]*" role="list">\s*<li>\s*'
                     r'<a class="card session-card"[^>]*>.*?</a><div class="more-dates">', html, re.S)
    # Ruling 3601: no longer the <li>'s 1fr row in dates.css; cards.css lays the chips in the
    # second row of the list's own grid (tests/test_small_things.py).
    assert "1fr auto" not in DATES_CSS.read_text()


# --- the sheet (Ruling 1907) -----------------------------------------------------------------

def head(html):
    return html[:html.index("</head>")]


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_the_sheet_is_linked_only_with_chips(client, layout):
    set_appearance(layout=layout, month_overview=True)
    weekly(2)
    assert "dates.css" not in home(client)
    weekly(3, hour=10, title="Singing")
    html = home(client)
    assert head(html).count(SHEET) == 1
    links = re.findall(r'<link rel="stylesheet" href="([^"]+)">', head(html))
    assert links[links.index("/static/signups/dates.css") - 1] == "/static/signups/month.css"
    assert links.index("/static/signups/site.css") < links.index("/static/signups/dates.css")


def test_the_sheet_is_small_and_has_its_rules():
    css = DATES_CSS.read_text()
    assert len(DATES_CSS.read_bytes()) <= 2400  # 2000 until round 91's one row (Ruling 4605); 1800 until round 79's (3423)
    assert re.search(r"@media print \{ \.more-dates \{ display: none; \} \}", css)
    assert re.search(r"@media \(forced-colors: active\) \{ \.date-chip \{ border-color: LinkText; \} \}", css)
    assert ".date-chip:target, .dates :target ~ a { outline: 3px solid var(--accent-edge); outline-offset: 3px; }" in css
    assert "scroll-margin-top: 2.25rem" in css and "scroll-margin-bottom" in css
    assert "min-width: 44px; min-height: 44px;" in css
    assert "session-list" not in css.replace(".session-cards > li", "")


def test_the_chips_are_never_a_session_list():
    partial = (TEMPLATES / "_more_dates.html").read_text()
    assert "session-list" not in partial and 'class="dates" role="list"' in partial
    motion = (ROOT / "signups/static/signups/motion.css").read_text()
    assert ".dates" not in motion and ".date-chip" not in motion


# --- pages without dates of a kind (Ruling 1908) ----------------------------------------------

NEW_HOME = {
    "{% if any_more_dates %}<link rel=\"stylesheet\" href=\"{% static 'signups/dates.css' %}\">{% endif %}": "",
    '{% if session.more_dates %}{% include "signups/_more_dates.html" with rows=session.more_dates %}{% endif %}': "",
}
NEW_PAGE = {
    "{% if other_dates and not preview_mode %}<link rel=\"stylesheet\" href=\"{% static 'signups/dates.css' %}\">\n"
    "{% endif %}": "",
    '{% if other_dates and not preview_mode %}\n'
    '{% include "signups/_more_dates.html" with rows=other_dates page=True every=all_other_dates %}{% endif %}': "",
}


def old_source(name, new):
    source = (TEMPLATES / name).read_text()
    for added, before in new.items():
        assert source.count(added) == 1, added
        source = source.replace(added, before)
    return source


def served_and_before(client, path, name, new):
    before = {}
    real = views.render

    def spy(request, template_name, context=None, *args, **kwargs):
        before["html"] = engines["django"].from_string(old_source(name, new)).render(context, request)
        return real(request, template_name, context, *args, **kwargs)

    with mock.patch.object(views, "render", spy):
        response = client.get(path, **EN)
    assert response.status_code == 200
    return CSRF.sub("", response.content.decode()), CSRF.sub("", before["html"])


@pytest.mark.parametrize("layout", ["list", "cards"])
@pytest.mark.parametrize("overview", [False, True])
def test_a_home_page_without_kinds_is_as_before(client, layout, overview):
    set_appearance(layout=layout, month_overview=overview, pattern="dots")
    weekly(2, spotlight=True)  # two of a kind stay two cards
    make_session(title="Singing", starts_at=at(3, 9), max_people=4)
    make_session(title="Lantern evening", starts_at=at(4, 9))
    now, before = served_and_before(client, "/", "home.html", NEW_HOME)
    assert now == before and "more-dates" not in now and now.count('class="card session-card"') == 3


def test_a_session_page_without_other_dates_is_as_before(client):
    sessions = weekly(2, max_people=10)
    make_session(title="Singing", starts_at=at(3, 9))
    now, before = served_and_before(client, url(sessions[0]), "session_detail.html", NEW_PAGE)
    assert now == before and "more-dates" not in now


# --- the session page's «Other dates» (Ruling 1905) ------------------------------------------

def page(client, session):
    response = client.get(url(session), **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_other_dates_follow_the_description_before_the_places(client, in_2030):
    # Below the description since round 79 (Ruling 3423, amending 1950g).
    sessions = weekly(4, max_people=10, description="Bring boots.")
    html = page(client, sessions[1])
    found = re.search(r'<div class="more-dates" id="other-dates">.*?</ul>\s*</div>', html, re.S).group(0)
    assert re.search(r'</p></div>\n<div class="more-dates" id="other-dates">', html)
    assert html.index('class="add-to-calendar"') < html.index('class="description"') \
        < html.index('id="other-dates"') < html.index('class="capacity"') < html.index('class="button signup-bar"')
    pid = sessions[1].public_id
    assert f'<h2 class="dates-label" id="dates-{pid}">Other dates</h2>' in found
    assert f'<ul class="dates" role="list" aria-labelledby="dates-{pid}">' in found
    assert [re.search(r'href="([^"]+)"', chip).group(1) for chip in chips(found)] == [
        url(s) for s in (sessions[0], sessions[2], sessions[3])]
    assert [visible(chip) for chip in chips(found)] == ["Thu 7 Mar 10 left", "Thu 21 Mar 10 left", "Thu 28 Mar 10 left"]
    assert 'id="s-' not in found and "date-more" not in found and "All dates" not in found
    assert head(html).count(SHEET) == 1


def test_the_headings_with_other_dates(client):
    sessions = weekly(3)
    make_session(title="Singing", starts_at=at(5, 1))
    main = re.search(r"<main[^>]*>(.*)</main>", page(client, sessions[0]), re.S).group(1)
    headings = re.findall(r"<h([1-6])[^>]*>(.*?)</h\1>", main, re.S)
    assert headings == [("1", "Forest afternoon"), ("2", "Other dates"), ("2", "Sign up"), ("2", "More sessions")]


def test_page_dates_at_most_then_all_dates(client):
    # Ruling 1963: «All N dates» takes the place of the link to the home page.
    sessions = weekly(14)
    html = page(client, sessions[0])
    block = re.search(r'<div class="more-dates" id="other-dates">.*?</details>\s*</div>', html, re.S).group(0)
    assert len(chips(first_list(block))) == dates.PAGE_DATES and len(chips(block)) == dates.PAGE_DATES + 13
    assert "way-on" not in block and "All dates on the home page" not in html
    assert "all-dates" not in page(client, weekly(dates.PAGE_DATES + 1, first=(9, 5), title="Singing")[0])


@pytest.mark.parametrize("state", ["closed", "cancelled", "over"])
def test_no_other_dates_without_sign_up(client, state):
    now = timezone.now().replace(microsecond=0)
    start = timezone.localtime(now - timedelta(minutes=30))
    same = {"title": "Forest afternoon", "place": "Forest hut"}
    for n in (1, 2, 3):
        make_session(**same, starts_at=start + timedelta(weeks=n), ends_at=start + timedelta(weeks=n, hours=2))
    if state == "closed":
        own = make_session(**same, starts_at=start, ends_at=start + timedelta(hours=2))
    elif state == "cancelled":
        own = make_session(**same, starts_at=start + timedelta(days=2), ends_at=start + timedelta(days=2, hours=2),
                           cancelled_at=now)
    else:
        own = make_session(**same, starts_at=start - timedelta(days=1), ends_at=start - timedelta(days=1, hours=-2))
    html = page(client, own)
    assert "more-dates" not in html and "dates.css" not in html and "<strong>Forest afternoon</strong>" in html


def test_not_in_the_editors_preview(admin_client):
    from theming.admin import preview_context
    from theming.theme import current_theme

    sessions = weekly(4)
    html = admin_client.get("/admin/theming/appearance/preview/", {"page": "session"}, **EN).content.decode()
    assert "more-dates" not in html and "dates.css" not in html
    context = preview_context(current_theme(), "light")
    assert "other_dates" not in context
    rows = [(s, None) for s in sessions[1:]]
    html = render_to_string("signups/session_detail.html", {**context, "other_dates": rows})
    assert "more-dates" not in html and "dates.css" not in html
    home_html = admin_client.get("/admin/theming/appearance/preview/", **EN).content.decode()
    assert "more-dates" not in home_html


# --- the date chip's format (Ruling 1903) ----------------------------------------------------

def test_the_chip_date_is_translatable(settings, monkeypatch):
    from signups.templatetags.daywords import chip_date

    # Today in 2026, the year of the date: from 2027 the chip names the year (Rulings 2926, 2952a).
    monkeypatch.setattr(timezone, "now", lambda: at(12, 17, 9, year=2026))
    when = at(12, 24, 15, year=2026)
    with translation.override("en"):
        assert chip_date(timezone.localtime(when)) == "Thu 24 Dec"
    source = (ROOT / "signups/templatetags/daywords.py").read_text()
    assert 'pgettext("date chip", "D j M")' in source


# --- code review: «More sessions» leaves out the page's whole kind (Ruling 1961) -------------

@pytest.mark.parametrize("count, where", [(14, "first"), (16, "first"), (30, "middle"), (30, "first"), (16, "middle")])
@pytest.mark.parametrize("shared", [False, True], ids=["no-category", "shared-category"])
def test_more_sessions_leaves_out_every_date_of_the_pages_kind(client, count, where, shared):
    music = Category.objects.create(name="Music")
    sessions = weekly(count)
    lantern = make_session(title="Lantern evening", starts_at=at(3, 10))
    singing = make_session(title="Singing", starts_at=at(3, 11))
    if shared:  # the run and «Singing» share a category, which «More sessions» puts first
        for session in [*sessions, singing]:
            session.categories.set([music])
    own = sessions[0] if where == "first" else sessions[count // 2]
    response = client.get(url(own), **EN)
    assert len(response.context["other_dates"]) == dates.PAGE_DATES  # «Other dates» shows only these
    more = [s.pk for s in response.context["more_sessions"]]
    assert not set(more) & {s.pk for s in sessions}
    assert more == ([singing.pk, lantern.pk] if shared else [lantern.pk, singing.pk])


def test_a_kind_of_two_still_keeps_both_dates_beside_a_long_run(client):
    # Ruling 1905's "at most one date of any other kind" as amended by 1950h (confirmed by
    # 1961): another kind of two keeps both its dates, one of three or more only its first.
    sessions = weekly(20)
    two = weekly(2, hour=10, title="Singing")
    three = weekly(3, hour=18, title="Lantern evening")
    response = client.get(url(sessions[0]), **EN)
    assert [s.pk for s in response.context["more_sessions"]] == [two[0].pk, three[0].pk, two[1].pk]


# --- code review: examples never group with real sessions (Ruling 1962) ------------------------

from django.test import Client  # noqa: E402

from signups import demo  # noqa: E402
from signups.models import Session  # noqa: E402
from tests.test_copy_session import NOW, admin, frozen  # noqa: E402, F401 (admin and frozen are fixtures)


def repeated_example(admin):
    """The demo, and three copies of its forest afternoon made by **Repeat** itself: the same
    title, place, fee, times and categories, but not examples (Ruling 1962)."""
    examples = demo.create_examples(NOW)
    forest = examples[1]  # Saturday 26 December 2026, 14:00 to 17:00
    response = admin.post(reverse("admin:signups_session_repeat", args=[forest.pk]),
                          {"every": 1, "until": "2027-01-16", "step": ["1", "2", "3"]}, **EN)
    assert response.status_code == 303
    copies = list(Session.objects.filter(title=forest.title).exclude(pk=forest.pk).order_by("starts_at"))
    assert len(copies) == 3 and not any(copy.is_example for copy in copies)
    return {"gym": examples[0], "forest": forest, "lantern": examples[2]}, copies


def test_the_example_s_card_carries_no_real_dates(admin):
    examples, copies = repeated_example(admin)
    context = Client().get("/", **EN).context
    cards = {session.pk: session for session, _left in context["sessions"]}
    assert not hasattr(cards[examples["forest"].pk], "more_dates")
    assert [s.pk for s, _left in cards[copies[0].pk].more_dates] == [c.pk for c in copies[1:]]
    assert dates.kind_key(cards[examples["forest"].pk]) != dates.kind_key(cards[copies[0].pk])


def test_a_real_date_s_page_shows_no_example_among_its_other_dates(admin):
    examples, copies = repeated_example(admin)
    response = Client().get(url(copies[0]), **EN)
    assert pks(response.context["other_dates"]) == [c.pk for c in copies[1:]]
    block = BLOCK.search(response.content.decode()).group(0)
    assert url(examples["forest"]) not in block
    # The example's own page has no «Other dates»: it is a kind of one.
    assert Client().get(url(examples["forest"]), **EN).context["other_dates"] == []


def test_more_sessions_elsewhere_keeps_the_real_dates(admin):
    examples, copies = repeated_example(admin)
    # The gym shares «Whole family» with the forest afternoon, example and copies alike.
    more = Client().get(url(examples["gym"]), **EN).context["more_sessions"]
    assert [s.pk for s in more] == [examples["forest"].pk, copies[0].pk, examples["lantern"].pk]


# --- code review: every date can be reached (Ruling 1963) -------------------------------------

ALL_DATES = re.compile(r'<details class="all-dates"(?: open)?>.*?</details>', re.S)  # open: Ruling 3452d


def first_list(block):
    """«Other dates»' own list of chips: the first dates.PAGE_DATES."""
    return re.search(r'<ul class="dates".*?</ul>', block, re.S).group(0)


def hrefs(html):
    return [re.search(r'href="([^"]+)"', chip).group(1) for chip in chips(html)]


@pytest.mark.parametrize("count, at", [(14, 0), (30, 15), (30, 29)])
def test_more_than_page_dates_others_open_behind_all_dates(client, count, at):
    sessions = weekly(count, max_people=10)
    others = sessions[:at] + sessions[at + 1:]
    html = page(client, sessions[at])
    block = re.search(r'<div class="more-dates" id="other-dates">.*?</details>\s*</div>', html, re.S).group(0)
    row = first_list(block)
    # The first ones stay as they were (Ruling 1950f): the following dates first, in date order.
    following = sessions[at + 1:at + 1 + dates.PAGE_DATES]
    shown = sessions[at - (dates.PAGE_DATES - len(following)):at] + following
    assert hrefs(row) == [url(s) for s in shown]
    # Under them, instead of the link to the home page, every other date behind «All N dates».
    disclosure = ALL_DATES.search(block).group(0)
    assert block.index(row) + len(row) < block.index(disclosure)
    assert "way-on" not in block and "All dates on the home page" not in html
    pid = sessions[at].public_id
    assert re.match(
        rf'<details class="all-dates">\s*<summary class="date-chip" id="all-dates-{pid}">All {count - 1} dates</summary>'
        rf'\s*<ul class="dates" role="list" aria-labelledby="all-dates-{pid}">', disclosure)
    assert hrefs(disclosure) == [url(s) for s in others]
    # The same chips as the first ones', words and hidden words alike.
    by_href = dict(zip(hrefs(disclosure), chips(disclosure)))
    assert [by_href[href] for href in hrefs(row)] == chips(row)


def test_all_dates_counts_the_other_dates_not_started(client):
    now = timezone.now().replace(microsecond=0)
    # Weeks added to the local wall time, so a change of the clocks keeps the kind.
    start = timezone.localtime(now - timedelta(minutes=30))
    same = {"title": "Forest afternoon", "place": "Forest hut"}
    under_way = make_session(**same, starts_at=start, ends_at=start + timedelta(hours=2))
    later = [make_session(**same, starts_at=start + timedelta(weeks=n), ends_at=start + timedelta(weeks=n, hours=2))
             for n in range(1, 16)]
    html = page(client, later[0])
    disclosure = ALL_DATES.search(html).group(0)
    assert ">All 14 dates</summary>" in disclosure
    assert hrefs(disclosure) == [url(s) for s in later[1:]] and url(under_way) not in html


def test_page_dates_others_need_no_disclosure(client):
    sessions = weekly(dates.PAGE_DATES + 1)
    html = page(client, sessions[dates.PAGE_DATES // 2])
    assert len(chips(html)) == dates.PAGE_DATES and "all-dates" not in html and "<details" not in html


def test_every_date_of_a_year_of_weeks_can_be_reached(client):
    # A weekly afternoon all year: the card shows two chips, and «All 51 dates» leads to the
    # first date's page, whose «All 51 dates» holds every other date (Ruling 4604).
    sessions = weekly(52)
    home_html = home(client)
    more = re.search(r'<a class="date-chip date-more" href="([^"]+)">All 51 dates</a>', home_html).group(1)
    assert more == f"{url(sessions[0])}?dates=all#other-dates"
    html = client.get(more, **EN).content.decode()
    assert 'id="other-dates"' in html
    disclosure = ALL_DATES.search(html).group(0)
    assert ">All 51 dates</summary>" in disclosure and disclosure.startswith('<details class="all-dates" open>')
    reached = {url(sessions[0])} | set(hrefs(disclosure))
    assert reached == {url(s) for s in sessions}


def test_no_id_twice_on_a_session_page_with_all_dates(client):
    sessions = weekly(20)
    set_appearance(month_overview=True)  # chips carry ids on the home page only
    html = page(client, sessions[3])
    assert ALL_DATES.search(html)
    ids = re.findall(r' id="([^"]+)"', html)
    assert len(ids) == len(set(ids)) and not any(i.startswith("s-") for i in ids)
    for label in re.findall(r'aria-labelledby="([^"]+)"', html):
        assert html.count(f'id="{label}"') == 1, label


def test_all_dates_words():
    partial = (TEMPLATES / "_more_dates.html").read_text()
    # One English form for every count; the context, as the chips' own words (Ruling 1950p).
    assert ('{% blocktranslate context "date chip" count count=every|length %}All {{ count }} dates'
            '{% plural %}All {{ count }} dates{% endblocktranslate %}') in partial
    assert "All dates on the home page" not in partial


def test_the_sheet_opens_all_dates_in_place_of_the_twelve():
    css = DATES_CSS.read_text()
    # Open, the full list stands in for the first ones; without :has() both show.
    assert ".more-dates:has(.all-dates[open]) > .dates { display: none; }" in css
    # The summary keeps the browser's own marker, which turns when open: it stays a list item.
    assert re.search(r"\.all-dates summary \{ display: list-item;[^}]*\}", css)
    assert "transition" not in css and "animation" not in css  # nothing moves


def test_the_overview_s_hint_stays_and_all_says_how_many(client):
    # Ruling 1963b: «More months are in the list below» (Ruling 922) stays. A kind's later
    # dates sit one step away, behind «All N dates», which says how many (Ruling 4604).
    sessions = weekly(30)
    set_appearance(month_overview=True)
    html = home(client)
    assert "More months are in the list below." in html
    more = re.search(r'<a class="date-chip date-more" href="([^"]+)">All 29 dates</a>', html).group(1)
    assert more == f"{url(sessions[0])}?dates=all#other-dates"


def test_a_spotlight_first_of_three_with_the_overview_keeps_ids_unique(client):
    make_session(title="Singing", starts_at=at(3, 6))
    sessions = weekly(3)
    sessions[0].spotlight = True
    sessions[0].save()
    set_appearance(month_overview=True)
    html = home(client)
    ids = re.findall(r' id="(s-[^"]+)"', html)
    assert len(ids) == len(set(ids))
    for anchor in re.findall(r'href="#(s-[^"]+)"', html):
        assert html.count(f'id="{anchor}"') == 1, anchor


import random  # noqa: E402


def card_block(html, session):
    found = re.search(rf'<div class="more-dates">\s*<p class="dates-label" id="dates-{session.public_id}">.*?</ul>',
                      html, re.S)
    return found.group(0)


@pytest.mark.parametrize("seed", range(24))
def test_ids_stay_unique_and_every_date_of_a_kind_is_reached(client, seed):
    """Random programmes (the review's fuzz, Rulings 1961-1963): on the home page and the pages
    «+N more» leads to, no id twice and every anchor found; each kind's every date is the
    card, one of its chips, or a chip on the page «+N more» leads to."""
    rnd = random.Random(seed)
    now = timezone.localtime().replace(second=0, microsecond=0)  # weeks on the wall clock
    music, crafts = Category.objects.create(name="Music"), Category.objects.create(name="Crafts")
    for k in range(rnd.randint(1, 4)):
        count = rnd.choice([1, 2, 3, 4, 9, 10, 14, 20, 30])
        hours = rnd.choice([0, 1, 2]) * 24 + rnd.randint(1, 20)
        base = now - timedelta(minutes=30) if rnd.random() < 0.3 else now + timedelta(hours=hours)
        categories = rnd.choice([[music], [crafts], [music, crafts], []])
        for n in range(count):
            start = base + timedelta(weeks=n)
            session = make_session(title=f"Kind {k}", place="Hall", starts_at=start, ends_at=start + timedelta(hours=2),
                                   max_people=rnd.choice([None, 3, 10]), spotlight=rnd.random() < 0.1)
            session.categories.set(categories)
    set_appearance(month_overview=rnd.random() < 0.8, layout=rnd.choice(["list", "cards"]))
    for query in ("", "?category=music", "?category=crafts"):
        response = client.get("/" + query, **EN)
        html = response.content.decode()
        ids = re.findall(r' id="([^"]+)"', html)
        assert len(ids) == len(set(ids)), (seed, query)
        for anchor in re.findall(r'href="#(s-[^"]+)"', html):
            assert html.count(f'id="{anchor}"') == 1, (seed, query, anchor)
        for session, _left in response.context["sessions"]:
            if not hasattr(session, "more_dates"):
                continue
            block = card_block(html, session)
            reached = {url(session), *hrefs(block)}
            more = re.search(r'class="date-chip date-more" href="([^"?#]+)\?dates=all#other-dates"', block)
            if more:
                page_html = client.get(more.group(1) + "?dates=all", **EN).content.decode()
                assert 'id="other-dates"' in page_html, (seed, query)
                page_ids = re.findall(r' id="([^"]+)"', page_html)
                assert len(page_ids) == len(set(page_ids)), (seed, query)
                reached |= {more.group(1), *hrefs(page_html)}
            assert {url(s) for s, _left in session.more_dates} <= reached, (seed, query)


# --- code review: the pages as before, seen through the view (Ruling 1964) --------------------
#
# The tests above that compare pages without kinds render the templates' old lines with this
# round's view, so a change in the view's context would pass unseen. These hashes are of whole
# pages served by the code before round 63: a checkout of 7e793c6 (`git archive 7e793c6`, the
# commit before round 63) ran the very programme, clock and masks below and printed the sha256
# of each page; run here, the code of this round must serve the same bytes. Re-pinned for Ruling
# 4701 (round 92, Ruling 4760c): the pages at 358c0e0 and after it differ only in the theme's dark
# --accent, --accent-edge and --link (#599486 became #499580) and --pattern (#263736, #233735).

from hashlib import sha256  # noqa: E402

from tests.test_card_style import (  # noqa: E402
    before_round_74, before_round_79, before_round_80, before_round_81, before_round_90, before_round_91,
    session_page_before_round_74,
)

PAGES_BEFORE_ROUND_63 = {
    "home, list, overview": "023abc337b55b785929618cdd15e73c0e2316185881b03181d7ae6cf189e0c23",
    "home, cards": "aa773a0115b2d461426e3ee83e62fbb17647a1e2f5dd9ac1bf7ce43e8a604b38",
    "session page": "92b5d39a51f9bf87bf30dd93a5e6a17707eb1fe841198ef5a6e25e92466a5ffd",
}
NOW_1964 = datetime(2030, 3, 4, 9, 30, tzinfo=ZURICH)  # a Monday morning
VARYING_1964 = [
    (re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"'), 'name="csrfmiddlewaretoken" value=""'),
    (re.compile(r"\?v=[0-9a-f]+"), "?v="),  # the save's time and the icons' version
    (re.compile(r"/card-[0-9a-f]+\.jpg"), "/card-.jpg"),  # the share picture's version
]
PAGES_1964 = {
    "home, list, overview": ("/", {"layout": "list", "month_overview": True}),
    "home, cards": ("/", {"layout": "cards", "month_overview": False}),
    "session page": ("/s/r1964forest1/", {"layout": "list", "month_overview": True}),
}


def a_programme_without_kinds_1964():
    """Fixed sessions around NOW_1964, no three of a kind: one under way, one later today and
    full, two dates of one afternoon (the first in the spotlight, the list's third), one
    without a limit, one in April with two categories, and one cancelled."""
    def at(month, day, hour, minute=0):
        return datetime(2030, month, day, hour, minute, tzinfo=ZURICH)

    music = Category.objects.create(name="Music", colour="green", order=1)
    crafts = Category.objects.create(name="Crafts", colour="sky", order=2)
    make_session(title="Morning gym", place="School gym", public_id="r1964gym",
                 starts_at=at(3, 4, 9), ends_at=at(3, 4, 11), max_people=20)
    singing = make_session(title="Singing", place="Music room", public_id="r1964singing",
                           starts_at=at(3, 4, 16), ends_at=at(3, 4, 17), max_people=4)
    singing.categories.set([music])
    make_signup(singing, adults=2, children=2)
    for n in range(2):
        forest = make_session(title="Forest afternoon", place="Forest hut", public_id=f"r1964forest{n}",
                              starts_at=at(3, 7 + 7 * n, 14), ends_at=at(3, 7 + 7 * n, 17), max_people=12,
                              fee_text="Free", spotlight=n == 0, description="Dress for the weather.")
        forest.categories.set([music])
        make_signup(forest, adults=1, children=2 + n)
    make_session(title="Lantern evening", place="Family centre", public_id="r1964lantern",
                 starts_at=at(3, 9, 18), ends_at=at(3, 9, 20), fee_text="CHF 3")
    crafting = make_session(title="Craft morning", place="Craft room", public_id="r1964craft",
                            starts_at=at(4, 12, 10), ends_at=at(4, 12, 12), max_people=8)
    crafting.categories.set([music, crafts])
    make_session(title="Flea market", place="Schoolyard", public_id="r1964market",
                 starts_at=at(3, 16, 10), ends_at=at(3, 16, 14), cancelled_at=NOW_1964 - timedelta(days=1))


def page_1964(client, monkeypatch, page):
    """The page as served at NOW_1964, the varying parts blanked, and its sha256."""
    monkeypatch.setattr(timezone, "now", lambda: NOW_1964)
    path, appearance = PAGES_1964[page]
    a_programme_without_kinds_1964()
    set_appearance(club_name="Spielgruppe", welcome_text="Willkommen!", pattern="dots", **appearance)
    response = client.get(path, **EN)
    assert response.status_code == 200
    html = response.content.decode()
    for pattern, blank in VARYING_1964:
        html = pattern.sub(blank, html)
    return html, sha256(html.encode()).hexdigest()


def without_round_66(html):
    """The overview as before round 66, which put its tables in a row with Previous and Next
    (Rulings 2202, 2204): its three additions taken out, each found exactly once, so the
    hashes above still say that round 63 changed nothing else (Ruling 2261)."""
    for pattern, blank in (
        (r'<script src="/static/signups/month\.js" defer></script>', ""),
        (r'<div class="month-nav" hidden>.*?</button></div>\n  <div class="months">', ""),
        (r'</table>\n  </div>\n  ', "</table>\n  "),
    ):
        html, found = re.subn(pattern, blank, html, flags=re.S)
        assert found == 1, pattern
    return html


def without_round_73(html, page):
    """The page as before round 73, whose colour dots link signs.css (Ruling 2068): that link
    taken out, found exactly once (on the session page on a line of its own), so the hashes
    above still say that round 63 changed nothing else."""
    link = '<link rel="stylesheet" href="/static/signups/signs.css">' + ("\n" if page == "session page" else "")
    assert html.count(link) == 1
    return html.replace(link, "")


@pytest.mark.parametrize("page", list(PAGES_BEFORE_ROUND_63))
def test_the_pages_without_kinds_are_served_as_before_round_63(client, monkeypatch, page):
    html, _digest = page_1964(client, monkeypatch, page)
    assert "more-dates" not in html and "dates.css" not in html
    assert html.count('class="card session-card"') == (3 if page == "session page" else 6)
    html = before_round_91(html)  # Rulings 4601, 4631
    html = before_round_90(html, session_page=page == "session page")  # Rulings 4501, 4521, 4528
    html = without_round_73(html, page)
    if page.startswith("home"):
        html = before_round_74(html)  # Rulings 2915, 2930
    else:
        html = session_page_before_round_74(html)  # Ruling 2952f
    if page == "home, list, overview":
        html = without_round_66(html)
    else:
        assert "month-nav" not in html and "month.js" not in html
    html = before_round_80(html)  # Ruling 3521
    # Ruling 3605: no title or place here has a dash or a short number; 3654c: errors.js on the
    # session page only.
    html = before_round_81(html, kept=(), session_page=page == "session page")
    html = before_round_79(html)  # Rulings 3421, 3422, 3424
    assert sha256(html.encode()).hexdigest() == PAGES_BEFORE_ROUND_63[page]


# --- the year on a chip (Rulings 2909, 2926; a year or more away since round 91, Ruling 4603) -----

def test_a_chip_a_year_or_more_away_adds_the_year(monkeypatch):
    from signups.templatetags.daywords import chip_date

    monkeypatch.setattr(timezone, "now", lambda: at(12, 17, 9, year=2026))
    with translation.override("en"):
        assert chip_date(timezone.localtime(at(12, 24, year=2026))) == "Thu 24 Dec"
        assert chip_date(timezone.localtime(at(1, 1, year=2028))) == "Sat 1 Jan 2028"
        assert chip_date(timezone.localtime(at(1, 7, year=2027))) == "Thu 7 Jan"  # under a year away (4603)
        # The local date decides: 00:30 on New Year's Day in Zurich is 2027 there and still 2026 in
        # UTC. A template takes the local time before the filter sees it (Ruling 2952d); under a
        # year away, it names no year since round 91.
        new_year = at(1, 1, 0, 30, year=2027).astimezone(ZoneInfo("UTC"))
        assert new_year.year == 2026
        chip = engines["django"].from_string("{% load daywords %}{{ when|chip_date }}")
        assert chip.render({"when": new_year}) == "Fri 1 Jan"
    source = (ROOT / "signups/templatetags/daywords.py").read_text()
    assert 'pgettext("date chip, another year", "D j M Y")' in source


def test_the_chips_under_a_card_name_the_year_a_year_or_more_away(client, monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: at(12, 17, 9, year=2029))
    for day in (at(12, 20, year=2029), at(12, 27, year=2029), at(1, 3, year=2030), at(12, 19, year=2030)):
        make_session(title="Forest afternoon", place="Forest hut", starts_at=day, ends_at=day + timedelta(hours=2))
    found = [visible(chip) for chip in chips(home(client))]
    assert found == ["Thu 27 Dec", "Thu 3 Jan", "Thu 19 Dec 2030"]
