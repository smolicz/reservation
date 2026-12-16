"""Copying a session: when the copy starts and ends (Ruling 174 as amended by §8.4; 235, 238),
and when a series of copies does (round 55, Rulings 1102, 1103, 1111, 1121)."""
from collections.abc import Collection
from datetime import UTC, date, datetime, timedelta
from typing import NamedTuple

from django.utils import timezone


class CopyDates(NamedTuple):
    starts_at: datetime
    ends_at: datetime
    # The start the copy would have had, had the same session not been there already.
    taken: datetime | None


def next_start(source_start: datetime, now: datetime, taken: Collection[datetime] = ()) -> datetime:
    """The source's start moved on by whole weeks: the first such start after `now`.

    Always at least one week, so a session still to come gives next week's. The weeks
    are added to the local wall time, so 10:00 stays 10:00 across a change to or from
    summer time. A start in `taken` (the same session exists then) is skipped."""
    return _moved(source_start, _weeks_on(source_start, now, taken))


def copy_dates(
    source_start: datetime, source_end: datetime, now: datetime, taken: Collection[datetime] = (),
) -> CopyDates:
    """Start and end of a copy, and the start skipped because it is taken, if one was.

    The end moves on by the same weeks of the wall clock as the start, so a weekend
    from Friday 17:00 to Sunday 15:00 still ends at 15:00 when one of the two weekends
    has the night the clocks change (Ruling 238)."""
    weeks = _weeks_on(source_start, now, taken)
    start, end = _moved(source_start, weeks), _moved(source_end, weeks)
    if end <= start:
        # Only a source within the hour the clocks go back can end "before" it starts.
        end = start + (source_end - source_start)
    first = _weeks_on(source_start, now)
    return CopyDates(start, end, _moved(source_start, first) if first != weeks else None)


# A series reaches at most a year ahead: 52 weeks (Ruling 1103).
MAX_DATES = 52


def series_dates(
    source_start: datetime, source_end: datetime, step_weeks: int, until_day: date, now: datetime,
) -> list[tuple[int, datetime, datetime]]:
    """The dates of a series: step k is the source moved on by k × `step_weeks` weeks of the
    wall clock, for k = 1, 2, …, while its start's local day is on or before `until_day`.

    Each step is moved from the source itself, never from the step before: a start the
    clocks skip in spring moves that week only. A step whose start is not after `now` is
    left out, so an old session gives only dates still to come, numbered from itself
    (Ruling 1111). The end moves by the same weeks, as for a copy (Ruling 238)."""
    length = source_end - source_start
    gone = (_wall(now) - _wall(source_start)).days // (7 * step_weeks)
    dates = []
    k = max(1, gone)  # every step before this one is over a week ago
    while timezone.localdate(start := _moved(source_start, k * step_weeks)) <= until_day:
        if start > now:
            end = _moved(source_end, k * step_weeks)
            dates.append((k, start, end if end > start else start + length))
        k += 1
    return dates


def until_bounds(source_start: datetime, today: date, now: datetime | None = None) -> tuple[date, date]:
    """The latest until day a series may have, and the one the page proposes.

    Both count from the session's day, or from today for an old session: twelve weeks
    for the proposal (a school term), 365 days at most (no `replace(year=…)`, which
    fails on 29 February). For an old session the latest also stays before the 53rd
    weekly day from today on, so that a year never holds more than 52 dates (Ruling 1140a).
    Given `now`, a first date whose time today is gone by counts from next week, so that
    such a session still gets its 52 (Ruling 1144). The latest only moves later as the day
    goes on: a day a page offered in the morning still holds for Make in the afternoon."""
    day = timezone.localdate(source_start)
    base = max(day, today)
    weeks = max(1, -(-(today - day).days // 7))  # its weekday, from today on
    if now is not None and _moved(source_start, weeks) <= now:
        weeks += 1
    first = day + timedelta(weeks=weeks)
    latest = min(base + timedelta(days=365), first + timedelta(weeks=MAX_DATES, days=-1))
    return latest, base + timedelta(weeks=12)


def _weeks_on(source_start: datetime, now: datetime, taken: Collection[datetime] = ()) -> int:
    local = _wall(source_start)
    weeks = max(1, (_wall(now) - local).days // 7)
    while (start := _moved(source_start, weeks)) <= now or start in taken:
        weeks += 1
    return weeks


def _wall(moment: datetime) -> datetime:
    """The local wall time of a moment, without its zone, so adding days keeps the clock."""
    return timezone.localtime(moment).replace(tzinfo=None)


def _moved(moment: datetime, weeks: int) -> datetime:
    """The moment whose local wall time is `weeks` weeks after `moment`'s, in UTC like the
    database's values.

    A wall time the clocks skip in spring becomes the hour after, without an error;
    left in local time it would reach the form as a time that does not exist."""
    return timezone.make_aware(_wall(moment) + timedelta(weeks=weeks)).astimezone(UTC)
