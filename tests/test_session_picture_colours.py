"""Round 87: the session pictures in the club's colours (Rulings 4201-4210; the builder check,
4221-4237, binds; the main session's 4240-4247; 4250a- in §4)."""
import importlib
import re
from io import StringIO
from pathlib import Path

import pytest
from django import forms
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance, staff_client
from theming.forms import OPTIONAL_FIELDS, AppearanceForm
from theming.look_code import look_code
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "Colours of the session pictures"
HELP = ("Drawn by the browser: the files stay as they are. Link previews, emails, the poster and the "
        "programme show the pictures as taken.")
CHOICES = [("none", "As taken"), ("soft", "Soft tint"), ("duo", "Club colours")]
TINTS = ("none", "soft", "duo")
DEFAULT_CODE = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
OTHER_CODE = "look2/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on/wave"


def stored() -> Appearance:
    return Appearance.objects.get(pk=1)


# --- the field (Rulings 4201, 4230; plan task 1) -------------------------------------------------

def test_the_field_reuses_the_covers_three_choices_and_starts_as_taken():
    field = Appearance._meta.get_field("session_tint")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "none" == Appearance.CoverTint.NONE
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
    assert Appearance.load().session_tint == "none"


def test_the_field_follows_the_welcome_style_in_the_model():
    """Ruling 4230: after welcome_style, which round 71 pins right after the cover's tint."""
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("session_tint") == names.index("welcome_style") + 1
    assert names.index("welcome_style") == names.index("cover_tint") + 1


def test_the_migration_adds_the_one_field_after_round_85():
    migration = importlib.import_module("theming.migrations.0034_session_tint").Migration
    assert migration.dependencies == [("theming", "0033_header_second")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "session_tint")
    assert (operation.field.default, operation.field.max_length) == ("none", 10)
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)
    assert operation.field.choices == CHOICES


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


# --- the form: a select saved like the cover's tint (Ruling 4232) --------------------------------

def test_the_form_declares_it_like_the_welcome_style():
    field = AppearanceForm.declared_fields["session_tint"]
    assert type(field) is forms.ChoiceField and type(field.widget) is forms.Select
    assert field.required is False  # empty means unchanged
    assert list(field.choices) == list(Appearance.CoverTint.choices)
    with translation.override("en"):
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
    assert "session_tint" not in AppearanceForm.Meta.fields and "session_tint" not in OPTIONAL_FIELDS
    declared = list(AppearanceForm.declared_fields)
    assert declared.index("session_tint") == declared.index("welcome_style") + 1
    assert AppearanceForm(instance=set_appearance(session_tint="duo"))["session_tint"].initial == "duo"


@pytest.mark.parametrize("tint", TINTS)
def test_the_editor_saves_the_tint(admin_client, tint):
    set_appearance(session_tint="soft" if tint != "soft" else "duo")
    assert admin_client.post(CHANGE_URL, form_data(session_tint=tint)).status_code == 302
    assert stored().session_tint == tint


def test_a_post_without_the_tint_keeps_the_stored_one(admin_client):
    set_appearance(session_tint="duo", cover_tint="soft")
    assert admin_client.post(CHANGE_URL, form_data(club_name="Renamed")).status_code == 302
    assert (stored().club_name, stored().session_tint, stored().cover_tint) == ("Renamed", "duo", "soft")
    assert admin_client.post(CHANGE_URL, form_data(session_tint="")).status_code == 302
    assert stored().session_tint == "duo"


def test_the_two_tints_are_saved_apart(admin_client):
    """Ruling 4201: the session pictures' own choice, next to the cover's, not the same one."""
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(session_tint="duo", cover_tint="soft")).status_code == 302
    assert (stored().session_tint, stored().cover_tint) == ("duo", "soft")
    assert admin_client.post(CHANGE_URL, form_data(session_tint="none")).status_code == 302
    assert (stored().session_tint, stored().cover_tint) == ("none", "soft")


def test_an_unknown_tint_is_refused_and_changes_nothing(admin_client):
    set_appearance(session_tint="soft")
    response = admin_client.post(CHANGE_URL, form_data(session_tint="sepia", club_name="After"), **EN)
    assert response.status_code == 200
    assert "Select a valid choice. sepia is not one of the available choices." in response.content.decode()
    assert (stored().session_tint, stored().club_name) == ("soft", "")


# --- not part of the look (Rulings 4201, 4207, 4230) ---------------------------------------------

def test_it_is_not_part_of_the_look():
    assert "session_tint" not in LOOK
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "session_tint" not in [field.name for field in model._meta.get_fields()]


def test_the_look_scripts_do_not_name_it():
    """«Try a new look» and the look code leave it alone (Ruling 4207)."""
    for name in ("look-mix.js", "look-code.js"):
        script = (ROOT / "theming/static/theming" / name).read_text(encoding="utf-8")
        assert "session_tint" not in script and "pic-" not in script, name


@pytest.mark.parametrize("tint", TINTS)
def test_the_look_code_is_the_same_for_every_tint(admin_client, tint):
    set_appearance(session_tint=tint)
    assert look_code({name: getattr(stored(), name) for name in LOOK}) == DEFAULT_CODE
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert re.search(r'<input type="text" class="look-code" value="([^"]+)"', html).group(1) == DEFAULT_CODE


def test_a_new_tint_records_no_earlier_look_and_no_look_carries_it(admin_client):
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(session_tint="duo")).status_code == 302
    assert not EarlierLook.objects.exists()  # not a change of look
    assert admin_client.post(CHANGE_URL, form_data(save_style_as="Sommer", layout="cards")).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "session_tint")
    assert stored().session_tint == "duo"
    assert admin_client.post(CHANGE_URL, form_data(apply_code=OTHER_CODE)).status_code == 302
    assert (stored().layout, stored().edge, stored().session_tint) == ("cards", "wave", "duo")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "data-session_tint" not in html


# --- in «Home page», after the month overview (Ruling 4233) --------------------------------------

def rows(html):
    return re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)


def test_the_editor_shows_it_after_the_month_overview(admin_client):
    set_appearance(session_tint="soft")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    found = rows(html)
    assert found[found.index("month_overview") + 1] == "session_tint"
    assert found[found.index("session_tint") + 1] == "cover_upload"  # the next section's first
    select = re.search(r'<select name="session_tint"[^>]*>(.*?)</select>', html, re.S)
    assert 'id="id_session_tint"' in select.group(0)
    options = re.findall(r'<option value="(\w+)"( selected)?>([^<]*)</option>', select.group(1))
    assert options == [("none", "", "As taken"), ("soft", " selected", "Soft tint"), ("duo", "", "Club colours")]
    assert re.search(r'<label[^>]*for="id_session_tint"[^>]*>Colours of the session pictures:</label>', html)
    assert '<div class="help" id="id_session_tint_helptext">' in html
    assert HELP in html


def test_a_viewer_sees_it_read_only(client):
    set_appearance(session_tint="duo")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="session_tint"' not in html
    row = html[html.index("field-session_tint"):]
    row = row[:row.index('<div class="form-row')] if '<div class="form-row' in row else row
    assert LABEL in row and "Club colours" in row
