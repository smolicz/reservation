"""The home page's row of categories and the list it filters (Rulings 223-228, §8.2, §8.3).

The home page always loads every coming session, with their categories prefetched; the
row and the filter are worked out here from those, in Python, so neither costs a query."""
import re

from signups.attendance import name_key as folded
from signups.models import Category

# What `slugify` can make: anything else cannot be a category's slug, and is not looked up.
_SLUG = re.compile(r"[-a-zA-Z0-9_]{1,50}")


def _row_order(category) -> tuple:
    # A database sorts names by code ("Zoo" before "basteln" before "ältere"); people read
    # "ä" as "a" and "B" as "b" (Ruling 296).
    return (category.order, folded(category.name), category.pk)


def in_shown_order(categories) -> list[Category]:
    """The categories in the order the home page's row and the labels show them.

    Sorted here, so a prefetched list costs no query."""
    return sorted(categories, key=_row_order)


# A card or a row draws its session's first three labels, then «+N» for the rest; the facts
# draw them all. The labels' template and the views that link signs.css both take this count
# through `drawn_labels`, so the link cannot drift from what is drawn (Ruling 2062).
CARD_LABELS = 3


def drawn_labels(categories, card: bool = False) -> list[Category]:
    """The categories a session's labels draw, in the order pages show them: every one, or on
    a card or row the first CARD_LABELS. From the loaded list, so it costs no query."""
    ordered = in_shown_order(categories)
    return ordered[:CARD_LABELS] if card else ordered


def any_mark(*groups) -> bool:
    """Whether a category in these groups has a sign or a colour: a page that shows one links
    signs.css (Ruling 2024), whose rules size the sign and drop the «·» before a sign or a
    colour's dot (Rulings 2067, 2068). The keys the labels draw, never the stored values: an
    unknown sign or colour draws nothing. From categories loaded already, so it costs no query."""
    return any(category.sign_key or category.colour_hex for group in groups for category in group)


def category_for_feed(slug: str) -> Category | None:
    """The category a calendar address names, or None for none (Ruling 382)."""
    if not _SLUG.fullmatch(slug):
        return None
    return Category.objects.filter(slug=slug).first()


def in_use(sessions) -> list[Category]:
    """The categories the listed ``(session, places_left)`` rows use, once each, in order."""
    found = {}
    for session, _places_left in sessions:
        for category in session.categories.all():
            found.setdefault(category.pk, category)
    return in_shown_order(found.values())


def home_filter(sessions, slug: str) -> dict:
    """The home page's ``sessions``, the ``categories`` for the row and the ``chosen_category``.

    Under two categories in use there is no row and ``slug`` is ignored. A category in use
    keeps only its sessions; one that exists but has none gives an empty list (the page says
    so) and keeps its chip, chosen; any other value shows everything with "All" chosen."""
    categories = in_use(sessions)
    if len(categories) < 2:
        return {"sessions": sessions, "categories": [], "chosen_category": None}
    chosen = next((category for category in categories if category.slug == slug), None)
    if chosen is not None:
        sessions = [
            row for row in sessions
            if any(category.pk == chosen.pk for category in row[0].categories.all())
        ]
    elif _SLUG.fullmatch(slug):
        chosen = Category.objects.filter(slug=slug).first()
        if chosen is not None:
            sessions = []
            categories = in_shown_order([*categories, chosen])
    return {"sessions": sessions, "categories": categories, "chosen_category": chosen}
