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


# --- the theme and the split (Rulings 2703, 2723; plan task 2) -----------------------------------

from django.utils import timezone  # noqa: E402

from tests.test_appearance_admin import set_appearance  # noqa: E402
from theming.theme import Theme, current_theme, preview_theme, theme_from, welcome_style_of  # noqa: E402

LONG = "x" * 91  # one more than the 90 a headline keeps its large size for (Ruling 2705)


def words(text, style="headline"):
    return theme_from(Appearance(welcome_text=text, welcome_style=style)).welcome_words


@pytest.mark.parametrize("stored, effective", [
    ("plain", "plain"), ("headline", "headline"),
    ("", "plain"), ("HEADLINE", "plain"), (" headline", "plain"), ("big", "plain"),  # written outside the form
])
def test_the_style_the_page_shows(stored, effective):
    assert welcome_style_of(Appearance(welcome_style=stored)) == effective
    assert theme_from(Appearance(welcome_style=stored, welcome_text="Hello")).welcome_style == effective


def test_the_theme_carries_it_plain_by_default():
    assert Theme.__dataclass_fields__["welcome_style"].default == "plain"
    assert theme_from(Appearance()).welcome_style == "plain"
    assert current_theme().welcome_style == "plain"
    set_appearance(welcome_style="headline")
    assert current_theme().welcome_style == "headline"


@pytest.mark.parametrize("text, expected", [
    ("Willkommen!", ("Willkommen!", "", False)),  # no break: all first line
    ("Willkommen!\nWir basteln jeden Mittwoch.", ("Willkommen!", "Wir basteln jeden Mittwoch.", False)),
    ("Willkommen!\r\nWir basteln jeden Mittwoch.", ("Willkommen!", "Wir basteln jeden Mittwoch.", False)),
    ("Willkommen!\rWir basteln.", ("Willkommen!", "Wir basteln.", False)),  # an old Mac's line end
    # The rest keeps its own breaks, a blank line included; both parts are stripped.
    ("  Hallo  \n\nZeile eins\nZeile zwei\n\nZeile vier  \n", ("Hallo", "Zeile eins\nZeile zwei\n\nZeile vier", False)),
    ("Hallo\r\nZeile eins\r\nZeile zwei", ("Hallo", "Zeile eins\nZeile zwei", False)),
    ("Hallo\n   \n", ("Hallo", "", False)),  # a rest of blanks is none
    ("x" * 90 + "\nrest", ("x" * 90, "rest", False)),
    (LONG + "\nrest", (LONG, "rest", True)),
    (LONG, (LONG, "", True)),
    (" " + "x" * 90 + " \nrest", ("x" * 90, "rest", False)),  # counted once stripped
])
def test_the_split(text, expected):
    assert words(text) == expected


@pytest.mark.parametrize("text", ["\nHallo", "   \nHallo", "\r\nHallo\nmehr", "", "   "])
def test_no_first_line_no_headline(text):
    """Ruling 2703: a text that starts with a blank line shows plain (the form strips it, so only
    a row written elsewhere); no text, nothing."""
    assert words(text) is None


@pytest.mark.parametrize("text", ["Willkommen!", "Willkommen!\nmehr", LONG])
def test_plain_or_unknown_never_splits(text):
    assert words(text, "plain") is None
    assert words(text, "big") is None


def test_a_planned_look_and_a_previewed_look_keep_the_saved_style():
    """Ruling 2702: not a look, so neither a plan nor a look code's preview sets it aside."""
    set_appearance(welcome_style="headline", welcome_text="Hallo\nmehr")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards", accent="#aa3300")
    theme = current_theme()
    assert theme.layout == "cards" and theme.welcome_words == ("Hallo", "mehr", False)
    look = {name: getattr(Appearance.load(), name) for name in LOOK} | {"layout": "list"}
    assert preview_theme(look).welcome_style == "headline"
