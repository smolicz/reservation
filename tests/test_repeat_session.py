"""Repeating a session: every one, two or four weeks until a day (round 55, Rulings 1101-1125)."""
import json
import re
from datetime import UTC, date, datetime, timedelta
from urllib.parse import urlencode

import pytest
from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.contrib.messages import get_messages
from django.core import mail
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from signups import admin as session_admin
from signups.copying import series_dates, until_bounds
from signups.models import Category, Session, SessionNote, SessionPicture
from tests.factories import make_picture, make_session, make_signup
from tests.test_admin import change_url
from tests.test_copy_session import (  # noqa: F401 (admin and frozen are fixtures)
    EN, NOW, ZURICH, admin, frozen, object_tools, playgroup_on, source_session, staff, zurich,
)

DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
JOINED_DASH = "\u2060\u2013\u2060"


def local(moment) -> str:
    return moment.astimezone(ZURICH).strftime("%Y-%m-%d %H:%M")


def starts(dates) -> list[str]:
    return [local(start) for _k, start, _end in dates]


# --- the dates (Rulings 1102, 1111) ---------------------------------------------------

# Monday 11 January 2027, 09:00 to 11:00: still to come on NOW (Wednesday 16 December 2026).
MONDAY = (zurich(2027, 1, 11, 9, 0), zurich(2027, 1, 11, 11, 0))


@pytest.mark.parametrize(
    ("every", "until", "expected"),
    [
        (1, date(2027, 2, 1), [(1, "2027-01-18"), (2, "2027-01-25"), (3, "2027-02-01")]),
        (2, date(2027, 2, 22), [(1, "2027-01-25"), (2, "2027-02-08"), (3, "2027-02-22")]),
        (4, date(2027, 4, 4), [(1, "2027-02-08"), (2, "2027-03-08")]),
    ],
    ids=["every-week", "every-two-weeks", "every-four-weeks"],
)
def test_the_dates_step_on_by_whole_weeks_up_to_and_with_the_until_day(every, until, expected):
    dates = series_dates(*MONDAY, every, until, NOW)
    assert [(k, local(start)[:10]) for k, start, _end in dates] == expected
    for _k, start, end in dates:
        assert local(start)[11:] == "09:00" and local(end)[11:] == "11:00"
        assert start.tzinfo is not None and start.utcoffset() == timedelta(0)  # UTC, as stored


def test_an_until_day_before_the_first_date_gives_none():
    assert series_dates(*MONDAY, 1, date(2027, 1, 17), NOW) == []
    assert series_dates(*MONDAY, 4, date(2027, 2, 7), NOW) == []


def test_nine_stays_nine_across_the_end_of_summer_time():
    # Summer time ended on 25 October 2026: 09:00 is 07:00 UTC before, 08:00 after.
    source = (zurich(2026, 10, 17, 9, 0), zurich(2026, 10, 17, 10, 30))
    dates = series_dates(*source, 1, date(2026, 11, 7), zurich(2026, 10, 1, 12, 0))
    assert starts(dates) == ["2026-10-24 09:00", "2026-10-31 09:00", "2026-11-07 09:00"]
    assert [start.astimezone(UTC).hour for _k, start, _end in dates] == [7, 8, 8]
    assert [local(end)[11:] for _k, _start, end in dates] == ["10:30"] * 3


def test_nine_stays_nine_across_the_start_of_summer_time():
    # Summer time starts on 28 March 2027: 09:00 is 08:00 UTC before, 07:00 after.
    source = (zurich(2027, 3, 20, 9, 0), zurich(2027, 3, 20, 10, 30))
    dates = series_dates(*source, 1, date(2027, 4, 3), NOW)
    assert starts(dates) == ["2027-03-27 09:00", "2027-04-03 09:00"]
    assert [start.astimezone(UTC).hour for _k, start, _end in dates] == [8, 7]


def test_a_start_the_clocks_skip_moves_that_week_only():
    # 02:30 on 28 March 2027 does not exist in Zurich: that week starts at 03:30, and the
    # next is 02:30 again, each moved from the session itself, never from the week before.
    source = (zurich(2027, 3, 21, 2, 30), zurich(2027, 3, 21, 4, 0))
    dates = series_dates(*source, 1, date(2027, 4, 11), NOW)
    assert starts(dates) == ["2027-03-28 03:30", "2027-04-04 02:30", "2027-04-11 02:30"]
    assert [local(end) for _k, _start, end in dates] == [
        "2027-03-28 04:00", "2027-04-04 04:00", "2027-04-11 04:00",
    ]


def test_an_end_the_skipped_hour_puts_before_the_start_keeps_the_length():
    source = (zurich(2027, 3, 21, 2, 30), zurich(2027, 3, 21, 3, 0))
    (_k, start, end), *_rest = series_dates(*source, 1, date(2027, 3, 28), NOW)
    assert local(start) == "2027-03-28 03:30" and end - start == timedelta(minutes=30)


def test_a_session_over_midnight_is_in_by_the_day_it_starts():
    source = (zurich(2027, 1, 2, 23, 0), zurich(2027, 1, 3, 1, 0))
    dates = series_dates(*source, 1, date(2027, 1, 16), NOW)
    assert [(local(start), local(end)) for _k, start, end in dates] == [
        ("2027-01-09 23:00", "2027-01-10 01:00"),
        ("2027-01-16 23:00", "2027-01-17 01:00"),
    ]


def test_an_old_session_lists_no_date_gone_by():
    # Wednesday 9 December, 09:30: its first week (today, 09:30) is over by NOW's 12:00.
    source = (zurich(2026, 12, 9, 9, 30), zurich(2026, 12, 9, 11, 0))
    dates = series_dates(*source, 1, date(2027, 1, 6), NOW)
    assert [(k, local(start)) for k, start, _end in dates] == [
        (2, "2026-12-23 09:30"), (3, "2026-12-30 09:30"), (4, "2027-01-06 09:30"),
    ]


