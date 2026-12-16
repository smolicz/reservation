"""The migration that brings in `Category.name_key` (Ruling 291).

It runs the real migration backwards and forwards on the test database, so the data
step is tested with the tables as they were when it runs."""
import pytest
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from signups.models import Category

BEFORE = [("signups", "0010_sessionnote_outcome")]
AFTER = [("signups", "0011_category_name_key")]


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()  # what is applied now
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.fixture
def before():
    """The tables as they were before the migration; afterwards every migration again."""
    apps = migrate(BEFORE)
    try:
        yield apps
    finally:
        executor = MigrationExecutor(connection)
        migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_duplicates_are_kept_under_keys_of_their_own(before):
    Old = before.get_model("signups", "Category")
    Session = before.get_model("signups", "Session")
    first = Old.objects.create(name="Ältere Kinder", slug="altere-kinder")
    # SQLite's LOWER() folds only A-Z, so the old constraint let these in.
    lower = Old.objects.create(name="ältere kinder", slug="altere-kinder-2")
    spaced = Old.objects.create(name="Ältere  Kinder ", slug="altere-kinder-3")
    # A name that happens to look like a kept duplicate's key: it keeps its own.
    lookalike = Old.objects.create(name=f"ältere kinder#{lower.pk}", slug="lookalike")
    other = Old.objects.create(name="Babys", slug="babys", order=2)
    now = timezone.now()
    session = Session.objects.create(title="Turnen", place="Halle", starts_at=now, ends_at=now)
    session.categories.add(lower.pk)

    # The model as this migration left it: later ones add columns (round 35's colour).
    New = migrate(AFTER).get_model("signups", "Category")

    keys = dict(Category.objects.values_list("pk", "name_key"))
    assert keys == {
        first.pk: "ältere kinder",
        lower.pk: f"ältere kinder#{lower.pk}#",  # its plain "#<pk>" was a name already
        spaced.pk: f"ältere kinder#{spaced.pk}",
        lookalike.pk: f"ältere kinder#{lower.pk}",
        other.pk: "babys",
    }
    # No data is lost: names, slugs, order and the session's ticks stay as they were.
    assert list(Category.objects.order_by("pk").values_list("name", "slug", "order")) == [
        ("Ältere Kinder", "altere-kinder", 0), ("ältere kinder", "altere-kinder-2", 0),
        ("Ältere  Kinder ", "altere-kinder-3", 0), (f"ältere kinder#{lower.pk}", "lookalike", 0),
        ("Babys", "babys", 2),
    ]
    assert list(New.objects.get(pk=lower.pk).sessions.values_list("title", flat=True)) == ["Turnen"]
    # The key is unique now, and the old constraint is gone.
    with pytest.raises(IntegrityError), transaction.atomic():
        New.objects.create(name="ÄLTERE KINDER", name_key="ältere kinder", slug="altere-kinder-4")
    constraints = connection.introspection.get_constraints(connection.cursor(), "signups_category")
    assert "category_name_unique_ignoring_case" not in constraints


@pytest.mark.django_db(transaction=True)
def test_without_duplicates_every_key_is_the_folded_name(before):
    Old = before.get_model("signups", "Category")
    Old.objects.create(name="Groß und Klein", slug="gross-und-klein")
    Old.objects.create(name="Für Eltern", slug="fur-eltern")
    migrate(AFTER)
    assert sorted(Category.objects.values_list("name_key", flat=True)) == ["für eltern", "gross und klein"]
