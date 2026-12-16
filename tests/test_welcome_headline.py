"""Round 71: a welcome that speaks up (Rulings 2701-2712; the builder check, 2721-2733, binds;
2750a- in §6)."""
import importlib
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import translation

from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "Style of the welcome text"
HELP = ("With “First line as a headline”, the first line of the welcome text is shown large, in the font "
        "for headings; the lines after it follow in the usual size. A short first line works best.")
CHOICES = [("plain", "Plain text"), ("headline", "First line as a headline")]
STYLES = ("plain", "headline")


# --- the field (Rulings 2701, 2702, 2728, 2729; plan task 1) -------------------------------------

def test_the_field_is_a_choice_of_two_that_starts_plain():
    field = Appearance._meta.get_field("welcome_style")
    assert field.get_internal_type() == "CharField" and field.max_length == 8
    assert field.default == "plain" == Appearance.WelcomeStyle.PLAIN
    assert Appearance.WelcomeStyle.HEADLINE == "headline"
    assert Appearance.WelcomeStyle.values == list(STYLES)
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert [(value, str(label)) for value, label in Appearance.WelcomeStyle.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
    assert Appearance.load().welcome_style == "plain"


def test_the_field_follows_the_cover_tint_in_the_model():
    """Ruling 2750a: with the other choices of how the home page shows the club's content."""
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("welcome_style") == names.index("cover_tint") + 1


def test_the_migration_adds_the_one_field_after_round_67():
    migration = importlib.import_module("theming.migrations.0028_welcome_style").Migration
    assert migration.dependencies == [("theming", "0027_background_paper")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "welcome_style")
    assert (operation.field.default, operation.field.max_length) == ("plain", 8)
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)
    assert operation.field.choices == CHOICES


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_it_is_not_part_of_the_look():
    """Rulings 2702, 2729: like how the cover sits and its colours, it depends on the text."""
    assert "welcome_style" not in LOOK and len(LOOK) == 14
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "welcome_style" not in [field.name for field in model._meta.get_fields()]


def test_the_look_scripts_do_not_name_it():
    for name in ("look-mix.js", "look-code.js"):  # «Try a new look» and the look code
        script = (ROOT / "theming/static/theming" / name).read_text(encoding="utf-8")
        assert "welcome" not in script, name
