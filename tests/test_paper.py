"""Round 67: a paper feel (Rulings 2301-2309; the builder check, 2321-2326, binds where they
differ; the implementer's own, 2350a onwards)."""
import importlib
import re
from pathlib import Path

import pytest
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.admin import _DIFFERENCES
from theming.look_code import look_code, read_look_code
from theming.models import Appearance, EarlierLook, PlannedLook, SavedStyle

ROOT = Path(__file__).resolve().parent.parent

# --- the choice, the migration and the earlier looks' words (Rulings 2301, 2307, 2323) ----------


def test_paper_is_the_fourth_background():
    field = Appearance._meta.get_field("background")
    assert Appearance.Background.PAPER == "paper"
    assert Appearance.Background.values == ["plain", "tinted", "glow", "paper"]
    assert (field.max_length, field.default) == (10, "plain")
    with translation.override("en"):
        assert str(Appearance.Background.PAPER.label) == "Paper"


def test_the_choice_carries_a_note_for_translators():
    source = (ROOT / "theming/models.py").read_text(encoding="utf-8")
    block = source[source.index("class Background("):source.index("class Font(")]
    note = "# Translators: a choice of page background: the plain page colour with a fine grain, like paper."
    assert block.count("# Translators:") == 2  # the glow's and paper's
    assert block.index(note) < block.index('PAPER = "paper"')
    assert block.index('GLOW = "glow"') < block.index(note)


def test_the_stored_looks_keep_it_as_they_keep_any_value():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("background")
        assert (field.max_length, field.choices) == (10, None)


def test_the_migration_changes_only_the_choices():
    migration = importlib.import_module("theming.migrations.0027_background_paper").Migration
    assert migration.dependencies == [("theming", "0026_cover_tint")]
    [operation] = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AlterField", "appearance", "background")
    assert operation.field.choices == [
        ("plain", "Plain"), ("tinted", "Tinted"), ("glow", "Soft glow"), ("paper", "Paper")]
    assert (operation.field.default, operation.field.max_length) == ("plain", 10)
    assert operation.field.verbose_name == "Background"


@pytest.mark.django_db
def test_the_editor_offers_and_saves_it(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    select = re.search(r'<select name="background".*?</select>', html, re.S).group(0)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select)[-1] == ("paper", "Paper")
    response = admin_client.post(CHANGE_URL, form_data(background="paper"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().background == "paper"


def test_an_earlier_look_names_paper():
    source = (ROOT / "theming/admin.py").read_text(encoding="utf-8")
    line = source.index('"paper": pgettext_lazy("earlier look", "Paper background")')
    note = source.rindex("# Translators:", 0, line)
    assert "a fine grain" in source[note:line] and source.count("\n", note, line) == 1
    with translation.override("en"):
        assert str(_DIFFERENCES["background"]["paper"]) == "Paper background"
    assert list(_DIFFERENCES["background"]) == ["plain", "tinted", "glow", "paper"]


@pytest.mark.django_db
def test_an_earlier_look_on_paper_says_so(admin_client):
    from tests.test_earlier_looks import MODERN, labels
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "background": "paper"}, used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · Paper background"]


def test_the_look_code_writes_and_reads_paper():
    from tests.test_look_code import DEFAULT
    look = {**DEFAULT, "background": "paper"}
    code = look_code(look)
    assert code == "look2/1f6f5c/-/paper/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
    assert read_look_code(code) == look