def test_an_old_session_later_today_starts_today():
    source = (zurich(2026, 12, 9, 15, 0), zurich(2026, 12, 9, 17, 0))
    assert starts(series_dates(*source, 1, date(2026, 12, 23), NOW)) == ["2026-12-16 15:00", "2026-12-23 15:00"]


def test_a_start_exactly_now_is_gone_by():
    source = (zurich(2026, 12, 9, 12, 0), zurich(2026, 12, 9, 13, 0))
    assert starts(series_dates(*source, 1, date(2026, 12, 23), NOW)) == ["2026-12-23 12:00"]


def test_a_session_of_last_year_keeps_its_step_numbers():
    # Monday 8 December 2025: the first Monday still to come is the 54th week on.
    source = (zurich(2025, 12, 8, 14, 30), zurich(2025, 12, 8, 16, 0))
    dates = series_dates(*source, 1, date(2027, 1, 4), NOW)
    assert [(k, local(start)) for k, start, _end in dates] == [
        (54, "2026-12-21 14:30"), (55, "2026-12-28 14:30"), (56, "2027-01-04 14:30"),
    ]
    every_two = series_dates(*source, 2, date(2027, 1, 4), NOW)
    assert [(k, local(start)) for k, start, _end in every_two] == [(27, "2026-12-21 14:30"), (28, "2027-01-04 14:30")]


# --- the until day's bounds (Rulings 1103, 1121) -------------------------------------

TODAY = date(2026, 12, 16)


def test_the_default_is_twelve_weeks_after_the_session_and_the_latest_a_year():
    latest, default = until_bounds(MONDAY[0], TODAY)
    assert default == date(2027, 4, 5)
    assert latest == date(2028, 1, 11)


def test_for_an_old_session_both_count_from_today():
    latest, default = until_bounds(zurich(2026, 11, 2, 9, 0), TODAY)  # a Monday
    assert default == date(2027, 3, 10)
    assert latest == date(2027, 12, 16)


def test_twenty_ninth_of_february():
    latest, default = until_bounds(zurich(2028, 2, 29, 10, 0), TODAY)
    assert latest == date(2029, 2, 28)
    assert default == date(2028, 5, 23)
    dates = series_dates(zurich(2028, 2, 29, 10, 0), zurich(2028, 2, 29, 11, 0), 52, latest, NOW)
    assert starts(dates) == ["2029-02-27 10:00"]  # 52 weeks on: a Tuesday again


def test_a_year_of_weeks_is_52_dates():
    latest, _default = until_bounds(MONDAY[0], TODAY)
    dates = series_dates(*MONDAY, 1, latest, NOW)
    assert len(dates) == 52
    assert starts(dates)[-1] == "2028-01-10 09:00"
    assert len(series_dates(*MONDAY, 2, latest, NOW)) == 26
    assert len(series_dates(*MONDAY, 4, latest, NOW)) == 13


@pytest.mark.parametrize("days_ago", range(7, 14))
@pytest.mark.parametrize("hour", [9, 15])
def test_an_old_session_never_reaches_a_53rd_date(days_ago, hour):
    # Its first date still to come is today, tomorrow or later in the week: a year from
    # today would hold 53 Wednesdays when the first is today (Ruling 1140a).
    start = zurich(2026, 12, 16, hour, 0) - timedelta(days=days_ago)
    latest, _default = until_bounds(start, TODAY, NOW)
    assert TODAY + timedelta(days=362) <= latest <= TODAY + timedelta(days=365)
    dates = series_dates(start, start + timedelta(hours=1), 1, latest, NOW)
    assert len(dates) == 52  # given now, a date whose time today is gone by counts from next week (Ruling 1144)


def test_an_old_session_whose_time_today_is_gone_by_still_gets_52():
    # Last Wednesday at 09:30; now is Wednesday at 12:00, so the first date is next week.
    start = zurich(2026, 12, 9, 9, 30)
    latest, _default = until_bounds(start, TODAY, NOW)
    assert latest == TODAY + timedelta(days=365)
    dates = series_dates(start, start + timedelta(hours=1), 1, latest, NOW)
    assert len(dates) == 52 and starts(dates)[0] == "2026-12-23 09:30" and starts(dates)[-1] == "2027-12-15 09:30"
    # Without now, as before: today counts as its first weekly day.
    assert until_bounds(start, TODAY)[0] == TODAY + timedelta(days=363)


def test_later_in_the_day_the_latest_only_moves_later():
    start = zurich(2026, 12, 9, 15, 0)
    morning = until_bounds(start, TODAY, zurich(2026, 12, 16, 8, 0))[0]
    evening = until_bounds(start, TODAY, zurich(2026, 12, 16, 16, 0))[0]
    assert morning == TODAY + timedelta(days=363) and evening == TODAY + timedelta(days=365)


def test_a_year_from_today_would_hold_53_wednesdays():
    # Why an old session's latest day can come before a year from today (Ruling 1140a).
    start = zurich(2026, 12, 9, 15, 0)
    latest, _default = until_bounds(start, TODAY)
    assert latest == TODAY + timedelta(days=363)
    assert len(series_dates(start, start + timedelta(hours=1), 1, latest, NOW)) == 52
    assert len(series_dates(start, start + timedelta(hours=1), 1, TODAY + timedelta(days=365), NOW)) == 53


def test_the_bounds_are_dates():
    latest, default = until_bounds(datetime(2027, 1, 11, 8, 0, tzinfo=UTC), TODAY)
    assert type(latest) is date and type(default) is date


# --- the page (Rulings 1101, 1104, 1105, 1114-1116, 1120, 1122, 1123) --------------------

