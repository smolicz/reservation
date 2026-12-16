"""Round 34: your own styles (Rulings 388-407; the builder check, §6, binds)."""
import importlib
from datetime import datetime, timedelta, timezone as dt_timezone
from io import StringIO

import pytest
from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.utils import timezone

from theming import models as theming_models
from theming.history import LOOK
from theming.models import EarlierLook, SavedStyle, style_key

pytestmark = pytest.mark.django_db
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "header": "light", "pattern": "none",
        "layout": "list", "text_size": "standard", "dark_mode": "auto"}
NOW = datetime(2026, 12, 16, 6, 12, tzinfo=dt_timezone.utc)


def look_of(row) -> dict:
    return {name: getattr(row, name) for name in LOOK}


def names() -> list[str]:
    return list(SavedStyle.objects.values_list("name", flat=True))


# --- the model (Rulings 388, 402, 405; plan task 1) ------------------------------------------

def test_the_key_is_the_name_collapsed_and_case_folded():
    assert style_key("  Christmas \t  Market ") == "christmas market"
    assert style_key("SUMMER") == style_key("summer") == "summer"
    # Case-folding can lengthen a name (Ruling 402): these two are one style.
    assert style_key("Straße") == style_key("STRASSE") == "strasse"


def test_saving_sets_the_key_from_the_name():
    style = SavedStyle.objects.create(name="Summer  Look", **BASE)
    assert style.name_key == "summer look"
    style.name = "Winter"
    style.save()
    assert SavedStyle.objects.get().name_key == "winter"


def test_the_key_is_unique():
    SavedStyle.objects.create(name="Summer", **BASE)
    with pytest.raises(IntegrityError), transaction.atomic():
        SavedStyle.objects.create(name="SUMMER", **BASE)


def test_the_fields():
    name, key = SavedStyle._meta.get_field("name"), SavedStyle._meta.get_field("name_key")
    assert (name.max_length, name.blank) == (40, False)
    assert (key.max_length, key.unique, key.editable) == (120, True, False)
    saved_at = SavedStyle._meta.get_field("saved_at")
    assert saved_at.auto_now_add and not saved_at.auto_now


def test_the_look_fields_are_those_of_an_earlier_look_without_choices():
    for field in LOOK:
        mine, theirs = SavedStyle._meta.get_field(field), EarlierLook._meta.get_field(field)
        assert type(mine) is type(theirs), field
        assert (mine.max_length, mine.default, mine.blank) == (theirs.max_length, theirs.default, theirs.blank), field
        assert not mine.choices, field


def test_the_defaults_are_the_default_look():
    assert look_of(SavedStyle.objects.create(name="Plain")) == BASE


def test_a_value_a_later_version_drops_still_loads():
    SavedStyle.objects.create(name="Old", **{**BASE, "font": "comic", "pattern": "stripes"})
    assert (SavedStyle.objects.get().font, SavedStyle.objects.get().pattern) == ("comic", "stripes")


def test_the_order_is_oldest_first(monkeypatch):
    for minutes, name in ((0, "First"), (5, "Second"), (2, "Between")):
        monkeypatch.setattr(timezone, "now", lambda minutes=minutes: NOW + timedelta(minutes=minutes))
        SavedStyle.objects.create(name=name)
    assert names() == ["First", "Between", "Second"]


def test_equal_times_go_by_id():
    assert SavedStyle._meta.ordering == ["saved_at", "id"]
    for pk in (9, 3, 5):
        SavedStyle.objects.create(pk=pk, name=f"Style {pk}")
    SavedStyle.objects.update(saved_at=NOW)
    assert names() == ["Style 3", "Style 5", "Style 9"]


def test_saving_normalises_the_look():
    style = SavedStyle.objects.create(
        name="Loud", **{**BASE, "accent": "#ABC", "second_colour": " #E07A2E ",
                        "font": "classic", "heading_font": "classic"})
    style.refresh_from_db()
    assert (style.accent, style.second_colour, style.heading_font) == ("#aabbcc", "#e07a2e", "same")
    assert SavedStyle.objects.create(name="Blank", second_colour="  ").second_colour == ""


def test_a_value_that_is_not_a_colour_is_kept_as_it_is():
    style = SavedStyle.objects.create(name="Odd", **{**BASE, "accent": "red;x", "second_colour": "nope"})
    style.refresh_from_db()
    assert (style.accent, style.second_colour) == ("red;x", "nope")


def test_an_earlier_look_and_a_style_share_one_helper(monkeypatch):
    # Ruling 399: one helper normalises both, not a fourth copy.
    seen = []
    real = theming_models.normalise_look

    def spy(values):
        seen.append(dict(values))
        return real(values)

    monkeypatch.setattr(theming_models, "normalise_look", spy)
    SavedStyle.objects.create(name="Mine", **{**BASE, "accent": "#ABCDEF"})
    EarlierLook.objects.create(**{**BASE, "accent": "#ABCDEF"}, used_until=NOW)
    assert [values["accent"] for values in seen] == ["#ABCDEF", "#ABCDEF"]
    assert EarlierLook.objects.get().accent == SavedStyle.objects.get().accent == "#abcdef"
    # The earlier look keeps a blank second colour as none, as the history does.
    assert EarlierLook.objects.create(**{**BASE, "second_colour": "  "}, used_until=NOW).second_colour == ""


def test_the_style_is_named_by_its_name():
    assert str(SavedStyle(name="Christmas market")) == "Christmas market"


def test_the_model_is_not_in_the_admin():
    assert SavedStyle not in admin.site._registry


def test_the_migration_follows_round_32():
    migration = importlib.import_module("theming.migrations.0015_savedstyle").Migration
    assert migration.dependencies == [("theming", "0014_contact")]
    (operation,) = migration.operations
    assert operation.name == "SavedStyle"
    assert [name for name, _field in operation.fields] == ["id", *LOOK, "name", "name_key", "saved_at"]


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())
