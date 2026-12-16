"""Repeating a session: every one, two or four weeks until a day (round 55, Rulings 1101-1125)."""
from datetime import UTC, date, datetime, timedelta

import pytest

from signups.copying import series_dates, until_bounds
from tests.test_copy_session import NOW, ZURICH, zurich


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
    latest, _default = until_bounds(start, TODAY)
    assert TODAY + timedelta(days=362) <= latest <= TODAY + timedelta(days=365)
    dates = series_dates(start, start + timedelta(hours=1), 1, latest, NOW)
    assert len(dates) in (51, 52)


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
