"""Round 85: a header in the second colour (Rulings 4001-4010; the builder check, 4021-4037, with
the main session's 4038-4040, binds; 4050a- in §4)."""
import importlib
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import set_appearance
from theming.look_code import look_code, read_look_code
from theming.models import Appearance, PlannedLook
from theming.plans import forget_plans
from theming.theme import Theme, current_theme, edge_of, header_of, preview_theme, theme_from

GOLD, NAVY = "#f2b705", "#1f4e8c"
# The default look, fifteen values (round 84).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled"}
EDGE_HELP = "Seen with the header in the club colour or the second colour."


# --- the value (Rulings 4001, 4002, 4022, 4036.12; plan task 1) --------------------------------

def test_the_header_has_a_third_value_after_the_club_colour():
    field = Appearance._meta.get_field("header")
    assert Appearance.Header.values == ["light", "colour", "second"]
    assert (field.max_length, field.default) == (10, "light")  # "second" fits: no length change
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == [
            ("light", "Light"), ("colour", "Club colour"), ("second", "Second colour")]


def test_the_edge_help_names_both_coloured_headers():
    with translation.override("en"):
        assert str(Appearance._meta.get_field("edge").help_text) == EDGE_HELP


def test_the_migration_alters_the_header_and_the_edges_help():
    migration = importlib.import_module("theming.migrations.0033_header_second").Migration
    assert migration.dependencies == [("theming", "0032_button_style")]
    operations = migration.operations
    assert [(type(op).__name__, op.model_name, op.name) for op in operations] == [
        ("AlterField", "appearance", "edge"), ("AlterField", "appearance", "header")]
    edge, header = (operation.field for operation in operations)
    assert edge.help_text == EDGE_HELP
    assert header.choices == [("light", "Light"), ("colour", "Club colour"), ("second", "Second colour")]
    assert (header.default, header.max_length) == ("light", 10)


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.parametrize("header,second,shown", [
    ("light", "", "light"), ("light", GOLD, "light"),
    ("colour", "", "colour"), ("colour", GOLD, "colour"),
    ("second", GOLD, "second"), ("second", NAVY.upper(), "second"),
    ("second", "", "colour"), ("second", "   ", "colour"),
    ("second", "gold", "colour"),  # unreadable: none, as for the date tile (Ruling 4022)
    ("dark", GOLD, "light"), ("", GOLD, "light"), ("Second", GOLD, "light"),  # unknown: light, as always
])
def test_the_effective_header(header, second, shown):
    assert header_of(Appearance(header=header, second_colour=second)) == shown
    assert theme_from(Appearance(header=header, second_colour=second)).header == shown


def test_the_theme_field_says_its_three_values():
    assert Theme.__dataclass_fields__["header"].default == "light"
    assert theme_from(Appearance()).header == "light"


@pytest.mark.django_db
def test_the_stored_value_is_kept_and_comes_back_with_a_second_colour():
    """Ruling 4002: never rewritten; without a second colour the pages show the club colour."""
    set_appearance(header="second", second_colour=NAVY)
    assert current_theme().header == "second"
    set_appearance(second_colour="")
    assert Appearance.objects.get().header == "second"
    assert current_theme().header == "colour"
    set_appearance(second_colour=GOLD)
    assert Appearance.objects.get().header == "second"
    assert current_theme().header == "second"


@pytest.mark.parametrize("second", [NAVY, ""])
@pytest.mark.parametrize("edge", ["curve", "slant", "wave"])
def test_the_second_header_wears_the_stored_edge(second, edge):
    """Ruling 1702: the shapes show with a coloured header, now either (4021.2)."""
    assert edge_of(Appearance(header="second", second_colour=second, edge=edge)) == edge
    assert theme_from(Appearance(header="second", second_colour=second, edge=edge)).edge == edge


def test_an_unknown_edge_under_the_second_header_is_straight():
    assert edge_of(Appearance(header="second", second_colour=NAVY, edge="zigzag")) == "straight"


@pytest.mark.django_db
def test_a_plan_applies_the_rule_to_its_own_look():
    """Ruling 4024: a planned look carries its own second colour, so the rule reads the plan's."""
    set_appearance(header="light", second_colour="")
    today = timezone.localdate()
    plan = PlannedLook.objects.create(name="Derby", starts_on=today, ends_on=today,
                                      **{**DEFAULT, "header": "second", "second_colour": NAVY})
    assert current_theme().header == "second"
    PlannedLook.objects.filter(pk=plan.pk).update(second_colour="")
    forget_plans()
    assert current_theme().header == "colour"
    assert PlannedLook.objects.get(pk=plan.pk).header == "second"


@pytest.mark.django_db
def test_a_preview_wears_the_rule_too():
    assert preview_theme({**DEFAULT, "header": "second", "second_colour": GOLD}).header == "second"
    assert preview_theme({**DEFAULT, "header": "second"}).header == "colour"


# --- the look code: no version bump (Ruling 4023) ----------------------------------------------

SECOND_CODE = "look3/1f6f5c/1f4e8c/plain/standard/same/soft/soft/none/second/none/list/standard/auto/wave/filled"


def test_a_code_holds_the_second_header_in_its_slot():
    look = {**DEFAULT, "header": "second", "second_colour": NAVY, "edge": "wave"}
    assert look_code(look) == SECOND_CODE
    assert read_look_code(SECOND_CODE) == look
    assert look_code(read_look_code(SECOND_CODE)) == SECOND_CODE


def test_a_code_with_the_second_header_and_no_second_colour_is_read_as_given():
    """Not an error: the stored value is kept everywhere and shown as the club colour (4023)."""
    code = SECOND_CODE.replace("/1f4e8c/", "/-/")
    look = read_look_code(code)
    assert (look["header"], look["second_colour"]) == ("second", "")
    assert look_code(look) == code


# --- the pages (Rulings 4021.3, 4036.3) --------------------------------------------------------

@pytest.mark.django_db
@pytest.mark.parametrize("second", [NAVY, ""])
def test_the_pages_draw_the_band_with_the_one_class(client, second):
    """No new class and no CSS change: the band hangs on site-header-colour and its variables."""
    set_appearance(header="second", second_colour=second, edge="wave", pattern="dots")
    html = client.get("/").content.decode()
    assert '<header class="site-header site-header-colour site-header-pattern-dots edge-wave"' in html


@pytest.mark.django_db
def test_the_light_header_has_no_class(client):
    set_appearance(header="light", second_colour=NAVY, edge="wave")
    html = client.get("/").content.decode()
    assert '<header class="site-header" style=' in html