def repeat_url(session, **rule) -> str:
    url = reverse("admin:signups_session_repeat", args=[session.pk])
    return f"{url}?{urlencode(rule)}" if rule else url


def page(client, session, **rule) -> str:
    response = client.get(repeat_url(session, **rule), **EN)
    assert response.status_code == 200
    return response.content.decode()


def make_form(body) -> str:
    """The POST form of step 2, or ""."""
    found = re.search(r'<form method="post" class="repeat-make"[^>]*>.*?</form>', body, re.S)
    return found.group(0) if found else ""


def boxes(body) -> list[str]:
    return re.findall(r'<input type="checkbox" name="step"[^>]*>', body)


THREE_WEEKS = {"every": 1, "until": "2027-01-06"}


@pytest.mark.django_db
def test_anonymous_people_go_to_the_login_page(client, frozen):
    source = source_session()
    response = client.get(repeat_url(source))
    assert response.status_code == 302 and response.url.startswith(reverse("admin:login"))


@pytest.mark.django_db
@pytest.mark.parametrize(
    "codenames", [("view_session",), ("change_session",), ("add_session",)],
    ids=["viewer", "changer", "adder-without-view"],
)
def test_who_may_not_add_or_not_see_sessions_is_refused(client, frozen, codenames):
    source = source_session()
    client = staff(client, *codenames)
    assert client.get(repeat_url(source)).status_code == 403
    assert client.get(repeat_url(source, **THREE_WEEKS)).status_code == 403
    assert client.get(reverse("admin:signups_session_repeat", args=[source.pk + 1000])).status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize("codename", ["view_session", "change_session"])
def test_who_may_add_and_see_sessions_may_repeat(client, frozen, codename):
    source = source_session()
    client = staff(client, "add_session", codename)
    assert "Spielgruppe Sonnenberg" in page(client, source)
    assert len(boxes(page(client, source, **THREE_WEEKS))) == 3


@pytest.mark.django_db
def test_a_missing_session_is_not_found(admin):
    source = source_session()
    assert admin.get(reverse("admin:signups_session_repeat", args=[source.pk + 1000])).status_code == 404


@pytest.mark.django_db
def test_the_page_answers_head_but_not_put(admin):
    source = source_session()
    assert admin.head(repeat_url(source)).status_code == 200
    assert admin.put(repeat_url(source)).status_code == 405


# --- the link (Ruling 1114) -----------------------------------------------------------

def repeat_link(session) -> str:
    return f'<li><a href="{repeat_url(session)}">Repeat</a></li>'


@pytest.mark.django_db
def test_the_change_page_offers_repeat_right_after_copy(admin):
    session = make_session(title="Spielgruppe", starts_at=NOW + timedelta(days=2))  # may be called off
    tools = object_tools(admin.get(change_url(session), **EN).content.decode())
    assert repeat_link(session) in tools
    order = [">Copy session<", ">Repeat<", "History", "Call off session"]  # the attendance list is the card's (Ruling 3122)
    assert [tools.index(word) for word in order] == sorted(tools.index(word) for word in order)
    assert "Copy session</a></li>\n" + repeat_link(session) in tools


@pytest.mark.django_db
def test_cancelled_and_example_sessions_offer_repeat_too(admin):
    source = source_session(cancelled_at=NOW - timedelta(days=3), is_example=True)
    assert repeat_link(source) in admin.get(change_url(source), **EN).content.decode()
    assert len(boxes(page(admin, source, **THREE_WEEKS))) == 3


@pytest.mark.django_db
def test_the_add_page_offers_no_repeat(admin):
    body = admin.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert ">Repeat</a>" not in body


@pytest.mark.django_db
def test_view_and_add_permission_see_repeat_on_the_read_only_page(client, frozen):
    source = source_session()
    body = staff(client, "view_session", "add_session").get(change_url(source), **EN).content.decode()
    assert repeat_link(source) in body


@pytest.mark.django_db
def test_without_add_permission_there_is_no_repeat(client, frozen):
    source = source_session()
    body = staff(client, "change_session").get(change_url(source), **EN).content.decode()
    assert ">Repeat</a>" not in body


# --- step 1: the rule (Rulings 1102, 1104, 1121) -------------------------------------

@pytest.mark.django_db
def test_step_one_asks_how_often_and_until_when(admin):
    source = source_session()
    body = page(admin, source)
    assert "<h1>Repeat “Spielgruppe Sonnenberg”</h1>" in body
    assert f"<h2>Wed, Dec. 9, 2026, 09:30{JOINED_DASH}11:00</h2>" in body
    rule = re.search(r'<form method="get" class="repeat-rule" novalidate>.*?</form>', body, re.S).group(0)
    assert "<legend>How often</legend>" in rule
    radios = re.findall(
        r'<label class="repeat-choice"><input type="radio" name="every" value="(\d)"'
        r"[^>]*?( checked)?>\s*([^<]+)</label>",
        rule,
    )
    assert radios == [("1", " checked", "Every week"), ("2", "", "Every two weeks"), ("4", "", "Every four weeks")]
    # Twelve weeks after today for an old session; a year after today at most (Ruling 1140a).
    assert '<label for="id_until">Until</label>' in rule
    assert re.search(r'<input type="date" name="until" value="2027-03-10" [^>]*max="2027-12-16"', rule)
    assert '<input type="submit" value="Show the dates" class="default">' in rule
    assert "csrfmiddlewaretoken" not in rule  # a GET: the browser's Back works (Ruling 1122)
    assert make_form(body) == "" and boxes(body) == []


@pytest.mark.django_db
def test_the_proposal_for_a_session_still_to_come_counts_from_its_day(admin):
    source = make_session(title="Spielgruppe", starts_at=zurich(2027, 1, 11, 9, 0))
    assert re.search(r'name="until" value="2027-04-05" [^>]*max="2028-01-11"', page(admin, source))


