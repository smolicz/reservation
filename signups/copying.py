"""Copying a session: when the copy starts and ends (Ruling 174 as amended by §8.4; 235, 238)."""
from collections.abc import Collection
from datetime import UTC, datetime, timedelta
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
