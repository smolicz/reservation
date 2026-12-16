"""Round 61: an edge for the header (Rulings 1701-1716; the builder check, 1721-1746, binds;
1750a- in §4)."""
import importlib
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import record_earlier_look
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.plans import make_plan
from theming.theme import Theme, current_theme, preview_theme, theme_from

LABEL = "Edge of the header"
HELP = "Seen with the header in the club colour."  # Ruling 1745: pinned, full stop included
CHOICES = [("straight", "Straight"), ("curve", "Curve"), ("slant", "Slant"), ("wave", "Wave")]
SHAPES = ("curve", "slant", "wave")
# The default look, fourteen values (Ruling 1708).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight"}


# --- the field (Rulings 1701, 1709, 1715, 1724; plan task 1) -----------------------------------

def test_the_field_is_a_choice_of_four_that_starts_straight():
    field = Appearance._meta.get_field("edge")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "straight" == Appearance.Edge.STRAIGHT
    assert Appearance.Edge.values == ["straight", "curve", "slant", "wave"]
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)


def test_the_field_follows_the_pattern_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("edge") == names.index("pattern") + 1


def test_the_edge_is_the_fourteenth_value_of_a_look():
    assert len(LOOK) == 14 and LOOK[-1] == "edge"
    assert LOOK[:13] == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                         "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode")


def test_the_stored_looks_keep_it_without_choices():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("edge")
        assert (field.max_length, field.choices, field.default) == (10, None, "straight"), model


def test_the_form_has_it_right_after_dark_mode():
    """Ruling 1723: ten tests assert fields[:len(LOOK)] == LOOK."""
    fields = AppearanceForm.Meta.fields
    assert fields.index("edge") == fields.index("dark_mode") + 1
    assert fields.index("month_overview") == fields.index("edge") + 1
    assert tuple(fields[:len(LOOK)]) == LOOK


def test_the_migration_adds_the_field_to_the_four_models():
    migration = importlib.import_module("theming.migrations.0025_edge").Migration
    assert migration.dependencies == [("theming", "0024_background_glow")]
    operations = migration.operations
    assert [(type(op).__name__, op.model_name, op.name) for op in operations] == [
        ("AddField", "appearance", "edge"), ("AddField", "earlierlook", "edge"),
        ("AddField", "plannedlook", "edge"), ("AddField", "savedstyle", "edge")]
    appearance = operations[0].field
    assert (appearance.default, appearance.max_length) == ("straight", 10)
    assert (appearance.verbose_name, appearance.help_text) == (LABEL, HELP)
    assert appearance.choices == CHOICES
    for operation in operations[1:]:
        assert (operation.field.default, operation.field.max_length, operation.field.choices) == (
            "straight", 10, None)


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_read_as_straight():
    """Ruling 1709: the appearance, the earlier looks, the saved styles and the plans saved before
    this round have the straight edge."""
    old = migrate([("theming", "0024_background_glow")])
    try:
        today = timezone.localdate()
        old.get_model("theming", "Appearance").objects.create(pk=1, header="colour", pattern="dots")
        old.get_model("theming", "EarlierLook").objects.create(header="colour", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Winter", name_key="winter")
        old.get_model("theming", "PlannedLook").objects.create(name="Winter", starts_on=today, ends_on=today)
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
    assert Appearance.objects.get().edge == "straight"
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert list(model.objects.values_list("edge", flat=True)) == ["straight"], model


# --- the effective edge (Rulings 1702, 1728) ---------------------------------------------------

def test_the_theme_is_straight_by_default():
    assert Theme.__dataclass_fields__["edge"].default == "straight"
    assert theme_from(Appearance()).edge == "straight"


@pytest.mark.parametrize("edge", ["straight", *SHAPES])
def test_the_light_header_is_always_straight(edge):
    assert theme_from(Appearance(header="light", edge=edge)).edge == "straight"


@pytest.mark.parametrize("edge", ["straight", *SHAPES])
def test_the_club_colour_header_wears_the_stored_edge(edge):
    assert theme_from(Appearance(header="colour", edge=edge)).edge == edge


@pytest.mark.parametrize("edge", ["zigzag", "", "WAVE", "curve "])
def test_an_unknown_value_is_straight(edge):
    assert theme_from(Appearance(header="colour", edge=edge)).edge == "straight"


def test_an_unknown_header_is_straight():
    assert theme_from(Appearance(header="dark", edge="wave")).edge == "straight"


@pytest.mark.django_db
def test_the_stored_value_is_kept_under_the_light_header():
    """Nothing normalises it: switching to the club colour later brings the choice back."""
    set_appearance(header="light", edge="wave")
    assert Appearance.objects.get().edge == "wave"
    assert current_theme().edge == "straight"
    set_appearance(header="colour")
    assert current_theme().edge == "wave"


@pytest.mark.django_db
def test_a_plan_and_a_preview_wear_their_own_edge():
    set_appearance(header="colour", edge="curve")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Wavy", starts_on=today, ends_on=today,
                               **{**DEFAULT, "header": "colour", "edge": "wave"})
    assert current_theme().edge == "wave"
    assert preview_theme({**DEFAULT, "header": "colour", "edge": "slant"}).edge == "slant"
    assert preview_theme({**DEFAULT, "edge": "slant"}).edge == "straight"  # light header