@pytest.mark.django_db
def test_the_breadcrumbs_lead_back_to_the_session(admin):
    source = source_session()
    body = page(admin, source)
    crumbs = re.search(r'<div class="breadcrumbs">(.*?)</div>', body, re.S).group(1)
    assert crumbs.index(reverse("admin:index")) < crumbs.index(reverse("admin:app_list", args=["signups"]))
    assert crumbs.index(reverse("admin:signups_session_changelist")) < crumbs.index(change_url(source))
    assert crumbs.rstrip().endswith("&rsaquo; Repeat")
    assert "Spielgruppe Sonnenberg (09.12.2026 09:30)" in crumbs


@pytest.mark.django_db
def test_the_page_escapes_the_title(admin):
    source = source_session(title="<b>Lantern</b> & co")
    body = page(admin, source, **THREE_WEEKS)
    assert "<b>Lantern</b>" not in body and "Repeat “&lt;b&gt;Lantern&lt;/b&gt; &amp; co”" in body


# --- step 2: the dates (Rulings 1104, 1105, 1116, 1120, 1123) --------------------------

@pytest.mark.django_db
def test_step_two_lists_the_dates_ticked_under_the_rule(admin):
    source = source_session()
    body = page(admin, source, every=1, until="2027-01-06")
    # The rule stays, to be changed; its button is no longer the default one.
    assert re.search(r'<input type="radio" name="every" value="1"[^>]*checked', body)
    assert re.search(r'<input type="date" name="until" value="2027-01-06"', body)
    assert '<input type="submit" value="Show the dates">' in body
    form = make_form(body)
    assert "csrfmiddlewaretoken" in form
    assert '<input type="hidden" name="every" value="1">' in form
    assert '<input type="hidden" name="until" value="2027-01-06">' in form
    assert "<legend>Dates</legend>" in form
    rows = re.findall(
        r'<label class="repeat-date"><input type="checkbox" name="step" value="(\d+)" checked> '
        r"<span>([^<]+)</span></label>",
        form,
    )
    assert rows == [
        ("2", f"Wed, Dec. 23, 2026, 09:30{JOINED_DASH}11:00"),
        ("3", f"Wed, Dec. 30, 2026, 09:30{JOINED_DASH}11:00"),
        ("4", f"Wed, Jan. 6, 2027, 09:30{JOINED_DASH}11:00"),
    ]
    assert '<input type="submit" value="Make the ticked sessions" class="default">' in form


@pytest.mark.django_db
def test_every_two_and_four_weeks(admin):
    source = source_session()
    two = page(admin, source, every=2, until="2027-01-20")
    assert re.findall(r'name="step" value="(\d+)"', two) == ["1", "2", "3"]
    assert "Wed, Dec. 23, 2026" in two and "Wed, Jan. 6, 2027" in two and "Wed, Jan. 20, 2027" in two
    assert "Dec. 30" not in two and "Jan. 13" not in two
    four = page(admin, source, every=4, until="2027-02-03")
    assert re.findall(r'name="step" value="(\d+)"', four) == ["1", "2"]


@pytest.mark.django_db
def test_the_dates_in_german(admin):
    source = source_session()
    body = admin.get(repeat_url(source, **THREE_WEEKS), **DE).content.decode()
    assert f"Mi, 23. Dezember 2026, 09:30{JOINED_DASH}11:00" in body
    assert f"Mi, 6. Januar 2027, 09:30{JOINED_DASH}11:00" in body


@pytest.mark.django_db
def test_a_session_over_midnight_shows_both_times(admin):
    source = make_session(title="Nachtwanderung", starts_at=zurich(2027, 1, 2, 23, 0), ends_at=zurich(2027, 1, 3, 1, 0))
    # The end names its day (Ruling 2927).
    assert f"Sat, Jan. 9, 2027, 23:00{JOINED_DASH}Sun\u00a001:00" in page(admin, source, every=1, until="2027-01-09")


@pytest.mark.django_db
def test_a_date_that_already_has_the_session_is_shown_unticked_and_disabled(admin):
    source = source_session()
    playgroup_on(2026, 12, 30)
    form = make_form(page(admin, source, **THREE_WEEKS))
    assert boxes(form) == [
        '<input type="checkbox" name="step" value="2" checked>',
        '<input type="checkbox" name="step" value="3" disabled>',
        '<input type="checkbox" name="step" value="4" checked>',
    ]
    assert f"Wed, Dec. 30, 2026, 09:30{JOINED_DASH}11:00 (already there)</span></label>" in form
    assert form.count("already there") == 1


@pytest.mark.django_db
def test_a_cancelled_one_another_title_or_another_time_takes_no_date(admin):
    source = source_session()
    cancelled = playgroup_on(2026, 12, 23)
    Session.objects.filter(pk=cancelled.pk).update(cancelled_at=NOW)
    make_session(title="Waldspielgruppe", starts_at=zurich(2026, 12, 30, 9, 30))
    make_session(title="Spielgruppe Sonnenberg", starts_at=zurich(2027, 1, 6, 14, 0))
    form = make_form(page(admin, source, **THREE_WEEKS))
    assert "already there" not in form and "disabled" not in form and len(boxes(form)) == 3


@pytest.mark.django_db
def test_the_dates_taken_cost_one_query_however_many(admin):
    source = source_session()
    page(admin, source, **THREE_WEEKS)  # warm the caches
    with CaptureQueriesContext(connection) as none_taken:
        page(admin, source, **THREE_WEEKS)
    for day in ((2026, 12, 23), (2026, 12, 30), (2027, 1, 6)):
        playgroup_on(*day)
    with CaptureQueriesContext(connection) as all_taken:
        body = page(admin, source, **THREE_WEEKS)
    assert body.count("(already there)") == 3
    assert len(all_taken.captured_queries) == len(none_taken.captured_queries)


