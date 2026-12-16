"""Round 28: a font for headings (Rulings 311-322, §8)."""
import importlib

import pytest
from django.utils import timezone, translation

from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook, normalise_heading

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
HELP = ("For the club name, page titles and session names. A clear contrast works best, "
        "for example Classic headings with Modern text.")
FONTS = ["standard", "rounded", "classic", "modern", "legible"]
# The look as test_earlier_looks keeps it, with the heading font.
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "header": "light", "pattern": "none",
        "layout": "list", "dark_mode": "auto"}


@pytest.fixture(autouse=True)
def appearance():
    return Appearance.load()


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


# --- the field (Ruling 311) ---------------------------------------------------

def test_the_field_offers_same_then_the_five_fonts():
    field = Appearance._meta.get_field("heading_font")
    assert (field.max_length, field.default) == (10, "same")
    assert Appearance.HeadingFont.values == ["same", *Appearance.Font.values] == ["same", *FONTS]
    assert [value for value, _label in field.choices] == ["same", *FONTS]
    with translation.override("en"):
        assert str(field.verbose_name) == "Font for headings"
        assert str(field.help_text) == HELP
        labels = [str(label) for label in Appearance.HeadingFont.labels]
        assert labels == ["Same as the text", *(str(label) for label in Appearance.Font.labels)]
        assert labels[1:] == ["Standard", "Rounded", "Classic", "Modern", "Easy to read"]
    assert Appearance.load().heading_font == "same"


def test_an_earlier_look_has_the_field_without_choices():
    field = EarlierLook._meta.get_field("heading_font")
    assert (field.max_length, field.default) == (10, "same") and not field.choices
    assert EarlierLook.objects.create(used_until=timezone.now()).heading_font == "same"


def test_the_migration_follows_the_second_colour():
    migration = importlib.import_module("theming.migrations.0011_heading_font").Migration
    assert migration.dependencies == [("theming", "0010_second_colour")]
    added = {(op.model_name, op.name) for op in migration.operations}
    assert added == {("appearance", "heading_font"), ("earlierlook", "heading_font")}
    assert all(op.field.default == "same" for op in migration.operations)


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_read_as_same():
    """The real migration, backwards and forwards: older rows get "same"."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0010_second_colour")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, font="classic")
        old.get_model("theming", "EarlierLook").objects.create(font="modern", used_until=timezone.now())
        migrate([("theming", "0011_heading_font")])
        assert list(Appearance.objects.values_list("font", "heading_font")) == [("classic", "same")]
        assert list(EarlierLook.objects.values_list("font", "heading_font")) == [("modern", "same")]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- one spelling (Ruling 312, §8.8) ----------------------------------------------

@pytest.mark.parametrize("font", FONTS)
def test_the_helper_says_same_for_the_text_font(font):
    assert normalise_heading(font, font) == "same"
    assert normalise_heading(font, "same") == "same"
    other = "classic" if font != "classic" else "modern"
    assert normalise_heading(font, other) == other


def test_saving_the_text_font_as_heading_font_stores_same():
    set_appearance(font="classic", heading_font="classic")
    assert Appearance.objects.get().heading_font == "same"
    set_appearance(font="modern", heading_font="classic")
    assert Appearance.objects.get().heading_font == "classic"


def test_same_follows_the_text_font_and_the_lossy_case():
    """Classic text with Classic headings, then Modern text: Modern headings (§8.8)."""
    set_appearance(font="classic", heading_font="classic")
    set_appearance(font="modern")
    row = Appearance.objects.get()
    assert (row.font, row.heading_font) == ("modern", "same")


def test_an_earlier_look_stores_same_for_the_text_font():
    entry = EarlierLook.objects.create(font="rounded", heading_font="rounded", used_until=timezone.now())
    assert entry.heading_font == "same"
    entry = EarlierLook.objects.create(font="rounded", heading_font="classic", used_until=timezone.now())
    assert entry.heading_font == "classic"


def test_recording_compares_one_spelling():
    now = timezone.now()
    record_earlier_look({**BASE, "font": "classic", "heading_font": "classic"}, BASE, now)
    assert list(EarlierLook.objects.values_list("font", "heading_font")) == [("classic", "same")]
    # The same look in the other spelling replaces the entry instead of adding one.
    record_earlier_look({**BASE, "font": "classic"}, {**BASE, "font": "modern"}, now)
    assert EarlierLook.objects.count() == 1
    # A new look equal to an entry in the other spelling drops the entry.
    record_earlier_look(BASE, {**BASE, "font": "classic", "heading_font": "classic"}, now)
    assert list(EarlierLook.objects.values_list("font", "heading_font")) == [("standard", "same")]


def test_the_form_cleans_to_one_spelling():
    data = {**BASE, "font": "classic", "heading_font": "classic", "club_name": "", "welcome_text": ""}
    form = AppearanceForm(data, instance=Appearance.load())
    assert form.is_valid(), form.errors
    assert form.cleaned_data["heading_font"] == "same"
    form = AppearanceForm({**data, "heading_font": "modern"}, instance=Appearance.load())
    assert form.is_valid() and form.cleaned_data["heading_font"] == "modern"


def test_the_look_compares_one_spelling():
    from theming.admin import _look_changed

    stored = {**BASE, "font": "classic"}
    assert not _look_changed(stored, {**BASE, "font": "classic", "heading_font": "classic"})
    assert _look_changed(stored, {**BASE, "font": "classic", "heading_font": "modern"})
    assert _look_changed(stored, {**BASE, "font": "modern", "heading_font": "classic"})


def test_the_theme_resolves_one_spelling_for_unsaved_looks():
    from theming.theme import theme_from

    theme = theme_from(Appearance(font="classic", heading_font="classic"))
    assert theme.heading_font == "classic"  # resolved: never "same"
    assert theme_from(Appearance(font="modern", heading_font="same")).heading_font == "modern"
    assert theme_from(Appearance(font="modern", heading_font="classic")).heading_font == "classic"


def test_the_heading_font_is_part_of_the_look_right_after_the_font():
    assert LOOK == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                    "header", "pattern", "layout", "dark_mode")
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK
