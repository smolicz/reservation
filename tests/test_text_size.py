"""Round 30: larger text (Rulings 337-344, §8)."""
import importlib

import pytest
from django.utils import timezone, translation

from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
HELP = ("Larger makes all text on the members' pages about an eighth bigger, for clubs with many "
        "older members. Members can still zoom further in their browser.")
# The look as test_earlier_looks keeps it.
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "header": "light", "pattern": "none",
        "layout": "list", "text_size": "standard", "dark_mode": "auto"}


@pytest.fixture(autouse=True)
def appearance():
    return Appearance.load()


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


# --- the field (Ruling 337, §8.7) --------------------------------------------------------

def test_the_field_offers_standard_and_larger():
    field = Appearance._meta.get_field("text_size")
    assert (field.max_length, field.default) == (10, "standard")
    assert Appearance.TextSize.values == ["standard", "larger"]
    assert [value for value, _label in field.choices] == ["standard", "larger"]
    with translation.override("en"):
        assert str(field.verbose_name) == "Text size"
        assert str(field.help_text) == HELP
        assert [str(label) for label in Appearance.TextSize.labels] == ["Standard", "Larger"]
    assert Appearance.load().text_size == "standard"


def test_an_earlier_look_has_the_field_without_choices():
    field = EarlierLook._meta.get_field("text_size")
    assert (field.max_length, field.default) == (10, "standard") and not field.choices
    assert EarlierLook.objects.create(used_until=timezone.now()).text_size == "standard"


def test_the_migration_follows_the_heading_font():
    migration = importlib.import_module("theming.migrations.0012_text_size").Migration
    assert migration.dependencies == [("theming", "0011_heading_font")]
    added = {(op.model_name, op.name) for op in migration.operations}
    assert added == {("appearance", "text_size"), ("earlierlook", "text_size")}
    assert all(op.field.default == "standard" for op in migration.operations)


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_standard():
    """The real migration, backwards and forwards: older rows get "standard"."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0011_heading_font")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, layout="cards")
        old.get_model("theming", "EarlierLook").objects.create(layout="cards", used_until=timezone.now())
        migrate([("theming", "0012_text_size")])
        assert list(Appearance.objects.values_list("layout", "text_size")) == [("cards", "standard")]
        assert list(EarlierLook.objects.values_list("layout", "text_size")) == [("cards", "standard")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- the look (Ruling 341, §8.7) ---------------------------------------------------------

def test_the_text_size_is_part_of_the_look_right_after_the_layout():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "header", "pattern", "layout", "text_size", "dark_mode")
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


def test_an_earlier_look_keeps_its_text_size():
    now = timezone.now()
    record_earlier_look({**BASE, "text_size": "larger"}, BASE, now)
    assert list(EarlierLook.objects.values_list("text_size", flat=True)) == ["larger"]
    # Back to Larger: the Standard look is kept, the Larger entry is current and dropped.
    record_earlier_look(BASE, {**BASE, "text_size": "larger"}, now)
    assert list(EarlierLook.objects.values_list("text_size", flat=True)) == ["standard"]


def test_a_text_size_change_alone_is_a_change_of_look():
    from theming.admin import _look_changed

    assert _look_changed(BASE, {**BASE, "text_size": "larger"})
    assert not _look_changed(BASE, dict(BASE))