@pytest.mark.django_db
def test_the_until_day_after_a_year_is_refused(admin):
    source = make_session(title="Spielgruppe", starts_at=zurich(2027, 1, 11, 9, 0))
    assert boxes(page(admin, source, every=1, until="2028-01-11"))  # the latest: fine
    body = page(admin, source, every=1, until="2028-01-12")
    assert "Up to one year after the session." in body
    assert make_form(body) == ""


@pytest.mark.django_db
def test_an_until_day_before_the_first_date_is_refused(admin):
    source = source_session()
    body = page(admin, source, every=4, until="2027-01-05")  # the first date is 6 January
    assert "No date fits. Choose a later day." in body and make_form(body) == ""
    body = page(admin, source, every=1, until="2026-12-01")
    assert "No date fits. Choose a later day." in body


@pytest.mark.django_db
@pytest.mark.parametrize(
    "rule",
    [{"every": 3, "until": "2027-01-06"}, {"every": "x", "until": "2027-01-06"}, {"until": "2027-01-06"},
     {"every": 1, "until": "6.1.2027"}, {"every": 1, "until": ""}, {"every": 1}],
    ids=["three", "word", "no-every", "swiss-date", "empty-until", "no-until"],
)
def test_a_rule_that_does_not_hold_shows_step_one_with_its_error(admin, rule):
    source = source_session()
    body = page(admin, source, **rule)
    assert 'class="errorlist' in body and make_form(body) == ""


# --- the look and the script (Rulings 1108, 1123) -------------------------------------

def style_of(body) -> str:
    return "".join(re.findall(r"<style>(.*?)</style>", body, re.S))


@pytest.mark.django_db
def test_every_choice_the_until_box_each_date_and_the_buttons_are_44_px(admin):
    source = source_session()
    css = style_of(page(admin, source, **THREE_WEEKS))
    assert (
        ".repeat-page .repeat-choice,.repeat-page .repeat-date"
        "{display:flex;align-items:center;gap:8px;min-block-size:44px"
    ) in css
    assert ".repeat-page input[type=date]{" in css and "min-height:44px" in css
    assert ".repeat-page .repeat-actions input{min-block-size:44px" in css


def script_of(body) -> str:
    return re.search(r'<script>(.*?)</script>', body[body.index('class="repeat-make"'):], re.S).group(1)


@pytest.mark.django_db
def test_the_buttons_words_come_from_the_page_one_for_each_count(admin):
    source = source_session()
    playgroup_on(2026, 12, 30)
    body = page(admin, source, **THREE_WEEKS)
    labels = re.search(r'<script id="repeat-make-labels" type="application/json">(.*?)</script>', body).group(1)
    assert json.loads(labels) == ["Make 0 sessions", "Make 1 session", "Make 2 sessions"]  # two free dates
    code = re.sub(r"//[^\n]*", "", script_of(body))
    assert not re.search(r"[A-Z][a-z]+ |session|Make|ticked", code), code
    assert "repeat-make-labels" in code


@pytest.mark.django_db
def test_the_buttons_words_in_german(admin):
    source = source_session()
    body = admin.get(repeat_url(source, **THREE_WEEKS), **DE).content.decode()
    labels = re.search(r'<script id="repeat-make-labels" type="application/json">(.*?)</script>', body).group(1)
    assert len(json.loads(labels)) == 4


# --- Make (Rulings 1106, 1107, 1112, 1113, 1117-1119) ----------------------------------

def make(client, session, *steps, every=1, until="2027-01-06", **headers):
    data = {"every": every, "until": until, "step": [str(step) for step in steps]}
    return client.post(repeat_url(session), data, **{**EN, **headers})


def made(source) -> list[Session]:
    return list(Session.objects.exclude(pk=source.pk).order_by("starts_at"))


def told(response) -> list[str]:
    return [str(message) for message in get_messages(response.wsgi_request)]


@pytest.mark.django_db
def test_make_makes_the_ticked_dates_and_goes_to_the_list(admin):
    source = source_session()
    response = make(admin, source, 2, 4)
    assert response.status_code == 303
    assert response.url == reverse("admin:signups_session_changelist") + "?q=Spielgruppe+Sonnenberg"
    copies = made(source)
    assert [(copy.starts_at, copy.ends_at) for copy in copies] == [
        (zurich(2026, 12, 23, 9, 30), zurich(2026, 12, 23, 11, 0)),
        (zurich(2027, 1, 6, 9, 30), zurich(2027, 1, 6, 11, 0)),
    ]
    assert told(response) == ["2 sessions made, from Wed, Dec. 23, 2026 to Wed, Jan. 6, 2027."]


@pytest.mark.django_db
def test_one_session_made_says_so(admin):
    source = source_session()
    response = make(admin, source, 3)
    assert told(response) == ["1 session made, on Wed, Dec. 30, 2026."]
    assert [copy.starts_at for copy in made(source)] == [zurich(2026, 12, 30, 9, 30)]


@pytest.mark.django_db
def test_the_message_in_german(admin):
    source = source_session()
    response = make(admin, source, 2, 3, **DE)
    assert "Mi, 23. Dezember 2026" in told(response)[0] and "Mi, 30. Dezember 2026" in told(response)[0]


@pytest.mark.django_db
def test_each_new_session_holds_what_a_copy_holds_and_nothing_else(admin):
    toddlers = Category.objects.create(name="Toddlers", order=1)
    family = Category.objects.create(name="Whole family", order=2)
    Category.objects.create(name="Parents", order=3)
    source = source_session(
        spotlight=True, cancelled_at=NOW - timedelta(days=1), cancel_reason="Snow", is_example=True,
    )
    source.categories.set([toddlers, family])
    make_signup(source)
    SessionNote.objects.create(session=source, text="Bring shoes", recipients=1)
    make(admin, source, 2, 3, 4)
    copies = made(source)
    assert len(copies) == 3
    for copy in copies:
        for name in session_admin.COPIED_FIELDS:
            assert getattr(copy, name) == getattr(source, name), name
        assert not copy.spotlight and copy.cancelled_at is None and copy.cancel_reason == ""
        assert not copy.is_example
        assert copy.public_id != source.public_id
        assert set(copy.categories.all()) == {toddlers, family}
        assert not copy.signups.exists() and not copy.notes.exists()
    assert len({copy.public_id for copy in copies}) == 3
    assert mail.outbox == []