# --- the stored looks keep the stored value (Rulings 1702, 1709, 1737) --------------------------

@pytest.mark.django_db
def test_the_editor_saves_the_edge_and_a_style_keeps_it(admin_client):
    """Under the light header too: the stored value, not the effective one."""
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(edge="slant", save_style_as="Slanted"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().edge == "slant"
    assert SavedStyle.objects.get().edge == "slant"
    # The replaced look, with its straight edge, is an earlier look.
    assert list(EarlierLook.objects.values_list("edge", flat=True)) == ["straight"]


@pytest.mark.django_db
def test_the_editor_refuses_an_unknown_edge(admin_client):
    set_appearance(header="colour", edge="curve")
    response = admin_client.post(CHANGE_URL, form_data(header="colour", edge="zigzag"), **EN)
    assert response.status_code == 200
    assert "edge" in response.context["adminform"].form.errors
    assert Appearance.objects.get().edge == "curve"


@pytest.mark.django_db
def test_a_plan_copies_the_styles_edge():
    style = SavedStyle.objects.create(name="Waves", **{**DEFAULT, "header": "colour", "edge": "wave"})
    today = timezone.localdate()
    plan = make_plan(style, today, today + timedelta(days=2))
    assert PlannedLook.objects.get(pk=plan.pk).edge == "wave"


@pytest.mark.django_db
def test_an_earlier_look_keeps_the_stored_edge():
    record_earlier_look({**DEFAULT, "edge": "curve"}, {**DEFAULT, "edge": "wave"}, timezone.now())
    assert list(EarlierLook.objects.values_list("edge", flat=True)) == ["curve"]


@pytest.mark.django_db
def test_an_unknown_stored_edge_loads():
    """No choices on a stored look: a value a later version no longer offers still loads."""
    style = SavedStyle.objects.create(name="Odd", **{**DEFAULT, "edge": "zigzag"})
    assert SavedStyle.objects.get(pk=style.pk).edge == "zigzag"


# --- the look code, version 2 (Rulings 1708, 1726, 1727) ---------------------------------------

from theming.look_code import look_code, read_look_code  # noqa: E402

# The default look in round 52's code, and in this round's.
LOOK1 = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
LOOK2 = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
WAVY = {**DEFAULT, "header": "colour", "edge": "wave"}
WAVY_CODE = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/colour/none/list/standard/auto/wave"


def test_codes_are_written_as_look2_with_the_edge_last():
    assert look_code(DEFAULT) == LOOK2
    assert look_code(WAVY) == WAVY_CODE
    for edge in ("straight", *SHAPES):
        assert look_code({**DEFAULT, "edge": edge}).endswith(f"/auto/{edge}")


def test_the_stored_edge_is_written_not_the_effective_one():
    """Ruling 1702: a light header with a wave keeps its wave in the code."""
    assert look_code({**DEFAULT, "edge": "wave"}).endswith("/light/none/list/standard/auto/wave")


def test_an_unknown_edge_has_no_code():
    assert look_code({**DEFAULT, "edge": "zigzag"}) == ""


@pytest.mark.parametrize("look", [DEFAULT, WAVY, {**DEFAULT, "edge": "slant"}])
def test_look2_round_trips(look):
    assert read_look_code(look_code(look)) == look


def test_a_look1_code_is_read_with_the_straight_edge():
    assert read_look_code(LOOK1) == DEFAULT
    assert read_look_code(f"«{LOOK1.upper()}».") == DEFAULT
    assert list(read_look_code(LOOK1)) == list(LOOK)
    other = LOOK1.replace("/light/", "/colour/")
    assert read_look_code(other) == {**DEFAULT, "header": "colour"}
    assert look_code(read_look_code(LOOK1)) == LOOK2  # written again as look2


@pytest.mark.parametrize("text", [
    LOOK1 + "/straight",  # look1 with fourteen values
    LOOK1.rsplit("/", 1)[0],  # look1 with twelve
    LOOK2.rsplit("/", 1)[0],  # look2 with thirteen
    LOOK2 + "/wave",  # look2 with fifteen
    LOOK2.replace("look2/", "look3/"),  # a later version's
    LOOK1.replace("look1/", "look3/"),
    LOOK2.replace("/straight", "/zigzag"),
    LOOK2.replace("/straight", "/"),
    LOOK2.replace("look2/", "look0/"),
])
def test_a_wrong_count_or_a_later_version_is_refused(text):
    with pytest.raises(ValueError):
        read_look_code(text)


@pytest.mark.django_db
def test_a_preview_link_made_before_still_opens_straight(client):
    """Ruling 1709: its signed code is look1/."""
    from theming.look_preview import COOKIE, make_token, read_token

    set_appearance(header="colour", edge="wave")
    token = make_token(LOOK1.replace("/light/", "/colour/"))[0]
    assert read_token(token).look == {**DEFAULT, "header": "colour"}
    client.cookies[COOKIE] = token
    html = client.get("/", **EN).content.decode()
    assert "look-preview-band" in html and "edge-wave" not in html and "edge.css" not in html
