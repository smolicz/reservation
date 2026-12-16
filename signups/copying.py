"""Copying a session: when the copy starts (Ruling 174, as amended by §8.4)."""
from datetime import UTC, datetime, timedelta

from django.utils import timezone


def next_start(source_start: datetime, now: datetime) -> datetime:
    """The source's start moved on by whole weeks: the first such start after `now`.

    Always at least one week, so a session still to come gives next week's. The weeks
    are added to the local wall time, so 10:00 stays 10:00 across a change to or from
    summer time."""
    local = timezone.localtime(source_start).replace(tzinfo=None)
    elapsed = timezone.localtime(now).replace(tzinfo=None) - local
    weeks = max(1, elapsed.days // 7)
    while (start := _moment(local + timedelta(weeks=weeks))) <= now:
        weeks += 1
    return start


def _moment(wall_time: datetime) -> datetime:
    """The moment a local wall time stands for, in UTC like the database's values.

    A wall time the clocks skip in spring becomes the hour after, without an error;
    left in local time it would reach the form as a time that does not exist."""
    return timezone.make_aware(wall_time).astimezone(UTC)