@pytest.mark.django_db
def test_each_new_session_gets_the_picture_with_its_bytes_words_and_focus(admin):
    source = source_session()
    picture = make_picture(source, description="Children painting", focus="top")
    make(admin, source, 2, 3)
    for copy in made(source):
        own = SessionPicture.objects.get(session=copy)
        assert bytes(own.large) == bytes(picture.large) and bytes(own.small) == bytes(picture.small)
        assert (own.description, own.focus, own.width, own.small_width) == (
            "Children painting", "top", picture.width, picture.small_width,
        )
    assert SessionPicture.objects.count() == 3
    assert SessionPicture.objects.get(session=source).description == "Children painting"


@pytest.mark.django_db
def test_without_a_picture_none_is_made(admin):
    source = source_session()
    make(admin, source, 2, 3)
    assert SessionPicture.objects.count() == 0 and len(made(source)) == 2


@pytest.mark.django_db
def test_each_new_session_has_an_added_line_in_the_history(admin, admin_user, settings):
    settings.LANGUAGE_CODE = "en"  # the club's language, whatever the browser's (Ruling 1118)
    source = source_session()
    make(admin, source, 2, 3, **DE)
    entries = list(LogEntry.objects.order_by("object_id"))
    copies = made(source)
    assert [entry.object_id for entry in entries] == [str(copy.pk) for copy in copies]
    for entry, copy in zip(entries, copies, strict=True):
        assert entry.action_flag == ADDITION and entry.user_id == admin_user.pk
        assert entry.content_type == ContentType.objects.get_for_model(Session)
        assert entry.object_repr == str(copy)  # names the date
        assert entry.get_change_message() == "Repeated from “Spielgruppe Sonnenberg”"


@pytest.mark.django_db
def test_the_new_sessions_show_in_the_recent_actions(admin):
    source = source_session()
    make(admin, source, 2, 3, 4)
    body = admin.get(reverse("admin:index"), **EN).content.decode()
    for copy in made(source):
        assert reverse("admin:signups_session_change", args=[copy.pk]) in body


@pytest.mark.django_db
def test_a_second_make_makes_no_doubles(admin):
    source = source_session()
    assert make(admin, source, 2, 3).status_code == 303
    again = make(admin, source, 2, 3)
    assert again.status_code == 200 and len(made(source)) == 2
    body = again.content.decode()
    assert '<p class="errornote">These dates are already there.</p>' in body
    assert body.count("(already there)") == 2
    # Step 4 was left unticked, maybe on purpose: it stays so (Ruling 1142).
    assert boxes(make_form(body)) == [
        '<input type="checkbox" name="step" value="2" disabled>',
        '<input type="checkbox" name="step" value="3" disabled>',
        '<input type="checkbox" name="step" value="4">',
    ]
    assert LogEntry.objects.count() == 2


@pytest.mark.django_db
def test_a_date_taken_meanwhile_is_skipped_and_the_rest_made(admin):
    source = source_session()
    playgroup_on(2026, 12, 30)  # by a colleague, after the page was shown
    response = make(admin, source, 2, 3, 4)
    assert response.status_code == 303
    assert told(response) == ["2 sessions made, from Wed, Dec. 23, 2026 to Wed, Jan. 6, 2027."]
    assert Session.objects.filter(starts_at=zurich(2026, 12, 30, 9, 30)).count() == 1


@pytest.mark.django_db
def test_nothing_ticked_makes_nothing_and_asks_for_a_tick(admin):
    source = source_session()
    response = make(admin, source)
    assert response.status_code == 200 and made(source) == []
    body = response.content.decode()
    assert '<p class="errornote">Tick at least one date.</p>' in body
    assert len(boxes(make_form(body))) == 3


@pytest.mark.django_db
@pytest.mark.parametrize(
    "steps", [(1,), (5,), (2, 99), ("02",), (" 2",), ("x",), ("",), ("-2",)],
    ids=["gone-by", "after-until", "one-foreign", "leading-zero", "space", "word", "empty", "negative"],
)
def test_a_step_that_is_not_one_of_the_rules_dates_is_refused_as_a_whole(admin, steps):
    source = source_session()
    assert make(admin, source, *steps).status_code == 400
    assert made(source) == [] and LogEntry.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize(
    "rule",
    [{"every": 3}, {"every": ""}, {"until": "2027-12-17"}, {"until": "2026-12-20"}, {"until": "6.1.2027"}],
    ids=["three", "no-every", "too-late", "no-date-fits", "not-iso"],
)
def test_a_rule_that_does_not_hold_is_refused(admin, rule):
    source = source_session()
    assert make(admin, source, 2, **rule).status_code == 400
    assert made(source) == []


@pytest.mark.django_db
def test_a_ticked_date_twice_is_made_once(admin):
    source = source_session()
    assert make(admin, source, 3, 3, 2).status_code == 303
    assert [copy.starts_at for copy in made(source)] == [zurich(2026, 12, 23, 9, 30), zurich(2026, 12, 30, 9, 30)]


