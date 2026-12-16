"""Round 40: always dark, and print is always light (Rulings 528-545; §6 binds)."""
import importlib
import re
from io import StringIO

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.models import Appearance
from theming.theme import Theme, current_theme, theme_from

pytestmark = pytest.mark.django_db
HELP = (
    "Phones and computers set to dark mode get a dark version of the pages. "
    "Choose “Always light” if your logo or cover picture does not suit a dark page, "
    "or “Always dark” if the club's look is dark (your logo must then read on a dark "
    "background)."
)


@pytest.fixture(autouse=True)
def _fresh():
    cache.clear()


# --- the choice and the migration (Rulings 528, 544, 545) --------------------------------------

def test_always_dark_is_the_third_choice():
    field = Appearance._meta.get_field("dark_mode")
    assert Appearance.DarkMode.ON == "on"
    assert Appearance.DarkMode.values == ["auto", "off", "on"]
    assert field.max_length == 4 and field.default == "auto"
    with translation.override("en"):
        assert [str(label) for label in Appearance.DarkMode.labels] == [
            "Follow the device", "Always light", "Always dark"]


def test_the_help_names_always_dark_and_the_logo():
    with translation.override("en"):
        assert str(Appearance._meta.get_field("dark_mode").help_text) == HELP


def test_the_migration_alters_only_the_choice_and_its_help():
    migration = importlib.import_module("theming.migrations.0017_always_dark").Migration
    assert migration.dependencies == [("theming", "0016_notice")]
    [operation] = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AlterField", "appearance", "dark_mode")
    assert operation.field.choices == [
        ("auto", "Follow the device"), ("off", "Always light"), ("on", "Always dark")]
    assert operation.field.help_text == HELP
    assert operation.field.max_length == 4


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_the_editor_offers_and_saves_always_dark(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    select = re.search(r'<select name="dark_mode".*?</select>', html, re.S).group(0)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == [
        ("auto", "Follow the device"), ("off", "Always light"), ("on", "Always dark")]
    assert HELP in html
    response = admin_client.post(CHANGE_URL, form_data(dark_mode="on"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().dark_mode == "on"


# --- the Theme (Rulings 529, 538) --------------------------------------------------------------

@pytest.mark.parametrize("stored, mode", [
    ("auto", "auto"), ("off", "light"), ("on", "dark"), ("bogus", "auto"), ("", "auto"),
])
def test_the_theme_says_which_mode_the_pages_show(stored, mode):
    assert theme_from(Appearance(dark_mode=stored)).mode == mode


def test_one_value_never_a_pair_of_flags():
    assert "mode" in Theme.__dataclass_fields__
    assert "dark_mode" not in Theme.__dataclass_fields__
    assert Theme.__dataclass_fields__["mode"].default == "auto"


def test_the_saved_choice_reaches_the_current_theme():
    set_appearance(dark_mode="on")
    assert current_theme().mode == "dark"
