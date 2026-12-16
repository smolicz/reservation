"""Round 42: motion when scrolling (Rulings 583-596; §4, Rulings 641-654, binds)."""
import importlib
import re
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook, SavedStyle
from theming.theme import Theme, current_theme, theme_from

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
HELP = "How the sessions appear as families scroll. Phones and computers set to reduce motion never move."
# The look as test_card_style keeps it, with this round's field.
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
        "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
        "dark_mode": "auto"}


# --- the field (Rulings 583, 644) --------------------------------------------------------------

def test_the_field_offers_no_motion_fade_and_rise_none_first():
    field = Appearance._meta.get_field("motion")
    assert (field.max_length, field.default) == (10, "none")
    assert Appearance.Motion.values == ["none", "fade", "rise"]
    assert [value for value, _label in field.choices] == ["none", "fade", "rise"]
    with translation.override("en"):
        assert str(field.verbose_name) == "Motion when scrolling"
        assert str(field.help_text) == HELP
        # Ruling 644: "No motion", never a project msgid "None" (the admin's own "-").
        assert [str(label) for label in Appearance.Motion.labels] == ["No motion", "Fade in", "Rise"]
    assert Appearance.load().motion == "none"


def test_the_choices_carry_notes_for_translators():
    source = (ROOT / "theming/models.py").read_text(encoding="utf-8")
    block = source[source.index("class Motion("):source.index("class Header(")]
    assert block.count("# Translators:") == 2
    assert block.index("# Translators:") < block.index('FADE = "fade"')
    assert block.rindex("# Translators:") < block.index('RISE = "rise"')


def test_the_field_follows_the_card_style_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("motion") == names.index("card_style") + 1


@pytest.mark.parametrize("model", [EarlierLook, SavedStyle])
def test_earlier_looks_and_saved_styles_have_the_field_without_choices(model):
    # Ruling 584: like their other fields, so a value a later version drops still loads.
    field = model._meta.get_field("motion")
    assert (field.max_length, field.default) == (10, "none") and not field.choices


def test_new_entries_have_no_motion_unless_told():
    assert EarlierLook.objects.create(used_until=timezone.now()).motion == "none"
    assert SavedStyle.objects.create(name="Summer").motion == "none"
    assert SavedStyle.objects.create(name="Lively", motion="rise").motion == "rise"


# --- the migration (Ruling 654) ----------------------------------------------------------------

