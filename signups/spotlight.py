"""The session in the spotlight on the home page (Rulings 455-457, 468, 469).

Chosen from the rows the page lists anyway, so it costs no query."""


def pick_spotlight(rows, now):
    """``(spot, rest)``: the ``(session, places_left)`` row to show large, or None, and the
    rows for the list below.

    ``rows`` are the shown sessions in date order (after the category filter). The spot is
    the first ticked one that is not cancelled and has not started yet: one under way is
    closed for sign-ups (Ruling 468). When the spot is also the list's first row the list
    leaves it out, so the same card never shows twice in a row; otherwise the list stays
    whole, as the full programme (Ruling 457)."""
    spot = next(
        (
            row for row in rows
            if row[0].spotlight and not row[0].is_cancelled and row[0].starts_at > now
        ),
        None,
    )
    if spot is not None and spot is rows[0]:
        return spot, rows[1:]
    return spot, rows
