"""The home page's row of categories and the list it filters (Rulings 223-228, §8.2, §8.3).

The home page always loads every coming session, with their categories prefetched; the
row and the filter are worked out here from those, in Python, so neither costs a query."""
import re

from signups.models import Category

# What `slugify` can make: anything else cannot be a category's slug, and is not looked up.
_SLUG = re.compile(r"[-a-zA-Z0-9_]{1,50}")


def _row_order(category) -> tuple:
    return (category.order, category.name, category.pk)  # the model's ordering


def in_use(sessions) -> list[Category]:
    """The categories the listed ``(session, places_left)`` rows use, once each, in order."""
    found = {}
    for session, _places_left in sessions:
        for category in session.categories.all():
            found.setdefault(category.pk, category)
    return sorted(found.values(), key=_row_order)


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
            categories = sorted([*categories, chosen], key=_row_order)
    return {"sessions": sessions, "categories": categories, "chosen_category": chosen}