def test_the_migration_adds_the_field_to_the_three_models_and_nothing_else():
    migration = importlib.import_module("theming.migrations.0019_motion").Migration
    assert migration.dependencies == [("theming", "0018_card_style")]
    assert [(type(op).__name__, op.model_name, op.name) for op in migration.operations] == [
        ("AddField", "appearance", "motion"),
        ("AddField", "earlierlook", "motion"),
        ("AddField", "savedstyle", "motion"),
    ]
    assert all((op.field.default, op.field.max_length) == ("none", 10) for op in migration.operations)
    appearance = migration.operations[0].field
    assert appearance.choices == [("none", "No motion"), ("fade", "Fade in"), ("rise", "Rise")]
    assert (appearance.verbose_name, appearance.help_text) == ("Motion when scrolling", HELP)
    assert not any(op.field.choices for op in migration.operations[1:])


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_no_motion():
    """The real migration, backwards and forwards: the appearance, an old earlier look and an
    old saved style all come back without motion."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0018_card_style")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, card_style="bold")
        old.get_model("theming", "EarlierLook").objects.create(card_style="bold", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Old", name_key="old", card_style="bold")
        migrate([("theming", "0019_motion")])
        for model in (Appearance, EarlierLook, SavedStyle):
            assert list(model.objects.values_list("card_style", "motion")) == [("bold", "none")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- the look (Ruling 584) ---------------------------------------------------------------------

def test_the_motion_is_part_of_the_look_right_after_the_card_style():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode")
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


def test_an_earlier_look_keeps_its_motion():
    now = timezone.now()
    record_earlier_look({**BASE, "motion": "rise"}, BASE, now)
    assert list(EarlierLook.objects.values_list("motion", flat=True)) == ["rise"]
    # Back to rise: the still look is kept, the rising entry is current and dropped.
    record_earlier_look(BASE, {**BASE, "motion": "rise"}, now)
    assert list(EarlierLook.objects.values_list("motion", flat=True)) == ["none"]


def test_a_change_of_motion_alone_is_a_change_of_look():
    from theming.admin import _look_changed

    assert _look_changed(BASE, {**BASE, "motion": "fade"})
    assert not _look_changed(BASE, dict(BASE))


# --- the theme carries it (Ruling 641) ---------------------------------------------------------

def test_the_theme_carries_the_motion_none_by_default():
    assert Theme.__dataclass_fields__["motion"].default == "none"
    assert current_theme().motion == "none"
    set_appearance(motion="rise")
    assert current_theme().motion == "rise"


@pytest.mark.parametrize("stored, motion", [
    ("none", "none"), ("fade", "fade"), ("rise", "rise"), ("slide", "none"), ("", "none"),
    ("RISE", "none"), (None, "none"),
])
def test_an_unknown_value_is_no_motion(stored, motion):
    # Only a known value: it becomes an attribute on every page.
    assert theme_from(Appearance(motion=stored)).motion == motion


# --- the editor saves it (Rulings 583, 584; 654a) ----------------------------------------------

def test_the_select_follows_the_card_style_in_shapes_and_header(admin_client):
    set_appearance()
    response = admin_client.get(CHANGE_URL, **EN)
    with translation.override("en"):
        sections = {str(name): list(options["fields"])
                    for name, options in response.context["adminform"].fieldsets}
    assert sections["Shapes and header"] == ["corners", "card_style", "motion", "header", "pattern"]
    html = response.content.decode()
    names = re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)
    assert names[names.index("card_style"):names.index("card_style") + 3] == ["card_style", "motion", "header"]
    # A plain select like Corners and Cards, not radios.
    select = re.search(r'<select name="motion"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == [
        ("none", "No motion"), ("fade", "Fade in"), ("rise", "Rise")]
    assert '<option value="none" selected>' in select
    assert HELP in html
    assert 'type="radio"' not in html.split('name="card_style"', 1)[1].split('name="header"', 1)[0]


@pytest.mark.parametrize("motion", ["fade", "rise", "none"])
def test_the_editor_saves_the_motion(admin_client, motion):
    set_appearance(motion="rise" if motion == "none" else "none")
    response = admin_client.post(CHANGE_URL, form_data(motion=motion), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().motion == motion


def test_an_unknown_motion_is_refused(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(motion="slide"), **EN)
    assert response.status_code == 200
    assert Appearance.objects.get().motion == "none"


def test_a_change_of_motion_keeps_the_old_look_and_a_style_keeps_it(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(motion="rise", save_style_as="Lively"), **EN)
    assert response.status_code == 302
    assert list(EarlierLook.objects.values_list("motion", flat=True)) == ["none"]
    assert SavedStyle.objects.get().motion == "rise"


def test_saved_styles_and_earlier_looks_carry_it_and_ready_made_styles_do_not(admin_client):
    """Ruling 584: one click brings a style's or an earlier look's motion back; a ready-made
    style leaves the club's choice alone, so its button has no such attribute."""
    from tests.test_earlier_looks import row_buttons
    from tests.test_own_styles import make_styles, style_row

    set_appearance(motion="fade")
    make_styles("Lively", motion="rise")
    EarlierLook.objects.create(**{**BASE, "motion": "none"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    (style,) = style_row(html)
    (earlier,) = row_buttons(html)
    assert 'data-card_style="soft" data-motion="rise" data-header="light"' in style
    assert 'data-card_style="soft" data-motion="none" data-header="light"' in earlier
    ready_made = html[html.index('id="appearance-presets"'):html.index('<h3 id="appearance-styles-heading">')]
    assert ready_made.count('class="appearance-preset"') == 9
    assert "data-motion" not in ready_made