@pytest.mark.django_db
def test_every_two_weeks_is_made_from_its_own_steps(admin):
    source = source_session()
    assert make(admin, source, 1, 2, every=2, until="2027-01-06").status_code == 303
    assert [copy.starts_at for copy in made(source)] == [zurich(2026, 12, 23, 9, 30), zurich(2027, 1, 6, 9, 30)]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "codenames", [("view_session",), ("change_session",), ("add_session",)],
    ids=["viewer", "changer", "adder-without-view"],
)
def test_make_is_refused_to_who_may_not_add_or_not_see(client, frozen, codenames):
    source = source_session()
    assert make(staff(client, *codenames), source, 2).status_code == 403
    assert made(source) == []


@pytest.mark.django_db
def test_an_adder_who_sees_sessions_may_make(client, frozen):
    source = source_session()
    assert make(staff(client, "add_session", "view_session"), source, 2).status_code == 303
    assert len(made(source)) == 1


@pytest.mark.django_db
def test_make_needs_the_csrf_token(admin_user, frozen):
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    client.force_login(admin_user)
    source = source_session()
    assert make(client, source, 2).status_code == 403 and made(source) == []


@pytest.mark.django_db
def test_a_missing_session_is_not_found_on_make_either(admin):
    source = source_session()
    response = admin.post(
        reverse("admin:signups_session_repeat", args=[source.pk + 1000]),
        {"every": 1, "until": "2027-01-06", "step": 2},
    )
    assert response.status_code == 404


@pytest.mark.django_db(transaction=True)
def test_all_or_none(admin, monkeypatch):
    source = source_session()
    make_picture(source)
    copied = []
    real = session_admin._copy_picture

    def fail_on_the_second(*args, **kwargs):
        copied.append(1)
        if len(copied) == 2:
            raise RuntimeError("inside the transaction")
        return real(*args, **kwargs)

    monkeypatch.setattr(session_admin, "_copy_picture", fail_on_the_second)
    with pytest.raises(RuntimeError):
        make(admin, source, 2, 3, 4)
    assert made(source) == [] and SessionPicture.objects.count() == 1 and LogEntry.objects.count() == 0


def make_queries(client, source, steps, until) -> list[str]:
    with CaptureQueriesContext(connection) as ctx:
        assert make(client, source, *steps, until=until).status_code == 303
    return [query["sql"] for query in ctx.captured_queries]


@pytest.mark.django_db
def test_the_queries_grow_by_a_few_per_session(admin):
    source = source_session()
    make_picture(source)
    source.categories.set(
        [Category.objects.create(name="Toddlers", order=1), Category.objects.create(name="Parents", order=2)],
    )
    ContentType.objects.get_for_model(Session)
    page(admin, source, **THREE_WEEKS)  # warm the caches
    two = make_queries(admin, source, (2, 3), "2026-12-30")
    six = make_queries(admin, source, (4, 5, 6, 7, 8, 9), "2027-02-10")
    per_session, rest = divmod(len(six) - len(two), 4)
    assert rest == 0 and per_session <= 5, (len(two), len(six))
    for queries in (two, six):
        # The source's picture bytes are read once for the series (Ruling 1113).
        bytes_read = [sql for sql in queries if sql.startswith("SELECT") and '"signups_sessionpicture"."large"' in sql]
        assert len(bytes_read) == 1
        # One INSERT for the whole history (Ruling 1118).
        assert len([sql for sql in queries if 'INSERT INTO "django_admin_log"' in sql]) == 1
    assert len(made(source)) == 8


@pytest.mark.django_db
def test_a_cancelled_session_is_repeated_not_cancelled(admin):
    source = source_session(cancelled_at=NOW - timedelta(days=3), cancel_reason="Ill")
    assert make(admin, source, 2).status_code == 303
    (copy,) = made(source)
    assert copy.cancelled_at is None and copy.cancel_reason == ""


@pytest.mark.django_db
def test_the_search_after_make_finds_the_new_sessions(admin):
    source = source_session()
    response = make(admin, source, 2, 3)
    body = admin.get(response.url, **EN).content.decode()
    for copy in made(source):
        assert reverse("admin:signups_session_change", args=[copy.pk]) in body


# --- after the code review (Rulings 1142-1147) ------------------------------------------

@pytest.mark.django_db
def test_after_already_there_only_the_posted_steps_still_free_are_ticked(admin):
    # Steps 2 and 4 made, 3 left unticked for a holiday; a double click posts 2 and 4 again.
    source = source_session()
    assert make(admin, source, 2, 4).status_code == 303
    again = make(admin, source, 2, 4)
    assert boxes(make_form(again.content.decode())) == [
        '<input type="checkbox" name="step" value="2" disabled>',
        '<input type="checkbox" name="step" value="3">',
        '<input type="checkbox" name="step" value="4" disabled>',
    ]


@pytest.mark.django_db
def test_a_date_taken_meanwhile_keeps_the_other_posted_ticks(admin):
    # Ruling 1142: the page shown again after Make ticks what was posted, not every free date.
    source = source_session()
    playgroup_on(2026, 12, 30)
    playgroup_on(2027, 1, 6)
    again = make(admin, source, 3, 4)  # both taken meanwhile: nothing made
    assert boxes(make_form(again.content.decode())) == [
        '<input type="checkbox" name="step" value="2">',
        '<input type="checkbox" name="step" value="3" disabled>',
        '<input type="checkbox" name="step" value="4" disabled>',
    ]


@pytest.mark.django_db
def test_when_every_date_is_there_the_page_offers_no_make(admin):
    # Ruling 1143: the dates stay listed, each disabled, and the reason stands in for the button.
    source = source_session()
    for day in (23, 30):
        playgroup_on(2026, 12, day)
    playgroup_on(2027, 1, 6)
    body = page(admin, source, **THREE_WEEKS)
    form = make_form(body)
    assert boxes(form) == [f'<input type="checkbox" name="step" value="{k}" disabled>' for k in (2, 3, 4)]
    assert '<p class="errornote">These dates are already there.</p>' in form
    assert 'type="submit"' not in form
    assert "repeat-make-labels" not in body and "<script>" not in body[body.index('class="repeat-make"'):]
    # Step 1 still works, for a later until day.
    assert '<input type="submit" value="Show the dates">' in body


