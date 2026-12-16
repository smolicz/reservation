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
    found, cut = dates.other_dates(sessions[1], rows(), timezone.now())
    assert pks(found) == [sessions[0].pk, sessions[2].pk, sessions[3].pk] and cut is False


def test_other_dates_need_two_others():
    sessions = weekly(2)
    assert dates.other_dates(sessions[0], rows(), timezone.now()) == ([], False)
    sessions.append(weekly(1, first=(3, 21))[0])
    assert len(dates.other_dates(sessions[0], rows(), timezone.now())[0]) == 2


def test_other_dates_leave_out_dates_under_way():
    now = timezone.now().replace(microsecond=0)
    start = now - timedelta(minutes=30)
    same = {"title": "Forest afternoon", "place": "Forest hut"}
    under_way = make_session(**same, starts_at=start, ends_at=start + timedelta(hours=2))
    later = [make_session(**same, starts_at=start + timedelta(weeks=n), ends_at=start + timedelta(weeks=n, hours=2))
             for n in (1, 2, 3)]
    found, _cut = dates.other_dates(later[0], rows(now), now)
    assert pks(found) == [later[1].pk, later[2].pk]
    # Only one other date not under way: no «Other dates».
    later[2].delete()
    assert dates.other_dates(later[0], rows(now), now) == ([], False)


def test_no_other_dates_for_a_page_under_way_cancelled_or_over():
    now = timezone.now().replace(microsecond=0)
    start = now - timedelta(minutes=30)
    same = {"title": "Forest afternoon", "place": "Forest hut"}
    under_way = make_session(**same, starts_at=start, ends_at=start + timedelta(hours=2))
    over = make_session(**same, starts_at=start - timedelta(weeks=1), ends_at=start - timedelta(weeks=1, hours=-2))
    cancelled = make_session(**same, starts_at=start + timedelta(weeks=1), ends_at=start + timedelta(weeks=1, hours=2),
                             cancelled_at=now)
    for n in (2, 3, 4):
        make_session(**same, starts_at=start + timedelta(weeks=n), ends_at=start + timedelta(weeks=n, hours=2))
    found = rows(now)
    for page in (under_way, over, cancelled):
        assert dates.other_dates(page, found, now) == ([], False)


def test_at_most_twelve_the_following_ones_first():
    sessions = weekly(20)
    first, cut = dates.other_dates(sessions[0], rows(), timezone.now())
    assert pks(first) == [s.pk for s in sessions[1:13]] and cut is True
    middle, cut = dates.other_dates(sessions[12], rows(), timezone.now())
    # The seven that follow, then the five nearest before, shown in date order.
    assert pks(middle) == [s.pk for s in sessions[7:12] + sessions[13:20]] and cut is True
    last, _cut = dates.other_dates(sessions[19], rows(), timezone.now())
    assert pks(last) == [s.pk for s in sessions[7:19]]


def test_twelve_others_are_not_cut():
    sessions = weekly(13)
    found, cut = dates.other_dates(sessions[5], rows(), timezone.now())
    assert len(found) == 12 and cut is False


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
    assert response.status_code == 200 and len(response.context["other_dates"]) == 5
    assert len(queries.captured_queries) <= 8
    category_queries = [q["sql"] for q in queries.captured_queries if 'FROM "signups_category"' in q["sql"]]
    assert len(category_queries) == 2  # the page's own, once, and the list's
    session_lists = [q["sql"] for q in queries.captured_queries if "confirmed_people" in q["sql"]]
    assert len(session_lists) == 1
