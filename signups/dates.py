"""Dates on one card (round 63, Rulings 1901-1914).

Upcoming sessions *of a kind* share one card on the home page, the further dates as small
chips under it; a session's page offers its kind's other dates. Nothing is stored: the
kinds are formed in Python from the ``(session, places_left)`` rows a page loads anyway,
so they cost no query (Ruling 1909)."""
from django.utils import timezone

LEAST = 3  # three dates or more share a card; two stay two cards (Ruling 1901)
PAGE_DATES = 4  # «Other dates» on a session's page, one row (Rulings 1905, 3423)


def kind_key(session) -> tuple:
    """What dates of a kind share (Rulings 1901, 1925): the title and the place, trimmed and
    without case; the fee text, trimmed; the local start and end time of day, so a 09:00
    afternoon stays together across the change to summer time; the set of category ids,
    from the prefetch. The limit, the picture and the description may differ.

    An example is never of a kind with a real session (Ruling 1962): **Copy** and **Repeat**
    leave the flag behind, so their copies of a demo session would match it."""
    return (
        session.title.strip().casefold(),
        session.place.strip().casefold(),
        session.fee_text.strip(),
        timezone.localtime(session.starts_at).time(),
        timezone.localtime(session.ends_at).time(),
        frozenset(category.pk for category in session.categories.all()),
        session.is_example,
    )


def _kinds(rows, least) -> list:
    """The kinds of ``least`` or more dates in ``rows``, each its rows in the list's order."""
    found = {}
    for row in rows:
        found.setdefault(kind_key(row[0]), []).append(row)
    return [same for same in found.values() if len(same) >= least]


def firsts(rows, least=LEAST) -> list:
    """``rows`` with only the first date of each kind of ``least`` or more."""
    later = {row[0].pk for same in _kinds(rows, least) for row in same[1:]}
    return [row for row in rows if row[0].pk not in later]


def firsts_with_room(rows, least=LEAST) -> list:
    """``rows`` with one date of each kind of ``least`` or more, for «More sessions» (Ruling
    3552a): its first with a place left, else its first. ``rows`` are of sessions that have
    not started, so ``places_left`` None means no maximum: room."""
    passed = set()
    for same in _kinds(rows, least):
        shown = next((row for row in same if row[1] != 0), same[0])
        passed.update(row[0].pk for row in same if row is not shown)
    return [row for row in rows if row[0].pk not in passed]


def gather(rows, least=LEAST) -> list:
    """The rows that keep a card, in order (Ruling 1902). The first date of each kind of
    ``least`` or more keeps its card and gets ``more_dates``: the kind's further rows, in
    order, still ``(session, places_left)`` pairs (Ruling 1909). Any other card gets no
    attribute."""
    for same in _kinds(rows, least):
        same[0][0].more_dates = same[1:]
    return firsts(rows, least)


def other_dates(session, rows, now, least=LEAST, most=PAGE_DATES) -> tuple[list, list]:
    """A session page's «Other dates» (Ruling 1905) from the home page's ``rows``:
    ``(shown, every)``.

    Only for a page whose session is in the list and has not started (so never one under
    way, over or cancelled), of a kind with ``least - 1`` or more other dates not started.
    ``shown`` holds at most ``most``, in date order: the ones that follow it first, then
    the nearest before (Ruling 1950f). ``every`` holds all of them, in date order: «More
    sessions» leaves them all out (Ruling 1961), and with more than ``most`` the page
    offers them behind «All N dates» (Ruling 1963)."""
    at = next((n for n, row in enumerate(rows) if row[0].pk == session.pk), None)
    if at is None or rows[at][0].has_started(now):
        return [], []
    key = kind_key(rows[at][0])  # the list's own copy, with its categories prefetched

    def same(part):
        return [row for row in part if not row[0].has_started(now) and kind_key(row[0]) == key]

    before, after = same(rows[:at]), same(rows[at + 1:])
    if len(before) + len(after) < least - 1:
        return [], []
    shown = after[:most]
    room = most - len(shown)
    if room:
        shown = before[-room:] + shown
    return shown, before + after
