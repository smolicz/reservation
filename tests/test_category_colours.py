"""Round 35: a colour for each category (Rulings 408-437; §6 binds)."""
from io import StringIO

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.utils import translation

from signups.models import COLOUR_CHOICES, COLOUR_HEX, Category

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PALETTE = {  # Ruling 408: Okabe-Ito, without black
    "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73", "yellow": "#F0E442",
    "blue": "#0072B2", "red": "#D55E00", "purple": "#CC79A7",
}


# ---- The model (Rulings 408, 409, 431, 434) ----

def test_the_choices_in_order_with_no_colour_first():
    with translation.override("en"):
        assert [(key, str(label)) for key, label in COLOUR_CHOICES] == [
            ("", "No colour"), ("orange", "Orange"), ("sky", "Sky blue"), ("green", "Green"),
            ("yellow", "Yellow"), ("blue", "Blue"), ("red", "Red"), ("purple", "Purple"),
        ]


def test_the_hex_table_is_the_palette():
    assert COLOUR_HEX == PALETTE
    assert list(COLOUR_HEX) == [key for key, _label in COLOUR_CHOICES[1:]]


def test_the_field():
    field = Category._meta.get_field("colour")
    assert field.max_length == 10 and field.blank and field.default == ""
    assert field.choices == COLOUR_CHOICES
    with translation.override("en"):
        assert str(field.verbose_name) == "colour"


def test_no_colour_by_default():
    category = Category.objects.create(name="Toddlers")
    category.refresh_from_db()
    assert category.colour == "" and category.colour_hex == ""


@pytest.mark.parametrize("key", list(PALETTE))
def test_colour_hex_comes_from_the_table(key):
    category = Category.objects.create(name="Toddlers", colour=key)
    category.refresh_from_db()
    assert category.colour_hex == PALETTE[key]


@pytest.mark.parametrize("stored", ["teal", "ORANGE", "#ff0000", "red;x", " "])
def test_a_key_this_version_does_not_know_has_no_colour(stored):
    category = Category.objects.create(name="Toddlers")
    Category.objects.filter(pk=category.pk).update(colour=stored)
    category.refresh_from_db()
    assert category.colour_hex == ""


def test_the_migration_follows_the_name_key_one_only():
    loader = MigrationLoader(connection)
    migration = loader.get_migration("signups", "0012_category_colour")
    assert migration.dependencies == [("signups", "0011_category_name_key")]
    assert ("signups", "0012_category_colour") in loader.graph.leaf_nodes()


def test_the_migration_matches_the_model():
    call_command("makemigrations", "signups", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_the_migration_gives_existing_categories_no_colour():
    """Ruling 414: example categories already in a club's database are not coloured."""
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("signups", "0011_category_name_key")])
    try:
        Old = old.get_model("signups", "Category")
        Old.objects.create(name="Toddlers", slug="toddlers", name_key="toddlers", is_example=True)
        Old.objects.create(name="Crafts", slug="crafts", name_key="crafts", order=2)
        migrate([("signups", "0012_category_colour")])
        assert list(Category.objects.values_list("name", "colour")) == [("Toddlers", ""), ("Crafts", "")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