@pytest.mark.django_db
def test_with_a_free_date_the_page_says_nothing_of_the_kind(admin):
    source = source_session()
    playgroup_on(2026, 12, 30)
    body = page(admin, source, **THREE_WEEKS)
    assert "These dates are already there." not in body and "errornote" not in body


@pytest.mark.django_db
def test_the_page_posts_the_start_it_was_shown_with(admin):
    source = source_session()
    form = make_form(page(admin, source, **THREE_WEEKS))
    assert f'<input type="hidden" name="starts" value="{source.starts_at.isoformat()}">' in form
    assert 'autocomplete="off"' in form  # Ruling 1146


def make_from(client, source, shown, *steps):
    data = {**THREE_WEEKS, "starts": shown, "step": [str(step) for step in steps]}
    return client.post(repeat_url(source), data, **EN)


@pytest.mark.django_db
def test_make_with_the_start_shown_makes_as_before(admin):
    source = source_session()
    assert make_from(admin, source, source.starts_at.isoformat(), 2, 4).status_code == 303
    assert starts([(0, session.starts_at, None) for session in made(source)]) == ["2026-12-23 09:30", "2027-01-06 09:30"]


@pytest.mark.django_db
def test_a_start_changed_meanwhile_makes_nothing_and_shows_the_dates_again(admin):
    # Ruling 1145: step 3 left unticked meant 30 December; a colleague moves the session a
    # week on, so the same steps would mean other days.
    source = source_session()
    shown = source.starts_at.isoformat()
    Session.objects.filter(pk=source.pk).update(starts_at=source.starts_at + timedelta(weeks=1), ends_at=source.ends_at + timedelta(weeks=1))
    response = make_from(admin, source, shown, 2, 4)
    assert response.status_code == 200 and made(source) == [] and LogEntry.objects.count() == 0
    body = response.content.decode()
    assert '<p class="errornote">This session was changed in the meantime. Check the dates again.</p>' in body
    form = make_form(body)
    # The dates as they are now, none ticked, and the new start to post with them.
    # Now from 16 December, whose 09:30 is gone by: 23 and 30 December and 6 January are steps 1 to 3.
    assert re.findall(r'name="step" value="(\d+)"', form) == ["1", "2", "3"]
    assert not re.search(r'name="step" value="\d+" checked', form)
    moved = Session.objects.get(pk=source.pk).starts_at.isoformat()
    assert f'<input type="hidden" name="starts" value="{moved}">' in form
    assert make_from(admin, source, moved, *re.findall(r'name="step" value="(\d+)"', form)[:1]).status_code == 303


@pytest.mark.django_db
def test_a_change_meanwhile_that_breaks_the_rule_shows_step_one_with_the_warning(admin):
    source = source_session()
    shown = source.starts_at.isoformat()
    # Moved well into next year: 6 January is before its first date.
    later = zurich(2027, 3, 3, 9, 30)
    Session.objects.filter(pk=source.pk).update(starts_at=later, ends_at=later + timedelta(minutes=90))
    response = make_from(admin, source, shown, 2)
    assert response.status_code == 200 and made(source) == []
    body = response.content.decode()
    assert '<p class="errornote">This session was changed in the meantime. Check the dates again.</p>' in body
    assert 'class="repeat-make"' not in body and "No date fits." in body


@pytest.mark.django_db
@pytest.mark.parametrize("shown", ["", "yesterday", "2026-12-09T09:30:00", "2026-13-09T08:30:00+00:00"])
def test_a_start_that_is_not_the_sources_counts_as_changed(admin, shown):
    source = source_session()
    response = make_from(admin, source, shown, 2)
    assert response.status_code == 200 and made(source) == []
    assert "This session was changed in the meantime." in response.content.decode()


@pytest.mark.django_db
def test_the_start_in_another_zone_is_the_same_moment(admin):
    source = source_session()
    assert make_from(admin, source, source.starts_at.astimezone(ZURICH).isoformat(), 2).status_code == 303


@pytest.mark.django_db
def test_the_count_leaves_out_disabled_boxes_and_never_reads_past_its_words(admin):
    # Ruling 1146: a box the browser restored as ticked after Back is not posted.
    source = source_session()
    playgroup_on(2026, 12, 30)
    code = script_of(page(admin, source, **THREE_WEEKS))
    assert 'input[name=step]:checked:not(:disabled)' in code
    assert "Math.min(chosen, labels.length - 1)" in code


@pytest.mark.django_db
def test_make_locks_every_session_of_the_title_in_one_order(admin, monkeypatch):
    # Ruling 1147: on a database with row locks, repeating the original and a copy of it
    # at once would otherwise make doubles. SQLite takes the whole database instead.
    source = source_session()
    playgroup_on(2026, 12, 2)  # an earlier one of the same title
    make_session(title="Waldnachmittag")
    seen = []
    real = Session.objects.select_for_update

    def watched(*args, **kwargs):
        queryset = real(*args, **kwargs)
        seen.append(queryset)
        return queryset

    monkeypatch.setattr(Session.objects, "select_for_update", watched)
    with CaptureQueriesContext(connection) as ctx:
        assert make(admin, source, 2).status_code == 303
    assert len(seen) == 1
    # SQLite leaves FOR UPDATE out, so the lock's query is known by its shape: the source or
    # its title, in the order of the keys.
    (locking,) = [
        query["sql"] for query in ctx.captured_queries
        if ' OR "signups_session"."title" = ' in query["sql"] and query["sql"].endswith("ORDER BY 1 ASC")
    ]
    assert f'"signups_session"."id" = {source.pk}' in locking
    assert Session.objects.filter(title="Spielgruppe Sonnenberg").count() == 3
